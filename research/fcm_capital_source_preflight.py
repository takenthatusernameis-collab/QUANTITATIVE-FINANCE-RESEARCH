#!/usr/bin/env python3
"""Read-only, bounded CFTC FCM historical source-feasibility preflight."""
from __future__ import annotations

import argparse
import calendar
import difflib
import hashlib
import io
import json
import re
from datetime import date, datetime, timezone
from html.parser import HTMLParser
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urljoin
from urllib.request import Request, urlopen


SOURCE_SCREEN_ID = "QFR-2026-11-29-FCM-CAPITAL-BUFFER-SOURCE-PREFLIGHT"
CURRENT_URL = "https://www.cftc.gov/MarketReports/financialfcmdata/index.htm"
HISTORICAL_URL = "https://www.cftc.gov/MarketReports/financialfcmdata/HistoricalFCMReports/index.htm"
FIELDS_URL = "https://www.cftc.gov/MarketReports/financialfcmdata/DescriptionofReportDataFields/index.htm"
SAMPLE_DATES = (
    "2002-03-31", "2008-09-30", "2015-12-31", "2016-01-31",
    "2020-03-31", "2022-01-31", "2025-12-31", "2026-09-30",
)
TIMEOUT_SECONDS = 25
MAX_BYTES = 20_000_000
MONTHS = {name.lower(): number for number, name in enumerate(calendar.month_name) if name}
DATE_PATTERN = re.compile(
    r"\b(" + "|".join(calendar.month_name[1:]) + r")\s+(\d{1,2})[.,]?\s+(\d{4})\b",
    re.IGNORECASE,
)


def fetch_bytes(url: str) -> dict:
    request = Request(url, headers={
        "User-Agent": "QFR-public-research/1.0 (read-only source feasibility)",
        "Accept": "text/html,application/pdf,application/vnd.openxmlformats-officedocument.spreadsheetml.sheet,*/*",
    })
    try:
        with urlopen(request, timeout=TIMEOUT_SECONDS) as response:
            body = response.read(MAX_BYTES + 1)
            if len(body) > MAX_BYTES:
                raise RuntimeError(f"Response exceeded {MAX_BYTES} bytes: {url}")
            return {"status": response.status, "body": body, "url": response.geturl(),
                    "headers": dict(response.headers.items())}
    except HTTPError as exc:
        return {"status": exc.code, "body": exc.read(MAX_BYTES)[:MAX_BYTES],
                "url": url, "headers": dict(exc.headers.items()) if exc.headers else {}}
    except URLError as exc:
        raise RuntimeError(f"Network error for {url}: {exc}") from exc


def parse_report_date(value: str) -> str | None:
    matches = list(DATE_PATTERN.finditer(value or ""))
    if not matches:
        return None
    match = matches[-1]
    try:
        return date(int(match.group(3)), MONTHS[match.group(1).lower()], int(match.group(2))).isoformat()
    except ValueError:
        return None


class ReportLinkParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.links, self.buffer = [], ""
        self.href, self.anchor_text = None, ""

    def handle_starttag(self, tag, attrs):
        if tag.lower() == "a":
            self.href = dict(attrs).get("href")
            self.anchor_text = ""

    def handle_data(self, data):
        if self.href is not None:
            self.anchor_text += data
        else:
            self.buffer += " " + data

    def handle_endtag(self, tag):
        if tag.lower() == "a" and self.href is not None:
            self.links.append({"href": self.href, "text": self.anchor_text.strip(), "before": self.buffer})
            self.buffer += " " + self.anchor_text
            self.href, self.anchor_text = None, ""


def parse_listing_html(html: str, base_url: str) -> dict:
    parser = ReportLinkParser()
    parser.feed(html)
    reports, unresolved, pending_date = {}, [], None
    for link in parser.links:
        label = re.sub(r"\s+", " ", link["text"]).strip().lower()
        if "pdf" in label:
            pending_date = parse_report_date(link["before"])
            if not pending_date:
                unresolved.append({"kind": "pdf", "text": link["text"], "href": link["href"]})
                continue
            reports.setdefault(pending_date, {"pdf": None, "excel": None})["pdf"] = urljoin(base_url, link["href"])
        elif "excel" in label:
            if not pending_date:
                unresolved.append({"kind": "excel", "text": link["text"], "href": link["href"]})
                continue
            reports.setdefault(pending_date, {"pdf": None, "excel": None})["excel"] = urljoin(base_url, link["href"])
            pending_date = None
    return {"reports": reports, "unresolved_links": unresolved}


