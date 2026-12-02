#!/usr/bin/env python3
"""Read-only H.8/ALFRED and Bank of Canada FX source-feasibility preflight."""
from __future__ import annotations

import argparse
import bisect
import csv
import hashlib
import io
import json
import math
import re
import statistics
import time
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal, InvalidOperation
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import parse_qsl, urlencode, urljoin, urlsplit, urlunsplit

from research.h41_alfred_initial_release_preflight import (
    fetch_request, parse_download, parse_download_form, summarize_download_response,
)
from research.h41_reserve_source_preflight import html_to_text

CANDIDATE_ID = "QFR-2026-12-02-H8-CREDIT-COMPOSITION-BOC-USD-FX-RV-01"
EXPECTED_CONTROL_PR = "15"
EXPECTED_ACTOR = "takenthatusernameis-collab"
H8_INDEX_URL = "https://www.federalreserve.gov/releases/h8/"
H8_RELEASE_DATES_URL = urljoin(H8_INDEX_URL, "releaseDates.json")
ALFRED_BASE = "https://alfred.stlouisfed.org/series"
FRED_GRAPH_URL = "https://fred.stlouisfed.org/graph/fredgraph.csv"
BOC_GROUP_URL = "https://www.bankofcanada.ca/valet/groups/FX_RATES_DAILY/json"
BOC_OBSERVATIONS_URL = "https://www.bankofcanada.ca/valet/observations/group/FX_RATES_DAILY/json"
BOC_BACKGROUND_URL = "https://www.bankofcanada.ca/rates/exchange/background-information-on-foreign-exchange-rates/"
BOC_DOCS_URL = "https://www.bankofcanada.ca/valet/docs"
BOC_OPENAPI_URL = "https://www.bankofcanada.ca/valet/static/swagger/api-en.yml"
BOC_HISTORY_START = date(2017, 1, 3)
BOC_STABLE_METHOD_START = date(2017, 5, 1)
USER_AGENT = "QFR-H8-BOC-FX-source-preflight/1.0 (https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH)"


class SourceSchemaError(ValueError):
    """Raised when a source response cannot be interpreted without guessing."""


