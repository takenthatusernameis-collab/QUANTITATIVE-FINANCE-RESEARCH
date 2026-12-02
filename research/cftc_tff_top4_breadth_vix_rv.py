#!/usr/bin/env python3
"""Frozen forecast test: cross-market CFTC TFF concentration breadth -> VIX realized variance."""
from __future__ import annotations

import argparse
import bisect
import csv
import hashlib
import json
import math
from collections import defaultdict
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import numpy as np

from research.cftc_tff_concentration_vix_source_preflight import (
    END,
    MAX_BYTES,
    START,
    clean_panel,
    count_targets,
    exclusion,
    get,
    mature_report_origins,
    meta,
    parse_rows,
    parse_vix,
    require,
)

HYPOTHESIS_ID = "QFR-2026-12-02-CFTC-TFF-TOP4-BREADTH-VIX-RV-01"
PREFLIGHT_MANIFEST_PATH = Path(
    "reports/generated/cftc-tff-concentration-vix-source-preflight/46777107042/preflight.json"
)
PREFLIGHT_MODULE_PATH = Path("research/cftc_tff_concentration_vix_source_preflight.py")
PREFLIGHT_MANIFEST_GIT_BLOB_SHA = "8071c0424ec120ecb5bff2c0a2ff561ce0385ea3"
PREFLIGHT_MODULE_GIT_BLOB_SHA = "ab3522a4899938b3e59fbfc58a4acca8da0706ab"
PREFLIGHT_SOURCE_COMMIT_SHA = "d591c3b1e6c06e6f3c2770e162e8c6c5f33cd83f"
EXPECTED_CFTC_SHA256 = "d8630a18361c7a009f090e9f3bb5f01ba6d6d98f7ccc316676ae52968d721077"
EXPECTED_VIX_SHA256 = "acccc015bd21c0e497543fa9c0707a65a08fbc1165463ea63fdb9c9d50cd699e"
EXPECTED_CFTC_ROWS = 32931
EXPECTED_VIX_ROWS = 3657
EXPECTED_MATURE_REPORT_DATES = 574
EXPECTED_COMPLETE_ORIGINS = 571
EXPECTED_MODEL_SAMPLES = 498
EXPECTED_OVERLAP_EXCLUSIONS = 73
EXPECTED_INCOMPLETE_FORWARD_WINDOWS = 3
EXPECTED_MARKETS = 91

WARMUP_REPORTS = 156
MIN_MARKETS_PER_REPORT = 10
TOP4_QUANTILE = 0.90
AVAILABILITY_LAG_DAYS = 8
FORECAST_HORIZON = 5
HAR_WINDOWS = (1, 5, 22)
MIN_TRAIN_ROWS = 200
MIN_VALIDATION_ROWS = 60
MIN_TEST_ROWS = 60
PURGE_SAMPLES = 1
BOOTSTRAP_REPLICATIONS = 2000
BOOTSTRAP_BLOCK_LENGTH = 4
BOOTSTRAP_SEED = 20261202


class SourceAcceptanceFailure(RuntimeError):
    """The sources ran, but a frozen source acceptance gate failed."""


class SampleAlignmentFailure(RuntimeError):
    """Pinned source data were accepted, but frozen sample alignment did not reconcile."""


def git_blob_sha(raw: bytes) -> str:
    header = b"blob " + str(len(raw)).encode("ascii") + b"\0"
    return hashlib.sha1(header + raw).hexdigest()