def expected_months(start: str, end: str) -> list[str]:
    first, last = date.fromisoformat(start), date.fromisoformat(end)
    year, month, result = first.year, first.month, []
    while (year, month) <= (last.year, last.month):
        result.append(f"{year:04d}-{month:02d}")
        month += 1
        if month == 13:
            year, month = year + 1, 1
    return result


def coverage_summary(reports: dict[str, dict]) -> dict:
    dates = sorted(reports)
    if not dates:
        raise RuntimeError("No report dates parsed from official CFTC listings")
    expected = expected_months("2002-03-01", dates[-1])
    actual = sorted({value[:7] for value in dates})
    missing = sorted(set(expected) - set(actual))
    incomplete = sorted(day for day, links in reports.items() if not links.get("pdf") or not links.get("excel"))
    return {
        "parsed_report_dates": len(dates), "first_report_date": dates[0], "latest_report_date": dates[-1],
        "expected_month_slots": len(expected), "actual_month_slots": len(actual),
        "missing_months": missing, "incomplete_report_dates": incomplete,
        "all_month_slots_present": not missing and len(actual) == len(expected),
        "all_report_dates_have_pdf_and_excel": not incomplete,
    }


def norm(value: object) -> str:
    return re.sub(r"[^a-z0-9]+", " ", str(value or "").lower()).strip()


def find_header(rows: list[tuple]) -> tuple[int | None, list[str], int]:
    tokens = (
        "adjusted net capital", "net capital requirement", "excess net capital",
        "reg as", "registered as", "dsro", "customer", "seg required",
        "firm name", "futures commission merchant", "risk based", "part 30", "as of date",
    )
    best = (None, [], 1, -1)
    for index, row in enumerate(rows[:25]):
        single = [str(value).strip() if value is not None else "" for value in row]
        single_score = sum(token in norm(" ".join(single)) for token in tokens)
        if sum(bool(value) for value in single) >= 3 and single_score > best[3]:
            best = (index, single, 1, single_score)
        if index + 1 >= len(rows[:25]):
            continue
        next_row = rows[index + 1]
        combined = [
            " ".join(str(value).strip() for value in (row[col] if col < len(row) else None,
                                                       next_row[col] if col < len(next_row) else None)
                     if value is not None and str(value).strip())
            for col in range(max(len(row), len(next_row)))
        ]
        combined_text = norm(" ".join(combined))
        combined_score = sum(token in combined_text for token in tokens)
        next_text = norm(" ".join(str(value or "") for value in next_row))
        second_row_looks_like_subheader = any(
            token in next_text for token in ("requirement", "segregation", "secured", "risk based", "part 30", "net capital", "adjusted", "customer", "amount", "a o date")
        )
        if second_row_looks_like_subheader and combined_score > single_score and combined_score > best[3]:
            best = (index, combined, 2, combined_score)
    return (best[0], best[1], best[2]) if best[3] >= 2 else (None, [], 1)

def find_column(headers: list[str], tokens: tuple[str, ...]) -> int | None:
    for index, header in enumerate(headers):
        if any(token in norm(header) for token in tokens):
            return index
    return None


