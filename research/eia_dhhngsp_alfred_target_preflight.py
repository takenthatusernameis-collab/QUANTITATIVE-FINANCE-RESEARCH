from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import math
import re
import statistics
import zipfile
from collections import Counter, defaultdict
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal, InvalidOperation
from pathlib import Path
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from research import eia_ngs_source_preflight as eia
from research import h41_alfred_initial_release_preflight as alfred

SERIES_ID = "DHHNGSP"
SERIES_PAGE = "https://alfred.stlouisfed.org/series?seid=DHHNGSP"
DOWNLOAD_PAGE = "https://alfred.stlouisfed.org/series/downloaddata?seid=DHHNGSP"
RELEASE_PAGE = "https://alfred.stlouisfed.org/release?rid=342"
TRACKING_BOUNDARY = date(2014, 12, 17)
OBSERVATION_START = "1997-01-07"
USER_AGENT = "QFR-EIA-DHHNGSP-initial-release-preflight/1.0"


class SourceAccessBlocked(RuntimeError):
    def __init__(self, stage: str, status: int, response: dict):
        super().__init__(f"{stage} returned HTTP {status}")
        self.stage = stage
        self.status = status
        self.response = response


def _response_metadata(response) -> dict:
    headers = {str(k).lower(): str(v) for k, v in response.headers.items()}
    return {
        "http_status": int(response.status),
        "content_type": headers.get("content-type"),
        "content_disposition": headers.get("content-disposition"),
        "bytes": len(response.body),
        "sha256": hashlib.sha256(response.body).hexdigest(),
        "final_url": response.final_url,
    }


def _fetch_alfred(fetcher, url: str, referer: str):
    response = fetcher(url, 45, None, {"Referer": referer, "User-Agent": USER_AGENT})
    return response, _response_metadata(response)


def _require_http_200(stage: str, response, metadata: dict):
    if response.status == 200 and response.body:
        return
    if response.status in {401, 403, 404, 429, 451}:
        raise SourceAccessBlocked(stage, response.status, metadata)
    raise RuntimeError(f"{stage} returned HTTP {response.status} or an empty body")


def _normal_header(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", str(value).strip().lower()).strip("_")


def parse_initial_release_rows(payload: bytes) -> tuple[list[dict], list[str]]:
    text = payload.decode("utf-8-sig", errors="strict")
    first = next((line for line in text.splitlines() if line.strip()), "")
    if not first:
        raise ValueError("DHHNGSP initial-release CSV is empty")
    reader = csv.DictReader(io.StringIO(text), delimiter="\t" if "\t" in first else ",")
    headers = list(reader.fieldnames or [])
    if not headers:
        raise ValueError("DHHNGSP initial-release CSV has no header")
    normalized = {}
    for header in headers:
        key = _normal_header(header)
        if not key or key in normalized:
            raise ValueError(f"ambiguous or duplicate CSV column after normalization: {header!r}")
        normalized[key] = header

    date_columns = [normalized[key] for key in ("observation_date", "period_start_date") if key in normalized]
    value_columns = [normalized[key] for key in ("dhhngsp", "value") if key in normalized]
    vintage_columns = [normalized[key] for key in ("realtime_start_date",) if key in normalized]
    if len(date_columns) != 1:
        raise ValueError("CSV must contain exactly one observation_date or period_start_date column")
    if len(value_columns) != 1:
        raise ValueError("CSV must contain exactly one DHHNGSP or value column")
    if len(vintage_columns) != 1:
        raise ValueError("CSV must contain exactly one realtime_start_date column")

    date_key, value_key, vintage_key = date_columns[0], value_columns[0], vintage_columns[0]
    rows, seen = [], set()
    for line_number, raw in enumerate(reader, start=2):
        if raw is None or all(not str(value or "").strip() for value in raw.values()):
            continue
        if None in raw:
            raise ValueError(f"CSV row {line_number} has extra fields")
        observation_text = str(raw.get(date_key, "") or "").strip()
        vintage_text = str(raw.get(vintage_key, "") or "").strip()
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", observation_text):
            raise ValueError(f"invalid or missing observation date on CSV row {line_number}")
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", vintage_text):
            raise ValueError(f"invalid or missing realtime_start_date on CSV row {line_number}")
        observation_date = date.fromisoformat(observation_text)
        realtime_start_date = date.fromisoformat(vintage_text)
        if observation_text in seen:
            raise ValueError(f"duplicate DHHNGSP observation date {observation_text}")
        seen.add(observation_text)

        value_text = str(raw.get(value_key, "") or "").strip().replace(",", "")
        if value_text in {"", ".", "NA", "N/A"}:
            value = None
        else:
            try:
                value = Decimal(value_text)
            except InvalidOperation as exc:
                raise ValueError(f"invalid DHHNGSP value on CSV row {line_number}: {value_text!r}") from exc
            if not value.is_finite():
                raise ValueError(f"non-finite DHHNGSP value on CSV row {line_number}: {value_text!r}")
            if value <= 0:
                raise ValueError(f"non-positive DHHNGSP value on CSV row {line_number}: {value_text!r}")
        rows.append({
            "observation_date": observation_date.isoformat(),
            "realtime_start_date": realtime_start_date.isoformat(),
            "value": value,
        })
    if not rows:
        raise ValueError("DHHNGSP initial-release CSV contains no dated observations")
    return rows, headers


def select_all_vintage_dates(vintage_dates: list[str], as_of_date: date) -> tuple[list[str], int]:
    if not vintage_dates:
        raise ValueError("ALFRED download form exposes no vintage dates")
    parsed, future = set(), 0
    for value in vintage_dates:
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(value)):
            raise ValueError(f"invalid ALFRED vintage-date option: {value!r}")
        parsed_date = date.fromisoformat(value)
        if parsed_date <= as_of_date:
            parsed.add(parsed_date)
        else:
            future += 1
    selected = [value.isoformat() for value in sorted(parsed)]
    if not selected:
        raise ValueError(f"ALFRED exposes no vintage date on or before {as_of_date.isoformat()}")
    return selected, future