def sha256(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def log_positive(value: float) -> float:
    if not math.isfinite(value) or value < 0:
        raise ValueError(f"invalid realized variance: {value}")
    return math.log(max(value, 1e-12))


def load_sources() -> tuple[list[dict], list[tuple[str, float]], dict, list[str], dict]:
    manifest_raw = PREFLIGHT_MANIFEST_PATH.read_bytes()
    if git_blob_sha(manifest_raw) != PREFLIGHT_MANIFEST_GIT_BLOB_SHA:
        raise SourceAcceptanceFailure("pinned CFTC TFF/VIX preflight manifest Git blob SHA changed")
    manifest = json.loads(manifest_raw.decode("utf-8"))
    module_raw = PREFLIGHT_MODULE_PATH.read_bytes()
    if git_blob_sha(module_raw) != PREFLIGHT_MODULE_GIT_BLOB_SHA:
        raise SourceAcceptanceFailure("pinned source-preflight parser module Git blob SHA changed")
    if (
        manifest.get("execution_status") != "COMPLETED"
        or manifest.get("source_acceptance") != "PROVISIONAL_ACCEPTED"
        or manifest.get("provenance", {}).get("source_sha") != PREFLIGHT_SOURCE_COMMIT_SHA
        or manifest.get("study_period") != {"start": START.isoformat(), "end": END.isoformat()}
        or manifest.get("cftc_tff", {}).get("sha256") != EXPECTED_CFTC_SHA256
        or manifest.get("vix_target", {}).get("sha256") != EXPECTED_VIX_SHA256
    ):
        raise SourceAcceptanceFailure("pinned source-preflight manifest failed its frozen acceptance checks")
    if manifest.get("archive", {}).get("missing_sample_years") != []:
        raise SourceAcceptanceFailure("one or more sampled official annual CFTC text archives are absent")
    if manifest.get("feature_panel", {}).get("unique_contract_markets") != EXPECTED_MARKETS:
        raise SourceAcceptanceFailure("pinned mature contract-market universe changed")
    if manifest.get("feature_panel", {}).get(
        "report_dates_meeting_156_week_market_warmup_and_10_market_minimum"
    ) != EXPECTED_MATURE_REPORT_DATES:
        raise SourceAcceptanceFailure("pinned mature CFTC report-date count changed")
    if manifest.get("target_alignment", {}).get("eligible_origins") != EXPECTED_COMPLETE_ORIGINS:
        raise SourceAcceptanceFailure("pinned post-lag VIX origin count changed")

    cftc_url = manifest["cftc_tff"]["final_url"]
    cftc_response = get(cftc_url, max_bytes=MAX_BYTES)
    cftc_body = require(cftc_response, "CFTC TFF historical API")
    cftc_digest = sha256(cftc_body)
    if cftc_digest != EXPECTED_CFTC_SHA256:
        raise SourceAcceptanceFailure(
            f"CFTC TFF snapshot changed: expected {EXPECTED_CFTC_SHA256}, received {cftc_digest}"
        )
    raw_rows, raw_summary = parse_rows(cftc_body)
    if (
        raw_summary.get("api_rows_returned") != EXPECTED_CFTC_ROWS
        or raw_summary.get("valid_rows") != EXPECTED_CFTC_ROWS
        or raw_summary.get("duplicate_report_date_contract_keys") != 0
        or raw_summary.get("rows_missing_top4_concentration") != 0
        or raw_summary.get("concentration_min") is None
        or raw_summary.get("concentration_min") < 0
        or raw_summary.get("concentration_max") is None
        or raw_summary.get("concentration_max") > 100.5
    ):
        raise SourceAcceptanceFailure("CFTC TFF rows failed the frozen schema, completeness or scale gates")

    vix_url = manifest["vix_target"]["final_url"]
    vix_response = get(vix_url, max_bytes=MAX_BYTES)
    vix_body = require(vix_response, "Cboe VIX daily history")
    vix_digest = sha256(vix_body)
    if vix_digest != EXPECTED_VIX_SHA256:
        raise SourceAcceptanceFailure(
            f"Cboe VIX snapshot changed: expected {EXPECTED_VIX_SHA256}, received {vix_digest}"
        )
    vix_rows, vix_summary = parse_vix(vix_body)
    if (
        vix_summary.get("rows") != EXPECTED_VIX_ROWS
        or vix_summary.get("duplicate_dates") != 0
        or vix_summary.get("invalid_rows") != 0
        or not vix_rows
        or vix_rows[0][0] != "2010-07-20"
        or vix_rows[-1][0] != END.isoformat()
    ):
        raise SourceAcceptanceFailure("Cboe VIX snapshot failed the frozen date/coverage checks")

    panel, overlap = clean_panel(raw_rows)
    unique_markets = len({row["code"] for row in panel})
    if (
        unique_markets != EXPECTED_MARKETS
        or overlap.get("vix_target_linked_rows_excluded") != 755
        or overlap.get("constituent_rows_dropped_when_consolidated_present") != 2988
    ):
        raise SourceAcceptanceFailure("CFTC contract-market identity/deduplication audit changed")

    mature_dates, mature_counts = mature_report_origins(panel)
    target_summary = count_targets(mature_dates, vix_rows)
    if (
        len(mature_dates) != EXPECTED_MATURE_REPORT_DATES
        or target_summary.get("eligible_origins") != EXPECTED_COMPLETE_ORIGINS
        or target_summary.get("incomplete_forward_windows") != 3
    ):
        raise SourceAcceptanceFailure("CFTC warm-up or post-lag five-session target alignment changed")

    source_info = {
        "preflight_manifest_path": str(PREFLIGHT_MANIFEST_PATH),
        "preflight_manifest_git_blob_sha": PREFLIGHT_MANIFEST_GIT_BLOB_SHA,
        "preflight_source_commit_sha": PREFLIGHT_SOURCE_COMMIT_SHA,
        "preflight_module_git_blob_sha": PREFLIGHT_MODULE_GIT_BLOB_SHA,
        "source_acceptance": "PROVISIONAL_ACCEPTED",
        "evidence_tier": "PROVISIONAL",
        "cftc_tff": {
            **meta(cftc_response, cftc_body),
            "rows_returned": raw_summary["api_rows_returned"],
            "valid_rows": raw_summary["valid_rows"],
            "unique_contract_codes_before_cleaning": raw_summary["unique_contract_codes"],
            "report_dates": len(raw_summary["report_dates"]),
            "duplicate_keys": raw_summary["duplicate_report_date_contract_keys"],
            "concentration_min": raw_summary["concentration_min"],
            "concentration_max": raw_summary["concentration_max"],
        },
        "cftc_contract_universe": {
            "unique_contract_markets_after_cleaning": unique_markets,
            "vix_linked_rows_excluded": overlap["vix_target_linked_rows_excluded"],
            "constituent_rows_dropped": overlap["constituent_rows_dropped_when_consolidated_present"],
            "shared_commodity_code_groups_audited_not_deduplicated": overlap["shared_commodity_code_group_count"],
            "consolidated_groups": overlap["consolidated_groups"],
        },
        "mature_feature_panel": {
            "report_dates": len(mature_dates),
            "first_report_date": mature_dates[0],
            "last_report_date": mature_dates[-1],
            "median_mature_markets": manifest["feature_panel"]["median_mature_markets_per_report"],
            "minimum_mature_markets": manifest["feature_panel"]["minimum_mature_markets_per_report"],
            "maximum_mature_markets": manifest["feature_panel"]["maximum_mature_markets_per_report"],
            "warmup_valid_reports_excluding_current": WARMUP_REPORTS,
            "minimum_markets_per_report": MIN_MARKETS_PER_REPORT,
        },
        "vix_target": {
            **meta(vix_response, vix_body),
            "rows": vix_summary["rows"],
            "first_date": vix_summary["first_date"],
            "last_date": vix_summary["last_date"],
            "duplicate_dates": vix_summary["duplicate_dates"],
            "invalid_rows": vix_summary["invalid_rows"],
        },
        "target_alignment": {
            **target_summary,
            "forecast_horizon_sessions": FORECAST_HORIZON,
            "feature_available_after_report_date_plus_calendar_days": AVAILABILITY_LAG_DAYS,
        },
        "limitations": list(manifest.get("limitations", [])),
        "archive_sample_years": manifest["archive"].get("sample_years_found", []),
        "archive_annual_text_archive_count": manifest["archive"].get("annual_text_archive_count"),
        "special_announcements_sha256": manifest["special_announcements"].get("sha256"),
    }
    return panel, vix_rows, source_info, mature_dates, mature_counts


def build_breadth_features(panel: list[dict]) -> tuple[dict, list[dict], dict]:
    by_market: dict[str, list[dict]] = defaultdict(list)
    for row in panel:
        day = date.fromisoformat(row["date"])
        if exclusion(day) is None and row["long"] is not None and row["short"] is not None:
            by_market[row["code"]].append(row)

    flags_by_date: dict[str, list[bool]] = defaultdict(list)
    market_rows: list[dict] = []
    for code, history in sorted(by_market.items()):
        history.sort(key=lambda row: row["date"])
        for index, row in enumerate(history):
            if index < WARMUP_REPORTS:
                continue
            prior = history[index - WARMUP_REPORTS:index]
            long_threshold = float(np.quantile(
                [float(item["long"]) for item in prior], TOP4_QUANTILE, method="linear"
            ))
            short_threshold = float(np.quantile(
                [float(item["short"]) for item in prior], TOP4_QUANTILE, method="linear"
            ))
            extreme = (
                float(row["long"]) > long_threshold
                or float(row["short"]) > short_threshold
            )
            flags_by_date[row["date"]].append(extreme)
            market_rows.append({
                "report_date": row["date"],
                "contract_market_code": code,
                "market_name": row["name"],
                "gross_top4_long_pct": float(row["long"]),
                "gross_top4_short_pct": float(row["short"]),
                "trailing_156_report_long_q90_pct": long_threshold,
                "trailing_156_report_short_q90_pct": short_threshold,
                "extreme_long_or_short": int(extreme),
            })

    mature_dates, expected_counts = mature_report_origins(panel)
    features: dict[str, dict] = {}
    for day in mature_dates:
        flags = flags_by_date.get(day, [])
        expected = expected_counts[day]
        if len(flags) != expected or len(flags) < MIN_MARKETS_PER_REPORT:
            raise SampleAlignmentFailure(
                f"mature market count mismatch on {day}: feature={len(flags)} expected={expected}"
            )
        extreme_count = sum(flags)
        features[day] = {
            "mature_market_count": len(flags),
            "extreme_market_count": extreme_count,
            "breadth_fraction": extreme_count / len(flags),
        }
    mature_counts_for_summary = [v["mature_market_count"] for v in features.values()]
    breadth_values = [v["breadth_fraction"] for v in features.values()]
    market_summary = {
        "unique_contract_markets": len(by_market),
        "mature_report_dates": len(features),
        "first_report_date": min(features) if features else None,
        "last_report_date": max(features) if features else None,
        "median_mature_markets": int(np.median(mature_counts_for_summary)) if features else None,
        "minimum_mature_markets": min(mature_counts_for_summary) if features else None,
        "maximum_mature_markets": max(mature_counts_for_summary) if features else None,
        "feature_min": min(breadth_values) if features else None,
        "feature_max": max(breadth_values) if features else None,
    }
    return features, market_rows, market_summary


def build_samples(
    features: dict[str, dict],
    vix: list[tuple[str, float]],
) -> tuple[list[dict], list[dict], list[dict]]:
    vix_dates = [date.fromisoformat(day) for day, _ in vix]
    closes = [float(close) for _, close in vix]
    squared_returns: list[float | None] = [None]
    for index in range(1, len(closes)):
        value = math.log(closes[index] / closes[index - 1])
        squared_returns.append(value * value)

    samples: list[dict] = []
    feature_rows: list[dict] = []
    excluded: list[dict] = []
    previous_target_dates: set[date] = set()
    for report_day in sorted(features):
        feature = features[report_day]
        feature_rows.append({
            "report_date": report_day,
            "mature_market_count": feature["mature_market_count"],
            "extreme_market_count": feature["extreme_market_count"],
            "breadth_fraction": feature["breadth_fraction"],
        })
        report_date = date.fromisoformat(report_day)
        available_after = report_date + timedelta(days=AVAILABILITY_LAG_DAYS)
        cutoff_index = bisect.bisect_right(vix_dates, available_after) - 1
        if cutoff_index < max(HAR_WINDOWS) - 1:
            excluded.append({"report_date": report_day, "reason": "INSUFFICIENT_22_SESSION_HAR_HISTORY"})
            continue
        target_indices = list(range(cutoff_index + 1, cutoff_index + 1 + FORECAST_HORIZON))
        if len(target_indices) != FORECAST_HORIZON or target_indices[-1] >= len(vix_dates):
            excluded.append({"report_date": report_day, "reason": "INCOMPLETE_FIVE_SESSION_TARGET"})
            continue
        target_dates = [vix_dates[index] for index in target_indices]
        target_set = set(target_dates)
        if target_set & previous_target_dates:
            excluded.append({"report_date": report_day, "reason": "OVERLAPPING_TARGET_WINDOW"})
            continue
        baseline_indices = list(range(cutoff_index - max(HAR_WINDOWS) + 1, cutoff_index + 1))
        if any(squared_returns[index] is None for index in baseline_indices + target_indices):
            excluded.append({"report_date": report_day, "reason": "MISSING_VIX_RETURN"})
            continue

        rv1 = float(squared_returns[cutoff_index])
        rv5 = float(np.mean([squared_returns[index] for index in baseline_indices[-5:]]))
        rv22 = float(np.mean([squared_returns[index] for index in baseline_indices]))
        target_rv5 = float(np.mean([squared_returns[index] for index in target_indices]))
        breadth = float(feature["breadth_fraction"])
        sample = {
            "report_date": report_day,
            "assumed_available_after": available_after.isoformat(),
            "baseline_cutoff_date": vix_dates[cutoff_index].isoformat(),
            "target_start_date": target_dates[0].isoformat(),
            "target_end_date": target_dates[-1].isoformat(),
            "target_dates": [day.isoformat() for day in target_dates],
            "mature_market_count": int(feature["mature_market_count"]),
            "extreme_market_count": int(feature["extreme_market_count"]),
            "breadth_fraction": breadth,
            "rv1": rv1,
            "rv5": rv5,
            "rv22": rv22,
            "target_rv5": target_rv5,
            "x_baseline": [log_positive(rv1), log_positive(rv5), log_positive(rv22)],
            "x_augmented": [log_positive(rv1), log_positive(rv5), log_positive(rv22), breadth],
            "y": log_positive(target_rv5),
        }
        samples.append(sample)
        previous_target_dates = target_set

    samples.sort(key=lambda row: row["report_date"])
    for left, right in zip(samples, samples[1:]):
        if set(left["target_dates"]) & set(right["target_dates"]):
            raise ValueError("retained five-session VIX target windows overlap")
    return samples, feature_rows, excluded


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
    return {"means": means, "scales": scales, "beta": beta, "rank": int(rank)}


def predict(model: dict, rows: list[dict], feature_key: str) -> np.ndarray:
    x = np.asarray([row[feature_key] for row in rows], dtype=float)
    z = (x - model["means"]) / model["scales"]
    return np.column_stack([np.ones(len(z)), z]) @ model["beta"]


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
    split_map = {id(row): "train" for row in train}
    split_map.update({id(row): "validation" for row in validation})
    split_map.update({id(row): "test" for row in test})

    for split_name, rows in (
        ("train", train),
        ("validation", validation),
        ("test", test),
    ):
        actual = np.asarray([row["y"] for row in rows], dtype=float)
        baseline_prediction = predict(baseline_model, rows, "x_baseline")
        augmented_prediction = predict(augmented_model, rows, "x_augmented")
        base_metrics = metric_summary(actual, baseline_prediction)
        aug_metrics = metric_summary(actual, augmented_prediction)
        metrics[split_name] = {
            "baseline": base_metrics,
            "augmented": aug_metrics,
            "rmse_improvement_fraction": float(
                (base_metrics["rmse"] - aug_metrics["rmse"]) / base_metrics["rmse"]
            ),
        }
        for row, base_pred, aug_pred in zip(rows, baseline_prediction, augmented_prediction):
            predictions[id(row)] = (float(base_pred), float(aug_pred))

    test_actual = np.asarray([row["y"] for row in test], dtype=float)
    test_baseline = predict(baseline_model, test, "x_baseline")
    test_augmented = predict(augmented_model, test, "x_augmented")
    paired_improvement = (
        (test_actual - test_baseline) ** 2 - (test_actual - test_augmented) ** 2
    )
    ci_low, ci_mean, ci_high = block_bootstrap_ci(paired_improvement.tolist())
    breadth_beta = float(augmented_model["beta"][-1])

    criteria = {
        "validation_rmse_improvement_at_least_1_percent":
            metrics["validation"]["rmse_improvement_fraction"] >= 0.01,
        "test_rmse_improvement_at_least_1_percent":
            metrics["test"]["rmse_improvement_fraction"] >= 0.01,
        "test_paired_loss_bootstrap_ci_lower_strictly_positive": ci_low > 0.0,
        "standardized_breadth_coefficient_positive": breadth_beta > 0.0,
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
        "mechanism": (
            "The weekly cross-market breadth of unusually high CFTC TFF top-four gross "
            "long or short concentration predicts next-five-session VIX log-return realized "
            "variance beyond a HAR-RV(1,5,22) baseline."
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
                "first_report_date": rows[0]["report_date"],
                "last_report_date": rows[-1]["report_date"],
                "first_target_date": rows[0]["target_start_date"],
                "last_target_date": rows[-1]["target_end_date"],
            }
            for name, rows in (("train", train), ("validation", validation), ("test", test))
        },
        "metrics": metrics,
        "coefficients": {
            "baseline_standardized": baseline_model["beta"].tolist(),
            "augmented_standardized": augmented_model["beta"].tolist(),
            "standardized_breadth_coefficient": breadth_beta,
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
        "model_specification": {
            "target": "log mean squared daily VIX close-to-close log return over next five sessions",
            "baseline": "OLS HAR-RV(1,5,22): log lag-1, lag-5 mean and lag-22 mean squared VIX log returns",
            "augmented": "baseline plus cross-market concentration-breadth fraction",
            "feature": (
                "fraction of mature contract markets where current top-four gross long "
                "or short concentration exceeds its own prior-156-valid-report 90th percentile"
            ),
            "quantile_method": "NumPy linear interpolation; current report excluded from threshold window",
            "availability_lag_calendar_days": AVAILABILITY_LAG_DAYS,
            "forecast_horizon_sessions": FORECAST_HORIZON,
            "chronological_split": "60% train / 20% validation / 20% test, one weekly observation purged at each boundary",
            "estimation": "OLS; predictor means and population standard deviations fitted on train only; no validation/test refit",
        },
        "limitations": [
            "CFTC historical data are a current public snapshot, not an immutable first-release-vintage archive.",
            "CFTC does not publish an exhaustive historical release-date list; the eight-calendar-day lag is conservative but inferred.",
            "Known CFTC reporting interruptions and documented corrected report dates are excluded, but public notices may not enumerate every historical delay or correction.",
            "Cboe VIX daily history has no immutable revision log and its CSV does not encode an exact historical close timestamp/time zone.",
            "The VIX target is realized variance of changes in the VIX index (a volatility-of-volatility proxy), not S&P 500 realized variance or a trading return.",
            "Top-four concentration ratios are aggregate shares; they do not identify traders, common funds, coordinated activity or causal influence.",
            "The literature screen found adjacent COT/position-volatility, VIX risk-flow and concentration/microstructure research; novelty is the specific cross-market breadth increment over HAR-RV, not a claim that the broader mechanism is new.",
            "The result is forecast-only and provisional; it is not causal evidence, executable PnL, an execution-cost-adjusted trading edge or permission for live use.",
        ],
    }

    forecast_rows = []
    for row in samples:
        if id(row) not in split_map:
            continue
        base_pred, aug_pred = predictions[id(row)]
        forecast_rows.append({
            "hypothesis_id": HYPOTHESIS_ID,
            "split": split_map[id(row)],
            "report_date": row["report_date"],
            "assumed_available_after": row["assumed_available_after"],
            "baseline_cutoff_date": row["baseline_cutoff_date"],
            "target_start_date": row["target_start_date"],
            "target_end_date": row["target_end_date"],
            "mature_market_count": row["mature_market_count"],
            "extreme_market_count": row["extreme_market_count"],
            "breadth_fraction": row["breadth_fraction"],
            "rv1": row["rv1"],
            "rv5": row["rv5"],
            "rv22": row["rv22"],
            "target_rv5": row["target_rv5"],
            "target_log_rv5": row["y"],
            "baseline_prediction": base_pred,
            "augmented_prediction": aug_pred,
            "baseline_squared_error": (row["y"] - base_pred) ** 2,
            "augmented_squared_error": (row["y"] - aug_pred) ** 2,
        })
    return result, forecast_rows


def build_vix_panel(vix: list[tuple[str, float]]) -> list[dict]:
    out = [{"date": vix[0][0], "close": vix[0][1], "log_return": None, "squared_log_return": None}]
    for previous, current in zip(vix, vix[1:]):
        value = math.log(current[1] / previous[1])
        out.append({
            "date": current[0],
            "close": current[1],
            "log_return": value,
            "squared_log_return": value * value,
        })
    return out


def write_csv(path: Path, rows: list[dict], fieldnames: list[str] | None = None) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if fieldnames is None:
        fieldnames = list(rows[0]) if rows else []
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames, extrasaction="ignore")
        if fieldnames:
            writer.writeheader()
            writer.writerows(rows)


