#!/usr/bin/env python3
"""Read-only, metadata-only H.8 bank Treasury-holdings and Treasury-curve preflight."""
from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import re
import time
import xml.etree.ElementTree as ET
from collections import Counter
from datetime import date, datetime, timezone
from html.parser import HTMLParser
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

CANDIDATE_ID = "QFR-2026-12-02-H8-BANK-TREASURY-HOLDINGS-YIELD-CURVE-VOL-01"
H8_URL = "https://www.federalreserve.gov/releases/h8/{yyyymmdd}/"
TREASURY_XML_URL = (
    "https://home.treasury.gov/resource-center/data-chart-center/interest-rates/pages/xml"
    "?data=daily_treasury_yield_curve&field_tdr_date_value={year}"
)
H8_SAMPLE_DATES = (
    "2000-12-08", "2010-01-08", "2015-07-10", "2019-01-04",
    "2022-01-07", "2026-11-20", "2026-11-27",
)
TREASURY_SAMPLE_YEARS = (2010, 2019, 2025, 2026)
REQUIRED_TENORS = ("par_yield_2yr", "par_yield_5yr", "par_yield_10yr")
TIMEOUT_SECONDS = 35
MAX_BYTES = 30_000_000
TRANSIENT_HTTP = {429, 500, 502, 503, 504}


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def _sha256(body: bytes) -> str | None:
    return hashlib.sha256(body).hexdigest() if body else None


def build_h8_url(release_date: str) -> str:
    parsed = date.fromisoformat(release_date)
    return H8_URL.format(yyyymmdd=parsed.strftime("%Y%m%d"))


def build_treasury_url(year: int) -> str:
    if year < 1990 or year > 2100:
        raise ValueError(f"unsupported Treasury archive year: {year}")
    return TREASURY_XML_URL.format(year=year)


def fetch_bytes(url: str, timeout: int = TIMEOUT_SECONDS) -> dict:
    for attempt in range(2):
        request = Request(url, headers={
            "User-Agent": "QFR-H8-bank-Treasury-holdings-preflight/1.0",
            "Accept": "text/html,application/atom+xml,application/xml,text/xml,*/*",
        })
        try:
            with urlopen(request, timeout=timeout) as response:
                body = response.read(MAX_BYTES + 1)
                if len(body) > MAX_BYTES:
                    raise RuntimeError(f"response exceeded {MAX_BYTES} bytes")
                return {
                    "status": response.status,
                    "body": body,
                    "url": response.geturl(),
                    "headers": dict(response.headers.items()),
                }
        except HTTPError as exc:
            if exc.code in TRANSIENT_HTTP and attempt == 0:
                time.sleep(1)
                continue
            if exc.code in (403, 404):
                return {
                    "status": exc.code, "body": b"", "url": url,
                    "headers": dict(exc.headers.items()) if exc.headers else {},
                    "error": f"HTTP {exc.code}",
                }
            raise RuntimeError(f"HTTP {exc.code} for {url}") from exc
        except (URLError, TimeoutError) as exc:
            if attempt == 0:
                time.sleep(1)
                continue
            raise RuntimeError(f"network error for {url}: {exc}") from exc
    raise RuntimeError(f"bounded retries exhausted for {url}")


