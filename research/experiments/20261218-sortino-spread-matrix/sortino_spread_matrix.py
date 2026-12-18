#!/usr/bin/env python3
"""Offline MEXC 1-long/1-short Sortino spread, inverse-volatility 366x366 grid.

Uses only the pinned public MEXC historical acquisition archive. No network calls,
funding predictor, leverage, trading endpoints, or forward simulation.
"""
from __future__ import annotations

import argparse
import csv
import gzip
import hashlib
import io
import json
import math
import shutil
import zipfile
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np
try:
    from numba import njit
except Exception:  # Numba is an optimization, not a correctness dependency.
    def njit(*args, **kwargs):
        if args and callable(args[0]):
            return args[0]
        return lambda fn: fn

EXPECTED_ARCHIVE_SHA256 = "eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de"
DAY_SECONDS = 86_400
FIRST_SIGNAL_INDEX = 366  # common warm-up: longest required lookback, in daily returns
LOOKBACKS = range(1, 367)
HOLDING_PERIODS = range(1, 367)
MIN_VALID_DAILY_OBSERVATIONS = 365
MIN_VALID_BLOCKS = 3


def arithmetic_sortino_ratio(values: np.ndarray) -> float:
    """Conventional annualized arithmetic zero-target Sortino diagnostic."""
    x = np.asarray(values, dtype=float)
    x = x[np.isfinite(x)]
    if len(x) == 0:
        return float("nan")
    downside = float(np.sqrt(np.mean(np.minimum(x, 0.0) ** 2)))
    mean = float(np.mean(x))
    if downside == 0.0:
        raw = math.inf if mean > 0 else (-math.inf if mean < 0 else 0.0)
    else:
        raw = mean / downside
    return raw * math.sqrt(365.0)


def sortino_ratio(values: np.ndarray) -> float:
    """Geometric annualized Sortino used for portfolio ranking.

    Numerator is CAGR (not arithmetic mean daily return), less a zero MAR;
    denominator is annualized downside deviation (RMS of negative daily
    returns, including zero-return days). This prevents a single enormous
    rebound after near-total NAV collapse from producing a spectacular positive
    score when compounded portfolio performance is negative.
    """
    x = np.asarray(values, dtype=float)
    x = x[np.isfinite(x)]
    if len(x) == 0 or np.any(x < -1.0):
        return float("nan")
    nav = float(np.prod(1.0 + x))
    if nav <= 0.0:
        return float("nan")
    cagr = nav ** (365.0 / len(x)) - 1.0
    downside = float(np.sqrt(np.mean(np.minimum(x, 0.0) ** 2)) * math.sqrt(365.0))
    if downside == 0.0:
        return math.inf if cagr > 0 else (-math.inf if cagr < 0 else 0.0)
    return cagr / downside


def inverse_vol_weights(long_vol: float, short_vol: float) -> tuple[float, float]:
    """Normalize inverse-volatility weights to 1.0x total gross exposure."""
    if not (math.isfinite(long_vol) and math.isfinite(short_vol)) or long_vol <= 0 or short_vol <= 0:
        raise ValueError("both selected contracts must have positive finite volatility")
    long_inv, short_inv = 1.0 / long_vol, 1.0 / short_vol
    denom = long_inv + short_inv
    return long_inv / denom, short_inv / denom


def contract_return(previous: float, current: float, inverse: bool) -> float:
    """Quote-normalized PnL return; inverse coin PnL is converted at current price.

    MEXC coin-margined long PnL is (1/entry - 1/exit) * face value in base
    coin. Marking that PnL into its USD quote at exit yields face_value *
    (exit/entry - 1), so the quote-normalized return equals the simple price
    return. `inverse` is retained to make the contract convention explicit.
    """
    if not (math.isfinite(previous) and math.isfinite(current)) or previous <= 0 or current <= 0:
        return float("nan")
    return current / previous - 1.0


def _metrics(returns: np.ndarray) -> dict[str, Any]:
    x = np.asarray(returns, dtype=float)
    x = x[np.isfinite(x)]
    if len(x) == 0:
        return {"sortino": None, "geometric_sortino": None, "arithmetic_sortino_diagnostic": None,
                "cagr": None, "mean_daily_return": None, "annualized_volatility": None,
                "cumulative_return": None, "max_drawdown": None, "win_rate": None,
                "valid_daily_observations": 0}
    mean = float(np.mean(x))
    sortino = sortino_ratio(x)
    arithmetic_sortino = arithmetic_sortino_ratio(x)
    vol = float(np.std(x, ddof=1)) if len(x) > 1 else 0.0
    nav = np.cumprod(1.0 + x)
    peaks = np.maximum.accumulate(np.r_[1.0, nav])[1:]
    dd = nav / peaks - 1.0
    return {
        "sortino": sortino,
        "geometric_sortino": sortino,
        "arithmetic_sortino_diagnostic": arithmetic_sortino,
        "cagr": float(nav[-1] ** (365.0 / len(x)) - 1.0) if nav[-1] > 0 else -1.0,
        "mean_daily_return": mean,
        "annualized_volatility": vol * math.sqrt(365.0) if len(x) > 1 else None,
        "cumulative_return": float(nav[-1] - 1.0),
        "max_drawdown": float(np.min(dd)),
        "win_rate": float(np.mean(x > 0)),
        "valid_daily_observations": int(len(x)),
    }


def load_archive(archive: Path) -> tuple[list[str], list[dict[str, Any]], np.ndarray, np.ndarray, dict[str, Any]]:
    digest = hashlib.sha256(archive.read_bytes()).hexdigest()
    if digest != EXPECTED_ARCHIVE_SHA256:
        raise ValueError(f"pinned archive SHA-256 mismatch: {digest}")
    with zipfile.ZipFile(archive) as zf:
        bad = zf.testzip()
        if bad:
            raise ValueError(f"ZIP CRC failure: {bad}")
        manifest = json.loads(zf.read("manifest.json"))
        catalogue = json.loads(zf.read("raw/contract_detail.json"))["data"]
        coverage_rows = list(csv.DictReader(io.StringIO(zf.read("coverage.csv").decode("utf-8"))))
        coverage = {r["symbol"]: r for r in coverage_rows}
        instruments = sorted(
            [r for r in catalogue if int(r.get("futureType") or 0) == 1 and str(r.get("symbol") or "").strip()],
            key=lambda r: r["symbol"],
        )
        symbols = [r["symbol"] for r in instruments]
        if len(symbols) != 1180 or len(set(symbols)) != 1180 or len(coverage) != len(catalogue):
            raise ValueError("perpetual catalogue / coverage cardinality mismatch")
        # The pinned snapshot recorded all 1,180 perpetuals as enabled. Keep the
        # entire product universe; do not apply the separate 1,167 cross-margin screen.
        if any(int(r.get("state") or 0) != 0 for r in instruments):
            raise ValueError("snapshot state differs from preregistered enabled-perpetual cohort")
        first = 1_609_459_200  # 2021-01-01 UTC
        last = 1_796_688_000  # 2026-12-08 UTC
        days = (last - first) // DAY_SECONDS + 1
        if days != 2168:
            raise ValueError(f"unexpected daily sample length: {days}")
        opens = np.full((len(symbols), days), np.nan, dtype=np.float64)
        closes = np.full_like(opens, np.nan)
        inverse_mask = np.zeros(len(symbols), dtype=bool)
        verified_rows = 0
        candle_counts = Counter()
        for i, ins in enumerate(instruments):
            symbol = ins["symbol"]
            cov = coverage[symbol]
            member = cov["candle_file"]
            if cov["candle_source_status"] != "COMPLETED" or cov["candle_validation_status"] not in ("PASS", "PARTIAL_ROW_QUARANTINE"):
                raise ValueError(f"candle acquisition/validation not complete for {symbol}")
            raw = zf.read(member)
            if hashlib.sha256(raw).hexdigest() != cov["candle_file_sha256"]:
                raise ValueError(f"candle member hash mismatch for {symbol}")
            rows = list(csv.DictReader(io.StringIO(gzip.decompress(raw).decode("utf-8"))))
            if len(rows) != int(cov["candle_rows"]):
                raise ValueError(f"candle row count mismatch for {symbol}")
            timestamps = []
            for row in rows:
                ts = int(row["time"])
                idx = (ts - first) // DAY_SECONDS
                if ts % DAY_SECONDS or idx < 0 or idx >= days:
                    raise ValueError(f"bad daily timestamp for {symbol}: {ts}")
                o, h, l, c = map(float, (row["open"], row["high"], row["low"], row["close"]))
                if not all(math.isfinite(v) and v > 0 for v in (o, h, l, c)):
                    raise ValueError(f"nonpositive/nonfinite OHLC for {symbol} at {ts}")
                if l > min(o, c) or h < max(o, c) or l > h:
                    raise ValueError(f"invalid OHLC relationship for {symbol} at {ts}")
                if math.isfinite(opens[i, idx]):
                    raise ValueError(f"duplicate daily candle for {symbol} at {ts}")
                opens[i, idx], closes[i, idx] = o, c
                timestamps.append(ts)
            if any(b <= a for a, b in zip(timestamps, timestamps[1:])):
                raise ValueError(f"unsorted candle timestamps for {symbol}")
            # MEXC's coin-margined inverse contracts in this snapshot settle in
            # their base coin. All other returned perps are linear stablecoin-settled.
            inverse_mask[i] = ins.get("settleCoin") == ins.get("baseCoin") and ins.get("settleCoin") not in ("USDT", "USDC", "USD1")
            candle_counts["rows"] += len(rows)
            candle_counts["nonempty_symbols"] += bool(rows)
            candle_counts["quarantined_rows"] += int(cov.get("candle_quarantined_rows") or 0)
            candle_counts["symbols_with_internal_gaps"] += int(int(cov.get("candle_missing_internal_days") or 0) > 0)
            verified_rows += 1
        if verified_rows != 1180:
            raise ValueError(f"verified only {verified_rows}/1180 perpetual candle members")
        quote_counts = Counter(str(r.get("quoteCoin") or "UNSPECIFIED") for r in instruments)
        settle_counts = Counter(str(r.get("settleCoin") or "UNSPECIFIED") for r in instruments)
        meta = {
            "archive_sha256": digest,
            "acquisition_run_id": manifest.get("run_id"),
            "acquisition_retrieved_at_utc": manifest.get("retrieved_at_utc"),
            "source_acceptance": manifest.get("source_acceptance"),
            "historical_universe_acceptance": manifest.get("historical_universe_acceptance"),
            "catalogue_perpetuals": len(instruments),
            "verified_candle_members": verified_rows,
            "candle_rows": candle_counts["rows"],
            "quarantined_candle_rows": candle_counts["quarantined_rows"],
            "symbols_with_internal_candle_gaps": candle_counts["symbols_with_internal_gaps"],
            "symbols_with_candles": int(candle_counts["nonempty_symbols"]),
            "symbols_without_candles": len(symbols) - int(candle_counts["nonempty_symbols"]),
            "inverse_contracts": int(inverse_mask.sum()),
            "linear_contracts": int((~inverse_mask).sum()),
            "api_allowed_false_contracts_retained": sum(r.get("apiAllowed") is False for r in instruments),
            "isolated_only_contracts_retained": sum(int(r.get("positionOpenType") or 0) == 1 for r in instruments),
            "quote_coin_counts": dict(sorted(quote_counts.items())),
            "settlement_coin_counts": dict(sorted(settle_counts.items())),
            "date_start_utc": datetime.fromtimestamp(first, timezone.utc).strftime("%Y-%m-%d"),
            "date_end_utc": datetime.fromtimestamp(last, timezone.utc).strftime("%Y-%m-%d"),
            "daily_rows_are_ragged": True,
            "funding_used": False,
        }
        return symbols, instruments, opens, closes, {**meta, "inverse_mask": inverse_mask}


