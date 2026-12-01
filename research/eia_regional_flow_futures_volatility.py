#!/usr/bin/env python3
"""Frozen forecast-only test: first-release EIA regional flow dispersion -> NYMEX futures variance."""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
from collections import Counter, defaultdict
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import urlsplit
import numpy as np

from research.eia_ngs_source_preflight import (
    URLS,
    REGIONAL_FEATURE_FIELDS,
    FIRST_REGULAR_FIVE_REGION_WEEK_ENDING,
    FUTURES_HISTORY_LAST_DATE,
    FUTURES_CONSTANT_MATURITY_DAYS,
    SPECIAL_EIA_SCHEDULE_DATES,
    CO_RELEASED_WEEK_ENDINGS,
    fetch_bytes,
    extract_weekly_records,
    build_first_release_panel,
    parse_daily_price_html,
    build_constant_maturity_series,
    build_forecast_window_audit,
    classify_sample_regime,
    _monday_friday_window,
    us_federal_holidays,
    nymex_settlement_holidays,
)

HYPOTHESIS_ID = "QFR-2026-12-01-EIA-REGIONAL-FLOW-NYMEX-FUTURES-VOL-01"
PREFLIGHT_MANIFEST_PATH = Path(
    "reports/generated/eia-ngs-regional-storage-source-preflight/46593778196/preflight.json"
)
EXPECTED_SOURCE_HASHES = {
    "revision_history_xls": "ee7c703c6d30176d0253b879aa4c8c6dc0178b411c36d73036d89aeff412dd3c",
    "futures_contract_1_html": "4ba68a5e7b9de70cbc4f25df9a3846a064a7b93447efa3d4e30288bcd419c5c4",
    "futures_contract_2_html": "40c5b9dad64db62f2dfbbd4e3fe43fa52bbe2b469d528c59c41b23a451189658",
    "futures_contract_3_html": "8b251fd7d2544e369214599ca6e2c2ad89691cdc9a2d35825ce86ab70e7689fa",
}
EXPECTED_FEATURE_PANEL_SHA256 = "1fa5280aa9806cf2831f108c9a88b38243ac8f6da251698e94877c8ca81e4aeb"
EXPECTED_CONSTANT_MATURITY_SHA256 = "9e199691c257b261a65f5f25e444e326903143496e4473602fe361c64a6f4f4d"
EXPECTED_FORECAST_WINDOW_SHA256 = "1c867d7576606bbf68206a99d5c05ad03bfc38636f4d5d1d0a4ad15528f4675b"
EXPECTED_FEATURE_ROWS = 544
EXPECTED_TARGET_ROWS = 2115
EXPECTED_TARGET_WINDOWS = 259
EXPECTED_TRANSITION_WINDOWS = 6
HAR_WARMUP_WINDOWS = 13
PURGE_WINDOWS = 5
BOOTSTRAP_REPLICATIONS = 2000
BOOTSTRAP_BLOCK_LENGTH = 4
BOOTSTRAP_SEED = 20261201

HAR_FEATURES = (
    "har_logrv_lag1",
    "har_logrv_mean4",
    "har_logrv_mean13",
)
CONTINUOUS_BASELINE = HAR_FEATURES + (
    "aggregate_flow_rate",
    "aggregate_flow_abs",
)
MONTH_DUMMIES = tuple(f"month_{month:02d}" for month in range(2, 13))
CSV_FIELDS = [
    "variant", "split", "target_window_index", "week_ending", "release_date",
    "target_first_session", "target_last_session", "sample_regime", "release_month",
    "is_2018_sample", "is_2018_transition", "realized_variance",
    "target_log_realized_variance", "target_log_returns",
    "regional_flow_dispersion", "aggregate_flow_rate", "aggregate_flow_abs",
    "growth_east", "growth_midwest", "growth_mountain", "growth_pacific",
    "growth_south_central", "har_logrv_lag1", "har_logrv_mean4", "har_logrv_mean13",
    "baseline_prediction", "augmented_prediction", "baseline_error", "augmented_error",
]
EXCLUDED_FIELDS = [
    "variant", "target_window_index", "week_ending", "release_date", "reason",
    "detail",
]


def sha256_bytes(payload: bytes) -> str:
    return hashlib.sha256(payload).hexdigest()


def write_json(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, sort_keys=True, allow_nan=False) + "\n", encoding="utf-8")


def write_csv(path: Path, rows: list[dict], fieldnames: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames, extrasaction="ignore", lineterminator="\n")
        writer.writeheader()
        for row in rows:
            output = {}
            for key in fieldnames:
                value = row.get(key)
                if value is None:
                    output[key] = ""
                elif isinstance(value, (dict, list, tuple)):
                    output[key] = json.dumps(value, sort_keys=True, separators=(",", ":"))
                elif isinstance(value, bool):
                    output[key] = "true" if value else "false"
                elif isinstance(value, np.generic):
                    output[key] = value.item()
                else:
                    output[key] = value
            writer.writerow(output)


def sanitized_final_url(value: str) -> str:
    parsed = urlsplit(value)
    return f"{parsed.scheme}://{parsed.netloc}{parsed.path}"


