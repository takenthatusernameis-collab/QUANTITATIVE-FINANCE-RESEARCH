#!/usr/bin/env python3
"""Bounded post-2018 FX ticket-panel feasibility screen for the CFTC Weekly Swaps Report archive."""
from __future__ import annotations
import argparse, hashlib, io, json, math, re, time
from collections import Counter
from datetime import date, datetime, timedelta, timezone
from html.parser import HTMLParser
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urljoin, urlparse
from urllib.request import Request, urlopen
try:
    from openpyxl import load_workbook
except ImportError:  # Installed by the task-specific source-preflight workflow.
    load_workbook = None

SOURCE_SCREEN_ID = "QFR-SOURCE-CFTC-WEEKLY-SWAPS-POST2018-FX-TICKETS-2026-12-02"
ARCHIVE_URL = "https://www.cftc.gov/MarketReports/SwapsReports/Archive/index.htm"
DICTIONARY_URL = "https://www.cftc.gov/MarketReports/SwapsReports/DataDictionary/index.htm"
NOTES_URL = "https://www.cftc.gov/MarketReports/SwapsReports/ExplanatoryNotes/index.htm"
RELEASE_SCHEDULE_URL = "https://www.cftc.gov/MarketReports/SwapsReports/ReleaseSchedule/index.htm"
USER_AGENT = "QFR-public-research/1.0 (https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH)"
MAX_ARCHIVE_BYTES = 8_000_000
MAX_WORKBOOK_BYTES = 25_000_000
TIMEOUT_SECONDS = 40
SAMPLE_TARGETS = ("2018-10-17", "2019-02-06", "2020-12-14", "2022-12-12", "2024-01-08", "2025-09-29", "2025-11-17", "2026-11-30")
EXPECTED_TERMS = ("gross notional", "dollar volume", "ticket volume", "cleared", "uncleared", "interest rate", "credit", "fx")


class ArchiveLinkParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.hrefs = []

    def handle_starttag(self, tag, attrs):
        if tag.lower() == "a":
            href = dict(attrs).get("href")
            if href:
                self.hrefs.append(href)


def fetch_bytes(url, *, max_bytes=MAX_ARCHIVE_BYTES):
    request = Request(url, headers={"User-Agent": USER_AGENT, "Accept": "text/html,application/vnd.openxmlformats-officedocument.spreadsheetml.sheet,*/*"})
    for attempt in range(3):
        try:
            with urlopen(request, timeout=TIMEOUT_SECONDS) as response:
                body = response.read(max_bytes + 1)
                if len(body) > max_bytes:
                    raise RuntimeError(f"response exceeds {max_bytes} byte limit: {url}")
                headers = {str(k).lower(): str(v) for k, v in response.headers.items()}
                return int(response.status), body, response.geturl(), headers
        except HTTPError as exc:
            body = exc.read(max_bytes + 1)[:max_bytes]
            if exc.code >= 500 and attempt < 2:
                time.sleep(attempt + 1)
                continue
            return int(exc.code), body, exc.geturl(), {str(k).lower(): str(v) for k, v in exc.headers.items()}
        except URLError as exc:
            if attempt < 2:
                time.sleep(attempt + 1)
                continue
            raise RuntimeError(f"network error for {url}: {exc}") from exc
    raise RuntimeError(f"bounded retries exhausted for {url}")


def parse_archive_links(html, archive_url=ARCHIVE_URL):
    parser = ArchiveLinkParser()
    parser.feed(html)
    links, duplicate_dates = {}, []
    rejected_hosts = invalid_dates = 0
    for href in parser.hrefs:
        absolute = urljoin(archive_url, href)
        parsed = urlparse(absolute)
        if parsed.hostname not in {"www.cftc.gov", "cftc.gov"}:
            rejected_hosts += 1
            continue
        match = re.search(r"CFTC_Swaps_Report_(\d{2})_(\d{2})_(\d{4})\.xlsx$", parsed.path, flags=re.IGNORECASE)
        if not match:
            continue
        try:
            report_date = date(int(match.group(3)), int(match.group(1)), int(match.group(2))).isoformat()
        except ValueError:
            invalid_dates += 1
            continue
        if report_date in links:
            if links[report_date] != absolute:
                duplicate_dates.append(report_date)
            continue
        links[report_date] = absolute
    return dict(sorted(links.items())), {
        "anchor_count": len(parser.hrefs),
        "unique_report_dates": len(links),
        "duplicate_date_conflicts": sorted(set(duplicate_dates)),
        "rejected_non_cftc_hosts": rejected_hosts,
        "invalid_filename_dates": invalid_dates,
    }


