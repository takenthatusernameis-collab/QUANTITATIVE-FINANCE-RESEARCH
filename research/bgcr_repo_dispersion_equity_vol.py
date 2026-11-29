#!/usr/bin/env python3
"""Frozen BGCR percentile-dispersion forecast test for broad equity volatility."""
from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import math
import random
import re
import urllib.request
import zipfile
from datetime import date, datetime, timezone
from pathlib import Path

HYPOTHESIS_ID = "QFR-2026-11-29-BGCR-DISPERSION-EQUITY-VOL-01"
BGCR_URL = "https://markets.newyorkfed.org/api/rates/secured/bgcr/search.json?startDate=2018-04-02&endDate=2026-11-29&type=rate"
FRENCH_URL = "https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/ftp/F-F_Research_Data_Factors_daily_CSV.zip"
START_DATE = date(2018, 4, 2)
FRENCH_MAX_AGE_DAYS = 120
BGCR_MAX_AGE_DAYS = 10
MIN_BGCR_ROWS = 1500
MIN_FRENCH_ROWS = 5000
MIN_ELIGIBLE_SAMPLES = 1500
MIN_TRAIN_ROWS = 800
MIN_VALIDATION_ROWS = 350
MIN_TEST_ROWS = 300
MIN_COVERAGE = 0.95
BOOTSTRAP_REPS = 2000
BOOTSTRAP_BLOCK = 20
BOOTSTRAP_SEED = 20261129
VALIDATION_START = date(2023, 1, 3)
VALIDATION_END = date(2024, 12, 31)
TEST_START = date(2025, 1, 2)
TEST_END = date(2026, 9, 30)


def fetch_bytes(url: str, timeout: int = 60) -> bytes:
    request = urllib.request.Request(
        url,
        headers={
            "User-Agent": "QFR-Research/1.0 (reproducible public-data research)",
            "Accept": "application/json,application/zip,*/*",
        },
    )
    with urllib.request.urlopen(request, timeout=timeout) as response:
        if response.status != 200:
            raise RuntimeError(f"HTTP {response.status} for {url}")
        return response.read()


def _number(value) -> float | None:
    if value is None:
        return None
    token = str(value).strip()
    if not token or token.upper() in {"NA", "N/A", "NULL", ".", "-99", "-99.99"}:
        return None
    try:
        result = float(token)
    except (TypeError, ValueError):
        return None
    return result if math.isfinite(result) else None


def _parse_date(value: str) -> date:
    return date.fromisoformat(str(value).strip()[:10])


def parse_bgcr(raw: bytes) -> tuple[dict[date, dict], dict]:
    payload = json.loads(raw)
    rows = payload.get("refRates")
    if not isinstance(rows, list) or not rows:
        raise ValueError(f"NY Fed response missing non-empty refRates list; keys={sorted(payload)}")
    output: dict[date, dict] = {}
    duplicates = 0
    revision_flags = 0
    missing_percentiles = 0
    bgcr_rows = 0
    for row in rows:
        if str(row.get("type", "")).upper() != "BGCR":
            continue
        bgcr_rows += 1
        day = _parse_date(row["effectiveDate"])
        if day in output:
            duplicates += 1
            continue
        revision = str(row.get("revisionIndicator") or "").strip()
        if revision:
            revision_flags += 1
            continue
        rate = _number(row.get("percentRate"))
        p1 = _number(row.get("percentPercentile1"))
        p99 = _number(row.get("percentPercentile99"))
        volume = _number(row.get("volumeInBillions"))
        if rate is None or p1 is None or p99 is None or p99 < p1:
            missing_percentiles += 1
            continue
        output[day] = {
            "rate": rate,
            "p1": p1,
            "p99": p99,
            "volume": volume,
            "revision_indicator": revision,
        }
    if duplicates:
        raise ValueError(f"duplicate BGCR effective dates: {duplicates}")
    stats = {
        "returned_bgcr_rows": bgcr_rows,
        "valid_rows": len(output),
        "revision_flags_excluded": revision_flags,
        "missing_or_invalid_percentile_rows": missing_percentiles,
        "valid_fraction": len(output) / bgcr_rows if bgcr_rows else 0.0,
        "first_date": min(output).isoformat() if output else None,
        "last_date": max(output).isoformat() if output else None,
        "volume_observations": sum(row["volume"] is not None for row in output.values()),
    }
    return output, stats