def load_pinned_preflight(repo_root: Path) -> tuple[dict, str]:
    path = repo_root / PREFLIGHT_MANIFEST_PATH
    if not path.is_file():
        raise FileNotFoundError(f"pinned EIA source-preflight manifest is missing: {path}")
    raw = path.read_bytes()
    manifest = json.loads(raw.decode("utf-8"))
    if manifest.get("execution_status") != "COMPLETED":
        raise ValueError("pinned source preflight did not complete successfully")
    feature = manifest.get("first_release_panel", {})
    futures = manifest.get("futures_target", {})
    constant = futures.get("constant_maturity", {})
    audit = futures.get("forecast_window_audit", {})
    checks = {
        "feature_row_count": feature.get("eligible_first_release_row_count") == EXPECTED_FEATURE_ROWS,
        "feature_panel_hash": feature.get("sha256") == EXPECTED_FEATURE_PANEL_SHA256,
        "target_row_count": constant.get("observation_count") == EXPECTED_TARGET_ROWS,
        "constant_maturity_hash": constant.get("sha256") == EXPECTED_CONSTANT_MATURITY_SHA256,
        "target_window_count": audit.get("complete_forecast_window_count") == EXPECTED_TARGET_WINDOWS,
        "target_window_hash": audit.get("forecast_window_sha256") == EXPECTED_FORECAST_WINDOW_SHA256,
        "transition_count": audit.get("sample_regime_counts", {}).get(
            "2018_transition_2015_sample_first_release"
        ) == EXPECTED_TRANSITION_WINDOWS,
        "target_is_synthetic": constant.get("synthetic_not_executable") is True,
    }
    if not all(checks.values()):
        failed = [key for key, passed in checks.items() if not passed]
        raise ValueError(f"pinned preflight manifest failed frozen checks: {failed}")
    http = manifest.get("http", {})
    for key, expected in EXPECTED_SOURCE_HASHES.items():
        if http.get(key, {}).get("sha256") != expected:
            raise ValueError(f"pinned preflight source hash mismatch for {key}")
    return manifest, sha256_bytes(raw)


def fetch_pinned_sources(fetcher=fetch_bytes) -> tuple[dict, dict]:
    bodies = {}
    metadata = {}
    for key, expected_hash in EXPECTED_SOURCE_HASHES.items():
        url = URLS[key]
        status, body, final_url, headers = fetcher(url)
        if status != 200:
            raise RuntimeError(f"{key} returned HTTP {status}")
        actual_hash = sha256_bytes(body)
        if actual_hash != expected_hash:
            raise ValueError(
                f"{key} changed since the frozen preflight: expected {expected_hash}, got {actual_hash}"
            )
        bodies[key] = body
        metadata[key] = {
            "canonical_url": url,
            "final_url_without_query": sanitized_final_url(final_url),
            "http_status": status,
            "bytes": len(body),
            "sha256": actual_hash,
            "content_type": headers.get("content-type"),
            "last_modified": headers.get("last-modified"),
        }
    return bodies, metadata


def build_full_target_windows(revision_records: list[dict], futures_observations: list[dict]) -> tuple[list[dict], dict]:
    """Return every eligible target window while preserving the original preflight audit rules."""
    price_map = {}
    for item in futures_observations:
        day = item["date"]
        if day in price_map:
            raise ValueError(f"constant-maturity futures target contains duplicate date {day}")
        value = float(item["value"])
        if value <= 0 or not math.isfinite(value):
            raise ValueError(f"invalid constant-maturity futures value on {day}")
        price_map[day] = value
    if not price_map:
        raise ValueError("constant-maturity futures target is empty")
    first_price_date, last_price_date = min(price_map), max(price_map)
    records_by_date = defaultdict(list)
    for record in revision_records:
        records_by_date[record["date"]].append(record)

    pre_cutoff = duplicate_weeks = missing_region_rows = 0
    holiday_exclusions = special_schedule_exclusions = co_released_week_rows = 0
    missing_target_windows = outside_target_history = candidate_rows = 0
    eligible = []
    regime_counts = Counter()
    start = date.fromisoformat(FIRST_REGULAR_FIVE_REGION_WEEK_ENDING)
    special_dates = set(SPECIAL_EIA_SCHEDULE_DATES)

    for day_text in sorted(records_by_date):
        week_ending = date.fromisoformat(day_text)
        if week_ending < start:
            pre_cutoff += 1
            continue
        rows = records_by_date[day_text]
        if len(rows) != 1:
            duplicate_weeks += 1
            continue
        record = rows[0]
        if any(record.get("values", {}).get(field) is None for field in REGIONAL_FEATURE_FIELDS):
            missing_region_rows += 1
            continue
        candidate_rows += 1
        if week_ending in CO_RELEASED_WEEK_ENDINGS:
            co_released_week_rows += 1
            continue
        if week_ending.weekday() != 4:
            missing_target_windows += 1
            continue

        release_date = week_ending + timedelta(days=6)
        next_release_date = release_date + timedelta(days=7)
        if release_date + timedelta(days=6) > date.fromisoformat(last_price_date):
            outside_target_history += 1
            continue
        if release_date.weekday() != 3:
            missing_target_windows += 1
            continue
        current_release_week = _monday_friday_window(release_date)
        next_release_week = _monday_friday_window(next_release_date)
        holiday_dates = set()
        for year in {release_date.year, next_release_date.year}:
            holiday_dates.update(us_federal_holidays(year))
        schedule_window = current_release_week + next_release_week
        special_hits = [day for day in schedule_window if day in special_dates]
        if any(day in holiday_dates for day in schedule_window) or special_hits:
            holiday_exclusions += 1
            if special_hits:
                special_schedule_exclusions += 1
            continue

        target_dates = []
        cursor = release_date
        while len(target_dates) < 5:
            if cursor.weekday() < 5:
                target_dates.append(cursor)
            cursor += timedelta(days=1)
        target_nymex_holidays = set()
        for year in {day.year for day in target_dates}:
            target_nymex_holidays.update(nymex_settlement_holidays(year))
        if any(day in target_nymex_holidays for day in target_dates):
            holiday_exclusions += 1
            continue
        price_dates = [release_date - timedelta(days=1)] + target_dates
        if any(day.isoformat() not in price_map for day in price_dates):
            missing_target_windows += 1
            continue

        prices = [price_map[day.isoformat()] for day in price_dates]
        log_returns = [math.log(prices[index + 1] / prices[index]) for index in range(5)]
        realized_variance = sum(value * value for value in log_returns)
        if realized_variance <= 0 or not math.isfinite(realized_variance):
            raise ValueError(f"invalid realized variance for week ending {day_text}")
        regime = classify_sample_regime(week_ending)
        regime_counts[regime] += 1
        eligible.append({
            "week_ending": day_text,
            "release_date": release_date.isoformat(),
            "sample_regime": regime,
            "target_first_session": target_dates[0].isoformat(),
            "target_last_session": target_dates[-1].isoformat(),
            "baseline_price_date": price_dates[0].isoformat(),
            "target_log_returns": log_returns,
            "realized_variance": realized_variance,
        })

    if not eligible:
        raise ValueError("no complete five-session WNGSR-to-NYMEX target windows were found")
    canonical = "".join(
        f'{row["week_ending"]},{row["release_date"]},{row["realized_variance"]:.16g}\n'
        for row in eligible
    ).encode()
    summary = {
        "revision_rows_before_five_region_start_excluded": pre_cutoff,
        "candidate_complete_region_rows": candidate_rows,
        "duplicate_week_rows_excluded": duplicate_weeks,
        "missing_regional_value_rows_excluded": missing_region_rows,
        "holiday_or_special_schedule_weeks_excluded": holiday_exclusions,
        "special_schedule_weeks_excluded": special_schedule_exclusions,
        "co_released_week_rows_excluded": co_released_week_rows,
        "missing_or_incomplete_futures_target_windows_excluded": missing_target_windows,
        "outside_target_history_rows_excluded": outside_target_history,
        "complete_forecast_window_count": len(eligible),
        "sample_regime_counts": dict(sorted(regime_counts.items())),
        "first_release_date": eligible[0]["release_date"],
        "last_release_date": eligible[-1]["release_date"],
        "target_price_first_date": first_price_date,
        "target_price_last_date": last_price_date,
        "forecast_window_sha256": hashlib.sha256(canonical).hexdigest(),
        "target_horizon_trading_sessions": 5,
        "target_is_synthetic_not_executable": True,
    }
    return eligible, summary