def select_sample_reports(links, targets=SAMPLE_TARGETS):
    available = sorted(date.fromisoformat(value) for value in links)
    if not available:
        return []
    chosen = {}
    for target_text in targets:
        target = date.fromisoformat(target_text)
        candidate = min(available, key=lambda value: (abs((value - target).days), value))
        if abs((candidate - target).days) <= 21:
            key = candidate.isoformat()
            chosen[key] = {"publication_date": key, "url": links[key], "requested_anchor": target_text}
    latest = available[-1].isoformat()
    earliest_post_2018 = next((value.isoformat() for value in available if value >= date(2018, 10, 17)), None)
    for value, anchor in ((latest, "latest_available"), (earliest_post_2018, "post_2018_fx_regime_start")):
        if value:
            chosen.setdefault(value, {"publication_date": value, "url": links[value], "requested_anchor": anchor})
    return [chosen[key] for key in sorted(chosen)]


def parse_date_cell(value):
    if isinstance(value, datetime):
        return value.date().isoformat()
    if isinstance(value, date):
        return value.isoformat()
    if isinstance(value, str):
        text = value.strip()
        for fmt in ("%m/%d/%Y", "%m/%d/%y", "%Y-%m-%d"):
            try:
                return datetime.strptime(text, fmt).date().isoformat()
            except ValueError:
                pass
    return None


def expected_reporting_period_end(publication_date):
    """Return the report period under the observed Wednesday- or Monday-publication schedule.

    Historical Wednesday releases cover the Friday 12 days before the nominal
    Wednesday release; a Thursday holiday delay retains that same nominal date.
    The current Monday schedule covers the Friday 17 days before the nominal
    Monday release; a Tuesday holiday delay retains that same nominal date.
    Other publication weekdays are deliberately unclassified.
    """
    publication = date.fromisoformat(publication_date) if isinstance(publication_date, str) else publication_date
    weekday = publication.weekday()
    if weekday == 0:  # Monday schedule
        nominal_publication = publication
        lag_days = 17
    elif weekday == 1:  # Monday schedule delayed one day
        nominal_publication = publication - timedelta(days=1)
        lag_days = 17
    elif weekday == 2:  # Historical Wednesday schedule
        nominal_publication = publication
        lag_days = 12
    elif weekday == 3:  # Wednesday schedule delayed one day
        nominal_publication = publication - timedelta(days=1)
        lag_days = 12
    else:
        return None
    return nominal_publication - timedelta(days=lag_days)


def find_label_value(sheet, label):
    wanted = label.lower()
    max_rows = min(sheet.max_row or 0, 30)
    max_columns = min(sheet.max_column or 0, 12)
    for row_index, row in enumerate(sheet.iter_rows(max_row=max_rows, max_col=max_columns), start=1):
        for index, cell in enumerate(row):
            if not isinstance(cell.value, str) or wanted not in cell.value.lower():
                continue
            for candidate in row[index + 1:]:
                if candidate.value is None:
                    continue
                parsed = parse_date_cell(candidate.value)
                return parsed or str(candidate.value).strip()
            for down in sheet.iter_rows(
                min_row=row_index + 1,
                max_row=min(row_index + 3, max_rows),
                min_col=cell.column,
                max_col=cell.column,
            ):
                candidate = down[0]
                if candidate.value is None:
                    continue
                parsed = parse_date_cell(candidate.value)
                return parsed or str(candidate.value).strip()
    return None


def numeric_cell(value):
    if isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        number = float(value)
        return number if math.isfinite(number) else None
    if isinstance(value, str):
        cleaned = value.replace(",", "").strip()
        if not cleaned:
            return None
        try:
            number = float(cleaned)
        except ValueError:
            return None
        return number if math.isfinite(number) else None
    return None


