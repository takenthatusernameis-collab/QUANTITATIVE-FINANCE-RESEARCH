#!/usr/bin/env python3
"""Offline MEXC cross-sectional close-location continuation study."""
from __future__ import annotations

import argparse
import bisect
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
STUDY_DIR = ROOT / "research/experiments/20261208-clv-close-pressure"
PREREG_PATH = STUDY_DIR / "PREREGISTRATION.json"
DEFAULT_OUTPUT = STUDY_DIR
STUDY_ID = "MEXC-CLV-CROSS-SECTIONAL-3D-CONTINUATION-20261208"
SIGNAL_START = dt.date(2025, 6, 17)
HOLD_DAYS = 3
SIGNAL_STEP_DAYS = 3
BUCKET_DENOMINATOR = 5
TARGET_GROSS = 1.0
LONG_GROSS = 0.5
SHORT_GROSS = 0.5
TAKER_FEE_PER_SIDE = 8.0 / 10000.0
BASE_SLIPPAGE_PER_SIDE = 5.0 / 10000.0
SLIPPAGE_CASES_BPS = (0.0, 2.5, 5.0, 10.0)
EXPECTED_SYMBOLS = 256
EXPECTED_EVENTS = 179
EXPECTED_DEVELOPMENT_EVENTS = 125
EXPECTED_HOLDOUT_EVENTS = 54
BOOTSTRAP_BLOCK_EVENTS = 5
BOOTSTRAP_REPS = 2000
BOOTSTRAP_SEED = 20261208
DAYS_PER_YEAR = 365.25


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def utc_date(timestamp: int) -> dt.date:
    return dt.datetime.fromtimestamp(timestamp, tz=dt.timezone.utc).date()