def _percentile(values: list[int], fraction: float):
    if not values:
        return None
    ordered = sorted(values)
    index = min(len(ordered) - 1, max(0, math.ceil(fraction * (len(ordered) - 1))))
    return ordered[index]


def reconcile_initial_release(rows: list[dict], current_observations: list[dict]) -> dict:
    initial_by_date = {row["observation_date"]: row for row in rows}
    current_by_date = {}
    for item in current_observations:
        day = str(item["date"])
        if day in current_by_date:
            raise ValueError(f"current EIA spot snapshot contains duplicate date {day}")
        value = Decimal(str(item["value"]))
        if not value.is_finite() or value <= 0:
            raise ValueError(f"current EIA spot snapshot has invalid value on {day}")
        current_by_date[day] = value

    initial_dates, current_dates = set(initial_by_date), set(current_by_date)
    missing_from_initial = sorted(current_dates - initial_dates)
    initial_not_current = sorted(initial_dates - current_dates)
    missing_values = sorted(day for day, row in initial_by_date.items() if row["value"] is None)
    exact_matches, differences, difference_samples = 0, 0, []
    for day in sorted(initial_dates & current_dates):
        value = initial_by_date[day]["value"]
        if value is None:
            continue
        delta = value - current_by_date[day]
        if delta == 0:
            exact_matches += 1
        else:
            differences += 1
            if len(difference_samples) < 20:
                difference_samples.append({"observation_date": day, "initial_minus_current": str(delta)})

    lags, non_monotone = [], []
    previous = None
    for row in sorted(rows, key=lambda item: item["observation_date"]):
        observation = date.fromisoformat(row["observation_date"])
        vintage = date.fromisoformat(row["realtime_start_date"])
        lags.append((vintage - observation).days)
        if previous is not None and vintage < previous[1]:
            non_monotone.append({
                "previous_observation_date": previous[0],
                "previous_realtime_start_date": previous[1].isoformat(),
                "observation_date": row["observation_date"],
                "realtime_start_date": vintage.isoformat(),
            })
        previous = (row["observation_date"], vintage)

    return {
        "initial_release_row_count": len(rows),
        "initial_release_unique_observation_count": len(initial_dates),
        "initial_observation_first_date": min(initial_dates) if initial_dates else None,
        "initial_observation_last_date": max(initial_dates) if initial_dates else None,
        "initial_realtime_first_date": min(row["realtime_start_date"] for row in rows),
        "initial_realtime_last_date": max(row["realtime_start_date"] for row in rows),
        "current_snapshot_observation_count": len(current_dates),
        "current_snapshot_first_date": min(current_dates) if current_dates else None,
        "current_snapshot_last_date": max(current_dates) if current_dates else None,
        "exact_value_matches": exact_matches,
        "revised_value_differences": differences,
        "revised_value_difference_sample": difference_samples,
        "missing_from_initial_release_dates": missing_from_initial[:50],
        "missing_from_initial_release_date_count": len(missing_from_initial),
        "initial_release_dates_absent_from_current_snapshot": initial_not_current[:50],
        "initial_release_dates_absent_from_current_snapshot_count": len(initial_not_current),
        "missing_initial_release_value_dates": missing_values[:50],
        "missing_initial_release_value_count": len(missing_values),
        "release_lag_days": {
            "count": len(lags),
            "negative_count": sum(value < 0 for value in lags),
            "zero_count": sum(value == 0 for value in lags),
            "positive_count": sum(value > 0 for value in lags),
            "minimum": min(lags) if lags else None,
            "median": statistics.median(lags) if lags else None,
            "p95": _percentile(lags, 0.95),
            "maximum": max(lags) if lags else None,
        },
        "non_monotone_realtime_start_sequence_count": len(non_monotone),
        "non_monotone_realtime_start_sequence_sample": non_monotone[:20],
        "tracking_boundary": TRACKING_BOUNDARY.isoformat(),
        "initial_ingestion_or_backfill_rows_on_or_before_boundary": sum(
            date.fromisoformat(row["realtime_start_date"]) <= TRACKING_BOUNDARY for row in rows
        ),
        "contemporaneous_candidate_rows_after_boundary": sum(
            date.fromisoformat(row["realtime_start_date"]) > TRACKING_BOUNDARY for row in rows
        ),
        "date_and_value_panel_complete": (
            bool(rows)
            and not missing_from_initial
            and not initial_not_current
            and not missing_values
        ),
    }


