"""Daily Supertrend overlay on the existing extreme-gainer/loser event rows.

This module deliberately consumes the parent tracker's already-frozen event rows.
It does not rank symbols, change holding horizons, or alter parent tracker outputs.
"""
from __future__ import annotations

import csv
import json
import math
from pathlib import Path
from typing import Any

import numpy as np

ATR_PERIOD = 10
ATR_MULTIPLIER = 3.0
BLOCK_DAYS = 30
BOOTSTRAP_REPS = 5000
BOOTSTRAP_SEED = 20261217
NO_TRADE_STATUSES = {"NO_POST_EVENT_FLIP", "FLIP_TOO_LATE_FOR_HORIZON"}
KNOWN_OUTCOME_STATUSES = NO_TRADE_STATUSES | {"TRADE"}


def calculate_supertrend_direction(
    high: np.ndarray,
    low: np.ndarray,
    close: np.ndarray,
    period: int = ATR_PERIOD,
    multiplier: float = ATR_MULTIPLIER,
) -> np.ndarray:
    """Return +1 bullish, -1 bearish and 0 during warm-up or data gaps.

    ATR is Wilder RMA, seeded with the SMA of the first period true ranges in
    each contiguous run of valid daily bars. A gap resets all indicator state.
    The initial ATR-ready state is bearish and is not considered a flip.
    """
    high = np.asarray(high, dtype=np.float64)
    low = np.asarray(low, dtype=np.float64)
    close = np.asarray(close, dtype=np.float64)
    if high.ndim != 1 or low.shape != high.shape or close.shape != high.shape:
        raise ValueError("high, low and close must be aligned one-dimensional arrays")
    if period < 2 or not math.isfinite(multiplier) or multiplier <= 0:
        raise ValueError("invalid Supertrend parameters")

    result = np.zeros(len(close), dtype=np.int8)
    valid = (
        np.isfinite(high) & np.isfinite(low) & np.isfinite(close)
        & (high > 0) & (low > 0) & (close > 0)
        & (high >= low) & (high >= close) & (low <= close)
    )
    cursor = 0
    while cursor < len(close):
        while cursor < len(close) and not valid[cursor]:
            cursor += 1
        start = cursor
        while cursor < len(close) and valid[cursor]:
            cursor += 1
        stop = cursor
        count = stop - start
        if count < period:
            continue

        run_high = high[start:stop]
        run_low = low[start:stop]
        run_close = close[start:stop]
        true_range = np.empty(count, dtype=np.float64)
        true_range[0] = run_high[0] - run_low[0]
        if count > 1:
            true_range[1:] = np.maximum.reduce((
                run_high[1:] - run_low[1:],
                np.abs(run_high[1:] - run_close[:-1]),
                np.abs(run_low[1:] - run_close[:-1]),
            ))

        atr = np.full(count, np.nan, dtype=np.float64)
        first_ready = period - 1
        atr[first_ready] = float(np.mean(true_range[:period]))
        for offset in range(period, count):
            atr[offset] = (
                atr[offset - 1] * (period - 1) + true_range[offset]
            ) / period

        midpoint = (run_high + run_low) / 2.0
        final_upper = float(midpoint[first_ready] + multiplier * atr[first_ready])
        final_lower = float(midpoint[first_ready] - multiplier * atr[first_ready])
        trend = -1
        result[start + first_ready] = trend

        for offset in range(first_ready + 1, count):
            previous_close = float(run_close[offset - 1])
            basic_upper = float(midpoint[offset] + multiplier * atr[offset])
            basic_lower = float(midpoint[offset] - multiplier * atr[offset])
            next_upper = (
                basic_upper
                if basic_upper < final_upper or previous_close > final_upper
                else final_upper
            )
            next_lower = (
                basic_lower
                if basic_lower > final_lower or previous_close < final_lower
                else final_lower
            )
            if trend == -1:
                trend = 1 if run_close[offset] > next_upper else -1
            else:
                trend = -1 if run_close[offset] < next_lower else 1
            final_upper = next_upper
            final_lower = next_lower
            result[start + offset] = trend

    return result