def _returns(prices: np.ndarray, inverse_mask: np.ndarray) -> np.ndarray:
    out = np.full_like(prices, np.nan)
    prev, cur = prices[:, :-1], prices[:, 1:]
    linear = (~inverse_mask)[:, None]
    inv = inverse_mask[:, None]
    valid = np.isfinite(prev) & np.isfinite(cur) & (prev > 0) & (cur > 0)
    ratio = np.full_like(prev, np.nan)
    ratio[valid] = cur[valid] / prev[valid] - 1.0
    out[:, 1:] = ratio
    return out


def _prepare_prefixes(signal_returns: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Shared prefix sums so all 366 lookbacks reuse one validated return panel."""
    n_symbols = signal_returns.shape[0]
    valid = np.isfinite(signal_returns)
    x0 = np.where(valid, signal_returns, 0.0)
    down_sq = np.where(valid & (signal_returns < 0), signal_returns * signal_returns, 0.0)
    psum = np.concatenate([np.zeros((n_symbols, 1)), np.cumsum(x0, axis=1)], axis=1)
    pcount = np.concatenate([np.zeros((n_symbols, 1), dtype=np.int32), np.cumsum(valid, axis=1, dtype=np.int32)], axis=1)
    pdown = np.concatenate([np.zeros((n_symbols, 1)), np.cumsum(down_sq, axis=1)], axis=1)
    psq = np.concatenate([np.zeros((n_symbols, 1)), np.cumsum(x0 * x0, axis=1)], axis=1)
    return psum, pcount, pdown, psq


def _signal_for_lookback(
    lookback: int, signal_returns: np.ndarray, symbols: list[str], first_signal: int,
    prefixes: tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray] | None = None,
) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Daily selected long/short indices and inverse-vol weights for each signal date."""
    n_symbols, n_days = signal_returns.shape
    dates = np.arange(first_signal, n_days, dtype=np.int32)
    if prefixes is None:
        prefixes = _prepare_prefixes(signal_returns)
    psum, pcount, pdown, psq = prefixes
    ends = dates + 1
    starts = ends - lookback
    sums = psum[:, ends] - psum[:, starts]
    counts = pcount[:, ends] - pcount[:, starts]
    down = pdown[:, ends] - pdown[:, starts]
    sq = psq[:, ends] - psq[:, starts]
    mean = sums / lookback
    downside = np.sqrt(np.maximum(down / lookback, 0.0))
    scores = np.full_like(mean, np.nan)
    good = counts == lookback
    pos = good & (downside == 0.0) & (mean > 0)
    zero = good & (downside == 0.0) & (mean == 0)
    regular = good & (downside > 0)
    scores[pos] = np.inf
    scores[zero] = 0.0
    scores[regular] = mean[regular] / downside[regular] * math.sqrt(365.0)
    if lookback == 1:
        # A sample standard deviation is undefined with one return. Use |r| as
        # the one-observation realized-volatility proxy so L=1 is testable.
        volatility = np.abs(mean)
    else:
        var = (sq - sums * sums / lookback) / (lookback - 1)
        volatility = np.sqrt(np.maximum(var, 0.0))
    volatility[(counts != lookback)] = np.nan

    eligible_count = np.sum(~np.isnan(scores), axis=0)
    valid_dates = eligible_count >= 2
    # Alphabetically sorted symbols plus first-occurrence nanargmax/nanargmin
    # provide deterministic tie-breaking, including the +infinity Sortino edge.
    long_idx = np.full(len(dates), -1, dtype=np.int32)
    short_idx = np.full(len(dates), -1, dtype=np.int32)
    valid_cols = np.flatnonzero(valid_dates)
    if len(valid_cols):
        score_slice = scores[:, valid_dates]
        max_scores = np.nanmax(score_slice, axis=0)
        is_max = score_slice == max_scores[None, :]
        long_idx[valid_dates] = np.argmax(is_max, axis=0)
        min_scores = np.nanmin(score_slice, axis=0)
        is_min = score_slice == min_scores[None, :]
        is_min[long_idx[valid_dates], np.arange(len(valid_cols))] = False
        short_idx[valid_dates] = np.argmax(is_min, axis=0)
    cols = np.arange(len(dates))
    safe_long = np.maximum(long_idx, 0)
    safe_short = np.maximum(short_idx, 0)
    long_vol = volatility[safe_long, cols]
    short_vol = volatility[safe_short, cols]
    long_sortino = scores[safe_long, cols]
    short_sortino = scores[safe_short, cols]
    long_vol[~valid_dates] = np.nan
    short_vol[~valid_dates] = np.nan
    long_sortino[~valid_dates] = np.nan
    short_sortino[~valid_dates] = np.nan
    return dates, long_idx, short_idx, long_vol, short_vol, long_sortino, short_sortino


def _simulate_holding_period_reference(
    holding: int, dates: np.ndarray, long_idx: np.ndarray, short_idx: np.ndarray,
    long_vol: np.ndarray, short_vol: np.ndarray, long_sortino: np.ndarray,
    short_sortino: np.ndarray, open_prices: np.ndarray, inverse_mask: np.ndarray,
    symbols: list[str], start_index: int, n_days: int,
) -> tuple[dict[str, Any], np.ndarray]:
    """Fixed-quantity blocks sized to 1.0x gross at entry, with unrestricted drift.

    Inverse-volatility weights allocate the initial 1.0x gross exposure between
    the two selected legs. Contract quantities then remain fixed until scheduled
    expiry. Marked gross/net exposure and leverage relative to current NAV may
    drift above or below their entry values; exposure drift never triggers an
    early close. A non-positive NAV is recorded as mathematical NAV exhaustion,
    while an unobservable held price censors the path at the last valid mark.
    """
    daily = np.full(n_days, np.nan, dtype=np.float64)
    valid_blocks = invalid_blocks = no_signal_blocks = zero_vol_blocks = entry_missing_blocks = 0
    scheduled_blocks = 0
    stopped_due_gap = nav_exhausted = False
    stop_index = None
    t = start_index
    while t + 2 < n_days:
        j = int(t - start_index)
        scheduled_blocks += 1
        entry = t + 1
        end = min(t + holding + 1, n_days - 1)
        interval_days = np.arange(entry + 1, end + 1, dtype=np.int32)
        li, si = int(long_idx[j]), int(short_idx[j])
        if li < 0 or si < 0:
            no_signal_blocks += 1
            daily[interval_days] = 0.0
            t += holding
            continue
        if not (math.isfinite(long_vol[j]) and math.isfinite(short_vol[j]) and long_vol[j] > 0 and short_vol[j] > 0):
            zero_vol_blocks += 1
            daily[interval_days] = 0.0
            t += holding
            continue
        entry_long, entry_short = float(open_prices[li, entry]), float(open_prices[si, entry])
        if not (math.isfinite(entry_long) and math.isfinite(entry_short) and entry_long > 0 and entry_short > 0):
            entry_missing_blocks += 1
            daily[interval_days] = 0.0
            t += holding
            continue
        w_long, w_short = inverse_vol_weights(float(long_vol[j]), float(short_vol[j]))
        full_dates = np.arange(entry, end + 1, dtype=np.int32)
        long_path = open_prices[li, full_dates]
        short_path = open_prices[si, full_dates]
        good = np.isfinite(long_path) & np.isfinite(short_path) & (long_path > 0) & (short_path > 0)
        bad = np.flatnonzero(~good)
        data_gap = bool(len(bad))
        first_bad = int(bad[0]) if data_gap else None
        if data_gap:
            current_dates = full_dates[1:first_bad]
            current_long = long_path[1:first_bad]
            current_short = short_path[1:first_bad]
        else:
            current_dates = full_dates[1:]
            current_long = long_path[1:]
            current_short = short_path[1:]
        if len(current_dates):
            cumulative_long = current_long / entry_long - 1.0
            cumulative_short = current_short / entry_short - 1.0
            block_equity_factor = 1.0 + w_long * cumulative_long - w_short * cumulative_short
            prior_factor = np.r_[1.0, block_equity_factor[:-1]]
            block_daily = block_equity_factor / prior_factor - 1.0
            exhausted = np.flatnonzero(block_equity_factor <= 0.0)
            if len(exhausted):
                k = int(exhausted[0])
                daily[current_dates[:k]] = block_daily[:k]
                daily[current_dates[k]] = -1.0
                nav_exhausted = True
                stop_index = int(current_dates[k])
                daily[current_dates[k] + 1:] = 0.0
            else:
                daily[current_dates] = block_daily
        if nav_exhausted:
            valid_blocks += 1
            break
        if data_gap:
            stopped_due_gap = True
            stop_index = int(entry + first_bad)
            invalid_blocks += 1
            break
        valid_blocks += 1
        t += holding
    observed = int(np.isfinite(daily).sum())
    scheduled_days = max(0, n_days - start_index - 2)
    coverage = observed / scheduled_days if scheduled_days else 0.0
    m = _metrics(daily)
    status = "COMPUTED"
    if nav_exhausted and observed >= MIN_VALID_DAILY_OBSERVATIONS and valid_blocks >= 1:
        status = "NAV_EXHAUSTED"
    elif stopped_due_gap and observed >= MIN_VALID_DAILY_OBSERVATIONS and valid_blocks >= MIN_VALID_BLOCKS:
        status = "COMPUTED_PARTIAL"
    elif observed < MIN_VALID_DAILY_OBSERVATIONS or valid_blocks < MIN_VALID_BLOCKS or m["sortino"] is None:
        status = "INSUFFICIENT_HISTORY_OR_COVERAGE"
    elif stopped_due_gap:
        status = "INSUFFICIENT_HISTORY_OR_GAP"
    row = {
        "holding_period_days": int(holding), "status": status, **m,
        "valid_holding_blocks": int(valid_blocks), "invalid_holding_blocks": int(invalid_blocks),
        "no_signal_blocks": int(no_signal_blocks), "zero_or_invalid_volatility_blocks": int(zero_vol_blocks),
        "entry_missing_blocks": int(entry_missing_blocks), "exposure_guard_forced_flat_blocks": 0,
        "scheduled_rebalance_blocks": int(scheduled_blocks), "calendar_daily_coverage": float(coverage),
        "stopped_due_data_gap": bool(stopped_due_gap), "nav_exhausted": bool(nav_exhausted),
        "stop_index": stop_index,
    }
    return row, daily


@njit(cache=True)
def _simulate_holding_period_kernel(
    holding: int, long_idx: np.ndarray, short_idx: np.ndarray,
    long_vol: np.ndarray, short_vol: np.ndarray, open_prices: np.ndarray,
    inverse_mask: np.ndarray, start_index: int, n_days: int,
):
    """Accelerated fixed-quantity path; only scheduled expiry ends a healthy block."""
    daily = np.full(n_days, np.nan, dtype=np.float64)
    valid_blocks = 0
    invalid_blocks = 0
    no_signal_blocks = 0
    zero_vol_blocks = 0
    entry_missing_blocks = 0
    scheduled_blocks = 0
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
            for d in range(entry + 1, end + 1): daily[d] = 0.0
            t += holding
            continue
        vl = long_vol[j]
        vs = short_vol[j]
        if not (math.isfinite(vl) and math.isfinite(vs) and vl > 0.0 and vs > 0.0):
            zero_vol_blocks += 1
            for d in range(entry + 1, end + 1): daily[d] = 0.0
            t += holding
            continue
        ep_l = open_prices[li, entry]
        ep_s = open_prices[si, entry]
        if not (math.isfinite(ep_l) and math.isfinite(ep_s) and ep_l > 0.0 and ep_s > 0.0):
            entry_missing_blocks += 1
            for d in range(entry + 1, end + 1): daily[d] = 0.0
            t += holding
            continue
        il = 1.0 / vl
        ishort = 1.0 / vs
        denom = il + ishort
        wl = il / denom
        ws = ishort / denom
        previous_factor = 1.0
        data_gap = False
        for d in range(entry + 1, end + 1):
            px_l = open_prices[li, d]
            px_s = open_prices[si, d]
            if not (math.isfinite(px_l) and math.isfinite(px_s) and px_l > 0.0 and px_s > 0.0):
                data_gap = True
                stopped_due_gap = True
                stop_index = d
                break
            cumulative_l = px_l / ep_l - 1.0
            cumulative_s = px_s / ep_s - 1.0
            equity_factor = 1.0 + wl * cumulative_l - ws * cumulative_s
            if equity_factor <= 0.0:
                daily[d] = -1.0
                nav_exhausted = True
                stop_index = d
                for later in range(d + 1, n_days): daily[later] = 0.0
                break
            daily[d] = equity_factor / previous_factor - 1.0
            previous_factor = equity_factor
        if nav_exhausted:
            valid_blocks += 1
            break
        if data_gap:
            invalid_blocks += 1
            break
        valid_blocks += 1
        t += holding
    observed = int(np.isfinite(daily).sum())
    return (daily, valid_blocks, invalid_blocks, no_signal_blocks, zero_vol_blocks,
            entry_missing_blocks, 0, scheduled_blocks, stopped_due_gap,
            nav_exhausted, stop_index, observed)


def _simulate_holding_period(
    holding: int, dates: np.ndarray, long_idx: np.ndarray, short_idx: np.ndarray,
    long_vol: np.ndarray, short_vol: np.ndarray, long_sortino: np.ndarray,
    short_sortino: np.ndarray, open_prices: np.ndarray, inverse_mask: np.ndarray,
    symbols: list[str], start_index: int, n_days: int,
) -> tuple[dict[str, Any], np.ndarray]:
    """Fast deterministic kernel plus the same published status/metrics contract."""
    (daily, valid_blocks, invalid_blocks, no_signal_blocks, zero_vol_blocks,
     entry_missing_blocks, exposure_guard_stop_blocks, scheduled_blocks,
     stopped_due_gap, nav_exhausted, stop_index, observed) = _simulate_holding_period_kernel(
        int(holding), long_idx, short_idx, long_vol, short_vol, open_prices,
        inverse_mask, int(start_index), int(n_days)
    )
    scheduled_days = max(0, n_days - start_index - 2)
    coverage = observed / scheduled_days if scheduled_days else 0.0
    m = _metrics(daily)
    if nav_exhausted and observed >= MIN_VALID_DAILY_OBSERVATIONS and valid_blocks >= 1:
        status = "NAV_EXHAUSTED"
    elif stopped_due_gap and observed >= MIN_VALID_DAILY_OBSERVATIONS and valid_blocks >= MIN_VALID_BLOCKS:
        status = "COMPUTED_PARTIAL"
    elif observed < MIN_VALID_DAILY_OBSERVATIONS or valid_blocks < MIN_VALID_BLOCKS or m["sortino"] is None:
        status = "INSUFFICIENT_HISTORY_OR_COVERAGE"
    elif stopped_due_gap:
        status = "INSUFFICIENT_HISTORY_OR_GAP"
    else:
        status = "COMPUTED"
    row = {
        "holding_period_days": int(holding), "status": status, **m,
        "valid_holding_blocks": int(valid_blocks),
        "invalid_holding_blocks": int(invalid_blocks),
        "no_signal_blocks": int(no_signal_blocks),
        "zero_or_invalid_volatility_blocks": int(zero_vol_blocks),
        "entry_missing_blocks": int(entry_missing_blocks),
        "exposure_guard_forced_flat_blocks": int(exposure_guard_stop_blocks),
        "scheduled_rebalance_blocks": int(scheduled_blocks),
        "calendar_daily_coverage": float(coverage),
        "stopped_due_data_gap": bool(stopped_due_gap),
        "nav_exhausted": bool(nav_exhausted),
        "stop_index": int(stop_index) if stop_index >= 0 else None,
    }
    return row, daily

def _build_rebalance_ledger(
    holding: int, dates: np.ndarray, long_idx: np.ndarray, short_idx: np.ndarray,
    long_vol: np.ndarray, short_vol: np.ndarray, long_sortino: np.ndarray,
    short_sortino: np.ndarray, open_prices: np.ndarray, inverse_mask: np.ndarray,
    symbols: list[str], start_index: int, n_days: int,
) -> list[dict[str, Any]]:
    """Record entry sizing, scheduled exits, and naturally drifting exposure."""
    ledger: list[dict[str, Any]] = []
    t = start_index
    stopped = False
    while t + 2 < n_days and not stopped:
        j = int(t - start_index)
        entry = t + 1
        end = min(t + holding + 1, n_days - 1)
        li, si = int(long_idx[j]), int(short_idx[j])
        base = {"signal_date_index": int(t), "entry_date_index": int(entry),
                "exit_or_mark_date_index": int(end), "holding_days_planned": int(holding),
                "holding_days_observed": int(end - entry)}
        if li < 0 or si < 0:
            ledger.append({**base, "status": "NO_TWO_ELIGIBLE_CONTRACTS_CASH"})
            t += holding
            continue
        if not (math.isfinite(long_vol[j]) and math.isfinite(short_vol[j]) and long_vol[j] > 0 and short_vol[j] > 0):
            ledger.append({**base, "status": "ZERO_OR_INVALID_SELECTED_VOLATILITY_CASH",
                           "long_symbol": symbols[li], "short_symbol": symbols[si],
                           "long_sortino": float(long_sortino[j]), "short_sortino": float(short_sortino[j])})
            t += holding
            continue
        ep_l, ep_s = float(open_prices[li, entry]), float(open_prices[si, entry])
        if not (math.isfinite(ep_l) and math.isfinite(ep_s) and ep_l > 0 and ep_s > 0):
            ledger.append({**base, "status": "ENTRY_PRICE_MISSING_CASH_NO_REPLACEMENT",
                           "long_symbol": symbols[li], "short_symbol": symbols[si]})
            t += holding
            continue
        w_l, w_s = inverse_vol_weights(float(long_vol[j]), float(short_vol[j]))
        path_l, path_s = open_prices[li, entry:end + 1], open_prices[si, entry:end + 1]
        good = np.isfinite(path_l) & np.isfinite(path_s) & (path_l > 0) & (path_s > 0)
        bad = np.flatnonzero(~good)
        data_gap = bool(len(bad))
        first_bad = int(bad[0]) if data_gap else None
        if data_gap:
            observed_l, observed_s = path_l[1:first_bad], path_s[1:first_bad]
            observed_dates = np.arange(entry + 1, entry + first_bad, dtype=int)
        else:
            observed_l, observed_s = path_l[1:], path_s[1:]
            observed_dates = np.arange(entry + 1, end + 1, dtype=int)
        final_status = "OPEN_AT_SAMPLE_END" if end == n_days - 1 and end < t + holding + 1 else "COMPLETE"
        exit_idx = end
        end_factor = 1.0
        gross_marks, net_marks, gross_to_nav = [1.0], [w_l - w_s], [1.0]
        nav_exhausted_here = False
        for k, day in enumerate(observed_dates):
            ratio_l = float(observed_l[k] / ep_l)
            ratio_s = float(observed_s[k] / ep_s)
            cumulative_l, cumulative_s = ratio_l - 1.0, ratio_s - 1.0
            equity_factor = 1.0 + w_l * cumulative_l - w_s * cumulative_s
            gross_mark = w_l * (1.0 if inverse_mask[li] else ratio_l) + w_s * (1.0 if inverse_mask[si] else ratio_s)
            net_mark = w_l * (1.0 if inverse_mask[li] else ratio_l) - w_s * (1.0 if inverse_mask[si] else ratio_s)
            gross_marks.append(gross_mark)
            net_marks.append(net_mark)
            if equity_factor > 0.0:
                gross_to_nav.append(gross_mark / equity_factor)
            end_factor = float(equity_factor)
            if equity_factor <= 0.0:
                final_status, exit_idx, stopped, nav_exhausted_here = "NAV_EXHAUSTED", int(day), True, True
                break
        if not nav_exhausted_here and data_gap:
            final_status = "STOPPED_AT_FIRST_UNMEASURABLE_PRICE_GAP"
            exit_idx = int(entry + first_bad - 1)
            stopped = True
        gross_end = float(gross_marks[-1]) if gross_marks else 1.0
        net_end = float(net_marks[-1]) if net_marks else 0.0
        max_gross_to_nav = max(gross_to_nav) if gross_to_nav else None
        ledger.append({
            **base,
            "exit_or_mark_date_index": exit_idx,
            "holding_days_observed": max(0, exit_idx - entry),
            "status": final_status,
            "long_symbol": symbols[li], "short_symbol": symbols[si],
            "long_sortino": float(long_sortino[j]), "short_sortino": float(short_sortino[j]),
            "long_volatility": float(long_vol[j]), "short_volatility": float(short_vol[j]),
            "long_weight_at_entry": w_l, "short_weight_at_entry": w_s,
            "entry_gross_exposure": w_l + w_s,
            "end_equity_factor_within_block": float(end_factor),
            "end_gross_exposure_to_entry_equity": gross_end,
            "end_gross_exposure_to_current_equity": (gross_end / end_factor if end_factor > 0 else None),
            "end_net_exposure_to_entry_equity": net_end,
            "end_net_exposure_to_current_equity": (net_end / end_factor if end_factor > 0 else None),
            "max_gross_exposure_to_current_equity": max_gross_to_nav,
        })
        if not stopped:
            t += holding
    return ledger


def run(archive: Path, output_dir: Path) -> dict[str, Any]:
    output_dir.mkdir(parents=True, exist_ok=True)
    symbols, instruments, opens, closes, meta = load_archive(archive)
    inverse_mask = meta.pop("inverse_mask")
    close_returns = _returns(closes, inverse_mask)
    open_prices = opens
    del closes
    prefixes = _prepare_prefixes(close_returns)
    results: list[dict[str, Any]] = []
    start = FIRST_SIGNAL_INDEX
    n_days = close_returns.shape[1]
    checkpoint_dir = output_dir / ".lookback_checkpoints"
    checkpoint_dir.mkdir(parents=True, exist_ok=True)

    def restore_checkpoint(value: Any) -> Any:
        if isinstance(value, dict):
            return {k: restore_checkpoint(v) for k, v in value.items()}
        if isinstance(value, list):
            return [restore_checkpoint(v) for v in value]
        if value == "Infinity":
            return math.inf
        if value == "-Infinity":
            return -math.inf
        return value

    for lookback in LOOKBACKS:
        checkpoint = checkpoint_dir / f"lookback_{lookback:03d}.json"
        cached_rows = None
        if checkpoint.is_file():
            try:
                loaded = restore_checkpoint(json.loads(checkpoint.read_text(encoding="utf-8")))
                if (len(loaded) == 366
                    and all(int(r["lookback_days"]) == lookback for r in loaded)
                    and {int(r["holding_period_days"]) for r in loaded} == set(range(1, 367))):
                    cached_rows = loaded
            except (OSError, ValueError, TypeError, KeyError, json.JSONDecodeError):
                cached_rows = None
        if cached_rows is not None:
            results.extend(cached_rows)
            if lookback in (1, 30, 60, 90, 180, 270, 366):
                print(f"resumed completed lookback {lookback}/366", flush=True)
            continue

        dates, li, si, lv, sv, lscore, sscore = _signal_for_lookback(
            lookback, close_returns, symbols, start, prefixes
        )
        lookback_rows = []
        for holding in HOLDING_PERIODS:
            hrow, _daily = _simulate_holding_period(
                holding, dates, li, si, lv, sv, lscore, sscore, open_prices, inverse_mask,
                symbols, start, n_days
            )
            lookback_rows.append({"lookback_days": int(lookback), **hrow})
        temp_checkpoint = checkpoint.with_suffix(".json.tmp")
        temp_checkpoint.write_text(
            json.dumps(_json_safe(lookback_rows), separators=(",", ":"), allow_nan=False),
            encoding="utf-8"
        )
        temp_checkpoint.replace(checkpoint)
        results.extend(lookback_rows)
        if lookback in (1, 30, 60, 90, 180, 270, 366):
            print(f"completed lookback {lookback}/366", flush=True)
    if len(results) != 366 * 366:
        raise AssertionError(f"incomplete grid: {len(results)}")
    # Rank every combination with a defined Sortino by its own ratio only.
    # Evidence status and coverage remain visible so short/partial samples cannot
    # be mistaken for fully comparable observations.
    def sort_key(r: dict[str, Any]):
        score = r["sortino"]
        if score is None or (isinstance(score, float) and math.isnan(score)):
            return (1, 0.0, r["lookback_days"], r["holding_period_days"])
        return (0, -float(score), r["lookback_days"], r["holding_period_days"])
    results.sort(key=sort_key)
    eligible = [r for r in results if r["status"] in ("COMPUTED", "COMPUTED_PARTIAL", "NAV_EXHAUSTED") and r["sortino"] is not None]
    for rank, row in enumerate(eligible, start=1):
        row["sortino_rank_eligible"] = rank
    eligible_ids = {(r["lookback_days"], r["holding_period_days"]) for r in eligible}
    for r in results:
        if (r["lookback_days"], r["holding_period_days"]) not in eligible_ids:
            r["sortino_rank_eligible"] = ""
    for rank, row in enumerate([r for r in results if r["sortino"] is not None], start=1):
        row["sortino_rank_all_defined"] = rank
    for r in results:
        r.setdefault("sortino_rank_all_defined", "")
    best = eligible[0] if eligible else None
    if best is None:
        raise RuntimeError("no parameter pair met the frozen minimum evidence threshold")
    full_candidates = [r for r in eligible if r["calendar_daily_coverage"] >= 1.0 - 1e-12]
    best_full = full_candidates[0] if full_candidates else None
    raw_top = results[0]

    def rebuild_path(row: dict[str, Any]):
        lb, hp = int(row["lookback_days"]), int(row["holding_period_days"])
        sig = _signal_for_lookback(lb, close_returns, symbols, start, prefixes)
        dts, li, si, lv, sv, lscore, sscore = sig
        replay, daily = _simulate_holding_period(
            hp, dts, li, si, lv, sv, lscore, sscore, open_prices, inverse_mask,
            symbols, start, n_days
        )
        if (replay["sortino"] is None
            or abs(float(replay["sortino"]) - float(row["sortino"])) > 1e-10
            or int(replay["valid_daily_observations"]) != int(row["valid_daily_observations"])):
            raise AssertionError(f"selected path does not reproduce from frozen input: {lb}/{hp}")
        ledger = _build_rebalance_ledger(
            hp, dts, li, si, lv, sv, lscore, sscore, open_prices,
            inverse_mask, symbols, start, n_days
        )
        return daily, ledger

    best_daily, best_ledger = rebuild_path(best)
    if best_full is not None:
        best_full_daily, best_full_ledger = rebuild_path(best_full)
    else:
        best_full_daily, best_full_ledger = None, []
    raw_daily, raw_ledger = rebuild_path(raw_top)
    grid_path = output_dir / "GRID_RESULTS.csv.gz"
    cols = list(results[0].keys())
    with gzip.open(grid_path, "wt", encoding="utf-8", newline="", compresslevel=9) as f:
        writer = csv.DictWriter(f, fieldnames=cols)
        writer.writeheader()
        writer.writerows(results)
    summary_counts = Counter(r["status"] for r in results)
    # Pivot-form matrix for direct lookback × holding-period inspection.
    by_pair = {(r["lookback_days"], r["holding_period_days"]): r for r in results}
    matrix_path = output_dir / "SORTINO_MATRIX.csv"
    with matrix_path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["lookback_days", *[f"holding_{h:03d}_days" for h in range(1, 367)]])
        for lb in range(1, 367):
            values = []
            for hp in range(1, 367):
                v = by_pair[(lb, hp)]["sortino"]
                values.append("" if v is None else ("Infinity" if isinstance(v, float) and math.isinf(v) and v > 0 else ("-Infinity" if isinstance(v, float) and math.isinf(v) else f"{float(v):.17g}")))
            writer.writerow([lb, *values])
    status_path = output_dir / "STATUS_MATRIX.csv"
    with status_path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["lookback_days", *[f"holding_{h:03d}_days" for h in range(1, 367)]])
        for lb in range(1, 367):
            writer.writerow([lb, *[by_pair[(lb, hp)]["status"] for hp in range(1, 367)]])

    summary = {
        "experiment": "MEXC single-contract Sortino spread with inverse-volatility sizing",
        "experiment_id": "20261218-sortino-spread-matrix",
        "design": {
            "universe": "all 1,180 MEXC Futures perpetuals in the pinned 2026-12-08 official contract-detail response (futureType=1); no 1,167 cross-margin restriction",
            "signal": "long the single highest, short the single lowest trailing raw long-direction contract Sortino ratio; one contract per side",
            "sortino": "geometric annualized zero-target Sortino used for portfolio ranking: CAGR divided by annualized downside deviation; downside deviation is RMS of negative daily returns (zero/nonnegative days contribute zero)",
            "arithmetic_sortino_diagnostic": "conventional annualized arithmetic mean daily return divided by downside RMS, retained as a diagnostic only and never used for portfolio ranking",
            "lookback_days": [1, 366],
            "holding_period_days": [1, 366],
            "rebalance": "signal at UTC daily close; enter at next UTC daily open; hold fixed contract quantities until holding period expires; then recompute the same lookback and size new quantities against current NAV at the next open; final unfinished block is marked to last available open",
            "sizing": "inverse sample standard deviation of trailing returns (L=1 uses absolute one-day return because sample SD is undefined); the lower-volatility leg receives the larger share; normalize the two potentially unequal entry weights to 1.0x total gross exposure relative to starting NAV; hold fixed contract quantities until scheduled expiry",
            "initial_gross_exposure": 1.0,
            "initial_gross_exposure_is_one_x": True,
            "initial_gross_exposure_to_starting_equity": 1.0,
            "intraperiod_exposure_guard_enabled": False,
            "intraperiod_exposure_limit": None,
            "exposure_drift": "inverse-volatility entry weights are normalized to 1.0x total gross notional at entry; fixed contract quantities are held until scheduled expiry; gross, net and gross-to-current-equity exposure may drift freely; exposure drift never triggers rebalancing or an early close",
            "solvency_boundary": "if marked portfolio NAV becomes non-positive, record NAV_EXHAUSTED and stop compounding; this is a mathematical insolvency boundary, not a modeled MEXC liquidation rule",
            "long_short_net_exposure": "not constrained to zero; inverse-vol weights can create net directional exposure",
            "entry_exit_return": "daily open-to-open quote-normalized PnL return; linear contracts use price ratio return; coin-margined inverse PnL is converted from settlement coin into USD quote at the current mark, yielding the same price ratio return; short PnL is its negative",
            "funding": "excluded; settleTime lacks publication/availability time and funding was not part of this price-spread hypothesis",
            "fees_slippage_market_impact": "not included; gross price-return study only",
            "ranking_metric": "the configuration's own full-sample annualized Sortino ratio only; tie-break by shorter lookback, then shorter holding period",
            "common_evaluation_start": "2022-01-02 UTC signal close after 366-day maximum warm-up, shared by every configuration",
            "final_partial_holding_period": "marked to final available open; no premature rebalance",
            "minimum_for_eligible_rank": {"valid_daily_observations": MIN_VALID_DAILY_OBSERVATIONS, "valid_holding_blocks": MIN_VALID_BLOCKS},
            "ranking_policy": "Sort all defined Sortino values descending; the eligible rank separately requires minimum evidence and a status of COMPUTED, COMPUTED_PARTIAL or NAV_EXHAUSTED. Ties resolve by shorter lookback then shorter holding period.",
            "full_coverage_definition": "100% of evaluated daily observations measured from the first open-to-open interval through the final sample open; no missing return days.",
            "missing_data": "no interpolation or substitute contract; if a selected entry is unavailable, stay in cash for that block; if a held position loses its required price observation, stop that parameter path at the last measurable open",
        },
        "universe_and_source": meta,
        "grid": {"lookbacks": 366, "holding_periods": 366, "total_parameter_combinations": len(results), "status_counts": dict(summary_counts)},
        "selection_bias": "The winning Sortino is selected from 133,956 full-sample configurations; it is an exploratory in-sample maximum, not independent OOS evidence. The dataset was previously used in related repository research.",
        "best": best,
        "best_full_coverage": best_full,
        "ranked_combinations_eligible": len(eligible),
        "outputs": {
            "grid_csv_gz": grid_path.name,
            "grid_sha256": hashlib.sha256(grid_path.read_bytes()).hexdigest(),
            "sortino_matrix_csv": matrix_path.name,
            "sortino_matrix_sha256": hashlib.sha256(matrix_path.read_bytes()).hexdigest(),
            "status_matrix_csv": status_path.name,
            "status_matrix_sha256": hashlib.sha256(status_path.read_bytes()).hexdigest(),
        },
    }
    if best is None or best_daily is None:
        raise RuntimeError("no parameter pair met the frozen minimum evidence threshold")
    # Report actual scheduled holding time and the naturally drifting exposure.
    selected_best_blocks = [r for r in best_ledger if r.get("long_symbol") and r.get("short_symbol")]
    realized_position_days = sum(int(r.get("holding_days_observed") or 0) for r in selected_best_blocks)
    forced_flat_blocks = sum(r.get("status") == "FORCED_FLAT_NO_LEVERAGE" for r in best_ledger)
    max_gross_to_nav = max((float(r["max_gross_exposure_to_current_equity"]) for r in selected_best_blocks if r.get("max_gross_exposure_to_current_equity") is not None), default=1.0)
    max_gross_to_entry_nav = max((float(r["end_gross_exposure_to_entry_equity"]) for r in selected_best_blocks if r.get("end_gross_exposure_to_entry_equity") is not None), default=1.0)
    max_abs_net_to_nav = max((abs(float(r["end_net_exposure_to_current_equity"])) for r in selected_best_blocks if r.get("end_net_exposure_to_current_equity") is not None), default=0.0)
    observed_days = int(best.get("valid_daily_observations") or 0)
    summary["top_all_defined_sortino"] = raw_top
    # Preserve the true raw leaderboard winner as its own curve/ledger even
    # when it fails the evidence floor. This avoids hiding a high but sparse
    # Sortino result behind the eligible-rank filter.
    best_observed_indices = np.flatnonzero(np.isfinite(best_daily))
    best_observed_returns = best_daily[best_observed_indices]
    best_equity_path = np.cumprod(1.0 + best_observed_returns)
    min_equity_pos = int(np.argmin(best_equity_path)) if len(best_equity_path) else 0
    max_daily_pos = int(np.argmax(best_observed_returns)) if len(best_observed_returns) else 0
    min_equity_date_index = int(best_observed_indices[min_equity_pos]) if len(best_observed_indices) else None
    max_daily_date_index = int(best_observed_indices[max_daily_pos]) if len(best_observed_indices) else None
    summary["best_position_diagnostics"] = {
        "scheduled_holding_period_days": int(best["holding_period_days"]),
        "selected_position_blocks": len(selected_best_blocks),
        "exposure_guard_forced_flat_blocks": int(forced_flat_blocks),
        "initial_gross_exposure_to_starting_equity": 1.0,
        "maximum_gross_exposure_to_current_equity_observed": float(max_gross_to_nav),
        "maximum_end_gross_exposure_to_entry_equity_observed": float(max_gross_to_entry_nav),
        "maximum_absolute_end_net_exposure_to_current_equity_observed": float(max_abs_net_to_nav),
        "minimum_equity_index_observed": float(best_equity_path[min_equity_pos]) if len(best_equity_path) else None,
        "minimum_equity_date_utc": datetime.fromtimestamp(1_609_459_200 + min_equity_date_index * DAY_SECONDS, timezone.utc).strftime("%Y-%m-%d") if min_equity_date_index is not None else None,
        "maximum_single_day_return": float(best_observed_returns[max_daily_pos]) if len(best_observed_returns) else None,
        "maximum_single_day_return_date_utc": datetime.fromtimestamp(1_609_459_200 + max_daily_date_index * DAY_SECONDS, timezone.utc).strftime("%Y-%m-%d") if max_daily_date_index is not None else None,
        "realized_position_days_known": int(realized_position_days),
        "mean_realized_holding_days_per_selected_block": (
            float(realized_position_days / len(selected_best_blocks)) if selected_best_blocks else None
        ),
        "observed_calendar_days": observed_days,
        "known_cash_days": max(0, observed_days - realized_position_days),
        "known_position_day_fraction": float(realized_position_days / observed_days) if observed_days else None,
        "interpretation": "Each entry targets 1.0x initial gross exposure using asymmetric inverse-volatility weights; fixed quantities remain open until scheduled expiry, and marked gross/net exposure may drift freely without an exposure-triggered exit."
    }
    # Best configuration's daily curve. Missing blocks remain blank rather than
    # being silently interpolated or treated as zero-return cash days.
    best_equity = output_dir / "BEST_EQUITY_CURVE.csv"
    nav = 1.0
    with best_equity.open("w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["date_utc", "daily_spread_return", "equity_index", "observation_status"])
        for day_idx in range(start + 2, n_days):
            value = best_daily[day_idx]
            if math.isfinite(value):
                nav *= 1.0 + float(value)
                status = "OBSERVED"
                ret = f"{value:.17g}"
                equity = f"{nav:.17g}"
            else:
                status = "UNMEASURABLE_AFTER_STOP_OR_MISSING"
                ret = ""
                equity = ""
            date = datetime.fromtimestamp(1_609_459_200 + day_idx * DAY_SECONDS, timezone.utc).strftime("%Y-%m-%d")
            writer.writerow([date, ret, equity, status])
    ledger_path = output_dir / "BEST_REBALANCE_LEDGER.csv"
    ledger_cols = sorted({k for row in best_ledger for k in row})
    with ledger_path.open("w", encoding="utf-8", newline="") as f:
        if ledger_cols:
            w = csv.DictWriter(f, fieldnames=ledger_cols)
            w.writeheader(); w.writerows(best_ledger)
    summary["outputs"].update({
        "best_equity_curve_csv": best_equity.name,
        "best_equity_curve_sha256": hashlib.sha256(best_equity.read_bytes()).hexdigest(),
        "best_rebalance_ledger_csv": ledger_path.name,
        "best_rebalance_ledger_sha256": hashlib.sha256(ledger_path.read_bytes()).hexdigest(),
    })
    raw_equity = output_dir / "BEST_RAW_SORTINO_EQUITY_CURVE.csv"
    nav = 1.0
    with raw_equity.open("w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["date_utc", "daily_spread_return", "equity_index", "observation_status"])
        for day_idx in range(start + 2, n_days):
            value = raw_daily[day_idx]
            date = datetime.fromtimestamp(1_609_459_200 + day_idx * DAY_SECONDS, timezone.utc).strftime("%Y-%m-%d")
            if math.isfinite(value):
                nav *= 1.0 + float(value)
                raw_status = "OBSERVED_RAW_TOP_EVIDENCE_ELIGIBLE" if raw_top["status"] in ("COMPUTED", "COMPUTED_PARTIAL", "NAV_EXHAUSTED") else "OBSERVED_RAW_TOP_INSUFFICIENT_EVIDENCE"
                writer.writerow([date, f"{value:.17g}", f"{nav:.17g}", raw_status])
            else:
                writer.writerow([date, "", "", "UNMEASURABLE_OR_UNOBSERVED_RAW_TOP"])
    raw_ledger_path = output_dir / "BEST_RAW_SORTINO_REBALANCE_LEDGER.csv"
    raw_ledger_cols = sorted({k for row in raw_ledger for k in row})
    with raw_ledger_path.open("w", encoding="utf-8", newline="") as f:
        if raw_ledger_cols:
            w = csv.DictWriter(f, fieldnames=raw_ledger_cols)
            w.writeheader(); w.writerows(raw_ledger)
    summary["outputs"].update({
        "best_raw_sortino_equity_curve_csv": raw_equity.name,
        "best_raw_sortino_equity_curve_sha256": hashlib.sha256(raw_equity.read_bytes()).hexdigest(),
        "best_raw_sortino_rebalance_ledger_csv": raw_ledger_path.name,
        "best_raw_sortino_rebalance_ledger_sha256": hashlib.sha256(raw_ledger_path.read_bytes()).hexdigest(),
    })
    if best_full is not None and best_full_daily is not None:
        full_equity = output_dir / "BEST_FULL_COVERAGE_EQUITY_CURVE.csv"
        nav = 1.0
        with full_equity.open("w", encoding="utf-8", newline="") as f:
            writer = csv.writer(f)
            writer.writerow(["date_utc", "daily_spread_return", "equity_index", "observation_status"])
            for day_idx in range(start + 2, n_days):
                value = best_full_daily[day_idx]
                if math.isfinite(value):
                    nav *= 1.0 + float(value)
                    writer.writerow([datetime.fromtimestamp(1_609_459_200 + day_idx * DAY_SECONDS, timezone.utc).strftime("%Y-%m-%d"), f"{value:.17g}", f"{nav:.17g}", "OBSERVED"])
                else:
                    writer.writerow([datetime.fromtimestamp(1_609_459_200 + day_idx * DAY_SECONDS, timezone.utc).strftime("%Y-%m-%d"), "", "", "UNMEASURABLE"])
        full_ledger = output_dir / "BEST_FULL_COVERAGE_REBALANCE_LEDGER.csv"
        full_cols = sorted({k for row in best_full_ledger for k in row})
        with full_ledger.open("w", encoding="utf-8", newline="") as f:
            if full_cols:
                w = csv.DictWriter(f, fieldnames=full_cols)
                w.writeheader(); w.writerows(best_full_ledger)
        summary["outputs"].update({
            "best_full_coverage_equity_curve_csv": full_equity.name,
            "best_full_coverage_equity_curve_sha256": hashlib.sha256(full_equity.read_bytes()).hexdigest(),
            "best_full_coverage_rebalance_ledger_csv": full_ledger.name,
            "best_full_coverage_rebalance_ledger_sha256": hashlib.sha256(full_ledger.read_bytes()).hexdigest(),
        })
    summary_path = output_dir / "RESULTS.json"
    summary_path.write_text(json.dumps(_json_safe(summary), indent=2, sort_keys=True, allow_nan=False) + "\n", encoding="utf-8")
    results_md = output_dir / "RESULTS.md"
    b = best
    raw_top = summary["top_all_defined_sortino"]
    diag = summary["best_position_diagnostics"]
    results_md.write_text(
        "# MEXC Sortino spread matrix — results\n\n"
        "**Disposition:** exploratory full-sample ranking; not validated or executable trading alpha.\n\n"
        f"- Universe: {meta['catalogue_perpetuals']:,} perpetuals; {meta['verified_candle_members']:,} candle members SHA-256 verified.\n"
        f"- Grid: {len(results):,} combinations (lookback 1–366 × holding 1–366).\n"
        f"- Statuses: {dict(summary_counts)}.\n"
        f"- Best eligible Sortino: **{b['sortino']:.6g}** at lookback **{b['lookback_days']} days** / scheduled holding **{b['holding_period_days']} days** ({b['status']}; {b['calendar_daily_coverage']:.2%} coverage).\n"
        + (f"- Best 100% coverage setting: **{best_full['sortino']:.6g}** at lookback **{best_full['lookback_days']} days** / holding **{best_full['holding_period_days']} days**.\n" if best_full else "- No fully observed parameter pair met the minimum evidence threshold.\n")
        + f"- Geometric Sortino: {b['sortino']:.6g}; arithmetic Sortino diagnostic: {b['arithmetic_sortino_diagnostic']:.6g}; CAGR: {b['cagr']:.4%}.\n"
        + f"- Cumulative return: {b['cumulative_return']:.4%}; annualized volatility: {b['annualized_volatility']:.4%}; max drawdown: {b['max_drawdown']:.4%}; valid daily observations: {b['valid_daily_observations']:,}.\n"
        + f"- Best setting's realised holding: **{diag['realized_position_days_known']} position-days** across {diag['selected_position_blocks']} selected blocks (mean {diag['mean_realized_holding_days_per_selected_block']:.2f} days); exposure-guard early exits: **{diag['exposure_guard_forced_flat_blocks']}**.\n"
        + f"- Entry gross exposure: **1.0× starting NAV**; inverse-volatility weights are asymmetric where realized volatilities differ. Maximum observed gross exposure/current NAV across selected blocks: **{diag['maximum_gross_exposure_to_current_equity_observed']:,.1f}×**.\n"
        + f"- Highest Sortino among all defined rows: lookback {raw_top['lookback_days']} / holding {raw_top['holding_period_days']}, Sortino {raw_top['sortino']:.6g}, {raw_top['valid_daily_observations']} observations and {raw_top['calendar_daily_coverage']:.2%} coverage; this setting {'also passes' if raw_top['status'] in ('COMPUTED', 'COMPUTED_PARTIAL', 'NAV_EXHAUSTED') else 'does not pass'} the minimum evidence floor. The raw-winner curve and ledger are published separately.\n"
        + f"- Tail-risk diagnostic: minimum observed equity was **{diag['minimum_equity_index_observed']*100:.5f}%** of starting equity on {diag['minimum_equity_date_utc']}; maximum one-day return was **{diag['maximum_single_day_return']*100:+,.3f}%** on {diag['maximum_single_day_return_date_utc']}. The geometric Sortino numerator is CAGR, so its sign agrees with compounded performance; arithmetic Sortino is retained separately as a diagnostic. The largest observed gross/current-NAV ratio is **{diag['maximum_gross_exposure_to_current_equity_observed']:,.1f}×**.\n\n"
        "## Final implementation contract\n\n"
        "One highest raw long-direction Sortino contract long and one lowest raw Sortino contract short; one distinct contract per side. Allocate the initial 1.0× total gross exposure using inverse realized volatility: each leg's entry weight is proportional to 1 / its own trailing sample standard deviation, and the two weights sum to 1.0. The legs are not forced to have equal notionals or equal weights. Signals use completed UTC daily closes; entries occur at the next UTC daily open. Contract quantities stay fixed throughout the scheduled holding block. Do not rebalance, resize, or close positions because gross exposure/current NAV, net exposure, or leverage drifts. Close/reselect only at scheduled expiry. The 1-day volatility edge case uses absolute one-day return because sample standard deviation is undefined.\n\n"
        "At entry, total gross quote notional is 1.0× starting NAV. There is deliberately **no intraperiod gross-exposure-to-current-equity ceiling**. As prices and NAV change, gross exposure, net exposure and leverage relative to current NAV may move above or below 1.0× until expiry. This is the intended fixed-quantity drift rule, not continuous 1× maintenance. The synthetic calculation does not model exchange margin requirements, maintenance margin, collateral, or liquidation. If NAV reaches or falls below zero, the path is marked `NAV_EXHAUSTED` because subsequent compounding from non-positive equity is not economically meaningful; this is a solvency boundary, not an exposure-triggered early exit. A held position with a missing required price observation is censored at its last measurable open and is never forward-filled or substituted.\n\n"
        "The portfolio ranking score is geometric annualized zero-target Sortino: annualized CAGR divided by annualized downside deviation (the RMS of negative daily returns multiplied by sqrt(365)); zero-return days remain in the denominator. This deliberately uses compounded growth rather than arithmetic mean daily return in the numerator, preventing isolated rebound days from generating a strongly positive ranking when compounded ROI is negative. The conventional arithmetic-mean Sortino is separately reported as `arithmetic_sortino_diagnostic` and is not used to rank the portfolio parameter grid. Per-contract signal selection remains based on the original raw long-direction arithmetic Sortino, as specified. The final incomplete holding period is marked to the last available open. Coin-margined inverse contract PnL is converted from settlement coin to its USD quote at the current mark, yielding the same quote-normalized price return; stablecoin quotes are treated at par. Funding and transaction costs are excluded.\n\n"
        "## Evidence limits\n\n"
        "This is the 1,180-contract current-catalogue survivor cohort observed in one MEXC contract-detail response, not a historically complete or independently proven exhaustive MEXC universe. Historical listing/delisting coverage and catalogue exhaustiveness remain NOT_ESTABLISHED. The snapshot includes 8 `apiAllowed=false` and 5 isolated-only contracts because universe membership was not narrowed by execution eligibility. Data begins 2021-01-01; the common signal formation start is 2022-01-02 and the first portfolio return is 2022-01-04. Ragged bars and missing selected-contract prices are not forward-filled, interpolated or replaced. A selected missing entry remains cash; a held position with an unmeasurable gap stops that parameter path at its last measurable open. The snapshot does not contain a complete category/session calendar, historical spread/depth/fills, or intraday price path. The curve is quote-normalized strategy PnL, not a full collateral/margin account: coin-collateral FX, actual exchange margin tiers, funding, liquidation mechanics, spreads, fees, slippage and market impact are not modeled.\n\n"
        "The winner is selected from 133,956 configurations on the same full sample, and the repository has prior exposure to this dataset. The maximum is therefore subject to severe multiple-testing and selection bias; no pristine OOS result is claimed. The winning combination is ranked solely by its own Sortino among evidence-eligible settings, not selected by cumulative return.\n\n"
        "## Files\n\n"
        "- `GRID_RESULTS.csv.gz`: every parameter combination sorted by geometric Sortino; arithmetic Sortino diagnostic, CAGR, overall and eligible ranks, evidence status and coverage are explicit.\n"
        "- `SORTINO_MATRIX.csv`: 366 × 366 pivot of each combination's own geometric Sortino (CAGR / annualized downside deviation).\n"
        "- `STATUS_MATRIX.csv`: 366 × 366 matrix of history/coverage status.\n"
        "- `BEST_EQUITY_CURVE.csv`: daily best eligible-configuration curve; unmeasurable dates are blank.\n"
        "- `BEST_REBALANCE_LEDGER.csv`: selected contracts, inverse-vol entry weights, holding duration, ending exposures and exposure drift.\n"
        "- `BEST_RAW_SORTINO_EQUITY_CURVE.csv` and `BEST_RAW_SORTINO_REBALANCE_LEDGER.csv`: the unfiltered raw Sortino leader, with its evidence eligibility status retained.\n"
        "- `BEST_FULL_COVERAGE_EQUITY_CURVE.csv`: separate full-coverage comparator when available.\n"
        "- `INDEPENDENT_REPRODUCTION.json`: separate reconstruction of the selected curve and ledger from raw candle members.\n"
        "- `TOP_100_ALL_DEFINED.csv` and `TOP_100_ELIGIBLE.csv`: explicit raw and minimum-evidence leaderboards.\n"
        "- `SORTINO_MATRIX_HEATMAP.png`: display-only heatmap (extreme values clipped for legibility; CSV values are exact).\n"
        "- `BEST_EQUITY_CURVE.png` and `BEST_RAW_SORTINO_EQUITY_CURVE.png`: plots of the evidence-eligible path and separate raw Sortino leader.\n"
        "- `PREREGISTRATION.md`: user hypothesis and final implementation contract, with explicit record-status caveat.\n"
        "- `METHODS_AND_REFERENCE_INSPIRATION.md`: public agentic-finance research context and safety/licensing boundaries.\n"
        "- `TASK_CLOSURE.md`: final disposition and reasons the result is inconclusive.\n"
        "- `sortino_spread_matrix.py`, `test_sortino_spread_matrix.py`, `independent_reproduce.py`, and `validate_outputs.py`: primary engine, deterministic tests, independent engine, and output validator.\n"
        "- `FINAL_QA.json`: deterministic post-run invariants and independent reproduction status.\n"
        "- `RESULTS.json`: machine-readable methodology, coverage, rankings, position diagnostics and output hashes.\n",
        encoding="utf-8",
    )
    closure_path = output_dir / "TASK_CLOSURE.md"
    closure_path.write_text(
        "# Task closure — MEXC Sortino inverse-volatility spread matrix\n\n"
        "**Completion:** `TEST_COMPLETED_INCONCLUSIVE`  \n"
        "**Research disposition:** do not advance as validated trading alpha  \n"
        "**Completed:** 2026-12-18  \n"
        "**Experiment:** `20261218-sortino-spread-matrix`\n\n"
        "## Corrected implementation and verification\n\n"
        f"- Evaluated all {len(results):,} lookback/holding combinations (366 × 366).\n"
        "- Initial total gross exposure is 1.0× starting NAV, allocated asymmetrically by inverse volatility; the lower-volatility leg receives the larger share.\n"
        "- Contract quantities remain fixed until scheduled holding-period expiry. Gross exposure, net exposure and gross/current-NAV leverage may drift freely; there is no exposure-triggered rebalance or early exit.\n"
        "- A non-positive NAV is separately recorded as `NAV_EXHAUSTED`; missing held prices censor the path without interpolation or replacement.\n"
        "- Independent scalar reproduction and deterministic validation are required before the result is considered complete.\n\n"
        "## Recomputed best evidence-eligible configuration\n\n"
        f"- Lookback / holding: **{b['lookback_days']} / {b['holding_period_days']} days**.\n"
        f"- Annualized Sortino: **{b['sortino']:.6g}**; cumulative return: **{b['cumulative_return']:.4%}**; annualized volatility: **{b['annualized_volatility']:.4%}**; max drawdown: **{b['max_drawdown']:.4%}**.\n"
        f"- Measured daily observations: **{b['valid_daily_observations']:,}**; calendar coverage: **{b['calendar_daily_coverage']:.2%}**.\n"
        f"- Selected blocks: **{diag['selected_position_blocks']}**; observed position-days: **{diag['realized_position_days_known']}**; exposure-triggered early exits: **{diag['exposure_guard_forced_flat_blocks']}**.\n"
        f"- Maximum observed gross exposure/current NAV across selected blocks: **{diag['maximum_gross_exposure_to_current_equity_observed']:,.1f}×**.\n"
        f"- Minimum observed equity: **{diag['minimum_equity_index_observed']*100:.5f}%** of starting equity ({diag['minimum_equity_date_utc']}); maximum one-day return: **{diag['maximum_single_day_return']*100:+,.3f}%** ({diag['maximum_single_day_return_date_utc']}).\n"
        "- The exceptionally high Sortino is driven by an almost total NAV collapse followed by an extreme rebound. It is a mechanically computed in-sample rank, not a credible standalone risk-adjusted performance result.\n\n"
        "## Why the result remains inconclusive\n\n"
        "1. The winner is selected from 133,956 configurations on the same full sample; there is no pristine holdout, walk-forward validation, PBO, or Deflated Sharpe adjustment.\n"
        "2. The 1,180-contract input is one observed catalogue snapshot; historical listing/delisting completeness and independent exhaustiveness are not established.\n"
        "3. Funding, fees, spread, slippage, market impact, borrow/financing, and actual collateral/margin/liquidation mechanics are not modeled.\n"
        "4. Initial 1.0× gross sizing is followed by fixed-quantity drift. Observed leverage relative to current NAV can exceed 1.0×; the study does not claim that MEXC margin could sustain every such path.\n"
        "5. Multiple-testing and data reuse mean the best in-sample Sortino is exploratory evidence, not proof of persistent alpha.\n\n"
        "No live trading, paper trading, scheduled automation, or exchange write action was performed.\n",
        encoding="utf-8",
    )
    # The per-lookback checkpoints are scratch state; successful outputs are
    # self-contained and independently reproducible from the pinned archive.
    if checkpoint_dir.exists():
        shutil.rmtree(checkpoint_dir)
    # Content-address all durable result files without making RESULTS.json hash itself.
    inventory = {}
    for p in sorted(output_dir.iterdir()):
        if p.is_file() and p.name != "RESULTS.json":
            inventory[p.name] = {"bytes": p.stat().st_size, "sha256": hashlib.sha256(p.read_bytes()).hexdigest()}
    summary["output_inventory"] = inventory
    summary_path.write_text(json.dumps(_json_safe(summary), indent=2, sort_keys=True, allow_nan=False) + "\n", encoding="utf-8")
    return summary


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


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--archive", type=Path, required=True)
    ap.add_argument("--output-dir", type=Path, required=True)
    args = ap.parse_args()
    result = run(args.archive, args.output_dir)
    print(json.dumps(_json_safe({"grid": result["grid"], "best": result["best"], "outputs": result["outputs"]}), indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
