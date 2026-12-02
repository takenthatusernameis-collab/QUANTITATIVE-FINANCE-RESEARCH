#!/usr/bin/env python3
"""Provisional forecast test: SOFR volume anomaly -> future EFFR-SOFR basis variance."""
from __future__ import annotations

import argparse
import hashlib
import json
import math
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

try:
    from research.nyfed_sofr_volume_basis_source_preflight import (
        CANDIDATE_ID, EFFR_URL, END_DATE, SOFR_URL, START_DATE,
        build_url, construct_forecast_origins, fetch_bytes, fetch_json, parse_rate_rows,
    )
except ModuleNotFoundError:
    from nyfed_sofr_volume_basis_source_preflight import (
        CANDIDATE_ID, EFFR_URL, END_DATE, SOFR_URL, START_DATE,
        build_url, construct_forecast_origins, fetch_bytes, fetch_json, parse_rate_rows,
    )

HYPOTHESIS_ID = "QFR-2026-12-02-NYFED-SOFR-VOLUME-ANOMALY-EFFR-SOFR-BASIS-RV-01"
SOURCE_MANIFEST_PATH = "reports/generated/nyfed-sofr-volume-basis-source-preflight/46906956934/preflight.json"
BOOTSTRAP_REPS = 2000
BOOTSTRAP_BLOCK_LENGTH = 5
BOOTSTRAP_SEED = 20261202
MIN_TRAIN = 180
MIN_VALIDATION = 60
MIN_TEST = 60
MIN_RMSE_IMPROVEMENT = 0.01


def validate_source_manifest(manifest: dict, sofr_sha256: str, effr_sha256: str) -> dict:
    if manifest.get("candidate_id") != CANDIDATE_ID:
        raise ValueError("source manifest candidate ID mismatch")
    if manifest.get("source_acceptance") != "PROVISIONAL_ACCEPTED":
        raise ValueError("source manifest is not PROVISIONAL_ACCEPTED")
    if manifest.get("execution_status") != "COMPLETED":
        raise ValueError("source manifest execution is not COMPLETED")
    expected_sofr = manifest.get("sources", {}).get("sofr", {}).get("sha256")
    expected_effr = manifest.get("sources", {}).get("effr", {}).get("sha256")
    if not expected_sofr or not expected_effr:
        raise ValueError("source manifest lacks raw response hashes")
    if sofr_sha256 != expected_sofr:
        raise ValueError("SOFR raw response SHA-256 differs from accepted source preflight")
    if effr_sha256 != expected_effr:
        raise ValueError("EFFR raw response SHA-256 differs from accepted source preflight")
    return {"sofr_sha256": sofr_sha256, "effr_sha256": effr_sha256, "matched": True}


def feature_matrix(origins: list[dict]) -> tuple[np.ndarray, np.ndarray]:
    base = []
    augmented = []
    target = []
    for row in origins:
        rv1 = float(row["baseline_rv1_bps2"])
        rv5 = float(row["baseline_rv5_bps2"])
        rv22 = float(row["baseline_rv22_bps2"])
        anomaly = float(row["volume_anomaly_abs_log"])
        future_rv = float(row["future_basis_rv5_bps2"])
        values = [rv1, rv5, rv22, anomaly, future_rv]
        if not all(math.isfinite(value) for value in values):
            raise ValueError("non-finite model input")
        if min(rv1, rv5, rv22, anomaly, future_rv) < 0:
            raise ValueError("negative variance or volume-anomaly input")
        x1 = math.log1p(rv1)
        x5 = math.log1p(rv5 / 5.0)
        x22 = math.log1p(rv22 / 22.0)
        base.append([x1, x5, x22])
        augmented.append([x1, x5, x22, anomaly])
        target.append(math.log1p(future_rv))
    return np.asarray(base, dtype=float), np.column_stack((np.asarray(augmented, dtype=float), np.asarray(target, dtype=float)))


def chronological_split(n: int) -> dict:
    if n < MIN_TRAIN + MIN_VALIDATION + MIN_TEST + 2:
        raise ValueError(f"insufficient origins for fixed split and purges: {n}")
    train_end = math.floor(0.60 * n)
    validation_end = math.floor(0.80 * n)
    train = np.arange(0, train_end, dtype=int)
    validation = np.arange(train_end + 1, validation_end, dtype=int)
    test = np.arange(validation_end + 1, n, dtype=int)
    purged = [train_end, validation_end]
    if len(train) < MIN_TRAIN or len(validation) < MIN_VALIDATION or len(test) < MIN_TEST:
        raise ValueError("chronological split does not meet minimum sample counts")
    return {
        "train": train,
        "validation": validation,
        "test": test,
        "purged_indices": purged,
        "train_boundary": train_end,
        "validation_boundary": validation_end,
    }