def parse_french_daily(raw: bytes) -> tuple[dict[date, float], dict]:
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        members = [
            name for name in archive.namelist()
            if "F-F_Research_Data_Factors_daily" in name and name.lower().endswith(".csv")
        ]
        if not members:
            raise ValueError(f"daily factor CSV not found in archive: {archive.namelist()}")
        text = archive.read(members[0]).decode("utf-8-sig", errors="replace")

    output: dict[date, float] = {}
    header_found = False
    mkt_index = rf_index = None
    for line in text.splitlines():
        if not line.strip():
            if output:
                break
            continue
        parts = [part.strip() for part in line.split(",")]
        if not header_found and "Mkt-RF" in parts and "RF" in parts:
            mkt_index = parts.index("Mkt-RF")
            rf_index = parts.index("RF")
            header_found = True
            continue
        if not header_found or not re.fullmatch(r"\d{8}", parts[0] if parts else ""):
            continue
        try:
            day = date(int(parts[0][:4]), int(parts[0][4:6]), int(parts[0][6:8]))
            mkt_rf = _number(parts[mkt_index])
            risk_free = _number(parts[rf_index])
        except (ValueError, IndexError, TypeError):
            continue
        if mkt_rf is None or risk_free is None:
            continue
        if day in output:
            raise ValueError(f"duplicate French daily factor date: {day}")
        output[day] = (mkt_rf + risk_free) / 100.0
    if not header_found or len(output) < MIN_FRENCH_ROWS:
        raise ValueError(f"invalid or short French daily factor table: header={header_found} rows={len(output)}")
    stats = {
        "rows": len(output),
        "first_date": min(output).isoformat(),
        "last_date": max(output).isoformat(),
        "market_return_definition": "Mkt-RF + RF, percent converted to decimal",
    }
    return output, stats


def _mean(values: list[float]) -> float:
    return sum(values) / len(values)


def _log_positive(value: float) -> float:
    if value <= 0 or not math.isfinite(value):
        raise ValueError(f"expected finite positive value, got {value}")
    return math.log(value)


def build_samples(
    bgcr: dict[date, dict],
    market_returns: dict[date, float],
) -> tuple[list[dict], list[date]]:
    market_dates = sorted(market_returns)
    bgcr_dates = sorted(bgcr)
    samples = []
    bgcr_cursor = 0
    for index in range(62, len(market_dates) - 5):
        signal_date = market_dates[index]
        if signal_date < START_DATE:
            continue
        while bgcr_cursor < len(bgcr_dates) and bgcr_dates[bgcr_cursor] < signal_date:
            bgcr_cursor += 1
        recent_dates = bgcr_dates[max(0, bgcr_cursor - 5):bgcr_cursor]
        if len(recent_dates) != 5:
            continue
        if (signal_date - recent_dates[-1]).days > 7:
            continue
        recent = [bgcr[day] for day in recent_dates]
        rates = [row["rate"] for row in recent]
        spreads_bps = [(row["p99"] - row["p1"]) * 100.0 for row in recent]
        if any(value < 0 for value in spreads_bps):
            continue

        past5 = market_dates[index - 4:index + 1]
        past21 = market_dates[index - 20:index + 1]
        past63 = market_dates[index - 62:index + 1]
        future5 = market_dates[index + 1:index + 6]
        rv5 = sum(market_returns[day] ** 2 for day in past5)
        rv21 = sum(market_returns[day] ** 2 for day in past21)
        rv63 = sum(market_returns[day] ** 2 for day in past63)
        forward_rv5 = sum(market_returns[day] ** 2 for day in future5)
        mean_spread_bps = _mean(spreads_bps)
        x_base = [
            _log_positive(rv5),
            _log_positive(rv21),
            _log_positive(rv63),
            _mean(rates),
        ]
        x_augmented = x_base + [math.log1p(mean_spread_bps)]
        samples.append({
            "date": signal_date.isoformat(),
            "index": index,
            "target_end_index": index + 5,
            "last_bgcr_effective_date": recent_dates[-1].isoformat(),
            "mean_tail_spread_bps": mean_spread_bps,
            "x_base": x_base,
            "x_augmented": x_augmented,
            "y": _log_positive(forward_rv5),
        })
    return samples, market_dates