def extract_fx_ticket_panel(sheet, reporting_period):
    """Validate the five-week FX ticket-count panel in All Swaps worksheet 3."""
    errors = []
    if sheet is None:
        return {"valid": False, "errors": ["worksheet 3 (Ticket Volume by Cleared Status) is missing"]}
    max_rows = min(sheet.max_row or 0, 20)
    max_columns = min(sheet.max_column or 0, 8)
    rows = [list(row) for row in sheet.iter_rows(max_row=max_rows, max_col=max_columns, values_only=True)]
    header_candidates = []
    for row_index, row in enumerate(rows):
        parsed = [(column_index, parse_date_cell(value)) for column_index, value in enumerate(row)]
        date_cells = [(column_index, value) for column_index, value in parsed if value]
        if len(date_cells) >= 5:
            header_candidates.append((row_index, date_cells))
    if not header_candidates:
        return {"valid": False, "errors": ["five weekly date headers were not found"]}
    header_row, date_cells = max(header_candidates, key=lambda item: len(item[1]))
    date_cells = date_cells[-5:]
    dates = [value for _, value in date_cells]
    if len(dates) != 5:
        errors.append("ticket panel does not contain exactly five weekly dates")
    if any(value.weekday() != 4 for value in dates):
        errors.append("ticket-panel dates must be Friday reporting-period ends")
    if any((dates[index] - dates[index - 1]).days != 7 for index in range(1, len(dates))):
        errors.append("ticket-panel dates must be consecutive seven-day periods")
    reporting_period_date = parse_date_cell(reporting_period) if reporting_period else None
    if reporting_period_date and dates and dates[-1] != reporting_period_date:
        errors.append("latest ticket-panel date does not match the workbook Reporting Period As Of field")

    fx_row = next(
        (
            index for index, row in enumerate(rows)
            if row and isinstance(row[0], str) and row[0].strip().lower().startswith("total fx")
        ),
        None,
    )
    if fx_row is None:
        return {
            "valid": False,
            "errors": errors + ["Total FX row is missing from worksheet 3"],
            "header_row_1based": header_row + 1,
            "dates": [value.isoformat() for value in dates],
        }

    def following_row(label):
        for index in range(fx_row + 1, min(fx_row + 4, len(rows))):
            row = rows[index]
            if row and isinstance(row[0], str) and row[0].strip().lower().startswith(label):
                return index
        return None

    cleared_row = following_row("cleared")
    uncleared_row = following_row("uncleared")
    if cleared_row is None or uncleared_row is None:
        return {
            "valid": False,
            "errors": errors + ["Cleared and/or Uncleared FX rows are missing"],
            "header_row_1based": header_row + 1,
            "total_fx_row_1based": fx_row + 1,
            "dates": [value.isoformat() for value in dates],
        }

    columns = [column_index for column_index, _ in date_cells]
    total_values = [numeric_cell(rows[fx_row][column]) for column in columns]
    cleared_values = [numeric_cell(rows[cleared_row][column]) for column in columns]
    uncleared_values = [numeric_cell(rows[uncleared_row][column]) for column in columns]
    if any(value is None for series in (total_values, cleared_values, uncleared_values) for value in series):
        errors.append("one or more FX ticket-count cells are missing, non-numeric or non-finite")
    if any(value is not None and value <= 0 for value in total_values):
        errors.append("total FX ticket counts must be strictly positive")
    if any(value is not None and value < 0 for series in (cleared_values, uncleared_values) for value in series):
        errors.append("cleared and uncleared FX ticket counts must be non-negative")

    identity_errors = []
    if all(value is not None for series in (total_values, cleared_values, uncleared_values) for value in series):
        identity_errors = [
            abs(total - cleared - uncleared)
            for total, cleared, uncleared in zip(total_values, cleared_values, uncleared_values)
        ]
        if max(identity_errors, default=0) > 1:
            errors.append("cleared plus uncleared ticket counts do not reconcile to Total FX within one ticket")
    max_identity_error = max(identity_errors, default=None)
    shares = [
        uncleared / total if total and uncleared is not None else None
        for total, uncleared in zip(total_values, uncleared_values)
    ]
    return {
        "valid": not errors,
        "errors": errors,
        "sheet": str(sheet.title),
        "header_row_1based": header_row + 1,
        "total_fx_row_1based": fx_row + 1,
        "cleared_fx_row_1based": cleared_row + 1,
        "uncleared_fx_row_1based": uncleared_row + 1,
        "dates": [value.isoformat() for value in dates],
        "total_fx_ticket_count": total_values,
        "cleared_fx_ticket_count": cleared_values,
        "uncleared_fx_ticket_count": uncleared_values,
        "uncleared_share": shares,
        "max_cleared_plus_uncleared_error": max_identity_error,
        "latest_period_matches_reporting_period": bool(reporting_period_date and dates and dates[-1] == reporting_period_date),
    }