def _target_interval_set(origins: list[dict], indices: np.ndarray) -> set[tuple[str, str]]:
    intervals = set()
    for idx in indices:
        dates = origins[int(idx)]["target_dates"]
        intervals.update((dates[j - 1], dates[j]) for j in range(1, len(dates)))
    return intervals


def validate_split_nonoverlap(origins: list[dict], split: dict) -> dict:
    train = _target_interval_set(origins, split["train"])
    validation = _target_interval_set(origins, split["validation"])
    test = _target_interval_set(origins, split["test"])
    overlaps = {
        "train_validation": len(train & validation),
        "train_test": len(train & test),
        "validation_test": len(validation & test),
    }
    if any(overlaps.values()):
        raise ValueError(f"target-return intervals overlap across partitions: {overlaps}")
    return overlaps


def fit_ols(train_x: np.ndarray, train_y: np.ndarray, eval_x: dict[str, np.ndarray]) -> dict:
    if train_x.ndim != 2 or train_y.ndim != 1 or len(train_x) != len(train_y):
        raise ValueError("invalid OLS training shapes")
    means = train_x.mean(axis=0)
    scales = train_x.std(axis=0, ddof=0)
    scales = np.where(scales < 1e-12, 1.0, scales)
    train_z = (train_x - means) / scales
    design = np.column_stack((np.ones(len(train_z)), train_z))
    beta, _, rank, singular = np.linalg.lstsq(design, train_y, rcond=None)
    if rank != design.shape[1]:
        raise ValueError("OLS design matrix is rank deficient")
    predictions = {}
    for name, x in eval_x.items():
        z = (x - means) / scales
        predictions[name] = np.column_stack((np.ones(len(z)), z)) @ beta
    return {
        "means": means,
        "scales": scales,
        "coefficients": beta,
        "rank": int(rank),
        "singular_values": singular,
        "predictions": predictions,
    }


def regression_metrics(actual: np.ndarray, predicted: np.ndarray) -> dict:
    error = actual - predicted
    return {
        "n": int(len(actual)),
        "rmse": float(np.sqrt(np.mean(error ** 2))),
        "mae": float(np.mean(np.abs(error))),
        "mse": float(np.mean(error ** 2)),
    }


def circular_block_bootstrap_ci(loss_improvement: np.ndarray, reps: int = BOOTSTRAP_REPS,
                                block_length: int = BOOTSTRAP_BLOCK_LENGTH,
                                seed: int = BOOTSTRAP_SEED) -> dict:
    values = np.asarray(loss_improvement, dtype=float)
    if values.ndim != 1 or len(values) < block_length or not np.isfinite(values).all():
        raise ValueError("invalid bootstrap loss-improvement vector")
    rng = np.random.default_rng(seed)
    n = len(values)
    draws = np.empty(reps, dtype=float)
    for rep in range(reps):
        sample_indices = []
        while len(sample_indices) < n:
            start = int(rng.integers(0, n))
            sample_indices.extend((start + j) % n for j in range(block_length))
        sample = values[np.asarray(sample_indices[:n], dtype=int)]
        draws[rep] = float(sample.mean())
    lower, median, upper = np.quantile(draws, [0.025, 0.5, 0.975])
    return {
        "replications": reps,
        "block_length_origins": block_length,
        "seed": seed,
        "mean_mse_improvement": float(values.mean()),
        "ci_95_lower": float(lower),
        "ci_95_median": float(median),
        "ci_95_upper": float(upper),
        "positive_draw_fraction": float(np.mean(draws > 0)),
    }