def build_initial_release_target_audit(first_release_records: list[dict], price_rows: list[dict]) -> dict:
    by_price_date = {}
    for row in price_rows:
        day = row["observation_date"]
        if day in by_price_date:
            raise ValueError(f"duplicate initial-release target date {day}")
        by_price_date[day] = row
    if not by_price_date:
        raise ValueError("DHHNGSP initial-release target panel is empty")
    price_dates = sorted(date.fromisoformat(day) for day in by_price_date)
    last_price_date = price_dates[-1]
    records_by_date = defaultdict(list)
    for record in first_release_records:
        records_by_date[record["date"]].append(record)

    counts = Counter()
    accepted, accepted_regimes, candidate_regimes = [], Counter(), Counter()
    transition_candidates, transition_accepted = Counter(), Counter()
    canonical = []
    start = date.fromisoformat(eia.FIRST_REGULAR_FIVE_REGION_WEEK_ENDING)
    special_dates = set(eia.SPECIAL_EIA_SCHEDULE_DATES)

    for week_text in sorted(records_by_date):
        week_ending = date.fromisoformat(week_text)
        if week_ending < start:
            counts["before_first_regular_five_region_cutoff"] += 1
            continue
        rows = records_by_date[week_text]
        if len(rows) != 1:
            counts["duplicate_week_rows"] += 1
            continue
        record = rows[0]
        if any(record.get("values", {}).get(field) is None for field in eia.REGIONAL_FEATURE_FIELDS):
            counts["missing_regional_feature_rows"] += 1
            continue
        regime = eia.classify_sample_regime(week_ending)
        candidate_regimes[regime] += 1
        if "2018_transition" in regime:
            transition_candidates["2018"] += 1
        if "2024_transition" in regime:
            transition_candidates["2024"] += 1
        if week_ending in eia.CO_RELEASED_WEEK_ENDINGS:
            counts["co_released_week_rows"] += 1
            continue
        if week_ending.weekday() != 4:
            counts["non_friday_week_endings"] += 1
            continue

        release_date = week_ending + timedelta(days=6)
        next_release_date = release_date + timedelta(days=7)
        if release_date + timedelta(days=6) > last_price_date:
            counts["outside_target_history"] += 1
            continue
        if release_date.weekday() != 3:
            counts["non_thursday_inferred_release_dates"] += 1
            continue
        holiday_dates = set()
        for year in {release_date.year, next_release_date.year}:
            holiday_dates.update(eia.us_federal_holidays(year))
        schedule_window = eia._monday_friday_window(release_date) + eia._monday_friday_window(next_release_date)
        special_hits = [day for day in schedule_window if day in special_dates]
        if any(day in holiday_dates for day in schedule_window) or special_hits:
            counts["holiday_or_special_schedule_exclusions"] += 1
            if special_hits:
                counts["special_schedule_exclusions"] += 1
            continue

        if release_date.isoformat() not in by_price_date:
            counts["missing_baseline_observation"] += 1
            counts["missing_target_observations"] += 1
            continue
        target_dates = [day for day in price_dates if day > release_date and day.weekday() < 5][:5]
        if len(target_dates) != 5 or target_dates[-1] != next_release_date:
            counts["missing_or_incomplete_five_day_window"] += 1
            counts["missing_target_observations"] += 1
            continue
        if any(day in holiday_dates or day in special_dates for day in target_dates):
            counts["holiday_or_special_schedule_exclusions"] += 1
            continue

        six_dates = [release_date] + target_dates
        six_rows = [by_price_date.get(day.isoformat()) for day in six_dates]
        if any(row is None for row in six_rows):
            counts["missing_target_observations"] += 1
            continue
        if any(row["value"] is None for row in six_rows):
            counts["missing_target_values"] += 1
            continue

        vintage_dates = [date.fromisoformat(row["realtime_start_date"]) for row in six_rows]
        if any(vintage <= release_date for vintage in vintage_dates):
            if any(vintage == release_date for vintage in vintage_dates):
                counts["same_day_vintage_exclusion_windows"] += 1
            if any(vintage < release_date for vintage in vintage_dates):
                counts["pre_event_vintage_exclusion_windows"] += 1
            continue
        if any(vintage <= TRACKING_BOUNDARY for vintage in vintage_dates):
            counts["backfill_vintage_exclusion_windows"] += 1
            continue

        prices = [float(row["value"]) for row in six_rows]
        if any(not math.isfinite(value) or value <= 0 for value in prices):
            counts["invalid_target_value_windows"] += 1
            continue
        returns = [math.log(prices[index + 1] / prices[index]) for index in range(5)]
        if len(returns) != 5:
            raise AssertionError("target construction must contain exactly five daily log returns")
        realized_variance = sum(value * value for value in returns)
        accepted.append({
            "week_ending": week_text,
            "release_date": release_date.isoformat(),
            "target_first_session": target_dates[0].isoformat(),
            "target_last_session": target_dates[-1].isoformat(),
            "sample_regime": regime,
        })
        accepted_regimes[regime] += 1
        if "2018_transition" in regime:
            transition_accepted["2018"] += 1
        if "2024_transition" in regime:
            transition_accepted["2024"] += 1
        canonical.append(
            f"{week_text},{release_date.isoformat()},{target_dates[0].isoformat()},"
            f"{target_dates[-1].isoformat()},{realized_variance:.16g}\n"
        )

    if not accepted:
        raise ValueError("no DHHNGSP initial-release windows passed the strict post-event date gate")
    return {
        "candidate_window_regime_counts": dict(sorted(candidate_regimes.items())),
        "accepted_window_regime_counts": dict(sorted(accepted_regimes.items())),
        "transition_windows": {
            "2018_transition_2015_sample": {
                "candidate_count": transition_candidates["2018"],
                "accepted_count": transition_accepted["2018"],
            },
            "2024_transition_2018_sample": {
                "candidate_count": transition_candidates["2024"],
                "accepted_count": transition_accepted["2024"],
            },
        },
        "candidate_window_count": sum(candidate_regimes.values()),
        "complete_forecast_window_count": len(accepted),
        "same_day_vintage_exclusion_windows": counts["same_day_vintage_exclusion_windows"],
        "pre_event_vintage_exclusion_windows": counts["pre_event_vintage_exclusion_windows"],
        "backfill_vintage_exclusion_windows": counts["backfill_vintage_exclusion_windows"],
        "missing_target_observations": counts["missing_target_observations"],
        "missing_target_values": counts["missing_target_values"],
        "invalid_target_value_windows": counts["invalid_target_value_windows"],
        "holiday_or_special_schedule_exclusions": counts["holiday_or_special_schedule_exclusions"],
        "special_schedule_exclusions": counts["special_schedule_exclusions"],
        "co_released_week_rows": counts["co_released_week_rows"],
        "outside_target_history": counts["outside_target_history"],
        "duplicate_week_rows": counts["duplicate_week_rows"],
        "missing_regional_feature_rows": counts["missing_regional_feature_rows"],
        "target_horizon_trading_sessions": 5,
        "target_return_count_per_window": 5,
        "target_definition": (
            "Use the inferred standard Thursday WNGSR release-date DHHNGSP close as baseline, "
            "then the next five weekday DHHNGSP observations through the following Thursday. "
            "Every one of the six initial-release dates must be strictly later than the WNGSR "
            "event date; same-day and earlier dates are excluded."
        ),
        "tracking_boundary": TRACKING_BOUNDARY.isoformat(),
        "target_first_release_date": accepted[0]["release_date"],
        "target_last_release_date": accepted[-1]["release_date"],
        "first_week_ending": accepted[0]["week_ending"],
        "last_week_ending": accepted[-1]["week_ending"],
        "target_window_sha256": hashlib.sha256("".join(canonical).encode()).hexdigest(),
        "window_metadata_sample": accepted[:3] + accepted[-3:] if len(accepted) > 6 else accepted,
        "target_observation_integrity_pass": (
            counts["missing_target_observations"] == 0
            and counts["missing_target_values"] == 0
            and counts["invalid_target_value_windows"] == 0
            and counts["duplicate_week_rows"] == 0
        ),
    }