def utc_text(timestamp: int) -> str:
    return dt.datetime.fromtimestamp(timestamp, tz=dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def date_text(value: dt.date) -> str:
    return value.strftime("%Y-%m-%dT00:00:00Z")


def clv(high: float, low: float, close: float) -> float:
    if not all(math.isfinite(x) for x in (high, low, close)):
        raise ValueError("CLV inputs must be finite")
    if high < low or close < low or close > high:
        raise ValueError("invalid OHLC range for CLV")
    if high == low:
        return 0.0
    return (2.0 * close - high - low) / (high - low)


def rankdata(values: list[float]) -> list[float]:
    if not values:
        raise ValueError("cannot rank an empty vector")
    if not all(math.isfinite(x) for x in values):
        raise ValueError("rank inputs must be finite")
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


def pearson(left: list[float], right: list[float]) -> float:
    if len(left) != len(right) or len(left) < 2:
        raise ValueError("correlation vectors must have equal length >= 2")
    mean_left = statistics.mean(left)
    mean_right = statistics.mean(right)
    centered_left = [x - mean_left for x in left]
    centered_right = [x - mean_right for x in right]
    denominator = math.sqrt(
        sum(x * x for x in centered_left) * sum(y * y for y in centered_right)
    )
    if denominator == 0:
        return 0.0
    return sum(x * y for x, y in zip(centered_left, centered_right)) / denominator


def spearman(left: list[float], right: list[float]) -> float:
    if len(left) != len(right):
        raise ValueError("Spearman vectors must have equal length")
    return pearson(rankdata(left), rankdata(right))


def choose_buckets(clv_by_symbol: dict[str, float], bucket_count: int | None = None) -> tuple[list[str], list[str]]:
    if len(clv_by_symbol) < 2:
        raise ValueError("at least two symbols are required")
    if not all(math.isfinite(value) for value in clv_by_symbol.values()):
        raise ValueError("CLV values must be finite")
    count = bucket_count if bucket_count is not None else len(clv_by_symbol) // BUCKET_DENOMINATOR
    if count <= 0 or count * 2 > len(clv_by_symbol):
        raise ValueError("invalid long/short bucket size")
    ordered = sorted(clv_by_symbol, key=lambda symbol: (clv_by_symbol[symbol], symbol))
    short_symbols = ordered[:count]
    long_symbols = ordered[-count:]
    return long_symbols, short_symbols


def portfolio_weights(long_symbols: list[str], short_symbols: list[str]) -> dict[str, float]:
    if not long_symbols or not short_symbols:
        raise ValueError("both sides must contain at least one symbol")
    if len(set(long_symbols)) != len(long_symbols) or len(set(short_symbols)) != len(short_symbols):
        raise ValueError("duplicate symbols in portfolio side")
    if set(long_symbols) & set(short_symbols):
        raise ValueError("long and short buckets overlap")
    weights = {symbol: LONG_GROSS / len(long_symbols) for symbol in long_symbols}
    weights.update({symbol: -SHORT_GROSS / len(short_symbols) for symbol in short_symbols})
    if not math.isclose(sum(abs(weight) for weight in weights.values()), TARGET_GROSS, abs_tol=1e-12):
        raise AssertionError("portfolio gross exposure is not frozen at 1x")
    if not math.isclose(sum(weights.values()), 0.0, abs_tol=1e-12):
        raise AssertionError("portfolio is not market-neutral at construction")
    return weights


def weight_turnover(previous: dict[str, float], current: dict[str, float], symbols: list[str]) -> float:
    return sum(abs(current.get(symbol, 0.0) - previous.get(symbol, 0.0)) for symbol in symbols)


def realized_funding_pnl(weights: dict[str, float], funding_rates_by_symbol: dict[str, float]) -> float:
    return -sum(weight * funding_rates_by_symbol.get(symbol, 0.0) for symbol, weight in weights.items())


def non_overlapping_signal_indices(first_index: int, last_open_index: int,
                                   hold_days: int = HOLD_DAYS,
                                   step_days: int = SIGNAL_STEP_DAYS) -> list[int]:
    if hold_days <= 0 or step_days < hold_days:
        raise ValueError("signal spacing must not overlap holding intervals")
    final_signal_index = last_open_index - hold_days - 1
    return list(range(first_index, final_signal_index + 1, step_days))


def moving_block_bootstrap(values: list[float], statistic: str, *, block_events: int = BOOTSTRAP_BLOCK_EVENTS,
                           replications: int = BOOTSTRAP_REPS, seed: int = BOOTSTRAP_SEED) -> dict[str, Any]:
    if not values or len(values) < block_events:
        raise ValueError("bootstrap sample must contain at least one full block")
    if statistic not in {"sum", "mean"}:
        raise ValueError("unsupported bootstrap statistic")
    rng = random.Random(seed)
    n = len(values)
    blocks_needed = math.ceil(n / block_events)
    distribution: list[float] = []
    for _ in range(replications):
        sample: list[float] = []
        for _ in range(blocks_needed):
            start = rng.randrange(n)
            sample.extend(values[(start + offset) % n] for offset in range(block_events))
        sample = sample[:n]
        value = sum(sample) if statistic == "sum" else statistics.mean(sample)
        distribution.append(value)
    distribution.sort()
    observed = sum(values) if statistic == "sum" else statistics.mean(values)
    return {
        "statistic": statistic,
        "method": "circular moving-block bootstrap",
        "block_events": block_events,
        "replications": replications,
        "seed": seed,
        "observed": observed,
        "ci_95_lower": distribution[int(0.025 * (replications - 1))],
        "ci_95_upper": distribution[int(0.975 * (replications - 1))],
    }


def performance_metrics(pnl: list[float]) -> dict[str, Any]:
    if not pnl:
        raise ValueError("cannot calculate metrics for an empty sample")
    nav = 1.0
    peak = 1.0
    max_drawdown = 0.0
    for value in pnl:
        nav += value
        peak = max(peak, nav)
        max_drawdown = min(max_drawdown, nav / peak - 1.0 if peak > 0 else -1.0)
    standard_deviation = statistics.stdev(pnl) if len(pnl) > 1 else 0.0
    annualization = math.sqrt(DAYS_PER_YEAR / HOLD_DAYS)
    elapsed_years = len(pnl) * HOLD_DAYS / DAYS_PER_YEAR
    cagr = (nav ** (1.0 / elapsed_years) - 1.0) if nav > 0 else None
    return {
        "events": len(pnl),
        "elapsed_days": len(pnl) * HOLD_DAYS,
        "total_return_additive_initial_capital": sum(pnl),
        "ending_nav_additive_initial_capital": nav,
        "cagr_from_ending_nav": cagr,
        "annualized_volatility": standard_deviation * annualization,
        "sharpe_rf_zero": (
            statistics.mean(pnl) / standard_deviation * annualization
            if standard_deviation else None
        ),
        "max_drawdown": max_drawdown,
        "negative_nav_observed": nav <= 0,
    }


def _funding_sum(events: list[tuple[int, float]], entry_timestamp: int, exit_timestamp: int) -> float:
    if not events:
        return 0.0
    # Tuple bisects avoid rebuilding a full timestamp list for every symbol/event.
    start = bisect.bisect_right(events, (entry_timestamp, math.inf))
    stop = bisect.bisect_right(events, (exit_timestamp, math.inf))
    return sum(rate for _, rate in events[start:stop])


def _align_panels(candles: dict[str, list[dict[str, Any]]],
                  funding: dict[str, list[tuple[int, float]]],
                  manifest: dict[str, Any]) -> tuple[list[str], dict[str, list[dict[str, Any]]],
                                                     dict[str, list[tuple[int, float]]], list[int], int]:
    symbols = sorted(candles)
    if len(symbols) != EXPECTED_SYMBOLS or sorted(funding) != symbols:
        raise ValueError(f"expected matching {EXPECTED_SYMBOLS}-symbol candle/funding panels")
    common_start = max(rows[0]["time"] for rows in candles.values())
    common_end = min(rows[-1]["time"] for rows in candles.values())
    aligned: dict[str, list[dict[str, Any]]] = {}
    common_times: list[int] | None = None
    for symbol in symbols:
        rows = candles[symbol]
        start_index = next((i for i, row in enumerate(rows) if row["time"] == common_start), None)
        if start_index is None:
            raise ValueError(f"{symbol} lacks common price start")
        selected = rows[start_index:]
        if selected[-1]["time"] != common_end:
            raise ValueError(f"{symbol} lacks common price end")
        times = [row["time"] for row in selected]
        if common_times is None:
            common_times = times
        elif times != common_times:
            raise ValueError(f"{symbol} has a different common daily calendar")
        aligned[symbol] = selected
    if common_times is None:
        raise ValueError("empty common candle calendar")
    funding_first = max(events[0][0] for events in funding.values() if events)
    funded_start_index = next((i for i, timestamp in enumerate(common_times) if timestamp >= funding_first), None)
    if funded_start_index is None or utc_date(common_times[funded_start_index]) != SIGNAL_START:
        raise ValueError("unexpected common funded daily start")
    if manifest["selection_summary"]["eligible"] != EXPECTED_SYMBOLS:
        raise ValueError("source manifest eligible count differs from the frozen cohort")
    return symbols, aligned, funding, common_times, funded_start_index


def run_study(data_dir: Path = DEFAULT_DATA, output_dir: Path = DEFAULT_OUTPUT) -> dict[str, Any]:
    prereg = json.loads(PREREG_PATH.read_text(encoding="utf-8"))
    if prereg.get("experiment_id") != STUDY_ID:
        raise ValueError("unexpected CLV preregistration identity")
    if prereg.get("data", {}).get("cohort_count") != EXPECTED_SYMBOLS:
        raise ValueError("preregistered cohort count changed")
    if prereg.get("feature_and_target", {}).get("formula") != "(2 * close - high - low) / (high - low)":
        raise ValueError("preregistered CLV formula changed")
    if prereg.get("feature_and_target", {}).get("signal_frequency") != "Every three days; the next entry coincides with the previous three-day position's exit, so target holding intervals do not overlap.":
        raise ValueError("preregistered signal frequency changed")
    if not prereg.get("portfolio", {}).get("long_bucket", "").startswith("Exactly 51 highest-CLV"):
        raise ValueError("preregistered long bucket changed")
    if not prereg.get("portfolio", {}).get("short_bucket", "").startswith("Exactly 51 lowest-CLV"):
        raise ValueError("preregistered short bucket changed")
    if prereg.get("costs_and_funding", {}).get("taker_fee_bps_per_side") != 8:
        raise ValueError("preregistered fee assumption changed")
    candles, funding, manifest = load_panels(data_dir)
    symbols, aligned, funding, common_times, funded_start_index = _align_panels(candles, funding, manifest)
    last_open_index = len(common_times) - 1
    signal_indices = non_overlapping_signal_indices(funded_start_index, last_open_index)
    if len(signal_indices) != EXPECTED_EVENTS:
        raise ValueError(f"expected {EXPECTED_EVENTS} signal events, found {len(signal_indices)}")
    base_events: list[dict[str, Any]] = []
    per_symbol: dict[str, dict[str, Any]] = {
        symbol: {
            "symbol": symbol, "clv_sum": 0.0, "forward_return_sum": 0.0,
            "long_selected_count": 0, "short_selected_count": 0,
            "long_selected_return_sum": 0.0, "short_selected_return_sum": 0.0,
            "gross_price_contribution_sum": 0.0, "funding_contribution_sum": 0.0,
        } for symbol in symbols
    }
    previous_weights: dict[str, float] = {}
    bucket_count = len(symbols) // BUCKET_DENOMINATOR
    for event_number, signal_index in enumerate(signal_indices, start=1):
        entry_index = signal_index + 1
        exit_index = signal_index + 1 + HOLD_DAYS
        signal_timestamp = common_times[signal_index]
        entry_timestamp = common_times[entry_index]
        exit_timestamp = common_times[exit_index]
        clv_by_symbol = {
            symbol: clv(
                aligned[symbol][signal_index]["high"],
                aligned[symbol][signal_index]["low"],
                aligned[symbol][signal_index]["close"],
            ) for symbol in symbols
        }
        long_symbols, short_symbols = choose_buckets(clv_by_symbol, bucket_count)
        weights = portfolio_weights(long_symbols, short_symbols)
        turnover = weight_turnover(previous_weights, weights, symbols)
        returns_by_symbol: dict[str, float] = {}
        funding_by_symbol: dict[str, float] = {}
        for symbol in symbols:
            entry_open = aligned[symbol][entry_index]["open"]
            exit_open = aligned[symbol][exit_index]["open"]
            returns_by_symbol[symbol] = exit_open / entry_open - 1.0
            funding_by_symbol[symbol] = _funding_sum(funding[symbol], entry_timestamp, exit_timestamp)
            per_symbol[symbol]["clv_sum"] += clv_by_symbol[symbol]
            per_symbol[symbol]["forward_return_sum"] += returns_by_symbol[symbol]
        price_pnl = sum(weights[symbol] * returns_by_symbol[symbol] for symbol in weights)
        funding_pnl = realized_funding_pnl(weights, funding_by_symbol)
        long_average = statistics.mean(returns_by_symbol[symbol] for symbol in long_symbols)
        short_average = statistics.mean(returns_by_symbol[symbol] for symbol in short_symbols)
        equal_weight_market_return = statistics.mean(returns_by_symbol.values())
        rank_ic = spearman(
            [clv_by_symbol[symbol] for symbol in symbols],
            [returns_by_symbol[symbol] for symbol in symbols],
        )
        for symbol, weight in weights.items():
            contribution = weight * returns_by_symbol[symbol]
            funding_contribution = -weight * funding_by_symbol[symbol]
            per_symbol[symbol]["gross_price_contribution_sum"] += contribution
            per_symbol[symbol]["funding_contribution_sum"] += funding_contribution
            if weight > 0:
                per_symbol[symbol]["long_selected_count"] += 1
                per_symbol[symbol]["long_selected_return_sum"] += returns_by_symbol[symbol]
            else:
                per_symbol[symbol]["short_selected_count"] += 1
                per_symbol[symbol]["short_selected_return_sum"] += returns_by_symbol[symbol]
        base_cost = turnover * (TAKER_FEE_PER_SIDE + BASE_SLIPPAGE_PER_SIDE)
        base_net = price_pnl + funding_pnl - base_cost
        base_events.append({
            "event": event_number,
            "signal_day_utc": date_text(utc_date(signal_timestamp)),
            "entry_open_utc": utc_text(entry_timestamp),
            "exit_open_utc": utc_text(exit_timestamp),
            "long_bucket_count": len(long_symbols),
            "short_bucket_count": len(short_symbols),
            "long_bucket_mean_return": long_average,
            "short_bucket_mean_return": short_average,
            "gross_top_minus_bottom_price_spread": price_pnl,
            "equal_weight_cohort_long_return": equal_weight_market_return,
            "rank_ic": rank_ic,
            "realized_funding_cashflow": funding_pnl,
            "turnover_initial_capital_multiple": turnover,
            "base_transaction_cost": base_cost,
            "base_net_pnl": base_net,
        })
        previous_weights = weights
    terminal_turnover = sum(abs(weight) for weight in previous_weights.values())
    base_events[-1]["terminal_flatten_turnover"] = terminal_turnover
    base_events[-1]["terminal_flatten_cost"] = terminal_turnover * (
        TAKER_FEE_PER_SIDE + BASE_SLIPPAGE_PER_SIDE
    )
    base_events[-1]["turnover_initial_capital_multiple"] += terminal_turnover
    base_events[-1]["base_transaction_cost"] += base_events[-1]["terminal_flatten_cost"]
    base_events[-1]["base_net_pnl"] -= base_events[-1]["terminal_flatten_cost"]

    split = EXPECTED_DEVELOPMENT_EVENTS
    if split != int(EXPECTED_EVENTS * 0.70):
        raise AssertionError("development/holdout split no longer matches preregistration")
    dev_events = base_events[:split]
    holdout_events = base_events[split:]
    first_holdout_signal = utc_date(common_times[signal_indices[split]])
    last_holdout_signal = utc_date(common_times[signal_indices[-1]])
    if date_text(first_holdout_signal) != prereg["chronological_assessment"]["holdout_first_signal_utc"]:
        raise ValueError("holdout first signal date differs from frozen preregistration")
    if date_text(last_holdout_signal) != prereg["chronological_assessment"]["holdout_last_signal_utc"]:
        raise ValueError("last signal date differs from frozen preregistration")

    def segment(events: list[dict[str, Any]], slippage_bps: float) -> dict[str, Any]:
        per_side = TAKER_FEE_PER_SIDE + slippage_bps / 10000.0
        pnl = [
            event["gross_top_minus_bottom_price_spread"] +
            event["realized_funding_cashflow"] -
            event["turnover_initial_capital_multiple"] * per_side
            for event in events
        ]
        metrics = performance_metrics(pnl)
        metrics.update({
            "mean_rank_ic": statistics.mean(event["rank_ic"] for event in events),
            "median_rank_ic": statistics.median(event["rank_ic"] for event in events),
            "positive_rank_ic_events": sum(event["rank_ic"] > 0 for event in events),
            "gross_turnover_initial_capital_multiple": sum(event["turnover_initial_capital_multiple"] for event in events),
            "transaction_cost_fraction_initial_capital": sum(
                event["turnover_initial_capital_multiple"] * per_side for event in events
            ),
            "realized_funding_cashflow_fraction_initial_capital": sum(
                event["realized_funding_cashflow"] for event in events
            ),
            "gross_price_spread_fraction_initial_capital": sum(
                event["gross_top_minus_bottom_price_spread"] for event in events
            ),
        })
        return metrics

    scenario_results: dict[str, Any] = {}
    for slippage_bps in SLIPPAGE_CASES_BPS:
        label = f"{slippage_bps:g}"
        scenario_results[label] = {
            "slippage_bps_per_side": slippage_bps,
            "full": segment(base_events, slippage_bps),
            "development": segment(dev_events, slippage_bps),
            "holdout": segment(holdout_events, slippage_bps),
        }
    base_holdout_pnl = [
        event["gross_top_minus_bottom_price_spread"] + event["realized_funding_cashflow"] -
        event["turnover_initial_capital_multiple"] * (TAKER_FEE_PER_SIDE + BASE_SLIPPAGE_PER_SIDE)
        for event in holdout_events
    ]
    holdout_ics = [event["rank_ic"] for event in holdout_events]
    net_ci = moving_block_bootstrap(base_holdout_pnl, "sum")
    ic_ci = moving_block_bootstrap(holdout_ics, "mean")
    base_holdout = scenario_results["5"]["holdout"]
    if ic_ci["ci_95_lower"] > 0 and base_holdout["total_return_additive_initial_capital"] > 0:
        disposition = "SUPPORTIVE_HYPOTHESIS_SPECIFIC_EVIDENCE"
    elif ic_ci["ci_95_upper"] <= 0:
        disposition = "NOT_SUPPORTED_BY_THIS_HOLDOUT"
    else:
        disposition = "INCONCLUSIVE_OR_PREDICTIVE_BUT_NOT_NET_PROFITABLE"

    symbol_rows = []
    for symbol in symbols:
        row = per_symbol[symbol]
        count = len(base_events)
        long_count = row["long_selected_count"]
        short_count = row["short_selected_count"]
        symbol_rows.append({
            "symbol": symbol,
            "events": count,
            "mean_clv": row["clv_sum"] / count,
            "mean_forward_3d_return": row["forward_return_sum"] / count,
            "long_selected_events": long_count,
            "short_selected_events": short_count,
            "mean_return_when_long_selected": (
                row["long_selected_return_sum"] / long_count if long_count else None
            ),
            "mean_return_when_short_selected": (
                row["short_selected_return_sum"] / short_count if short_count else None
            ),
            "gross_price_pnl_contribution": row["gross_price_contribution_sum"],
            "realized_funding_pnl_contribution": row["funding_contribution_sum"],
        })
    output = {
        "schema_version": 1,
        "experiment_id": STUDY_ID,
        "status": "COMPLETED_HISTORICAL_HYPOTHESIS_TEST",
        "disposition": disposition,
        "preregistration_sha256": sha256_file(PREREG_PATH),
        "script_sha256": sha256_file(Path(__file__)),
        "data": {
            "source_artifact_id": manifest["source_artifact"]["artifact_id"],
            "source_artifact_sha256": manifest["source_artifact"]["sha256"],
            "source_manifest_git_blob_sha1": "bc72e39ddf082af838c317861c5818d746b50ead",
            "candle_panel_sha256": manifest["panel_files"]["candles_panel.csv.gz"]["sha256"],
            "funding_panel_sha256": manifest["panel_files"]["funding_panel.csv.gz"]["sha256"],
            "symbols": len(symbols),
            "cohort_limitation": "Current-catalogue survivor cohort; not a complete or historically accepted MEXC universe.",
            "source_acceptance": "NOT_ESTABLISHED",
            "historical_universe_acceptance": "NOT_ESTABLISHED",
            "common_daily_start_utc": utc_text(common_times[funded_start_index]),
            "terminal_open_utc": utc_text(common_times[-1]),
            "common_daily_open_to_open_intervals": len(common_times) - 1 - funded_start_index,
            "funding": "Realized after settlement only; settlement availability/publication time is unknown.",
        },
        "design": {
            "feature": "CLV=(2*close-high-low)/(high-low), with CLV=0 for a zero-range candle",
            "target": "next-open to open three daily intervals later",
            "signals": len(base_events),
            "signal_every_days": SIGNAL_STEP_DAYS,
            "holding_period_days": HOLD_DAYS,
            "long_symbols_per_event": bucket_count,
            "short_symbols_per_event": bucket_count,
            "long_gross_exposure": LONG_GROSS,
            "short_gross_exposure": SHORT_GROSS,
            "total_gross_exposure": TARGET_GROSS,
            "development_events": len(dev_events),
            "holdout_events": len(holdout_events),
            "development_first_signal_utc": base_events[0]["signal_day_utc"],
            "development_last_signal_utc": dev_events[-1]["signal_day_utc"],
            "holdout_first_signal_utc": holdout_events[0]["signal_day_utc"],
            "holdout_last_signal_utc": holdout_events[-1]["signal_day_utc"],
            "holdout_terminal_open_utc": base_events[-1]["exit_open_utc"],
            "development_and_holdout_are_non_overlapping": True,
            "no_parameter_search": True,
            "prior_exposure_caveat": "The input observations were used in a prior 50-day trend-versus-HODL study. The final segment is a chronological hypothesis-specific holdout, not pristine untouched market data.",
        },
        "cost_model": {
            "taker_fee_bps_per_side": 8.0,
            "slippage_sensitivity_bps_per_side": list(SLIPPAGE_CASES_BPS),
            "base_slippage_bps_per_side": 5.0,
            "turnover_rule": "sum(abs(target weight - previous weight)); includes initial entry, every three-day rebalance and terminal flatten",
            "funding_notional_proxy": "signed fixed position weight times settlement rate, using entry-open notional",
            "portfolio_accounting": "additive fixed initial capital, not compounded",
        },
        "results_by_slippage_bps_per_side": scenario_results,
        "holdout_uncertainty": {
            "net_cumulative_pnl": net_ci,
            "mean_rank_ic": ic_ci,
            "bootstrap_is_descriptive_not_a_mandatory_workflow_gate": True,
        },
        "limits": [
            "The 256 symbols are selected from a current catalogue with data-quality filters and may be survivorship biased.",
            "Historical listing/delisting completeness and full MEXC universe acceptance are NOT_ESTABLISHED.",
            "The underlying data window was previously used in a separate strategy study; this is not pristine independent OOS history.",
            "Daily OHLC execution at the next UTC open is a historical price proxy, not a guaranteed fill.",
            "Fees and slippage are assumptions; order-book depth, market impact, margin and liquidation are not modelled.",
            "Funding timestamps indicate settlement events, not publication/availability; funding is included only after settlement as realized cash flow.",
            "P&L is additive on fixed initial capital; this is not a compounded account or live-trading simulation.",
        ],
        "events": base_events,
        "per_symbol": symbol_rows,
    }
    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / "RESULTS.json").write_text(json.dumps(output, sort_keys=True, indent=2) + "\n", encoding="utf-8")
    (output_dir / "RESULTS.md").write_text(render_markdown(output), encoding="utf-8")
    write_csv(output_dir / "EVENT_RESULTS.csv", base_events)
    write_csv(output_dir / "PER_SYMBOL_RESULTS.csv", symbol_rows)
    return output