def build_feature_rows(first_release_records: list[dict], target_windows: list[dict]) -> list[dict]:
    records_by_date = {}
    for record in first_release_records:
        day = record["date"]
        if day in records_by_date:
            raise ValueError(f"duplicate first-release feature row for {day}")
        if record.get("source") != "EIA-912":
            raise ValueError(f"non-EIA-912 record cannot enter first-release features: {day}")
        records_by_date[day] = record

    output = []
    for index, window in enumerate(target_windows):
        week = date.fromisoformat(window["week_ending"])
        previous_day = (week - timedelta(days=7)).isoformat()
        current_day = week.isoformat()
        current = records_by_date.get(current_day)
        previous = records_by_date.get(previous_day)
        if current is None or previous is None:
            raise ValueError(
                f"missing consecutive original-estimate EIA-912 rows for {previous_day} -> {current_day}"
            )
        if (week - date.fromisoformat(previous_day)).days != 7:
            raise ValueError(f"non-contiguous regional feature dates for {current_day}")

        growth = {}
        current_total = 0.0
        previous_total = 0.0
        for field in REGIONAL_FEATURE_FIELDS:
            current_value = float(current["values"][field])
            previous_value = float(previous["values"][field])
            if not math.isfinite(current_value) or not math.isfinite(previous_value):
                raise ValueError(f"non-finite regional stock in first-release row {current_day}")
            if current_value < 0 or previous_value <= 0:
                raise ValueError(f"invalid current/prior regional stock for {field} at {current_day}")
            growth[field] = (current_value - previous_value) / previous_value
            current_total += current_value
            previous_total += previous_value

        aggregate_flow = (current_total - previous_total) / previous_total
        dispersion = float(np.std(np.asarray(list(growth.values()), dtype=float), ddof=0))
        values = [aggregate_flow, dispersion, *growth.values()]
        if not all(math.isfinite(value) for value in values):
            raise ValueError(f"non-finite regional-flow feature at {current_day}")
        realized_variance = float(window["realized_variance"])
        if realized_variance <= 0 or not math.isfinite(realized_variance):
            raise ValueError(f"invalid target realized variance at {current_day}")
        release_month = date.fromisoformat(window["release_date"]).month
        regime = window["sample_regime"]
        output.append({
            **window,
            "target_window_index": index,
            "target_log_realized_variance": math.log(realized_variance),
            "regional_flow_dispersion": dispersion,
            "aggregate_flow_rate": aggregate_flow,
            "aggregate_flow_abs": abs(aggregate_flow),
            "release_month": release_month,
            "is_2018_sample": regime == "2018_sample_first_release",
            "is_2018_transition": regime == "2018_transition_2015_sample_first_release",
            **{f"growth_{field}": growth[field] for field in REGIONAL_FEATURE_FIELDS},
        })
    return output


def add_har_features(feature_rows: list[dict]) -> tuple[list[dict], list[dict]]:
    ordered = sorted(feature_rows, key=lambda row: row["release_date"])
    if len(ordered) <= HAR_WARMUP_WINDOWS:
        raise ValueError("insufficient complete target windows for the 13-window HAR warm-up")
    model_rows = []
    warmup = []
    log_rv = [float(row["target_log_realized_variance"]) for row in ordered]
    for index, row in enumerate(ordered):
        if index < HAR_WARMUP_WINDOWS:
            warmup.append({
                "target_window_index": row["target_window_index"],
                "week_ending": row["week_ending"],
                "release_date": row["release_date"],
                "reason": "HAR_WARMUP_13_PRIOR_COMPLETE_WINDOWS_REQUIRED",
                "detail": f"available_prior_complete_windows={index}",
            })
            continue
        prior = log_rv[index - HAR_WARMUP_WINDOWS:index]
        enriched = dict(row)
        enriched["har_logrv_lag1"] = prior[-1]
        enriched["har_logrv_mean4"] = float(np.mean(prior[-4:]))
        enriched["har_logrv_mean13"] = float(np.mean(prior))
        enriched["har_source_last_release_date"] = ordered[index - 1]["release_date"]
        model_rows.append(enriched)
    return model_rows, warmup


