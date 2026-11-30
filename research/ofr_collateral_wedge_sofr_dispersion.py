#!/usr/bin/env python3
"""Frozen OLS forecast test for OFR collateral-rate wedge -> future SOFR tail dispersion."""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

from research.ofr_repo_collateral_wedge_source_preflight import (
    OFR_META_URL,
    OFR_SERIES_URL,
    NYFED_SOFR_URL,
    START_DATE,
    build_url,
    fetch_json,
    metadata_summary,
    parse_ofr_pairs,
    parse_sofr_rows,
)

HYPOTHESIS_ID = "QFR-2026-11-30-OFR-COLLATERAL-WEDGE-SOFR-DISPERSION-01"
END_DATE = "2026-11-30"
PREFLIGHT_RUN_ID = "46327506183"
PREFLIGHT_SOURCE_COMMIT = "352512f03feb00423d95b5c160a2454c0f71aee1"
PREFLIGHT_MANIFEST_BLOB_SHA = "e6fbcc72b235be04cd8d6f99569ac975b93a247c"
PREFLIGHT_MANIFEST_PATH = (
    "reports/generated/ofr-repo-collateral-wedge-source-preflight/"
    "46327506183/preflight.json"
)

SOURCE_HASHES = {
    "agency_metadata": "c8a1204f21a5568dbd080f6252a8a08bd5a2d1c547a8ecf8d1c90761b8e62653",
    "agency_data": "5a072372fcb028fa5c7112d9d4fcb83e647350c05b9ffd80b702db4bb8afec98",
    "agency_disclosure_edits": "4f53cda18c2baa0c0354bb5f9a3ecbe5ed12ab4d8e11ba873c2f11161202b945",
    "treasury_metadata": "a2945ea8083684f3213104ea0eb0c464de72706dff392b732abd28dc96c16093",
    "treasury_data": "9cdaf21b79afead864f86d7bc80831ca9e518471ce3aea64b1e8ecba183938d3",
    "treasury_disclosure_edits": "4f53cda18c2baa0c0354bb5f9a3ecbe5ed12ab4d8e11ba873c2f11161202b945",
    "sofr_data": "003066fa686b760573b7e850ffe573dd0c22c89cd9b0786685308f20d3ae3084",
}

BOOTSTRAP_REPLICATIONS = 2000
BOOTSTRAP_BLOCK_LENGTH = 20
BOOTSTRAP_SEED = 20261130
MIN_TOTAL_ROWS = 1600
MIN_TRAIN_ROWS = 800
MIN_VALIDATION_ROWS = 250
MIN_TEST_ROWS = 250
PURGE_ROWS = 5


class SourceSnapshotMismatch(RuntimeError):
    """The live source bytes no longer match the accepted preflight snapshot."""


class InsufficientSample(RuntimeError):
    """The frozen sample or split requirements are not met."""


def git_blob_sha(content: bytes) -> str:
    header = b"blob " + str(len(content)).encode("ascii") + b"\0"
    return hashlib.sha1(header + content).hexdigest()


def verify_preflight_manifest(path: Path) -> dict:
    raw = path.read_bytes()
    actual_blob_sha = git_blob_sha(raw)
    if actual_blob_sha != PREFLIGHT_MANIFEST_BLOB_SHA:
        raise SourceSnapshotMismatch(
            f"preflight manifest Git blob SHA mismatch: {actual_blob_sha}"
        )
    manifest = json.loads(raw.decode("utf-8"))
    if manifest.get("execution_status") != "COMPLETED":
        raise SourceSnapshotMismatch("pinned source preflight did not complete")
    if manifest.get("source_acceptance") != "ACCEPTED":
        raise SourceSnapshotMismatch("pinned source preflight was not accepted")
    if manifest.get("run_id") != PREFLIGHT_RUN_ID:
        raise SourceSnapshotMismatch("pinned source preflight run ID mismatch")
    if manifest.get("source_commit_sha") != PREFLIGHT_SOURCE_COMMIT:
        raise SourceSnapshotMismatch("pinned source preflight commit mismatch")
    checks = manifest.get("acceptance_checks", {})
    if len(checks) != 14 or not all(checks.values()):
        raise SourceSnapshotMismatch("pinned preflight acceptance checks are incomplete or failed")
    aligned = manifest.get("coverage", {}).get("aligned_forecast_windows", {})
    if (
        aligned.get("complete_forecast_windows", 0) < 1200
        or aligned.get("target_starts_after_signal_availability") is not True
    ):
        raise SourceSnapshotMismatch("pinned preflight forward alignment evidence is insufficient")

    sources = manifest.get("sources", {})
    ofr = sources.get("ofr", {})
    metadata = ofr.get("metadata_artifacts", {})
    data = ofr.get("data_artifacts", {})
    edits = ofr.get("disclosure_edit_summaries", {})
    actual = {
        "agency_metadata": metadata.get("agency_gse", {}).get("sha256"),
        "agency_data": data.get("agency_gse", {}).get("sha256"),
        "agency_disclosure_edits": edits.get("agency_gse", {}).get("sha256"),
        "treasury_metadata": metadata.get("treasury", {}).get("sha256"),
        "treasury_data": data.get("treasury", {}).get("sha256"),
        "treasury_disclosure_edits": edits.get("treasury", {}).get("sha256"),
        "sofr_data": sources.get("nyfed", {}).get("data_artifact", {}).get("sha256"),
    }
    if actual != SOURCE_HASHES:
        raise SourceSnapshotMismatch("pinned source hashes inside preflight manifest differ from preregistration")
    return manifest