class InputValueParser(HTMLParser):
    """Extract named input defaults without relying on another series' constants."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.values = {}

    def handle_starttag(self, tag, attrs):
        if tag.lower() == "input":
            values = dict(attrs)
            name = values.get("name")
            if name in {"form[obs_start_date]", "form[obs_end_date]"}:
                self.values[name] = str(values.get("value", "")).strip()


class TableRowsParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.rows: list[list[str]] = []
        self.row: list[str] | None = None
        self.cell: list[str] | None = None

    def handle_starttag(self, tag, attrs):
        tag = tag.lower()
        if tag == "tr":
            self.row = []
        elif tag in {"td", "th"} and self.row is not None:
            self.cell = []

    def handle_data(self, data):
        if self.cell is not None:
            self.cell.append(data)

    def handle_endtag(self, tag):
        tag = tag.lower()
        if tag in {"td", "th"} and self.cell is not None and self.row is not None:
            self.row.append(" ".join("".join(self.cell).split()))
            self.cell = None
        elif tag == "tr" and self.row is not None:
            if self.row:
                self.rows.append(self.row)
            self.row = None
            self.cell = None


def sha256(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def validate_provenance(comment_id: str, control_pr: str, actor: str, source_sha: str, github_sha: str) -> None:
    if not re.fullmatch(r"\d+", str(comment_id)):
        raise ValueError("source_comment_id must be a numeric GitHub comment ID")
    if str(control_pr) != EXPECTED_CONTROL_PR:
        raise ValueError("source_control_pr does not match the fixed control PR")
    if actor != EXPECTED_ACTOR:
        raise ValueError("source_actor is not the authorized repository owner")
    if not re.fullmatch(r"[0-9a-f]{40}", str(source_sha)):
        raise ValueError("source_sha must be a full 40-character commit SHA")
    if not re.fullmatch(r"[0-9a-f]{40}", str(github_sha)):
        raise ValueError("github_sha must be a full 40-character commit SHA")


def fetch_bounded(url: str, timeout: int = 35, data: bytes | None = None,
                  headers: dict | None = None, fetcher=fetch_request):
    """Retry only transient HTTP statuses, with bounded backoff."""
    request_headers = {"User-Agent": USER_AGENT, "Accept": "*/*"}
    if headers:
        request_headers.update(headers)
    last = None
    for attempt in range(3):
        last = fetcher(url, timeout, data, request_headers)
        if last.status == 200 and last.body:
            return last
        if last.status not in {0, 408, 425, 429, 500, 502, 503, 504} or attempt == 2:
            break
        time.sleep(1 + attempt)
    raise RuntimeError(f"source request failed after bounded attempts: HTTP {getattr(last, 'status', 0)} {url}")


def parse_h8_release_dates(payload: bytes) -> dict:
    """Parse the official JSON calendar loaded by the H.8 release-date page."""
    try:
        data = json.loads(payload.decode("utf-8-sig"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise SourceSchemaError("H.8 release-date JSON is not valid UTF-8 JSON") from exc
    if not isinstance(data, list) or not data:
        raise SourceSchemaError("H.8 release-date JSON must be a non-empty year array")

    dates = []
    seen_years = set()
    for year_entry in data:
        if not isinstance(year_entry, dict):
            raise SourceSchemaError("H.8 release-date year entry is not an object")
        year_text = str(year_entry.get("yearValue", "")).strip()
        if not re.fullmatch(r"\d{4}", year_text):
            raise SourceSchemaError("H.8 release-date yearValue must be a four-digit year")
        year = int(year_text)
        if year in seen_years:
            raise SourceSchemaError(f"duplicate H.8 release-date year section: {year}")
        seen_years.add(year)
        months = year_entry.get("Months")
        if not isinstance(months, list) or not months:
            raise SourceSchemaError(f"H.8 release-date year {year} has no Months array")
        seen_months = set()
        for month_entry in months:
            if not isinstance(month_entry, dict):
                raise SourceSchemaError(f"H.8 release-date month entry in {year} is not an object")
            month_name = str(month_entry.get("MonthName", "")).strip()
            month_number = None
            for fmt in ("%B", "%b"):
                try:
                    month_number = datetime.strptime(month_name, fmt).month
                    break
                except ValueError:
                    pass
            if month_number is None:
                raise SourceSchemaError(f"unrecognized H.8 month name: {month_name!r}")
            if month_number in seen_months:
                raise SourceSchemaError(f"duplicate H.8 month section: {year}-{month_number:02d}")
            seen_months.add(month_number)
            month_dates = month_entry.get("Dates")
            if not isinstance(month_dates, list):
                raise SourceSchemaError(f"H.8 {year}-{month_number:02d} Dates must be an array")
            for raw_date in month_dates:
                if not isinstance(raw_date, str) or not re.fullmatch(r"\d{8}", raw_date.strip()):
                    raise SourceSchemaError(f"invalid H.8 release date value: {raw_date!r}")
                try:
                    release_date = datetime.strptime(raw_date.strip(), "%Y%m%d").date()
                except ValueError as exc:
                    raise SourceSchemaError(f"invalid H.8 calendar date: {raw_date!r}") from exc
                if release_date.year != year or release_date.month != month_number:
                    raise SourceSchemaError(
                        f"H.8 date {raw_date!r} does not match its {year} {month_name} section"
                    )
                dates.append(release_date)

    if not dates:
        raise SourceSchemaError("H.8 release-date JSON contains no dated releases")
    unique = sorted(set(dates))
    return {
        "release_dates": [item.isoformat() for item in unique],
        "release_date_count": len(unique),
        "duplicate_release_date_count": len(dates) - len(unique),
        "first_release_date": unique[0].isoformat(),
        "latest_release_date": unique[-1].isoformat(),
        "release_dates_json_sha256": sha256(payload),
        "release_dates_json_url": H8_RELEASE_DATES_URL,
    }


def parse_h8_release_index(payload: bytes, release_dates_payload: bytes) -> dict:
    """Reconcile the HTML release-page Last Update with its official JSON calendar.

    The Federal Reserve page populates its dated release links asynchronously from
    releaseDates.json; the HTML response itself intentionally contains no dated anchors.
    """
    text = html_to_text(payload)
    match = re.search(r"Last Update:\s*([A-Za-z]+\s+\d{1,2},\s+\d{4})", text, re.I)
    if not match:
        raise SourceSchemaError("H.8 release index Last Update date is missing")
    last_update = datetime.strptime(match.group(1), "%B %d, %Y").date()
    calendar = parse_h8_release_dates(release_dates_payload)
    latest = date.fromisoformat(calendar["latest_release_date"])
    if latest > last_update:
        raise SourceSchemaError("H.8 release-date JSON contains a release later than Last Update")
    return {
        **calendar,
        "last_update": last_update.isoformat(),
        "latest_link_matches_last_update": latest == last_update,
        "index_html_sha256": sha256(payload),
        "url": H8_INDEX_URL,
    }


def parse_alfred_observation_bounds(payload: bytes) -> dict:
    parser = InputValueParser()
    parser.feed(payload.decode("utf-8", errors="replace"))
    required = ("form[obs_start_date]", "form[obs_end_date]")
    bounds = {name: parser.values.get(name, "") for name in required}
    if not all(bounds.values()):
        raise SourceSchemaError("ALFRED download form lacks observation start/end defaults")
    try:
        start, end = date.fromisoformat(bounds[required[0]]), date.fromisoformat(bounds[required[1]])
    except ValueError as exc:
        raise SourceSchemaError("ALFRED download form observation bounds are not ISO dates") from exc
    if start > end:
        raise SourceSchemaError("ALFRED download form observation start is after its end")
    return {"start_date": start.isoformat(), "end_date": end.isoformat()}


def parse_series_metadata(payload: bytes) -> dict:
    parser = TableRowsParser()
    parser.feed(payload.decode("utf-8", errors="replace"))
    sections = {"title": [], "units": [], "frequency": [], "seasonal_adjustment": []}
    header_map = {"title": "title", "units": "units", "frequency": "frequency",
                  "seasonal adjustment": "seasonal_adjustment"}
    current = None
    for raw_row in parser.rows:
        cells = [c.strip() for c in raw_row]
        if cells:
            section = header_map.get(cells[0].lower())
            section_header = section is not None and (
                len(cells) == 1
                or all(not cell for cell in cells[1:])
                or (len(cells) >= 2 and cells[1].lower() == "release dates")
            )
            if section_header:
                current = section
                continue
        if current and len(cells) >= 3:
            try:
                start, end = date.fromisoformat(cells[-2]), date.fromisoformat(cells[-1])
            except ValueError:
                continue
            if end < start:
                raise SourceSchemaError(f"reversed ALFRED {current} interval")
            sections[current].append({"label": " ".join(cells[:-2]).strip(),
                                      "start": start.isoformat(), "end": end.isoformat()})
    if not sections["title"]:
        raise SourceSchemaError("ALFRED series page has no parseable title-history intervals")
    for name in ("units", "frequency", "seasonal_adjustment"):
        if not sections[name]:
            raise SourceSchemaError(f"ALFRED series page has no {name} history")

    def continuous(items: list[dict]) -> bool:
        ordered = sorted(items, key=lambda x: x["start"])
        for previous, item in zip(ordered, ordered[1:]):
            if date.fromisoformat(item["start"]) > date.fromisoformat(previous["end"]) + timedelta(days=1):
                return False
            if date.fromisoformat(item["start"]) <= date.fromisoformat(previous["end"]):
                return False
        return True

    return {
        "title_intervals": sections["title"],
        "unit_intervals": sections["units"],
        "frequency_intervals": sections["frequency"],
        "seasonal_adjustment_intervals": sections["seasonal_adjustment"],
        "unit_labels_consistent": all("billion" in x["label"].lower() and "dollar" in x["label"].lower() for x in sections["units"]),
        "frequency_labels_consistent": all("weekly" in x["label"].lower() and "wednesday" in x["label"].lower() for x in sections["frequency"]),
        "seasonal_adjustment_labels_consistent": all("seasonally adjusted" in x["label"].lower() for x in sections["seasonal_adjustment"]),
        "metadata_intervals_contiguous": all(continuous(sections[k]) for k in ("units", "frequency", "seasonal_adjustment")),
        "page_sha256": sha256(payload),
    }


def normal_key(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", value.strip().lower()).strip("_")


def parse_initial_release_rows(payload: bytes, series_id: str) -> tuple[list[dict], list[str]]:
    text = payload.decode("utf-8-sig", errors="replace")
    first = next((line for line in text.splitlines() if line.strip()), "")
    reader = csv.DictReader(io.StringIO(text), delimiter="\t" if "\t" in first else ",")
    if not reader.fieldnames:
        raise SourceSchemaError("ALFRED initial-release file has no header")
    keys = {normal_key(h): h for h in reader.fieldnames}
    date_key = next((keys[k] for k in ("observation_date", "period_start_date", "date") if k in keys), None)
    value_key = next((keys[k] for k in (series_id.lower(), "value") if k in keys), None)
    vintage_key = next((keys[k] for k in ("realtime_start_date", "realtime_start", "realtime_startdate") if k in keys), None)
    if not date_key or not value_key or not vintage_key:
        raise SourceSchemaError(f"{series_id} initial-release file lacks date, value or realtime_start_date columns")
    rows = []
    for raw in reader:
        obs = str(raw.get(date_key, "")).strip()
        if not obs:
            continue
        vintage = str(raw.get(vintage_key, "")).strip()
        date.fromisoformat(obs)
        date.fromisoformat(vintage)
        value_text = str(raw.get(value_key, "")).strip().replace(",", "")
        try:
            value = None if value_text in {"", ".", "NA", "#N/A"} else Decimal(value_text)
        except InvalidOperation as exc:
            raise SourceSchemaError(f"invalid {series_id} value at {obs}: {value_text!r}") from exc
        rows.append({"observation_date": obs, "realtime_start_date": vintage, "value": value})
    return rows, list(reader.fieldnames)


def parse_current_history_csv(payload: bytes, series_id: str) -> dict[str, Decimal | None]:
    reader = csv.DictReader(io.StringIO(payload.decode("utf-8-sig", errors="replace")))
    if not reader.fieldnames:
        raise SourceSchemaError(f"current FRED {series_id} CSV has no header")
    keys = {normal_key(h): h for h in reader.fieldnames}
    date_key, value_key = keys.get("observation_date") or keys.get("date"), keys.get(series_id.lower()) or keys.get("value")
    if not date_key or not value_key:
        raise SourceSchemaError(f"current FRED {series_id} CSV has unexpected columns")
    result = {}
    for raw in reader:
        obs = str(raw.get(date_key, "")).strip()
        if not obs:
            continue
        date.fromisoformat(obs)
        raw_value = str(raw.get(value_key, "")).strip().replace(",", "")
        try:
            result[obs] = None if raw_value in {"", ".", "NA", "#N/A"} else Decimal(raw_value)
        except InvalidOperation as exc:
            raise SourceSchemaError(f"invalid current {series_id} value at {obs}") from exc
    return result


def download_form(form: dict, params: dict, download_page: str, fetcher):
    headers = {"Referer": download_page, "Accept": "application/zip, application/octet-stream, */*"}
    if form["method"] == "GET":
        parts = urlsplit(form["action"])
        query = list(parse_qsl(parts.query, keep_blank_values=True)) + list(params.items())
        url = urlunsplit((parts.scheme, parts.netloc, parts.path, urlencode(query, doseq=True), parts.fragment))
        return fetch_bounded(url, 90, None, headers, fetcher)
    if form["method"] == "POST":
        headers.update({"Origin": "https://alfred.stlouisfed.org",
                        "Content-Type": "application/x-www-form-urlencoded"})
        return fetch_bounded(form["action"], 90, urlencode(params, doseq=True).encode("utf-8"), headers, fetcher)
    raise SourceSchemaError(f"unsupported ALFRED form method {form['method']!r}")


def download_alfred_initial_release(series_id: str, as_of: date, raw_dir: Path, fetcher=fetch_request) -> dict:
    series_page = f"{ALFRED_BASE}?seid={series_id}"
    download_page = f"{ALFRED_BASE}/downloaddata?seid={series_id}"
    page = fetch_bounded(download_page, 35, None, {"Referer": series_page}, fetcher)
    if page.status != 200:
        raise RuntimeError(f"ALFRED {series_id} download form HTTP {page.status}")
    form = parse_download_form(page.body, page.final_url or download_page)
    observation_range = parse_alfred_observation_bounds(page.body)
    series_response = fetch_bounded(series_page, 35, None, {"Referer": download_page}, fetcher)
    if series_response.status != 200:
        raise RuntimeError(f"ALFRED {series_id} series page HTTP {series_response.status}")
    raw_dir.mkdir(parents=True, exist_ok=True)
    (raw_dir / f"alfred-form-{series_id.lower()}.html").write_bytes(page.body)
    (raw_dir / f"alfred-series-{series_id.lower()}.html").write_bytes(series_response.body)
    metadata = parse_series_metadata(series_response.body)
    params = dict(form["params"])
    params["form[obs_start_date]"] = observation_range["start_date"]
    params["form[obs_end_date]"] = observation_range["end_date"]
    vintage_dates = sorted({v for v in form["available_vintage_dates"] if date.fromisoformat(v) <= as_of})
    if not vintage_dates:
        raise SourceSchemaError(f"ALFRED {series_id} exposed no vintage dates through {as_of}")
    all_rows, batch_records = [], []
    batch_size = 800
    for batch_number, offset in enumerate(range(0, len(vintage_dates), batch_size), start=1):
        batch = vintage_dates[offset:offset + batch_size]
        request_params = dict(params)
        request_params["form[selected_vintage_dates][]"] = batch
        request_params.setdefault("form[entered_vintage_dates]", "")
        response = download_form(form, request_params, download_page, fetcher)
        summary = summarize_download_response(response)
        if response.status != 200 or not summary["is_zip"]:
            if response.body and (
                (summary.get("content_type") and "html" in summary["content_type"].lower())
                or response.body.lstrip().lower().startswith((b"<!doctype html", b"<html"))
            ):
                (raw_dir / f"alfred-{series_id.lower()}-batch-{batch_number:03d}-response.html").write_bytes(response.body)
            raise RuntimeError(f"ALFRED {series_id} batch {batch_number} did not return a ZIP: {summary}")
        (raw_dir / f"alfred-{series_id.lower()}-batch-{batch_number:03d}.zip").write_bytes(response.body)
        data_payload, readme_payload, members = parse_download(response.body)
        rows, headers = parse_initial_release_rows(data_payload, series_id)
        all_rows.extend(rows)
        batch_records.append({
            "batch": batch_number, "selected_vintage_count": len(batch),
            "first_vintage": batch[0], "last_vintage": batch[-1],
            "zip_bytes": len(response.body), "zip_sha256": sha256(response.body),
            "data_sha256": sha256(data_payload),
            "readme_sha256": sha256(readme_payload) if readme_payload else None,
            "archive_members": members,
        })
    current_url = f"{FRED_GRAPH_URL}?id={series_id}"
    current_response = fetch_bounded(current_url, 35, None, {"Accept": "text/csv"}, fetcher)
    (raw_dir / f"fred-current-{series_id.lower()}.csv").write_bytes(current_response.body)
    current = parse_current_history_csv(current_response.body, series_id)
    return {
        "series_id": series_id, "series_page_url": series_page, "download_page_url": download_page,
        "form_sha256": sha256(page.body), "form_method": form["method"],
        "available_vintage_date_count": len(form["available_vintage_dates"]),
        "selected_vintage_date_count": len(vintage_dates),
        "selected_vintage_first": vintage_dates[0], "selected_vintage_last": vintage_dates[-1],
        "batch_size": batch_size, "batch_count": len(batch_records), "batches": batch_records,
        "observation_range": observation_range, "series_metadata": metadata,
        "current_history": {
            "url": current_url, "bytes": len(current_response.body), "sha256": sha256(current_response.body),
            "observation_count": len(current), "first_observation_date": min(current) if current else None,
            "last_observation_date": max(current) if current else None,
        },
        "initial_rows": all_rows, "current_rows": current, "columns": headers,
    }


def reconcile_feature_series(rows: list[dict], current: dict[str, Decimal | None],
                             official_release_dates: set[str]) -> dict:
    by_date: dict[str, list[dict]] = {}
    for row in rows:
        by_date.setdefault(row["observation_date"], []).append(row)
    duplicates = sorted(k for k, v in by_date.items() if len(v) != 1)
    missing_values, invalid_values, unmatched_release_dates = [], [], []
    current_mismatches = []
    weekly_dates = sorted(by_date)
    weekly_gaps = []
    for previous, current_date in zip(weekly_dates, weekly_dates[1:]):
        delta = (date.fromisoformat(current_date) - date.fromisoformat(previous)).days
        if delta != 7:
            weekly_gaps.append({"previous": previous, "current": current_date, "days": delta})
    availability = []
    for obs, items in by_date.items():
        if len(items) != 1:
            continue
        row = items[0]
        if date.fromisoformat(obs).weekday() != 2:
            invalid_values.append({"observation_date": obs, "reason": "not_weekly_wednesday"})
        value = row["value"]
        if value is None:
            missing_values.append(obs)
        elif not value.is_finite() or value <= 0:
            invalid_values.append({"observation_date": obs, "reason": "non_finite_or_non_positive"})
        realtime = row["realtime_start_date"]
        if realtime not in official_release_dates:
            unmatched_release_dates.append({"observation_date": obs, "alfred_first_release_date": realtime})
        availability.append({
            "observation_date": obs, "alfred_first_release_date": realtime,
            "effective_availability_date": realtime,
        })
        current_value = current.get(obs)
        if value is not None and current_value is not None and value != current_value:
            current_mismatches.append(obs)
    return {
        "initial_release_row_count": len(rows),
        "unique_observation_date_count": len(by_date) - len(duplicates),
        "first_observation_date": min(by_date) if by_date else None,
        "last_observation_date": max(by_date) if by_date else None,
        "duplicate_observation_dates": duplicates,
        "missing_initial_values": missing_values,
        "invalid_observations": invalid_values,
        "weekly_frequency_gap_count": len(weekly_gaps),
        "weekly_frequency_gap_sample": weekly_gaps[:20],
        "unmatched_alfred_release_date_count": len(unmatched_release_dates),
        "unmatched_alfred_release_date_sample": unmatched_release_dates[:20],
        "official_release_date_matches": len(availability) - len(unmatched_release_dates),
        "availability_date_policy": "Use ALFRED realtime_start_date only when it is present in the official H.8 release-date index; retain unmatched dates and fail source acceptance.",
        "availability_date_audit_count": len(availability),
        "current_history_exact_value_match_count": max(0, len(rows) - len(duplicates) - len(missing_values) - len(invalid_values) - len(current_mismatches)),
        "current_history_value_revision_mismatch_count": len(current_mismatches),
        "current_history_value_revision_mismatch_sample": current_mismatches[:25],
        "current_history_missing_dates": sorted(set(by_date) - set(current)),
        "current_history_comparison_count": sum(1 for obs in by_date if obs in current),
        "availability_records_sample": availability[:10],
    }


def extract_boc_value(raw) -> str | None:
    if raw is None:
        return None
    if isinstance(raw, list):
        if not raw:
            return None
        raw = raw[0]
    if isinstance(raw, dict):
        raw = raw.get("v")
    if raw is None:
        return None
    value = str(raw).strip()
    return value if value not in {"", ".", "NA", "N/A"} else None


def parse_boc_group(payload: bytes) -> dict:
    data = json.loads(payload.decode("utf-8"))
    group = data.get("groupDetail", {})
    series = group.get("groupSeries", {})
    if not isinstance(series, dict) or not series:
        raise SourceSchemaError("Bank of Canada FX_RATES_DAILY group metadata has no groupSeries map")
    codes = sorted(code for code in series if re.fullmatch(r"FX[A-Z]{3}CAD", code) and code != "FXUSDCAD")
    if "FXUSDCAD" not in series or len(codes) < 20:
        raise SourceSchemaError("Bank of Canada FX group lacks USD/CAD plus at least 20 foreign-currency series")
    return {
        "group_name": group.get("name"), "group_label": group.get("label"),
        "description": group.get("description"), "metadata": group.get("metadata", {}),
        "all_series_codes": sorted(series), "eligible_foreign_series_codes": codes,
        "eligible_foreign_series_count": len(codes), "usd_denominator_series": "FXUSDCAD",
        "series_labels": {code: series[code].get("label") for code in sorted(series)},
    }


def parse_boc_observations(payload: bytes, all_codes: list[str]) -> tuple[dict[str, dict[str, Decimal]], dict]:
    data = json.loads(payload.decode("utf-8"))
    observations = data.get("observations")
    if not isinstance(observations, list):
        raise SourceSchemaError("Bank of Canada group observations response has no observations array")
    result, duplicates, invalid = {}, [], []
    missing, schema_keys = 0, set()
    for row in observations:
        if not isinstance(row, dict) or "d" not in row:
            raise SourceSchemaError("Bank of Canada observation row lacks its date key")
        obs = str(row["d"])
        date.fromisoformat(obs)
        schema_keys.update(row.keys())
        if obs in result:
            duplicates.append(obs)
            continue
        values = {}
        for code in all_codes:
            currency = code[2:5]
            raw_value = extract_boc_value(row.get(code))
            if raw_value is None:
                missing += 1
                continue
            try:
                value = Decimal(raw_value)
            except InvalidOperation:
                invalid.append({"date": obs, "series": code, "reason": "invalid_decimal"})
                continue
            if not value.is_finite() or value <= 0:
                invalid.append({"date": obs, "series": code, "reason": "non_finite_or_non_positive"})
                continue
            values[currency] = value
        result[obs] = values
    return result, {
        "observation_row_count": len(observations), "unique_date_count": len(result),
        "duplicate_dates": sorted(set(duplicates)), "invalid_value_count": len(invalid),
        "invalid_value_sample": invalid[:25], "missing_currency_value_count": missing,
        "observation_schema_keys": sorted(schema_keys),
    }


def build_usd_crosses(rates_by_date: dict[str, dict[str, Decimal]]) -> dict[str, dict[str, Decimal]]:
    crosses = {}
    for obs, rates in rates_by_date.items():
        usd_cad = rates.get("USD")
        if usd_cad is None or not usd_cad.is_finite() or usd_cad <= 0:
            crosses[obs] = {}
            continue
        row = {"CAD": Decimal(1) / usd_cad}
        for currency, cad_per_currency in rates.items():
            if currency != "USD" and cad_per_currency.is_finite() and cad_per_currency > 0:
                row[currency] = cad_per_currency / usd_cad
        crosses[obs] = row
    return crosses


def build_aligned_windows(h8_release_dates: list[str], rates_by_date: dict[str, dict[str, Decimal]],
                          start_date: date = BOC_STABLE_METHOD_START) -> dict:
    crosses = build_usd_crosses(rates_by_date)
    dates = sorted(crosses)
    date_objects = [date.fromisoformat(x) for x in dates]
    if len(dates) < 30:
        return {"non_overlapping_complete_windows": 0, "complete_windows_before_overlap": 0,
                "warmup_excluded": 0, "incomplete_windows": 0, "overlap_excluded": 0,
                "minimum_currencies_per_interval": 0, "first_window": None, "last_window": None}
    complete, warmup_excluded, incomplete, overlap_excluded = [], 0, 0, 0
    previous_end_index, minimum_currency_count = -1, None
    for release_text in sorted(set(h8_release_dates)):
        release = date.fromisoformat(release_text)
        if release < start_date:
            continue
        baseline_index = bisect.bisect_left(date_objects, release) - 1
        if baseline_index < 21:
            warmup_excluded += 1
            continue
        first_target_index = bisect.bisect_right(date_objects, release)
        if first_target_index + 5 >= len(dates):
            continue
        interval_counts, interval_medians = [], []
        for offset in range(5):
            left = crosses[dates[first_target_index + offset]]
            right = crosses[dates[first_target_index + offset + 1]]
            common = sorted(set(left) & set(right))
            if len(common) < 20:
                interval_counts.append(len(common))
                break
            squared_returns = []
            for currency in common:
                value = math.log(float(right[currency] / left[currency]))
                squared_returns.append(value * value)
            median_value = statistics.median(squared_returns)
            if not math.isfinite(median_value):
                interval_counts.append(0)
                break
            interval_counts.append(len(common))
            interval_medians.append(median_value)
        if len(interval_medians) != 5:
            incomplete += 1
            continue
        if first_target_index < previous_end_index:
            overlap_excluded += 1
            continue
        complete.append({
            "release_date": release_text, "baseline_date": dates[baseline_index],
            "target_start_date": dates[first_target_index], "target_end_date": dates[first_target_index + 5],
            "minimum_currency_count": min(interval_counts),
        })
        previous_end_index = first_target_index + 5
        minimum_currency_count = min(interval_counts) if minimum_currency_count is None else min(minimum_currency_count, *interval_counts)
    return {
        "non_overlapping_complete_windows": len(complete),
        "complete_windows_before_overlap": len(complete) + overlap_excluded,
        "warmup_excluded": warmup_excluded, "incomplete_windows": incomplete,
        "overlap_excluded": overlap_excluded, "minimum_currencies_per_interval": minimum_currency_count or 0,
        "first_window": complete[0] if complete else None, "last_window": complete[-1] if complete else None,
    }


def weekday_count(start: date, end: date) -> int:
    count, current = 0, start
    while current <= end:
        if current.weekday() < 5:
            count += 1
        current += timedelta(days=1)
    return count


def assess_boc_revision_policy(openapi_payload: bytes, background_payload: bytes,
                               observation_schema_keys: list[str]) -> dict:
    spec = openapi_payload.decode("utf-8", errors="replace")
    background = html_to_text(background_payload)
    paths_section = spec.split("paths:", 1)[-1]
    paths = re.findall(r"(?m)^\s{2}(/[^:\n]+):\s*$", paths_section)
    revision_paths = [p for p in paths if re.search(r"revision|vintage|real.?time|version", p, re.I)]
    version_fields = [key for key in observation_schema_keys
                      if re.search(r"revision|vintage|real.?time|version|published|release", key, re.I)]
    has_policy = bool(revision_paths and version_fields)
    return {
        "authoritative_per_observation_first_release_or_revision_history": has_policy,
        "documented_revision_or_vintage_api_paths": revision_paths,
        "observation_schema_version_fields": version_fields,
        "observation_schema_keys": observation_schema_keys,
        "backgrounder_mentions_methodology_changes": bool(re.search(r"methodology.{0,60}change|change.{0,60}methodology", background, re.I)),
        "backgrounder_has_per_observation_revision_policy": bool(re.search(r"per[- ]observation.{0,80}(revision|vintage|first release)", background, re.I)),
        "decision": "NOT_ESTABLISHED" if not has_policy else "REQUIRES_MANUAL_REVIEW",
        "reason": (
            "The documented Valet observation schema exposes dated current values without a per-observation vintage/version field or a documented revision-history endpoint. "
            "The backgrounder records methodology/currency-list changes but does not establish a per-observation first-publication or revision chronology."
            if not has_policy else
            "Potential versioned endpoints or fields were found; independent semantic review is still required."
        ),
        "openapi_sha256": sha256(openapi_payload), "backgrounder_sha256": sha256(background_payload),
        "openapi_paths_inspected": len(paths),
    }


def download_rows(raw_dir: Path, series_id: str) -> list[dict]:
    rows = []
    for path in sorted(raw_dir.glob(f"alfred-{series_id.lower()}-batch-*.zip")):
        data_payload, _, _ = parse_download(path.read_bytes())
        batch_rows, _ = parse_initial_release_rows(data_payload, series_id)
        rows.extend(batch_rows)
    return rows


def run_preflight(*, output_path, raw_dir, run_id, source_sha, source_comment_id,
                  source_control_pr, source_actor, github_sha, fetcher=fetch_request, now=None) -> dict:
    retrieved_at = (now or datetime.now(timezone.utc)).astimezone(timezone.utc)
    as_of = retrieved_at.date()
    output, raw = Path(output_path), Path(raw_dir)
    raw.mkdir(parents=True, exist_ok=True)
    result = {
        "candidate_id": CANDIDATE_ID, "run_id": str(run_id), "source_sha": source_sha,
        "github_sha": github_sha, "checked_out_commit_sha": github_sha,
        "source_comment_id": str(source_comment_id), "source_control_pr": str(source_control_pr),
        "source_actor": source_actor, "retrieved_at_utc": retrieved_at.isoformat().replace("+00:00", "Z"),
        "execution_status": "ERROR", "source_acceptance": "NOT_ACCEPTED",
        "feature_source_acceptance": "NOT_ACCEPTED", "target_source_acceptance": "NOT_ACCEPTED",
        "source_evidence_tier": "SAMPLE_ONLY", "errors": [],
        "limitations": [
            "H.8 is a weekly Wednesday-ending aggregate; its collection methodology changed effective with the 2025-04-11 release.",
            "Bank of Canada daily averages are indicative rates, not executable closing prices or transaction prices.",
            "Bank of Canada methodology and currency-universe changes are retained as structural breaks.",
            "No model, backtest, PnL calculation or strategy decision is authorized by this source-only preflight.",
        ],
        "source_urls": {
            "h8_release_index": H8_INDEX_URL,
            "h8_release_dates_json": H8_RELEASE_DATES_URL,
            "alfred_series": {sid: f"{ALFRED_BASE}?seid={sid}" for sid in ("TOTCI", "TOTLL")},
            "fred_current_history": {sid: f"{FRED_GRAPH_URL}?id={sid}" for sid in ("TOTCI", "TOTLL")},
            "bank_of_canada_group": BOC_GROUP_URL, "bank_of_canada_observations": BOC_OBSERVATIONS_URL,
            "bank_of_canada_backgrounder": BOC_BACKGROUND_URL, "bank_of_canada_valet_docs": BOC_DOCS_URL,
            "bank_of_canada_openapi": BOC_OPENAPI_URL,
        },
    }
    try:
        validate_provenance(source_comment_id, source_control_pr, source_actor, source_sha, github_sha)
        h8_response = fetch_bounded(H8_INDEX_URL, 35, None, {"Accept": "text/html"}, fetcher)
        (raw / "h8-release-index.html").write_bytes(h8_response.body)
        release_dates_response = fetch_bounded(
            H8_RELEASE_DATES_URL, 35, None, {"Accept": "application/json"}, fetcher
        )
        (raw / "h8-release-dates.json").write_bytes(release_dates_response.body)
        h8 = parse_h8_release_index(h8_response.body, release_dates_response.body)
        official_dates = set(h8["release_dates"])
        if not h8["latest_link_matches_last_update"]:
            raise SourceSchemaError("H.8 latest release link does not match Last Update")

        feature_results, feature_acceptances = {}, []
        for series_id in ("TOTCI", "TOTLL"):
            downloaded = download_alfred_initial_release(series_id, as_of, raw, fetcher)
            summary = reconcile_feature_series(downloaded["initial_rows"], downloaded["current_rows"], official_dates)
            metadata = downloaded["series_metadata"]
            metadata_ok = all((
                metadata["unit_labels_consistent"], metadata["frequency_labels_consistent"],
                metadata["seasonal_adjustment_labels_consistent"], metadata["metadata_intervals_contiguous"],
            ))
            feature_ok = (
                summary["unique_observation_date_count"] >= 1200
                and not summary["duplicate_observation_dates"] and not summary["missing_initial_values"]
                and not summary["invalid_observations"] and summary["weekly_frequency_gap_count"] == 0
                and summary["unmatched_alfred_release_date_count"] == 0 and metadata_ok
            )
            feature_acceptances.append(feature_ok)
            feature_results[series_id] = {
                "series_id": series_id, "form_sha256": downloaded["form_sha256"],
                "available_vintage_date_count": downloaded["available_vintage_date_count"],
                "selected_vintage_date_count": downloaded["selected_vintage_date_count"],
                "selected_vintage_first": downloaded["selected_vintage_first"],
                "selected_vintage_last": downloaded["selected_vintage_last"],
                "batch_size": downloaded["batch_size"], "batch_count": downloaded["batch_count"],
                "batches": downloaded["batches"], "columns": downloaded["columns"],
                "observation_range": downloaded["observation_range"],
                "series_metadata": metadata, "current_history": downloaded["current_history"],
                "reconciliation": summary, "source_acceptance": "ACCEPTED" if feature_ok else "NOT_ACCEPTED",
            }
        ci_dates = {row["observation_date"] for row in download_rows(raw, "TOTCI")}
        ll_dates = {row["observation_date"] for row in download_rows(raw, "TOTLL")}
        paired_dates = sorted(ci_dates & ll_dates)
        feature_pair_ok = len(paired_dates) >= 1200 and ci_dates == ll_dates and all(feature_acceptances)
        result["h8_feature_source"] = {
            "official_release_index": h8, "paired_observation_count": len(paired_dates),
            "first_paired_observation_date": paired_dates[0] if paired_dates else None,
            "last_paired_observation_date": paired_dates[-1] if paired_dates else None,
            "series_date_sets_identical": ci_dates == ll_dates,
            "totci": feature_results["TOTCI"], "totll": feature_results["TOTLL"],
            "totll_title_history": feature_results["TOTLL"]["series_metadata"]["title_intervals"],
            "acceptance_gates": {
                "at_least_1200_paired_weekly_observations": len(paired_dates) >= 1200,
                "paired_series_date_sets_identical": ci_dates == ll_dates,
                "both_series_individually_complete": all(feature_acceptances),
                "official_release_date_calendar_reconciled": all(
                    feature_results[sid]["reconciliation"]["unmatched_alfred_release_date_count"] == 0
                    for sid in ("TOTCI", "TOTLL")),
                "units_frequency_seasonal_adjustment_stable": all(
                    feature_results[sid]["series_metadata"]["unit_labels_consistent"]
                    and feature_results[sid]["series_metadata"]["frequency_labels_consistent"]
                    and feature_results[sid]["series_metadata"]["seasonal_adjustment_labels_consistent"]
                    and feature_results[sid]["series_metadata"]["metadata_intervals_contiguous"]
                    for sid in ("TOTCI", "TOTLL")),
            },
        }
        result["feature_source_acceptance"] = "ACCEPTED" if feature_pair_ok else "NOT_ACCEPTED"

        group_response = fetch_bounded(BOC_GROUP_URL, 35, None, {"Accept": "application/json"}, fetcher)
        (raw / "boc-group.json").write_bytes(group_response.body)
        group = parse_boc_group(group_response.body)
        all_codes = group["all_series_codes"]
        background_response = fetch_bounded(BOC_BACKGROUND_URL, 35, None, {"Accept": "text/html"}, fetcher)
        docs_response = fetch_bounded(BOC_DOCS_URL, 35, None, {"Accept": "text/html"}, fetcher)
        openapi_response = fetch_bounded(BOC_OPENAPI_URL, 35, None, {"Accept": "text/yaml, text/plain, */*"}, fetcher)
        (raw / "boc-backgrounder.html").write_bytes(background_response.body)
        (raw / "boc-valet-docs.html").write_bytes(docs_response.body)
        (raw / "boc-openapi.yml").write_bytes(openapi_response.body)

        rates_by_date, chunk_records, duplicate_chunk_dates = {}, [], []
        chunk_start = BOC_HISTORY_START
        while chunk_start <= as_of:
            chunk_end = min(date(chunk_start.year, 12, 31), as_of)
            query = urlencode({"start_date": chunk_start.isoformat(), "end_date": chunk_end.isoformat()})
            url = f"{BOC_OBSERVATIONS_URL}?{query}"
            response = fetch_bounded(url, 50, None, {"Accept": "application/json"}, fetcher)
            (raw / f"boc-observations-{chunk_start.year}.json").write_bytes(response.body)
            chunk, summary = parse_boc_observations(response.body, all_codes)
            for obs, values in chunk.items():
                if obs in rates_by_date:
                    duplicate_chunk_dates.append(obs)
                else:
                    rates_by_date[obs] = values
            chunk_records.append({
                "start_date": chunk_start.isoformat(), "end_date": chunk_end.isoformat(),
                "bytes": len(response.body), "sha256": sha256(response.body), **summary,
            })
            chunk_start = chunk_end + timedelta(days=1)

        boc_dates = sorted(rates_by_date)
        crosses = build_usd_crosses(rates_by_date)
        eligible_counts = {d: len(crosses[d]) for d in boc_dates}
        expected_weekdays = weekday_count(BOC_STABLE_METHOD_START, as_of)
        qualifying_days = sum(
            1 for d, count in eligible_counts.items()
            if date.fromisoformat(d) >= BOC_STABLE_METHOD_START and count >= 20
        )
        daily_coverage = qualifying_days / expected_weekdays if expected_weekdays else 0.0
        invalid_count = sum(chunk["invalid_value_count"] for chunk in chunk_records)
        duplicate_count = sum(len(chunk["duplicate_dates"]) for chunk in chunk_records) + len(set(duplicate_chunk_dates))
        aligned = build_aligned_windows(h8["release_dates"], rates_by_date)
        sample_schema = next((chunk["observation_schema_keys"] for chunk in chunk_records if chunk["observation_schema_keys"]), [])
        revision_policy = assess_boc_revision_policy(openapi_response.body, background_response.body, sample_schema)
        target_gates = {
            "at_least_20_eligible_currencies_on_every_target_interval": aligned["minimum_currencies_per_interval"] >= 20,
            "at_least_95_percent_daily_coverage_since_stable_method_start": daily_coverage >= 0.95,
            "no_duplicate_dates": duplicate_count == 0,
            "no_invalid_nonpositive_or_nonfinite_values": invalid_count == 0,
            "at_least_200_complete_nonoverlapping_windows": aligned["non_overlapping_complete_windows"] >= 200,
            "authoritative_per_observation_first_release_or_revision_policy": revision_policy["authoritative_per_observation_first_release_or_revision_history"],
        }
        target_ok = all(target_gates.values())
        stable_counts = [count for d, count in eligible_counts.items() if date.fromisoformat(d) >= BOC_STABLE_METHOD_START]
        result["bank_of_canada_target_source"] = {
            "group": group, "history_start_requested": BOC_HISTORY_START.isoformat(),
            "stable_method_start": BOC_STABLE_METHOD_START.isoformat(), "retrieval_end": as_of.isoformat(),
            "chunk_count": len(chunk_records), "chunks": chunk_records,
            "observation_date_count": len(boc_dates), "first_observation_date": boc_dates[0] if boc_dates else None,
            "last_observation_date": boc_dates[-1] if boc_dates else None,
            "duplicate_date_count": duplicate_count, "invalid_value_count": invalid_count,
            "missing_currency_value_count": sum(chunk["missing_currency_value_count"] for chunk in chunk_records),
            "eligible_currency_count_minimum_since_method_start": min(stable_counts) if stable_counts else 0,
            "eligible_currency_count_maximum_since_method_start": max(stable_counts) if stable_counts else 0,
            "daily_coverage": {
                "dates_with_at_least_20_eligible_currencies": qualifying_days,
                "expected_weekdays_since_method_start": expected_weekdays, "coverage_ratio": daily_coverage,
            },
            "aligned_forecast_windows": aligned, "revision_policy": revision_policy,
            "acceptance_gates": target_gates, "source_acceptance": "ACCEPTED" if target_ok else "NOT_ACCEPTED",
            "limitations": [
                "Daily average exchange rates are indicative and not executable transaction prices.",
                "The currency universe and methodology changed in May 2017, January 2020 and May 2026.",
                "The 95% coverage denominator conservatively includes every weekday after May 2017, including public holidays.",
            ],
            "documentation_hashes": {
                "backgrounder_sha256": sha256(background_response.body),
                "valet_docs_sha256": sha256(docs_response.body),
                "openapi_sha256": sha256(openapi_response.body),
            },
        }
        result["target_source_acceptance"] = "ACCEPTED" if target_ok else "NOT_ACCEPTED"
        result["source_acceptance"] = (
            "ACCEPTED" if result["feature_source_acceptance"] == "ACCEPTED" and target_ok else "NOT_ACCEPTED"
        )
        result["source_evidence_tier"] = "PROVISIONAL" if result["feature_source_acceptance"] == "ACCEPTED" else "SAMPLE_ONLY"
        result["source_acceptance_reasons"] = []
        if result["feature_source_acceptance"] != "ACCEPTED":
            result["source_acceptance_reasons"].append("The H.8 feature panel did not pass every paired-history, metadata, value and official-release-date gate.")
        if not target_ok:
            failed = [name for name, passed in target_gates.items() if not passed]
            result["source_acceptance_reasons"].append("The Bank of Canada target source failed frozen gates: " + ", ".join(failed) + ".")
        result["execution_status"] = "COMPLETED"
        result["raw_artifact_files"] = sorted(p.name for p in raw.iterdir() if p.is_file())
    except Exception as exc:
        result["errors"].append({"stage": "h8_boc_source_preflight", "error": f"{type(exc).__name__}: {exc}"})
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2, sort_keys=True, default=str) + "\n", encoding="utf-8")
    return result


def main() -> int:
    parser = argparse.ArgumentParser()
    for name in ("output", "raw-dir", "run-id", "source-sha", "source-comment-id",
                 "source-control-pr", "source-actor", "github-sha"):
        parser.add_argument("--" + name, required=True)
    args = parser.parse_args()
    result = run_preflight(
        output_path=args.output, raw_dir=args.raw_dir, run_id=args.run_id,
        source_sha=args.source_sha, source_comment_id=args.source_comment_id,
        source_control_pr=args.source_control_pr, source_actor=args.source_actor,
        github_sha=args.github_sha,
    )
    print(json.dumps({key: result.get(key) for key in (
        "execution_status", "source_acceptance", "feature_source_acceptance",
        "target_source_acceptance", "source_acceptance_reasons", "errors",
    )}, indent=2))
    return 0 if result.get("execution_status") == "COMPLETED" else 1


if __name__ == "__main__":
    raise SystemExit(main())