def split_samples(samples: list[dict], market_dates: list[date]) -> dict[str, list[dict]]:
    date_to_index = {day: index for index, day in enumerate(market_dates)}
    validation_start_index = next(
        (i for i, day in enumerate(market_dates) if day >= VALIDATION_START),
        len(market_dates),
    )
    test_start_index = next(
        (i for i, day in enumerate(market_dates) if day >= TEST_START),
        len(market_dates),
    )
    train = [
        row for row in samples
        if _parse_date(row["date"]) < VALIDATION_START
        and row["target_end_index"] < validation_start_index
    ]
    validation = [
        row for row in samples
        if VALIDATION_START <= _parse_date(row["date"]) <= VALIDATION_END
        and row["target_end_index"] < test_start_index
    ]
    test = [
        row for row in samples
        if TEST_START <= _parse_date(row["date"]) <= TEST_END
        and row["target_end_index"] < len(market_dates)
    ]
    for name, rows in (("train", train), ("validation", validation), ("test", test)):
        rows.sort(key=lambda row: row["index"])
    return {"train": train, "validation": validation, "test": test}


def _solve(matrix: list[list[float]], vector: list[float]) -> list[float]:
    n = len(vector)
    augmented = [matrix[i][:] + [vector[i]] for i in range(n)]
    for column in range(n):
        pivot = max(range(column, n), key=lambda row: abs(augmented[row][column]))
        if abs(augmented[pivot][column]) < 1e-12:
            raise ValueError("singular OLS normal matrix")
        augmented[column], augmented[pivot] = augmented[pivot], augmented[column]
        scale = augmented[column][column]
        augmented[column] = [value / scale for value in augmented[column]]
        for row in range(n):
            if row == column:
                continue
            factor = augmented[row][column]
            augmented[row] = [
                augmented[row][k] - factor * augmented[column][k]
                for k in range(n + 1)
            ]
    return [augmented[i][-1] for i in range(n)]


def fit_ols(rows: list[dict], feature_key: str) -> dict:
    if not rows:
        raise ValueError("empty OLS training sample")
    feature_count = len(rows[0][feature_key])
    columns = [[row[feature_key][j] for row in rows] for j in range(feature_count)]
    means = [_mean(column) for column in columns]
    scales = [
        math.sqrt(sum((value - means[j]) ** 2 for value in column) / len(column))
        for j, column in enumerate(columns)
    ]
    if any(scale < 1e-12 for scale in scales):
        raise ValueError("constant predictor in OLS")
    design = [
        [1.0] + [(row[feature_key][j] - means[j]) / scales[j] for j in range(feature_count)]
        for row in rows
    ]
    target = [row["y"] for row in rows]
    p = feature_count + 1
    xtx = [[sum(x[i] * x[j] for x in design) for j in range(p)] for i in range(p)]
    xty = [sum(x[i] * y for x, y in zip(design, target)) for i in range(p)]
    return {"beta": _solve(xtx, xty), "means": means, "scales": scales, "feature_key": feature_key}


