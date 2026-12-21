#!/usr/bin/env python3
"""Compare intrablock rebalance cadences for the MEXC Sortino spread.

Signals and the selected long/short pair remain fixed within each H-day block.
Target inverse-volatility weights are restored every N days at an intervening
daily open. Between resets, position notionals drift naturally with prices.
Cadence 0 means no intrablock rebalance (the fixed-quantity baseline).
"""
from __future__ import annotations

import argparse
import csv
import gzip
import hashlib
import json
import math
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np

HERE = Path(__file__).resolve().parent
BASE_DIR = HERE.parent / "20261218-sortino-spread-matrix"
DAILY_DIR = HERE.parent / "20261219-sortino-daily-rebalance"
sys.path.insert(0, str(BASE_DIR))
import sortino_spread_matrix as base

EXPECTED_ARCHIVE_SHA256 = "eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de"
EXPECTED_BASELINE_GRID_SHA256 = "c0358202665e16342eae6c4660997dd97022bf7bc46f3e44c6193257fedfb9c6"
EXPECTED_DAILY_GRID_SHA256 = "b903f4670e84073c0c71d361385772f009a170283da9a2eb88df26039b68dcad"
CADENCES_DAYS = (0, 1, 2, 3, 5, 7, 14, 30, 60, 90, 180, 365)
NEW_CADENCES_DAYS = (2, 3, 5, 7, 14, 30, 60, 90, 180, 365)
MATCHED_PARAMETER_PAIRS = ((9, 83), (290, 262), (313, 124), (228, 310), (324, 188))
FIRST_SIGNAL_INDEX = base.FIRST_SIGNAL_INDEX
DAY_SECONDS = base.DAY_SECONDS
MIN_VALID_DAILY_OBSERVATIONS = base.MIN_VALID_DAILY_OBSERVATIONS
MIN_VALID_BLOCKS = base.MIN_VALID_BLOCKS


def _to_float(value: Any) -> float | None:
    if value is None or value == "":
        return None
    if isinstance(value, (int, float, np.number)):
        x = float(value)
        return x if not math.isnan(x) else None
    s = str(value).strip()
    if not s or s.lower() in ("nan", "none", "null"):
        return None
    if s in ("Infinity", "+Infinity", "inf", "+inf"):
        return math.inf
    if s in ("-Infinity", "-inf"):
        return -math.inf
    x = float(s)
    return x if not math.isnan(x) else None


def _delta(new: float | None, old: float | None) -> float | None:
    if new is None or old is None or not (math.isfinite(new) and math.isfinite(old)):
        return None
    return new - old