def _fetch_checked(url: str, expected_hash: str, label: str):
    payload, artifact = fetch_json(url)
    if artifact.get("sha256") != expected_hash:
        raise SourceSnapshotMismatch(
            f"{label} source SHA-256 mismatch: expected {expected_hash}, got {artifact.get('sha256')}"
        )
    return payload, artifact


def fetch_pinned_sources() -> dict:
    series = {
        "agency_gse": {
            "mnemonic": "REPO-TRIV1_AR_AG-P",
            "expected_terms": ("tri-party", "agency", "preliminary"),
            "metadata_hash": SOURCE_HASHES["agency_metadata"],
            "data_hash": SOURCE_HASHES["agency_data"],
            "edits_hash": SOURCE_HASHES["agency_disclosure_edits"],
        },
        "treasury": {
            "mnemonic": "REPO-TRIV1_AR_T-P",
            "expected_terms": ("tri-party", "treasury", "preliminary"),
            "metadata_hash": SOURCE_HASHES["treasury_metadata"],
            "data_hash": SOURCE_HASHES["treasury_data"],
            "edits_hash": SOURCE_HASHES["treasury_disclosure_edits"],
        },
    }
    parsed = {}
    artifacts = {}
    for key, spec in series.items():
        mnemonic = spec["mnemonic"]
        meta_url = build_url(OFR_META_URL, {"mnemonic": mnemonic})
        meta_payload, meta_artifact = _fetch_checked(
            meta_url, spec["metadata_hash"], f"{key} metadata"
        )
        meta_summary = metadata_summary(
            meta_payload, mnemonic, spec["expected_terms"]
        )

        data_url = build_url(OFR_SERIES_URL, {
            "mnemonic": mnemonic,
            "start_date": START_DATE,
            "end_date": END_DATE,
            "time_format": "date",
        })
        data_payload, data_artifact = _fetch_checked(
            data_url, spec["data_hash"], f"{key} preliminary series"
        )
        values, stats = parse_ofr_pairs(data_payload)
        if stats["rows"] != 2155 or stats["null_rows"] != 0:
            raise SourceSnapshotMismatch(
                f"{key} coverage differs from the accepted snapshot: {stats}"
            )

        edits_url = build_url(OFR_SERIES_URL, {
            "mnemonic": mnemonic,
            "label": "disclosure_edits",
            "start_date": START_DATE,
            "end_date": END_DATE,
            "time_format": "date",
        })
        edits_payload, edits_artifact = _fetch_checked(
            edits_url, spec["edits_hash"], f"{key} disclosure edits"
        )
        if edits_payload != []:
            raise SourceSnapshotMismatch(f"{key} disclosure-edit response is no longer empty")

        parsed[key] = values
        artifacts[key] = {
            "metadata": {**meta_artifact, "summary": meta_summary},
            "data": {**data_artifact, "statistics": stats},
            "disclosure_edits": edits_artifact,
        }

    sofr_url = build_url(NYFED_SOFR_URL, {
        "startDate": START_DATE,
        "endDate": END_DATE,
        "type": "rate",
    })
    sofr_payload, sofr_artifact = _fetch_checked(
        sofr_url, SOURCE_HASHES["sofr_data"], "NY Fed SOFR"
    )
    sofr, sofr_stats = parse_sofr_rows(sofr_payload)
    if (
        sofr_stats["rows"] != 2161
        or sofr_stats["percentile_missing_rows"] != 2
        or sofr_stats["percentile_missing_fraction"] > 0.01
    ):
        raise SourceSnapshotMismatch(
            f"SOFR coverage differs from the accepted snapshot: {sofr_stats}"
        )
    artifacts["sofr"] = {
        "data": {**sofr_artifact, "statistics": sofr_stats}
    }
    return {
        "agency": parsed["agency_gse"],
        "treasury": parsed["treasury"],
        "sofr": sofr,
        "artifacts": artifacts,
    }