def evaluate_origins(origins: list[dict], source_hashes_match: bool = True) -> dict:
    if not source_hashes_match:
        raise ValueError("source hashes have not been accepted")
    if not origins:
        raise ValueError("no eligible forecast origins")
    base_x, augmented_plus_y = feature_matrix(origins)
    augmented_x = augmented_plus_y[:, :-1]
    y = augmented_plus_y[:, -1]
    split = chronological_split(len(origins))
    overlap = validate_split_nonoverlap(origins, split)
    tr, va, te = split["train"], split["validation"], split["test"]
    base_fit = fit_ols(
        base_x[tr], y[tr],
        {"train": base_x[tr], "validation": base_x[va], "test": base_x[te]},
    )
    augmented_fit = fit_ols(
        augmented_x[tr], y[tr],
        {"train": augmented_x[tr], "validation": augmented_x[va], "test": augmented_x[te]},
    )
    metrics = {}
    for partition, indices in (("train", tr), ("validation", va), ("test", te)):
        metrics[partition] = {
            "baseline": regression_metrics(y[indices], base_fit["predictions"][partition]),
            "augmented": regression_metrics(y[indices], augmented_fit["predictions"][partition]),
        }
        baseline_rmse = metrics[partition]["baseline"]["rmse"]
        augmented_rmse = metrics[partition]["augmented"]["rmse"]
        metrics[partition]["rmse_improvement"] = (
            (baseline_rmse - augmented_rmse) / baseline_rmse if baseline_rmse > 0 else None
        )
    test_base_error = y[te] - base_fit["predictions"]["test"]
    test_aug_error = y[te] - augmented_fit["predictions"]["test"]
    bootstrap = circular_block_bootstrap_ci(test_base_error ** 2 - test_aug_error ** 2)
    volume_coefficient = float(augmented_fit["coefficients"][-1])
    criteria = {
        "minimum_train_sample": len(tr) >= MIN_TRAIN,
        "minimum_validation_sample": len(va) >= MIN_VALIDATION,
        "minimum_test_sample": len(te) >= MIN_TEST,
        "positive_training_volume_coefficient": volume_coefficient > 0,
        "validation_rmse_improvement_at_least_1pct": metrics["validation"]["rmse_improvement"] >= MIN_RMSE_IMPROVEMENT,
        "test_rmse_improvement_at_least_1pct": metrics["test"]["rmse_improvement"] >= MIN_RMSE_IMPROVEMENT,
        "bootstrap_lower_95pct_mse_improvement_positive": bootstrap["ci_95_lower"] > 0,
        "target_intervals_nonoverlapping_across_partitions": all(value == 0 for value in overlap.values()),
        "all_target_dates_strictly_future": all(
            row["target_first_effective_date"] > row["feature_available_date"] for row in origins
        ),
        "all_targets_have_six_consecutive_paired_dates": all(len(row["target_dates"]) == 6 for row in origins),
    }
    all_pass = all(criteria.values())
    if all_pass:
        disposition = "PROVISIONAL_FORECAST_PROMOTION"
    elif metrics["test"]["rmse_improvement"] <= -0.01 and volume_coefficient <= 0:
        disposition = "NO_GO"
    else:
        disposition = "INCONCLUSIVE"
    date_ranges = {}
    for name, indices in (("train", tr), ("validation", va), ("test", te)):
        first, last = origins[int(indices[0])], origins[int(indices[-1])]
        date_ranges[name] = {
            "n": int(len(indices)),
            "first_feature_date": first["feature_date"],
            "last_feature_date": last["feature_date"],
            "first_target_date": first["target_first_effective_date"],
            "last_target_date": last["target_last_effective_date"],
        }
    return {
        "empirical_disposition": disposition,
        "source_evidence_tier": "PROVISIONAL",
        "sample": {
            "total_nonoverlapping_origins": len(origins),
            "train": int(len(tr)),
            "validation": int(len(va)),
            "test": int(len(te)),
            "purged_origin_indices": split["purged_indices"],
            "date_ranges": date_ranges,
            "target_interval_overlap_counts": overlap,
        },
        "metrics": metrics,
        "augmented_model": {
            "training_standardized_coefficients": [float(x) for x in augmented_fit["coefficients"]],
            "training_means": [float(x) for x in augmented_fit["means"]],
            "training_scales": [float(x) for x in augmented_fit["scales"]],
            "volume_anomaly_standardized_coefficient": volume_coefficient,
            "rank": augmented_fit["rank"],
        },
        "baseline_model": {
            "training_standardized_coefficients": [float(x) for x in base_fit["coefficients"]],
            "training_means": [float(x) for x in base_fit["means"]],
            "training_scales": [float(x) for x in base_fit["scales"]],
            "rank": base_fit["rank"],
        },
        "bootstrap": bootstrap,
        "promotion_criteria": criteria,
        "promotion_criteria_all_pass": all_pass,
        "limitations": [
            "The historical SOFR volume summary statistic is a current-vintage snapshot and may be revised on a lagged quarterly basis.",
            "The historical data therefore do not establish true point-in-time feature availability; this is a retrospective provisional forecast experiment.",
            "A positive result is not a causal claim, trading edge, PnL result, live strategy or deployment approval.",
            "The candidate is related to the prior OFR collateral-wedge / SOFR tail-dispersion study; results are not independent discoveries.",
        ],
    }


