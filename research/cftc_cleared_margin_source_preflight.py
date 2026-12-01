#!/usr/bin/env python3
"""Read-only, bounded CFTC cleared-margin and Cboe VIX source preflight."""
from __future__ import annotations

import argparse
import calendar
import csv
import hashlib
import io
import json
import re
from datetime import date, datetime, timezone
from html.parser import HTMLParser
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urljoin, urlparse
from urllib.request import Request, urlopen

SOURCE_SCREEN_ID = "QFR-2026-12-01-CCP-MARGIN-VIX-01"
CFTC_INDEX_URL = "https://www.cftc.gov/MarketReports/ClearedMarginReports/index.htm"
CBOE_VIX_PAGE_URL = "https://www.cboe.com/tradable-products/vix/vix-historical-data"
CFTC_HOST = "www.cftc.gov"
CBOE_HOST = "cdn-api.cboe.com"
TIMEOUT_SECONDS = 25
MAX_BYTES = 60_000_000
MONTH_ABBR = {name.upper(): number for number, name in enumerate(calendar.month_abbr) if name}


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def sha256(body: bytes) -> str:
    return hashlib.sha256(body).hexdigest()


def safe_url(url: str, host: str, prefix: str) -> bool:
    parsed = urlparse(url)
    return (
        parsed.scheme == "https"
        and parsed.hostname == host
        and not parsed.username
        and not parsed.password
        and parsed.path.startswith(prefix)
    )


def fetch(url: str, host: str, prefix: str) -> dict:
    if not safe_url(url, host, prefix):
        raise ValueError(f"Refusing URL outside official allowlist: {url}")
    request = Request(url, headers={
        "User-Agent": "QFR-public-research/1.0 (read-only source feasibility)",
        "Accept": "text/html,application/pdf,application/vnd.openxmlformats-officedocument.spreadsheetml.sheet,text/csv,*/*",
    })
    try:
        with urlopen(request, timeout=TIMEOUT_SECONDS) as response:
            body = response.read(MAX_BYTES + 1)
            if len(body) > MAX_BYTES:
                raise RuntimeError(f"Response exceeded {MAX_BYTES} bytes")
            return {"status": response.status, "body": body, "url": response.geturl(),
                    "headers": dict(response.headers.items()), "retrieved_at_utc": utc_now()}
    except HTTPError as exc:
        return {"status": exc.code, "body": exc.read(MAX_BYTES + 1)[:MAX_BYTES],
                "url": url, "headers": dict(exc.headers.items()) if exc.headers else {},
                "retrieved_at_utc": utc_now()}
    except URLError as exc:
        raise RuntimeError(f"Network error for {url}: {exc}") from exc


class LinkParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.links = []
        self.href = None
        self.text = []

    def handle_starttag(self, tag, attrs):
        if tag.lower() == "a":
            self.href = dict(attrs).get("href")
            self.text = []

    def handle_data(self, data):
        if self.href is not None:
            self.text.append(data)

    def handle_endtag(self, tag):
        if tag.lower() == "a" and self.href is not None:
            self.links.append({"href": self.href, "text": " ".join(self.text).strip()})
            self.href, self.text = None, []


def report_month(url: str) -> str | None:
    name = urlparse(url).path.rsplit("/", 1)[-1]
    match = re.search(r"(?:_|-)(JAN|FEB|MAR|APR|MAY|JUN|JUL|AUG|SEP|OCT|NOV|DEC)(20\d{2})\.(?:xlsx|xls|pdf)$", name, re.I)
    if not match:
        return None
    return f"{int(match.group(2)):04d}-{MONTH_ABBR[match.group(1).upper()]:02d}"


def discover_reports(html: str) -> dict:
    parser = LinkParser()
    parser.feed(html)
    reports, rejected = {}, []
    for item in parser.links:
        label = item["text"].lower()
        kind = "pdf" if "pdf" in label else "excel" if "excel" in label else None
        if not kind:
            continue
        url = urljoin(CFTC_INDEX_URL, item["href"])
        if not safe_url(url, CFTC_HOST, "/sites/default/files/clearedmarginreports/"):
            rejected.append({"url": url, "kind": kind, "reason": "outside_official_archive_path"})
            continue
        month = report_month(url)
        if not month:
            rejected.append({"url": url, "kind": kind, "reason": "month_not_encoded_in_official_filename"})
            continue
        reports.setdefault(month, {"pdf": None, "excel": None})[kind] = url
    complete = {month: pair for month, pair in reports.items() if pair["pdf"] and pair["excel"]}
    return {
        "reports": complete,
        "incomplete_reports": {m: p for m, p in reports.items() if m not in complete},
        "rejected_links": rejected,
        "discovered_months": sorted(complete),
        "complete_monthly_pairs": len(complete),
        "historical_snapshot_coverage_established": False,
        "historical_snapshot_reason": "Current cumulative files are not proof of historical first-release snapshots or vintage preservation.",
    }