def build_source_panel_rows(agency: dict, treasury: dict, sofr: dict) -> list[dict]:
    all_dates = sorted(set(agency) | set(treasury) | set(sofr))
    rows = []
    for day in all_dates:
        s = sofr.get(day, {})
        rows.append({
            "effective_date": day.isoformat(),
            "agency_gse_preliminary_rate_pp": agency.get(day),
            "treasury_preliminary_rate_pp": treasury.get(day),
            "sofr_percentile_1_pp": s.get("p1"),
            "sofr_percentile_99_pp": s.get("p99"),
            "sofr_rate_pp": s.get("rate"),
            "sofr_tail_dispersion_pp": s.get("tail_dispersion"),
            "sofr_revision_indicator": s.get("revision_indicator"),
        })
    return rows


def build_forecast_rows_with_exclusions(agency: dict, treasury: dict, sofr: dict) -> tuple[list[dict], list[dict]]:
    """Build fully observed forecasts and preserve every excluded repo date with a reason."""
    calendar = sorted(sofr)
    index_by_date = {day: index for index, day in enumerate(calendar)}
    rows = []
    exclusions = []
    for repo_day in sorted(set(agency) | set(treasury)):
        agency_rate = agency.get(repo_day)
        treasury_rate = treasury.get(repo_day)
        if agency_rate is None or treasury_rate is None:
            exclusions.append({"repo_observation_date": repo_day.isoformat(), "reason": "missing_repo_rate"})
            continue
        if repo_day not in index_by_date:
            exclusions.append({"repo_observation_date": repo_day.isoformat(), "reason": "repo_date_not_in_sofr_calendar"})
            continue
        repo_index = index_by_date[repo_day]
        available_index = repo_index + 2
        history_end = available_index - 1
        if history_end < 21:
            exclusions.append({"repo_observation_date": repo_day.isoformat(), "reason": "insufficient_22_observation_baseline_history"})
            continue
        if available_index + 5 >= len(calendar):
            exclusions.append({"repo_observation_date": repo_day.isoformat(), "reason": "insufficient_five_day_forward_target_horizon"})
            continue

        history_dates = calendar[history_end - 21:history_end + 1]
        target_dates = calendar[available_index + 1:available_index + 6]
        if len(history_dates) != 22 or len(target_dates) != 5:
            exclusions.append({"repo_observation_date": repo_day.isoformat(), "reason": "incomplete_calendar_window"})
            continue
        history = [sofr[day]["tail_dispersion"] for day in history_dates]
        target = [sofr[day]["tail_dispersion"] for day in target_dates]
        if any(value is None or not math.isfinite(float(value)) for value in history):
            exclusions.append({"repo_observation_date": repo_day.isoformat(), "reason": "missing_baseline_sofr_percentile"})
            continue
        if any(value is None or not math.isfinite(float(value)) for value in target):
            exclusions.append({"repo_observation_date": repo_day.isoformat(), "reason": "missing_future_sofr_percentile_target"})
            continue

        available_date = calendar[available_index]
        if history_dates[-1] >= available_date or target_dates[0] <= available_date:
            raise AssertionError("look-ahead detected in baseline or target alignment")

        rows.append({
            "repo_observation_date": repo_day.isoformat(),
            "feature_available_date": available_date.isoformat(),
            "baseline_latest_effective_date": history_dates[-1].isoformat(),
            "target_first_effective_date": target_dates[0].isoformat(),
            "target_last_effective_date": target_dates[-1].isoformat(),
            "collateral_rate_wedge_pp": float(agency_rate - treasury_rate),
            "sofr_lag1_dispersion_pp": float(history[-1]),
            "sofr_trailing5_mean_dispersion_pp": float(np.mean(history[-5:])),
            "sofr_trailing22_mean_dispersion_pp": float(np.mean(history)),
            "future_mean_sofr_tail_dispersion_pp": float(np.mean(target)),
        })
    if any(
        rows[i]["feature_available_date"] >= rows[i + 1]["feature_available_date"]
        for i in range(len(rows) - 1)
    ):
        raise ValueError("forecast rows are not strictly chronological")
    return rows, exclusions