def _horizon_bounds(
    open_prices: np.ndarray,
    observed_indices: np.ndarray,
    signal_index: int,
    horizon: int,
) -> tuple[int, int] | None:
    position = int(np.searchsorted(observed_indices, signal_index, side="right"))
    if horizon < 1 or position + horizon >= len(observed_indices):
        return None
    entry_index = int(observed_indices[position])
    cap_index = int(observed_indices[position + horizon])
    entry = float(open_prices[entry_index])
    cap = float(open_prices[cap_index])
    if not (math.isfinite(entry) and math.isfinite(cap) and entry > 0 and cap > 0):
        return None
    return position, cap_index


def simulate_directional_event(
    open_prices: np.ndarray,
    observed_indices: np.ndarray,
    direction: np.ndarray,
    dates: np.ndarray,
    signal_index: int,
    horizon: int,
    target_direction: int,
) -> dict[str, Any]:
    """Enter on the first fresh target flip and exit at opposite flip or H cap."""
    if target_direction not in (-1, 1):
        raise ValueError("target direction must be -1 or +1")
    if not (0 <= signal_index < len(direction)):
        raise ValueError("signal index is outside the indicator array")

    result: dict[str, Any] = {
        "status": "",
        "trend_at_event": int(direction[signal_index]),
        "entry_flip_ts": None,
        "entry_ts": None,
        "exit_flip_ts": None,
        "exit_ts": None,
        "exit_reason": "",
        "entry_price": None,
        "exit_price": None,
        "return": None,
        "entry_delay_observed_bars": None,
        "held_observed_intervals": None,
        "elapsed_hours": None,
    }
    bounds = _horizon_bounds(open_prices, observed_indices, signal_index, horizon)
    if bounds is None:
        result["status"] = "HORIZON_ENDPOINT_UNAVAILABLE"
        return result

    base_entry_position, cap_index = bounds
    entry_flip_index = None
    entry_position = None
    too_late = False

    for index in range(max(1, signal_index), cap_index):
        if direction[index - 1] == -target_direction and direction[index] == target_direction:
            candidate_position = int(np.searchsorted(observed_indices, index, side="right"))
            if candidate_position < len(observed_indices):
                candidate_index = int(observed_indices[candidate_position])
                if candidate_index < cap_index:
                    entry_flip_index = index
                    entry_position = candidate_position
                    break
            too_late = True
            break

    if entry_flip_index is None or entry_position is None:
        result["status"] = (
            "FLIP_TOO_LATE_FOR_HORIZON" if too_late else "NO_POST_EVENT_FLIP"
        )
        return result

    entry_index = int(observed_indices[entry_position])
    entry_price = float(open_prices[entry_index])
    if not (math.isfinite(entry_price) and entry_price > 0):
        result["status"] = "INVALID_ENTRY_PRICE"
        return result

    exit_flip_index = None
    exit_index = cap_index
    exit_reason = "HORIZON_CAP"
    for index in range(max(1, entry_index), cap_index):
        if direction[index - 1] == target_direction and direction[index] == -target_direction:
            candidate_position = int(np.searchsorted(observed_indices, index, side="right"))
            if candidate_position < len(observed_indices):
                candidate_index = int(observed_indices[candidate_position])
                if entry_index < candidate_index <= cap_index:
                    exit_flip_index = index
                    exit_index = candidate_index
                    exit_reason = "OPPOSITE_SUPERTREND_FLIP"
                    break

    exit_price = float(open_prices[exit_index])
    if not (math.isfinite(exit_price) and exit_price > 0):
        result["status"] = "INVALID_EXIT_PRICE"
        return result

    price_return = exit_price / entry_price - 1.0
    signed_return = price_return if target_direction > 0 else -price_return
    exit_position = int(np.searchsorted(observed_indices, exit_index))
    result.update({
        "status": "TRADE",
        "entry_flip_ts": int(dates[entry_flip_index]),
        "entry_ts": int(dates[entry_index]),
        "exit_flip_ts": int(dates[exit_flip_index]) if exit_flip_index is not None else None,
        "exit_ts": int(dates[exit_index]),
        "exit_reason": exit_reason,
        "entry_price": entry_price,
        "exit_price": exit_price,
        "return": float(signed_return),
        "entry_delay_observed_bars": int(entry_position - base_entry_position),
        "held_observed_intervals": int(exit_position - entry_position),
        "elapsed_hours": float((int(dates[exit_index]) - int(dates[entry_index])) / 3600.0),
    })
    return result