def _json_safe(value: Any) -> Any:
    if isinstance(value, dict):
        return {k: _json_safe(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_json_safe(v) for v in value]
    if isinstance(value, (float, np.floating)) and not math.isfinite(float(value)):
        return "Infinity" if float(value) > 0 else ("-Infinity" if float(value) < 0 else None)
    if isinstance(value, np.integer):
        return int(value)
    return value


def load_metric_map(path: Path) -> dict[tuple[int, int], dict[str, Any]]:
    opener = gzip.open if path.suffix == ".gz" else open
    result: dict[tuple[int, int], dict[str, Any]] = {}
    with opener(path, "rt", encoding="utf-8", newline="") as f:
        for raw in csv.DictReader(f):
            key = (int(raw["lookback_days"]), int(raw["holding_period_days"]))
            if key in result:
                raise ValueError(f"duplicate parameter pair in {path.name}: {key}")
            row = {
                "lookback_days": key[0],
                "holding_period_days": key[1],
                "status": raw.get("status", raw.get("oos_status", "")),
            }
            for field in (
                "sortino", "geometric_sortino", "cagr", "cumulative_return",
                "annualized_volatility", "max_drawdown", "arithmetic_sortino_diagnostic",
                "mean_daily_return", "win_rate", "valid_daily_observations",
                "valid_holding_blocks", "calendar_daily_coverage", "scheduled_holding_blocks",
                "scheduled_rebalance_blocks", "intrablock_rebalance_events",
                "gross_rebalance_turnover_to_nav", "mean_gross_turnover_per_rebalance",
                "max_gross_turnover_per_rebalance", "nav_exhausted", "stop_index",
            ):
                if field in raw:
                    if field == "nav_exhausted":
                        row[field] = str(raw[field]).lower() == "true"
                    else:
                        row[field] = _to_float(raw[field])
            if row.get("sortino") is None:
                row["sortino"] = row.get("geometric_sortino")
            result[key] = row
    if len(result) != 366 * 366:
        raise ValueError(f"{path.name} has {len(result)} rows; expected 133,956 unique pairs")
    return result


@base.njit(cache=True)
def _simulate_frequency_kernel(
    holding: int,
    frequency: int,
    long_idx: np.ndarray,
    short_idx: np.ndarray,
    long_vol: np.ndarray,
    short_vol: np.ndarray,
    open_prices: np.ndarray,
    inverse_mask: np.ndarray,
    start_index: int,
    n_days: int,
):
    """Accelerated variable-cadence simulator with drifting between resets."""
    daily = np.full(n_days, np.nan, dtype=np.float64)
    turnover_daily = np.full(n_days, np.nan, dtype=np.float64)
    valid_blocks = 0
    invalid_blocks = 0
    no_signal_blocks = 0
    zero_vol_blocks = 0
    entry_missing_blocks = 0
    scheduled_blocks = 0
    rebalance_events = 0
    gross_turnover = 0.0
    max_daily_turnover = 0.0
    stopped_due_gap = False
    nav_exhausted = False
    stop_index = -1
    t = start_index

    while t + 2 < n_days:
        j = t - start_index
        scheduled_blocks += 1
        entry = t + 1
        end = t + holding + 1
        if end > n_days - 1:
            end = n_days - 1

        li = long_idx[j]
        si = short_idx[j]
        if li < 0 or si < 0:
            no_signal_blocks += 1
            for d in range(entry + 1, end + 1):
                daily[d] = 0.0
            t += holding
            continue

        vl = long_vol[j]
        vs = short_vol[j]
        if not (math.isfinite(vl) and math.isfinite(vs) and vl > 0.0 and vs > 0.0):
            zero_vol_blocks += 1
            for d in range(entry + 1, end + 1):
                daily[d] = 0.0
            t += holding
            continue

        ep_l = open_prices[li, entry]
        ep_s = open_prices[si, entry]
        if not (math.isfinite(ep_l) and math.isfinite(ep_s) and ep_l > 0.0 and ep_s > 0.0):
            entry_missing_blocks += 1
            for d in range(entry + 1, end + 1):
                daily[d] = 0.0
            t += holding
            continue

        inv_l = 1.0 / vl
        inv_s = 1.0 / vs
        denom = inv_l + inv_s
        target_l = inv_l / denom
        target_s = inv_s / denom
        current_l = target_l
        current_s = target_s
        block_gap = False

        for d in range(entry + 1, end + 1):
            prior_l = open_prices[li, d - 1]
            price_l = open_prices[li, d]
            prior_s = open_prices[si, d - 1]
            price_s = open_prices[si, d]
            if not (math.isfinite(prior_l) and math.isfinite(price_l)
                    and math.isfinite(prior_s) and math.isfinite(price_s)
                    and prior_l > 0.0 and price_l > 0.0
                    and prior_s > 0.0 and price_s > 0.0):
                block_gap = True
                stopped_due_gap = True
                stop_index = d
                invalid_blocks += 1
                break

            r_l = price_l / prior_l - 1.0
            r_s = price_s / prior_s - 1.0
            portfolio_return = current_l * r_l - current_s * r_s
            if portfolio_return <= -1.0:
                daily[d] = -1.0
                nav_exhausted = True
                stop_index = d
                for later in range(d + 1, n_days):
                    daily[later] = 0.0
                valid_blocks += 1
                break

            daily[d] = portfolio_return
            nav_factor = 1.0 + portfolio_return
            mark_l = 1.0 if inverse_mask[li] else (1.0 + r_l)
            mark_s = 1.0 if inverse_mask[si] else (1.0 + r_s)
            drift_l = current_l * mark_l / nav_factor
            drift_s = current_s * mark_s / nav_factor

            # Cadence is measured from the block entry open. Rebalance only
            # after N complete daily return intervals and never at block expiry.
            do_rebalance = (
                frequency > 0 and d < end and ((d - entry) % frequency == 0)
            )
            if do_rebalance:
                turnover = abs(target_l - drift_l) + abs(target_s - drift_s)
                turnover_daily[d] = turnover
                gross_turnover += turnover
                rebalance_events += 1
                if turnover > max_daily_turnover:
                    max_daily_turnover = turnover
                current_l = target_l
                current_s = target_s
            else:
                current_l = drift_l
                current_s = drift_s

        if nav_exhausted or block_gap:
            break

        valid_blocks += 1
        t += holding

    observed = int(np.isfinite(daily).sum())
    return (
        daily, turnover_daily, valid_blocks, invalid_blocks, no_signal_blocks,
        zero_vol_blocks, entry_missing_blocks, scheduled_blocks, rebalance_events,
        gross_turnover, max_daily_turnover, stopped_due_gap, nav_exhausted,
        stop_index, observed,
    )


def simulate_reference(
    holding: int,
    frequency: int,
    dates: np.ndarray,
    long_idx: np.ndarray,
    short_idx: np.ndarray,
    long_vol: np.ndarray,
    short_vol: np.ndarray,
    open_prices: np.ndarray,
    inverse_mask: np.ndarray,
    symbols: list[str],
    start_index: int,
    n_days: int,
) -> tuple[dict[str, Any], np.ndarray, np.ndarray, list[dict[str, Any]]]:
    """Independent scalar accounting implementation for the requested cadence."""
    daily = np.full(n_days, np.nan, dtype=np.float64)
    turnover_daily = np.full(n_days, np.nan, dtype=np.float64)
    ledger: list[dict[str, Any]] = []
    valid_blocks = invalid_blocks = no_signal_blocks = zero_vol_blocks = 0
    entry_missing_blocks = scheduled_blocks = rebalance_events = 0
    gross_turnover = max_daily_turnover = 0.0
    stopped_due_gap = nav_exhausted = False
    stop_index: int | None = None
    portfolio_nav = 1.0
    t = start_index

    while t + 2 < n_days:
        j = t - start_index
        entry = t + 1
        end = min(t + holding + 1, n_days - 1)
        scheduled_blocks += 1
        li, si = int(long_idx[j]), int(short_idx[j])
        record: dict[str, Any] = {
            "signal_date_index": t,
            "entry_date_index": entry,
            "exit_or_mark_date_index": end,
            "holding_days_planned": holding,
            "entry_portfolio_nav_index": portfolio_nav,
        }

        if li < 0 or si < 0:
            no_signal_blocks += 1
            daily[entry + 1:end + 1] = 0.0
            record["status"] = "NO_TWO_ELIGIBLE_CONTRACTS_CASH"
            ledger.append(record)
            t += holding
            continue

        vl, vs = float(long_vol[j]), float(short_vol[j])
        if not (math.isfinite(vl) and math.isfinite(vs) and vl > 0.0 and vs > 0.0):
            zero_vol_blocks += 1
            daily[entry + 1:end + 1] = 0.0
            record["status"] = "ZERO_OR_INVALID_SELECTED_VOLATILITY_CASH"
            ledger.append(record)
            t += holding
            continue

        ep_l, ep_s = float(open_prices[li, entry]), float(open_prices[si, entry])
        if not (math.isfinite(ep_l) and math.isfinite(ep_s) and ep_l > 0.0 and ep_s > 0.0):
            entry_missing_blocks += 1
            daily[entry + 1:end + 1] = 0.0
            record["status"] = "ENTRY_PRICE_MISSING_CASH_NO_REPLACEMENT"
            ledger.append(record)
            t += holding
            continue

        inv_l, inv_s = 1.0 / vl, 1.0 / vs
        denom = inv_l + inv_s
        target_l, target_s = inv_l / denom, inv_s / denom
        current_l, current_s = target_l, target_s
        block_nav_start = portfolio_nav
        block_turnover = 0.0
        block_events = 0
        block_status = "COMPLETE"
        block_gap = False

        for day in range(entry + 1, end + 1):
            prior_l, px_l = float(open_prices[li, day - 1]), float(open_prices[li, day])
            prior_s, px_s = float(open_prices[si, day - 1]), float(open_prices[si, day])
            if not all(math.isfinite(x) and x > 0.0 for x in (prior_l, px_l, prior_s, px_s)):
                stopped_due_gap = True
                stop_index = day
                invalid_blocks += 1
                block_status = "STOPPED_AT_FIRST_UNMEASURABLE_PRICE_GAP"
                block_gap = True
                break

            r_l, r_s = px_l / prior_l - 1.0, px_s / prior_s - 1.0
            day_return = current_l * r_l - current_s * r_s
            if day_return <= -1.0:
                daily[day] = -1.0
                nav_exhausted = True
                stop_index = day
                block_status = "NAV_EXHAUSTED"
                portfolio_nav = 0.0
                for later in range(day + 1, n_days):
                    daily[later] = 0.0
                break

            daily[day] = day_return
            portfolio_nav *= 1.0 + day_return
            nav_factor = 1.0 + day_return
            mark_l = 1.0 if inverse_mask[li] else (1.0 + r_l)
            mark_s = 1.0 if inverse_mask[si] else (1.0 + r_s)
            drift_l = current_l * mark_l / nav_factor
            drift_s = current_s * mark_s / nav_factor

            do_rebalance = (
                frequency > 0 and day < end and ((day - entry) % frequency == 0)
            )
            if do_rebalance:
                turnover = abs(target_l - drift_l) + abs(target_s - drift_s)
                turnover_daily[day] = turnover
                gross_turnover += turnover
                block_turnover += turnover
                rebalance_events += 1
                block_events += 1
                max_daily_turnover = max(max_daily_turnover, turnover)
                current_l, current_s = target_l, target_s
            else:
                current_l, current_s = drift_l, drift_s

        if block_gap:
            pass
        elif not nav_exhausted:
            valid_blocks += 1

        record.update({
            "status": block_status,
            "long_symbol": symbols[li],
            "short_symbol": symbols[si],
            "long_weight_target": target_l,
            "short_weight_target": target_s,
            "entry_gross_exposure_to_nav": 1.0,
            "holding_days_observed": max(0, (
                stop_index - entry - 1 if block_gap and stop_index is not None
                else stop_index - entry if nav_exhausted and stop_index is not None
                else end - entry
            )),
            "intrablock_rebalance_events": block_events,
            "intrablock_gross_turnover_to_nav": block_turnover,
            "ending_portfolio_nav_index": portfolio_nav,
            "block_portfolio_return": portfolio_nav / block_nav_start - 1.0 if block_nav_start > 0 else None,
        })
        ledger.append(record)

        if nav_exhausted or block_gap:
            break
        t += holding

    observed = int(np.isfinite(daily).sum())
    scheduled_days = max(0, n_days - start_index - 2)
    coverage = observed / scheduled_days if scheduled_days else 0.0
    metrics = base._metrics(daily)
    if nav_exhausted and observed >= MIN_VALID_DAILY_OBSERVATIONS and valid_blocks >= 1:
        status = "NAV_EXHAUSTED"
    elif stopped_due_gap and observed >= MIN_VALID_DAILY_OBSERVATIONS and valid_blocks >= MIN_VALID_BLOCKS:
        status = "COMPUTED_PARTIAL"
    elif observed < MIN_VALID_DAILY_OBSERVATIONS or valid_blocks < MIN_VALID_BLOCKS or metrics["sortino"] is None:
        status = "INSUFFICIENT_HISTORY_OR_COVERAGE"
    elif stopped_due_gap:
        status = "INSUFFICIENT_HISTORY_OR_GAP"
    else:
        status = "COMPUTED"

    stats = {
        "status": status,
        **metrics,
        "valid_holding_blocks": valid_blocks,
        "invalid_holding_blocks": invalid_blocks,
        "no_signal_blocks": no_signal_blocks,
        "zero_or_invalid_volatility_blocks": zero_vol_blocks,
        "entry_missing_blocks": entry_missing_blocks,
        "scheduled_holding_blocks": scheduled_blocks,
        "intrablock_rebalance_events": rebalance_events,
        "gross_rebalance_turnover_to_nav": gross_turnover,
        "mean_gross_turnover_per_rebalance": gross_turnover / rebalance_events if rebalance_events else 0.0,
        "max_gross_turnover_per_rebalance": max_daily_turnover,
        "calendar_daily_coverage": coverage,
        "stopped_due_data_gap": stopped_due_gap,
        "nav_exhausted": nav_exhausted,
        "stop_index": stop_index,
    }
    return stats, daily, turnover_daily, ledger


def _rank_key(row: dict[str, Any]):
    score = _to_float(row.get("sortino"))
    if score is None:
        return (1, 0.0, int(row["lookback_days"]), int(row["holding_period_days"]))
    return (0, -score, int(row["lookback_days"]), int(row["holding_period_days"]))


def _eligible(row: dict[str, Any]) -> bool:
    return (
        row.get("status") in ("COMPUTED", "COMPUTED_PARTIAL")
        and int(_to_float(row.get("valid_daily_observations")) or 0) >= MIN_VALID_DAILY_OBSERVATIONS
        and int(_to_float(row.get("valid_holding_blocks")) or 0) >= MIN_VALID_BLOCKS
        and _to_float(row.get("sortino")) is not None
    )


def _normalize_source_row(raw: dict[str, Any], frequency: int,
                          baseline: dict[str, Any], daily_ref: dict[str, Any]) -> dict[str, Any]:
    row = {
        "lookback_days": raw["lookback_days"],
        "holding_period_days": raw["holding_period_days"],
        "frequency_days": frequency,
        "status": raw.get("status", ""),
    }
    for field in (
        "sortino", "cagr", "cumulative_return", "annualized_volatility",
        "max_drawdown", "arithmetic_sortino_diagnostic", "mean_daily_return",
        "win_rate", "valid_daily_observations", "valid_holding_blocks",
        "calendar_daily_coverage", "intrablock_rebalance_events",
        "gross_rebalance_turnover_to_nav", "mean_gross_turnover_per_rebalance",
        "max_gross_turnover_per_rebalance", "nav_exhausted", "stop_index",
    ):
        if frequency == 0 and field in (
            "intrablock_rebalance_events", "gross_rebalance_turnover_to_nav",
            "mean_gross_turnover_per_rebalance", "max_gross_turnover_per_rebalance",
        ):
            row[field] = 0
        else:
            row[field] = raw.get(field)
    row["baseline_status"] = baseline.get("status")
    for field in ("sortino", "cagr", "cumulative_return", "annualized_volatility", "max_drawdown"):
        row["baseline_" + field] = baseline.get(field)
        row["daily_" + field] = daily_ref.get(field)
    row["daily_sortino"] = daily_ref.get("sortino")
    row["delta_sortino_vs_fixed_quantity"] = _delta(_to_float(row["sortino"]), _to_float(row["baseline_sortino"]))
    row["delta_cagr_vs_fixed_quantity"] = _delta(_to_float(row["cagr"]), _to_float(row["baseline_cagr"]))
    row["delta_cumulative_return_vs_fixed_quantity"] = _delta(_to_float(row["cumulative_return"]), _to_float(row["baseline_cumulative_return"]))
    row["delta_annualized_volatility_vs_fixed_quantity"] = _delta(_to_float(row["annualized_volatility"]), _to_float(row["baseline_annualized_volatility"]))
    row["delta_max_drawdown_vs_fixed_quantity"] = _delta(_to_float(row["max_drawdown"]), _to_float(row["baseline_max_drawdown"]))
    row["delta_sortino_vs_daily"] = _delta(_to_float(row["sortino"]), _to_float(row["daily_sortino"]))
    return row


def _write_curve(path: Path, daily: np.ndarray, first_day: int) -> None:
    nav = 1.0
    with path.open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["date_utc", "daily_spread_return", "equity_index", "observation_status"])
        for day in range(first_day, len(daily)):
            value = daily[day]
            date = datetime.fromtimestamp(1609459200 + day * DAY_SECONDS, timezone.utc).strftime("%Y-%m-%d")
            if math.isfinite(float(value)):
                nav *= 1.0 + float(value)
                w.writerow([date, f"{value:.17g}", f"{nav:.17g}", "OBSERVED"])
            else:
                w.writerow([date, "", "", "UNMEASURABLE_AFTER_STOP_OR_MISSING"])