def build_forecast_rows(agency: dict, treasury: dict, sofr: dict) -> list[dict]:
    return build_forecast_rows_with_exclusions(agency, treasury, sofr)[0]


def split_indices(n: int) -> dict[str, list[int]]:
    boundary_1 = math.floor(0.60 * n)
    boundary_2 = math.floor(0.80 * n)
    splits = {
        "train": list(range(0, boundary_1 - PURGE_ROWS)),
        "validation": list(range(boundary_1, boundary_2 - PURGE_ROWS)),
        "test": list(range(boundary_2, n)),
    }
    if any(not values for values in splits.values()):
        raise InsufficientSample("one or more chronological partitions are empty")
    return splits


def fit_ols(x: np.ndarray, y: np.ndarray) -> dict:
    matrix = np.asarray(x, dtype=np.float64)
    target = np.asarray(y, dtype=np.float64)
    if matrix.ndim != 2 or len(matrix) != len(target) or matrix.shape[1] == 0:
        raise ValueError("invalid OLS matrix dimensions")
    if not np.isfinite(matrix).all() or not np.isfinite(target).all():
        raise ValueError("non-finite model input")
    means = matrix.mean(axis=0)
    scales = matrix.std(axis=0, ddof=0)
    if np.any(scales <= 1e-12):
        raise ValueError("constant predictor in frozen OLS design")
    standardized = (matrix - means) / scales
    design = np.column_stack([np.ones(len(target)), standardized])
    coefficients, _, rank, singular_values = np.linalg.lstsq(design, target, rcond=None)
    if rank != design.shape[1]:
        raise ValueError("rank-deficient frozen OLS design")
    return {
        "means": means,
        "scales": scales,
        "coefficients": coefficients,
        "condition_number": float(singular_values[0] / singular_values[-1]),
    }


def predict_ols(model: dict, x: np.ndarray) -> np.ndarray:
    matrix = np.asarray(x, dtype=np.float64)
    standardized = (matrix - model["means"]) / model["scales"]
    design = np.column_stack([np.ones(len(matrix)), standardized])
    return design @ model["coefficients"]


def forecast_metrics(actual: np.ndarray, predicted: np.ndarray) -> dict:
    error = np.asarray(actual, dtype=np.float64) - np.asarray(predicted, dtype=np.float64)
    return {
        "rmse": float(np.sqrt(np.mean(error ** 2))),
        "mae": float(np.mean(np.abs(error))),
        "mse": float(np.mean(error ** 2)),
    }


def moving_block_bootstrap_ci(
    paired_squared_error_improvement: np.ndarray,
    replications: int = BOOTSTRAP_REPLICATIONS,
    block_length: int = BOOTSTRAP_BLOCK_LENGTH,
    seed: int = BOOTSTRAP_SEED,
) -> tuple[float, float]:
    values = np.asarray(paired_squared_error_improvement, dtype=np.float64)
    if values.ndim != 1 or len(values) < block_length or not np.isfinite(values).all():
        raise ValueError("invalid paired-loss series for moving-block bootstrap")
    rng = np.random.default_rng(seed)
    blocks_per_replication = math.ceil(len(values) / block_length)
    estimates = np.empty(replications, dtype=np.float64)
    for replication in range(replications):
        starts = rng.integers(0, len(values) - block_length + 1, size=blocks_per_replication)
        indices = np.concatenate([
            np.arange(start, start + block_length) for start in starts
        ])[:len(values)]
        estimates[replication] = float(values[indices].mean())
    lower, upper = np.quantile(estimates, [0.025, 0.975])
    return float(lower), float(upper)


def evaluate_support(
    validation_rmse_improvement: float,
    test_rmse_improvement: float,
    bootstrap_ci_lower: float,
    standardized_wedge_coefficient: float,
) -> dict:
    return {
        "validation_rmse_improvement_at_least_1pct": validation_rmse_improvement >= 0.01,
        "test_rmse_improvement_at_least_1pct": test_rmse_improvement >= 0.01,
        "test_paired_loss_bootstrap_lower_bound_positive": bootstrap_ci_lower > 0.0,
        "standardized_wedge_coefficient_positive": standardized_wedge_coefficient > 0.0,
    }