def _distribution(values: list[float | None]) -> dict[str, Any]:
    array = np.asarray(
        [np.nan if value is None else float(value) for value in values],
        dtype=np.float64,
    )
    array = array[np.isfinite(array)]
    if not len(array):
        return {
            "n": 0, "mean": None, "median": None, "q05": None, "q95": None,
            "positive_fraction": None, "std": None,
        }
    return {
        "n": int(len(array)),
        "mean": float(np.mean(array)),
        "median": float(np.median(array)),
        "q05": float(np.quantile(array, 0.05)),
        "q95": float(np.quantile(array, 0.95)),
        "positive_fraction": float(np.mean(array > 0)),
        "std": float(np.std(array, ddof=1)) if len(array) > 1 else 0.0,
    }


def _block_bootstrap(values: list[float | None], rng: np.random.Generator) -> dict[str, Any]:
    array = np.asarray(
        [np.nan if value is None else float(value) for value in values],
        dtype=np.float64,
    )
    valid = array[np.isfinite(array)]
    if not len(valid):
        return {
            "n": 0, "mean": None, "median": None, "ci95": [None, None],
            "p_two_sided": None, "positive_fraction": None,
        }
    n = len(array)
    blocks = int(math.ceil(n / BLOCK_DAYS))
    offsets = np.arange(BLOCK_DAYS, dtype=np.int64)
    samples = np.full(BOOTSTRAP_REPS, np.nan, dtype=np.float64)
    for start in range(0, BOOTSTRAP_REPS, 500):
        stop = min(BOOTSTRAP_REPS, start + 500)
        starts = rng.integers(0, n, size=(stop - start, blocks), dtype=np.int64)
        indices = ((starts[:, :, None] + offsets[None, None, :]) % n).reshape(
            stop - start, -1
        )[:, :n]
        selected = array[indices]
        finite = np.isfinite(selected)
        counts = finite.sum(axis=1)
        totals = np.where(finite, selected, 0.0).sum(axis=1)
        usable = counts > 0
        samples[start:stop][usable] = totals[usable] / counts[usable]
    samples = samples[np.isfinite(samples)]
    if not len(samples):
        raise RuntimeError("block bootstrap produced no valid replication")
    p_value = min(
        1.0,
        2.0 * min(float(np.mean(samples <= 0)), float(np.mean(samples >= 0))),
    )
    return {
        "n": int(len(valid)),
        "mean": float(np.mean(valid)),
        "median": float(np.median(valid)),
        "ci95": [float(x) for x in np.quantile(samples, [0.025, 0.975])],
        "p_two_sided": p_value,
        "positive_fraction": float(np.mean(valid > 0)),
    }


def _holm_adjust(p_values: list[float | None]) -> list[float | None]:
    valid = [
        (index, float(value))
        for index, value in enumerate(p_values)
        if value is not None and math.isfinite(float(value))
    ]
    ordered = sorted(valid, key=lambda pair: pair[1])
    adjusted: list[float | None] = [None] * len(p_values)
    running = 0.0
    for rank, (original_index, p_value) in enumerate(ordered):
        running = max(running, min(1.0, (len(ordered) - rank) * p_value))
        adjusted[original_index] = running
    return adjusted


def _write_csv(path: Path, fields: list[str], rows: list[dict[str, Any]]) -> None:
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(
            handle, fieldnames=fields, extrasaction="raise", lineterminator="\n"
        )
        writer.writeheader()
        for row in rows:
            writer.writerow({field: row.get(field) for field in fields})


def _trade_fields(side: str, horizon: int) -> list[str]:
    return [
        f"{side}_h{horizon}_{field}"
        for field in (
            "status", "trend_at_event", "entry_flip_ts", "entry_ts",
            "exit_flip_ts", "exit_ts", "exit_reason", "entry_price",
            "exit_price", "return", "entry_delay_observed_bars",
            "held_observed_intervals", "elapsed_hours",
        )
    ]


