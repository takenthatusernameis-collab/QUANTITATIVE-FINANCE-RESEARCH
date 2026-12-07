#!/usr/bin/env python3
"""Offline MEXC downside-shock / forward-RV3 cross-sectional diagnostic."""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import hashlib
import json
import math
import random
import statistics
from pathlib import Path
from typing import Any

from mexc_strategy_universe import DEFAULT_DATA, load_panels

ROOT = Path(__file__).resolve().parents[1]
STUDY_DIR = ROOT / "research/experiments/20261208-downside-shock-forward-rv3"
PREREG_PATH = STUDY_DIR / "PREREGISTRATION.json"
EXPECTED_SYMBOLS = 256
EXPECTED_DAYS = 731
FIRST_SIGNAL_INDEX = 65
SIGNAL_STEP = 3
TARGET_HORIZON = 3
PRIOR_RV_WINDOW = 5
BOOTSTRAP_BLOCK_EVENTS = 5
BOOTSTRAP_REPLICATIONS = 2000
BOOTSTRAP_SEED = 20261209
DEVELOPMENT_FRACTION = 0.70
SECONDS_PER_DAY = 86400
RANK_TOLERANCE = 1e-10


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def utc_text(timestamp: int) -> str:
    return dt.datetime.fromtimestamp(timestamp, tz=dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def align_common_calendar(candles: dict[str, list[dict[str, Any]]], symbols: list[str]) -> tuple[list[int], dict[str, list[dict[str, Any]]]]:
    if len(symbols) != EXPECTED_SYMBOLS or len(set(symbols)) != EXPECTED_SYMBOLS:
        raise ValueError(f"expected exactly {EXPECTED_SYMBOLS} unique cohort symbols")
    if set(candles) != set(symbols) or any(not candles[symbol] for symbol in symbols):
        raise ValueError("candle membership differs from the frozen cohort or contains an empty series")
    common_start = max(candles[symbol][0]["time"] for symbol in symbols)
    common_end = min(candles[symbol][-1]["time"] for symbol in symbols)
    if common_start > common_end:
        raise ValueError("the cohort has no common candle window")
    calendar = list(range(common_start, common_end + SECONDS_PER_DAY, SECONDS_PER_DAY))
    aligned = {}
    for symbol in symbols:
        by_time = {row["time"]: row for row in candles[symbol]}
        missing = [timestamp for timestamp in calendar if timestamp not in by_time]
        if missing:
            raise ValueError(f"{symbol} has a missing timestamp in the common window: {utc_text(missing[0])}")
        rows = [by_time[timestamp] for timestamp in calendar]
        if [row["time"] for row in rows] != calendar:
            raise ValueError(f"{symbol} common daily calendar is not strictly aligned")
        aligned[symbol] = rows
    return calendar, aligned


def close_to_close_returns(bars: list[dict[str, Any]]) -> list[float | None]:
    if len(bars) < 2:
        raise ValueError("at least two bars are required to calculate daily returns")
    values: list[float | None] = [None]
    for index in range(1, len(bars)):
        prior_close, close = bars[index - 1]["close"], bars[index]["close"]
        if not all(math.isfinite(value) and value > 0 for value in (prior_close, close)):
            raise ValueError("invalid close in daily return calculation")
        value = math.log(close / prior_close)
        if not math.isfinite(value):
            raise ValueError("non-finite daily return")
        values.append(value)
    return values


def prior_rv5(returns: list[float | None], signal_index: int) -> float:
    if signal_index < PRIOR_RV_WINDOW:
        raise ValueError("insufficient prior five-day returns")
    window = returns[signal_index - PRIOR_RV_WINDOW + 1 : signal_index + 1]
    if len(window) != PRIOR_RV_WINDOW or any(value is None for value in window):
        raise ValueError("prior RV5 window contains an unavailable return")
    result = math.sqrt(math.fsum(float(value) ** 2 for value in window))
    if not math.isfinite(result):
        raise ValueError("prior RV5 is not finite")
    return result


def forward_rv3(returns: list[float | None], signal_index: int) -> float:
    if signal_index < 0 or signal_index + TARGET_HORIZON >= len(returns):
        raise ValueError("three forward daily returns are not available")
    window = returns[signal_index + 1 : signal_index + TARGET_HORIZON + 1]
    if len(window) != TARGET_HORIZON or any(value is None for value in window):
        raise ValueError("forward RV3 window contains an unavailable return")
    result = math.sqrt(math.fsum(float(value) ** 2 for value in window))
    if not math.isfinite(result):
        raise ValueError("forward RV3 is not finite")
    return result


def signal_indices(calendar_length: int) -> list[int]:
    if calendar_length <= FIRST_SIGNAL_INDEX + TARGET_HORIZON:
        return []
    return list(range(FIRST_SIGNAL_INDEX, calendar_length - TARGET_HORIZON, SIGNAL_STEP))


def zscore_population(values: list[float]) -> list[float]:
    if not values or not all(math.isfinite(value) for value in values):
        raise ValueError("z-score input must be non-empty and finite")
    mean = math.fsum(values) / len(values)
    variance = math.fsum((value - mean) ** 2 for value in values) / len(values)
    standard_deviation = math.sqrt(variance)
    if not math.isfinite(standard_deviation) or standard_deviation <= 0:
        raise ValueError("predictor has zero or invalid population variance")
    return [(value - mean) / standard_deviation for value in values]


def _least_squares_qr(columns: list[list[float]], response: list[float]) -> list[float]:
    """Modified Gram-Schmidt with re-orthogonalization; no third-party dependency."""
    if not columns or not response:
        raise ValueError("OLS design and response must be non-empty")
    n, parameter_count = len(response), len(columns)
    if any(len(column) != n for column in columns):
        raise ValueError("OLS design columns have inconsistent row counts")
    if not all(math.isfinite(value) for value in response):
        raise ValueError("OLS response contains non-finite values")
    q_columns: list[list[float]] = []
    r_matrix = [[0.0] * parameter_count for _ in range(parameter_count)]
    for column_index, column in enumerate(columns):
        if not all(math.isfinite(value) for value in column):
            raise ValueError("OLS design contains non-finite values")
        vector = list(column)
        original_norm = math.sqrt(math.fsum(value * value for value in vector))
        if original_norm == 0:
            raise ValueError("rank-deficient OLS design: zero column")
        for _ in range(2):
            for prior_index, q_vector in enumerate(q_columns):
                projection = math.fsum(q_vector[row] * vector[row] for row in range(n))
                r_matrix[prior_index][column_index] += projection
                vector = [vector[row] - projection * q_vector[row] for row in range(n)]
        norm = math.sqrt(math.fsum(value * value for value in vector))
        if not math.isfinite(norm) or norm <= RANK_TOLERANCE * max(1.0, original_norm):
            raise ValueError("rank-deficient OLS design: linearly dependent columns")
        r_matrix[column_index][column_index] = norm
        q_columns.append([value / norm for value in vector])
    qty = [math.fsum(q_columns[j][row] * response[row] for row in range(n)) for j in range(parameter_count)]
    coefficients = [0.0] * parameter_count
    for row in range(parameter_count - 1, -1, -1):
        diagonal = r_matrix[row][row]
        if abs(diagonal) <= RANK_TOLERANCE:
            raise ValueError("rank-deficient OLS design: singular triangular factor")
        remainder = math.fsum(r_matrix[row][column] * coefficients[column] for column in range(row + 1, parameter_count))
        coefficients[row] = (qty[row] - remainder) / diagonal
    if not all(math.isfinite(value) for value in coefficients):
        raise ValueError("OLS produced a non-finite coefficient")
    return coefficients


def fit_event_ols(downside: list[int], absolute_move: list[float], prior_volatility: list[float], forward_volatility: list[float]) -> dict[str, float]:
    if len({len(downside), len(absolute_move), len(prior_volatility), len(forward_volatility)}) != 1 or not downside:
        raise ValueError("OLS event vectors must have equal non-zero lengths")
    if any(value not in (0, 1) for value in downside):
        raise ValueError("downside indicator must contain only zero/one values")
    if len(set(downside)) != 2:
        raise ValueError("downside indicator has only one class")
    for sample, label in ((absolute_move, "absolute move"), (prior_volatility, "prior RV5"), (forward_volatility, "forward RV3")):
        if not all(math.isfinite(value) and value >= 0 for value in sample):
            raise ValueError(f"{label} contains an invalid value")
    z_absolute = zscore_population(absolute_move)
    z_prior = zscore_population(prior_volatility)
    response = [math.log1p(value) for value in forward_volatility]
    coefficients = _least_squares_qr([[1.0] * len(downside), [float(value) for value in downside], z_absolute, z_prior], response)
    return {"intercept": coefficients[0], "beta_down": coefficients[1], "beta_abs": coefficients[2], "beta_prior": coefficients[3]}


def side_statistics(values: list[float], downside: list[int]) -> dict[str, Any]:
    if len(values) != len(downside):
        raise ValueError("side comparison vectors have inconsistent lengths")
    down_values = [value for value, indicator in zip(values, downside) if indicator == 1]
    nonnegative_values = [value for value, indicator in zip(values, downside) if indicator == 0]

    def describe(sample: list[float]) -> dict[str, Any]:
        return {"count": len(sample), "mean": statistics.mean(sample) if sample else None, "median": statistics.median(sample) if sample else None}

    down, nonnegative = describe(down_values), describe(nonnegative_values)
    return {
        "downside": down,
        "nonnegative": nonnegative,
        "downside_minus_nonnegative_mean": down["mean"] - nonnegative["mean"] if down["mean"] is not None and nonnegative["mean"] is not None else None,
        "downside_minus_nonnegative_median": down["median"] - nonnegative["median"] if down["median"] is not None and nonnegative["median"] is not None else None,
    }


def absolute_move_quintiles(symbols: list[str], absolute_move: dict[str, float], forward_volatility: dict[str, float], downside: dict[str, int]) -> list[dict[str, Any]]:
    if len(symbols) != EXPECTED_SYMBOLS or len(set(symbols)) != EXPECTED_SYMBOLS or set(absolute_move) != set(symbols):
        raise ValueError("absolute-move quintiles require the exact frozen cohort")
    if set(forward_volatility) != set(symbols) or set(downside) != set(symbols):
        raise ValueError("quintile input membership differs from frozen cohort")
    ordered = sorted(symbols, key=lambda symbol: (absolute_move[symbol], symbol))
    groups = []
    for quintile in range(5):
        start, end = quintile * len(ordered) // 5, (quintile + 1) * len(ordered) // 5
        members = ordered[start:end]
        comparison = side_statistics([forward_volatility[s] for s in members], [downside[s] for s in members])
        groups.append({"quintile": quintile + 1, "symbols": len(members), "first_symbol": members[0], "last_symbol": members[-1], **comparison})
    if [row["symbols"] for row in groups] != [51, 51, 51, 51, 52]:
        raise ValueError("absolute-return quintile partition has unexpected sizes")
    return groups


def coefficient_summary(rows: list[dict[str, Any]]) -> dict[str, Any]:
    values = [float(row["beta_down"]) for row in rows if row.get("beta_down") is not None]
    if not values:
        return {"events": 0, "mean": None, "median": None, "population_stdev": None, "min": None, "max": None, "fraction_positive": None}
    return {
        "events": len(values), "mean": statistics.mean(values), "median": statistics.median(values),
        "population_stdev": statistics.pstdev(values), "min": min(values), "max": max(values),
        "fraction_positive": sum(value > 0 for value in values) / len(values),
    }


def percentile(values: list[float], probability: float) -> float:
    if not values:
        raise ValueError("cannot calculate a percentile from an empty sample")
    ordered = sorted(values)
    position = (len(ordered) - 1) * probability
    low, high = math.floor(position), math.ceil(position)
    if low == high:
        return ordered[low]
    return ordered[low] * (high - position) + ordered[high] * (position - low)


def circular_block_bootstrap(values: list[float], block_length: int = BOOTSTRAP_BLOCK_EVENTS, replications: int = BOOTSTRAP_REPLICATIONS, seed: int = BOOTSTRAP_SEED) -> dict[str, Any]:
    base = {"method": "circular moving-block bootstrap over chronological valid event beta_down values", "block_length_events": block_length, "replications": replications, "seed": seed, "role": "Descriptive uncertainty only; not a pass/fail threshold."}
    if not values:
        return {**base, "status": "NOT_ESTIMABLE_NO_VALID_EVENTS", "mean_beta_down_95_percentile_interval": None}
    if block_length <= 0 or replications <= 0:
        raise ValueError("bootstrap block length and replication count must be positive")
    rng, sampled_means = random.Random(seed), []
    for _ in range(replications):
        indices: list[int] = []
        while len(indices) < len(values):
            start = rng.randrange(len(values))
            take = min(block_length, len(values) - len(indices))
            indices.extend((start + offset) % len(values) for offset in range(take))
        sampled_means.append(statistics.mean(values[index] for index in indices))
    return {**base, "status": "COMPLETED_DESCRIPTIVE_ONLY", "mean_beta_down_95_percentile_interval": [percentile(sampled_means, 0.025), percentile(sampled_means, 0.975)]}


def pooled_comparison(event_rows: list[dict[str, Any]], quintile: int | None = None) -> dict[str, Any]:
    downs, nonnegative, mean_diffs, median_diffs = [], [], [], []
    for event in event_rows:
        if quintile is None:
            comparison = event["raw_side_comparison"]
            dvals, nvals = event["_forward_values"], event["_downside_values"]
        else:
            comparison = event["absolute_move_quintiles"][quintile - 1]
            dvals, nvals = event["_quintile_forward_values"][quintile], event["_quintile_downside_values"][quintile]
        downs.extend(value for value, side in zip(dvals, nvals) if side == 1)
        nonnegative.extend(value for value, side in zip(dvals, nvals) if side == 0)
        if comparison["downside_minus_nonnegative_mean"] is not None:
            mean_diffs.append(comparison["downside_minus_nonnegative_mean"])
        if comparison["downside_minus_nonnegative_median"] is not None:
            median_diffs.append(comparison["downside_minus_nonnegative_median"])

    def describe(sample: list[float]) -> dict[str, Any]:
        return {"count": len(sample), "mean": statistics.mean(sample) if sample else None, "median": statistics.median(sample) if sample else None}

    d, n = describe(downs), describe(nonnegative)
    return {
        "downside": d, "nonnegative": n,
        "pooled_downside_minus_nonnegative_mean": d["mean"] - n["mean"] if d["mean"] is not None and n["mean"] is not None else None,
        "pooled_downside_minus_nonnegative_median": d["median"] - n["median"] if d["median"] is not None and n["median"] is not None else None,
        "mean_event_downside_minus_nonnegative_mean": statistics.mean(mean_diffs) if mean_diffs else None,
        "mean_event_downside_minus_nonnegative_median": statistics.mean(median_diffs) if median_diffs else None,
        "events_with_both_sides": len(mean_diffs), "events_total": len(event_rows),
    }


def write_csv(path: Path, rows: list[dict[str, Any]], fields: list[str]) -> None:
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, extrasaction="raise", lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def render_markdown(result: dict[str, Any]) -> str:
    primary, raw = result["primary_statistics"], result["raw_sign_comparison"]
    lines = [
        "# MEXC downside-shock asymmetry and forward three-day realized volatility", "",
        "**Disposition: exploratory conditional volatility diagnostic; not a trading strategy or evidence of independent confirmation.**", "",
        f"- Fixed cohort: {result['data']['symbols']} current-catalogue survivor contracts.",
        f"- Common candle calendar: {result['data']['common_start_utc']} through {result['data']['common_end_utc']} ({result['data']['common_calendar_days']} daily bars).",
        f"- Scheduled events: {result['design']['scheduled_events']}; valid OLS {result['design']['valid_ols_events']}; invalid OLS {result['design']['invalid_ols_events']}.",
        f"- First/last signal day: {result['design']['first_signal_day_utc']} / {result['design']['last_signal_day_utc']}.",
        f"- Development/holdout valid events: {result['design']['development_events']} / {result['design']['holdout_events']}.",
        f"- Input candle SHA-256: {result['data']['candles_panel_sha256']}.", "",
        "## Primary conditional downside coefficient", "",
        "| Segment | Valid events | Mean beta_down | Median | Population SD | Fraction positive |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for label, key in [("All valid events", "all_valid_events"), ("Development", "development"), ("Chronological holdout", "chronological_holdout")]:
        row = primary[key]
        vals = [row[name] if row[name] is not None else "n/a" for name in ("mean", "median", "population_stdev", "fraction_positive")]
        lines.append(f"| {label} | {row['events']} | {vals[0]} | {vals[1]} | {vals[2]} | {vals[3]} |")
    lines.extend([
        "", f"Descriptive circular moving-block bootstrap 95% interval for mean beta_down: {result['uncertainty']['mean_beta_down_95_percentile_interval']}.",
        "", "Model: log1p(forward_RV3) = intercept + beta_down*down + beta_abs*zscore(abs_move) + beta_prior*zscore(prior_RV5) + error.",
        "", "Predictors are standardized within event using population standard deviation; down is 1 for a strictly negative signal-day return and 0 otherwise. prior_RV5 includes the signal-day return; forward_RV3 begins strictly after the signal-day close.",
        "", "A positive beta_down is a conditional cross-sectional association, not a causal effect. Each event is fit independently; development/holdout splits are descriptive chronology.",
        "", "## Raw downside versus non-negative return observations", "",
        "| Side | Observations | Mean forward RV3 | Median forward RV3 |", "|---|---:|---:|---:|",
        f"| Downside | {raw['downside']['count']} | {raw['downside']['mean']} | {raw['downside']['median']} |",
        f"| Non-negative | {raw['nonnegative']['count']} | {raw['nonnegative']['mean']} | {raw['nonnegative']['median']} |",
        "", f"Pooled downside-minus-nonnegative mean difference: {raw['pooled_downside_minus_nonnegative_mean']}.",
        f"Mean event-level downside-minus-nonnegative mean difference: {raw['mean_event_downside_minus_nonnegative_mean']}.",
        "", "## Absolute signal-move quintiles", "",
        "| Quintile (low to high absolute move) | Symbols per event | Downside count | Non-negative count | Pooled mean difference | Mean event difference |",
        "|---:|---:|---:|---:|---:|---:|",
    ])
    for row in result["absolute_move_quintile_summary"]:
        lines.append(f"| {row['quintile']} | {row['symbols_per_event']} | {row['pooled_downside_count']} | {row['pooled_nonnegative_count']} | {row['pooled_downside_minus_nonnegative_mean']} | {row['mean_event_downside_minus_nonnegative_mean']} |")
    lines.extend(["", "## Invalid regression events", ""])
    if result["invalid_events"]:
        lines.extend(f"- {row['signal_day_utc']}: {row['invalid_reason']}" for row in result["invalid_events"])
    else:
        lines.append("No scheduled event was invalid for the frozen OLS model.")
    lines.extend([
        "", "## Frozen design and interpretation limits", "",
        "- Exact 256-symbol cohort from the pinned MEXC source manifest; no performance-based inclusion or exclusion.",
        "- Signal schedule preserved from the preceding RV3 study: indices 65, 68, 71, ... 725 (221 scheduled events).",
        "- Five completed signal-side returns feed prior RV5; the three target returns begin after the signal close.",
        "- Absolute-return quintiles are sorted ascending with symbol-ascending tie-breaks; sizes are 51, 51, 51, 51 and 52.",
        "- No parameter search, threshold optimization, trading P&L, portfolio, funding feature or paper simulation.",
        "- The data panel has prior repository exposure from trend/HODL, CLV and volatility-compression research; the holdout is hypothesis-specific exploratory assessment, not pristine untouched history.",
        "- The 256 symbols are current-catalogue survivors. Historical listing/delisting completeness is not established.",
        "- Daily close-to-close RV3 is an OHLC proxy, not intraday realized volatility.",
        "- Source acceptance: NOT_ESTABLISHED; historical-universe acceptance: NOT_ESTABLISHED.",
        "", "## Reproducibility", "",
        f"- Script SHA-256: {result['reproducibility']['script_sha256']}.",
        f"- Preregistration SHA-256: {result['reproducibility']['preregistration_sha256']}.",
        f"- Source manifest SHA-256: {result['reproducibility']['source_manifest_sha256']}.",
        f"- Candle panel SHA-256: {result['reproducibility']['candles_panel_sha256']}.",
        "- The shared input loader verifies both committed panel hashes, cohort membership, row counts, UTC daily timestamps, monotonicity, gaps and OHLC invariants before the study runs.",
        "",
    ])
    return "\n".join(lines)


def build_study(data_dir: Path, output_dir: Path) -> dict[str, Any]:
    prereg = json.loads(PREREG_PATH.read_text(encoding="utf-8"))
    if prereg.get("experiment_id") != "MEXC-DOWNSIDE-SHOCK-FORWARD-RV3-20261208":
        raise ValueError("unexpected downside-shock preregistration identity")
    candles, _funding, manifest = load_panels(data_dir)
    symbols = sorted(candles)
    if symbols != sorted(item["symbol"] for item in manifest["symbols"]) or len(symbols) != EXPECTED_SYMBOLS:
        raise ValueError("loaded cohort does not match the frozen 256-symbol cohort")

    manifest_path, candle_path = data_dir / "source_manifest.json", data_dir / "candles_panel.csv.gz"
    manifest_sha, candle_sha = sha256_file(manifest_path), sha256_file(candle_path)
    if manifest_sha != prereg["data"]["source_manifest_sha256"]:
        raise ValueError("source-manifest SHA-256 differs from frozen preregistration")
    if candle_sha != prereg["data"]["candles_panel_sha256"]:
        raise ValueError("candle-panel SHA-256 differs from frozen preregistration")

    calendar, aligned = align_common_calendar(candles, symbols)
    if len(calendar) != EXPECTED_DAYS or utc_text(calendar[0]) != prereg["data"]["common_daily_start_utc"] or utc_text(calendar[-1]) != prereg["data"]["common_daily_end_utc"]:
        raise ValueError("common UTC calendar differs from frozen 731-day bounds")

    returns = {symbol: close_to_close_returns(aligned[symbol]) for symbol in symbols}
    scheduled = signal_indices(len(calendar))
    if len(scheduled) != prereg["sampling"]["expected_event_count"] or utc_text(calendar[scheduled[0]]) != prereg["sampling"]["first_signal_day_utc"] or utc_text(calendar[scheduled[-1]]) != prereg["sampling"]["last_signal_day_utc"]:
        raise ValueError("scheduled event count or bounds differ from preregistration")

    event_rows: list[dict[str, Any]] = []
    per_symbol_values: dict[str, dict[int, list[float]]] = {symbol: {0: [], 1: []} for symbol in symbols}
    for event_number, signal_index in enumerate(scheduled, start=1):
        sides, absolute, prior, forward = [], [], [], []
        for symbol in symbols:
            signal_return = returns[symbol][signal_index]
            if signal_return is None:
                raise ValueError(f"missing signal-day return for {symbol}")
            side = 1 if signal_return < 0 else 0
            rv_prior, rv_forward = prior_rv5(returns[symbol], signal_index), forward_rv3(returns[symbol], signal_index)
            sides.append(side)
            absolute.append(abs(signal_return))
            prior.append(rv_prior)
            forward.append(rv_forward)
            per_symbol_values[symbol][side].append(rv_forward)

        try:
            fit = fit_event_ols(sides, absolute, prior, forward)
            ols_status, invalid_reason = "VALID", None
        except ValueError as exc:
            fit = {"intercept": None, "beta_down": None, "beta_abs": None, "beta_prior": None}
            ols_status, invalid_reason = "INVALID", str(exc)

        raw_side = side_statistics(forward, sides)
        abs_by_symbol = {symbol: absolute[i] for i, symbol in enumerate(symbols)}
        fwd_by_symbol = {symbol: forward[i] for i, symbol in enumerate(symbols)}
        down_by_symbol = {symbol: sides[i] for i, symbol in enumerate(symbols)}
        quintiles = absolute_move_quintiles(symbols, abs_by_symbol, fwd_by_symbol, down_by_symbol)
        ordered = sorted(symbols, key=lambda symbol: (abs_by_symbol[symbol], symbol))
        q_forward, q_down = {}, {}
        for q in range(1, 6):
            members = ordered[(q - 1) * len(symbols) // 5 : q * len(symbols) // 5]
            q_forward[q] = [fwd_by_symbol[s] for s in members]
            q_down[q] = [down_by_symbol[s] for s in members]
        event_rows.append({
            "event_number": event_number, "signal_day_utc": utc_text(calendar[signal_index]),
            "symbols": len(symbols), "ols_status": ols_status, "invalid_reason": invalid_reason,
            **fit, "raw_side_comparison": raw_side, "absolute_move_quintiles": quintiles,
            "_forward_values": forward, "_downside_values": sides,
            "_quintile_forward_values": q_forward, "_quintile_downside_values": q_down,
        })

    valid_events = [row for row in event_rows if row["ols_status"] == "VALID"]
    invalid_events = [{"event_number": row["event_number"], "signal_day_utc": row["signal_day_utc"], "invalid_reason": row["invalid_reason"]} for row in event_rows if row["ols_status"] == "INVALID"]
    development_count = int(len(valid_events) * DEVELOPMENT_FRACTION)
    development, holdout = valid_events[:development_count], valid_events[development_count:]
    raw_comparison = pooled_comparison(event_rows)
    quintile_summary = []
    for q in range(1, 6):
        pooled = pooled_comparison(event_rows, q)
        quintile_summary.append({
            "quintile": q, "symbols_per_event": [51, 51, 51, 51, 52][q - 1],
            "pooled_downside_count": pooled["downside"]["count"],
            "pooled_nonnegative_count": pooled["nonnegative"]["count"],
            "pooled_downside_mean_forward_rv3": pooled["downside"]["mean"],
            "pooled_nonnegative_mean_forward_rv3": pooled["nonnegative"]["mean"],
            "pooled_downside_minus_nonnegative_mean": pooled["pooled_downside_minus_nonnegative_mean"],
            "mean_event_downside_minus_nonnegative_mean": pooled["mean_event_downside_minus_nonnegative_mean"],
            "events_with_both_sides": pooled["events_with_both_sides"],
        })

    per_symbol_rows = []
    for symbol in symbols:
        down, nonnegative = per_symbol_values[symbol][1], per_symbol_values[symbol][0]
        per_symbol_rows.append({
            "symbol": symbol, "events": len(event_rows), "downside_events": len(down), "nonnegative_events": len(nonnegative),
            "downside_mean_forward_rv3": statistics.mean(down) if down else None,
            "downside_median_forward_rv3": statistics.median(down) if down else None,
            "nonnegative_mean_forward_rv3": statistics.mean(nonnegative) if nonnegative else None,
            "nonnegative_median_forward_rv3": statistics.median(nonnegative) if nonnegative else None,
        })

    result = {
        "schema_version": 1, "experiment_id": prereg["experiment_id"],
        "disposition": "EXPLORATORY_CONDITIONAL_VOLATILITY_DIAGNOSTIC_NOT_A_TRADING_STRATEGY",
        "data": {
            "venue": "MEXC", "product": "USDT-margined perpetual contracts", "symbols": len(symbols),
            "common_calendar_days": len(calendar), "common_start_utc": utc_text(calendar[0]), "common_end_utc": utc_text(calendar[-1]),
            "source_artifact_id": manifest["source_artifact"]["artifact_id"], "source_artifact_sha256": manifest["source_artifact"]["sha256"],
            "source_manifest_sha256": manifest_sha, "source_manifest_git_blob_sha1": prereg["data"]["source_manifest_git_blob_sha1"],
            "candles_panel_sha256": candle_sha, "funding_panel_hash_verified_by_shared_loader": True,
            "source_acceptance": "NOT_ESTABLISHED", "historical_universe_acceptance": "NOT_ESTABLISHED",
            "prior_data_exposure": "The pinned daily panel has prior use in trend/HODL, CLV and volatility-compression research; chronological assessment is hypothesis-specific exploratory validation, not pristine unseen history.",
        },
        "design": {
            "scheduled_events": len(event_rows), "valid_ols_events": len(valid_events), "invalid_ols_events": len(invalid_events),
            "development_events": len(development), "holdout_events": len(holdout),
            "first_signal_day_utc": event_rows[0]["signal_day_utc"], "last_signal_day_utc": event_rows[-1]["signal_day_utc"],
            "signal_step_days": SIGNAL_STEP, "prior_rv5_includes_signal_day": True,
            "forward_rv3_starts_after_signal_day": True, "no_parameter_search": True,
            "no_trading_or_portfolio_simulation": True, "no_new_market_data_requests": True,
        },
        "primary_statistics": {
            "all_valid_events": coefficient_summary(valid_events),
            "development": coefficient_summary(development),
            "chronological_holdout": coefficient_summary(holdout),
        },
        "uncertainty": circular_block_bootstrap([float(row["beta_down"]) for row in valid_events]),
        "raw_sign_comparison": raw_comparison, "absolute_move_quintile_summary": quintile_summary,
        "invalid_events": invalid_events,
        "events": [{key: value for key, value in row.items() if not key.startswith("_")} for row in event_rows],
        "per_symbol": per_symbol_rows,
        "reproducibility": {
            "script_sha256": sha256_file(Path(__file__)), "preregistration_sha256": sha256_file(PREREG_PATH),
            "source_manifest_sha256": manifest_sha, "candles_panel_sha256": candle_sha,
        },
        "limitations": prereg["limitations"],
    }

    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / "RESULTS.json").write_text(json.dumps(result, indent=2, sort_keys=True, allow_nan=False) + "\n", encoding="utf-8")
    fields = [
        "event_number", "signal_day_utc", "symbols", "ols_status", "invalid_reason",
        "intercept", "beta_down", "beta_abs", "beta_prior",
        "raw_downside_count", "raw_nonnegative_count", "raw_downside_mean_forward_rv3",
        "raw_nonnegative_mean_forward_rv3", "raw_downside_median_forward_rv3",
        "raw_nonnegative_median_forward_rv3", "raw_downside_minus_nonnegative_mean",
        "raw_downside_minus_nonnegative_median",
    ]
    for q in range(1, 6):
        fields.extend([f"q{q}_symbols", f"q{q}_downside_count", f"q{q}_nonnegative_count",
                       f"q{q}_downside_mean_forward_rv3", f"q{q}_nonnegative_mean_forward_rv3",
                       f"q{q}_downside_minus_nonnegative_mean"])
    csv_events = []
    for row in event_rows:
        raw = row["raw_side_comparison"]
        flat = {
            "event_number": row["event_number"], "signal_day_utc": row["signal_day_utc"], "symbols": row["symbols"],
            "ols_status": row["ols_status"], "invalid_reason": row["invalid_reason"], "intercept": row["intercept"],
            "beta_down": row["beta_down"], "beta_abs": row["beta_abs"], "beta_prior": row["beta_prior"],
            "raw_downside_count": raw["downside"]["count"], "raw_nonnegative_count": raw["nonnegative"]["count"],
            "raw_downside_mean_forward_rv3": raw["downside"]["mean"], "raw_nonnegative_mean_forward_rv3": raw["nonnegative"]["mean"],
            "raw_downside_median_forward_rv3": raw["downside"]["median"], "raw_nonnegative_median_forward_rv3": raw["nonnegative"]["median"],
            "raw_downside_minus_nonnegative_mean": raw["downside_minus_nonnegative_mean"],
            "raw_downside_minus_nonnegative_median": raw["downside_minus_nonnegative_median"],
        }
        for qrow in row["absolute_move_quintiles"]:
            q = qrow["quintile"]
            flat.update({
                f"q{q}_symbols": qrow["symbols"], f"q{q}_downside_count": qrow["downside"]["count"],
                f"q{q}_nonnegative_count": qrow["nonnegative"]["count"],
                f"q{q}_downside_mean_forward_rv3": qrow["downside"]["mean"],
                f"q{q}_nonnegative_mean_forward_rv3": qrow["nonnegative"]["mean"],
                f"q{q}_downside_minus_nonnegative_mean": qrow["downside_minus_nonnegative_mean"],
            })
        csv_events.append(flat)
    write_csv(output_dir / "EVENT_RESULTS.csv", csv_events, fields)
    write_csv(output_dir / "PER_SYMBOL_RESULTS.csv", per_symbol_rows, [
        "symbol", "events", "downside_events", "nonnegative_events", "downside_mean_forward_rv3",
        "downside_median_forward_rv3", "nonnegative_mean_forward_rv3", "nonnegative_median_forward_rv3",
    ])
    (output_dir / "RESULTS.md").write_text(render_markdown(result), encoding="utf-8")
    print(json.dumps({
        "symbols": len(symbols), "common_calendar_days": len(calendar), "scheduled_events": len(event_rows),
        "valid_ols_events": len(valid_events), "invalid_ols_events": len(invalid_events),
        "mean_beta_down": result["primary_statistics"]["all_valid_events"]["mean"],
        "development_mean_beta_down": result["primary_statistics"]["development"]["mean"],
        "holdout_mean_beta_down": result["primary_statistics"]["chronological_holdout"]["mean"],
        "results_dir": str(output_dir),
    }, sort_keys=True))
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the frozen MEXC downside-shock historical diagnostic.")
    parser.add_argument("--data-dir", type=Path, default=DEFAULT_DATA)
    parser.add_argument("--output-dir", type=Path, default=STUDY_DIR)
    args = parser.parse_args()
    build_study(args.data_dir, args.output_dir)


if __name__ == "__main__":
    main()