def _csv_value(value):
    if value is None:
        return ""
    if isinstance(value, float) and not math.isfinite(value):
        return ""
    return value


def write_csv(path: Path, fieldnames: list[str], rows: list[dict]) -> None:
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        for row in rows:
            writer.writerow({key: _csv_value(row.get(key)) for key in fieldnames})


def run_frozen_models(rows: list[dict]) -> tuple[dict, list[dict]]:
    if len(rows) < MIN_TOTAL_ROWS:
        raise InsufficientSample(f"only {len(rows)} eligible rows; minimum is {MIN_TOTAL_ROWS}")
    splits = split_indices(len(rows))
    if (
        len(splits["train"]) < MIN_TRAIN_ROWS
        or len(splits["validation"]) < MIN_VALIDATION_ROWS
        or len(splits["test"]) < MIN_TEST_ROWS
    ):
        raise InsufficientSample(
            f"purged split too small: { {key: len(value) for key, value in splits.items()} }"
        )
    base_columns = [
        "sofr_lag1_dispersion_pp",
        "sofr_trailing5_mean_dispersion_pp",
        "sofr_trailing22_mean_dispersion_pp",
    ]
    augmented_columns = base_columns + ["collateral_rate_wedge_pp"]
    y = np.asarray([row["future_mean_sofr_tail_dispersion_pp"] for row in rows], dtype=np.float64)
    x_base = np.asarray([[row[key] for key in base_columns] for row in rows], dtype=np.float64)
    x_aug = np.asarray([[row[key] for key in augmented_columns] for row in rows], dtype=np.float64)

    train = np.asarray(splits["train"], dtype=int)
    validation = np.asarray(splits["validation"], dtype=int)
    test = np.asarray(splits["test"], dtype=int)
    base_model = fit_ols(x_base[train], y[train])
    augmented_model = fit_ols(x_aug[train], y[train])

    predictions = {
        "baseline_validation": predict_ols(base_model, x_base[validation]),
        "augmented_validation": predict_ols(augmented_model, x_aug[validation]),
        "baseline_test": predict_ols(base_model, x_base[test]),
        "augmented_test": predict_ols(augmented_model, x_aug[test]),
    }
    validation_actual = y[validation]
    test_actual = y[test]
    validation_base_metrics = forecast_metrics(validation_actual, predictions["baseline_validation"])
    validation_aug_metrics = forecast_metrics(validation_actual, predictions["augmented_validation"])
    test_base_metrics = forecast_metrics(test_actual, predictions["baseline_test"])
    test_aug_metrics = forecast_metrics(test_actual, predictions["augmented_test"])
    validation_improvement = (
        validation_base_metrics["rmse"] - validation_aug_metrics["rmse"]
    ) / validation_base_metrics["rmse"]
    test_improvement = (
        test_base_metrics["rmse"] - test_aug_metrics["rmse"]
    ) / test_base_metrics["rmse"]

    base_loss = (test_actual - predictions["baseline_test"]) ** 2
    augmented_loss = (test_actual - predictions["augmented_test"]) ** 2
    loss_ci = moving_block_bootstrap_ci(base_loss - augmented_loss)
    wedge_coefficient = float(augmented_model["coefficients"][-1])
    checks = evaluate_support(
        validation_improvement,
        test_improvement,
        loss_ci[0],
        wedge_coefficient,
    )
    disposition = "SUPPORTED_FORECASTING_EVIDENCE" if all(checks.values()) else "REJECTED"

    labels = {}
    for name, indices in splits.items():
        for index in indices:
            labels[index] = name
    prediction_lookup = {}
    for indices, key_base, key_aug in (
        (validation, "baseline_validation", "augmented_validation"),
        (test, "baseline_test", "augmented_test"),
    ):
        for position, index in enumerate(indices):
            prediction_lookup[int(index)] = (
                float(predictions[key_base][position]),
                float(predictions[key_aug][position]),
            )
    row_output = []
    for index, row in enumerate(rows):
        base_prediction, augmented_prediction = prediction_lookup.get(index, (None, None))
        item = {**row, "split": labels.get(index, "purged")}
        item["baseline_prediction_pp"] = base_prediction
        item["augmented_prediction_pp"] = augmented_prediction
        if base_prediction is None:
            item["baseline_squared_error"] = None
            item["augmented_squared_error"] = None
        else:
            actual = row["future_mean_sofr_tail_dispersion_pp"]
            item["baseline_squared_error"] = (actual - base_prediction) ** 2
            item["augmented_squared_error"] = (actual - augmented_prediction) ** 2
        row_output.append(item)

    first = rows[0]
    last = rows[-1]
    result = {
        "backtest_status": "COMPLETED",
        "disposition": disposition,
        "evidence_tier": "PROVISIONAL",
        "claim_boundary": "Forecasting association only; not causal, not a trading strategy and not evidence of profitability.",
        "sample": {
            "eligible_rows": len(rows),
            "train_rows": len(train),
            "validation_rows": len(validation),
            "test_rows": len(test),
            "purged_rows": len(rows) - len(train) - len(validation) - len(test),
            "first_feature_available_date": first["feature_available_date"],
            "last_feature_available_date": last["feature_available_date"],
            "first_target_effective_date": first["target_first_effective_date"],
            "last_target_effective_date": last["target_last_effective_date"],
        },
        "model": {
            "baseline_predictors": base_columns,
            "augmented_predictors": augmented_columns,
            "estimator": "ordinary least squares with intercept",
            "standardization": "training partition mean and population standard deviation only",
            "training_only_fit": True,
            "validation_or_test_refit": False,
            "baseline_coefficients": base_model["coefficients"].tolist(),
            "baseline_training_means": base_model["means"].tolist(),
            "baseline_training_scales": base_model["scales"].tolist(),
            "augmented_coefficients": augmented_model["coefficients"].tolist(),
            "augmented_training_means": augmented_model["means"].tolist(),
            "augmented_training_scales": augmented_model["scales"].tolist(),
            "baseline_condition_number": base_model["condition_number"],
            "augmented_condition_number": augmented_model["condition_number"],
            "standardized_wedge_coefficient": wedge_coefficient,
        },
        "metrics": {
            "validation": {
                "baseline": validation_base_metrics,
                "augmented": validation_aug_metrics,
                "rmse_improvement_fraction": float(validation_improvement),
            },
            "test": {
                "baseline": test_base_metrics,
                "augmented": test_aug_metrics,
                "rmse_improvement_fraction": float(test_improvement),
            },
        },
        "paired_test_loss_bootstrap": {
            "loss_definition": "baseline_squared_error - augmented_squared_error; positive favors augmented model",
            "confidence_interval_95_percentile": [loss_ci[0], loss_ci[1]],
            "replications": BOOTSTRAP_REPLICATIONS,
            "block_length_observations": BOOTSTRAP_BLOCK_LENGTH,
            "seed": BOOTSTRAP_SEED,
        },
        "support_checks": checks,
        "limitations": [
            "The pinned data are a current preliminary-series snapshot, not an archive of every historical first publication; retrospective preliminary revisions cannot be ruled out, so evidence remains PROVISIONAL.",
            "OFR tri-party collateral classes are agreed-upon classes and may not match the securities ultimately allocated under the as-good-or-better convention.",
            "OFR series are volume-weighted means and are not directly comparable to the NY Fed volume-weighted median or an identical transaction population.",
            "SOFR percentile spreads summarize a distribution and are not transaction-level microdata.",
            "Five-day forward targets overlap; five-observation purges protect split boundaries and a 20-observation moving-block bootstrap addresses serial dependence, but does not remove every possible dependence.",
            "The test is predictive only and makes no causal, PnL, trading-edge or live-use claim.",
        ],
    }
    return result, row_output