def parse_date(value):
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    if not isinstance(value, str):
        return None
    for fmt in ("%Y-%m-%d", "%m/%d/%Y", "%m/%d/%y", "%d-%b-%Y"):
        try:
            return datetime.strptime(value.strip(), fmt).date()
        except ValueError:
            pass
    return None


def inspect_workbook(body: bytes) -> dict:
    if not body.startswith(b"PK"):
        raise ValueError(f"Excel response lacks XLSX ZIP signature: {body[:16]!r}")
    from openpyxl import load_workbook
    wb = load_workbook(io.BytesIO(body), read_only=True, data_only=True)
    sheets, all_dates, anchors = [], set(), []
    anchor_specs = (
        ("CME CDS clearing exit", "2018-02", "2018-03", "2018-03-16"),
        ("Eurex IRS inclusion", "2019-12", "2020-01", "2020-01-01"),
        ("ICEU CDS clearing exit", "2023-09", "2023-10", "2023-10-27"),
    )
    component_fields = ("Total", "Futures", "CDS", "IRS", "Customer Futures",
                        "House Futures", "Customer CDS", "House CDS",
                        "Customer IRS", "House IRS")
    for ws in wb.worksheets:
        rows, nonempty, samples, columns = 0, 0, [], {}
        header = None
        dated_rows = {}
        for row in ws.iter_rows(values_only=True):
            rows += 1
            if any(value is not None for value in row):
                nonempty += 1
            if rows <= 8:
                samples.append([value.isoformat() if isinstance(value, (date, datetime)) else value
                                for value in row[:20]])
            if rows <= 12 and header is None:
                labels = [re.sub(r"\s+", " ", str(value or "")).strip().lower() for value in row]
                if labels and labels[0] in {"business date", "date", "report date"}:
                    header = [str(value or "").replace("\n", " ").strip() for value in row]
            for index, value in enumerate(row):
                parsed = parse_date(value)
                if parsed:
                    columns.setdefault(index, []).append(parsed.isoformat())
                    if header is not None and index == 0:
                        dated_rows[parsed.isoformat()] = row
        date_columns = []
        for index, values in sorted(columns.items()):
            unique = sorted(set(values))
            if len(unique) >= 3:
                date_columns.append({
                    "column_1based": index + 1, "date_cells": len(values),
                    "unique_dates": len(unique), "duplicates": len(values) - len(unique),
                    "first_date": unique[0], "last_date": unique[-1],
                    "unique_months": len({value[:7] for value in unique}),
                })
                all_dates.update(unique)
        coverage = None
        if dated_rows:
            unique_dates = sorted(dated_rows)
            actual_months = {value[:7] for value in unique_dates}
            first_y, first_m = map(int, unique_dates[0][:7].split("-"))
            last_y, last_m = map(int, unique_dates[-1][:7].split("-"))
            expected_months = []
            y, m = first_y, first_m
            while (y, m) <= (last_y, last_m):
                expected_months.append(f"{y:04d}-{m:02d}")
                m += 1
                if m == 13:
                    y, m = y + 1, 1
            coverage = {
                "unique_monthly_dates": len(unique_dates),
                "expected_month_slots": len(expected_months),
                "missing_months": sorted(set(expected_months) - actual_months),
                "duplicate_date_rows": sum(columns.get(0, []).count(x) - 1 for x in set(columns.get(0, []))),
                "first_date": unique_dates[0], "last_date": unique_dates[-1],
            }
            if header:
                field_indices = {re.sub(r"\s+", " ", name).strip().lower(): i for i, name in enumerate(header)}
                for label, before_month, after_month, event_date in anchor_specs:
                    before_date = next((x for x in unique_dates if x.startswith(before_month)), None)
                    after_date = next((x for x in unique_dates if x.startswith(after_month)), None)
                    if not before_date or not after_date:
                        anchors.append({"event": label, "event_date": event_date, "status": "ANCHOR_MONTH_MISSING"})
                        continue
                    before_row, after_row = dated_rows[before_date], dated_rows[after_date]
                    changes = []
                    for field in component_fields:
                        idx = field_indices.get(field.lower())
                        if idx is None or idx >= len(before_row) or idx >= len(after_row):
                            continue
                        before_value, after_value = before_row[idx], after_row[idx]
                        if isinstance(before_value, (int, float)) and isinstance(after_value, (int, float)):
                            changes.append({
                                "field": field, "before": before_value, "after": after_value,
                                "absolute_change": after_value - before_value,
                                "percent_change": (after_value / before_value - 1.0) if before_value else None,
                            })
                    anchors.append({
                        "event": label, "event_date": event_date,
                        "before_report_date": before_date, "after_report_date": after_date,
                        "component_changes": changes,
                        "interpretation": "DESCRIPTIVE_MONTHLY_CHANGE_NOT_CAUSAL_OR_ISOLATED_DCO_EFFECT",
                        "dco_effect_attribution": "NOT_IDENTIFIABLE_FROM_AGGREGATE_PANEL",
                    })
        sheets.append({
            "name": ws.title, "rows": rows, "nonempty_rows": nonempty,
            "date_columns": date_columns, "monthly_coverage": coverage,
            "header": header, "top_rows": samples,
        })
    created = wb.properties.created.isoformat() if wb.properties.created else None
    modified = wb.properties.modified.isoformat() if wb.properties.modified else None
    wb.close()
    ordered = sorted(all_dates)
    return {
        "format": "xlsx", "sheet_count": len(sheets), "sheets": sheets,
        "unique_dates_across_sheets": len(ordered),
        "first_date_across_sheets": ordered[0] if ordered else None,
        "last_date_across_sheets": ordered[-1] if ordered else None,
        "unique_months_across_sheets": len({x[:7] for x in ordered}),
        "composition_transition_anchors": anchors,
        "dco_level_breakdown_present": False,
        "unit_label_explicit_in_workbook": False,
        "created_property": created, "modified_property": modified,
        "property_warning": "Workbook properties are not evidence of first-publication availability or historical vintage.",
    }