def _summarize_excel_sheets(sheet_specs: list[tuple[str, list[tuple]]], properties: dict | None = None) -> dict:
    sheets, names, registrations = [], set(), {}
    required = {
        "adjusted_net_capital": ("adjusted net capital",),
        "net_capital_requirement": ("net capital requirement",),
        "excess_net_capital": ("excess net capital",),
        "customer_seg_required": ("seg required", "segregation required"),
        "excess_deficient_segregation": ("excess deficient", "excess deficiency"),
    }
    field_presence = {key: False for key in required}
    selected = None
    for sheet_name, rows in sheet_specs:
        header_row, headers, header_height = find_header(rows[:25])
        info = {
            "name": sheet_name, "max_row": len(rows),
            "max_column": max((len(row) for row in rows), default=0),
            "header_row_1based": header_row + 1 if header_row is not None else None,
            "header_height": header_height, "headers": headers,
        }
        sheets.append(info)
        if header_row is None:
            continue
        joined = norm(" ".join(headers))
        for key, tokens in required.items():
            field_presence[key] = field_presence[key] or any(token in joined for token in tokens)
        name_idx = find_column(headers, ("firm name", "fcm name", "registrant name", "futures commission merchant", "retail foreign exchange dealer", "name"))
        reg_idx = find_column(headers, ("reg as", "registered as", "registration"))
        dsro_idx = find_column(headers, ("dsro",))
        name_mapping = "header_label"
        if name_idx is None and dsro_idx is not None and dsro_idx >= 2:
            # Legacy 2002/2008 sheets leave the firm-name column unlabeled.
            # Infer only from columns before the explicit DSRO column.
            candidates = []
            for candidate in range(dsro_idx):
                values = [row[candidate] for row in rows[header_row + header_height:] if candidate < len(row) and row[candidate]]
                strings = [str(value).strip() for value in values if isinstance(value, (str, int, float))]
                if strings:
                    candidates.append((len(strings), len(set(norm(value) for value in strings)),
                                       sum(len(str(value)) for value in strings) / len(strings), candidate))
            if candidates:
                name_idx = max(candidates)[3]
                name_mapping = "legacy_inferred_pre_dsro_column"
        if name_idx is None:
            continue
        row_names, dsros = [], set()
        for row in rows[header_row + header_height:]:
            if name_idx >= len(row) or not row[name_idx]:
                continue
            firm = norm(row[name_idx])
            if not firm or firm in {"total", "totals", "subtotal", "grand total"}:
                continue
            dsro_value = row[dsro_idx] if dsro_idx is not None and dsro_idx < len(row) else None
            numeric_values = sum(isinstance(value, (int, float)) and not isinstance(value, bool) for value in row)
            # Old workbooks append explanatory notes below the firm table. Keep
            # actual registrants with a DSRO or multiple numeric financial fields;
            # exclude prose/footnote rows that merely occupy the name column.
            if dsro_idx is not None and not dsro_value and numeric_values < 2:
                continue
            row_names.append(firm)
            names.add(firm)
            if reg_idx is not None and reg_idx < len(row) and row[reg_idx]:
                reg = str(row[reg_idx]).strip().upper()
                registrations[reg] = registrations.get(reg, 0) + 1
            if dsro_value:
                dsros.add(str(dsro_value).strip())
        info.update({
            "firm_row_count": len(row_names),
            "unique_firm_name_count": len(set(row_names)),
            "duplicate_firm_name_count": len(row_names) - len(set(row_names)),
            "sample_firm_names": row_names[:8], "name_column_mapping": name_mapping,
            "distinct_dsro_count": len(dsros),
        })
        if selected is None or info["firm_row_count"] > selected["firm_row_count"]:
            selected = info
    return {
        "workbook_format": properties.get("format") if properties else "unknown",
        "sheet_count": len(sheets), "sheets": sheets,
        "selected_firm_sheet": selected["name"] if selected else None,
        "firm_row_count": selected.get("firm_row_count") if selected else None,
        "unique_firm_count": selected.get("unique_firm_name_count") if selected else None,
        "firm_names": sorted(names), "registration_counts": registrations,
        "required_field_presence": field_presence,
        "created_property": properties.get("created") if properties else None,
        "modified_property": properties.get("modified") if properties else None,
    }


def inspect_excel(body: bytes) -> dict:
    if body.startswith(b"PK"):
        from openpyxl import load_workbook
        wb = load_workbook(io.BytesIO(body), read_only=True, data_only=True)
        specs = [(ws.title, [tuple(row) for row in ws.iter_rows(values_only=True)]) for ws in wb.worksheets]
        props = {
            "format": "xlsx",
            "created": str(wb.properties.created) if wb.properties.created else None,
            "modified": str(wb.properties.modified) if wb.properties.modified else None,
        }
        wb.close()
        return _summarize_excel_sheets(specs, props)

    if body.startswith(bytes.fromhex("D0CF11E0A1B11AE1")):
        import xlrd
        wb = xlrd.open_workbook(file_contents=body, on_demand=True)
        specs = [(sheet.name, [tuple(sheet.row_values(i)) for i in range(sheet.nrows)]) for sheet in wb.sheets()]
        return _summarize_excel_sheets(specs, {"format": "xls"})

    raise ValueError(f"Unrecognized Excel file signature: {body[:16]!r}")