def split_samples(rows: list[dict]) -> dict:
    count = len(rows)
    first = math.floor(0.60 * count)
    second = math.floor(0.80 * count)
    train_pre = rows[:first]
    validation_pre = rows[first:second]
    test = rows[second:]
    if len(train_pre) <= PURGE_WINDOWS or len(validation_pre) <= PURGE_WINDOWS:
        raise ValueError("insufficient observations for five-window chronological purges")
    train_purged = train_pre[-PURGE_WINDOWS:]
    validation_purged = validation_pre[-PURGE_WINDOWS:]
    train = train_pre[:-PURGE_WINDOWS]
    validation = validation_pre[:-PURGE_WINDOWS]
    if min(len(train), len(validation), len(test)) <= 0:
        raise ValueError("chronological split is empty after purging")
    return {
        "train": train,
        "validation": validation,
        "test": test,
        "purged": [
            {"row": row, "reason": "TRAIN_VALIDATION_BOUNDARY_PURGE"}
            for row in train_purged
        ] + [
            {"row": row, "reason": "VALIDATION_TEST_BOUNDARY_PURGE"}
            for row in validation_purged
        ],
        "boundaries": {
            "eligible_count_before_purge": count,
            "train_boundary_index": first,
            "validation_test_boundary_index": second,
            "train_pre_purge_count": len(train_pre),
            "validation_pre_purge_count": len(validation_pre),
            "test_count": len(test),
            "train_count_after_purge": len(train),
            "validation_count_after_purge": len(validation),
            "train_purge_count": len(train_purged),
            "validation_purge_count": len(validation_purged),
            "purge_windows_per_boundary": PURGE_WINDOWS,
            "train_last_release_date": train[-1]["release_date"],
            "validation_first_release_date": validation[0]["release_date"],
            "validation_last_release_date": validation[-1]["release_date"],
            "test_first_release_date": test[0]["release_date"],
            "test_last_release_date": test[-1]["release_date"],
        },
    }


def continuous_feature_names(include_dispersion: bool) -> list[str]:
    names = list(CONTINUOUS_BASELINE)
    if include_dispersion:
        names.append("regional_flow_dispersion")
    return names


def dummy_feature_names(include_transition: bool) -> list[str]:
    names = list(MONTH_DUMMIES) + ["regime_2018"]
    if include_transition:
        names.append("transition_2018")
    return names


def row_design_vector(
    row: dict,
    means: dict,
    scales: dict,
    include_dispersion: bool,
    include_transition: bool,
) -> list[float]:
    continuous = continuous_feature_names(include_dispersion)
    vector = [(float(row[key]) - means[key]) / scales[key] for key in continuous]
    month = int(row["release_month"])
    vector.extend(1.0 if month == value else 0.0 for value in range(2, 13))
    vector.append(1.0 if row["sample_regime"] == "2018_sample_first_release" else 0.0)
    if include_transition:
        vector.append(
            1.0
            if row["sample_regime"] == "2018_transition_2015_sample_first_release"
            else 0.0
        )
    return vector


def fit_ols(rows: list[dict], *, include_dispersion: bool, include_transition: bool) -> dict:
    if len(rows) < 20:
        raise ValueError("too few training observations for the frozen OLS specification")
    continuous = continuous_feature_names(include_dispersion)
    means = {key: float(np.mean([row[key] for row in rows])) for key in continuous}
    scales = {key: float(np.std([row[key] for row in rows], ddof=0)) for key in continuous}
    if any(not math.isfinite(scales[key]) or scales[key] <= 1e-12 for key in continuous):
        raise ValueError("constant or invalid training-only continuous predictor")
    feature_names = continuous + dummy_feature_names(include_transition)
    x = np.asarray([
        [1.0] + row_design_vector(row, means, scales, include_dispersion, include_transition)
        for row in rows
    ], dtype=float)
    y = np.asarray([row["target_log_realized_variance"] for row in rows], dtype=float)
    if not np.all(np.isfinite(x)) or not np.all(np.isfinite(y)):
        raise ValueError("non-finite OLS training design")
    beta, _, rank, singular_values = np.linalg.lstsq(x, y, rcond=None)
    if int(rank) != x.shape[1]:
        raise ValueError(
            f"rank-deficient OLS design: rank={int(rank)}, columns={x.shape[1]}"
        )
    names = ["intercept"] + feature_names
    return {
        "means": means,
        "scales": scales,
        "feature_names": names,
        "coefficients": {name: float(value) for name, value in zip(names, beta)},
        "rank": int(rank),
        "condition_number": float(singular_values[0] / singular_values[-1]),
        "include_dispersion": include_dispersion,
        "include_transition": include_transition,
    }


def predict(model: dict, rows: list[dict]) -> np.ndarray:
    include_dispersion = model["include_dispersion"]
    include_transition = model["include_transition"]
    x = np.asarray([
        [1.0] + row_design_vector(
            row, model["means"], model["scales"], include_dispersion, include_transition
        )
        for row in rows
    ], dtype=float)
    beta = np.asarray([model["coefficients"][name] for name in model["feature_names"]], dtype=float)
    return x @ beta


def metric_summary(actual: np.ndarray, predicted: np.ndarray) -> dict:
    errors = np.asarray(actual, dtype=float) - np.asarray(predicted, dtype=float)
    return {
        "rmse": float(np.sqrt(np.mean(errors ** 2))),
        "mae": float(np.mean(np.abs(errors))),
        "observations": int(len(errors)),
    }


def circular_block_bootstrap_ci(
    values: list[float],
    reps: int = BOOTSTRAP_REPLICATIONS,
    block: int = BOOTSTRAP_BLOCK_LENGTH,
    seed: int = BOOTSTRAP_SEED,
) -> tuple[float, float, float]:
    array = np.asarray(values, dtype=float)
    if len(array) < block or block < 1 or reps < 100:
        raise ValueError("insufficient observations or replications for circular block bootstrap")
    if not np.all(np.isfinite(array)):
        raise ValueError("non-finite paired test-loss differences")
    rng = np.random.default_rng(seed)
    block_count = math.ceil(len(array) / block)
    offsets = np.arange(block, dtype=int)
    means = np.empty(reps, dtype=float)
    for index in range(reps):
        starts = rng.integers(0, len(array), size=block_count)
        sample_indices = np.concatenate([(start + offsets) % len(array) for start in starts])[:len(array)]
        means[index] = float(np.mean(array[sample_indices]))
    low, high = np.quantile(means, [0.025, 0.975])
    return float(low), float(np.mean(means)), float(high)