def inspect_pdf(body: bytes) -> dict:
    if not body.startswith(b"%PDF"):
        raise ValueError("PDF response lacks PDF signature")
    from pypdf import PdfReader
    reader = PdfReader(io.BytesIO(body), strict=False)
    text = "\n".join(page.extract_text() or "" for page in reader.pages)
    normalized = re.sub(r"\s+", " ", text)
    dates = sorted(set(re.findall(r"\b(?:0?[1-9]|1[0-2])/(?:0?[1-9]|[12]\d|3[01])/20\d{2}\b", text)))
    notes = [phrase for phrase in (
        "All data are month-end", "Eurex included from",
        "exited its CDS clearing business", "Billiions",
    ) if phrase.lower() in normalized.lower()]
    return {"page_count": len(reader.pages), "text_characters": len(text),
            "date_tokens": dates[:40], "composition_unit_notes_found": notes,
            "billions_axis_label_found": "billiions" in normalized.lower() or "billions" in normalized.lower(),
            "text_preview": normalized[:1600]}


def inspect_vix_csv(text: str) -> dict:
    reader = csv.DictReader(io.StringIO(text.lstrip("\ufeff")))
    if not reader.fieldnames:
        raise ValueError("Cboe VIX CSV has no header")
    columns = {re.sub(r"[^a-z0-9]+", "", x.lower()): x for x in reader.fieldnames}
    date_key = next((columns[k] for k in columns if k in {"date", "pricedate"}), None)
    close_key = next((columns[k] for k in columns if k in {"close", "closingprice", "closevalue"}), None)
    if not date_key or not close_key:
        raise ValueError(f"Unrecognized VIX CSV schema: {reader.fieldnames}")
    dates, missing, invalid = [], 0, 0
    for row in reader:
        if not row or not any(str(v or "").strip() for v in row.values()):
            continue
        parsed = parse_date(row.get(date_key))
        if not parsed:
            invalid += 1
            continue
        dates.append(parsed.isoformat())
        value = (row.get(close_key) or "").strip().replace(",", "")
        if not value:
            missing += 1
        else:
            try:
                float(value)
            except ValueError:
                invalid += 1
    unique = sorted(set(dates))
    return {
        "columns": reader.fieldnames, "date_column": date_key, "close_column": close_key,
        "valid_date_rows": len(dates), "unique_dates": len(unique),
        "duplicate_date_rows": len(dates) - len(unique), "invalid_or_missing_values": invalid + missing,
        "first_date": unique[0] if unique else None, "last_date": unique[-1] if unique else None,
        "daily_closing_values": True, "exact_intraday_close_timestamp_stated_by_landing_page": False,
    }