def parse_pdf_date(text: str, label: str) -> str | None:
    pattern = re.compile(rf"{label}\s+(" + "|".join(calendar.month_name[1:]) + r")\s+(\d{1,2}),?\s+(\d{4})", re.I)
    match = pattern.search(text)
    if not match:
        return None
    try:
        return date(int(match.group(3)), MONTHS[match.group(1).lower()], int(match.group(2))).isoformat()
    except ValueError:
        return None


def inspect_pdf(body: bytes, expected_date: str | None = None) -> tuple[dict, str]:
    from pypdf import PdfReader
    if not body.startswith(b"%PDF"):
        raise ValueError("PDF download lacks PDF signature")
    reader = PdfReader(io.BytesIO(body), strict=False)
    text = "\n".join(page.extract_text() or "" for page in reader.pages)
    as_of_date = parse_pdf_date(text, r"SELECTED\s+FCM\s+FINANCIAL\s+DATA\s+AS\s+OF")
    as_of_method = "standard_heading" if as_of_date else None
    if not as_of_date and expected_date:
        expected = date.fromisoformat(expected_date)
        textual_variants = {
            expected.strftime("%B %d, %Y"),
            expected.strftime("%B %-d, %Y"),
            expected.strftime("%m/%d/%Y"),
            expected.strftime("%-m/%-d/%Y"),
            expected.strftime("%m/%d/%y"),
            expected.strftime("%-m/%-d/%y"),
        }
        if any(value.lower() in text.lower() for value in textual_variants):
            as_of_date = expected_date
            as_of_method = "expected_date_found_in_pdf_text"
    update = re.search(r"(?:Web\s*Page|Webpage)\s+Update\s*[—-]\s*(\d+)", text, re.I)
    meta = reader.metadata or {}
    return ({
        "page_count": len(reader.pages), "text_characters": len(text),
        "as_of_date": as_of_date, "as_of_date_method": as_of_method,
        "reports_filed_by_date": parse_pdf_date(text, r"FROM\s+REPORTS\s+FILED\s+BY"),
        "reported_fcm_count": int(update.group(1)) if update else None,
        "creation_date_property": str(meta.get("/CreationDate")) if meta.get("/CreationDate") else None,
        "modification_date_property": str(meta.get("/ModDate")) if meta.get("/ModDate") else None,
        "per_report_publication_timestamp_found": False,
    }, text)


def compare_panels(samples: list[dict]) -> list[dict]:
    transitions = []
    ordered = sorted(samples, key=lambda x: x["report_date"])
    for previous, current in zip(ordered, ordered[1:]):
        old = set(previous["excel"]["firm_names"])
        new = set(current["excel"]["firm_names"])
        additions, deletions = sorted(new - old), sorted(old - new)
        possible, unmatched = [], set(additions)
        for old_name in deletions:
            candidates = [(difflib.SequenceMatcher(None, old_name, new_name).ratio(), new_name) for new_name in unmatched]
            if candidates:
                score, new_name = max(candidates)
                if score >= 0.90:
                    possible.append({"old_name": old_name, "new_name": new_name, "similarity": round(score, 4),
                                     "status": "UNVERIFIED_POSSIBLE_RENAME_NOT_ENTITY_LINK"})
                    unmatched.remove(new_name)
        transitions.append({
            "from": previous["report_date"], "to": current["report_date"],
            "previous_unique_names": len(old), "current_unique_names": len(new),
            "additions": len(additions), "deletions": len(deletions),
            "possible_rename_pairs": possible,
            "entity_continuity_status": "NOT_ESTABLISHED_WITHOUT_STABLE_IDENTIFIER",
        })
    return transitions


def header_metadata(headers: dict) -> dict:
    wanted = ("content-type", "content-length", "last-modified", "etag", "date")
    lower = {str(key).lower(): value for key, value in headers.items()}
    return {key: lower[key] for key in wanted if lower.get(key) is not None}


