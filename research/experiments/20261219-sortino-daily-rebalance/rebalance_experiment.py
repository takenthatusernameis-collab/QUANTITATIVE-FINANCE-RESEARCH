#!/usr/bin/env python3
"""Daily target-weight rebalance sensitivity for the MEXC Sortino spread.

The original strategy selects one long and one short at each H-day boundary,
then holds fixed quantities until the next boundary. This variant keeps that
same selected pair and entry inverse-volatility weights for the whole block,
but resets both legs to those target weights of current NAV at each intervening
daily open. No daily signal reselection is performed.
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
sys.path.insert(0, str(BASE_DIR))
import sortino_spread_matrix as base

EXPECTED_ARCHIVE_SHA256 = "eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de"
EXPECTED_BASELINE_GRID_SHA256 = "501bc5ac85e89dfcfe4c1d2c1dfdf04e134e83719867dd46f1b2e70c64d7be4f"
FIRST_SIGNAL_INDEX = base.FIRST_SIGNAL_INDEX
DAY_SECONDS = base.DAY_SECONDS
MIN_VALID_DAILY_OBSERVATIONS = base.MIN_VALID_DAILY_OBSERVATIONS
MIN_VALID_BLOCKS = base.MIN_VALID_BLOCKS


@base.njit(cache=True)
def _simulate_daily_rebalanced_kernel(
    holding: int,
    long_idx: np.ndarray,
    short_idx: np.ndarray,
    long_vol: np.ndarray,
    short_vol: np.ndarray,
    open_prices: np.ndarray,
    inverse_mask: np.ndarray,
    start_index: int,
    n_days: int,
):
    daily = np.full(n_days, np.nan, dtype=np.float64)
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

        entry_long = open_prices[li, entry]
        entry_short = open_prices[si, entry]
        if not (math.isfinite(entry_long) and math.isfinite(entry_short)
                and entry_long > 0.0 and entry_short > 0.0):
            entry_missing_blocks += 1
            for d in range(entry + 1, end + 1):
                daily[d] = 0.0
            t += holding
            continue

        inv_long = 1.0 / vl
        inv_short = 1.0 / vs
        denom = inv_long + inv_short
        w_long = inv_long / denom
        w_short = inv_short / denom

        block_gap = False
        for d in range(entry + 1, end + 1):
            prior_long = open_prices[li, d - 1]
            current_long = open_prices[li, d]
            prior_short = open_prices[si, d - 1]
            current_short = open_prices[si, d]
            if not (math.isfinite(prior_long) and math.isfinite(current_long)
                    and math.isfinite(prior_short) and math.isfinite(current_short)
                    and prior_long > 0.0 and current_long > 0.0
                    and prior_short > 0.0 and current_short > 0.0):
                block_gap = True
                stopped_due_gap = True
                stop_index = d
                invalid_blocks += 1
                break

            r_long = current_long / prior_long - 1.0
            r_short = current_short / prior_short - 1.0
            portfolio_return = w_long * r_long - w_short * r_short
            if portfolio_return <= -1.0:
                daily[d] = -1.0
                nav_exhausted = True
                stop_index = d
                for later in range(d + 1, n_days):
                    daily[later] = 0.0
                valid_blocks += 1
                break

            daily[d] = portfolio_return

            # Rebalance at each intervening open, but not at the scheduled
            # expiry open where the next selected pair replaces this pair.
            if d < end:
                nav_factor = 1.0 + portfolio_return
                long_mark = 1.0 if inverse_mask[li] else (1.0 + r_long)
                short_mark = 1.0 if inverse_mask[si] else (1.0 + r_short)
                pre_long_weight = w_long * long_mark / nav_factor
                pre_short_weight = w_short * short_mark / nav_factor
                turnover = abs(w_long - pre_long_weight) + abs(w_short - pre_short_weight)
                gross_turnover += turnover
                rebalance_events += 1
                if turnover > max_daily_turnover:
                    max_daily_turnover = turnover

        if nav_exhausted or block_gap:
            break

        valid_blocks += 1
        t += holding

    observed = int(np.isfinite(daily).sum())
    return (
        daily, valid_blocks, invalid_blocks, no_signal_blocks, zero_vol_blocks,
        entry_missing_blocks, scheduled_blocks, rebalance_events, gross_turnover,
        max_daily_turnover, stopped_due_gap, nav_exhausted, stop_index, observed,
    )


def simulate_reference(
    holding: int,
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
    """Readable scalar reference implementation, independent of the Numba kernel."""
    daily = np.full(n_days, np.nan, dtype=np.float64)
    turnover_by_day = np.full(n_days, np.nan, dtype=np.float64)
    ledger: list[dict[str, Any]] = []
    valid_blocks = invalid_blocks = no_signal_blocks = zero_vol_blocks = 0
    entry_missing_blocks = scheduled_blocks = rebalance_events = 0
    gross_turnover = max_daily_turnover = 0.0
    stopped_due_gap = nav_exhausted = False
    stop_index: int | None = None
    t = start_index
    portfolio_nav = 1.0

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
            record.update({"status": "NO_TWO_ELIGIBLE_CONTRACTS_CASH"})
            ledger.append(record)
            t += holding
            continue

        vl, vs = float(long_vol[j]), float(short_vol[j])
        if not (math.isfinite(vl) and math.isfinite(vs) and vl > 0.0 and vs > 0.0):
            zero_vol_blocks += 1
            daily[entry + 1:end + 1] = 0.0
            record.update({"status": "ZERO_OR_INVALID_SELECTED_VOLATILITY_CASH"})
            ledger.append(record)
            t += holding
            continue

        ep_l, ep_s = float(open_prices[li, entry]), float(open_prices[si, entry])
        if not (math.isfinite(ep_l) and math.isfinite(ep_s) and ep_l > 0.0 and ep_s > 0.0):
            entry_missing_blocks += 1
            daily[entry + 1:end + 1] = 0.0
            record.update({"status": "ENTRY_PRICE_MISSING_CASH_NO_REPLACEMENT"})
            ledger.append(record)
            t += holding
            continue

        inv_l, inv_s = 1.0 / vl, 1.0 / vs
        w_l, w_s = inv_l / (inv_l + inv_s), inv_s / (inv_l + inv_s)
        block_nav_start = portfolio_nav
        block_turnover = 0.0
        block_events = 0
        block_gap = False
        block_status = "COMPLETE"

        for day in range(entry + 1, end + 1):
            prior_l, current_l = float(open_prices[li, day - 1]), float(open_prices[li, day])
            prior_s, current_s = float(open_prices[si, day - 1]), float(open_prices[si, day])
            if not all(math.isfinite(x) and x > 0.0 for x in (prior_l, current_l, prior_s, current_s)):
                stopped_due_gap = True
                stop_index = day
                invalid_blocks += 1
                block_status = "STOPPED_AT_FIRST_UNMEASURABLE_PRICE_GAP"
                block_gap = True
                break

            r_l, r_s = current_l / prior_l - 1.0, current_s / prior_s - 1.0
            day_return = w_l * r_l - w_s * r_s
            daily[day] = day_return
            if day_return <= -1.0:
                daily[day] = -1.0
                nav_exhausted = True
                stop_index = day
                block_status = "NAV_EXHAUSTED"
                portfolio_nav = 0.0
                for later in range(day + 1, n_days):
                    daily[later] = 0.0
                valid_blocks += 1
                break

            portfolio_nav *= 1.0 + day_return
            if day < end:
                after_return = 1.0 + day_return
                long_mark = 1.0 if inverse_mask[li] else (1.0 + r_l)
                short_mark = 1.0 if inverse_mask[si] else (1.0 + r_s)
                old_l = w_l * long_mark / after_return
                old_s = w_s * short_mark / after_return
                turnover = abs(w_l - old_l) + abs(w_s - old_s)
                turnover_by_day[day] = turnover
                gross_turnover += turnover
                block_turnover += turnover
                rebalance_events += 1
                block_events += 1
                max_daily_turnover = max(max_daily_turnover, turnover)

        if block_gap:
            pass
        elif not nav_exhausted:
            valid_blocks += 1
        record.update({
            "status": block_status,
            "long_symbol": symbols[li],
            "short_symbol": symbols[si],
            "long_weight_target": w_l,
            "short_weight_target": w_s,
            "entry_gross_exposure_to_nav": 1.0,
            "holding_days_observed": max(0, (stop_index - entry - 1) if stop_index is not None and block_gap else (stop_index - entry) if stop_index is not None and nav_exhausted else end - entry),
            "intrablock_rebalance_events": block_events,
            "intrablock_gross_turnover_to_nav": block_turnover,
            "ending_portfolio_nav_index": portfolio_nav,
            "block_portfolio_return": portfolio_nav / block_nav_start - 1.0 if block_nav_start > 0.0 else None,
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
    return stats, daily, turnover_by_day, ledger


def _to_float(value: Any) -> float | None:
    if value is None or value == "":
        return None
    if isinstance(value, (int, float)):
        return float(value)
    s = str(value).strip()
    if not s or s.lower() in ("nan", "none", "null"):
        return None
    if s in ("Infinity", "+Infinity", "inf", "+inf"):
        return math.inf
    if s in ("-Infinity", "-inf"):
        return -math.inf
    return float(s)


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


def run(archive: Path, output_dir: Path) -> dict[str, Any]:
    archive_sha = hashlib.sha256(archive.read_bytes()).hexdigest()
    if archive_sha != EXPECTED_ARCHIVE_SHA256:
        raise ValueError(f"pinned archive SHA-256 mismatch: {archive_sha}")
    baseline_grid = BASE_DIR / "GRID_RESULTS.csv.gz"
    baseline_sha = hashlib.sha256(baseline_grid.read_bytes()).hexdigest()
    if baseline_sha != EXPECTED_BASELINE_GRID_SHA256:
        raise ValueError(f"baseline full-grid hash mismatch: {baseline_sha}")

    base_rows: dict[tuple[int, int], dict[str, Any]] = {}
    with gzip.open(baseline_grid, "rt", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        for row in reader:
            key = (int(row["lookback_days"]), int(row["holding_period_days"]))
            if key in base_rows:
                raise ValueError(f"duplicate baseline parameter pair: {key}")
            base_rows[key] = row
    if len(base_rows) != 366 * 366:
        raise ValueError(f"baseline ledger has {len(base_rows)} rows, expected 133956")

    symbols, instruments, opens, closes, meta = base.load_archive(archive)
    inverse = meta["inverse_mask"]
    close_returns = base._returns(closes, inverse)
    prefixes = base._prepare_prefixes(close_returns)
    start_index = FIRST_SIGNAL_INDEX
    n_days = opens.shape[1]

    results: list[dict[str, Any]] = []
    status_counts: Counter[str] = Counter()

    for lookback in range(1, 367):
        dates, li, si, lv, sv, lscore, sscore = base._signal_for_lookback(
            lookback, close_returns, symbols, start_index, prefixes
        )
        for holding in range(1, 367):
            (daily, valid_blocks, invalid_blocks, no_signal_blocks, zero_vol_blocks,
             entry_missing_blocks, scheduled_blocks, events, turnover, max_turnover,
             stopped_gap, nav_exhausted, stop_index, observed) = _simulate_daily_rebalanced_kernel(
                holding, li, si, lv, sv, opens, inverse, start_index, n_days
            )
            metrics = base._metrics(daily)
            scheduled_days = max(0, n_days - start_index - 2)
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

            old = base_rows[(lookback, holding)]
            row = {
                "lookback_days": lookback,
                "holding_period_days": holding,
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
                "stopped_due_data_gap": bool(stopped_gap),
                "nav_exhausted": bool(nav_exhausted),
                "stop_index": int(stop_index) if stop_index >= 0 else None,
                "baseline_status": old.get("status", ""),
                "baseline_sortino": _to_float(old.get("sortino")),
                "baseline_cagr": _to_float(old.get("cagr")),
                "baseline_cumulative_return": _to_float(old.get("cumulative_return")),
                "baseline_annualized_volatility": _to_float(old.get("annualized_volatility")),
                "baseline_max_drawdown": _to_float(old.get("max_drawdown")),
            }
            row["delta_sortino_vs_fixed_quantity"] = _delta(_to_float(row["sortino"]), row["baseline_sortino"])
            row["delta_cagr_vs_fixed_quantity"] = _delta(_to_float(row["cagr"]), row["baseline_cagr"])
            row["delta_cumulative_return_vs_fixed_quantity"] = _delta(_to_float(row["cumulative_return"]), row["baseline_cumulative_return"])
            row["delta_annualized_volatility_vs_fixed_quantity"] = _delta(_to_float(row["annualized_volatility"]), row["baseline_annualized_volatility"])
            row["delta_max_drawdown_vs_fixed_quantity"] = _delta(_to_float(row["max_drawdown"]), row["baseline_max_drawdown"])
            results.append(row)
            status_counts[status] += 1

    def rank_key(r: dict[str, Any]):
        score = _to_float(r.get("sortino"))
        if score is None or math.isnan(score):
            return (1, 0.0, r["lookback_days"], r["holding_period_days"])
        return (0, -score, r["lookback_days"], r["holding_period_days"])

    results.sort(key=rank_key)
    evidence = [
        r for r in results
        if r["status"] in ("COMPUTED", "COMPUTED_PARTIAL")
        and int(r["valid_daily_observations"]) >= MIN_VALID_DAILY_OBSERVATIONS
        and int(r["valid_holding_blocks"]) >= MIN_VALID_BLOCKS
    ]
    for rank, row in enumerate(evidence, start=1):
        row["rank_evidence_eligible"] = rank
    eligible_ids = {(r["lookback_days"], r["holding_period_days"]) for r in evidence}
    for r in results:
        if (r["lookback_days"], r["holding_period_days"]) not in eligible_ids:
            r["rank_evidence_eligible"] = ""
    for rank, row in enumerate([r for r in results if _to_float(r.get("sortino")) is not None], start=1):
        row["rank_all_defined"] = rank
    for row in results:
        row.setdefault("rank_all_defined", "")
    if not evidence:
        raise RuntimeError("no daily-rebalanced configuration met the frozen evidence floor")
    best = evidence[0]
    best_pair = (int(best["lookback_days"]), int(best["holding_period_days"]))

    dates, li, si, lv, sv, lscore, sscore = base._signal_for_lookback(
        best_pair[0], close_returns, symbols, start_index, prefixes
    )
    ref_stats, best_daily, best_turnover, best_ledger = simulate_reference(
        best_pair[1], dates, li, si, lv, sv, opens, inverse, symbols, start_index, n_days
    )
    accelerated = _simulate_daily_rebalanced_kernel(
        best_pair[1], li, si, lv, sv, opens, inverse, start_index, n_days
    )
    accelerated_daily = accelerated[0]
    if not np.allclose(accelerated_daily, best_daily, equal_nan=True, atol=1e-12, rtol=1e-12):
        raise AssertionError("independent scalar reference curve differs from accelerated best path")
    if int(ref_stats["valid_daily_observations"]) != int(best["valid_daily_observations"]):
        raise AssertionError("reference replay observation count differs from accelerated grid row")
    replay_sortino_delta = _delta(_to_float(ref_stats["sortino"]), _to_float(best["sortino"]))
    if replay_sortino_delta is not None and abs(replay_sortino_delta) > 1e-10:
        raise AssertionError("reference replay Sortino differs from accelerated grid row")
    if abs(float(ref_stats["gross_rebalance_turnover_to_nav"]) - float(best["gross_rebalance_turnover_to_nav"])) > 1e-10:
        raise AssertionError("reference replay turnover differs from accelerated grid row")

    output_dir.mkdir(parents=True, exist_ok=True)
    grid_path = output_dir / "DAILY_REBALANCED_GRID_RESULTS.csv.gz"
    cols = list(results[0].keys())
    with gzip.open(grid_path, "wt", encoding="utf-8", newline="", compresslevel=9) as f:
        writer = csv.DictWriter(f, fieldnames=cols)
        writer.writeheader()
        writer.writerows(results)

    top_path = output_dir / "TOP_100_DAILY_REBALANCED.csv"
    with top_path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=cols)
        writer.writeheader()
        writer.writerows(evidence[:100])

    best_curve = output_dir / "BEST_DAILY_REBALANCED_EQUITY_CURVE.csv"
    nav = 1.0
    with best_curve.open("w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["date_utc", "daily_spread_return", "equity_index", "observation_status"])
        for day in range(start_index + 2, n_days):
            value = best_daily[day]
            date = datetime.fromtimestamp(1_609_459_200 + day * DAY_SECONDS, timezone.utc).strftime("%Y-%m-%d")
            if math.isfinite(value):
                nav *= 1.0 + float(value)
                writer.writerow([date, f"{value:.17g}", f"{nav:.17g}", "OBSERVED"])
            else:
                writer.writerow([date, "", "", "UNMEASURABLE_AFTER_STOP_OR_MISSING"])

    turnover_path = output_dir / "BEST_DAILY_REBALANCE_TURNOVER.csv"
    with turnover_path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["date_utc", "gross_turnover_as_fraction_of_post_return_nav"])
        for day, value in enumerate(best_turnover):
            if math.isfinite(value):
                date = datetime.fromtimestamp(1_609_459_200 + day * DAY_SECONDS, timezone.utc).strftime("%Y-%m-%d")
                writer.writerow([date, f"{value:.17g}"])

    ledger_path = output_dir / "BEST_DAILY_REBALANCE_BLOCK_LEDGER.csv"
    ledger_cols = sorted({key for row in best_ledger for key in row})
    with ledger_path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=ledger_cols)
        writer.writeheader()
        writer.writerows(best_ledger)

    unique_pairs = {(int(r["lookback_days"]), int(r["holding_period_days"])) for r in results}
    if len(results) != 133956 or len(unique_pairs) != 133956:
        raise AssertionError("daily-rebalanced grid is not a complete 366x366 Cartesian product")
    output_files = [grid_path, top_path, best_curve, turnover_path, ledger_path]
    inventory = {
        p.name: {"bytes": p.stat().st_size, "sha256": hashlib.sha256(p.read_bytes()).hexdigest()}
        for p in output_files
    }
    qa = {
        "validation": "PASS",
        "experiment_id": "20261219-sortino-daily-rebalance",
        "grid_rows": len(results),
        "unique_parameter_pairs": len(unique_pairs),
        "lookbacks": [1, 366],
        "holding_periods": [1, 366],
        "archive_sha256": archive_sha,
        "baseline_grid_sha256": baseline_sha,
        "verified_perpetuals": len(symbols),
        "reference_reproduction": "PASS",
        "reference_best_pair": {"lookback_days": best_pair[0], "holding_period_days": best_pair[1]},
        "reference_observations": ref_stats["valid_daily_observations"],
        "best_sortino_difference": _delta(_to_float(ref_stats["sortino"]), _to_float(best["sortino"])),
        "outputs": inventory,
        "status_counts": dict(status_counts),
    }
    (output_dir / "QA.json").write_text(json.dumps(_json_safe(qa), indent=2, sort_keys=True) + "\n", encoding="utf-8")

    comparison = {
        "lookback_days": best_pair[0],
        "holding_period_days": best_pair[1],
        "daily_rebalanced": {
            key: best.get(key) for key in (
                "sortino", "cagr", "cumulative_return", "annualized_volatility",
                "max_drawdown", "valid_daily_observations", "valid_holding_blocks",
                "intrablock_rebalance_events", "gross_rebalance_turnover_to_nav",
            )
        },
        "fixed_quantity_baseline": {
            key: best.get(key) for key in (
                "baseline_sortino", "baseline_cagr", "baseline_cumulative_return",
                "baseline_annualized_volatility", "baseline_max_drawdown", "baseline_status",
            )
        },
        "delta": {
            key: best.get(key) for key in (
                "delta_sortino_vs_fixed_quantity", "delta_cagr_vs_fixed_quantity",
                "delta_cumulative_return_vs_fixed_quantity",
                "delta_annualized_volatility_vs_fixed_quantity",
                "delta_max_drawdown_vs_fixed_quantity",
            )
        },
        "claim_limit": "Same-sample comparison over a previously explored dataset; descriptive sensitivity analysis, not independent OOS confirmation.",
    }
    (output_dir / "BEST_CONFIG_COMPARISON.json").write_text(
        json.dumps(_json_safe(comparison), indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )

    summary = {
        "experiment_id": "20261219-sortino-daily-rebalance",
        "baseline_experiment_id": "20261218-sortino-spread-matrix",
        "best": best,
        "grid_rows": len(results),
        "eligible_count": len(evidence),
        "status_counts": dict(status_counts),
        "archive_sha256": archive_sha,
        "baseline_grid_sha256": baseline_sha,
        "best_config_comparison": comparison,
        "claim_class": "same_sample_rebalance_sensitivity_not_validated_trading_alpha",
    }
    (output_dir / "RESULTS.json").write_text(
        json.dumps(_json_safe(summary), indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    report = [
        "# MEXC Sortino spread — daily target-weight rebalance sensitivity",
        "",
        "**Disposition:** descriptive same-sample sensitivity analysis; not validated or executable trading alpha.",
        "",
        "## Variant tested",
        "",
        "The original experiment already reselects and re-sizes at each scheduled holding-period expiry. This variant therefore tests a genuinely different mechanism: it keeps the selected long/short pair and the entry inverse-volatility target weights fixed for the same H-day block, but rebalances both legs at each intervening daily open so gross exposure returns to 1.0× current NAV. Signals are not recomputed within the block.",
        "",
        "The baseline fixed-quantity strategy, universe, signal rule, lookback/holding grid, data, sample dates, and entry timing are retained. The comparison is intended to isolate within-block weight/exposure maintenance.",
        "",
        "## Best evidence-eligible configuration",
        "",
        f"- Lookback / holding: **{best_pair[0]} / {best_pair[1]} days**.",
        f"- Daily-rebalanced geometric Sortino: **{best.get('sortino')}**; baseline: **{best.get('baseline_sortino')}**.",
        f"- Daily-rebalanced CAGR: **{best.get('cagr')}**; baseline: **{best.get('baseline_cagr')}**.",
        f"- Daily-rebalanced cumulative return: **{best.get('cumulative_return')}**; baseline: **{best.get('baseline_cumulative_return')}**.",
        f"- Daily-rebalanced annualized volatility: **{best.get('annualized_volatility')}**; baseline: **{best.get('baseline_annualized_volatility')}**.",
        f"- Daily-rebalanced maximum drawdown: **{best.get('max_drawdown')}**; baseline: **{best.get('baseline_max_drawdown')}**.",
        f"- Within-block rebalance events: **{best.get('intrablock_rebalance_events')}**; cumulative gross turnover / post-return NAV: **{best.get('gross_rebalance_turnover_to_nav')}**.",
        "",
        "## Execution and interpretation limits",
        "",
        "This is a frictionless gross-return sensitivity. Daily turnover is reported but fees, spread, slippage, market impact, funding, financing, margin, collateral conversion and liquidation are not modeled. Daily rebalancing may materially reduce returns after realistic costs. The pair is held constant within each H-day block; only holdings are reselected at the next scheduled block boundary.",
        "",
        "The full 133,956-combination result is ranked on the same historical sample previously used by the baseline experiment. Parameter selection and multiple testing remain; this is not a pristine OOS or nested walk-forward test. The existing baseline source files and permanent OOS ledger are not modified.",
        "",
        "## Files",
        "",
        "- DAILY_REBALANCED_GRID_RESULTS.csv.gz: complete 366 × 366 grid with paired baseline metrics and deltas.",
        "- TOP_100_DAILY_REBALANCED.csv: top 100 evidence-eligible configurations.",
        "- BEST_DAILY_REBALANCED_EQUITY_CURVE.csv: winning configuration daily curve.",
        "- BEST_DAILY_REBALANCE_TURNOVER.csv: daily within-block gross turnover diagnostics.",
        "- BEST_DAILY_REBALANCE_BLOCK_LEDGER.csv: selected pairs, weights, blocks and turnover.",
        "- BEST_CONFIG_COMPARISON.json: paired winner metrics and deltas.",
        "- QA.json: grid completeness, input hashes and scalar reference replay.",
    ]
    (output_dir / "RESULTS.md").write_text("\n".join(report) + "\n", encoding="utf-8")
    return summary


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--archive", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, default=HERE)
    args = parser.parse_args()
    result = run(args.archive, args.output_dir)
    print(json.dumps(_json_safe({
        "experiment_id": result["experiment_id"],
        "grid_rows": result["grid_rows"],
        "eligible_count": result["eligible_count"],
        "best": result["best"],
        "status_counts": result["status_counts"],
    }), indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