def _page_metadata(series_body: bytes, release_body: bytes) -> dict:
    series_text = alfred.html_to_text(series_body)
    release_text = alfred.html_to_text(release_body)
    date_ranges = lambda value: re.findall(
        r"(\d{4}-\d{2}-\d{2})\s+(?:to\s+)?(\d{4}-\d{2}-\d{2})", value
    )
    unit_ranges = re.findall(
        r"Dollars per Million BTU\s+(\d{4}-\d{2}-\d{2})\s+(?:to\s+)?(\d{4}-\d{2}-\d{2})",
        series_text,
        re.I,
    )
    observation_range = re.search(
        r"(\d{4}-\d{2}-\d{2})\s+to\s+(\d{4}-\d{2}-\d{2})",
        release_text[release_text.find("Dollars per Million BTU"):] if "Dollars per Million BTU" in release_text else release_text,
        re.I,
    )
    return {
        "series_title_present": "Henry Hub Natural Gas Spot Price" in series_text,
        "series_id_present": SERIES_ID in series_text,
        "source_eia_present": "Energy Information Administration" in series_text,
        "units_dollars_per_million_btu_present": "Dollars per Million BTU" in series_text,
        "daily_frequency_present": re.search(r"\bDaily\b", series_text) is not None,
        "series_metadata_date_ranges": [list(item) for item in date_ranges(series_text)[:10]],
        "unit_metadata_date_ranges": [list(item) for item in unit_ranges],
        "release_metadata_date_ranges": [list(item) for item in date_ranges(release_text)[:10]],
        "observation_range": list(observation_range.groups()) if observation_range else None,
        "tracking_boundary": TRACKING_BOUNDARY.isoformat(),
    }