def run_experiment(
    preflight_path: Path,
    output_dir: Path,
    run_id: str,
    source_sha: str,
) -> dict:
    output_dir.mkdir(parents=True, exist_ok=True)
    base = {
        "hypothesis_id": HYPOTHESIS_ID,
        "run_id": str(run_id),
        "source_commit_sha": source_sha,
        "preflight_run_id": PREFLIGHT_RUN_ID,
        "preflight_manifest_path": PREFLIGHT_MANIFEST_PATH,
        "preflight_manifest_blob_sha": PREFLIGHT_MANIFEST_BLOB_SHA,
        "retrieved_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "execution_status": "ERROR",
        "source_acceptance": "NOT_ACCEPTED",
        "backtest_status": "NOT_RUN",
        "disposition": "INCONCLUSIVE/INFEASIBLE",
    }
    try:
        manifest = verify_preflight_manifest(preflight_path)
        source = fetch_pinned_sources()
        agency = source["agency"]
        treasury = source["treasury"]
        sofr = source["sofr"]
        panel_rows = build_source_panel_rows(agency, treasury, sofr)
        write_csv(
            output_dir / "source_panel.csv",
            [
                "effective_date",
                "agency_gse_preliminary_rate_pp",
                "treasury_preliminary_rate_pp",
                "sofr_percentile_1_pp",
                "sofr_percentile_99_pp",
                "sofr_rate_pp",
                "sofr_tail_dispersion_pp",
                "sofr_revision_indicator",
            ],
            panel_rows,
        )
        rows, exclusions = build_forecast_rows_with_exclusions(agency, treasury, sofr)
        write_csv(
            output_dir / "excluded_rows.csv",
            ["repo_observation_date", "reason"],
            exclusions,
        )
        if len(rows) < MIN_TOTAL_ROWS:
            raise InsufficientSample(
                f"only {len(rows)} eligible forecast rows after lag/target completeness; minimum is {MIN_TOTAL_ROWS}"
            )
        model_result, row_output = run_frozen_models(rows)
        write_csv(
            output_dir / "forecast_rows.csv",
            [
                "repo_observation_date",
                "feature_available_date",
                "baseline_latest_effective_date",
                "target_first_effective_date",
                "target_last_effective_date",
                "collateral_rate_wedge_pp",
                "sofr_lag1_dispersion_pp",
                "sofr_trailing5_mean_dispersion_pp",
                "sofr_trailing22_mean_dispersion_pp",
                "future_mean_sofr_tail_dispersion_pp",
                "split",
                "baseline_prediction_pp",
                "augmented_prediction_pp",
                "baseline_squared_error",
                "augmented_squared_error",
            ],
            row_output,
        )
        exclusion_counts = dict(Counter(item["reason"] for item in exclusions))
        result = {
            **base,
            "execution_status": "COMPLETED",
            "source_acceptance": "ACCEPTED",
            "backtest_status": model_result["backtest_status"],
            "disposition": model_result["disposition"],
            "evidence_tier": model_result["evidence_tier"],
            "preflight_retrieved_at_utc": manifest.get("retrieved_at_utc"),
            "source_artifacts": source["artifacts"],
            "source_coverage": {
                "agency_gse_rows": len(agency),
                "treasury_rows": len(treasury),
                "sofr_rows": len(sofr),
                "sofr_percentile_missing_rows": source["artifacts"]["sofr"]["data"]["statistics"]["percentile_missing_rows"],
                "source_panel_rows": len(panel_rows),
            },
            "alignment_exclusions": {
                "excluded_rows": len(exclusions),
                "reason_counts": exclusion_counts,
                "details_file": "excluded_rows.csv",
            },
            **model_result,
        }
    except SourceSnapshotMismatch as exc:
        result = {
            **base,
            "execution_status": "COMPLETED",
            "source_acceptance": "NOT_ACCEPTED",
            "source_errors": [str(exc)],
            "no_model_or_backtest_run": True,
        }
    except InsufficientSample as exc:
        result = {
            **base,
            "execution_status": "COMPLETED",
            "source_acceptance": "ACCEPTED",
            "backtest_status": "NOT_RUN",
            "disposition": "INCONCLUSIVE/INFEASIBLE",
            "sample_errors": [str(exc)],
            "no_model_or_backtest_run": True,
        }
    except Exception as exc:
        result = {
            **base,
            "execution_status": "ERROR",
            "source_acceptance": "NOT_ACCEPTED",
            "execution_errors": [f"{type(exc).__name__}: {exc}"],
            "no_model_or_backtest_run": True,
        }

    (output_dir / "result.json").write_text(
        json.dumps(result, indent=2, sort_keys=True, default=str) + "\n",
        encoding="utf-8",
    )
    return result


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--preflight-manifest", required=True)
    parser.add_argument("--output-dir", required=True)
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--source-sha", required=True)
    args = parser.parse_args()
    result = run_experiment(
        Path(args.preflight_manifest),
        Path(args.output_dir),
        args.run_id,
        args.source_sha,
    )
    print(json.dumps(result, indent=2, sort_keys=True, default=str))
    return 0 if result.get("execution_status") == "COMPLETED" else 1


if __name__ == "__main__":
    raise SystemExit(main())
