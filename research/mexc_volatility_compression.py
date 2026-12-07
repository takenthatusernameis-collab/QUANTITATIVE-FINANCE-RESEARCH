#!/usr/bin/env python3
"""Offline MEXC cross-sectional volatility-compression forecast diagnostic."""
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
STUDY_DIR = ROOT / "research/experiments/20261208-volatility-compression"
PREREG_PATH = STUDY_DIR / "PREREGISTRATION.json"
EXPECTED_SYMBOLS = 256
FEATURE_OBSERVATIONS = 65
BASELINE_OBSERVATIONS = 60
RECENT_OBSERVATIONS = 5
TARGET_HORIZON = 3
SIGNAL_STEP = 3
QUINTILE_SIZE = 51
BOOTSTRAP_BLOCK_EVENTS = 5
BOOTSTRAP_REPLICATIONS = 2000
BOOTSTRAP_SEED = 20261208
DEVELOPMENT_FRACTION = 0.70
SECONDS_PER_DAY = 86400


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def utc_text(timestamp: int) -> str:
    return dt.datetime.fromtimestamp(timestamp, tz=dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def align_common_calendar(
    candles: dict[str, list[dict[str, Any]]],
    symbols: list[str],
    expected_symbols: int = EXPECTED_SYMBOLS,
) -> tuple[list[int], dict[str, list[dict[str, Any]]]]:
    if len(symbols) != expected_symbols or len(set(symbols)) != expected_symbols:
        raise ValueError(f"expected exactly {expected_symbols} unique cohort symbols")
    common_start = max(candles[symbol][0]["time"] for symbol in symbols)
    common_end = min(candles[symbol][-1]["time"] for symbol in symbols)
    if common_start > common_end:
        raise ValueError("the cohort has no common candle window")
    calendar = list(range(common_start, common_end + SECONDS_PER_DAY, SECONDS_PER_DAY))
    aligned: dict[str, list[dict[str, Any]]] = {}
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


def normalized_daily_ranges(bars: list[dict[str, Any]]) -> list[float | None]:
    """Return one normalized high-low range per bar; index zero lacks a prior close."""
    if len(bars) < 2:
        raise ValueError("at least two bars are required to calculate normalized ranges")
    values: list[float | None] = [None]
    for index in range(1, len(bars)):
        prior_close = bars[index - 1]["close"]
        high = bars[index]["high"]
        low = bars[index]["low"]
        if not all(math.isfinite(value) for value in (prior_close, high, low)):
            raise ValueError("non-finite price in normalized-range calculation")
        if prior_close <= 0 or low <= 0 or high < low:
            raise ValueError("invalid price or OHLC range in normalized-range calculation")
        value = (high - low) / prior_close
        if not math.isfinite(value) or value < 0:
            raise ValueError("invalid normalized daily range")
        values.append(value)
    return values


def compression_ratio(ranges: list[float | None], signal_index: int) -> float:
    if signal_index < FEATURE_OBSERVATIONS:
        raise ValueError("insufficient 65-observation feature warm-up")
    baseline = ranges[signal_index - 64 : signal_index - 4]
    recent = ranges[signal_index - 4 : signal_index + 1]
    if len(baseline) != BASELINE_OBSERVATIONS or len(recent) != RECENT_OBSERVATIONS:
        raise ValueError("feature window length mismatch")
    if any(value is None for value in baseline + recent):
        raise ValueError("feature window contains an unavailable normalized range")
    baseline_values = [float(value) for value in baseline]
    recent_values = [float(value) for value in recent]
    denominator = statistics.median(baseline_values)
    numerator = statistics.mean(recent_values)
    if not math.isfinite(denominator) or denominator <= 0:
        raise ValueError("baseline median range must be finite and positive")
    result = numerator / denominator
    if not math.isfinite(result) or result < 0:
        raise ValueError("compression ratio must be finite and non-negative")
    return result


def forward_rv3(bars: list[dict[str, Any]], signal_index: int) -> float:
    if signal_index < 0 or signal_index + TARGET_HORIZON >= len(bars):
        raise ValueError("three forward daily returns are not available")
    squared_returns = []
    for offset in range(1, TARGET_HORIZON + 1):
        previous_close = bars[signal_index + offset - 1]["close"]
        next_close = bars[signal_index + offset]["close"]
        if not all(math.isfinite(value) and value > 0 for value in (previous_close, next_close)):
            raise ValueError("invalid close in forward RV3 calculation")
        squared_returns.append(math.log(next_close / previous_close) ** 2)
    result = math.sqrt(sum(squared_returns))
    if not math.isfinite(result):
        raise ValueError("forward RV3 is not finite")
    return result


def signal_indices(calendar_length: int) -> list[int]:
    """Use a 65-range-observation warm-up and three future returns."""
    if calendar_length <= FEATURE_OBSERVATIONS + TARGET_HORIZON:
        return []
    return list(range(FEATURE_OBSERVATIONS, calendar_length - TARGET_HORIZON, SIGNAL_STEP))


def rankdata(values: list[float]) -> list[float]:
    if not values or not all(math.isfinite(value) for value in values):
        raise ValueError("rank input must be non-empty and finite")
    order = sorted(range(len(values)), key=lambda index: (values[index], index))
    ranks = [0.0] * len(values)
    position = 0
    while position < len(order):
        end = position + 1
        value = values[order[position]]
        while end < len(order) and values[order[end]] == value:
            end += 1
        average_rank = ((position + 1) + end) / 2.0
        for offset in range(position, end):
            ranks[order[offset]] = average_rank
        position = end
    return ranks


def spearman(left: list[float], right: list[float]) -> float:
    if len(left) != len(right) or len(left) < 2:
        raise ValueError("Spearman vectors must have equal length >= 2")
    left_ranks = rankdata(left)
    right_ranks = rankdata(right)
    mean_left = statistics.mean(left_ranks)
    mean_right = statistics.mean(right_ranks)
    centered_left = [value - mean_left for value in left_ranks]
    centered_right = [value - mean_right for value in right_ranks]
    denominator = math.sqrt(
        sum(value * value for value in centered_left)
        * sum(value * value for value in centered_right)
    )
    if denominator == 0:
        return 0.0
    return sum(a * b for a, b in zip(centered_left, centered_right)) / denominator


def split_deciles(values: dict[str, float], symbols: list[str]) -> list[list[str]]:
    ordered = sorted(symbols, key=lambda symbol: (values[symbol], symbol))
    groups = []
    for decile in range(10):
        start = decile * len(ordered) // 10
        end = (decile + 1) * len(ordered) // 10
        groups.append(ordered[start:end])
    if any(not group for group in groups) or sum(map(len, groups)) != len(symbols):
        raise ValueError("invalid cross-sectional decile partition")
    return groups


def event_diagnostics(
    signal_day_utc: str,
    event_number: int,
    compression: dict[str, float],
    forward_volatility: dict[str, float],
    symbols: list[str],
) -> dict[str, Any]:
    if len(compression) != EXPECTED_SYMBOLS or len(forward_volatility) != EXPECTED_SYMBOLS:
        raise ValueError("every event must contain the full frozen 256-symbol cohort")
    if set(compression) != set(symbols) or set(forward_volatility) != set(symbols):
        raise ValueError("event symbol membership differs from the frozen cohort")

    ic = spearman(
        [compression[symbol] for symbol in symbols],
        [forward_volatility[symbol] for symbol in symbols],
    )
    ordered = sorted(symbols, key=lambda symbol: (compression[symbol], symbol))
    bottom = ordered[:QUINTILE_SIZE]
    top = ordered[-QUINTILE_SIZE:]
    if set(bottom) & set(top) or len(bottom) != QUINTILE_SIZE or len(top) != QUINTILE_SIZE:
        raise ValueError("quintile selection is not exactly 51 distinct symbols per side")

    bottom_values = [forward_volatility[symbol] for symbol in bottom]
    top_values = [forward_volatility[symbol] for symbol in top]
    bottom_mean = statistics.mean(bottom_values)
    top_mean = statistics.mean(top_values)
    if top_mean <= 0:
        raise ValueError("top-quintile forward RV3 mean must be positive for ratio calculation")
    ratio = bottom_mean / top_mean

    decile_groups = split_deciles(compression, symbols)
    decile_means = {
        f"decile_{index + 1:02d}_mean_rv3": statistics.mean(
            forward_volatility[symbol] for symbol in group
        )
        for index, group in enumerate(decile_groups)
    }
    return {
        "event_number": event_number,
        "signal_day_utc": signal_day_utc,
        "symbols": len(symbols),
        "spearman_ic": ic,
        "bottom_quintile_mean_rv3": bottom_mean,
        "bottom_quintile_median_rv3": statistics.median(bottom_values),
        "top_quintile_mean_rv3": top_mean,
        "top_quintile_median_rv3": statistics.median(top_values),
        "bottom_to_top_mean_rv3_ratio": ratio,
        "bottom_quintile_exceeds_top_mean": bottom_mean > top_mean,
        **decile_means,
    }


def percentile(values: list[float], probability: float) -> float:
    if not values:
        raise ValueError("cannot calculate a percentile from an empty sample")
    ordered = sorted(values)
    position = (len(ordered) - 1) * probability
    low = math.floor(position)
    high = math.ceil(position)
    if low == high:
        return ordered[low]
    return ordered[low] * (high - position) + ordered[high] * (position - low)


def circular_block_bootstrap(
    ic_values: list[float],
    ratio_values: list[float],
    block_length: int = BOOTSTRAP_BLOCK_EVENTS,
    replications: int = BOOTSTRAP_REPLICATIONS,
    seed: int = BOOTSTRAP_SEED,
) -> dict[str, Any]:
    if len(ic_values) != len(ratio_values) or not ic_values:
        raise ValueError("bootstrap series must have equal non-zero lengths")
    if block_length <= 0 or replications <= 0:
        raise ValueError("bootstrap block length and replication count must be positive")
    count = len(ic_values)
    rng = random.Random(seed)
    sampled_ic_means = []
    sampled_ratio_means = []
    for _ in range(replications):
        indices: list[int] = []
        while len(indices) < count:
            start = rng.randrange(count)
            take = min(block_length, count - len(indices))
            indices.extend((start + offset) % count for offset in range(take))
        sampled_ic_means.append(statistics.mean(ic_values[index] for index in indices))
        sampled_ratio_means.append(statistics.mean(ratio_values[index] for index in indices))
    return {
        "method": "circular moving-block bootstrap over non-overlapping event observations",
        "block_length_events": block_length,
        "replications": replications,
        "seed": seed,
        "mean_ic_95_percentile_interval": [
            percentile(sampled_ic_means, 0.025),
            percentile(sampled_ic_means, 0.975),
        ],
        "mean_bottom_to_top_rv3_ratio_95_percentile_interval": [
            percentile(sampled_ratio_means, 0.025),
            percentile(sampled_ratio_means, 0.975),
        ],
        "role": "Descriptive uncertainty only; not a pass/fail threshold.",
    }


def segment_summary(rows: list[dict[str, Any]]) -> dict[str, Any]:
    if not rows:
        raise ValueError("cannot summarize an empty chronological segment")
    ratios = [row["bottom_to_top_mean_rv3_ratio"] for row in rows]
    ic_values = [row["spearman_ic"] for row in rows]
    ratio_values = [float(value) for value in ratios]
    return {
        "events": len(rows),
        "first_signal_day_utc": rows[0]["signal_day_utc"],
        "last_signal_day_utc": rows[-1]["signal_day_utc"],
        "mean_ic": statistics.mean(ic_values),
        "median_ic": statistics.median(ic_values),
        "stdev_ic": statistics.stdev(ic_values) if len(ic_values) > 1 else 0.0,
        "min_ic": min(ic_values),
        "max_ic": max(ic_values),
        "mean_bottom_to_top_rv3_ratio": statistics.mean(ratio_values),
        "median_bottom_to_top_rv3_ratio": statistics.median(ratio_values),
        "fraction_events_bottom_quintile_mean_exceeds_top": statistics.mean(
            1.0 if row["bottom_quintile_exceeds_top_mean"] else 0.0 for row in rows
        ),
    }


def write_csv(path: Path, rows: list[dict[str, Any]], fieldnames: list[str]) -> None:
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(
            handle, fieldnames=fieldnames, extrasaction="raise", lineterminator="\n"
        )
        writer.writeheader()
        writer.writerows(rows)


def stats_interval(result: dict[str, Any], key: str) -> str:
    low, high = result["uncertainty"][key]
    return f"[{low:.6f}, {high:.6f}]"


def render_markdown(result: dict[str, Any]) -> str:
    stats = result["primary_and_secondary_statistics"]
    lines = [
        "# MEXC volatility compression and forward three-day realized volatility",
        "",
        "**Disposition: exploratory volatility-forecast diagnostic; not a trading strategy or evidence of independent confirmation.**",
        "",
        f"- Fixed cohort: {result['data']['symbols']} current-catalogue survivor contracts.",
        f"- Common candle calendar: {result['data']['common_start_utc']} through {result['data']['common_end_utc']} ({result['data']['common_calendar_days']} daily bars).",
        f"- Signal events: {result['design']['events']} non-overlapping events; development {result['design']['development_events']}, chronological holdout {result['design']['holdout_events']}.",
        f"- First/last signal day: {result['design']['first_signal_day_utc']} / {result['design']['last_signal_day_utc']}.",
        f"- Input candle SHA-256: {result['data']['candles_panel_sha256']}.",
        "",
        "## Primary and quintile results",
        "",
        "| Segment | Events | Mean Spearman IC | Median IC | Mean bottom/top RV3 ratio | Bottom quintile exceeds top |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for label, key in [
        ("All", "all_events"),
        ("Development", "development"),
        ("Chronological holdout", "chronological_holdout"),
    ]:
        row = stats[key]
        lines.append(
            f"| {label} | {row['events']} | {row['mean_ic']:.6f} | {row['median_ic']:.6f} | "
            f"{row['mean_bottom_to_top_rv3_ratio']:.6f} | {row['fraction_events_bottom_quintile_mean_exceeds_top']:.1%} |"
        )
    lines.extend([
        "",
        "The expected direction was a negative cross-sectional IC and a bottom/top forward-volatility ratio above one. The statistics are reported without a pass/fail promotion threshold.",
        "",
        "## Descriptive uncertainty",
        "",
        f"- Mean event-level IC 95% circular moving-block bootstrap interval: {stats_interval(result, 'mean_ic_95_percentile_interval')}.",
        f"- Mean event-level bottom/top RV3 ratio 95% interval: {stats_interval(result, 'mean_bottom_to_top_rv3_ratio_95_percentile_interval')}.",
        f"- Bootstrap: {result['uncertainty']['replications']} replications, block length {result['uncertainty']['block_length_events']} non-overlapping events, seed {result['uncertainty']['seed']}.",
        "",
        "## Compression deciles",
        "",
        "| Compression decile (low to high) | Symbols | Mean forward RV3 |",
        "|---:|---:|---:|",
    ])
    for row in stats["decile_rows"]:
        lines.append(f"| {row['decile']} | {row['symbols_in_decile']} | {row['mean_forward_rv3']:.8f} |")
    lines.extend([
        "",
        f"Spearman correlation between decile number and event-averaged forward RV3: {stats['decile_number_vs_mean_forward_rv3_spearman']:.6f}.",
        "",
        "## Frozen method",
        "",
        "- Normalized range: (high[d] - low[d]) / close[d-1].",
        "- Compression ratio: mean of the five completed normalized ranges at t-4..t, divided by the median of the immediately preceding 60 ranges at t-64..t-5.",
        "- Target: square root of the sum of squared log close-to-close returns over the next three daily intervals.",
        "- Sample frequency: every three common daily bars; all 256 symbols must be present at every event.",
        "- Exactly 51 symbols per bottom and top quintile; ties follow the ascending compression-ratio and symbol sort.",
        "- No parameter search, threshold optimization, P&L, portfolio, funding predictor, fee/slippage model or trading simulation.",
        "",
        "## Limitations and interpretation",
        "",
    ])
    lines.extend(f"- {item}" for item in result["limitations"])
    lines.extend([
        "- Daily OHLC range is a proxy for volatility; no intraday realized-volatility data is available in this panel.",
        "- A negative IC or high bottom/top ratio is evidence about association in this sample, not proof of causal volatility expansion or executable profitability.",
        "- The chronological holdout uses data already present in prior repository analyses. It is not pristine unseen data.",
        "",
        "## Reproducibility",
        "",
        f"- Script SHA-256: {result['reproducibility']['script_sha256']}.",
        f"- Preregistration SHA-256: {result['reproducibility']['preregistration_sha256']}.",
        f"- Source manifest SHA-256: {result['reproducibility']['source_manifest_sha256']}.",
        f"- Candle panel SHA-256: {result['reproducibility']['candles_panel_sha256']}.",
        "- The shared input loader verifies both committed panel hashes, cohort membership, row counts, UTC daily timestamps, monotonicity, gaps and OHLC invariants before this study runs.",
        "- Source acceptance: NOT_ESTABLISHED; historical-universe acceptance: NOT_ESTABLISHED.",
        "",
    ])
    return "\n".join(lines)


def build_study(data_dir: Path, output_dir: Path) -> dict[str, Any]:
    candles, _funding, manifest = load_panels(data_dir)
    symbols = sorted(candles)
    if symbols != sorted(item["symbol"] for item in manifest["symbols"]):
        raise ValueError("loaded cohort does not match the pinned source manifest")
    calendar, aligned = align_common_calendar(candles, symbols)
    range_by_symbol = {
        symbol: normalized_daily_ranges(aligned[symbol]) for symbol in symbols
    }

    events: list[dict[str, Any]] = []
    event_feature_rows: list[dict[str, float]] = []
    event_target_rows: list[dict[str, float]] = []
    indices = signal_indices(len(calendar))
    for event_number, signal_index in enumerate(indices, start=1):
        compression = {
            symbol: compression_ratio(range_by_symbol[symbol], signal_index)
            for symbol in symbols
        }
        forward_volatility = {
            symbol: forward_rv3(aligned[symbol], signal_index) for symbol in symbols
        }
        row = event_diagnostics(
            utc_text(calendar[signal_index]),
            event_number,
            compression,
            forward_volatility,
            symbols,
        )
        events.append(row)
        event_feature_rows.append(compression)
        event_target_rows.append(forward_volatility)
    if not events:
        raise ValueError("no complete cross-sectional signal/target events were available")

    development_count = int(len(events) * DEVELOPMENT_FRACTION)
    if development_count <= 0 or development_count >= len(events):
        raise ValueError("not enough events for the 70/30 chronological descriptive split")
    development_events = events[:development_count]
    holdout_events = events[development_count:]

    per_symbol = []
    for symbol in symbols:
        feature_values = [row[symbol] for row in event_feature_rows]
        target_values = [row[symbol] for row in event_target_rows]
        per_symbol.append({
            "symbol": symbol,
            "events": len(events),
            "mean_compression_ratio": statistics.mean(feature_values),
            "median_compression_ratio": statistics.median(feature_values),
            "mean_forward_rv3": statistics.mean(target_values),
            "median_forward_rv3": statistics.median(target_values),
            "time_series_spearman_compression_vs_forward_rv3": spearman(
                feature_values, target_values
            ),
        })

    ic_values = [row["spearman_ic"] for row in events]
    ratio_values = [float(row["bottom_to_top_mean_rv3_ratio"]) for row in events]
    bootstrap = circular_block_bootstrap(ic_values, ratio_values)
    decile_keys = [f"decile_{index:02d}_mean_rv3" for index in range(1, 11)]
    decile_summary = {
        key: statistics.mean(row[key] for row in events) for key in decile_keys
    }
    decile_sizes = [
        (index + 1) * len(symbols) // 10 - index * len(symbols) // 10
        for index in range(10)
    ]

    prereg = json.loads(PREREG_PATH.read_text(encoding="utf-8"))
    if prereg.get("experiment_id") != "MEXC-VOLATILITY-COMPRESSION-FORWARD-RV3-20261208":
        raise ValueError("unexpected volatility-compression preregistration identity")
    source_manifest_path = data_dir / "source_manifest.json"
    candle_panel_path = data_dir / "candles_panel.csv.gz"
    source_manifest_sha256 = sha256_file(source_manifest_path)
    candle_panel_sha256 = sha256_file(candle_panel_path)
    if candle_panel_sha256 != manifest["panel_files"]["candles_panel.csv.gz"]["sha256"]:
        raise ValueError("candle-panel SHA-256 differs from source manifest")
    if candle_panel_sha256 != prereg["data"]["candles_panel_sha256"]:
        raise ValueError("candle-panel SHA-256 differs from frozen preregistration")
    if len(symbols) != prereg["data"]["cohort_count"]:
        raise ValueError("loaded cohort count differs from frozen preregistration")

    decile_rows = [
        {
            "decile": index + 1,
            "symbols_in_decile": decile_sizes[index],
            "mean_forward_rv3": decile_summary[f"decile_{index + 1:02d}_mean_rv3"],
        }
        for index in range(10)
    ]
    result = {
        "schema_version": 1,
        "experiment_id": prereg["experiment_id"],
        "disposition": "EXPLORATORY_VOLATILITY_FORECAST_DIAGNOSTIC_NOT_A_TRADING_STRATEGY",
        "data": {
            "venue": "MEXC",
            "product": "USDT-margined perpetual contracts",
            "symbols": len(symbols),
            "source_manifest_sha256": source_manifest_sha256,
            "source_manifest_git_blob_sha1": prereg["data"]["source_manifest_git_blob_sha1"],
            "candles_panel_sha256": candle_panel_sha256,
            "common_calendar_days": len(calendar),
            "common_start_utc": utc_text(calendar[0]),
            "common_end_utc": utc_text(calendar[-1]),
            "source_acceptance": "NOT_ESTABLISHED",
            "historical_universe_acceptance": "NOT_ESTABLISHED",
            "prior_data_exposure": "The same pinned panel was used in earlier 256-contract trend-versus-HODL and CLV research; the chronological holdout is hypothesis-specific exploratory validation, not pristine untouched market history.",
        },
        "design": {
            "feature_observations": FEATURE_OBSERVATIONS,
            "baseline_observations": BASELINE_OBSERVATIONS,
            "recent_observations": RECENT_OBSERVATIONS,
            "target_horizon_days": TARGET_HORIZON,
            "signal_step_days": SIGNAL_STEP,
            "first_signal_day_utc": events[0]["signal_day_utc"],
            "last_signal_day_utc": events[-1]["signal_day_utc"],
            "events": len(events),
            "development_events": development_count,
            "holdout_events": len(events) - development_count,
            "quintile_symbols_per_side": QUINTILE_SIZE,
            "no_parameter_search": True,
            "no_trading_or_portfolio_simulation": True,
            "no_new_market_data_requests": True,
        },
        "primary_and_secondary_statistics": {
            "all_events": segment_summary(events),
            "development": segment_summary(development_events),
            "chronological_holdout": segment_summary(holdout_events),
            "decile_mean_forward_rv3": decile_summary,
            "decile_number_vs_mean_forward_rv3_spearman": spearman(
                [float(index) for index in range(1, 11)],
                [decile_summary[key] for key in decile_keys],
            ),
            "decile_group_sizes": decile_sizes,
            "decile_rows": decile_rows,
        },
        "uncertainty": bootstrap,
        "reproducibility": {
            "script_sha256": sha256_file(Path(__file__)),
            "preregistration_sha256": sha256_file(PREREG_PATH),
            "source_manifest_sha256": source_manifest_sha256,
            "candles_panel_sha256": candle_panel_sha256,
            "funding_panel_loaded_and_hash_verified_by_shared_loader": True,
        },
        "limitations": prereg["limitations"],
        "events": events,
        "per_symbol": per_symbol,
    }
    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / "RESULTS.json").write_text(
        json.dumps(result, indent=2, sort_keys=True, allow_nan=False) + "\n",
        encoding="utf-8",
    )
    event_fieldnames = [
        "event_number", "signal_day_utc", "symbols", "spearman_ic",
        "bottom_quintile_mean_rv3", "bottom_quintile_median_rv3",
        "top_quintile_mean_rv3", "top_quintile_median_rv3",
        "bottom_to_top_mean_rv3_ratio", "bottom_quintile_exceeds_top_mean",
        *decile_keys,
    ]
    write_csv(output_dir / "EVENT_RESULTS.csv", events, event_fieldnames)
    write_csv(
        output_dir / "PER_SYMBOL_RESULTS.csv",
        per_symbol,
        [
            "symbol", "events", "mean_compression_ratio", "median_compression_ratio",
            "mean_forward_rv3", "median_forward_rv3",
            "time_series_spearman_compression_vs_forward_rv3",
        ],
    )
    (output_dir / "RESULTS.md").write_text(render_markdown(result), encoding="utf-8")
    print(json.dumps({
        "symbols": len(symbols),
        "common_calendar_days": len(calendar),
        "events": len(events),
        "development_events": development_count,
        "holdout_events": len(events) - development_count,
        "all_events_mean_ic": result["primary_and_secondary_statistics"]["all_events"]["mean_ic"],
        "holdout_mean_ic": result["primary_and_secondary_statistics"]["chronological_holdout"]["mean_ic"],
        "results_dir": str(output_dir),
    }, sort_keys=True))
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the frozen MEXC volatility-compression historical diagnostic.")
    parser.add_argument("--data-dir", type=Path, default=DEFAULT_DATA)
    parser.add_argument("--output-dir", type=Path, default=STUDY_DIR)
    args = parser.parse_args()
    build_study(args.data_dir, args.output_dir)


if __name__ == "__main__":
    main()