def run_preflight(
    *,
    manifest_path: str | Path,
    download_output_path: str | Path,
    run_id: str,
    source_sha: str,
    source_comment_id: str,
    source_control_pr: str,
    source_actor: str,
    github_sha: str,
    eia_fetcher=eia.fetch_bytes,
    alfred_fetcher=alfred.fetch_request,
    now: datetime | None = None,
) -> dict:
    manifest_path = Path(manifest_path)
    download_output_path = Path(download_output_path)
    manifest_bytes = manifest_path.read_bytes()
    manifest = json.loads(manifest_bytes.decode("utf-8"))
    current_time = (now or datetime.now(timezone.utc)).astimezone(timezone.utc)
    result = {
        "candidate_id": "QFR-2026-12-01-EIA-REGIONAL-STORAGE-SHOCK-GAS-SPOT-VOL-01",
        "series_id": SERIES_ID,
        "run_id": str(run_id),
        "source_sha": source_sha,
        "source_comment_id": source_comment_id,
        "source_control_pr": source_control_pr,
        "source_actor": source_actor,
        "checked_out_commit_sha": github_sha,
        "retrieved_at_utc": current_time.isoformat().replace("+00:00", "Z"),
        "execution_status": "ERROR",
        "target_vintage_status": "NOT_ACCEPTED",
        "source_urls": {
            "download_form": DOWNLOAD_PAGE,
            "series_page": SERIES_PAGE,
            "release_page": RELEASE_PAGE,
            "current_eia_spot_snapshot": eia.URLS["spot_prices_html"],
            "eia_original_estimate_revision_archive": eia.URLS["revision_history_xls"],
        },
        "http": {},
        "errors": [],
        "limitations": [
            "ALFRED realtime_start_date is date-only and may be the source date, provider date or first FRED availability; it is not an intraday Refinitiv assessment timestamp.",
            "The 2014-12-17 tracking boundary is the later of the ALFRED series metadata and release metadata starts; rows on or before it are treated as initial-ingestion/backfill.",
            "WNGSR release dates use the existing standard-Thursday reconstruction and known holiday/co-release exclusions; the full historical publication calendar remains incomplete.",
            "The current EIA spot snapshot is re-fetched and hash-matched to the parent EIA preflight before reconciliation; initial-release values are never overwritten by current values.",
            "This is a source-only feasibility check. No model, forecast metric, backtest or hypothesis admission is authorized.",
        ],
    }

    def persist(status: str):
        result["execution_status"] = status
        manifest["alfred_target_vintage"] = result
        manifest["source_acceptance"] = "NOT_ACCEPTED"
        manifest["backtest_status"] = "NOT_RUN"
        manifest.setdefault("spot_target", {})["target_vintage_status"] = result["target_vintage_status"]
        manifest["spot_target"]["target_vintage_window_count"] = (
            result.get("target_window_audit", {}).get("complete_forecast_window_count")
        )
        manifest["spot_target"]["target_vintage_archive_sha256"] = (
            result.get("download", {}).get("sha256")
        )
        manifest["spot_target"]["target_vintage_tracking_boundary"] = TRACKING_BOUNDARY.isoformat()
        manifest["source_acceptance_reasons"] = list(manifest.get("source_acceptance_reasons", [])) + [
            "The overall EIA source remains NOT_ACCEPTED. ALFRED DHHNGSP initial-release values are only a date-level target candidate; exact Refinitiv assessment timing, the full WNGSR release calendar, transition sensitivity and incremental novelty remain separate gates."
        ]
        manifest_path.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")

    try:
        if not re.fullmatch(r"[0-9a-f]{40}", source_sha) or github_sha != source_sha:
            raise ValueError("source SHA must match the exact checked-out commit")
        if not source_comment_id.isdigit() or source_control_pr != "15" or source_actor != "takenthatusernameis-collab":
            raise ValueError("dispatch provenance does not match the authorized control-PR contract")
        expected_provenance = {
            "source_sha": source_sha,
            "source_comment_id": source_comment_id,
            "source_control_pr": source_control_pr,
            "source_actor": source_actor,
        }
        if manifest.get("provenance") != expected_provenance:
            raise ValueError("parent EIA manifest provenance does not match this exact dispatch")
        if manifest.get("execution_status") != "COMPLETED":
            raise ValueError("parent EIA source preflight did not complete successfully")

        eia_sources = {}
        for key in ("revision_history_xls", "spot_prices_html"):
            status, body, final_url, headers = eia_fetcher(eia.URLS[key])
            metadata = {
                "http_status": int(status),
                "bytes": len(body),
                "sha256": hashlib.sha256(body).hexdigest(),
                "final_url": final_url,
                "content_type": {str(k).lower(): str(v) for k, v in headers.items()}.get("content-type"),
            }
            result["http"][key] = metadata
            if status != 200 or not body:
                raise RuntimeError(f"re-fetched EIA source {key} returned HTTP {status}")
            expected_hash = manifest.get("http", {}).get(key, {}).get("sha256")
            if metadata["sha256"] != expected_hash:
                raise RuntimeError(f"EIA source {key} changed between parent preflight and ALFRED target audit")
            eia_sources[key] = body

        revision_records = eia.extract_weekly_records(
            eia_sources["revision_history_xls"], "revision_history_xls", sheet_index=0
        )
        first_release = eia.build_first_release_panel(revision_records)
        expected_panel_hash = manifest.get("first_release_panel", {}).get("sha256")
        if first_release["summary"]["sha256"] != expected_panel_hash:
            raise RuntimeError("reconstructed EIA first-release feature panel differs from parent manifest")
        spot_prices = eia.parse_daily_price_html(
            eia_sources["spot_prices_html"], label="Henry Hub spot price"
        )
        result["eia_snapshot"] = {
            "revision_history_xls_sha256": result["http"]["revision_history_xls"]["sha256"],
            "spot_prices_html_sha256": result["http"]["spot_prices_html"]["sha256"],
            "first_release_panel_sha256": first_release["summary"]["sha256"],
            "first_release_row_count": len(first_release["records"]),
            "current_spot_observation_count": spot_prices["observation_count"],
            "current_spot_first_date": spot_prices["first_date"],
            "current_spot_last_date": spot_prices["last_date"],
        }

        form_response, form_meta = _fetch_alfred(alfred_fetcher, DOWNLOAD_PAGE, SERIES_PAGE)
        result["http"]["download_form"] = form_meta
        _require_http_200("ALFRED download form", form_response, form_meta)
        series_response, series_meta = _fetch_alfred(alfred_fetcher, SERIES_PAGE, DOWNLOAD_PAGE)
        result["http"]["series_page"] = series_meta
        _require_http_200("ALFRED series page", series_response, series_meta)
        release_response, release_meta = _fetch_alfred(alfred_fetcher, RELEASE_PAGE, SERIES_PAGE)
        result["http"]["release_page"] = release_meta
        _require_http_200("ALFRED release page", release_response, release_meta)
        result["page_metadata"] = _page_metadata(series_response.body, release_response.body)

        form = alfred.parse_download_form(form_response.body, form_response.final_url or DOWNLOAD_PAGE)
        selected_vintages, future_vintage_count = select_all_vintage_dates(
            form["available_vintage_dates"], current_time.date()
        )
        vintage_control = next((
            control for item in form["form_structure"]["forms"] for control in item["controls"]
            if control.get("name") == "form[selected_vintage_dates][]"
        ), None)
        if vintage_control and int(vintage_control.get("option_count", len(selected_vintages))) != len(form["available_vintage_dates"]):
            raise ValueError("ALFRED vintage-date control contains non-date or ambiguous options")
        params = dict(form["params"])
        start_names, end_names = [], []
        for name in params:
            normalized_name = _normal_header(name)
            if normalized_name.endswith("obs_start_date") or normalized_name in {"observation_start", "observationstart", "cosd"}:
                start_names.append(name)
            if normalized_name.endswith("obs_end_date") or normalized_name in {"observation_end", "observationend", "coed"}:
                end_names.append(name)
        if len(start_names) != 1 or len(end_names) != 1:
            raise ValueError("ALFRED form does not expose unambiguous observation start/end controls")
        params[start_names[0]] = min(item["date"] for item in spot_prices["observations"])
        params[end_names[0]] = max(item["date"] for item in spot_prices["observations"])
        params["form[selected_vintage_dates][]"] = selected_vintages
        params.setdefault("form[entered_vintage_dates]", "")
        vintage_hash = hashlib.sha256("\n".join(selected_vintages).encode("utf-8")).hexdigest()
        result["download_request"] = {
            "method": form["method"],
            "action_path": urlsplit(form["action"]).path,
            "action_query": dict(parse_qsl(urlsplit(form["action"]).query, keep_blank_values=True)),
            "observation_start": params[start_names[0]],
            "observation_end": params[end_names[0]],
            "available_vintage_date_count": len(form["available_vintage_dates"]),
            "selected_vintage_date_count": len(selected_vintages),
            "selected_vintage_date_first": selected_vintages[0],
            "selected_vintage_date_last": selected_vintages[-1],
            "future_vintage_options_excluded": future_vintage_count,
            "selected_vintage_dates_sha256": vintage_hash,
            "parameter_names": sorted(params),
            "selected_controls": form["selected_controls"],
        }

        if form["method"] == "GET":
            parts = urlsplit(form["action"])
            query = list(parse_qsl(parts.query, keep_blank_values=True)) + list(params.items())
            download_url = urlunsplit((
                parts.scheme, parts.netloc, parts.path, urlencode(query, doseq=True), parts.fragment
            ))
            download_response = alfred_fetcher(
                download_url, 120, None,
                {"Referer": DOWNLOAD_PAGE, "Accept": "application/zip, application/octet-stream, */*"},
            )
        elif form["method"] == "POST":
            download_response = alfred_fetcher(
                form["action"], 120, urlencode(params, doseq=True).encode("utf-8"),
                {
                    "Referer": DOWNLOAD_PAGE,
                    "Origin": "https://alfred.stlouisfed.org",
                    "Accept": "application/zip, application/octet-stream, */*",
                    "Content-Type": "application/x-www-form-urlencoded",
                },
            )
        else:
            raise ValueError(f"unsupported ALFRED form method {form['method']!r}")
        download_meta = _response_metadata(download_response)
        result["http"]["initial_release_download"] = download_meta
        result["download_response"] = alfred.summarize_download_response(download_response)
        if download_response.status in {401, 403, 404, 429, 451}:
            raise SourceAccessBlocked("ALFRED initial-release download", download_response.status, download_meta)
        if download_response.status != 200 or not download_response.body:
            raise RuntimeError(f"ALFRED initial-release download returned HTTP {download_response.status}")
        if not zipfile.is_zipfile(io.BytesIO(download_response.body)):
            diagnostic = result["download_response"].get("html_diagnostic", {})
            if diagnostic.get("challenge_markers"):
                raise SourceAccessBlocked("ALFRED initial-release download challenge", 403, download_meta)
            raise ValueError("ALFRED initial-release response was not a ZIP archive")

        download_output_path.parent.mkdir(parents=True, exist_ok=True)
        download_output_path.write_bytes(download_response.body)
        data_payload, readme_payload, archive_members = alfred.parse_download(download_response.body)
        rows, csv_headers = parse_initial_release_rows(data_payload)
        reconciliation = reconcile_initial_release(rows, spot_prices["observations"])
        target_audit = build_initial_release_target_audit(first_release["records"], rows)
        panel_complete = reconciliation["date_and_value_panel_complete"]
        target_integrity = target_audit["target_observation_integrity_pass"]
        if panel_complete and target_integrity and target_audit["complete_forecast_window_count"] >= 200:
            result["target_vintage_status"] = "PROVISIONAL_DATE_LEVEL"
        else:
            result["target_vintage_status"] = "NOT_ACCEPTED"

        result.update({
            "execution_status": "COMPLETED",
            "form": {
                "method": form["method"],
                "action_path": urlsplit(form["action"]).path,
                "action_query": dict(parse_qsl(urlsplit(form["action"]).query, keep_blank_values=True)),
                "form_sha256": form_meta["sha256"],
                "parameter_names": sorted(params),
            },
            "download": {
                "http_status": download_response.status,
                "content_type": download_meta["content_type"],
                "bytes": download_meta["bytes"],
                "sha256": download_meta["sha256"],
                "final_url": download_response.final_url,
                "archive_members": archive_members,
                "data_file_sha256": hashlib.sha256(data_payload).hexdigest(),
                "readme_sha256": hashlib.sha256(readme_payload).hexdigest() if readme_payload else None,
                "artifact_name": "eia-dhhngsp-alfred-initial-release.zip",
            },
            "csv": {
                "headers": csv_headers,
                "row_count": len(rows),
                "observation_first_date": reconciliation["initial_observation_first_date"],
                "observation_last_date": reconciliation["initial_observation_last_date"],
                "realtime_start_first_date": reconciliation["initial_realtime_first_date"],
                "realtime_start_last_date": reconciliation["initial_realtime_last_date"],
            },
            "reconciliation": reconciliation,
            "target_window_audit": target_audit,
            "acceptance_reasons": (
                ["Complete date-level initial-release panel and at least 200 strict post-event five-return windows."]
                if result["target_vintage_status"] == "PROVISIONAL_DATE_LEVEL"
                else [
                    "The initial-release panel did not satisfy complete date/value reconciliation, target-observation integrity and the 200-window minimum."
                ]
            ),
        })
        persist("COMPLETED")
        return result
    except SourceAccessBlocked as exc:
        result["source_access_status"] = {
            "stage": exc.stage,
            "http_status": exc.status,
            "response": exc.response,
            "same_request_retried": False,
        }
        result["errors"].append({"stage": exc.stage, "error": str(exc)})
        result["acceptance_reasons"] = [
            "ALFRED denied or did not expose the required initial-release representation; no unchanged retry was issued."
        ]
        persist("COMPLETED")
        return result
    except Exception as exc:
        result["errors"].append({"stage": "alfred_target_vintage_preflight", "error": f"{type(exc).__name__}: {exc}"})
        result["acceptance_reasons"] = [
            "The bounded ALFRED target-vintage preflight did not complete; the source remains NOT_ACCEPTED."
        ]
        persist("ERROR")
        return result


def main(argv=None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--manifest", required=True)
    parser.add_argument("--download-output", required=True)
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--source-sha", required=True)
    parser.add_argument("--source-comment-id", required=True)
    parser.add_argument("--source-control-pr", required=True)
    parser.add_argument("--source-actor", required=True)
    parser.add_argument("--github-sha", required=True)
    args = parser.parse_args(argv)
    result = run_preflight(
        manifest_path=args.manifest,
        download_output_path=args.download_output,
        run_id=args.run_id,
        source_sha=args.source_sha,
        source_comment_id=args.source_comment_id,
        source_control_pr=args.source_control_pr,
        source_actor=args.source_actor,
        github_sha=args.github_sha,
    )
    print(json.dumps({
        "execution_status": result["execution_status"],
        "target_vintage_status": result["target_vintage_status"],
        "reconciliation": result.get("reconciliation"),
        "target_window_audit": result.get("target_window_audit"),
        "errors": result["errors"],
    }, indent=2, sort_keys=True))
    return 0 if result["execution_status"] == "COMPLETED" else 1


if __name__ == "__main__":
    raise SystemExit(main())