def run(archive: Path, output_dir: Path) -> dict[str, Any]:
    archive_sha = hashlib.sha256(archive.read_bytes()).hexdigest()
    if archive_sha != EXPECTED_ARCHIVE_SHA256:
        raise ValueError(f"pinned archive SHA-256 mismatch: {archive_sha}")
    baseline_grid = BASE_DIR / "GRID_RESULTS.csv.gz"
    daily_grid = DAILY_DIR / "DAILY_REBALANCED_GRID_RESULTS.csv.gz"
    baseline_sha = hashlib.sha256(baseline_grid.read_bytes()).hexdigest()
    daily_sha = hashlib.sha256(daily_grid.read_bytes()).hexdigest()
    if baseline_sha != EXPECTED_BASELINE_GRID_SHA256:
        raise ValueError(f"baseline full-grid hash mismatch: {baseline_sha}")
    if daily_sha != EXPECTED_DAILY_GRID_SHA256:
        raise ValueError(f"daily-rebalanced full-grid hash mismatch: {daily_sha}")

    baseline_rows = load_metric_map(baseline_grid)
    daily_rows = load_metric_map(daily_grid)
    symbols, instruments, opens, closes, meta = base.load_archive(archive)
    inverse = meta["inverse_mask"]
    close_returns = base._returns(closes, inverse)
    prefixes = base._prepare_prefixes(close_returns)
    start_index = FIRST_SIGNAL_INDEX
    n_days = opens.shape[1]
    scheduled_days = max(0, n_days - start_index - 2)

    output_dir.mkdir(parents=True, exist_ok=True)
    frequency_summaries: list[dict[str, Any]] = []
    matched_rows: list[dict[str, Any]] = []
    top_rows: list[dict[str, Any]] = []
    output_inventory: dict[str, dict[str, Any]] = {}

    for frequency in CADENCES_DAYS:
        source_rows: dict[tuple[int, int], dict[str, Any]] = {}

        if frequency == 0:
            for pair, raw in baseline_rows.items():
                source_rows[pair] = _normalize_source_row(raw, frequency, raw, daily_rows[pair])
        elif frequency == 1:
            for pair, raw in daily_rows.items():
                source_rows[pair] = _normalize_source_row(raw, frequency, baseline_rows[pair], raw)
        else:
            results: list[dict[str, Any]] = []
            status_counts: Counter[str] = Counter()
            for lookback in range(1, 367):
                dates, li, si, lv, sv, lscore, sscore = base._signal_for_lookback(
                    lookback, close_returns, symbols, start_index, prefixes
                )
                for holding in range(1, 367):
                    (daily, turnover_daily, valid_blocks, invalid_blocks, no_signal_blocks,
                     zero_vol_blocks, entry_missing_blocks, scheduled_blocks, events,
                     turnover, max_turnover, stopped_gap, nav_exhausted, stop_index,
                     observed) = _simulate_frequency_kernel(
                        holding, frequency, li, si, lv, sv, opens, inverse, start_index, n_days
                    )
                    metrics = base._metrics(daily)
                    coverage = observed / scheduled_days if scheduled_days else 0.0
                    if nav_exhausted and observed >= MIN_VALID_DAILY_OBSERVATIONS and valid_blocks >= 1:
                        status = "NAV_EXHAUSTED"
                    elif stopped_gap and observed >= MIN_VALID_DAILY_OBSERVATIONS and valid_blocks >= MIN_VALID_BLOCKS:
                        status = "COMPUTED_PARTIAL"
                    elif observed < MIN_VALID_DAILY_OBSERVATIONS or valid_blocks < MIN_VALID_BLOCKS or metrics["sortino"] is None:
                        status = "INSUFFICIENT_HISTORY_OR_COVERAGE"
                    elif stopped_gap:
                        status = "INSUFFICIENT_HISTORY_OR_GAP"
                    else:
                        status = "COMPUTED"

                    pair = (lookback, holding)
                    baseline_row = baseline_rows[pair]
                    daily_row = daily_rows[pair]
                    row = {
                        "lookback_days": lookback,
                        "holding_period_days": holding,
                        "frequency_days": frequency,
                        "status": status,
                        **metrics,
                        "valid_holding_blocks": int(valid_blocks),
                        "invalid_holding_blocks": int(invalid_blocks),
                        "no_signal_blocks": int(no_signal_blocks),
                        "zero_or_invalid_volatility_blocks": int(zero_vol_blocks),
                        "entry_missing_blocks": int(entry_missing_blocks),
                        "scheduled_holding_blocks": int(scheduled_blocks),
                        "intrablock_rebalance_events": int(events),
                        "gross_rebalance_turnover_to_nav": float(turnover),
                        "mean_gross_turnover_per_rebalance": float(turnover / events) if events else 0.0,
                        "max_gross_turnover_per_rebalance": float(max_turnover),
                        "calendar_daily_coverage": float(coverage),
                        "nav_exhausted": bool(nav_exhausted),
                        "stop_index": int(stop_index) if stop_index >= 0 else None,
                        "baseline_status": baseline_row.get("status", ""),
                        "baseline_sortino": _to_float(baseline_row.get("sortino")),
                        "baseline_cagr": _to_float(baseline_row.get("cagr")),
                        "baseline_cumulative_return": _to_float(baseline_row.get("cumulative_return")),
                        "baseline_annualized_volatility": _to_float(baseline_row.get("annualized_volatility")),
                        "baseline_max_drawdown": _to_float(baseline_row.get("max_drawdown")),
                        "daily_sortino": _to_float(daily_row.get("sortino")),
                        "daily_cagr": _to_float(daily_row.get("cagr")),
                        "daily_cumulative_return": _to_float(daily_row.get("cumulative_return")),
                        "daily_annualized_volatility": _to_float(daily_row.get("annualized_volatility")),
                        "daily_max_drawdown": _to_float(daily_row.get("max_drawdown")),
                    }
                    row["delta_sortino_vs_fixed_quantity"] = _delta(_to_float(row["sortino"]), row["baseline_sortino"])
                    row["delta_cagr_vs_fixed_quantity"] = _delta(_to_float(row["cagr"]), row["baseline_cagr"])
                    row["delta_cumulative_return_vs_fixed_quantity"] = _delta(_to_float(row["cumulative_return"]), row["baseline_cumulative_return"])
                    row["delta_annualized_volatility_vs_fixed_quantity"] = _delta(_to_float(row["annualized_volatility"]), row["baseline_annualized_volatility"])
                    row["delta_max_drawdown_vs_fixed_quantity"] = _delta(_to_float(row["max_drawdown"]), row["baseline_max_drawdown"])
                    row["delta_sortino_vs_daily"] = _delta(_to_float(row["sortino"]), row["daily_sortino"])
                    results.append(row)
                    status_counts[status] += 1

            results.sort(key=_rank_key)
            evidence = [r for r in results if _eligible(r)]
            if not evidence:
                raise RuntimeError(f"no evidence-eligible rows at {frequency}-day cadence")
            for rank, row in enumerate(evidence, start=1):
                row["rank_evidence_eligible"] = rank
            evidence_ids = {(r["lookback_days"], r["holding_period_days"]) for r in evidence}
            for row in results:
                if (row["lookback_days"], row["holding_period_days"]) not in evidence_ids:
                    row["rank_evidence_eligible"] = ""
            for rank, row in enumerate((r for r in results if _to_float(r.get("sortino")) is not None), start=1):
                row["rank_all_defined"] = rank
            for row in results:
                row.setdefault("rank_all_defined", "")

            frequency_dir = output_dir / f"frequency-{frequency:03d}d"
            frequency_dir.mkdir(parents=True, exist_ok=True)
            grid_path = frequency_dir / "GRID_RESULTS.csv.gz"
            columns = list(results[0].keys())
            with gzip.open(grid_path, "wt", encoding="utf-8", newline="", compresslevel=9) as f:
                w = csv.DictWriter(f, fieldnames=columns)
                w.writeheader()
                w.writerows(results)
            top_path = frequency_dir / "TOP_100_ELIGIBLE.csv"
            with top_path.open("w", encoding="utf-8", newline="") as f:
                w = csv.DictWriter(f, fieldnames=columns)
                w.writeheader()
                w.writerows(evidence[:100])
            unique_pairs = {(r["lookback_days"], r["holding_period_days"]) for r in results}
            if len(results) != 133956 or len(unique_pairs) != 133956:
                raise AssertionError(f"{frequency}-day grid is not a complete 366x366 Cartesian product")

            # Reconstruct the best path independently with the scalar reference.
            best = evidence[0]
            dates, li, si, lv, sv, lscore, sscore = base._signal_for_lookback(
                int(best["lookback_days"]), close_returns, symbols, start_index, prefixes
            )
            reference_metrics, reference_daily, reference_turnover, reference_ledger = simulate_reference(
                frequency=frequency, holding=int(best["holding_period_days"]), dates=dates,
                long_idx=li, short_idx=si, long_vol=lv, short_vol=sv, open_prices=opens,
                inverse_mask=inverse, symbols=symbols, start_index=start_index, n_days=n_days,
            )
            accelerated = _simulate_frequency_kernel(
                int(best["holding_period_days"]), frequency, li, si, lv, sv,
                opens, inverse, start_index, n_days
            )
            if not np.allclose(accelerated[0], reference_daily, equal_nan=True, atol=1e-12, rtol=1e-12):
                raise AssertionError(f"{frequency}-day scalar reference curve mismatch")
            if not np.allclose(accelerated[1], reference_turnover, equal_nan=True, atol=1e-12, rtol=1e-12):
                raise AssertionError(f"{frequency}-day scalar reference turnover mismatch")
            if int(reference_metrics["valid_daily_observations"]) != int(best["valid_daily_observations"]):
                raise AssertionError(f"{frequency}-day reference observation count mismatch")
            delta_sortino = _delta(_to_float(reference_metrics["sortino"]), _to_float(best["sortino"]))
            if delta_sortino is not None and abs(delta_sortino) > 1e-10:
                raise AssertionError(f"{frequency}-day reference Sortino mismatch")

            curve_path = frequency_dir / "BEST_EQUITY_CURVE.csv"
            _write_curve(curve_path, reference_daily, start_index + 2)
            turnover_path = frequency_dir / "BEST_TURNOVER.csv"
            with turnover_path.open("w", encoding="utf-8", newline="") as f:
                w = csv.writer(f)
                w.writerow(["date_utc", "gross_turnover_as_fraction_of_post_return_nav"])
                for day, value in enumerate(reference_turnover):
                    if math.isfinite(float(value)):
                        date = datetime.fromtimestamp(1609459200 + day * DAY_SECONDS, timezone.utc).strftime("%Y-%m-%d")
                        w.writerow([date, f"{value:.17g}"])
            ledger_path = frequency_dir / "BEST_BLOCK_LEDGER.csv"
            ledger_fields = sorted({key for row in reference_ledger for key in row})
            with ledger_path.open("w", encoding="utf-8", newline="") as f:
                w = csv.DictWriter(f, fieldnames=ledger_fields)
                w.writeheader()
                w.writerows(reference_ledger)

            for artifact in (grid_path, top_path, curve_path, turnover_path, ledger_path):
                output_inventory[str(artifact.relative_to(output_dir))] = {
                    "bytes": artifact.stat().st_size,
                    "sha256": hashlib.sha256(artifact.read_bytes()).hexdigest(),
                }
            source_rows = {(int(r["lookback_days"]), int(r["holding_period_days"])): r for r in results}

        source_rows_list = list(source_rows.values())
        source_rows_list.sort(key=_rank_key)
        evidence = [r for r in source_rows_list if _eligible(r)]
        if not evidence:
            raise RuntimeError(f"no eligible row in {frequency}-day cadence")
        best = evidence[0]
        top_rows.extend([{**r, "frequency_days": frequency} for r in evidence[:100]])

        if frequency in (0, 1):
            best_pair = (int(best["lookback_days"]), int(best["holding_period_days"]))
            baseline_row = baseline_rows[best_pair]
            daily_row = daily_rows[best_pair]
            row_for_best = _normalize_source_row(best, frequency, baseline_row, daily_row)
        else:
            row_for_best = best

        summary = {
            "frequency_days": frequency,
            "label": "no intrablock rebalance" if frequency == 0 else f"every {frequency} day(s)",
            "best": {
                key: row_for_best.get(key) for key in (
                    "lookback_days", "holding_period_days", "sortino", "cagr",
                    "cumulative_return", "annualized_volatility", "max_drawdown",
                    "valid_daily_observations", "valid_holding_blocks",
                    "intrablock_rebalance_events", "gross_rebalance_turnover_to_nav",
                    "baseline_sortino", "delta_sortino_vs_fixed_quantity",
                    "delta_sortino_vs_daily",
                )
            },
            "eligible_count": len(evidence),
            "status_counts": dict(Counter(str(r.get("status", "")) for r in source_rows_list)),
            "source": (
                "reused permanent fixed-quantity baseline grid" if frequency == 0
                else "reused verified daily-rebalanced grid" if frequency == 1
                else f"computed full {frequency}-day cadence grid"
            ),
        }
        frequency_summaries.append(summary)

        for lb, hp in MATCHED_PARAMETER_PAIRS:
            pair = (lb, hp)
            if pair not in source_rows:
                raise AssertionError(f"missing matched pair {pair} at frequency {frequency}")
            candidate = source_rows[pair]
            matched_rows.append({
                "frequency_days": frequency,
                "lookback_days": lb,
                "holding_period_days": hp,
                "status": candidate.get("status"),
                "sortino": candidate.get("sortino"),
                "cagr": candidate.get("cagr"),
                "cumulative_return": candidate.get("cumulative_return"),
                "annualized_volatility": candidate.get("annualized_volatility"),
                "max_drawdown": candidate.get("max_drawdown"),
                "intrablock_rebalance_events": candidate.get("intrablock_rebalance_events", 0),
                "gross_rebalance_turnover_to_nav": candidate.get("gross_rebalance_turnover_to_nav", 0.0),
                "delta_sortino_vs_fixed_quantity": candidate.get("delta_sortino_vs_fixed_quantity"),
                "delta_sortino_vs_daily": candidate.get("delta_sortino_vs_daily"),
                "valid_daily_observations": candidate.get("valid_daily_observations"),
                "valid_holding_blocks": candidate.get("valid_holding_blocks"),
            })

    summary_path = output_dir / "FREQUENCY_COMPARISON.csv"
    summary_columns = [
        "frequency_days", "label", "lookback_days", "holding_period_days", "sortino",
        "cagr", "cumulative_return", "annualized_volatility", "max_drawdown",
        "valid_daily_observations", "valid_holding_blocks", "intrablock_rebalance_events",
        "gross_rebalance_turnover_to_nav", "baseline_sortino", "delta_sortino_vs_fixed_quantity",
        "delta_sortino_vs_daily", "eligible_count", "source",
    ]
    with summary_path.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=summary_columns)
        w.writeheader()
        for item in frequency_summaries:
            best = item["best"]
            w.writerow({
                "frequency_days": item["frequency_days"], "label": item["label"],
                **best, "eligible_count": item["eligible_count"], "source": item["source"],
            })

    matched_path = output_dir / "MATCHED_PARAMETER_FREQUENCY_COMPARISON.csv"
    matched_columns = list(matched_rows[0].keys())
    with matched_path.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=matched_columns)
        w.writeheader()
        w.writerows(matched_rows)

    top_path = output_dir / "TOP_100_PER_FREQUENCY.csv"
    top_columns = sorted({key for row in top_rows for key in row})
    with top_path.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=top_columns)
        w.writeheader()
        w.writerows(top_rows)
    for artifact in (summary_path, matched_path, top_path):
        output_inventory[artifact.name] = {
            "bytes": artifact.stat().st_size,
            "sha256": hashlib.sha256(artifact.read_bytes()).hexdigest(),
        }

    qa = {
        "validation": "PASS",
        "experiment_id": "20261219-sortino-rebalance-frequency",
        "cadences_days": list(CADENCES_DAYS),
        "newly_computed_cadences_days": list(NEW_CADENCES_DAYS),
        "grid_rows_per_cadence": 133956,
        "verified_perpetuals": len(symbols),
        "archive_sha256": archive_sha,
        "baseline_grid_sha256": baseline_sha,
        "daily_grid_sha256": daily_sha,
        "baseline_reuse_verified": True,
        "daily_reuse_verified": True,
        "matched_parameter_pairs": [list(x) for x in MATCHED_PARAMETER_PAIRS],
        "frequency_summaries": frequency_summaries,
        "outputs": output_inventory,
    }
    qa_path = output_dir / "QA.json"
    qa_path.write_text(json.dumps(_json_safe(qa), indent=2, sort_keys=True) + "\n", encoding="utf-8")

    report = [
        "# MEXC Sortino spread — rebalance frequency comparison",
        "",
        "**Disposition:** descriptive same-sample sensitivity analysis; not validated or executable trading alpha.",
        "",
        "## Protocol",
        "",
        "The comparison tests no intrablock rebalance (0), daily (1), and 2, 3, 5, 7, 14, 30, 60, 90, 180 and 365-day target-weight reset cadences. Signals and the selected pair remain fixed within each scheduled holding block. Entry inverse-volatility target weights are held until the next rebalance event; between events, long and short notionals drift naturally with their own contract price behavior. At an event, both legs are reset to their original target weights of then-current NAV. Pair selection is still refreshed only at scheduled holding-period expiry.",
        "",
        "Cadence 0 reuses the permanent fixed-quantity baseline grid; cadence 1 reuses the already validated daily-rebalanced grid. Both are hash-checked and are not recomputed. The other cadences are evaluated across the complete 366 × 366 lookback/holding grid using the same pinned MEXC archive.",
        "",
        "## Frequency leaders",
        "",
        "| Intrablock cadence | Best lookback / holding | Sortino | CAGR | Max drawdown | Turnover / NAV |",
        "|---:|---:|---:|---:|---:|---:|",
    ]
    for item in frequency_summaries:
        b = item["best"]
        report.append(
            f"| {item['label']} | {b.get('lookback_days')} / {b.get('holding_period_days')} | "
            f"{b.get('sortino')} | {b.get('cagr')} | {b.get('max_drawdown')} | "
            f"{b.get('gross_rebalance_turnover_to_nav')} |"
        )
    report.extend([
        "",
        "Leaders are independently optimized for lookback/holding parameters at each cadence. They are descriptive and carry substantial same-sample multiple-testing bias. Use MATCHED_PARAMETER_FREQUENCY_COMPARISON.csv for the more controlled comparison of cadence effects at identical parameter pairs.",
        "",
        "## Turnover interpretation",
        "",
        "Turnover counts intrablock target-weight resets only, measured as the sum of absolute changes in long and short gross quote notional divided by post-return NAV. Scheduled pair close/reselection turnover at holding-period expiry is not included. Linear contracts' marked notionals scale with price; inverse contracts' fixed-face quote notionals do not. Turnover is not converted into costs because spread, fees, slippage and market impact are unavailable in the pinned input.",
        "",
        "## Evidence limits",
        "",
        "All variants use the same historical sample previously explored by the baseline and daily-rebalance studies. The optimal parameter pair and cadence are selected on this same sample, causing substantial multiple-testing and selection bias. These results are not pristine OOS, nested walk-forward or independent confirmation. Funding, fees, spread, slippage, market impact, borrow/financing, collateral conversion, actual exchange margin tiers and liquidation mechanics are excluded. High-turnover variants may be materially worse after costs.",
        "",
        "## Files",
        "",
        "- frequency-NNNd/GRID_RESULTS.csv.gz: complete 133,956-row result grid per newly computed cadence.",
        "- frequency-NNNd/TOP_100_ELIGIBLE.csv: top 100 evidence-eligible configurations per new cadence.",
        "- frequency-NNNd/BEST_EQUITY_CURVE.csv, BEST_TURNOVER.csv, BEST_BLOCK_LEDGER.csv: best path and turnover/position diagnostics.",
        "- FREQUENCY_COMPARISON.csv: best configuration at each cadence, including paired baseline and daily deltas.",
        "- MATCHED_PARAMETER_FREQUENCY_COMPARISON.csv: frequency comparison at the same five parameter pairs.",
        "- TOP_100_PER_FREQUENCY.csv: combined top-100 leaderboards.",
        "- QA.json: source hashes, complete-grid counts and generated-file hashes.",
        "",
        "The previous baseline and daily-rebalance experiments remain unchanged.",
    ])
    report_path = output_dir / "RESULTS.md"
    report_path.write_text("\n".join(report) + "\n", encoding="utf-8")
    output_inventory[report_path.name] = {
        "bytes": report_path.stat().st_size,
        "sha256": hashlib.sha256(report_path.read_bytes()).hexdigest(),
    }
    qa["outputs"] = output_inventory
    qa_path.write_text(json.dumps(_json_safe(qa), indent=2, sort_keys=True) + "\n", encoding="utf-8")

    results_json = {
        "experiment_id": "20261219-sortino-rebalance-frequency",
        "cadences_days": list(CADENCES_DAYS),
        "newly_computed_cadences_days": list(NEW_CADENCES_DAYS),
        "frequency_summaries": frequency_summaries,
        "matched_parameter_pairs": [list(x) for x in MATCHED_PARAMETER_PAIRS],
        "archive_sha256": archive_sha,
        "baseline_grid_sha256": baseline_sha,
        "daily_grid_sha256": daily_sha,
        "claim_class": "same_sample_rebalance_frequency_sensitivity_not_validated_trading_alpha",
    }
    results_json_path = output_dir / "RESULTS.json"
    results_json_path.write_text(
        json.dumps(_json_safe(results_json), indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    output_inventory[results_json_path.name] = {
        "bytes": results_json_path.stat().st_size,
        "sha256": hashlib.sha256(results_json_path.read_bytes()).hexdigest(),
    }
    qa["outputs"] = output_inventory
    qa_path.write_text(json.dumps(_json_safe(qa), indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return results_json


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--archive", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, default=HERE)
    args = parser.parse_args()
    result = run(args.archive, args.output_dir)
    print(json.dumps(_json_safe({
        "experiment_id": result["experiment_id"],
        "cadences_days": result["cadences_days"],
        "frequency_summaries": result["frequency_summaries"],
    }), indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