def run_variant(rows: list[dict], variant: str) -> dict:
    include_transition = variant == "transition_sensitivity"
    splits = split_samples(rows)
    train = splits["train"]
    baseline_model = fit_ols(train, include_dispersion=False, include_transition=include_transition)
    augmented_model = fit_ols(train, include_dispersion=True, include_transition=include_transition)
    metrics = {}
    forecast_rows = []
    paired_test_differences = []

    for split_name in ("train", "validation", "test"):
        split_rows = splits[split_name]
        actual = np.asarray([row["target_log_realized_variance"] for row in split_rows], dtype=float)
        baseline_prediction = predict(baseline_model, split_rows)
        augmented_prediction = predict(augmented_model, split_rows)
        baseline_metrics = metric_summary(actual, baseline_prediction)
        augmented_metrics = metric_summary(actual, augmented_prediction)
        if baseline_metrics["rmse"] <= 0:
            raise ValueError(f"baseline RMSE is zero for {variant}/{split_name}")
        improvement = (baseline_metrics["rmse"] - augmented_metrics["rmse"]) / baseline_metrics["rmse"]
        metrics[split_name] = {
            "baseline": baseline_metrics,
            "augmented": augmented_metrics,
            "rmse_improvement_fraction": float(improvement),
            "rmse_improvement_percent": float(100.0 * improvement),
            "evaluation_role": "IN_SAMPLE_FIT" if split_name == "train" else "OUT_OF_SAMPLE",
        }
        for row, base_pred, aug_pred, observed in zip(
            split_rows, baseline_prediction, augmented_prediction, actual
        ):
            output = dict(row)
            output.update({
                "variant": variant,
                "split": split_name,
                "baseline_prediction": float(base_pred),
                "augmented_prediction": float(aug_pred),
                "baseline_error": float(observed - base_pred),
                "augmented_error": float(observed - aug_pred),
            })
            forecast_rows.append(output)
        if split_name == "test":
            paired_test_differences = (
                (actual - baseline_prediction) ** 2 - (actual - augmented_prediction) ** 2
            ).astype(float).tolist()

    dispersion_coefficient = augmented_model["coefficients"]["regional_flow_dispersion"]
    result = {
        "variant": variant,
        "sample_counts": {
            "eligible_after_har_warmup_before_purge": len(rows),
            "train": len(splits["train"]),
            "validation": len(splits["validation"]),
            "test": len(splits["test"]),
            "purged": len(splits["purged"]),
            "total_after_purge": (
                len(splits["train"]) + len(splits["validation"]) + len(splits["test"])
            ),
        },
        "split_boundaries": splits["boundaries"],
        "metrics": metrics,
        "standardized_regional_dispersion_coefficient": float(dispersion_coefficient),
        "models": {
            "baseline": baseline_model,
            "augmented": augmented_model,
        },
        "purged_rows": splits["purged"],
        "paired_test_squared_error_reduction_mean": float(np.mean(paired_test_differences)),
    }
    if variant == "primary":
        low, mean, high = circular_block_bootstrap_ci(paired_test_differences)
        result["paired_test_squared_error_reduction_bootstrap_95pct"] = {
            "lower": low,
            "bootstrap_mean": mean,
            "upper": high,
            "replications": BOOTSTRAP_REPLICATIONS,
            "block_length": BOOTSTRAP_BLOCK_LENGTH,
            "circular": True,
            "seed": BOOTSTRAP_SEED,
        }
    return {"result": result, "forecast_rows": forecast_rows}


def build_excluded_rows(warmup: list[dict], primary_rows: list[dict], primary_result: dict, sensitivity_result: dict) -> list[dict]:
    excluded = []
    for row in warmup:
        excluded.append({"variant": "ALL", **row})
    transition_rows = [
        row for row in primary_rows
        if row["sample_regime"] == "2018_transition_2015_sample_first_release"
    ]
    for row in transition_rows:
        excluded.append({
            "variant": "primary",
            "target_window_index": row["target_window_index"],
            "week_ending": row["week_ending"],
            "release_date": row["release_date"],
            "reason": "PREREGISTERED_2018_TRANSITION_EXCLUDED_FROM_PRIMARY",
            "detail": "Included only in the separate transition-indicator sensitivity.",
        })
    for variant_result in (primary_result, sensitivity_result):
        variant = variant_result["variant"]
        for item in variant_result["purged_rows"]:
            row = item["row"]
            excluded.append({
                "variant": variant,
                "target_window_index": row["target_window_index"],
                "week_ending": row["week_ending"],
                "release_date": row["release_date"],
                "reason": item["reason"],
                "detail": "Five eligible windows removed at the chronological split boundary.",
            })
    return excluded


def recompute_persisted_forecast_metrics(path: Path) -> dict:
    grouped = defaultdict(list)
    with path.open("r", encoding="utf-8", newline="") as handle:
        for row in csv.DictReader(handle):
            grouped[(row["variant"], row["split"])].append(row)
    result = {}
    for variant in ("primary", "transition_sensitivity"):
        result[variant] = {}
        for split in ("train", "validation", "test"):
            rows = grouped.get((variant, split), [])
            if not rows:
                raise ValueError(f"persisted forecast CSV is missing {variant}/{split} rows")
            actual = np.asarray([float(row["target_log_realized_variance"]) for row in rows])
            baseline = np.asarray([float(row["baseline_prediction"]) for row in rows])
            augmented = np.asarray([float(row["augmented_prediction"]) for row in rows])
            result[variant][split] = {
                "baseline": metric_summary(actual, baseline),
                "augmented": metric_summary(actual, augmented),
            }
            for row in rows:
                rv = float(row["realized_variance"])
                log_returns = json.loads(row["target_log_returns"])
                reproduced_rv = sum(float(value) ** 2 for value in log_returns)
                if abs(math.log(rv) - float(row["target_log_realized_variance"])) > 1e-12:
                    raise ValueError("persisted target log variance does not match realized variance")
                if abs(reproduced_rv - rv) > max(1e-12, rv * 1e-10):
                    raise ValueError("persisted target log returns do not reproduce realized variance")
    primary_test = grouped[("primary", "test")]
    actual = np.asarray([float(row["target_log_realized_variance"]) for row in primary_test])
    baseline = np.asarray([float(row["baseline_prediction"]) for row in primary_test])
    augmented = np.asarray([float(row["augmented_prediction"]) for row in primary_test])
    paired = ((actual - baseline) ** 2 - (actual - augmented) ** 2).tolist()
    result["primary_test_bootstrap_95pct"] = circular_block_bootstrap_ci(paired)
    result["forecast_row_count"] = sum(len(rows) for rows in grouped.values())
    return result