def synthetic_origins(n: int = 406) -> list[dict]:
    from datetime import date, timedelta
    dates = []
    current = date(2020, 1, 1)
    while len(dates) < n * 5 + 150:
        if current.weekday() < 5:
            dates.append(current)
        current += timedelta(days=1)
    origins = []
    for i in range(n):
        feature = dates[130 + i * 5]
        available = dates[132 + i * 5]
        target = dates[133 + i * 5:139 + i * 5]
        if len(target) != 6:
            break
        anomaly = 0.05 + (i % 11) * 0.02
        rv1 = 0.5 + (i % 7) * 0.1
        rv5 = 2.5 + (i % 13) * 0.2
        rv22 = 11.0 + (i % 17) * 0.3
        future = max(0.0, 1.0 + 2.0 * anomaly + 0.1 * (i % 5))
        origins.append({
            "feature_date": feature.isoformat(),
            "publication_date": dates[131 + i * 5].isoformat(),
            "feature_available_date": available.isoformat(),
            "target_first_effective_date": target[0].isoformat(),
            "target_last_effective_date": target[-1].isoformat(),
            "target_dates": [day.isoformat() for day in target],
            "volume_anomaly_abs_log": anomaly,
            "baseline_rv1_bps2": rv1,
            "baseline_rv5_bps2": rv5,
            "baseline_rv22_bps2": rv22,
            "future_basis_rv5_bps2": future,
        })
    return origins


def synthetic_implementation_check() -> dict:
    origins = synthetic_origins()
    result = evaluate_origins(origins)
    expected = {"train": 243, "validation": 80, "test": 81}
    actual = {name: result["sample"][name] for name in expected}
    if actual != expected:
        raise AssertionError(f"synthetic split counts differ: {actual}")
    if result["sample"]["target_interval_overlap_counts"] != {
        "train_validation": 0, "train_test": 0, "validation_test": 0
    }:
        raise AssertionError("synthetic target intervals overlap across partitions")
    if result["bootstrap"]["replications"] != BOOTSTRAP_REPS:
        raise AssertionError("synthetic bootstrap replication count differs")
    if not all(math.isfinite(value) for value in (
        result["metrics"]["test"]["baseline"]["rmse"],
        result["metrics"]["test"]["augmented"]["rmse"],
        result["bootstrap"]["ci_95_lower"],
        result["bootstrap"]["ci_95_upper"],
    )):
        raise AssertionError("synthetic pipeline produced non-finite output")
    return {
        "implementation_status": "ACCEPTED",
        "synthetic_origins": len(origins),
        "split_counts": actual,
        "target_interval_overlap_counts": result["sample"]["target_interval_overlap_counts"],
        "bootstrap": result["bootstrap"],
    }


