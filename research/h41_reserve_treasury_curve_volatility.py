#!/usr/bin/env python3
"""Frozen forecast test: first-release reserve contraction -> Treasury curve variance."""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import re
import urllib.request
import xml.etree.ElementTree as ET
from bisect import bisect_right
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import date, datetime, timezone
from pathlib import Path
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

import numpy as np

from research.h41_alfred_initial_release_preflight import (
    DOWNLOAD_PAGE,
    SERIES_PAGE,
    eligible_vintage_dates,
    fetch_request,
    parse_download,
    parse_download_form,
    parse_initial_release_rows,
    parse_units,
    reconcile,
    scale_for,
)

HYPOTHESIS_ID = "QFR-2026-12-01-H41-RESERVE-SUPPLY-TREASURY-CURVE-VOL-01"

H41_SOURCE_MANIFEST_PATH = Path(
    "reports/generated/h41-reserve-source-preflight/46347784441/preflight.json"
)
H41_ALFRED_PREFLIGHT_PATH = Path(
    "reports/generated/h41-alfred-initial-release-preflight/46384223298/preflight.json"
)
H41_SOURCE_MANIFEST_GIT_BLOB_SHA = "83a815f5c46d79a63ab7ff7fb4609294e17deb2b"
H41_ALFRED_PREFLIGHT_GIT_BLOB_SHA = "24e4a21018d5f537981e94648da8c827ee90fb8b"
H41_DATA_SHA256 = "8b6f51125628c7697e5854299d8613496de6fab00b170898a5ed68a679605927"
H41_README_SHA256 = "4a3338af6b1335d1d95cacfe34bf43477db8d9e368428326533617b6c1ccbc44"
H41_SELECTED_VINTAGE_COUNT = 1158
H41_SELECTED_VINTAGE_DATES_SHA256 = "39f83542c5ce790647cc0f71abbcc2d3d17cb88ebcd64af34183786edeb37eb8"
H41_EXPECTED_OBSERVATIONS = 465

SAMPLE_CUTOFF_DATE = date(2026, 11, 30)
TREASURY_START_YEAR = 2018
TREASURY_END_YEAR = 2026
TREASURY_URL = (
    "https://home.treasury.gov/resource-center/data-chart-center/"
    "interest-rates/pages/xml"
)
MATURITY_FIELDS = {
    "2Y": "BC_2YEAR",
    "5Y": "BC_5YEAR",
    "10Y": "BC_10YEAR",
    "30Y": "BC_30YEAR",
}
MIN_TREASURY_ROWS = 2000
MIN_TREASURY_COMPLETE_FRACTION = 0.995
MAX_TREASURY_AGE_DAYS = 7

FORECAST_HORIZON = 5
BASELINE_WINDOWS = (5, 22)
PURGE_SAMPLES = 1
MIN_TRAIN_ROWS = 200
MIN_VALIDATION_ROWS = 60
MIN_TEST_ROWS = 60

BOOTSTRAP_REPLICATIONS = 2000
BOOTSTRAP_BLOCK_LENGTH = 4
BOOTSTRAP_SEED = 20261201

USER_AGENT = (
    "QFR-H41-Treasury-Curve-Volatility/1.0 "
    "(https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH)"
)


class SourceAcceptanceFailure(RuntimeError):
    """The source request ran, but a preregistered data-quality gate failed."""


def git_blob_sha(raw: bytes) -> str:
    header = b"blob " + str(len(raw)).encode("ascii") + b"\0"
    return hashlib.sha1(header + raw).hexdigest()