def write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    if not rows:
        raise ValueError(f"cannot write an empty CSV: {path.name}")
    columns: list[str] = []
    seen: set[str] = set()
    for row in rows:
        for column in row:
            if column not in seen:
                seen.add(column)
                columns.append(column)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=columns, extrasaction="raise")
        writer.writeheader()
        writer.writerows(rows)


def render_markdown(result: dict[str, Any]) -> str:
    lines = [
        "# MEXC daily close-location pressure — historical hypothesis test",
        "",
        f"**Disposition: {result['disposition']}**",
        "",
        f"- Cohort: {result['data']['symbols']} current-catalogue MEXC USDT perpetuals; historical-universe acceptance is NOT_ESTABLISHED.",
        f"- Common funded daily window: {result['data']['common_daily_start_utc']} to terminal open {result['data']['terminal_open_utc']}.",
        f"- Events: {result['design']['signals']} non-overlapping three-day cross-sectional events.",
        f"- Development/holdout: {result['design']['development_events']}/{result['design']['holdout_events']} events.",
        f"- Holdout dates: {result['design']['holdout_first_signal_utc']} through {result['design']['holdout_last_signal_utc']}; final exit {result['design']['holdout_terminal_open_utc']}.",
        "",
        "> The source window was previously used in a separate 50-day trend-versus-HODL study. The final segment is a hypothesis-specific chronological holdout, not pristine independent OOS market history.",
        "",
        "## Base-case portfolio results",
        "",
        "| Segment | Events | Net additive return | Mean rank IC | Sharpe | Max drawdown | Turnover | Realized funding | Costs |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    base = result["results_by_slippage_bps_per_side"]["5"]
    for segment_name in ("full", "development", "holdout"):
        m = base[segment_name]
        lines.append(
            f"| {segment_name} | {m['events']} | {m['total_return_additive_initial_capital']:.2%} | "
            f"{m['mean_rank_ic']:.4f} | {m['sharpe_rf_zero'] if m['sharpe_rf_zero'] is not None else 'n/a'} | "
            f"{m['max_drawdown']:.2%} | {m['gross_turnover_initial_capital_multiple']:.2f}x | "
            f"{m['realized_funding_cashflow_fraction_initial_capital']:.2%} | "
            f"{m['transaction_cost_fraction_initial_capital']:.2%} |"
        )
    lines += [
        "",
        "## Holdout uncertainty (descriptive)",
        "",
        f"- Mean rank IC 95% block-bootstrap interval: [{result['holdout_uncertainty']['mean_rank_ic']['ci_95_lower']:.4f}, {result['holdout_uncertainty']['mean_rank_ic']['ci_95_upper']:.4f}].",
        f"- Cumulative net P&L 95% block-bootstrap interval: [{result['holdout_uncertainty']['net_cumulative_pnl']['ci_95_lower']:.2%}, {result['holdout_uncertainty']['net_cumulative_pnl']['ci_95_upper']:.2%}].",
        "",
        "## Slippage sensitivity",
        "",
        "| Slippage bp/side | Full net return | Development | Holdout |",
        "|---:|---:|---:|---:|",
    ]
    for bps, details in result["results_by_slippage_bps_per_side"].items():
        lines.append(
            f"| {bps} | {details['full']['total_return_additive_initial_capital']:.2%} | "
            f"{details['development']['total_return_additive_initial_capital']:.2%} | "
            f"{details['holdout']['total_return_additive_initial_capital']:.2%} |"
        )
    lines += [
        "",
        "## Interpretation",
        "",
        "The primary predictive statistic is the average cross-sectional Spearman rank IC. The top-minus-bottom portfolio is a secondary historical trading diagnostic after the stated realized funding and assumed costs. A predictive relationship does not establish a fully executable strategy.",
        "",
        "## Limitations",
        "",
    ]
    lines.extend(f"- {item}" for item in result["limits"])
    lines += ["", "Reproduce with: python3 research/mexc_clv_close_pressure.py", ""]
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", type=Path, default=DEFAULT_DATA)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()
    result = run_study(args.data_dir, args.output_dir)
    print(json.dumps({
        "experiment_id": result["experiment_id"],
        "disposition": result["disposition"],
        "events": result["design"]["signals"],
        "development_events": result["design"]["development_events"],
        "holdout_events": result["design"]["holdout_events"],
        "holdout_base_case": result["results_by_slippage_bps_per_side"]["5"]["holdout"],
        "holdout_uncertainty": result["holdout_uncertainty"],
    }, sort_keys=True, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