def inspect_sample(report_date: str, links: dict) -> dict:
    if not links.get("pdf") or not links.get("excel"):
        raise RuntimeError(f"Missing PDF or Excel link for {report_date}")
    pdf, xlsx = fetch_bytes(links["pdf"]), fetch_bytes(links["excel"])
    for kind, response in (("PDF", pdf), ("Excel", xlsx)):
        if response["status"] != 200:
            raise RuntimeError(f"{kind} for {report_date} returned HTTP {response['status']}")
    pdf_info, pdf_text = inspect_pdf(pdf["body"], report_date)
    try:
        excel_info = inspect_excel(xlsx["body"])
    except Exception as exc:
        content_type = header_metadata(xlsx["headers"]).get("content-type")
        raise RuntimeError(
            f"Excel inspection failed for {report_date}: url={xlsx['url']} "
            f"http_status={xlsx['status']} content_type={content_type!r} "
            f"first16={xlsx['body'][:16]!r}: {type(exc).__name__}: {exc}"
        ) from exc
    if pdf_info["as_of_date"] and pdf_info["as_of_date"] != report_date:
        raise RuntimeError(f"PDF as-of date mismatch: expected {report_date}, found {pdf_info['as_of_date']}")
    normalized_pdf = norm(pdf_text)
    names = excel_info["firm_names"]
    matches = sum(1 for name in names if name and name in normalized_pdf)
    excel_info["pdf_text_name_match_count"] = matches
    excel_info["pdf_text_name_match_fraction"] = round(matches / len(names), 4) if names else None
    return {
        "report_date": report_date,
        "pdf": {"url": links["pdf"], "http_status": pdf["status"], "bytes": len(pdf["body"]),
                "sha256": hashlib.sha256(pdf["body"]).hexdigest(), "headers": header_metadata(pdf["headers"]), **pdf_info},
        "excel": {"url": links["excel"], "http_status": xlsx["status"], "bytes": len(xlsx["body"]),
                  "sha256": hashlib.sha256(xlsx["body"]).hexdigest(), "headers": header_metadata(xlsx["headers"]), **excel_info},
    }