class _H8HTMLParser(HTMLParser):
    """Extract row structure only; cell contents remain transient in memory."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.rows: list[list[str]] = []
        self._row: list[str] | None = None
        self._cell: list[str] | None = None

    def handle_starttag(self, tag: str, attrs) -> None:
        tag = tag.lower()
        if tag == "tr":
            self._row = []
        elif tag in {"td", "th"} and self._row is not None:
            self._cell = []

    def handle_data(self, data: str) -> None:
        if self._cell is not None:
            self._cell.append(data)

    def handle_endtag(self, tag: str) -> None:
        tag = tag.lower()
        if tag in {"td", "th"} and self._row is not None and self._cell is not None:
            self._row.append(" ".join(" ".join(self._cell).split()))
            self._cell = None
        elif tag == "tr" and self._row is not None:
            if any(cell.strip() for cell in self._row):
                self.rows.append(self._row)
            self._row = None
            self._cell = None


def parse_h8_release_page(body: bytes, expected_release_date: str) -> dict:
    html = body.decode("utf-8", errors="replace")
    parser = _H8HTMLParser()
    parser.feed(html)
    text = " ".join(re.sub(r"<[^>]*>", " ", html).split())
    release_match = re.search(r"Release Date:\s*([A-Za-z]+\s+\d{1,2},\s+\d{4})", text, re.I)
    release_date = None
    if release_match:
        release_date = datetime.strptime(release_match.group(1), "%B %d, %Y").date().isoformat()
    weekly_header = bool(re.search(r"week\s+ending", text, re.I))
    explicit_415 = bool(re.search(r"4:15\s*p\.m\.", text, re.I))
    treasury_rows = []
    for row in parser.rows:
        normalized = [re.sub(r"\s+", " ", cell).strip().lower() for cell in row]
        if any("treasury and agency securities" in cell for cell in normalized):
            numeric_cells = 0
            for cell in row:
                candidate = cell.replace(",", "").replace("$", "").replace("−", "-").strip()
                if re.fullmatch(r"-?\d+(?:\.\d+)?", candidate):
                    numeric_cells += 1
            treasury_rows.append(numeric_cells)
    return {
        "expected_release_date": expected_release_date,
        "release_date": release_date,
        "release_date_matches": release_date == expected_release_date,
        "html_row_count": len(parser.rows),
        "treasury_agency_row_count": len(treasury_rows),
        "max_treasury_agency_numeric_cells": max(treasury_rows, default=0),
        "week_ending_header_present": weekly_header,
        "explicit_415_release_time_present": explicit_415,
        "schema_valid": bool(treasury_rows) and weekly_header,
    }


def _local_name(tag: str) -> str:
    return tag.rsplit("}", 1)[-1].split(":")[-1].lower()


def _parse_iso_date(value: str) -> date | None:
    if not value:
        return None
    candidate = str(value).strip()
    if candidate.startswith("datetime'") and candidate.endswith("'"):
        candidate = candidate[10:-1]
    candidate = candidate.replace("Z", "+00:00")
    try:
        return datetime.fromisoformat(candidate).date()
    except ValueError:
        try:
            return date.fromisoformat(candidate[:10])
        except ValueError:
            return None


def _number(value: str | None) -> float | None:
    if value is None:
        return None
    text = str(value).strip()
    if not text or text.lower() in {"n/a", "na", "null", "none", "--"}:
        return None
    try:
        number = float(text)
    except ValueError:
        return None
    return number if number == number and abs(number) != float("inf") else None


def parse_treasury_xml(body: bytes, expected_year: int) -> dict:
    root = ET.fromstring(body.lstrip())
    properties = []
    for entry in root.iter():
        if _local_name(entry.tag) != "entry":
            continue
        row = {}
        for element in entry.iter():
            if len(list(element)) == 0:
                name = _local_name(element.tag)
                if name:
                    row[name] = element.text
        if row:
            properties.append(row)

    date_rows = []
    duplicate_dates = 0
    seen = set()
    tenor_counts = Counter()
    usable_rows = 0
    row_dates_outside_year = 0
    for row in properties:
        date_value = None
        for key, value in row.items():
            if key in {"record_date", "new_date", "date"} or key.endswith("_date"):
                parsed = _parse_iso_date(value or "")
                if parsed:
                    date_value = parsed
                    break
        if date_value is None:
            continue
        date_rows.append(date_value)
        if date_value.year != expected_year:
            row_dates_outside_year += 1
        if date_value in seen:
            duplicate_dates += 1
        seen.add(date_value)
        values = [_number(row.get(key)) for key in REQUIRED_TENORS]
        for key, value in zip(REQUIRED_TENORS, values):
            if value is not None:
                tenor_counts[key] += 1
        if all(value is not None for value in values):
            usable_rows += 1

    return {
        "entry_count": len(properties),
        "dated_rows": len(date_rows),
        "unique_dates": len(seen),
        "duplicate_dates": duplicate_dates,
        "first_date": min(date_rows).isoformat() if date_rows else None,
        "last_date": max(date_rows).isoformat() if date_rows else None,
        "row_dates_outside_requested_year": row_dates_outside_year,
        "required_tenor_valid_counts": dict(sorted(tenor_counts.items())),
        "rows_with_all_required_tenors": usable_rows,
        "schema_valid": bool(date_rows) and all(tenor_counts[key] > 0 for key in REQUIRED_TENORS),
    }


def _response_metadata(url: str, response: dict) -> dict:
    headers = {str(key).lower(): value for key, value in response.get("headers", {}).items()}
    body = response.get("body", b"")
    return {
        "url": response.get("url", url),
        "http_status": response.get("status"),
        "bytes": len(body),
        "sha256": _sha256(body),
        "content_type": headers.get("content-type"),
        "last_modified": headers.get("last-modified"),
        "etag": headers.get("etag"),
    }


def run_preflight(
    source_sha: str,
    run_id: str,
    source_comment_id: str,
    source_control_pr: str,
    source_actor: str,
    fetcher=fetch_bytes,
    h8_dates: tuple[str, ...] = H8_SAMPLE_DATES,
    treasury_years: tuple[int, ...] = TREASURY_SAMPLE_YEARS,
) -> dict:
    started = _utc_now()
    h8_samples = []
    treasury_samples = []
    execution_errors = []

    for release_date in h8_dates:
        url = build_h8_url(release_date)
        try:
            response = fetcher(url)
            item = _response_metadata(url, response)
            if response.get("status") == 200:
                item.update(parse_h8_release_page(response["body"], release_date))
            else:
                item["availability_error"] = response.get("error", f"HTTP {response.get('status')}")
                item["schema_valid"] = False
            h8_samples.append(item)
        except Exception as exc:
            execution_errors.append({
                "source": "H8", "sample": release_date,
                "error": f"{type(exc).__name__}: {exc}",
            })
            h8_samples.append({
                "url": url, "expected_release_date": release_date,
                "http_status": None, "schema_valid": False,
                "execution_error": execution_errors[-1]["error"],
            })

    for year in treasury_years:
        url = build_treasury_url(year)
        try:
            response = fetcher(url)
            item = _response_metadata(url, response)
            if response.get("status") == 200:
                parsed = parse_treasury_xml(response["body"], year)
                item.update(parsed)
                item["requested_year"] = year
                item["row_count_gate"] = parsed["rows_with_all_required_tenors"] >= 200
                item["date_range_gate"] = (
                    parsed["first_date"] is not None
                    and parsed["last_date"] is not None
                    and date.fromisoformat(parsed["first_date"]).year == year
                    and date.fromisoformat(parsed["last_date"]).year == year
                    and parsed["row_dates_outside_requested_year"] == 0
                )
            else:
                item["requested_year"] = year
                item["availability_error"] = response.get("error", f"HTTP {response.get('status')}")
                item["schema_valid"] = False
            treasury_samples.append(item)
        except Exception as exc:
            execution_errors.append({
                "source": "TREASURY_YIELD_CURVE", "sample": str(year),
                "error": f"{type(exc).__name__}: {exc}",
            })
            treasury_samples.append({
                "url": url, "requested_year": year, "http_status": None,
                "schema_valid": False, "execution_error": execution_errors[-1]["error"],
            })

    h8_technical_pass = (
        len(h8_samples) == len(h8_dates)
        and all(item.get("http_status") == 200 for item in h8_samples)
        and all(item.get("release_date_matches") for item in h8_samples)
        and all(item.get("schema_valid") for item in h8_samples)
        and all(item.get("treasury_agency_row_count", 0) >= 1 for item in h8_samples)
        and all(item.get("max_treasury_agency_numeric_cells", 0) >= 4 for item in h8_samples)
    )
    treasury_technical_pass = (
        len(treasury_samples) == len(treasury_years)
        and all(item.get("http_status") == 200 for item in treasury_samples)
        and all(item.get("schema_valid") for item in treasury_samples)
        and all(item.get("row_count_gate") for item in treasury_samples)
        and all(item.get("date_range_gate") for item in treasury_samples)
        and all(item.get("duplicate_dates") == 0 for item in treasury_samples)
    )
    return {
        "candidate_id": CANDIDATE_ID,
        "execution_status": "ERROR" if execution_errors else "COMPLETED",
        "source_acceptance": "NOT_ACCEPTED",
        "feature_source_acceptance": "NOT_ACCEPTED",
        "target_source_acceptance": "NOT_ACCEPTED",
        "evidence_tier": "INCONCLUSIVE",
        "hypothesis_status": "IDEA_NOT_ADMITTED",
        "model_status": "NOT_RUN",
        "backtest_status": "NOT_RUN",
        "source_sha": source_sha,
        "run_id": str(run_id),
        "source_comment_id": str(source_comment_id),
        "source_control_pr": str(source_control_pr),
        "source_actor": source_actor,
        "started_at_utc": started,
        "finished_at_utc": _utc_now(),
        "h8_sample_count": len(h8_samples),
        "h8_success_count": sum(item.get("http_status") == 200 for item in h8_samples),
        "h8_samples": h8_samples,
        "treasury_year_count": len(treasury_samples),
        "treasury_success_count": sum(item.get("http_status") == 200 for item in treasury_samples),
        "treasury_samples": treasury_samples,
        "technical_gates": {
            "h8_archived_release_pages_all_available": h8_technical_pass,
            "h8_release_dates_match_requested_dates": all(item.get("release_date_matches") for item in h8_samples),
            "h8_treasury_agency_security_row_present": all(item.get("treasury_agency_row_count", 0) >= 1 for item in h8_samples),
            "h8_weekly_columns_present": all(item.get("week_ending_header_present") for item in h8_samples),
            "treasury_curve_xml_all_sample_years_available": treasury_technical_pass,
            "treasury_curve_has_2y_5y_10y_series": all(item.get("schema_valid") for item in treasury_samples),
            "treasury_curve_at_least_200_complete_days_per_sample_year": all(item.get("row_count_gate") for item in treasury_samples),
            "treasury_curve_no_duplicate_dates": all(item.get("duplicate_dates") == 0 for item in treasury_samples),
        },
        "methodology_and_timing": {
            "h8_release_schedule": "The Federal Reserve generally publishes H.8 at 4:15 p.m. Eastern on Friday, or Thursday when Friday is a federal holiday; dated release pages carry the release date and historically preserve the published table.",
            "h8_feature": "All-commercial-bank Treasury and agency securities holdings, H.8 selected assets/liabilities line item; weekly balance-sheet observations are not individual bank positions.",
            "h8_panel_caveat": "H.8 estimates use a voluntary, fluctuating FR 2644 panel supplemented by quarterly Call Reports; the Federal Reserve describes coverage as around 90% of commercial-bank assets. Panel changes and historical revisions must be considered.",
            "treasury_target": "Daily Treasury par-yield curve, 2-year, 5-year and 10-year maturities. Source quotes are indicative bid-side market prices observed at approximately 3:30 p.m. Eastern each business day, not executable transactions.",
            "timing_buffer": "A 4:15 p.m. Eastern Friday H.8 release follows the 3:30 p.m. Treasury curve observation; target windows must begin on the next Treasury business day after the H.8 release date.",
            "yield_curve_methodology_break": "Treasury changed its par-curve estimation method on 2021-12-06 from quasi-cubic Hermite spline to monotone convex spline. Any future forecast must preserve and test this structural break.",
            "target_vintage_limit": "The tested Treasury feed is a current historical archive, not a first-publication version archive. Historical target correction/version policy is not established by this sample screen.",
            "data_scope": "The screen stores only response hashes, status, schema/date counts and source metadata. It does not persist raw HTML/XML or yield observations."
        },
        "access_and_evidence_limits": [
            "The seven H.8 pages are point samples; they do not prove every weekly release from the start date is present or unchanged.",
            "The H.8 pages have release-date paths and published timestamps, but the complete weekly release-date index and full-history page coverage still require reconciliation.",
            "The H.8 panel is estimated and fluctuates with bank entries, exits, mergers and reporting changes; it is not a fixed bank-level panel.",
            "Treasury curve XML is current-vintage historical data; no historical version/first-publication endpoint was established in this screen.",
            "Treasury par yields are indicative bid-side curve estimates rather than transaction prices; methodology changes on 2021-12-06.",
            "The idea is related to the rejected H.4.1 reserve-supply → Treasury curve-volatility study; the different mechanism is bank-asset demand/portfolio holdings rather than central-bank reserve supply. The family relationship must be disclosed and multiplicity addressed in any later preregistration.",
            "No model, backtest, holdout inspection, PnL calculation, ranking or trading decision was performed."
        ],
        "disposition_reasons": [
            "Source acceptance remains NOT_ACCEPTED until full H.8 release-date coverage, historical snapshot/revision integrity, Treasury target source revisions and source-use terms are assessed.",
            "No literature novelty decision or hypothesis admission is claimed.",
            "The 2026-12-02 daily real-data backtest minimum was already met by the distinct CFTC TFF breadth/VIX run; this source screen is not a backtest."
        ],
        "execution_errors": execution_errors,
        "raw_source_persisted": False,
        "raw_security_level_values_persisted": False,
    }


def execution_exit_code(result: dict) -> int:
    return 0 if result.get("execution_status") == "COMPLETED" else 1


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--source-sha", required=True)
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--source-comment-id", required=True)
    parser.add_argument("--source-control-pr", required=True)
    parser.add_argument("--source-actor", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    try:
        result = run_preflight(
            args.source_sha, args.run_id, args.source_comment_id,
            args.source_control_pr, args.source_actor,
        )
    except Exception as exc:
        result = {
            "candidate_id": CANDIDATE_ID,
            "execution_status": "ERROR",
            "source_acceptance": "NOT_ACCEPTED",
            "feature_source_acceptance": "NOT_ACCEPTED",
            "target_source_acceptance": "NOT_ACCEPTED",
            "hypothesis_status": "IDEA_NOT_ADMITTED",
            "model_status": "NOT_RUN",
            "backtest_status": "NOT_RUN",
            "error": f"{type(exc).__name__}: {exc}",
        }
    with open(args.output, "w", encoding="utf-8") as handle:
        json.dump(result, handle, indent=2, sort_keys=True)
        handle.write("\n")
    print(json.dumps(result, indent=2, sort_keys=True))
    return execution_exit_code(result)


if __name__ == "__main__":
    raise SystemExit(main())