def sha256(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def local_name(tag: str) -> str:
    return tag.rsplit("}", 1)[-1].split(":")[-1]


def as_float(value: str | None) -> float | None:
    if value is None:
        return None
    token = value.strip()
    if not token or token in {".", "NA", "N/A", "null"}:
        return None
    try:
        result = float(token)
    except ValueError:
        return None
    return result if math.isfinite(result) else None


def validate_alfred_readme(
    readme_text: str,
    selected_vintages: list[str],
    periods: list[dict],
) -> dict:
    text = readme_text.replace("\r\n", "\n")
    required_phrases = [
        "Series ID: WRESBAL",
        "Output Format: Observations, Initial Release Only",
        "Board of Governors of the Federal Reserve System (US)",
        "H.4.1 Factors Affecting Reserve Balances",
        "Weekly, Ending Wednesday",
        "Not Seasonally Adjusted",
        "Reserve Balances with Federal Reserve Banks",
        "Reserve Balances With Federal Reserve Banks: Week Average",
        "Jan 1991 to date: Federal Reserve Board, H.4.1.",
    ]
    missing_phrases = [phrase for phrase in required_phrases if phrase.lower() not in text.lower()]
    latest_unit_end = max((period["end"] for period in periods), default=None)
    unit_checks = []
    for period in periods:
        unit_ok = str(period["unit"]).lower() in text.lower()
        start_ok = str(period["start"]) in text
        end = str(period["end"])
        end_ok = end in text or (end == latest_unit_end and "current" in text.lower())
        unit_checks.append({
            "unit": period["unit"],
            "start": period["start"],
            "end": period["end"],
            "unit_present": unit_ok,
            "start_present": start_ok,
            "end_or_current_present": end_ok,
            "accepted": unit_ok and start_ok and end_ok,
        })

    marker = "Vintage Dates Specified:"
    parsed_vintages = []
    if marker in text:
        lines = text.split(marker, 1)[1].splitlines()
        started = False
        for line in lines:
            token = line.strip()
            if not token:
                continue
            if token and set(token) == {"-"}:
                if not started:
                    started = True
                    continue
                break
            if started and re.fullmatch(r"\d{4}-\d{2}-\d{2}", token):
                parsed_vintages.append(token)
    if parsed_vintages == selected_vintages:
        vintage_match_mode = "EXACT"
    elif (
        selected_vintages
        and selected_vintages[0] == "2004-09-02"
        and parsed_vintages == selected_vintages[1:]
    ):
        # ALFRED's selection form exposes the series-inception vintage
        # (2004-09-02), while its README date list begins at the first
        # observation vintage (2004-09-09). The pinned prior preflight
        # records the same 1,158-date form selection. Keep this explicit.
        vintage_match_mode = "OMITS_FIRST_SERIES_INCEPTION_DATE"
    else:
        vintage_match_mode = "MISMATCH"
    vintage_match = vintage_match_mode != "MISMATCH"
    missing_from_readme = [value for value in selected_vintages if value not in parsed_vintages]
    extra_in_readme = [value for value in parsed_vintages if value not in selected_vintages]
    file_created_match = re.search(r"(?m)^File Created:\s*(.+)$", text)
    checks = {
        "required_series_release_frequency_and_notes": not missing_phrases,
        "unit_history_matches_pinned_periods": all(item["accepted"] for item in unit_checks),
        "vintage_list_matches_exactly_or_known_inception_omission": vintage_match,
        "file_created_timestamp_present": file_created_match is not None,
    }
    return {
        "accepted": all(checks.values()),
        "checks": checks,
        "missing_phrases": missing_phrases,
        "unit_period_checks": unit_checks,
        "vintage_date_count": len(parsed_vintages),
        "selected_vintage_count": len(selected_vintages),
        "vintage_dates_match": vintage_match,
        "vintage_match_mode": vintage_match_mode,
        "missing_from_readme": missing_from_readme,
        "extra_in_readme": extra_in_readme,
        "vintage_first": parsed_vintages[0] if parsed_vintages else None,
        "vintage_last": parsed_vintages[-1] if parsed_vintages else None,
        "file_created_timestamp": file_created_match.group(1).strip() if file_created_match else None,
    }


def parse_treasury_xml(raw: bytes) -> dict[date, dict[str, float | None]]:
    root = ET.fromstring(raw)
    output: dict[date, dict[str, float | None]] = {}
    required = {"NEW_DATE", *MATURITY_FIELDS.values()}
    for entry in root.iter():
        if local_name(entry.tag) != "entry":
            continue
        fields: dict[str, str | None] = {}
        for element in entry.iter():
            name = local_name(element.tag)
            if name in required:
                fields[name] = element.text
        if not fields.get("NEW_DATE"):
            continue
        day = date.fromisoformat(str(fields["NEW_DATE"])[:10])
        if day in output:
            raise ValueError(f"duplicate Treasury observation date: {day.isoformat()}")
        output[day] = {
            maturity: as_float(fields.get(field))
            for maturity, field in MATURITY_FIELDS.items()
        }
    if not output:
        raise ValueError("Treasury XML contained no dated yield-curve entries")
    return output


def fetch_bytes(url: str, timeout: int = 60) -> bytes:
    request = urllib.request.Request(
        url,
        headers={"User-Agent": USER_AGENT, "Accept": "application/atom+xml, application/xml, */*"},
    )
    with urllib.request.urlopen(request, timeout=timeout) as response:
        if response.status != 200:
            raise RuntimeError(f"HTTP {response.status} for {url}")
        return response.read()


def fetch_treasury_year(year: int) -> tuple[int, dict[date, dict[str, float | None]], str, str]:
    url = (
        f"{TREASURY_URL}?data=daily_treasury_yield_curve"
        f"&field_tdr_date_value={year}"
    )
    raw = fetch_bytes(url)
    rows = parse_treasury_xml(raw)
    return year, rows, sha256(raw), url


def fetch_treasury_history() -> tuple[dict[date, dict[str, float | None]], dict, dict]:
    years = list(range(TREASURY_START_YEAR, TREASURY_END_YEAR + 1))
    by_date: dict[date, dict[str, float | None]] = {}
    hashes: dict[str, str] = {}
    urls: dict[str, str] = {}
    year_counts: dict[str, int] = {}
    with ThreadPoolExecutor(max_workers=5) as pool:
        futures = [pool.submit(fetch_treasury_year, year) for year in years]
        for future in as_completed(futures):
            year, rows, digest, url = future.result()
            hashes[str(year)] = digest
            urls[str(year)] = url
            year_counts[str(year)] = len(rows)
            for day, values in rows.items():
                if day > SAMPLE_CUTOFF_DATE:
                    continue
                if day in by_date:
                    raise ValueError(f"duplicate Treasury date across years: {day.isoformat()}")
                by_date[day] = values
    by_date = dict(sorted(by_date.items()))
    dates = list(by_date)
    complete = [
        day for day, values in by_date.items()
        if all(values.get(maturity) is not None for maturity in MATURITY_FIELDS)
    ]
    missing_by_maturity = {
        maturity: sum(values.get(maturity) is None for values in by_date.values())
        for maturity in MATURITY_FIELDS
    }
    latest = dates[-1] if dates else None
    first = dates[0] if dates else None
    coverage = {
        "first_date": first.isoformat() if first else None,
        "latest_date": latest.isoformat() if latest else None,
        "observation_count": len(dates),
        "complete_four_maturity_rows": len(complete),
        "complete_fraction": len(complete) / len(dates) if dates else 0.0,
        "missing_by_maturity": missing_by_maturity,
        "age_days_at_frozen_cutoff": (
            (SAMPLE_CUTOFF_DATE - latest).days if latest else None
        ),
        "per_year_rows": year_counts,
    }
    source = {
        "provider": "U.S. Treasury daily par-yield-curve XML",
        "urls": dict(sorted(urls.items())),
        "sha256_by_year": dict(sorted(hashes.items())),
        "sample_cutoff_date": SAMPLE_CUTOFF_DATE.isoformat(),
        "maturities": list(MATURITY_FIELDS),
        "coverage": coverage,
    }
    accepted = (
        len(dates) >= MIN_TREASURY_ROWS
        and len(complete) == len(dates)
        and coverage["complete_fraction"] >= MIN_TREASURY_COMPLETE_FRACTION
        and first is not None
        and first <= date(2018, 1, 10)
        and latest is not None
        and 0 <= coverage["age_days_at_frozen_cutoff"] <= MAX_TREASURY_AGE_DAYS
    )
    return by_date, source, {"accepted": accepted, "complete_dates": complete}


def download_h41_initial_release() -> tuple[list[dict], dict, dict]:
    source_manifest_raw = H41_SOURCE_MANIFEST_PATH.read_bytes()
    if git_blob_sha(source_manifest_raw) != H41_SOURCE_MANIFEST_GIT_BLOB_SHA:
        raise SourceAcceptanceFailure("pinned official H.4.1 crosswalk Git blob SHA changed")
    source_manifest = json.loads(source_manifest_raw.decode("utf-8"))
    if (
        source_manifest.get("execution_status") != "COMPLETED"
        or source_manifest.get("release_summary", {}).get("failed_release_pages") != 0
        or len(source_manifest.get("release_pages", [])) != H41_EXPECTED_OBSERVATIONS
        or source_manifest.get("release_summary", {}).get("parsed_releases") != H41_EXPECTED_OBSERVATIONS
    ):
        raise SourceAcceptanceFailure("pinned official H.4.1 crosswalk is incomplete")

    preflight_raw = H41_ALFRED_PREFLIGHT_PATH.read_bytes()
    if git_blob_sha(preflight_raw) != H41_ALFRED_PREFLIGHT_GIT_BLOB_SHA:
        raise SourceAcceptanceFailure("pinned ALFRED preflight Git blob SHA changed")
    preflight = json.loads(preflight_raw.decode("utf-8"))
    if (
        preflight.get("execution_status") != "COMPLETED"
        or preflight.get("feature_source_acceptance") != "PROVISIONAL_ACCEPTED"
        or preflight.get("data", {}).get("expected_h41_observations") != H41_EXPECTED_OBSERVATIONS
        or preflight.get("data", {}).get("current_archive_exact_value_matches") != H41_EXPECTED_OBSERVATIONS
        or preflight.get("data", {}).get("full_observation_and_conservative_availability_coverage") is not True
        or preflight.get("download", {}).get("data_file_sha256") != H41_DATA_SHA256
        or preflight.get("download", {}).get("readme_sha256") != H41_README_SHA256
    ):
        raise SourceAcceptanceFailure("pinned ALFRED initial-release preflight failed its feature-source gates")

    form_response = fetch_request(
        DOWNLOAD_PAGE, 30, None, {"Referer": SERIES_PAGE}
    )
    if form_response.status != 200 or not form_response.body:
        raise RuntimeError(f"ALFRED download form HTTP {form_response.status}")
    form = parse_download_form(
        form_response.body, form_response.final_url or DOWNLOAD_PAGE
    )
    series_response = fetch_request(
        SERIES_PAGE, 30, None, {"Referer": DOWNLOAD_PAGE}
    )
    if series_response.status != 200 or not series_response.body:
        raise RuntimeError(f"ALFRED series page HTTP {series_response.status}")
    periods = parse_units(series_response.body)
    if periods != preflight.get("series_page", {}).get("unit_periods"):
        raise SourceAcceptanceFailure("ALFRED WRESBAL unit-history intervals changed")

    selected_vintages = eligible_vintage_dates(
        form["available_vintage_dates"], SAMPLE_CUTOFF_DATE
    )
    selected_vintage_dates_sha256 = sha256("\n".join(selected_vintages).encode("utf-8"))
    if (
        len(selected_vintages) != H41_SELECTED_VINTAGE_COUNT
        or selected_vintage_dates_sha256 != H41_SELECTED_VINTAGE_DATES_SHA256
        or selected_vintage_dates_sha256 != preflight.get("download_request_probe", {}).get("selected_vintage_dates_sha256")
    ):
        raise SourceAcceptanceFailure(
            "ALFRED selected-vintage date list differs from the frozen preflight."
        )
    params = dict(form["params"])
    params["form[selected_vintage_dates][]"] = selected_vintages
    params.setdefault("form[entered_vintage_dates]", "")

    if form["method"] == "GET":
        parts = urlsplit(form["action"])
        query = list(parse_qsl(parts.query, keep_blank_values=True)) + list(params.items())
        download_url = urlunsplit((
            parts.scheme, parts.netloc, parts.path,
            urlencode(query, doseq=True), parts.fragment,
        ))
        response = fetch_request(
            download_url, 90, None,
            {"Referer": DOWNLOAD_PAGE, "Accept": "application/zip, application/octet-stream, */*"},
        )
    else:
        response = fetch_request(
            form["action"], 90, urlencode(params, doseq=True).encode(),
            {
                "Referer": DOWNLOAD_PAGE,
                "Origin": "https://alfred.stlouisfed.org",
                "Accept": "application/zip, application/octet-stream, */*",
                "Content-Type": "application/x-www-form-urlencoded",
            },
        )
    if response.status != 200 or not response.body:
        raise RuntimeError(f"ALFRED initial-release ZIP HTTP {response.status}")
    data_payload, readme_payload, members = parse_download(response.body)
    data_digest = sha256(data_payload)
    readme_digest = sha256(readme_payload) if readme_payload is not None else None
    if data_digest != H41_DATA_SHA256:
        raise SourceAcceptanceFailure(
            f"ALFRED initial-release data snapshot changed: data={data_digest}"
        )
    readme_hash_match = readme_digest == H41_README_SHA256
    readme_text = readme_payload.decode("utf-8-sig", errors="replace") if readme_payload else ""

    rows, headers = parse_initial_release_rows(data_payload)
    counts = reconcile(rows, source_manifest, periods)
    readme_semantics = validate_alfred_readme(
        readme_text,
        selected_vintages,
        periods,
    )
    if (
        len(rows) != H41_EXPECTED_OBSERVATIONS
        or counts.get("full_observation_and_conservative_availability_coverage") is not True
        or counts.get("current_archive_exact_value_matches") != H41_EXPECTED_OBSERVATIONS
        or counts.get("current_archive_value_mismatch_count") != 0
    ):
        raise SourceAcceptanceFailure(
            "ALFRED initial-release rows do not fully reconcile to the pinned H.4.1 crosswalk"
        )

    release_by_observation = {
        str(item["week_ended"]): item
        for item in source_manifest["release_pages"]
    }
    normalized = []
    for row in rows:
        obs = row["observation_date"]
        official = release_by_observation.get(obs)
        if official is None:
            raise SourceAcceptanceFailure(f"ALFRED observation has no official H.4.1 crosswalk: {obs}")
        alfred_date = date.fromisoformat(row["realtime_start_date"])
        official_date = date.fromisoformat(str(official["release_date"]))
        effective_date = max(alfred_date, official_date)
        scale = scale_for(row["realtime_start_date"], periods)
        if scale is None or row["value"] is None:
            raise SourceAcceptanceFailure(f"ALFRED unit/value unavailable for {obs}")
        value_millions = float(row["value"] * scale)
        official_value = float(official["fields"]["reserve_balances"])
        if value_millions != official_value:
            raise SourceAcceptanceFailure(f"ALFRED/current H.4.1 value mismatch for {obs}")
        normalized.append({
            "observation_date": date.fromisoformat(obs),
            "official_release_date": official_date,
            "alfred_realtime_start_date": alfred_date,
            "effective_release_date": effective_date,
            "reserve_value_millions": value_millions,
        })
    normalized.sort(key=lambda item: item["observation_date"])
    if len({item["observation_date"] for item in normalized}) != H41_EXPECTED_OBSERVATIONS:
        raise SourceAcceptanceFailure("duplicate or missing H.4.1 observation dates")

    info = {
        "provider": "ALFRED WRESBAL initial-release-only observations",
        "series_id": "WRESBAL",
        "data_file_sha256": data_digest,
        "readme_sha256": readme_digest,
        "readme_hash_match": readme_hash_match,
        "readme_semantics": readme_semantics,
        "readme_preview": readme_text[:3000],
        "zip_sha256": sha256(response.body),
        "zip_bytes": len(response.body),
        "archive_members": members,
        "selected_vintage_date_count": len(selected_vintages),
        "selected_vintage_dates_sha256": selected_vintage_dates_sha256,
        "header_columns": headers,
        "observation_count": len(normalized),
        "first_observation_date": normalized[0]["observation_date"].isoformat(),
        "latest_observation_date": normalized[-1]["observation_date"].isoformat(),
        "official_release_vs_alfred_date_audit": counts,
        "pinned_h41_crosswalk_blob_sha": H41_SOURCE_MANIFEST_GIT_BLOB_SHA,
        "pinned_alfred_preflight_blob_sha": H41_ALFRED_PREFLIGHT_GIT_BLOB_SHA,
        "feature_source_acceptance": "PROVISIONAL_ACCEPTED",
    }
    return normalized, info, {
        "official_release_pages": source_manifest["release_pages"],
        "unit_periods": periods,
        "alfred_zip": response.body,
        "alfred_data": data_payload,
        "alfred_readme": readme_payload or b"",
        "selected_vintage_dates": ("\n".join(selected_vintages) + "\n").encode("utf-8"),
    }


def daily_curve_variance(
    yield_rows: dict[date, dict[str, float | None]]
) -> tuple[list[date], dict[date, float]]:
    dates = sorted(yield_rows)
    daily: dict[date, float] = {}
    for index in range(1, len(dates)):
        day = dates[index]
        prior = dates[index - 1]
        current_values = yield_rows[day]
        prior_values = yield_rows[prior]
        if not all(
            current_values.get(m) is not None and prior_values.get(m) is not None
            for m in MATURITY_FIELDS
        ):
            continue
        squared_changes = [
            ((float(current_values[m]) - float(prior_values[m])) * 100.0) ** 2
            for m in MATURITY_FIELDS
        ]
        daily[day] = float(np.mean(squared_changes))
    return dates, daily


def log_positive(value: float) -> float:
    if not math.isfinite(value) or value < 0:
        raise ValueError(f"invalid realized variance value: {value}")
    return math.log(max(value, 1e-12))


def build_samples(
    h41_rows: list[dict],
    yield_rows: dict[date, dict[str, float | None]],
) -> tuple[list[dict], list[dict], list[dict], list[dict]]:
    dates, daily_var = daily_curve_variance(yield_rows)
    samples: list[dict] = []
    source_panel: list[dict] = []
    excluded: list[dict] = []
    previous_target_dates: set[date] = set()

    ordered_h41 = sorted(h41_rows, key=lambda item: item["observation_date"])
    for index, row in enumerate(ordered_h41):
        base = {
            "observation_date": row["observation_date"].isoformat(),
            "official_release_date": row["official_release_date"].isoformat(),
            "alfred_realtime_start_date": row["alfred_realtime_start_date"].isoformat(),
            "effective_release_date": row["effective_release_date"].isoformat(),
            "reserve_value_millions": row["reserve_value_millions"],
            "reserve_contraction_pct": None,
            "availability_session": None,
            "baseline_cutoff_date": None,
            "target_start_date": None,
            "target_end_date": None,
            "eligibility_status": "EXCLUDED",
            "exclusion_reason": None,
        }
        if index == 0:
            base["exclusion_reason"] = "NO_PRIOR_WEEKLY_RESERVE_OBSERVATION"
            source_panel.append(base)
            excluded.append({"observation_date": base["observation_date"], "reason": base["exclusion_reason"]})
            continue
        prior_row = ordered_h41[index - 1]
        gap = (row["observation_date"] - prior_row["observation_date"]).days
        prior_value = float(prior_row["reserve_value_millions"])
        current_value = float(row["reserve_value_millions"])
        if prior_value <= 0 or current_value <= 0:
            base["exclusion_reason"] = "NON_POSITIVE_RESERVE_VALUE"
            source_panel.append(base)
            excluded.append({"observation_date": base["observation_date"], "reason": base["exclusion_reason"]})
            continue
        if gap > 14:
            base["exclusion_reason"] = "WEEKLY_FEATURE_GAP_GT_14_DAYS"
            source_panel.append(base)
            excluded.append({"observation_date": base["observation_date"], "reason": base["exclusion_reason"]})
            continue
        contraction = -100.0 * (current_value / prior_value - 1.0)
        effective_date = row["effective_release_date"]
        availability_index = bisect_right(dates, effective_date)
        if availability_index >= len(dates):
            base["exclusion_reason"] = "NO_TREASURY_SESSION_AFTER_RELEASE"
            source_panel.append(base)
            excluded.append({"observation_date": base["observation_date"], "reason": base["exclusion_reason"]})
            continue
        availability_session = dates[availability_index]
        baseline_end_index = availability_index - 1
        if baseline_end_index < max(BASELINE_WINDOWS):
            base["exclusion_reason"] = "INSUFFICIENT_BASELINE_HISTORY"
            source_panel.append(base)
            excluded.append({"observation_date": base["observation_date"], "reason": base["exclusion_reason"]})
            continue
        baseline_dates = dates[baseline_end_index - max(BASELINE_WINDOWS) + 1:baseline_end_index + 1]
        if len(baseline_dates) != max(BASELINE_WINDOWS) or any(day not in daily_var for day in baseline_dates):
            base["exclusion_reason"] = "INCOMPLETE_BASELINE_WINDOW"
            source_panel.append(base)
            excluded.append({"observation_date": base["observation_date"], "reason": base["exclusion_reason"]})
            continue
        target_dates = dates[availability_index + 1:availability_index + 1 + FORECAST_HORIZON]
        if len(target_dates) != FORECAST_HORIZON or any(day not in daily_var for day in target_dates):
            base["exclusion_reason"] = "INCOMPLETE_FIVE_SESSION_TARGET"
            source_panel.append(base)
            excluded.append({"observation_date": base["observation_date"], "reason": base["exclusion_reason"]})
            continue
        target_set = set(target_dates)
        if target_set & previous_target_dates:
            base["exclusion_reason"] = "OVERLAPPING_TARGET_WINDOW"
            source_panel.append(base)
            excluded.append({"observation_date": base["observation_date"], "reason": base["exclusion_reason"]})
            continue

        rv5 = float(np.mean([daily_var[day] for day in baseline_dates[-5:]]))
        rv22 = float(np.mean([daily_var[day] for day in baseline_dates]))
        future_rv = float(np.mean([daily_var[day] for day in target_dates]))
        sample = {
            "observation_date": row["observation_date"],
            "signal_session": availability_session,
            "effective_release_date": effective_date,
            "baseline_cutoff_date": dates[baseline_end_index],
            "target_dates": target_dates,
            "target_start_date": target_dates[0],
            "target_end_date": target_dates[-1],
            "reserve_contraction_pct": contraction,
            "log_rv5": log_positive(rv5),
            "log_rv22": log_positive(rv22),
            "target_log_rv5": log_positive(future_rv),
            "target_rv5_bp2": future_rv,
            "baseline_rv5_bp2": rv5,
            "baseline_rv22_bp2": rv22,
            "x_baseline": [log_positive(rv5), log_positive(rv22)],
            "x_augmented": [log_positive(rv5), log_positive(rv22), contraction],
            "y": log_positive(future_rv),
        }
        samples.append(sample)
        previous_target_dates = target_set
        base.update({
            "reserve_contraction_pct": contraction,
            "availability_session": availability_session.isoformat(),
            "baseline_cutoff_date": dates[baseline_end_index].isoformat(),
            "target_start_date": target_dates[0].isoformat(),
            "target_end_date": target_dates[-1].isoformat(),
            "eligibility_status": "ELIGIBLE",
            "exclusion_reason": None,
        })
        source_panel.append(base)

    samples.sort(key=lambda item: item["signal_session"])
    if len(samples) > 1:
        for previous, current in zip(samples, samples[1:]):
            if set(previous["target_dates"]) & set(current["target_dates"]):
                raise ValueError("retained forecast target windows overlap")
    yield_panel = []
    for day in dates:
        values = yield_rows[day]
        yield_panel.append({
            "date": day.isoformat(),
            "2y": values.get("2Y"),
            "5y": values.get("5Y"),
            "10y": values.get("10Y"),
            "30y": values.get("30Y"),
            "daily_cross_maturity_rv_bp2": daily_var.get(day),
        })
    return samples, source_panel, yield_panel, excluded


def split_samples(samples: list[dict]) -> dict:
    count = len(samples)
    first = math.floor(0.60 * count)
    second = math.floor(0.80 * count)
    train = samples[:max(0, first - PURGE_SAMPLES)]
    validation = samples[first:max(first, second - PURGE_SAMPLES)]
    test = samples[second:]
    purged = []
    if first > 0:
        purged.append(samples[first - 1])
    if second > first:
        purged.append(samples[second - 1])
    if (
        len(train) < MIN_TRAIN_ROWS
        or len(validation) < MIN_VALIDATION_ROWS
        or len(test) < MIN_TEST_ROWS
    ):
        raise SourceAcceptanceFailure(
            "eligible sample does not meet frozen train/validation/test minimums: "
            f"{len(train)}/{len(validation)}/{len(test)}"
        )
    return {
        "train": train,
        "validation": validation,
        "test": test,
        "purged": purged,
        "boundaries": {"first": first, "second": second, "total": count},
    }


def fit_ols(rows: list[dict], feature_key: str) -> dict:
    x = np.asarray([row[feature_key] for row in rows], dtype=float)
    y = np.asarray([row["y"] for row in rows], dtype=float)
    means = x.mean(axis=0)
    scales = x.std(axis=0, ddof=0)
    if not np.all(np.isfinite(scales)) or np.any(scales <= 1e-12):
        raise ValueError("constant or invalid training predictor")
    z = (x - means) / scales
    design = np.column_stack([np.ones(len(z)), z])
    beta, _, rank, _ = np.linalg.lstsq(design, y, rcond=None)
    if rank != design.shape[1]:
        raise ValueError("rank-deficient OLS design")
    return {
        "means": means,
        "scales": scales,
        "beta": beta,
        "rank": int(rank),
        "feature_count": int(x.shape[1]),
    }


def predict(model: dict, rows: list[dict], feature_key: str) -> np.ndarray:
    x = np.asarray([row[feature_key] for row in rows], dtype=float)
    z = (x - model["means"]) / model["scales"]
    design = np.column_stack([np.ones(len(z)), z])
    return design @ model["beta"]


def metric_summary(actual: np.ndarray, predicted: np.ndarray) -> dict:
    errors = actual - predicted
    return {
        "rmse": float(np.sqrt(np.mean(errors ** 2))),
        "mae": float(np.mean(np.abs(errors))),
        "observations": int(len(actual)),
    }


def block_bootstrap_ci(
    values: list[float],
    reps: int = BOOTSTRAP_REPLICATIONS,
    block: int = BOOTSTRAP_BLOCK_LENGTH,
    seed: int = BOOTSTRAP_SEED,
) -> tuple[float, float, float]:
    array = np.asarray(values, dtype=float)
    if len(array) < block or block < 1:
        raise ValueError("insufficient values for moving-block bootstrap")
    rng = np.random.default_rng(seed)
    block_count = math.ceil(len(array) / block)
    means = np.empty(reps, dtype=float)
    for index in range(reps):
        starts = rng.integers(0, len(array) - block + 1, size=block_count)
        sample = np.concatenate([array[start:start + block] for start in starts])[:len(array)]
        means[index] = float(sample.mean())
    low, high = np.quantile(means, [0.025, 0.975])
    return float(low), float(means.mean()), float(high)


def run_backtest(
    samples: list[dict],
    source_info: dict,
    run_id: str,
    source_sha: str,
    retrieved_at: datetime,
) -> tuple[dict, list[dict]]:
    splits = split_samples(samples)
    train, validation, test = splits["train"], splits["validation"], splits["test"]
    baseline_model = fit_ols(train, "x_baseline")
    augmented_model = fit_ols(train, "x_augmented")
    metrics = {}
    predictions: dict[int, tuple[float, float]] = {}
    for split_name, rows in (
        ("train", train),
        ("validation", validation),
        ("test", test),
    ):
        actual = np.asarray([row["y"] for row in rows], dtype=float)
        baseline_pred = predict(baseline_model, rows, "x_baseline")
        augmented_pred = predict(augmented_model, rows, "x_augmented")
        base_metrics = metric_summary(actual, baseline_pred)
        aug_metrics = metric_summary(actual, augmented_pred)
        metrics[split_name] = {
            "baseline": base_metrics,
            "augmented": aug_metrics,
            "rmse_improvement_fraction": float(
                (base_metrics["rmse"] - aug_metrics["rmse"]) / base_metrics["rmse"]
            ),
        }
        for row, base_pred, aug_pred in zip(rows, baseline_pred, augmented_pred):
            predictions[id(row)] = (float(base_pred), float(aug_pred))

    test_actual = np.asarray([row["y"] for row in test], dtype=float)
    test_base = predict(baseline_model, test, "x_baseline")
    test_aug = predict(augmented_model, test, "x_augmented")
    paired_improvement = (test_actual - test_base) ** 2 - (test_actual - test_aug) ** 2
    ci_low, ci_mean, ci_high = block_bootstrap_ci(paired_improvement.tolist())
    reserve_beta = float(augmented_model["beta"][-1])

    criteria = {
        "validation_rmse_improvement_at_least_1_percent":
            metrics["validation"]["rmse_improvement_fraction"] >= 0.01,
        "test_rmse_improvement_at_least_1_percent":
            metrics["test"]["rmse_improvement_fraction"] >= 0.01,
        "test_paired_loss_bootstrap_ci_lower_strictly_positive": ci_low > 0.0,
        "standardized_reserve_contraction_coefficient_positive": reserve_beta > 0.0,
        "minimum_sample_counts_satisfied": (
            len(train) >= MIN_TRAIN_ROWS
            and len(validation) >= MIN_VALIDATION_ROWS
            and len(test) >= MIN_TEST_ROWS
        ),
    }
    supported = all(criteria.values())
    result = {
        "hypothesis_id": HYPOTHESIS_ID,
        "run_id": str(run_id),
        "source_commit_sha": source_sha,
        "retrieved_at_utc": retrieved_at.astimezone(timezone.utc).isoformat().replace("+00:00", "Z"),
        "execution_status": "COMPLETED",
        "source_acceptance": "PROVISIONAL_ACCEPTED",
        "backtest_status": "COMPLETED",
        "evidence_tier": "PROVISIONAL",
        "disposition": (
            "SUPPORTED_FORECASTING_EVIDENCE (PROVISIONAL)"
            if supported else "REJECTED — frozen forecasting specification"
        ),
        "source_acceptance_reasons": [
            "The 465-row ALFRED initial-release feature snapshot reconciled exactly to the pinned official H.4.1 crosswalk.",
            "The ALFRED README hash differs from the earlier generated file; semantic fields match and its 1,157-date list omits only the first 2004-09-02 series-inception vintage exposed by the 1,158-date form. The exact form list hash, raw README and raw data are preserved.",
            "The effective H.4.1 release date is the later of official page date and ALFRED realtime_start_date.",
            "One full Treasury observation session is skipped before the signal is treated as available.",
            "All four Treasury par-yield maturities passed the frozen coverage and freshness checks.",
            "Treasury target history is a current archive snapshot, so the overall evidence tier remains PROVISIONAL.",
        ],
        "mechanism": (
            "First-release weekly reserve contraction adds information about next-five-session "
            "cross-maturity Treasury par-yield realized variance beyond trailing Treasury variance."
        ),
        "sources": source_info,
        "sample_counts": {
            "eligible_total": len(samples),
            "train": len(train),
            "validation": len(validation),
            "test": len(test),
            "purged": len(splits["purged"]),
        },
        "sample_dates": {
            name: {
                "first_signal_session": rows[0]["signal_session"].isoformat(),
                "last_signal_session": rows[-1]["signal_session"].isoformat(),
                "first_target_date": rows[0]["target_start_date"].isoformat(),
                "last_target_date": rows[-1]["target_end_date"].isoformat(),
            }
            for name, rows in (
                ("train", train), ("validation", validation), ("test", test)
            )
        },
        "metrics": metrics,
        "coefficients": {
            "baseline_standardized": baseline_model["beta"].tolist(),
            "augmented_standardized": augmented_model["beta"].tolist(),
            "standardized_reserve_contraction_coefficient": reserve_beta,
        },
        "inference": {
            "paired_test_squared_error_improvement_mean": float(np.mean(paired_improvement)),
            "ci95_low": ci_low,
            "bootstrap_mean": ci_mean,
            "ci95_high": ci_high,
            "replications": BOOTSTRAP_REPLICATIONS,
            "block_length_weekly_observations": BOOTSTRAP_BLOCK_LENGTH,
            "seed": BOOTSTRAP_SEED,
        },
        "decision_criteria": criteria,
        "limitations": [
            "H.4.1 WRESBAL is a weekly average of daily figures, not a Wednesday point-in-time reserve stock.",
            "Most historical H.4.1/ALFRED release metadata is date-only; one full Treasury session is deliberately skipped before forecasting.",
            "Treasury target data are from the current official XML archive snapshot; a complete immutable first-publication target-vintage archive was not established.",
            "Treasury par yields are fitted constant-maturity estimates, not executable futures prices.",
            "The same Treasury source family was used as a predictor in a prior experiment; this is a new target, not an independent data family.",
            "Forecast performance is not causal evidence, trading PnL, an execution-cost-adjusted edge or permission for live use.",
        ],
    }
    forecast_rows = []
    split_map = {id(row): "train" for row in train}
    split_map.update({id(row): "validation" for row in validation})
    split_map.update({id(row): "test" for row in test})
    for row in samples:
        if id(row) not in split_map:
            continue
        base_pred, aug_pred = predictions[id(row)]
        forecast_rows.append({
            "hypothesis_id": HYPOTHESIS_ID,
            "split": split_map[id(row)],
            "observation_date": row["observation_date"].isoformat(),
            "signal_session": row["signal_session"].isoformat(),
            "effective_release_date": row["effective_release_date"].isoformat(),
            "baseline_cutoff_date": row["baseline_cutoff_date"].isoformat(),
            "target_start_date": row["target_start_date"].isoformat(),
            "target_end_date": row["target_end_date"].isoformat(),
            "reserve_contraction_pct": row["reserve_contraction_pct"],
            "log_rv5": row["log_rv5"],
            "log_rv22": row["log_rv22"],
            "target_log_rv5": row["target_log_rv5"],
            "target_rv5_bp2": row["target_rv5_bp2"],
            "baseline_prediction": base_pred,
            "augmented_prediction": aug_pred,
            "baseline_squared_error": (row["y"] - base_pred) ** 2,
            "augmented_squared_error": (row["y"] - aug_pred) ** 2,
        })
    return result, forecast_rows


def write_csv(path: Path, rows: list[dict], fieldnames: list[str] | None = None) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if fieldnames is None:
        fieldnames = list(rows[0]) if rows else []
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames, extrasaction="ignore")
        if fieldnames:
            writer.writeheader()
            writer.writerows(rows)