def run_preflight(provenance: dict) -> dict:
    result = {
        "source_screen_id": SOURCE_SCREEN_ID,
        "retrieved_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "execution_status": "ERROR", "source_acceptance": "NOT_ACCEPTED",
        "provenance": provenance,
        "sources": {"current_listing": CURRENT_URL, "historical_listing": HISTORICAL_URL, "field_definitions": FIELDS_URL},
        "reasons_not_accepted": [],
    }
    current, historical, fields = fetch_bytes(CURRENT_URL), fetch_bytes(HISTORICAL_URL), fetch_bytes(FIELDS_URL)
    for label, response in (("current listing", current), ("historical listing", historical), ("field definitions", fields)):
        if response["status"] != 200:
            raise RuntimeError(f"CFTC {label} returned HTTP {response['status']}")
    current_text = current["body"].decode("utf-8", "replace")
    historical_text = historical["body"].decode("utf-8", "replace")
    field_text = re.sub(r"<[^>]+>", " ", fields["body"].decode("utf-8", "replace"))
    current_list = parse_listing_html(current_text, current["url"])
    historical_list = parse_listing_html(historical_text, historical["url"])
    reports = dict(historical_list["reports"])
    overlap = sorted(set(reports) & set(current_list["reports"]))
    for day, links in current_list["reports"].items():
        reports[day] = links
    coverage = coverage_summary(reports)
    result["listing"] = {
        "current": {"http_status": current["status"], "sha256": hashlib.sha256(current["body"]).hexdigest(),
                    "headers": header_metadata(current["headers"]), "parsed_report_dates": len(current_list["reports"]),
                    "unresolved_links": len(current_list["unresolved_links"])},
        "historical": {"http_status": historical["status"], "sha256": hashlib.sha256(historical["body"]).hexdigest(),
                       "headers": header_metadata(historical["headers"]), "parsed_report_dates": len(historical_list["reports"]),
                       "unresolved_links": len(historical_list["unresolved_links"])},
        "overlapping_dates_between_listings": overlap, "coverage": coverage,
    }
    if not coverage["all_month_slots_present"]:
        result["reasons_not_accepted"].append("One or more expected monthly archive slots are missing")
    if not coverage["all_report_dates_have_pdf_and_excel"]:
        result["reasons_not_accepted"].append("One or more listed report dates lack a PDF or Excel link")
    result["listing"]["unresolved_nonreport_anchors"] = {
        "current": current_list["unresolved_links"],
        "historical": historical_list["unresolved_links"],
        "note": "Unpaired generic anchors do not invalidate coverage when every monthly report date has both PDF and Excel links."
    }

    current_lower = current_text.lower()
    field_lower = norm(field_text)
    timing = {
        "states_monthly_filing_within_17_business_days": "within 17 business days" in current_lower,
        "states_posting_target_within_12_business_days": "within 12 business days" in current_lower,
        "explicitly_says_posting_may_be_later": "occasionally may be added later" in current_lower,
        "states_no_revision_after_posting": "does not revise this information" in current_lower,
        "field_definition_page_http_status": fields["status"],
        "field_definition_page_sha256": hashlib.sha256(fields["body"]).hexdigest(),
        "field_definition_mentions_adjusted_net_capital": "adjusted net capital" in field_lower,
        "field_definition_mentions_excess_net_capital": "excess net capital" in field_lower,
        "exact_per_report_publication_timestamps": "NOT_FOUND_IN_OFFICIAL_LISTING_OR_FIELD_DEFINITION_PAGE",
        "point_in_time_availability": "NOT_ESTABLISHED",
    }
    result["official_timing_and_field_policy"] = timing
    if not timing["states_no_revision_after_posting"]:
        result["reasons_not_accepted"].append("Official no-revision-after-posting statement was not found")
    if timing["explicitly_says_posting_may_be_later"]:
        result["reasons_not_accepted"].append("The 12-business-day posting target may be exceeded; it is not a hard publication bound")
    result["reasons_not_accepted"].append("No exact per-report first-publication timestamp or authoritative historical release-time record was found")

    samples = []
    for report_date in SAMPLE_DATES:
        if report_date not in reports:
            raise RuntimeError(f"Required sample {report_date} is absent from both official listings")
        sample = inspect_sample(report_date, reports[report_date])
        samples.append(sample)
        if not sample["pdf"]["as_of_date"]:
            result["reasons_not_accepted"].append(f"PDF as-of date could not be extracted for {report_date}")
        if sample["excel"]["firm_row_count"] is None:
            result["reasons_not_accepted"].append(f"Firm-name/header row not identified for {report_date}")
        fraction = sample["excel"]["pdf_text_name_match_fraction"]
        if fraction is not None and fraction < 0.90:
            result["reasons_not_accepted"].append(f"PDF/Excel name reconciliation below 90% for {report_date}")

    result["samples"] = samples
    result["panel_transitions"] = compare_panels(samples)
    result["schema_consistency"] = {
        "sample_dates": [sample["report_date"] for sample in samples],
        "firm_panel_counts_are_after_dsro_or_numeric_row_filter": True,
        "unique_header_signatures": len({
            tuple(tuple(sheet["headers"]) for sheet in sample["excel"]["sheets"])
            for sample in samples
        }),
        "field_presence_by_sample": {
            sample["report_date"]: sample["excel"]["required_field_presence"] for sample in samples
        },
        "stable_entity_identifier_found": False,
        "entity_continuity": "NOT_ESTABLISHED",
        "registration_class_changes": "DESCRIPTIVE_COUNTS_ONLY",
    }
    result["source_acceptance"] = "NOT_ACCEPTED"
    result["execution_status"] = "COMPLETED"
    result["decision"] = (
        "Technical source preflight completed. The archive may support descriptive historical analysis, "
        "subject to schema and entity work, but point-in-time predictive acceptance remains blocked because "
        "exact per-report publication availability is not established."
    )
    return result


def execution_exit_code(result: dict) -> int:
    return 0 if result.get("execution_status") == "COMPLETED" else 1


def main() -> int:
    parser = argparse.ArgumentParser()
    for name in ("source-sha", "run-id", "source-comment-id", "source-control-pr", "source-actor", "output"):
        parser.add_argument("--" + name, required=True)
    args = parser.parse_args()
    provenance = {
        "source_sha": args.source_sha, "run_id": args.run_id,
        "source_comment_id": args.source_comment_id, "source_control_pr": args.source_control_pr,
        "source_actor": args.source_actor,
    }
    try:
        result = run_preflight(provenance)
    except Exception as exc:
        result = {
            "source_screen_id": SOURCE_SCREEN_ID,
            "retrieved_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "execution_status": "ERROR", "source_acceptance": "NOT_ACCEPTED",
            "provenance": provenance, "error": f"{type(exc).__name__}: {exc}",
        }
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2, sort_keys=True))
    return execution_exit_code(result)


if __name__ == "__main__":
    raise SystemExit(main())