def timing_assessment(text: str) -> dict:
    compact = re.sub(r"\s+", " ", text).lower()
    return {
        "general_ten_business_day_statement": bool(re.search(r"generally.{0,80}within ten business days", compact)),
        "posted_report_no_revision_statement": "once posted" in compact and "does not revise" in compact,
        "cumulative_history_from_december_2013_statement": "cumulative data from december 2013" in compact,
        "hard_historical_publication_bound_established": False,
        "status": "GENERAL_GUIDANCE_ONLY_NOT_A_VERIFIED_HARD_AVAILABILITY_BOUND",
    }


def response_metadata(response: dict) -> dict:
    headers = {str(key).lower(): value for key, value in response.get("headers", {}).items()}
    wanted = ("content-type", "content-length", "last-modified", "etag", "date")
    return {key: headers[key] for key in wanted if headers.get(key) is not None}


def run(args) -> dict:
    started = utc_now()
    index = fetch(CFTC_INDEX_URL, CFTC_HOST, "/MarketReports/ClearedMarginReports/")
    if index["status"] != 200:
        raise RuntimeError(f"CFTC index returned HTTP {index['status']}")
    html = index["body"].decode("utf-8", errors="replace")
    discovery = discover_reports(html)
    if not discovery["reports"]:
        raise RuntimeError("No official CFTC cleared-margin PDF/Excel pair found on the index")
    month = sorted(discovery["reports"])[-1]
    links = discovery["reports"][month]
    xlsx = fetch(links["excel"], CFTC_HOST, "/sites/default/files/clearedmarginreports/")
    pdf = fetch(links["pdf"], CFTC_HOST, "/sites/default/files/clearedmarginreports/")
    if xlsx["status"] != 200:
        raise RuntimeError(f"CFTC Excel returned HTTP {xlsx['status']}")
    if pdf["status"] != 200:
        raise RuntimeError(f"CFTC PDF returned HTTP {pdf['status']}")
    workbook = inspect_workbook(xlsx["body"])
    pdf_info = inspect_pdf(pdf["body"])

    cboe_page = fetch(CBOE_VIX_PAGE_URL, "www.cboe.com", "/tradable-products/vix/")
    if cboe_page["status"] != 200:
        raise RuntimeError(f"Cboe VIX landing page returned HTTP {cboe_page['status']}")
    parser = LinkParser()
    parser.feed(cboe_page["body"].decode("utf-8", errors="replace"))
    vix_links = []
    for item in parser.links:
        if "vix index data for 1990 to present" in item["text"].lower():
            url = urljoin(CBOE_VIX_PAGE_URL, item["href"])
            if safe_url(url, CBOE_HOST, "/api/global/us_indices/daily_prices/"):
                vix_links.append(url)
    if len(set(vix_links)) != 1:
        raise RuntimeError(f"Expected one official Cboe VIX history link; found {sorted(set(vix_links))}")
    vix = fetch(vix_links[0], CBOE_HOST, "/api/global/us_indices/daily_prices/")
    if vix["status"] != 200:
        raise RuntimeError(f"Cboe VIX CSV returned HTTP {vix['status']}")
    vix_info = inspect_vix_csv(vix["body"].decode("utf-8-sig", errors="replace"))
    index_text = re.sub(r"<[^>]+>", " ", html)
    timing = timing_assessment(index_text)
    blockers = [
        "The current official index does not establish a multi-month first-release snapshot archive; the cumulative workbook cannot substitute for historical vintages.",
        "The official page says reports are generally updated within ten business days, not that every historical report was available by a hard, verified timestamp.",
        "Strictly post-publication VIX target windows and the minimum 120 complete monthly origins cannot be accepted until historical vintages and publication timing are resolved.",
    ]
    if workbook["unique_dates_across_sheets"] == 0:
        blockers.append("No parseable date series was detected in the current workbook.")
    if vix_info["invalid_or_missing_values"] or vix_info["duplicate_date_rows"]:
        blockers.append("Cboe VIX history contains invalid/missing values or duplicate dates.")
    return {
        "schema_version": 1, "source_screen_id": SOURCE_SCREEN_ID,
        "execution_status": "COMPLETED", "source_acceptance": "NOT_ACCEPTED",
        "candidate_status": "IDEA_NOT_ADMITTED",
        "started_at_utc": started, "completed_at_utc": utc_now(),
        "provenance": {
            "source_sha": args.source_sha, "github_sha": args.github_sha,
            "run_id": args.run_id, "source_comment_id": args.source_comment_id,
            "source_control_pr": args.source_control_pr, "source_actor": args.source_actor,
        },
        "cftc": {
            "index_url": CFTC_INDEX_URL, "index_http_status": index["status"],
            "index_retrieved_at_utc": index["retrieved_at_utc"], "index_sha256": sha256(index["body"]),
            "index_response_metadata": response_metadata(index),
            "current_report_month": month, "report_discovery": discovery,
            "excel": {
                "url": xlsx["url"], "http_status": xlsx["status"],
                "retrieved_at_utc": xlsx["retrieved_at_utc"],
                "content_type": {k.lower(): v for k, v in xlsx["headers"].items()}.get("content-type"),
                "response_metadata": response_metadata(xlsx),
                "bytes": len(xlsx["body"]), "sha256": sha256(xlsx["body"]), "inspection": workbook,
            },
            "pdf": {
                "url": pdf["url"], "http_status": pdf["status"],
                "retrieved_at_utc": pdf["retrieved_at_utc"],
                "content_type": {k.lower(): v for k, v in pdf["headers"].items()}.get("content-type"),
                "response_metadata": response_metadata(pdf),
                "bytes": len(pdf["body"]), "sha256": sha256(pdf["body"]), "inspection": pdf_info,
            },
            "publication_timing": timing,
        },
        "cboe_vix": {
            "landing_page_url": CBOE_VIX_PAGE_URL, "csv_url": vix_links[0],
            "http_status": vix["status"], "retrieved_at_utc": vix["retrieved_at_utc"],
            "content_type": {k.lower(): v for k, v in vix["headers"].items()}.get("content-type"),
            "response_metadata": response_metadata(vix),
            "bytes": len(vix["body"]), "sha256": sha256(vix["body"]), "inspection": vix_info,
        },
        "target_alignment": {
            "target_definition": "next-21-session average of official Cboe VIX daily closing values",
            "strictly_post_publication_alignment_verified": False,
        },
        "source_acceptance_blockers": blockers
            + (["The workbook reports aggregate asset-class totals, not DCO-level components; the documented DCO composition changes cannot be isolated from this workbook."] if not workbook["dco_level_breakdown_present"] else [])
            + (["The workbook headers do not explicitly state units; the PDF chart axis uses billions, but the raw workbook unit mapping still needs a documented cross-check."] if not workbook["unit_label_explicit_in_workbook"] else [])
            + ["The VIX landing page identifies daily closing values but does not state an exact timestamp/time zone for each CSV close."],
        "model_fitted": False, "backtest_run": False, "ranking_changed": False,
        "raw_source_files_committed": False,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    for name in ("source-sha", "github-sha", "run-id", "source-comment-id", "source-control-pr", "source-actor"):
        parser.add_argument("--" + name, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    try:
        result = run(args)
    except Exception as exc:
        result = {
            "schema_version": 1, "source_screen_id": SOURCE_SCREEN_ID,
            "execution_status": "ERROR", "source_acceptance": "NOT_ACCEPTED",
            "completed_at_utc": utc_now(),
            "provenance": {key.replace("-", "_"): getattr(args, key.replace("-", "_"))
                           for key in ("source-sha", "github-sha", "run-id", "source-comment-id", "source-control-pr", "source-actor")},
            "error": {"type": type(exc).__name__, "message": str(exc)[:2000]},
            "model_fitted": False, "backtest_run": False,
        }
    args.output.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({
        "execution_status": result["execution_status"],
        "source_acceptance": result["source_acceptance"],
        "current_report_month": result.get("cftc", {}).get("current_report_month"),
        "monthly_pairs": result.get("cftc", {}).get("report_discovery", {}).get("complete_monthly_pairs"),
        "vix_unique_dates": result.get("cboe_vix", {}).get("inspection", {}).get("unique_dates"),
        "error": result.get("error"),
    }, indent=2))
    return 0 if result["execution_status"] == "COMPLETED" else 1


if __name__ == "__main__":
    raise SystemExit(main())