def compare_metric_reproduction(reproduced: dict, primary: dict, sensitivity: dict) -> dict:
    for variant, expected in (("primary", primary), ("transition_sensitivity", sensitivity)):
        for split in ("train", "validation", "test"):
            for model in ("baseline", "augmented"):
                for metric in ("rmse", "mae", "observations"):
                    actual_value = reproduced[variant][split][model][metric]
                    expected_value = expected["metrics"][split][model][metric]
                    if metric == "observations":
                        if actual_value != expected_value:
                            raise ValueError(f"persisted {variant}/{split}/{model} observation count mismatch")
                    elif abs(actual_value - expected_value) > 1e-11:
                        raise ValueError(f"persisted {variant}/{split}/{model}/{metric} mismatch")
    expected_ci = primary["paired_test_squared_error_reduction_bootstrap_95pct"]
    actual_ci = reproduced["primary_test_bootstrap_95pct"]
    for index, key in enumerate(("lower", "bootstrap_mean", "upper")):
        if abs(actual_ci[index] - expected_ci[key]) > 1e-11:
            raise ValueError(f"persisted primary bootstrap {key} mismatch")
    return {
        "status": "PASS",
        "forecast_row_count": reproduced["forecast_row_count"],
        "metrics_reproduced_from_persisted_csv": True,
        "target_realized_variance_reproduced_from_five_log_returns": True,
        "bootstrap_reproduced_from_persisted_test_forecasts": True,
    }


def determine_disposition(primary: dict, sensitivity: dict) -> tuple[str, dict]:
    primary_count = primary["sample_counts"]["total_after_purge"]
    validation_improvement = primary["metrics"]["validation"]["rmse_improvement_percent"]
    test_improvement = primary["metrics"]["test"]["rmse_improvement_percent"]
    coefficient = primary["standardized_regional_dispersion_coefficient"]
    ci_lower = primary["paired_test_squared_error_reduction_bootstrap_95pct"]["lower"]
    sensitivity_coefficient = sensitivity["standardized_regional_dispersion_coefficient"]
    sensitivity_test_improvement = sensitivity["metrics"]["test"]["rmse_improvement_percent"]
    criteria = {
        "at_least_200_primary_forecasts_after_all_purges": primary_count >= 200,
        "positive_standardized_regional_dispersion_coefficient": coefficient > 0,
        "validation_rmse_improvement_at_least_1_percent": validation_improvement >= 1.0,
        "test_rmse_improvement_at_least_1_percent": test_improvement >= 1.0,
        "primary_test_bootstrap_lower_bound_strictly_positive": ci_lower > 0.0,
        "transition_sensitivity_coefficient_and_test_improvement_positive": (
            sensitivity_coefficient > 0 and sensitivity_test_improvement > 0
        ),
    }
    if primary_count < 200:
        disposition = "INCONCLUSIVE/INFEASIBLE — FROZEN MINIMUM SAMPLE NOT MET"
    elif test_improvement < 0 or coefficient <= 0:
        disposition = "REJECTED — FROZEN FORECASTING SPECIFICATION"
    elif all(criteria.values()):
        disposition = "SUPPORTED FORECASTING EVIDENCE (PROVISIONAL)"
    else:
        disposition = "INCONCLUSIVE — FROZEN SUPPORT CRITERIA NOT ALL MET"
    return disposition, criteria