def run(output_dir: Path, run_id: str, source_sha: str) -> tuple[dict, list, list, list, list]:
    output_dir.mkdir(parents=True, exist_ok=True)
    retrieved_at = datetime.now(timezone.utc)
    result = {
        "hypothesis_id": HYPOTHESIS_ID,
        "run_id": str(run_id),
        "source_commit_sha": source_sha,
        "retrieved_at_utc": retrieved_at.isoformat().replace("+00:00", "Z"),
        "execution_status": "ERROR",
        "source_acceptance": "NOT_ACCEPTED",
        "backtest_status": "NOT_RUN",
        "errors": [],
        "sources": {},
        "limitations": [],
    }
    source_panel: list[dict] = []
    yield_panel: list[dict] = []
    excluded: list[dict] = []
    forecast_rows: list[dict] = []
    try:
        h41_rows, h41_info, h41_artifacts = download_h41_initial_release()
        result["sources"]["h41"] = h41_info
        for filename, key in (
            ("alfred_initial_release.zip", "alfred_zip"),
            ("alfred_initial_release_data.csv", "alfred_data"),
            ("alfred_initial_release_readme.txt", "alfred_readme"),
            ("alfred_selected_vintage_dates.txt", "selected_vintage_dates"),
        ):
            payload = h41_artifacts.get(key)
            if payload is not None:
                (output_dir / filename).write_bytes(payload)
        if not h41_info.get("readme_semantics", {}).get("accepted"):
            raise SourceAcceptanceFailure(
                "ALFRED README semantic metadata/vintage-list checks failed; raw source files were preserved."
            )

        treasury_rows, treasury_info, treasury_gate = fetch_treasury_history()
        result["sources"]["treasury"] = treasury_info
        if not treasury_gate["accepted"]:
            result.update({
                "execution_status": "COMPLETED",
                "source_acceptance": "NOT_ACCEPTED",
                "backtest_status": "NOT_RUN",
                "source_rejection_reasons": [
                    "Treasury four-maturity coverage/freshness gate failed."
                ],
            })
            yield_panel = [
                {"date": day.isoformat(), **values}
                for day, values in treasury_rows.items()
            ]
            return result, source_panel, yield_panel, forecast_rows, excluded

        samples, source_panel, yield_panel, excluded = build_samples(h41_rows, treasury_rows)
        aligned_preflight = {
            "eligible_rows": len(samples),
            "excluded_rows": len(excluded),
            "target_windows_non_overlapping": True,
            "first_signal_session": samples[0]["signal_session"].isoformat() if samples else None,
            "last_signal_session": samples[-1]["signal_session"].isoformat() if samples else None,
        }
        result["sources"]["aligned_sample_preflight"] = aligned_preflight
        if len(samples) < MIN_TRAIN_ROWS + MIN_VALIDATION_ROWS + MIN_TEST_ROWS:
            result.update({
                "execution_status": "COMPLETED",
                "source_acceptance": "NOT_ACCEPTED",
                "backtest_status": "NOT_RUN",
                "source_rejection_reasons": [
                    f"Only {len(samples)} eligible non-overlapping weekly forecasts; "
                    "frozen minimum requires at least 320 before split purges."
                ],
            })
            return result, source_panel, yield_panel, forecast_rows, excluded

        source_info = {
            "h41": h41_info,
            "treasury": treasury_info,
            "aligned_sample_preflight": aligned_preflight,
            "timing_policy": (
                "effective release date = max(official H.4.1 date, ALFRED realtime_start); "
                "signal session = first Treasury observation strictly after that date; "
                "baseline ends on the prior Treasury observation; target starts after the signal session"
            ),
        }
        result, forecast_rows = run_backtest(
            samples, source_info, run_id, source_sha, retrieved_at
        )
        return result, source_panel, yield_panel, forecast_rows, excluded

    except SourceAcceptanceFailure as exc:
        result.update({
            "execution_status": "COMPLETED",
            "source_acceptance": "NOT_ACCEPTED",
            "backtest_status": "NOT_RUN",
            "source_rejection_reasons": [str(exc)],
        })
        return result, source_panel, yield_panel, forecast_rows, excluded
    except Exception as exc:
        result.update({
            "execution_status": "ERROR",
            "source_acceptance": "NOT_ACCEPTED",
            "backtest_status": "NOT_RUN",
            "errors": [{"type": type(exc).__name__, "message": str(exc)}],
        })
        return result, source_panel, yield_panel, forecast_rows, excluded


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output-dir", required=True)
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--source-sha", required=True)
    args = parser.parse_args()
    output_dir = Path(args.output_dir)
    result, source_panel, yield_panel, forecast_rows, excluded = run(
        output_dir, args.run_id, args.source_sha
    )
    (output_dir / "result.json").write_text(
        json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    write_csv(output_dir / "source_panel.csv", source_panel)
    write_csv(output_dir / "yield_curve_panel.csv", yield_panel)
    write_csv(output_dir / "forecast_rows.csv", forecast_rows)
    write_csv(output_dir / "excluded_rows.csv", excluded)
    print(json.dumps({
        "execution_status": result.get("execution_status"),
        "source_acceptance": result.get("source_acceptance"),
        "backtest_status": result.get("backtest_status"),
        "disposition": result.get("disposition"),
        "sample_counts": result.get("sample_counts"),
        "errors": result.get("errors"),
        "source_rejection_reasons": result.get("source_rejection_reasons"),
    }, indent=2))
    return 0 if result.get("execution_status") == "COMPLETED" else 1


if __name__ == "__main__":
    raise SystemExit(main())