def predict(model: dict, row: dict) -> float:
    feature_key = model["feature_key"]
    values = [1.0] + [
        (row[feature_key][j] - model["means"][j]) / model["scales"][j]
        for j in range(len(model["means"]))
    ]
    return sum(beta * value for beta, value in zip(model["beta"], values))


def rmse(actual: list[float], predicted: list[float]) -> float:
    return math.sqrt(_mean([(a - p) ** 2 for a, p in zip(actual, predicted)]))


def mae(actual: list[float], predicted: list[float]) -> float:
    return _mean([abs(a - p) for a, p in zip(actual, predicted)])


def block_bootstrap_ci(
    differences: list[float],
    reps: int = BOOTSTRAP_REPS,
    block: int = BOOTSTRAP_BLOCK,
    seed: int = BOOTSTRAP_SEED,
) -> tuple[float, float, float]:
    if len(differences) < block:
        raise ValueError("test sample is shorter than bootstrap block")
    rng = random.Random(seed)
    n = len(differences)
    estimates = []
    for _ in range(reps):
        sample = []
        while len(sample) < n:
            start = rng.randrange(0, n - block + 1)
            sample.extend(differences[start:start + block])
        estimates.append(_mean(sample[:n]))
    estimates.sort()
    return (
        _mean(differences),
        estimates[int(0.025 * reps)],
        estimates[min(reps - 1, int(0.975 * reps))],
    )