def run_empirical(source_sha: str, run_id: str, source_comment_id: str,
                  source_control_pr: str, source_actor: str,
                  source_manifest_path: str, output_path: str, raw_dir_path: str) -> dict:
    started = datetime.now(timezone.utc)
    source_manifest = json.loads(Path(source_manifest_path).read_text(encoding="utf-8"))
    raw_dir = Path(raw_dir_path)
    raw_dir.mkdir(parents=True, exist_ok=True)

    def capture(url: str) -> dict:
        response = fetch_bytes(url)
        name = "sofr.json" if "/sofr/" in url else "effr.json"
        (raw_dir / name).write_bytes(response["body"])
        return response

    sofr_payload, sofr_meta, sofr_body = fetch_json(build_url(SOFR_URL, START_DATE, END_DATE), capture)
    effr_payload, effr_meta, effr_body = fetch_json(build_url(EFFR_URL, START_DATE, END_DATE), capture)
    matched_hashes = validate_source_manifest(source_manifest, sofr_meta["sha256"], effr_meta["sha256"])
    sofr, sofr_summary = parse_rate_rows(sofr_payload, "SOFR", need_volume=True)
    effr, effr_summary = parse_rate_rows(effr_payload, "EFFR", need_volume=False)
    origins, alignment = construct_forecast_origins(sofr, effr)
    expected_origins = source_manifest.get("alignment", {}).get("nonoverlapping_origins")
    if len(origins) != expected_origins:
        raise ValueError(f"forecast-origin count differs from accepted source manifest: {len(origins)} vs {expected_origins}")
    if alignment.get("calendar_review", {}).get("sofr_only_dates"):
        raise ValueError("SOFR-only dates appeared after source acceptance")
    if not alignment.get("calendar_review", {}).get("no_gap_over_four_calendar_days"):
        raise ValueError("unexplained calendar gap appeared after source acceptance")
    evaluation = evaluate_origins(origins, source_hashes_match=True)
    finished = datetime.now(timezone.utc)
    return {
        "hypothesis_id": HYPOTHESIS_ID,
        "execution_status": "COMPLETED",
        "implementation_acceptance": "PASSED",
        "empirical_disposition": evaluation["empirical_disposition"],
        "source_evidence_tier": "PROVISIONAL",
        "source_sha": source_sha,
        "run_id": str(run_id),
        "source_comment_id": str(source_comment_id),
        "source_control_pr": str(source_control_pr),
        "source_actor": source_actor,
        "started_at_utc": started.isoformat().replace("+00:00", "Z"),
        "finished_at_utc": finished.isoformat().replace("+00:00", "Z"),
        "source_preflight_manifest": SOURCE_MANIFEST_PATH,
        "source_hash_validation": matched_hashes,
        "source_snapshot": {
            "sofr": {**sofr_meta, **sofr_summary},
            "effr": {**effr_meta, **effr_summary},
            "raw_body_retention": "30-day Actions artifact; raw bodies are not committed to Git",
        },
        "alignment": alignment,
        "evaluation": evaluation,
        "raw_body_sha256": {
            "sofr": hashlib.sha256(sofr_body).hexdigest(),
            "effr": hashlib.sha256(effr_body).hexdigest(),
        },
        "frozen_specification": {
            "feature": "absolute log SOFR volume deviation from median of previous 26 same-weekday SOFR observations",
            "target": "log1p(sum of five squared daily changes in SOFR-EFFR basis, basis points, over six future consecutive paired effective dates)",
            "baseline": "OLS HAR-RV(1,5,22) on log1p trailing realized variance",
            "augmented": "baseline plus one volume-anomaly feature",
            "split": "chronological 60/20/20 with one-origin purge between partitions",
            "bootstrap": {"replications": BOOTSTRAP_REPS, "block_length": BOOTSTRAP_BLOCK_LENGTH, "seed": BOOTSTRAP_SEED},
        },
        "limitations": evaluation["limitations"],
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--source-sha", required=True)
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--source-comment-id", required=True)
    parser.add_argument("--source-control-pr", required=True)
    parser.add_argument("--source-actor", required=True)
    parser.add_argument("--source-manifest", default=SOURCE_MANIFEST_PATH)
    parser.add_argument("--output", required=True)
    parser.add_argument("--raw-dir", required=True)
    parser.add_argument("--synthetic-check", action="store_true")
    args = parser.parse_args()
    output = Path(args.output)
    try:
        if args.synthetic_check:
            result = synthetic_implementation_check()
        else:
            result = run_empirical(
                args.source_sha, args.run_id, args.source_comment_id,
                args.source_control_pr, args.source_actor,
                args.source_manifest, args.output, args.raw_dir,
            )
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        print(json.dumps(result, indent=2, sort_keys=True))
        return 0
    except Exception as exc:
        error = {
            "hypothesis_id": HYPOTHESIS_ID,
            "execution_status": "ERROR",
            "empirical_disposition": "NOT_RUN",
            "source_sha": args.source_sha,
            "run_id": str(args.run_id),
            "error_type": type(exc).__name__,
            "error": str(exc),
            "finished_at_utc": datetime.now(timezone.utc).isoformat().replace("+00:00", "Z"),
        }
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(json.dumps(error, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        print(json.dumps(error, indent=2, sort_keys=True))
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