def summarize_workbook(raw, publication_date, url):
    if not raw.startswith(b"PK"):
        raise ValueError(f"download is not an XLSX/ZIP payload for {publication_date}")
    if load_workbook is None:
        raise RuntimeError("openpyxl is required for XLSX inspection; install the pinned task-specific dependency")
    workbook = load_workbook(io.BytesIO(raw), read_only=True, data_only=True)
    sheet_summaries, text_parts, date_values = [], [], []
    for sheet in workbook.worksheets:
        nonempty_cells = nonempty_rows = 0
        top_text = []
        scan_rows, scan_columns = min(sheet.max_row or 0, 10000), min(sheet.max_column or 0, 60)
        for row_index, row in enumerate(sheet.iter_rows(max_row=scan_rows, max_col=scan_columns), start=1):
            row_nonempty = False
            for cell in row:
                value = cell.value
                if value is None:
                    continue
                row_nonempty = True
                nonempty_cells += 1
                parsed_date = parse_date_cell(value)
                if parsed_date:
                    date_values.append(parsed_date)
                if isinstance(value, str):
                    cleaned = re.sub(r"\s+", " ", value).strip()
                    if cleaned:
                        text_parts.append(cleaned)
                        if row_index <= 100 and len(top_text) < 200:
                            top_text.append(cleaned[:160])
            if row_nonempty:
                nonempty_rows += 1
        sheet_summaries.append({
            "name": sheet.title, "max_row": sheet.max_row, "max_column": sheet.max_column,
            "scan_truncated": (sheet.max_row or 0) > 10000 or (sheet.max_column or 0) > 60,
            "nonempty_rows_scanned": nonempty_rows, "nonempty_cells_scanned": nonempty_cells,
            "top_text": top_text,
        })
    toc = next((sheet for sheet in workbook.worksheets if sheet.title.lower() == "table of contents"), None)
    release_date = find_label_value(toc, "release date") if toc else None
    reporting_period = find_label_value(toc, "reporting period as of") if toc else None
    ticket_sheet = next((sheet for sheet in workbook.worksheets if str(sheet.title).strip() == "3"), None)
    fx_ticket_panel = extract_fx_ticket_panel(ticket_sheet, reporting_period)
    workbook.close()
    all_text = " ".join(text_parts).lower()
    terms_found = [term for term in EXPECTED_TERMS if term in all_text]
    toc_text = next((item["top_text"] for item in sheet_summaries if item["name"].lower() == "table of contents"), [])
    table_titles = [value for value in toc_text if re.match(r"^\d+\.", value)]
    expected_period_date = expected_reporting_period_end(publication_date)
    expected_period = expected_period_date.isoformat() if expected_period_date else None
    publication = date.fromisoformat(publication_date)
    expected_rule = (
        "Friday 17 days before nominal Monday publication"
        if publication.weekday() in (0, 1)
        else "Friday 12 days before nominal Wednesday publication"
        if publication.weekday() in (2, 3)
        else "unclassified publication weekday"
    )
    return {
        "publication_date": publication_date,
        "publication_weekday": publication.strftime("%A"),
        "expected_reporting_period_rule": expected_rule,
        "expected_reporting_period_week_ending_under_documented_rule": expected_period,
        "release_date_in_workbook": release_date,
        "reporting_period_as_of_in_workbook": reporting_period,
        "release_date_matches_archive_label": release_date == publication_date,
        "reporting_period_matches_expected": expected_period is not None and reporting_period == expected_period,
        "table_of_contents_titles": table_titles,
        "table_of_contents_title_count": len(table_titles),
        "url": url, "bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest(),
        "sheet_count": len(sheet_summaries), "sheets": sheet_summaries,
        "expected_terms_found": terms_found,
        "expected_terms_missing": [term for term in EXPECTED_TERMS if term not in terms_found],
        "fx_ticket_panel": fx_ticket_panel,
        "workbook_date_cells": {
            "count": len(date_values),
            "minimum": min(date_values) if date_values else None,
            "maximum": max(date_values) if date_values else None,
        },
    }