def run_experiment(
    output_dir: Path,
    *,
    run_id: str,
    source_sha: str,
    repo_root: Path,
    fetcher=fetch_bytes,
    retrieved_at: datetime | None = None,
) -> dict:
    output_dir.mkdir(parents=True, exist_ok=True)
    now = retrieved_at or datetime.now(timezone.utc)
    result = {
        "hypothesis_id": HYPOTHESIS_ID,
        "run_id": str(run_id),
        "source_commit_sha": source_sha,
        "retrieved_at_utc": now.astimezone(timezone.utc).isoformat().replace("+00:00", "Z"),
        "execution_status": "RUNNING",
        "source_acceptance": "NOT_ACCEPTED",
        "backtest_status": "NOT_RUN",
        "evidence_tier": "PROVISIONAL",
        "research_scope": "forecast-only; no PnL, trading or strategy-ranking claim",
        "errors": [],
    }
    try:
        closure_path = repo_root / "research" / f"CLOSED-{HYPOTHESIS_ID}.md"
        if closure_path.is_file():
            raise RuntimeError(
                f"HYPOTHESIS_CLOSED: {HYPOTHESIS_ID}; see {closure_path.name}. "
                "A new target or information set requires a new hypothesis identity and preregistration."
            )
        prereg_path = repo_root / "research/PREREGISTERED-QFR-2026-12-01-EIA-REGIONAL-FLOW-NYMEX-FUTURES-VOL-01.md"
        prereg_raw = prereg_path.read_bytes()
        prereg_text = prereg_raw.decode("utf-8")
        for required in (
            HYPOTHESIS_ID,
            "BOOTSTRAP",
            "At least 200 complete primary forecasts",
            "The 95% block-bootstrap lower bound",
            "Transition sensitivity",
        ):
            if required.lower() not in prereg_text.lower():
                raise ValueError(f"frozen preregistration is missing required term: {required}")
        preflight, preflight_sha = load_pinned_preflight(repo_root)
        bodies, source_metadata = fetch_pinned_sources(fetcher)

        revision_records = extract_weekly_records(
            bodies["revision_history_xls"], "pinned original-estimate EIA-912 revision archive", sheet_index=0
        )
        first_release = build_first_release_panel(revision_records)
        if first_release["summary"]["eligible_first_release_row_count"] != EXPECTED_FEATURE_ROWS:
            raise ValueError("original-estimate feature row count differs from frozen preflight")
        if first_release["summary"]["sha256"] != EXPECTED_FEATURE_PANEL_SHA256:
            raise ValueError("original-estimate feature panel hash differs from frozen preflight")

        contract_observations = {}
        contract_summaries = {}
        for contract in (1, 2, 3):
            key = f"futures_contract_{contract}_html"
            parsed = parse_daily_price_html(bodies[key], label=f"EIA NYMEX Contract {contract}")
            contract_observations[contract] = [
                item for item in parsed["observations"]
                if "2015-11-18" <= item["date"] <= FUTURES_HISTORY_LAST_DATE
            ]
            contract_summaries[str(contract)] = {
                key: value for key, value in parsed.items() if key != "observations"
            }
        constant_maturity = build_constant_maturity_series(
            contract_observations, target_days=FUTURES_CONSTANT_MATURITY_DAYS
        )
        if constant_maturity["observation_count"] != EXPECTED_TARGET_ROWS:
            raise ValueError("constant-maturity target observation count differs from frozen preflight")
        if constant_maturity["sha256"] != EXPECTED_CONSTANT_MATURITY_SHA256:
            raise ValueError("constant-maturity target hash differs from frozen preflight")

        reference_audit = build_forecast_window_audit(
            revision_records, constant_maturity["observations"]
        )
        if reference_audit["complete_forecast_window_count"] != EXPECTED_TARGET_WINDOWS:
            raise ValueError("reference target-window count differs from frozen preflight")
        if reference_audit["forecast_window_sha256"] != EXPECTED_FORECAST_WINDOW_SHA256:
            raise ValueError("reference target-window hash differs from frozen preflight")

        target_windows, target_summary = build_full_target_windows(
            revision_records, constant_maturity["observations"]
        )
        if target_summary["complete_forecast_window_count"] != reference_audit["complete_forecast_window_count"]:
            raise ValueError("full target-window builder count differs from reference audit")
        if target_summary["forecast_window_sha256"] != reference_audit["forecast_window_sha256"]:
            raise ValueError("full target-window builder hash differs from reference audit")
        transition_count = sum(
            row["sample_regime"] == "2018_transition_2015_sample_first_release"
            for row in target_windows
        )
        if transition_count != EXPECTED_TRANSITION_WINDOWS:
            raise ValueError(f"expected six 2018 transition windows, found {transition_count}")
        if any("2024_transition" in row["sample_regime"] for row in target_windows):
            raise ValueError("unexpected 2024 sample-transition window in the frozen target history")

        features = build_feature_rows(first_release["records"], target_windows)
        if len(features) != EXPECTED_TARGET_WINDOWS:
            raise ValueError("regional feature panel does not cover every eligible target window")
        model_rows, warmup = add_har_features(features)
        primary_rows = [
            row for row in model_rows
            if row["sample_regime"] != "2018_transition_2015_sample_first_release"
        ]
        if len(primary_rows) != 240 or len(model_rows) != 246:
            raise ValueError(
                f"frozen warm-up/transition counts changed: all={len(model_rows)}, primary={len(primary_rows)}"
            )

        primary_output = run_variant(primary_rows, "primary")
        sensitivity_output = run_variant(model_rows, "transition_sensitivity")
        primary_result = primary_output["result"]
        sensitivity_result = sensitivity_output["result"]
        if primary_result["sample_counts"]["total_after_purge"] < 200:
            raise ValueError("primary forecast count after purges is below the frozen 200-row minimum")
        disposition, criteria = determine_disposition(primary_result, sensitivity_result)
        forecast_rows = primary_output["forecast_rows"] + sensitivity_output["forecast_rows"]
        excluded_rows = build_excluded_rows(
            warmup, model_rows, primary_result, sensitivity_result
        )
        forecast_path = output_dir / "forecast_rows.csv"
        excluded_path = output_dir / "excluded_rows.csv"
        write_csv(forecast_path, forecast_rows, CSV_FIELDS)
        write_csv(excluded_path, excluded_rows, EXCLUDED_FIELDS)

        reproduced = recompute_persisted_forecast_metrics(forecast_path)
        reproduction_audit = compare_metric_reproduction(
            reproduced, primary_result, sensitivity_result
        )
        result.update({
            "execution_status": "COMPLETED",
            "source_acceptance": "PROVISIONAL_ACCEPTED",
            "backtest_status": "COMPLETED_FORECAST_ONLY",
            "disposition": disposition,
            "evidence_tier": "PROVISIONAL",
            "feature_source_status": "VERIFIED — original-estimate EIA-912 archive",
            "target_source_status": "PROVISIONAL — EIA-published official NYMEX closes; historical correction log unavailable",
            "target_is_synthetic_not_executable": True,
            "target_maturity_days_to_delivery_start": FUTURES_CONSTANT_MATURITY_DAYS,
            "target_close_time": "2:30 p.m. Eastern",
            "source_preflight": {
                "path": str(PREFLIGHT_MANIFEST_PATH),
                "sha256": preflight_sha,
                "original_execution_status": preflight.get("execution_status"),
                "overall_source_acceptance_in_preflight": preflight.get("source_acceptance"),
            },
            "source_metadata": source_metadata,
            "source_hashes": {
                **{key: value["sha256"] for key, value in source_metadata.items()},
                "first_release_feature_panel": first_release["summary"]["sha256"],
                "constant_maturity_target": constant_maturity["sha256"],
                "complete_target_windows": target_summary["forecast_window_sha256"],
                "preregistration_sha256": sha256_bytes(prereg_raw),
            },
            "source_coverage": {
                "original_estimate_rows": first_release["summary"]["eligible_first_release_row_count"],
                "first_release_first_week_ending": first_release["summary"]["first_regular_five_region_week_ending"],
                "first_release_last_week_ending": first_release["summary"]["last_first_release_week_ending"],
                "constant_maturity_observations": constant_maturity["observation_count"],
                "constant_maturity_first_date": constant_maturity["first_date"],
                "constant_maturity_last_date": constant_maturity["last_date"],
                "target_windows": target_summary,
                "contract_pages": contract_summaries,
            },
            "feature_definition": {
                "regional_growth": "(current week's original EIA-912 regional stock - preceding week's own original EIA-912 stock) / preceding week's original stock",
                "regional_dispersion": "population standard deviation of the five regional week-over-week growth rates",
                "aggregate_flow_rate": "(sum of current first-release regional stocks - sum of preceding first-release regional stocks) / sum of preceding first-release regional stocks",
                "regional_fields": list(REGIONAL_FEATURE_FIELDS),
                "no_current_vintage_substitution": True,
                "no_forward_fill_or_interpolation": True,
            },
            "target_definition": {
                "target": "natural log of the sum of five squared daily log returns in the synthetic 45-calendar-day-to-delivery-start NYMEX series",
                "baseline_close": "prior Wednesday 2:30 p.m. Eastern EIA-published official NYMEX close",
                "target_sessions": "Thursday, Friday, Monday, Tuesday, Wednesday after the WNGSR release",
                "source_correction_history_verified": False,
                "executable_contract": False,
            },
            "model_specification": {
                "baseline_continuous_predictors": list(CONTINUOUS_BASELINE),
                "augmented_additional_predictor": "regional_flow_dispersion",
                "month_fixed_effects": "11 release-month indicators (February-December; January reference)",
                "regime_indicator": "2018 sample first-release regime",
                "transition_sensitivity_indicator": "2018 sample transition",
                "target": "log realized variance",
                "estimator": "ordinary least squares via numpy.linalg.lstsq",
                "continuous_scaling": "training-sample mean and population standard deviation only; categorical indicators remain unscaled",
                "fit_policy": "train-only fit; validation and test are forecast once without refitting or tuning",
                "har_history": "previous 1, 4 and 13 complete target windows; includes earlier 2018-transition market returns even when transition windows are excluded from primary estimation",
                "split": "chronological 60/20/20 before purge; last five train and last five validation rows removed at the two split boundaries",
                "bootstrap": {
                    "type": "circular moving-block bootstrap",
                    "replications": BOOTSTRAP_REPLICATIONS,
                    "block_length": BOOTSTRAP_BLOCK_LENGTH,
                    "seed": BOOTSTRAP_SEED,
                    "statistic": "mean(test baseline squared error - augmented squared error)",
                    "interval": "percentile 95%",
                },
                "transition_sensitivity": "same model with the six 2018 transition windows included and a separate transition indicator",
            },
            "sample_counts": {
                "complete_target_windows": len(target_windows),
                "2018_transition_windows": transition_count,
                "har_warmup_windows_excluded": len(warmup),
                "model_rows_after_har_warmup": len(model_rows),
                "primary_rows_after_transition_exclusion": len(primary_rows),
                "primary_forecasts_after_purges": primary_result["sample_counts"]["total_after_purge"],
                "primary": primary_result["sample_counts"],
                "transition_sensitivity": sensitivity_result["sample_counts"],
            },
            "primary": primary_result,
            "transition_sensitivity": sensitivity_result,
            "support_criteria": criteria,
            "persisted_forecast_audit": reproduction_audit,
            "artifacts": {
                "forecast_rows": "forecast_rows.csv",
                "excluded_rows": "excluded_rows.csv",
                "forecast_rows_sha256": sha256_bytes(forecast_path.read_bytes()),
                "excluded_rows_sha256": sha256_bytes(excluded_path.read_bytes()),
            },
            "daily_kpi": {
                "2026-12-01": "already satisfied by distinct H.4.1 run 46545607461; this experiment is additional research and was not quota-driven"
            },
            "limitations": [
                "The EIA NYMEX price history has no independently verified historical correction log; target source remains provisional.",
                "The 45-day constant-maturity series is synthetic and non-executable; this is forecast-only, not PnL or strategy evidence.",
                "The EIA source preflight's overall NOT_ACCEPTED status reflects the separate failed DHHNGSP ALFRED spot route; this experiment uses the independently pinned NYMEX target instead.",
                "Historical WNGSR schedule evidence is bounded; the documented 2023 delay/co-release and 2018 national day of mourning are excluded, but an exhaustive archive-wide exception calendar is not established.",
                "Regional dispersion is an incremental forecasting hypothesis; the result does not establish causality or a tradable edge.",
            ],
            "errors": [],
        })
        result["completed_at_utc"] = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
        write_json(output_dir / "result.json", result)
        return result
    except Exception as exc:
        result["execution_status"] = "ERROR"
        result["backtest_status"] = "NOT_COMPLETED"
        result["completed_at_utc"] = datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
        result["errors"].append(f"{type(exc).__name__}: {exc}")
        write_json(output_dir / "result.json", result)
        return result


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output-dir", required=True)
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--source-sha", required=True)
    parser.add_argument("--repo-root", default=".")
    args = parser.parse_args()
    result = run_experiment(
        Path(args.output_dir),
        run_id=args.run_id,
        source_sha=args.source_sha,
        repo_root=Path(args.repo_root),
    )
    print(json.dumps({
        "execution_status": result.get("execution_status"),
        "source_acceptance": result.get("source_acceptance"),
        "backtest_status": result.get("backtest_status"),
        "disposition": result.get("disposition"),
        "sample_counts": result.get("sample_counts"),
        "support_criteria": result.get("support_criteria"),
        "errors": result.get("errors"),
    }, indent=2, sort_keys=True))
    return 0 if result.get("execution_status") == "COMPLETED" else 1


if __name__ == "__main__":
    raise SystemExit(main())