def _store_trade(
    row: dict[str, Any], side: str, horizon: int, trade: dict[str, Any]
) -> None:
    for key, value in trade.items():
        row[f"{side}_h{horizon}_{key}"] = value


def build_supertrend_overlay(
    output_dir: Path,
    dates: np.ndarray,
    opens: np.ndarray,
    highs: np.ndarray,
    lows: np.ndarray,
    closes: np.ndarray,
    symbols: list[str],
    observed: list[np.ndarray],
    event_rows: dict[int, list[dict[str, Any]]],
    formation_windows: tuple[int, ...],
    forward_horizons: tuple[int, ...],
) -> dict[str, Any]:
    """Build the full event-conditioned overlay without modifying parent event rows."""
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    dates = np.asarray(dates, dtype=np.int64)
    expected_shape = (len(dates), len(symbols))
    if any(np.asarray(matrix).shape != expected_shape for matrix in (opens, highs, lows, closes)):
        raise ValueError("OHLC matrices do not match dates and symbols")
    if len(observed) != len(symbols):
        raise ValueError("observed-index list does not match symbol universe")

    direction = np.zeros(expected_shape, dtype=np.int8)
    for symbol_index in range(len(symbols)):
        direction[:, symbol_index] = calculate_supertrend_direction(
            highs[:, symbol_index], lows[:, symbol_index], closes[:, symbol_index]
        )

    symbol_index = {symbol: index for index, symbol in enumerate(symbols)}
    ledger_rows: dict[int, list[dict[str, Any]]] = {}
    summary_rows: list[dict[str, Any]] = []
    rng = np.random.default_rng(BOOTSTRAP_SEED)
    p_values: list[float | None] = []
    p_keys: list[tuple[int, int]] = []

    for formation in formation_windows:
        formation_rows: list[dict[str, Any]] = []
        for event in event_rows[formation]:
            signal_ts = int(event["signal_ts"])
            signal_index = int(np.searchsorted(dates, signal_ts))
            if signal_index >= len(dates) or int(dates[signal_index]) != signal_ts:
                raise ValueError(f"event signal timestamp is not in daily calendar: {signal_ts}")
            gain_symbol = str(event["top_gainer_symbol"])
            lose_symbol = str(event["top_loser_symbol"])
            if gain_symbol not in symbol_index or lose_symbol not in symbol_index:
                raise ValueError("parent tracker event references a symbol outside the cohort")
            gain_index = symbol_index[gain_symbol]
            lose_index = symbol_index[lose_symbol]
            row: dict[str, Any] = {
                "signal_date": event["signal_date"],
                "signal_ts": signal_ts,
                "formation_window": int(formation),
                "rankable_breadth": int(event["rankable_breadth"]),
                "top_gainer_symbol": gain_symbol,
                "top_loser_symbol": lose_symbol,
                "top_gainer_formation_return": event.get("top_gainer_formation_return"),
                "top_loser_formation_return": event.get("top_loser_formation_return"),
            }

            for horizon in forward_horizons:
                gain_trade = simulate_directional_event(
                    opens[:, gain_index], observed[gain_index],
                    direction[:, gain_index], dates, signal_index, horizon, 1,
                )
                lose_trade = simulate_directional_event(
                    opens[:, lose_index], observed[lose_index],
                    direction[:, lose_index], dates, signal_index, horizon, -1,
                )
                _store_trade(row, "gainer", horizon, gain_trade)
                _store_trade(row, "loser", horizon, lose_trade)

                gain_passive = event.get(f"gainer_h{horizon}_return")
                lose_passive = event.get(f"loser_h{horizon}_return")
                statuses_known = (
                    gain_trade["status"] in KNOWN_OUTCOME_STATUSES
                    and lose_trade["status"] in KNOWN_OUTCOME_STATUSES
                )
                pair_available = (
                    gain_passive is not None and lose_passive is not None and statuses_known
                )
                row[f"pair_available_h{horizon}"] = int(pair_available)
                if pair_available:
                    gain_active = float(gain_trade["return"]) if gain_trade["status"] == "TRADE" else 0.0
                    lose_active = float(lose_trade["return"]) if lose_trade["status"] == "TRADE" else 0.0
                    row[f"supertrend_pair_h{horizon}_return"] = 0.5 * (gain_active + lose_active)
                    row[f"passive_pair_h{horizon}_return"] = 0.5 * (
                        float(gain_passive) - float(lose_passive)
                    )
                    row[f"incremental_h{horizon}_return"] = (
                        row[f"supertrend_pair_h{horizon}_return"]
                        - row[f"passive_pair_h{horizon}_return"]
                    )
                else:
                    row[f"supertrend_pair_h{horizon}_return"] = None
                    row[f"passive_pair_h{horizon}_return"] = None
                    row[f"incremental_h{horizon}_return"] = None

            formation_rows.append(row)
        ledger_rows[formation] = formation_rows

    for formation in formation_windows:
        rows = ledger_rows[formation]
        for horizon in forward_horizons:
            gain_trades = [row for row in rows if row[f"gainer_h{horizon}_status"] == "TRADE"]
            lose_trades = [row for row in rows if row[f"loser_h{horizon}_status"] == "TRADE"]
            gain_known = [row for row in rows if row[f"gainer_h{horizon}_status"] in KNOWN_OUTCOME_STATUSES]
            lose_known = [row for row in rows if row[f"loser_h{horizon}_status"] in KNOWN_OUTCOME_STATUSES]
            paired = [row for row in rows if row[f"pair_available_h{horizon}"] == 1]

            gain_return = [float(row[f"gainer_h{horizon}_return"]) for row in gain_trades]
            lose_return = [float(row[f"loser_h{horizon}_return"]) for row in lose_trades]
            gain_duration = [float(row[f"gainer_h{horizon}_held_observed_intervals"]) for row in gain_trades]
            lose_duration = [float(row[f"loser_h{horizon}_held_observed_intervals"]) for row in lose_trades]
            strategy_pair = [float(row[f"supertrend_pair_h{horizon}_return"]) for row in paired]
            passive_pair = [float(row[f"passive_pair_h{horizon}_return"]) for row in paired]
            delta_by_event = [
                float(row[f"incremental_h{horizon}_return"])
                if row[f"pair_available_h{horizon}"] == 1 else None
                for row in rows
            ]
            delta_stats = _block_bootstrap(delta_by_event, rng)
            p_values.append(delta_stats["p_two_sided"])
            p_keys.append((formation, horizon))

            gain_stats = _distribution(gain_return)
            lose_stats = _distribution(lose_return)
            strategy_stats = _distribution(strategy_pair)
            passive_stats = _distribution(passive_pair)
            summary_rows.append({
                "formation_window": int(formation),
                "forward_horizon": int(horizon),
                "event_n": len(rows),
                "gainer_horizon_known_n": len(gain_known),
                "loser_horizon_known_n": len(lose_known),
                "gainer_trade_n": len(gain_trades),
                "loser_trade_n": len(lose_trades),
                "gainer_entry_rate": len(gain_trades) / len(gain_known) if gain_known else None,
                "loser_entry_rate": len(lose_trades) / len(lose_known) if lose_known else None,
                "pair_n": len(paired),
                "supertrend_pair_mean": strategy_stats["mean"],
                "supertrend_pair_median": strategy_stats["median"],
                "supertrend_pair_positive_fraction": strategy_stats["positive_fraction"],
                "passive_pair_mean": passive_stats["mean"],
                "incremental_mean": delta_stats["mean"],
                "incremental_median": delta_stats["median"],
                "incremental_ci95_low": delta_stats["ci95"][0],
                "incremental_ci95_high": delta_stats["ci95"][1],
                "incremental_bootstrap_p": delta_stats["p_two_sided"],
                "incremental_holm_p": None,
                "gainer_trade_mean": gain_stats["mean"],
                "gainer_trade_median": gain_stats["median"],
                "gainer_trade_win_rate": gain_stats["positive_fraction"],
                "gainer_mean_held_intervals": float(np.mean(gain_duration)) if gain_duration else None,
                "loser_trade_mean": lose_stats["mean"],
                "loser_trade_median": lose_stats["median"],
                "loser_trade_win_rate": lose_stats["positive_fraction"],
                "loser_mean_held_intervals": float(np.mean(lose_duration)) if lose_duration else None,
            })

    adjusted = _holm_adjust(p_values)
    for key, value in zip(p_keys, adjusted):
        for row in summary_rows:
            if (row["formation_window"], row["forward_horizon"]) == key:
                row["incremental_holm_p"] = value
                break

    fields = [
        "signal_date", "signal_ts", "formation_window", "rankable_breadth",
        "top_gainer_symbol", "top_loser_symbol",
        "top_gainer_formation_return", "top_loser_formation_return",
    ]
    for horizon in forward_horizons:
        fields.extend(_trade_fields("gainer", horizon))
        fields.extend(_trade_fields("loser", horizon))
        fields.extend([
            f"pair_available_h{horizon}",
            f"supertrend_pair_h{horizon}_return",
            f"passive_pair_h{horizon}_return",
            f"incremental_h{horizon}_return",
        ])

    ledger_info: dict[str, dict[str, Any]] = {}
    for formation in formation_windows:
        name = f"EVENT_LEDGER_L{formation:02d}.csv"
        _write_csv(output_dir / name, fields, ledger_rows[formation])
        ledger_info[str(formation)] = {"path": name, "rows": len(ledger_rows[formation])}
    summary_fields = list(summary_rows[0].keys()) if summary_rows else []
    _write_csv(output_dir / "SUMMARY_36_CELLS.csv", summary_fields, summary_rows)

    result = {
        "schema_version": 1,
        "experiment_id": "20261217-supertrend-extreme-gainer-continuation",
        "disposition": "TEST_COMPLETED_DESCRIPTIVE",
        "claim_class": "event_conditioned_supertrend_overlay_not_predictive_alpha_or_executable_strategy",
        "design": {
            "timeframe": "1D UTC",
            "atr_period": ATR_PERIOD,
            "atr_multiplier": ATR_MULTIPLIER,
            "price_source": "HL2",
            "atr": "True Range; Wilder RMA alpha 1/10; first ATR is SMA of 10 true ranges",
            "warmup": "10 contiguous valid daily bars; reset after every missing calendar-daily bar",
            "initial_direction": "bearish at first ATR-ready bar; initialization is not a flip",
            "long_entry": "first fresh bearish-to-bullish flip at/after event signal close; next observed daily open",
            "short_entry": "first fresh bullish-to-bearish flip at/after event signal close; next observed daily open",
            "long_instruments": "selected top gainer only",
            "short_instruments": "selected top loser only",
            "exit": "first opposite Supertrend flip after entry; next observed daily open",
            "time_stop": "same event-specific H-observed-interval endpoint as the existing tracker",
            "no_entry": "already-aligned trend state is not an entry; no fresh post-event flip leaves that leg in cash",
            "pair_weights": {"gainer_long": 0.5, "loser_short": 0.5},
            "long_return": "exit_open / entry_open - 1",
            "short_return": "1 - exit_open / entry_open",
            "pyramiding": "disabled",
            "costs": "gross price-only; fees, slippage, funding, spread, depth and market impact are not established",
            "inference": {
                "primary_comparison": "Supertrend-managed 50/50 event pair minus passive 50/50 gainer-long/loser-short pair",
                "bootstrap": "circular moving-block bootstrap on the full date-aligned event sequence",
                "block_observations": BLOCK_DAYS,
                "replications": BOOTSTRAP_REPS,
                "seed": BOOTSTRAP_SEED,
                "multiplicity": "Holm across all 36 formation/horizon cells",
            },
        },
        "sample": {
            "events_total": sum(len(ledger_rows[key]) for key in formation_windows),
            "events_by_formation": {str(key): len(ledger_rows[key]) for key in formation_windows},
            "summary_cells": len(summary_rows),
        },
        "source": {
            "exchange": "MEXC Futures",
            "archive_sha256": "eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de",
            "source_acceptance": "NOT_ESTABLISHED",
            "historical_universe_acceptance": "NOT_ESTABLISHED",
            "input_timeframe": "daily only; no intraday bars or resampling",
        },
        "event_ledgers": ledger_info,
        "summary_36_cells": "SUMMARY_36_CELLS.csv",
        "results": summary_rows,
        "interpretation": [
            "The original six formation windows, six holding horizons and event identities are unchanged.",
            "No new MEXC requests or external data are used; the pinned archive contains daily OHLCV only.",
            "The later exploratory period is not an untouched holdout.",
            "This is event-conditioned historical research, not a forward simulation, executable backtest or alpha-promotion claim.",
        ],
    }
    (output_dir / "RESULTS.json").write_text(
        json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )

    markdown = [
        "# Supertrend overlay on the multi-window extreme gainer/loser tracker",
        "",
        "**Disposition:** TEST_COMPLETED_DESCRIPTIVE  ",
        "**Claim class:** event-conditioned indicator overlay; not predictive alpha or an executable strategy.",
        "",
        "## Frozen rules",
        "",
        "- Daily UTC OHLCV only; ATR(10), Wilder RMA, multiplier 3.0, HL2.",
        "- ATR warm-up requires 10 consecutive valid daily bars; every missing daily bar resets ATR and Supertrend state.",
        "- Initial direction is bearish when ATR first becomes available; initialization does not count as a flip.",
        "- Selected top gainers may enter long only on a fresh bearish-to-bullish flip; selected top losers may enter short only on a fresh bullish-to-bearish flip.",
        "- A flip is known at its daily close; execution is at the next observed daily open. Existing aligned state alone is not an entry.",
        "- Exit at the next observed open after the first opposite confirmed flip, or at the existing event-specific H-interval open if that occurs first.",
        "- Each leg receives 50% of paired notional. An untriggered leg remains cash at zero return. No pyramiding.",
        "- Returns are gross price-only. Fees, slippage, funding, spread, depth and market impact are unavailable and not imputed.",
        "",
        "## Full 36-cell overlay",
        "",
        "Returns and intervals are percentages. Entry rate is conditional on a valid parent-tracker horizon endpoint.",
        "",
        "| Formation | Horizon | Gainer entries | Loser entries | Pair n | ST pair mean | Passive pair mean | Incremental mean | Incremental 95% interval | Holm p |",
        "|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    percentage = lambda value: "—" if value is None else f"{100.0 * float(value):.2f}%"
    for row in summary_rows:
        ci = (
            f"[{percentage(row['incremental_ci95_low'])}, "
            f"{percentage(row['incremental_ci95_high'])}]"
        )
        gain_rate = "—" if row["gainer_entry_rate"] is None else f"{row['gainer_entry_rate']:.1%}"
        lose_rate = "—" if row["loser_entry_rate"] is None else f"{row['loser_entry_rate']:.1%}"
        holm_text = "—" if row["incremental_holm_p"] is None else f"{row['incremental_holm_p']:.4f}"
        markdown.append(
            f"| {row['formation_window']} | {row['forward_horizon']} | "
            f"{row['gainer_trade_n']:,} ({gain_rate}) | "
            f"{row['loser_trade_n']:,} ({lose_rate}) | {row['pair_n']:,} | "
            f"{percentage(row['supertrend_pair_mean'])} | "
            f"{percentage(row['passive_pair_mean'])} | "
            f"{percentage(row['incremental_mean'])} | {ci} | {holm_text} |"
        )
    markdown.extend([
        "",
        "## Interpretation",
        "",
        "The paired comparison is Supertrend-managed 50/50 event-pair return minus passive 50/50 gainer-long/loser-short return on the same event dates with valid parent horizon endpoints. No-entry legs remain cash and contribute zero; missing endpoints remain unavailable.",
        "The 36-cell Holm adjustment controls the fixed formation/horizon comparison family. Conditional leg statistics and participation rates must be read alongside pair returns because entry may be delayed or absent.",
        "Events overlap and selected symbols repeat; the ledgers are event-level observations, not a capital-constrained portfolio. No fees, slippage, funding, market impact or executable capacity are established.",
        "The parent tracker's later exploratory period is not an untouched holdout. Source and historical-universe acceptance remain NOT_ESTABLISHED. No validated/promotable trading alpha is established.",
        "",
    ])
    (output_dir / "RESULTS.md").write_text("\n".join(markdown), encoding="utf-8")
    return {
        "status": "PASS",
        "event_count": result["sample"]["events_total"],
        "summary_cells": len(summary_rows),
        "atr_period": ATR_PERIOD,
        "atr_multiplier": ATR_MULTIPLIER,
    }