def run_analysis(
    bgcr: dict[date, dict],
    bgcr_stats: dict,
    market_returns: dict[date, float],
    market_stats: dict,
    bgcr_hash: str,
    french_hash: str,
    retrieved_at: datetime | None = None,
) -> dict:
    now = retrieved_at or datetime.now(timezone.utc)
    market_dates = sorted(market_returns)
    research_market_dates = [day for day in market_dates if day >= START_DATE]
    latest_bgcr = max(bgcr) if bgcr else None
    latest_market = max(market_dates) if market_dates else None
    bgcr_age = (now.date() - latest_bgcr).days if latest_bgcr else None
    market_age = (now.date() - latest_market).days if latest_market else None

    samples, market_dates = build_samples(bgcr, market_returns)
    splits = split_samples(samples, market_dates)
    counts = {name: len(rows) for name, rows in splits.items()}
    sample_dates = {
        name: {"first": rows[0]["date"], "last": rows[-1]["date"]} if rows else None
        for name, rows in splits.items()
    }
    eligible_fraction = len(samples) / max(1, len(research_market_dates) - 5)
    revision_fraction = (
        bgcr_stats["revision_flags_excluded"] / max(1, bgcr_stats["returned_bgcr_rows"])
    )

    checks = {
        "at_least_1500_valid_bgcr_percentile_observations": bgcr_stats["valid_rows"] >= MIN_BGCR_ROWS,
        "bgcr_valid_coverage_at_least_95_percent": bgcr_stats["valid_fraction"] >= MIN_COVERAGE,
        "no_duplicate_bgcr_effective_dates": True,
        "bgcr_revision_flag_fraction_at_most_5_percent": revision_fraction <= 0.05,
        "bgcr_history_starts_by_2018_04_05": bool(bgcr) and min(bgcr) <= date(2018, 4, 5),
        "bgcr_latest_observation_within_10_days": bgcr_age is not None and 0 <= bgcr_age <= BGCR_MAX_AGE_DAYS,
        "at_least_5000_daily_market_factor_observations": market_stats["rows"] >= MIN_FRENCH_ROWS,
        "market_history_within_120_days": market_age is not None and 0 <= market_age <= FRENCH_MAX_AGE_DAYS,
        "at_least_1500_eligible_forecast_observations": len(samples) >= MIN_ELIGIBLE_SAMPLES,
        "at_least_800_train_rows": counts["train"] >= MIN_TRAIN_ROWS,
        "at_least_350_validation_rows": counts["validation"] >= MIN_VALIDATION_ROWS,
        "at_least_300_test_rows": counts["test"] >= MIN_TEST_ROWS,
    }
    result = {
        "hypothesis_id": HYPOTHESIS_ID,
        "retrieved_at_utc": now.isoformat(timespec="seconds"),
        "execution_status": "COMPLETED",
        "source_acceptance": "ACCEPTED" if all(checks.values()) else "NOT_ACCEPTED",
        "backtest_status": "NOT_RUN",
        "disposition": "INCONCLUSIVE/INFEASIBLE",
        "sources": {
            "bgcr_url": BGCR_URL,
            "bgcr_sha256": bgcr_hash,
            "bgcr_bytes": None,
            "bgcr_stats": bgcr_stats,
            "market_factor_url": FRENCH_URL,
            "market_factor_sha256": french_hash,
            "market_factor_stats": market_stats,
        },
        "coverage": {
            "research_market_first_date": min(research_market_dates).isoformat() if research_market_dates else None,
            "research_market_last_date": latest_market.isoformat() if latest_market else None,
            "research_market_rows": len(research_market_dates),
            "latest_bgcr_age_days": bgcr_age,
            "latest_market_age_days": market_age,
            "eligible_samples": len(samples),
            "eligible_fraction": eligible_fraction,
            "revision_flag_fraction": revision_fraction,
        },
        "sample_counts": counts,
        "sample_dates": sample_dates,
        "acceptance_checks": checks,
        "errors": [],
    }
    if not all(checks.values()):
        result["errors"].append("One or more frozen source-acceptance gates failed; no model was fit.")
        return result

    train, validation, test = splits["train"], splits["validation"], splits["test"]
    baseline = fit_ols(train, "x_base")
    augmented = fit_ols(train, "x_augmented")
    metrics = {}
    test_differences = []
    for name, rows in splits.items():
        actual = [row["y"] for row in rows]
        base_predictions = [predict(baseline, row) for row in rows]
        augmented_predictions = [predict(augmented, row) for row in rows]
        base_rmse = rmse(actual, base_predictions)
        augmented_rmse = rmse(actual, augmented_predictions)
        train_mean = _mean([row["y"] for row in train])
        sst = sum((value - train_mean) ** 2 for value in actual)
        sse = sum((value - prediction) ** 2 for value, prediction in zip(actual, augmented_predictions))
        metrics[name] = {
            "baseline_rmse": base_rmse,
            "augmented_rmse": augmented_rmse,
            "rmse_improvement_fraction": 1.0 - augmented_rmse / base_rmse if base_rmse else 0.0,
            "baseline_mae": mae(actual, base_predictions),
            "augmented_mae": mae(actual, augmented_predictions),
            "augmented_oos_r2_vs_train_mean": 1.0 - sse / sst if sst else None,
        }
        if name == "test":
            test_differences = [
                (value - base_prediction) ** 2 - (value - augmented_prediction) ** 2
                for value, base_prediction, augmented_prediction
                in zip(actual, base_predictions, augmented_predictions)
            ]

    mean_reduction, ci_low, ci_high = block_bootstrap_ci(test_differences)
    spread_coefficient = augmented["beta"][-1]
    criteria = {
        "validation_rmse_improvement_at_least_1_percent": metrics["validation"]["rmse_improvement_fraction"] >= 0.01,
        "test_rmse_improvement_at_least_1_percent": metrics["test"]["rmse_improvement_fraction"] >= 0.01,
        "test_block_bootstrap_ci_lower_bound_gt_zero": ci_low > 0.0,
        "standardized_bgcr_spread_coefficient_positive": spread_coefficient > 0.0,
    }
    supported = all(criteria.values())
    result.update({
        "backtest_status": "COMPLETED",
        "disposition": (
            "SUPPORTED_FORECAST_SIGNAL — requires independent confirmation"
            if supported else "REJECTED — frozen forecasting specification"
        ),
        "metrics": metrics,
        "inference": {
            "mean_test_baseline_minus_augmented_squared_error": mean_reduction,
            "block_length_sessions": BOOTSTRAP_BLOCK,
            "replications": BOOTSTRAP_REPS,
            "seed": BOOTSTRAP_SEED,
            "ci95_low": ci_low,
            "ci95_high": ci_high,
            "standardized_bgcr_spread_coefficient": spread_coefficient,
        },
        "decision_criteria": criteria,
        "model": {
            "baseline_features": ["log_RV5", "log_RV21", "log_RV63", "BGCR_level_5"],
            "augmented_addition": "log1p(BGCR_tail_spread_bps_5)",
            "fit": "ordinary least squares with intercept; training-only standardization; fit once on train",
            "target": "log next-five-session sum of squared broad-market daily total returns",
        },
        "limitations": [
            "The BGCR percentile range may reflect transaction, collateral and counterparty composition as well as funding frictions.",
            "The NY Fed API exposes a revision indicator but not a complete historical first-release archive; no unflagged row is claimed to be a perfect point-in-time snapshot.",
            "The French daily market-factor history is reconstructed current-vintage data and may be revised.",
            "This is a forecast test, not a trading strategy, execution or profitability result.",
        ],
    })
    return result


