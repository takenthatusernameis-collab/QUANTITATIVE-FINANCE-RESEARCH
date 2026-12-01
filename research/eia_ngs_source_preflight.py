#!/usr/bin/env python3
"""Bounded, metadata-only feasibility screen for EIA weekly gas storage and Henry Hub spot prices."""
from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import math
import re
import time
from collections import Counter
from datetime import date, datetime, timedelta, timezone
from html.parser import HTMLParser
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

try:
    import xlrd
except ImportError:  # Installed by the task-specific source-preflight workflow.
    xlrd = None

SOURCE_SCREEN_ID = "QFR-SOURCE-EIA-WNGSR-REGIONAL-STORAGE-2026-12-01"
USER_AGENT = "QFR-public-research/1.0 (https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH)"
URLS = {
    "current_release_csv": "https://ir.eia.gov/ngs/wngsr.csv",
    "history_xls": "https://ir.eia.gov/ngs/ngshistory.xls",
    "revision_history_xls": "https://ir.eia.gov/ngs/revisions.xls",
    "sampling_variability_xls": "https://ir.eia.gov/ngs/cvhistory.xls",
    "schedule_html": "https://ir.eia.gov/ngs/schedule.html",
    "revision_policy_html": "https://ir.eia.gov/ngs/revisions.html",
    "methodology_html": "https://ir.eia.gov/ngs/methodology.html",
    "sample_reselection_2024_html": "https://ir.eia.gov/ngs/samplechanges2024.html",
    "spot_prices_html": "https://www.eia.gov/dnav/ng/hist/rngwhhdD.htm",
    "spot_series_html": "https://www.eia.gov/dnav/ng/ng_pri_fut_s1_d.htm",
}
MAX_BYTES = 30_000_000
TIMEOUT_SECONDS = 35
DATE_FORMATS = (
    "%Y-%m-%d", "%m/%d/%Y", "%m/%d/%y", "%d-%b-%Y", "%d-%b-%y",
    "%b %d, %Y", "%B %d, %Y", "%Y-%m-%d %H:%M:%S",
)
MONTHS = {name.lower(): number for number, name in enumerate(
    ("", "Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
) if name}


def fetch_bytes(url: str, *, max_bytes: int = MAX_BYTES):
    request = Request(url, headers={
        "User-Agent": USER_AGENT,
        "Accept": "text/html,text/csv,application/vnd.ms-excel,*/*",
    })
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


def parse_date_text(value):
    if isinstance(value, datetime):
        return value.date().isoformat()
    if isinstance(value, date):
        return value.isoformat()
    if not isinstance(value, str):
        return None
    text = re.sub(r"\s+", " ", value.strip())
    for fmt in DATE_FORMATS:
        try:
            return datetime.strptime(text, fmt).date().isoformat()
        except ValueError:
            pass
    return None


class TableRowParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.rows = []
        self._row = None
        self._cell = None

    def handle_starttag(self, tag, attrs):
        tag = tag.lower()
        if tag == "tr":
            self._row = []
        elif tag in ("td", "th") and self._row is not None:
            self._cell = []

    def handle_data(self, data):
        if self._cell is not None:
            self._cell.append(data)

    def handle_endtag(self, tag):
        tag = tag.lower()
        if tag in ("td", "th") and self._cell is not None and self._row is not None:
            self._row.append(re.sub(r"\s+", " ", "".join(self._cell)).strip())
            self._cell = None
        elif tag == "tr" and self._row is not None:
            if self._row:
                self.rows.append(self._row)
            self._row = None
            self._cell = None


def parse_wngsr_csv(raw: bytes):
    text = raw.decode("utf-8-sig", errors="strict")
    match = re.search(
        r"Released:\s*(.+?)\s+for the Week Ending\s+([^\"\r\n]+)",
        text, re.IGNORECASE,
    )
    if not match:
        raise ValueError("current WNGSR CSV does not expose a parseable release timestamp and week-ending date")
    release_text = re.sub(r"\s*\(eastern time\)\s*$", "", match.group(1).strip(), flags=re.IGNORECASE)
    release_text = release_text.replace("a.m.", "AM").replace("p.m.", "PM").replace("A.M.", "AM").replace("P.M.", "PM")
    release_dt = None
    for fmt in ("%B %d, %Y at %I:%M %p", "%b %d, %Y at %I:%M %p"):
        try:
            release_dt = datetime.strptime(release_text, fmt)
            break
        except ValueError:
            pass
    if release_dt is None:
        raise ValueError(f"unrecognized WNGSR release timestamp: {release_text!r}")
    week_end = parse_date_text(match.group(2).strip())
    if not week_end:
        raise ValueError(f"unrecognized WNGSR week-ending date: {match.group(2)!r}")
    rows = list(csv.reader(io.StringIO(text)))
    known_regions = {"east", "midwest", "mountain", "pacific", "south central", "salt", "nonsalt", "total"}
    regions = []
    for row in rows:
        if row and row[0].strip().lower() in known_regions:
            regions.append(row[0].strip())
    return {
        "release_timestamp_local": release_dt.isoformat(timespec="minutes"),
        "release_timezone": "America/New_York",
        "week_ending": week_end,
        "region_rows": regions,
        "region_row_count": len(regions),
        "bytes": len(raw),
        "sha256": hashlib.sha256(raw).hexdigest(),
    }


def parse_spot_prices_html(raw: bytes, *, min_observations: int = 100):
    html = raw.decode("utf-8", errors="replace")
    parser = TableRowParser()
    parser.feed(html)
    pattern = re.compile(r"^(\d{4})\s+([A-Za-z]{3})-\s*(\d{1,2})\s+to\s+[A-Za-z]{3}-\s*(\d{1,2})$")
    observations = []
    for row in parser.rows:
        if len(row) < 6:
            continue
        label = row[0].replace("\xa0", " ").strip()
        match = pattern.match(label)
        if not match:
            continue
        year, month_name, first_day, last_day = match.groups()
        month = MONTHS.get(month_name.lower())
        if month is None:
            continue
        start = date(int(year), month, int(first_day))
        end = start + timedelta(days=4)
        if end.day != int(last_day):
            end_month = start.month + 1 if start.month < 12 else 1
            end_year = start.year if start.month < 12 else start.year + 1
            end = date(end_year, end_month, int(last_day))
        for offset, raw_value in enumerate(row[1:6]):
            value_text = raw_value.replace(",", "").strip()
            if not value_text or value_text in {"-", "--", "NA", "W"}:
                continue
            try:
                value = float(value_text)
            except ValueError:
                continue
            if value <= 0 or not math.isfinite(value):
                raise ValueError(f"invalid Henry Hub spot price on {start + timedelta(days=offset)}")
            day = start + timedelta(days=offset)
            if day <= end:
                observations.append((day.isoformat(), value))
    observations.sort()
    dates = [item[0] for item in observations]
    if len(dates) != len(set(dates)):
        raise ValueError("Henry Hub spot-price page contains duplicate daily observations")
    if len(observations) < min_observations:
        raise ValueError(f"Henry Hub spot-price parser found too few observations: {len(observations)}")
    return {
        "observation_count": len(observations),
        "first_date": dates[0],
        "last_date": dates[-1],
        "duplicate_dates": 0,
        "nonpositive_values": 0,
        "bytes": len(raw),
        "sha256": hashlib.sha256(raw).hexdigest(),
        "target_source_note": "EIA daily Henry Hub spot series; EIA definitions page identifies Refinitiv as the spot-price source.",
    }


def summarize_xls(raw: bytes, label: str):
    if xlrd is None:
        raise RuntimeError("xlrd==2.0.2 is required for legacy XLS inspection")
    if not raw or raw[:8].startswith(b"<!DOCTYP") or raw[:8].startswith(b"<html"):
        raise ValueError(f"{label} download is not an XLS workbook")
    book = xlrd.open_workbook(file_contents=raw, on_demand=True)
    sheet_summaries = []
    all_dates = []
    keyword_counts = Counter()
    for sheet in book.sheets():
        headers = []
        rows_to_scan = min(sheet.nrows, 30000)
        columns_to_scan = min(sheet.ncols, 40)
        nonempty_rows = 0
        for row_index in range(rows_to_scan):
            values = []
            row_nonempty = False
            for col_index in range(columns_to_scan):
                value = sheet.cell_value(row_index, col_index)
                if value in ("", None):
                    values.append("")
                    continue
                row_nonempty = True
                text = str(value).strip()
                values.append(text[:120])
                if isinstance(value, str):
                    lower = value.lower()
                    for term in ("original estimate", "reclassification", "revision", "week ending", "working gas"):
                        if term in lower:
                            keyword_counts[term] += 1
                date_value = None
                if sheet.cell_type(row_index, col_index) == xlrd.XL_CELL_DATE:
                    try:
                        date_value = xlrd.xldate_as_datetime(value, book.datemode).date().isoformat()
                    except Exception:
                        date_value = None
                else:
                    date_value = parse_date_text(text)
                if date_value:
                    all_dates.append(date_value)
            if row_nonempty:
                nonempty_rows += 1
            if row_index < 8:
                headers.append(values)
        sheet_summaries.append({
            "name": sheet.name,
            "rows": sheet.nrows,
            "columns": sheet.ncols,
            "rows_scanned": rows_to_scan,
            "scan_truncated": sheet.nrows > rows_to_scan or sheet.ncols > columns_to_scan,
            "nonempty_rows_scanned": nonempty_rows,
            "top_rows": headers,
        })
    if hasattr(book, "release_resources"):
        book.release_resources()
    unique_dates = sorted(set(all_dates))
    return {
        "label": label,
        "bytes": len(raw),
        "sha256": hashlib.sha256(raw).hexdigest(),
        "sheet_count": len(sheet_summaries),
        "sheets": sheet_summaries,
        "date_cell_count": len(all_dates),
        "unique_date_count": len(unique_dates),
        "first_detected_date": unique_dates[0] if unique_dates else None,
        "last_detected_date": unique_dates[-1] if unique_dates else None,
        "keyword_counts": dict(sorted(keyword_counts.items())),
    }


def html_text(raw: bytes):
    text = raw.decode("utf-8", errors="replace")
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", text)).strip()


def run_preflight(fetcher=fetch_bytes, retrieved_at=None, provenance=None):
    now = retrieved_at or datetime.now(timezone.utc)
    result = {
        "source_screen_id": SOURCE_SCREEN_ID,
        "retrieved_at_utc": now.astimezone(timezone.utc).isoformat(timespec="seconds"),
        "provenance": provenance or {},
        "execution_status": "COMPLETED",
        "source_acceptance": "NOT_ACCEPTED",
        "backtest_status": "NOT_RUN",
        "urls": URLS,
        "http": {},
        "workbooks": {},
        "current_release": {},
        "spot_price_target": {},
        "documentation_checks": {},
        "acceptance_checks": {},
        "limitations": [
            "The weekly history file is a current archive snapshot and may contain revisions to prior observations.",
            "EIA says the separate revisions/reclassifications file preserves the original estimate and accompanying note from November 2015 onward; its actual schema, completeness and reconstruction order still require independent validation.",
            "The public revision policy does not expose every sub-threshold respondent resubmission as a published revision; the published first-release series must not be confused with EIA's internal analytical database.",
            "Five-region history before 2015-11-19 is backcast from three-region data; sample/methodology changes in 2015, 2018 and 2024 require explicit treatment.",
            "The Henry Hub target is the daily spot-price series, not an executable futures settlement. EIA identifies Refinitiv as the spot-price source; the historical target archive is current-vintage and no immutable target-vintage archive was established.",
            "EIA's NYMEX futures-price history ends after 2024-04-05; this screen therefore evaluates the spot-price target only.",
            "Prior literature already studies aggregate storage levels, seasonal inventory deviations and storage-announcement volatility. Regional shock dispersion is a distinct candidate mechanism, not a proven novelty claim.",
            "This is a metadata/source-feasibility screen only. It does not admit a hypothesis, implement a model, inspect an empirical forecast result or establish a trading edge.",
        ],
    }
    bodies = {}
    for key, url in URLS.items():
        status, body, final_url, headers = fetcher(url)
        if status != 200:
            raise RuntimeError(f"{key} returned HTTP {status}: {final_url}")
        bodies[key] = body
        result["http"][key] = {
            "status": status,
            "bytes": len(body),
            "sha256": hashlib.sha256(body).hexdigest(),
            "final_url": final_url,
            "content_type": headers.get("content-type"),
            "last_modified": headers.get("last-modified"),
        }

    result["current_release"] = parse_wngsr_csv(bodies["current_release_csv"])
    for key in ("history_xls", "revision_history_xls", "sampling_variability_xls"):
        result["workbooks"][key] = summarize_xls(bodies[key], key)
    result["spot_price_target"] = parse_spot_prices_html(bodies["spot_prices_html"])

    schedule = html_text(bodies["schedule_html"]).lower()
    revision = html_text(bodies["revision_policy_html"]).lower()
    methodology = html_text(bodies["methodology_html"]).lower()
    sample_change = html_text(bodies["sample_reselection_2024_html"]).lower()
    spot_series = html_text(bodies["spot_series_html"]).lower()
    result["documentation_checks"] = {
        "schedule_mentions_thursday_1030_et": "10:30 a.m. eastern" in schedule and "thursdays" in schedule,
        "revision_file_original_estimate_note": "original estimate prior to the revision" in revision,
        "revision_file_begins_november_2015": "beginning in november 2015" in revision,
        "published_revision_threshold_4_bcf": "at least 4 billion cubic feet" in revision,
        "unscheduled_revision_threshold_10_bcf": "at least 10 bcf" in revision,
        "five_regions_and_2015_transition": "five regions" in methodology and "november 19, 2015" in methodology,
        "2018_sample_features": "2018 sample" in methodology and "salt and nonsalt" in methodology,
        "2024_sample_reselection_documented": "2024 sample" in sample_change and "unpublished revisions" in sample_change,
        "spot_price_series_present": "henry hub" in spot_series and "spot price" in spot_series,
        "futures_history_end_date_disclosed": "after april 5, 2024" in spot_series,
    }
    checks = {
        "all_http_requests_succeeded": len(result["http"]) == len(URLS),
        "current_release_timestamp_and_week_end_parsed": bool(result["current_release"].get("release_timestamp_local") and result["current_release"].get("week_ending")),
        "current_release_contains_regional_rows": result["current_release"].get("region_row_count", 0) >= 5,
        "history_workbook_parsed": result["workbooks"]["history_xls"].get("sheet_count", 0) > 0,
        "revision_workbook_parsed": result["workbooks"]["revision_history_xls"].get("sheet_count", 0) > 0,
        "sampling_variability_workbook_parsed": result["workbooks"]["sampling_variability_xls"].get("sheet_count", 0) > 0,
        "spot_price_history_parsed": result["spot_price_target"].get("observation_count", 0) >= 100,
        "release_schedule_documented": result["documentation_checks"]["schedule_mentions_thursday_1030_et"],
        "original_revision_history_documented": result["documentation_checks"]["revision_file_original_estimate_note"] and result["documentation_checks"]["revision_file_begins_november_2015"],
        "structural_breaks_documented": result["documentation_checks"]["five_regions_and_2015_transition"] and result["documentation_checks"]["2018_sample_features"] and result["documentation_checks"]["2024_sample_reselection_documented"],
    }
    result["acceptance_checks"] = checks
    result["source_acceptance"] = "NOT_ACCEPTED"
    result["source_acceptance_reasons"] = [
        "The first-release reconstruction from the current history file plus the revisions/reclassifications workbook has not yet been independently implemented and reconciled across all historical revision events.",
        "The 2015/2018/2024 region and sampling changes need a frozen regime policy and comparable feature construction.",
        "The Henry Hub target is a current-vintage spot-price archive; target revision policy and exact weekly publication-time alignment remain unverified.",
        "The economic novelty screen is preliminary and does not establish that regional storage-shock dispersion adds information beyond national storage surprise and seasonal effects.",
    ]
    return result


def execution_exit_code(result):
    return 0 if result.get("execution_status") == "COMPLETED" else 1


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    parser.add_argument("--source-sha", required=True)
    parser.add_argument("--source-comment-id", required=True)
    parser.add_argument("--source-control-pr", required=True)
    parser.add_argument("--source-actor", required=True)
    args = parser.parse_args(argv)
    provenance = {
        "source_sha": args.source_sha,
        "source_comment_id": args.source_comment_id,
        "source_control_pr": args.source_control_pr,
        "source_actor": args.source_actor,
    }
    try:
        if not re.fullmatch(r"[0-9a-f]{40}", args.source_sha):
            raise ValueError("source SHA must be a full lowercase 40-character commit")
        if not args.source_comment_id.isdigit() or args.source_control_pr != "15" or args.source_actor != "takenthatusernameis-collab":
            raise ValueError("dispatch provenance does not match the authorized control PR contract")
        result = run_preflight(provenance=provenance)
    except Exception as exc:
        result = {
            "source_screen_id": SOURCE_SCREEN_ID,
            "retrieved_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "provenance": provenance,
            "execution_status": "ERROR",
            "source_acceptance": "NOT_ACCEPTED",
            "backtest_status": "NOT_RUN",
            "error": f"{type(exc).__name__}: {exc}",
        }
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({
        "execution_status": result.get("execution_status"),
        "source_acceptance": result.get("source_acceptance"),
        "current_release": result.get("current_release"),
        "spot_price_target": result.get("spot_price_target"),
        "acceptance_checks": result.get("acceptance_checks"),
        "error": result.get("error"),
    }, indent=2, sort_keys=True))
    return execution_exit_code(result)


if __name__ == "__main__":
    raise SystemExit(main())