def run(
    output_dir: Path,
    run_id: str,
    source_sha: str,
) -> tuple[dict, list, list, list, list, list]:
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
        "alignment_status": "NOT_CHECKED",
        "errors": [],
        "sources": {},
        "limitations": [],
    }
    source_info: dict = {}
    market_rows: list[dict] = []
    feature_rows: list[dict] = []
    vix_panel: list[dict] = []
    forecast_rows: list[dict] = []
    excluded: list[dict] = []
    try:
        panel, vix, source_info, mature_dates, mature_counts = load_sources()
        features, market_rows, feature_summary = build_breadth_features(panel)
        if len(features) != EXPECTED_MATURE_REPORT_DATES:
            raise SourceAcceptanceFailure("constructed breadth feature does not match the preflight date count")
        samples, feature_rows, excluded = build_samples(features, vix)
        vix_panel = build_vix_panel(vix)
        overlap_exclusions = sum(row["reason"] == "OVERLAPPING_TARGET_WINDOW" for row in excluded)
        incomplete_forward_windows = sum(row["reason"] == "INCOMPLETE_FIVE_SESSION_TARGET" for row in excluded)
        if (
            len(samples) != EXPECTED_MODEL_SAMPLES
            or overlap_exclusions != EXPECTED_OVERLAP_EXCLUSIONS
            or incomplete_forward_windows != EXPECTED_INCOMPLETE_FORWARD_WINDOWS
            or len(samples) + overlap_exclusions != EXPECTED_COMPLETE_ORIGINS
        ):
            raise SampleAlignmentFailure(
                "non-overlapping model sample failed the frozen alignment reconciliation: "
                f"eligible={len(samples)}, overlaps={overlap_exclusions}, "
                f"incomplete={incomplete_forward_windows}, "
                f"complete_pre_overlap={len(samples) + overlap_exclusions}"
            )
        if len(samples) < MIN_TRAIN_ROWS + MIN_VALIDATION_ROWS + MIN_TEST_ROWS:
            raise SampleAlignmentFailure("eligible forecast sample is below the frozen minimum")
        source_info["constructed_feature_panel"] = feature_summary
        source_info["constructed_sample"] = {
            "complete_post_lag_origins_before_overlap_filter": EXPECTED_COMPLETE_ORIGINS,
            "overlap_exclusions": overlap_exclusions,
            "eligible_forecasts": len(samples),
            "incomplete_forward_windows": incomplete_forward_windows,
            "excluded_forecasts": len(excluded),
            "target_windows_non_overlapping": True,
            "first_report_date": samples[0]["report_date"],
            "last_report_date": samples[-1]["report_date"],
            "first_target_date": samples[0]["target_start_date"],
            "last_target_date": samples[-1]["target_end_date"],
        }
        result, forecast_rows = run_backtest(
            samples, source_info, run_id, source_sha, retrieved_at
        )
        result["alignment_status"] = "ACCEPTED"
        return result, market_rows, feature_rows, vix_panel, forecast_rows, excluded
    except SampleAlignmentFailure as exc:
        result.update({
            "execution_status": "COMPLETED",
            "source_acceptance": source_info.get("source_acceptance", "NOT_ACCEPTED"),
            "backtest_status": "NOT_RUN",
            "alignment_status": "NOT_ACCEPTED",
            "alignment_rejection_reasons": [str(exc)],
            "sources": source_info,
        })
        return result, market_rows, feature_rows, vix_panel, forecast_rows, excluded
    except SourceAcceptanceFailure as exc:
        result.update({
            "execution_status": "COMPLETED",
            "source_acceptance": "NOT_ACCEPTED",
            "backtest_status": "NOT_RUN",
            "alignment_status": "NOT_CHECKED",
            "source_rejection_reasons": [str(exc)],
        })
        return result, market_rows, feature_rows, vix_panel, forecast_rows, excluded
    except Exception as exc:
        result.update({
            "execution_status": "ERROR",
            "source_acceptance": "NOT_ACCEPTED",
            "backtest_status": "NOT_RUN",
            "alignment_status": "ERROR",
            "errors": [{"type": type(exc).__name__, "message": str(exc)}],
        })
        return result, market_rows, feature_rows, vix_panel, forecast_rows, excluded


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output-dir", required=True)
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--source-sha", required=True)
    args = parser.parse_args()
    output_dir = Path(args.output_dir)
    result, market_rows, feature_rows, vix_panel, forecast_rows, excluded = run(
        output_dir, args.run_id, args.source_sha
    )
    (output_dir / "result.json").write_text(
        json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    write_csv(output_dir / "market_feature_panel.csv", market_rows)
    write_csv(output_dir / "feature_panel.csv", feature_rows)
    write_csv(output_dir / "vix_panel.csv", vix_panel)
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