def run(source_dir: Path) -> dict:
    now = datetime.now(timezone.utc)
    source_dir.mkdir(parents=True, exist_ok=True)
    bgcr_raw = fetch_bytes(BGCR_URL)
    french_raw = fetch_bytes(FRENCH_URL)
    (source_dir / "nyfed_bgcr_history.json").write_bytes(bgcr_raw)
    (source_dir / "french_daily_factors.zip").write_bytes(french_raw)
    bgcr_hash = hashlib.sha256(bgcr_raw).hexdigest()
    french_hash = hashlib.sha256(french_raw).hexdigest()
    bgcr, bgcr_stats = parse_bgcr(bgcr_raw)
    market_returns, market_stats = parse_french_daily(french_raw)
    result = run_analysis(
        bgcr, bgcr_stats, market_returns, market_stats,
        bgcr_hash, french_hash, retrieved_at=now,
    )
    result["sources"]["bgcr_bytes"] = len(bgcr_raw)
    result["sources"]["market_factor_bytes"] = len(french_raw)
    return result


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    parser.add_argument("--source-dir", required=True)
    args = parser.parse_args()
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    try:
        result = run(Path(args.source_dir))
    except Exception as exc:
        result = {
            "hypothesis_id": HYPOTHESIS_ID,
            "retrieved_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "execution_status": "ERROR",
            "source_acceptance": "NOT_ACCEPTED",
            "backtest_status": "NOT_RUN",
            "disposition": "INCONCLUSIVE/INFEASIBLE",
            "errors": [f"{type(exc).__name__}: {exc}"],
        }
    output.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    summary = [
        "# BGCR repo-rate dispersion and broad equity volatility",
        "",
        f"- hypothesis_id: {result.get('hypothesis_id')}",
        f"- execution_status: {result.get('execution_status')}",
        f"- source_acceptance: {result.get('source_acceptance')}",
        f"- backtest_status: {result.get('backtest_status')}",
        f"- disposition: {result.get('disposition')}",
        f"- sample_counts: {result.get('sample_counts')}",
        f"- metrics: {result.get('metrics')}",
        f"- errors: {result.get('errors')}",
        "",
    ]
    if __import__("os").environ.get("GITHUB_STEP_SUMMARY"):
        with open(__import__("os").environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as handle:
            handle.write("\n".join(summary))
    print("\n".join(summary), flush=True)
    return 0 if result.get("execution_status") == "COMPLETED" else 1


if __name__ == "__main__":
    raise SystemExit(main())