def run_preflight(fetcher=fetch_bytes, retrieved_at=None, provenance=None):
    now = retrieved_at or datetime.now(timezone.utc)
    result = {
        "source_screen_id": SOURCE_SCREEN_ID,
        "retrieved_at_utc": now.astimezone(timezone.utc).isoformat(timespec="seconds"),
        "provenance": provenance or {},
        "execution_status": "COMPLETED", "source_acceptance": "NOT_ACCEPTED",
        "archive_url": ARCHIVE_URL,
        "documentation_urls": {"data_dictionary": DICTIONARY_URL, "explanatory_notes": NOTES_URL},
        "source_semantics": {
            "publication_schedule": "The current schedule is Monday 15:30 America/New_York. The official archive shows historical Wednesday publications through 2020-12-02 and Monday publications from 2020-12-14; one-day holiday delays are possible.",
            "reporting_period": "Historical nominal Wednesday releases use the Friday 12 days before publication; current nominal Monday releases use the Friday 17 days before publication. A one-day holiday delay retains the nominal schedule date.",
            "gross_notional": "Market-facing active swaps outstanding at the end of the reporting period.",
            "transaction_volume": "New market-facing trade events reported during the one-week reporting period.",
            "cleared_counting": "Cleared transactions count one of the two post-clearing swaps.",
            "participant_types": "Registered swap dealers/major swap participants versus Others; the current registration list is used and prior editions are not retroactively updated for new registrations.",
            "coverage": "Data from currently active CFTC-registered SDRs; coverage can change as SDR participation changes.",
            "archive_versions": "The archive includes proposed and current report versions. CFTC says the proposed version began in 2012 using voluntary submissions and external sources rather than SDR data; SDR reporting began on 2013-01-01 and was incorporated into current reports in phases. Do not concatenate versions without an explicit, verified boundary.",
        },
        "archive": {}, "documentation": {}, "sample_reports": [],
        "limitations": [
            "The 2.5-week reporting-period lag makes the signal materially stale at publication; any hypothesis must use publication date as the information time and forecast only after publication.",
            "The archive stores previous publication files, but the source's full revision/immutability policy has not been independently established.",
            "Historical methodology breaks require regime-aware feature construction: 2015-10-28 asset-class coverage changes; 2018-06-27 interest-rate-swap tenor methodology change; 2018-10-17 FX swaps added.",
            "The archive includes proposed and current report versions; the proposed version used voluntary submissions and external sources rather than SDR data, so the full archive is not one homogeneous series.",
            "The CFTC report covers market-facing swaps reported to participating SDRs, not the entire global OTC swaps market.",
            "The workbook Release Date and Reporting Period As Of fields are captured; exact first-public timestamp is still not established for every historical release, so any future model must use a conservative availability buffer.",
            "The archive's publication-date filenames are compared with the workbook Release Date field; holiday and emergency release exceptions remain subject to a separate availability audit.",
            "No target-market data, model, backtest, or trading strategy is evaluated by this source-only screen.",
        ],
        "acceptance_checks": {}, "errors": [],
    }
    try:
        status, archive_raw, final_url, headers = fetcher(ARCHIVE_URL, max_bytes=MAX_ARCHIVE_BYTES)
        if status != 200 or not archive_raw:
            raise RuntimeError(f"CFTC archive HTTP {status} or empty response")
        links, link_stats = parse_archive_links(archive_raw.decode("utf-8", errors="replace"), final_url)
        if len(links) < 100:
            raise RuntimeError(f"unexpectedly small archive link set: {len(links)}")
        archive_dates = [date.fromisoformat(value) for value in links]
        latest = archive_dates[-1]
        year_counts = Counter(value.year for value in archive_dates)
        result["archive"] = {
            "http_status": status, "final_url": final_url, "content_type": headers.get("content-type"),
            "bytes": len(archive_raw), "sha256": hashlib.sha256(archive_raw).hexdigest(),
            "first_publication_date": min(links), "latest_publication_date": max(links),
            "latest_publication_age_days": (now.date() - latest).days,
            "report_file_count": len(links),
            "report_files_by_year": {str(key): year_counts[key] for key in sorted(year_counts)},
            "post_2018_10_17_report_count": sum(value >= "2018-10-17" for value in links),
            "post_2022_12_09_report_count": sum(value >= "2022-12-09" for value in links),
            "maximum_gap_days": max(((right - left).days for left, right in zip(archive_dates, archive_dates[1:])), default=0),
            "largest_gap": (
                {
                    "from_date": max(zip(archive_dates, archive_dates[1:]), key=lambda pair: (pair[1] - pair[0]).days)[0].isoformat(),
                    "to_date": max(zip(archive_dates, archive_dates[1:]), key=lambda pair: (pair[1] - pair[0]).days)[1].isoformat(),
                    "days": max((right - left).days for left, right in zip(archive_dates, archive_dates[1:])),
                } if len(archive_dates) > 1 else None
            ),
            **link_stats,
        }
        result["acceptance_checks"].update({
            "archive_http_200": True,
            "archive_has_at_least_100_reports": len(links) >= 100,
            "archive_has_post_2018_reports": any(value >= "2018-10-17" for value in links),
            "archive_has_post_2022_methodology_reports": any(value >= "2022-12-09" for value in links),
        })
        for label, doc_url in (("data_dictionary", DICTIONARY_URL), ("explanatory_notes", NOTES_URL)):
            doc_status, doc_raw, doc_final_url, doc_headers = fetcher(doc_url, max_bytes=MAX_ARCHIVE_BYTES)
            if doc_status != 200 or not doc_raw:
                raise RuntimeError(f"CFTC {label} HTTP {doc_status} or empty response")
            result["documentation"][label] = {
                "http_status": doc_status, "final_url": doc_final_url,
                "content_type": doc_headers.get("content-type"), "bytes": len(doc_raw),
                "sha256": hashlib.sha256(doc_raw).hexdigest(),
            }
        samples = select_sample_reports(links)
        if len(samples) < 5:
            raise RuntimeError(f"fewer than five representative archived reports selected: {len(samples)}")
        for sample in samples:
            report_status, report_raw, report_final_url, report_headers = fetcher(sample["url"], max_bytes=MAX_WORKBOOK_BYTES)
            if report_status != 200:
                raise RuntimeError(f"archived workbook HTTP {report_status} for {sample['publication_date']}")
            summary = summarize_workbook(report_raw, sample["publication_date"], report_final_url)
            summary["content_type"] = report_headers.get("content-type")
            summary["requested_anchor"] = sample["requested_anchor"]
            result["sample_reports"].append(summary)
        result["acceptance_checks"].update({
            "documentation_pages_http_200": len(result["documentation"]) == 2,
            "at_least_five_archived_workbooks_parsed": len(result["sample_reports"]) >= 5,
            "all_sample_workbooks_have_sheets": all(item["sheet_count"] > 0 for item in result["sample_reports"]),
            "all_sample_workbooks_have_expected_terms": all(len(item["expected_terms_found"]) >= 5 for item in result["sample_reports"]),
            "all_sample_release_dates_match_archive_labels": all(item["release_date_matches_archive_label"] for item in result["sample_reports"]),
            "all_sample_reporting_periods_match_documented_rule": all(item["reporting_period_matches_expected"] for item in result["sample_reports"]),
            "all_sample_reports_have_table_titles": all(item["table_of_contents_title_count"] > 0 for item in result["sample_reports"]),
            "archive_date_keys_unique": not result["archive"]["duplicate_date_conflicts"],
        })
        result["source_acceptance"] = "NOT_ACCEPTED"
    except Exception as exc:
        result["execution_status"] = "ERROR"
        result["source_acceptance"] = "NOT_ACCEPTED"
        result["errors"].append(f"{type(exc).__name__}: {exc}")
    return result


def execution_exit_code(result):
    return 0 if result.get("execution_status") == "COMPLETED" else 1


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--source-sha", required=True)
    parser.add_argument("--source-comment-id", required=True)
    parser.add_argument("--source-control-pr", required=True)
    parser.add_argument("--source-actor", required=True)
    args = parser.parse_args()
    provenance = {
        "source_sha": args.source_sha, "source_comment_id": args.source_comment_id,
        "source_control_pr": args.source_control_pr, "source_actor": args.source_actor,
    }
    result = run_preflight(provenance=provenance)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({
        "execution_status": result["execution_status"], "source_acceptance": result["source_acceptance"],
        "report_file_count": result.get("archive", {}).get("report_file_count"),
        "sample_count": len(result.get("sample_reports", [])), "errors": result["errors"],
    }, sort_keys=True))
    return execution_exit_code(result)


if __name__ == "__main__":
    raise SystemExit(main())
