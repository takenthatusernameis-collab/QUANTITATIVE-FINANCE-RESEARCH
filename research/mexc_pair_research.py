#!/usr/bin/env python3
"""MEXC all-pairs systematic long/short research; historical/offline only."""
from __future__ import annotations
import argparse, csv, datetime as dt, hashlib, json, math, statistics, gc, collections
from pathlib import Path
from typing import Any
import numpy as np
from scipy.stats import t as student_t
from statsmodels.tsa.adfvalues import mackinnonp
from mexc_strategy_universe import DEFAULT_DATA, load_panels

ROOT = Path(__file__).resolve().parents[1]
STUDY_DIR = ROOT / "research/experiments/20261208-all-pairs-systematic-long-short"
EXPECTED_ARTIFACT_ID = 16097339015
EXPECTED_ARTIFACT_SHA256 = "901008ea4d4e35297e21903bb3d958c39d0269be9aa21f72300cba685d152ef6"
EXPECTED_SOURCE_MANIFEST_SHA256 = "f481853abf61364959b835c7ea42c8d69760b1f1b5d137e2ee532b7088ce7c5f"
EXPECTED_CANDLE_SHA256 = "82e7b3f7599b90bcf178a72d66e098a03105c21ea1ffabfa5baff8adab0f9f24"
EXPECTED_FUNDING_SHA256 = "f9c5319a769870b6f6efe150bf21a9d96f84733acd9c6ec682720b52bc6c62ed"
EXPECTED_SYMBOLS = 256
EXPECTED_DAYS = 731
SECONDS_PER_DAY = 86400
DEVELOPMENT_END = math.floor(0.60 * EXPECTED_DAYS)  # index 438, exclusive
VALIDATION_END = math.floor(0.80 * EXPECTED_DAYS)   # index 584, exclusive
RELATIVE_LOOKBACK = 50
REBALANCE_DAYS = 5
COINTEGRATION_WINDOW = 120
COINTEGRATION_ADF_LAGS = 5
ENTRY_Z = 2.0
EXIT_Z = 0.5
MAX_HOLD_DAYS = 20
FEE_PER_SIDE = 0.0008
SLIPPAGE_BPS = (0.0, 2.5, 5.0, 10.0)
BASE_SLIPPAGE_BPS = 5.0
FDR_Q = 0.05
FDR_METHOD = "BY"  # Benjamini-Yekutieli: robust to arbitrary dependence across shared-asset pairs.
HAC_BANDWIDTH_BLOCKS = 1  # fixed before validation; blocks do not overlap but adjacent dependence is allowed.
FINAL_HOLDOUT_COMPROMISED = True  # Prior exploratory look-ahead pass exposed nominal holdout outputs.
MIN_COINTEGRATION_STATIONARY_FRACTION = 0.60
MAX_COINTEGRATION_BETA_CV = 0.50
MAX_COINTEGRATION_MEDIAN_ABS_NET_EXPOSURE = 0.25
MAX_COINTEGRATION_P90_ABS_NET_EXPOSURE = 0.50
MIN_COINTEGRATION_ENTRIES = 3
MAX_RELATIVE_STRENGTH_P90_ABS_NET_EXPOSURE = 0.25


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def utc_text(ts: int) -> str:
    return dt.datetime.fromtimestamp(int(ts), tz=dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def enumerate_pairs(symbols: list[str]) -> list[tuple[int, int]]:
    if len(symbols) != EXPECTED_SYMBOLS or len(set(symbols)) != EXPECTED_SYMBOLS:
        raise ValueError("pair enumeration requires exactly 256 unique symbols")
    return [(i, j) for i in range(len(symbols)) for j in range(i + 1, len(symbols))]


def adjust_fdr(pvalues: np.ndarray | list[float], method: str = FDR_METHOD) -> np.ndarray:
    """Return monotone adjusted q-values using BH or BY."""
    p = np.asarray(pvalues, dtype=float)
    if p.ndim != 1:
        raise ValueError("p-values must be one-dimensional")
    if not len(p):
        return np.asarray([], dtype=float)
    p = np.where(np.isfinite(p), np.clip(p, 0.0, 1.0), 1.0)
    order = np.argsort(p, kind="mergesort")
    m = len(p)
    factor = float(np.sum(1.0 / np.arange(1, m + 1))) if method.upper() == "BY" else 1.0
    if method.upper() not in {"BH", "BY"}:
        raise ValueError("method must be BH or BY")
    ranks = np.arange(1, m + 1, dtype=float)
    adjusted_sorted = p[order] * m * factor / ranks
    adjusted_sorted = np.minimum.accumulate(adjusted_sorted[::-1])[::-1]
    q = np.empty(m, dtype=float)
    q[order] = np.minimum(adjusted_sorted, 1.0)
    return q


def one_sided_hac_mean_pvalue(values: np.ndarray | list[float], bandwidth: int = HAC_BANDWIDTH_BLOCKS) -> float:
    """One-sided H1: mean>0 using a Bartlett/Newey-West long-run variance.

    The small-sample t reference (n-1 degrees of freedom) is deliberately
    conservative; the predeclared HAC bandwidth is one non-overlapping block.
    """
    x = np.asarray(values, dtype=float)
    x = x[np.isfinite(x)]
    n = len(x)
    if n < 8:
        return 1.0
    mean = float(np.mean(x))
    centered = x - mean
    gamma0 = float(np.dot(centered, centered) / n)
    long_run = gamma0
    for lag in range(1, min(int(bandwidth), n - 1) + 1):
        gamma = float(np.dot(centered[lag:], centered[:-lag]) / n)
        weight = 1.0 - lag / (int(bandwidth) + 1.0)
        long_run += 2.0 * weight * gamma
    if not math.isfinite(long_run) or long_run <= 1e-18:
        return 1.0
    se = math.sqrt(long_run / n)
    if not math.isfinite(se) or se <= 0.0:
        return 1.0
    stat = mean / se
    if not math.isfinite(stat):
        return 1.0
    return float(student_t.sf(stat, df=n - 1))


def one_sided_t_pvalue(values: np.ndarray | list[float]) -> float:
    """Backward-compatible alias for the predeclared HAC mean test."""
    return one_sided_hac_mean_pvalue(values)


def engle_granger_pvalue_batch(x: np.ndarray, y: np.ndarray, maxlag: int = COINTEGRATION_ADF_LAGS) -> np.ndarray:
    """Engle-Granger residual ADF p-values (constant in first stage; N=2 critical values).

    This is the same fixed-lag test as statsmodels.tsa.stattools.coint(...,
    trend='c', maxlag=maxlag, autolag=None), computed in batches for all pairs.
    The ADF regression has no intercept because its residuals come from a
    first-stage regression with an intercept.
    """
    x = np.asarray(x, dtype=float)
    y = np.asarray(y, dtype=float)
    if x.ndim != 2 or y.shape != x.shape:
        raise ValueError("Engle-Granger inputs must be matching 2D arrays")
    batch, n = x.shape
    out = np.ones(batch, dtype=float)
    if n <= maxlag + 10:
        return out
    finite = np.isfinite(x).all(axis=1) & np.isfinite(y).all(axis=1)
    xbar = np.mean(x, axis=1)
    ybar = np.mean(y, axis=1)
    xc = x - xbar[:, None]
    yc = y - ybar[:, None]
    denom = np.sum(xc * xc, axis=1)
    valid = finite & np.isfinite(denom) & (denom > 1e-14)
    if not np.any(valid):
        return out
    beta = np.zeros(batch, dtype=float)
    beta[valid] = np.sum(xc[valid] * yc[valid], axis=1) / denom[valid]
    resid = yc - beta[:, None] * xc
    de = np.diff(resid, axis=1)
    ydep = de[:, maxlag:]
    cols = [resid[:, maxlag:-1]]
    for lag in range(1, maxlag + 1):
        cols.append(de[:, maxlag - lag:-lag])
    design = np.stack(cols, axis=2)
    ids = np.flatnonzero(valid)
    if not len(ids):
        return out
    X = design[ids]
    yy = ydep[ids]
    xtx = np.einsum("bni,bnj->bij", X, X, optimize=True)
    xty = np.einsum("bni,bn->bi", X, yy, optimize=True)
    # Filter singular first so a single degenerate pair cannot force a slow
    # per-row fallback for an entire otherwise valid batch.
    sign, _ = np.linalg.slogdet(xtx)
    good_matrix = np.isfinite(sign) & (sign != 0)
    if np.any(good_matrix):
        gram = xtx[good_matrix]
        target = xty[good_matrix]
        xx = X[good_matrix]
        yy_good = yy[good_matrix]
        try:
            coef = np.linalg.solve(gram, target[..., None])[..., 0]
            inv = np.linalg.inv(gram)
            err = yy_good - np.einsum("bni,bi->bn", xx, coef)
            nobs, k = yy_good.shape[1], xx.shape[2]
            s2 = np.sum(err * err, axis=1) / (nobs - k)
            se = np.sqrt(np.maximum(0.0, s2 * inv[:, 0, 0]))
            tstat = coef[:, 0] / se
            good = np.isfinite(tstat) & np.isfinite(se) & (se > 0)
            pvals = np.ones(len(tstat), dtype=float)
            pvals[good] = np.asarray([
                mackinnonp(float(t), regression="c", N=2) for t in tstat[good]
            ], dtype=float)
            out[ids[good_matrix]] = np.clip(pvals, 0.0, 1.0)
        except np.linalg.LinAlgError:
            # Ill-conditioned rows fail closed instead of being called stationary.
            pass

    return out


def build_aligned_panels(candles: dict[str, list[dict[str, Any]]], funding: dict[str, list[tuple[int, float]]], symbols: list[str]):
    if len(symbols) != EXPECTED_SYMBOLS or sorted(candles) != symbols or sorted(funding) != symbols:
        raise ValueError("candle/funding symbol sets do not match the frozen 256-symbol cohort")
    start = max(candles[s][0]["time"] for s in symbols)
    end = min(candles[s][-1]["time"] for s in symbols)
    calendar = list(range(start, end + SECONDS_PER_DAY, SECONDS_PER_DAY))
    if len(calendar) != EXPECTED_DAYS:
        raise ValueError(f"expected 731 common daily bars, got {len(calendar)}")
    if utc_text(calendar[0]) != "2024-12-07T00:00:00Z" or utc_text(calendar[-1]) != "2026-12-07T00:00:00Z":
        raise ValueError("unexpected common calendar bounds")
    opens = np.empty((len(symbols), len(calendar)), dtype=float)
    closes = np.empty_like(opens)
    ts_index = {ts: i for i, ts in enumerate(calendar)}
    for row, symbol in enumerate(symbols):
        by_time = {bar["time"]: bar for bar in candles[symbol]}
        if any(ts not in by_time for ts in calendar):
            raise ValueError(f"{symbol} lacks a common daily candle")
        for col, ts in enumerate(calendar):
            bar = by_time[ts]
            opens[row, col] = float(bar["open"])
            closes[row, col] = float(bar["close"])
    if not np.isfinite(opens).all() or not np.isfinite(closes).all() or np.any(opens <= 0) or np.any(closes <= 0):
        raise ValueError("non-finite or non-positive common prices")
    funding_rates = np.zeros((len(symbols), len(calendar) - 1), dtype=float)
    for row, symbol in enumerate(symbols):
        for event_ts, rate in funding[symbol]:
            # Settlement in (open[i], open[i+1]] is attributed to interval i;
            # a settlement exactly at open[i+1] belongs to the preceding interval.
            idx = int(np.searchsorted(calendar, int(event_ts), side="left") - 1)
            if 0 <= idx < len(calendar) - 1:
                if math.isfinite(float(rate)):
                    funding_rates[row, idx] += float(rate)
    return calendar, opens, closes, np.log(closes), funding_rates


def restrict_to_development_validation(opens: np.ndarray, closes: np.ndarray,
                                       log_closes: np.ndarray, funding_rates: np.ndarray):
    """Return copies of only the first 584 bars/583 intervals.

    The nominal final 20% was exposed by a prior look-ahead exploratory pass.
    These arrays physically omit indices 584..730 before any research function
    receives price or funding data. Calendar metadata may still describe bounds.
    """
    arrays = (np.asarray(opens), np.asarray(closes), np.asarray(log_closes), np.asarray(funding_rates))
    if arrays[0].ndim != 2 or arrays[0].shape[1] < VALIDATION_END:
        raise ValueError("price arrays must include development and validation bars")
    if any(a.shape != arrays[0].shape for a in arrays[:3]):
        raise ValueError("open/close/log-close arrays must have matching shapes")
    if arrays[3].shape != (arrays[0].shape[0], arrays[0].shape[1] - 1):
        raise ValueError("funding array must have one column per open-to-open interval")
    return (arrays[0][:, :VALIDATION_END].copy(),
            arrays[1][:, :VALIDATION_END].copy(),
            arrays[2][:, :VALIDATION_END].copy(),
            arrays[3][:, :VALIDATION_END - 1].copy())


def relative_strength_screen(symbols: list[str], opens: np.ndarray, log_closes: np.ndarray, dev_end: int = DEVELOPMENT_END):
    """Vectorized all-pairs 50-day relative-strength development screen."""
    pairs = enumerate_pairs(symbols)
    pair_array = np.asarray(pairs, dtype=np.int32)
    ii, jj = pair_array[:, 0], pair_array[:, 1]
    signals = list(range(RELATIVE_LOOKBACK, dev_end - 6, REBALANCE_DAYS))
    if len(signals) < 10:
        raise ValueError("insufficient development blocks for relative-strength screen")
    fee = FEE_PER_SIDE + BASE_SLIPPAGE_BPS / 10000.0
    blocks = np.empty((len(pairs), len(signals)), dtype=float)
    previous_sign = None
    previous_entry = None
    for k, t in enumerate(signals):
        entry, exit_idx = t + 1, t + 6
        momentum = log_closes[:, t] - log_closes[:, t - RELATIVE_LOOKBACK]
        sign = np.where(momentum[ii] >= momentum[jj], 1.0, -1.0)
        ri = opens[ii, exit_idx] / opens[ii, entry] - 1.0
        rj = opens[jj, exit_idx] / opens[jj, entry] - 1.0
        gross = 0.5 * sign * (ri - rj)
        if previous_sign is None:
            turnover = np.ones(len(pairs), dtype=float)
        else:
            old_i = 0.5 * previous_sign * opens[ii, entry] / opens[ii, previous_entry]
            old_j = -0.5 * previous_sign * opens[jj, entry] / opens[jj, previous_entry]
            turnover = np.abs(0.5 * sign - old_i) + np.abs(-0.5 * sign - old_j)
        blocks[:, k] = gross - fee * turnover
        previous_sign, previous_entry = sign, entry
    terminal_idx = signals[-1] + 6
    terminal_turnover = (0.5 * np.abs(previous_sign) * opens[ii, terminal_idx] / opens[ii, previous_entry] +
                         0.5 * np.abs(previous_sign) * opens[jj, terminal_idx] / opens[jj, previous_entry])
    blocks[:, -1] -= fee * terminal_turnover
    means = np.mean(blocks, axis=1)
    sd = np.std(blocks, axis=1, ddof=1)
    gamma0 = np.mean((blocks - means[:, None]) ** 2, axis=1)
    centered = blocks - means[:, None]
    gamma1 = np.sum(centered[:, 1:] * centered[:, :-1], axis=1) / blocks.shape[1]
    long_run = gamma0 + gamma1  # Bartlett weight at lag 1 with bandwidth 1.
    se = np.sqrt(np.maximum(long_run, 0.0) / blocks.shape[1])
    stat = np.divide(means, se, out=np.zeros_like(means), where=se > 1e-14)
    pvals = student_t.sf(stat, df=blocks.shape[1] - 1)
    pvals = np.where(np.isfinite(pvals) & (se > 1e-14), pvals, 1.0)
    rows = []
    for k, (i, j) in enumerate(pairs):
        rows.append({
            "symbol_x": symbols[i], "symbol_y": symbols[j],
            "development_blocks": len(signals),
            "mean_5day_net_pnl": float(means[k]),
            "sum_net_pnl": float(np.sum(blocks[k])),
            "hac_t_statistic": float(stat[k]),
            "p_value_one_sided_positive": float(pvals[k]),
        })
    return rows, signals


def cointegration_development_screen(symbols: list[str], log_closes: np.ndarray, dev_end: int = DEVELOPMENT_END, batch_size: int = 256):
    pairs = enumerate_pairs(symbols)
    pxy, pyx = [], []
    pair_array = np.asarray(pairs, dtype=int)
    for start in range(0, len(pairs), batch_size):
        batch = pair_array[start:start + batch_size]
        x = log_closes[batch[:, 0], :dev_end]
        y = log_closes[batch[:, 1], :dev_end]
        pxy.extend(engle_granger_pvalue_batch(x, y).tolist())
        pyx.extend(engle_granger_pvalue_batch(y, x).tolist())
    pxy = np.asarray(pxy, dtype=float)
    pyx = np.asarray(pyx, dtype=float)
    symmetric_p = np.maximum(pxy, pyx)  # intersection-union: both directions must reject.
    q_by = adjust_fdr(symmetric_p, "BY")
    q_bh = adjust_fdr(symmetric_p, "BH")
    rows = []
    for (i, j), a, b, p, by, bh in zip(pairs, pxy, pyx, symmetric_p, q_by, q_bh):
        rows.append({
            "symbol_x": symbols[i], "symbol_y": symbols[j],
            "p_x_on_y": float(a), "p_y_on_x": float(b),
            "symmetric_p_value": float(p), "q_value_BY": float(by), "q_value_BH": float(bh),
            "selected_BY_5pct": bool(by <= FDR_Q), "selected_BH_5pct": bool(bh <= FDR_Q),
        })
    return rows


def fit_pair_window(x: np.ndarray, y: np.ndarray):
    """Canonical log(y) = alpha + beta*log(x); symmetric EG p must be < 5%."""
    x = np.asarray(x, dtype=float)
    y = np.asarray(y, dtype=float)
    if len(x) != COINTEGRATION_WINDOW or len(y) != COINTEGRATION_WINDOW:
        return None
    if not np.isfinite(x).all() or not np.isfinite(y).all():
        return None
    xc = x - float(np.mean(x))
    yc = y - float(np.mean(y))
    denom = float(np.dot(xc, xc))
    if denom <= 1e-14:
        return None
    beta = float(np.dot(xc, yc) / denom)
    alpha = float(np.mean(y) - beta * np.mean(x))
    residual = y - alpha - beta * x
    resid_sd = float(np.std(residual, ddof=1))
    if not math.isfinite(beta) or not math.isfinite(resid_sd) or resid_sd <= 1e-12:
        return None
    z = float((residual[-1] - float(np.mean(residual))) / resid_sd)
    p_xy = float(engle_granger_pvalue_batch(x[None, :], y[None, :])[0])
    p_yx = float(engle_granger_pvalue_batch(y[None, :], x[None, :])[0])
    p_symmetric = max(p_xy, p_yx)
    return {"alpha": alpha, "beta": beta, "residual_sd": resid_sd, "z": z,
            "p_xy": p_xy, "p_yx": p_yx, "p_symmetric": p_symmetric,
            "stationary": bool(p_symmetric < 0.05 and beta > 0)}


def block_metrics(blocks: list[float]) -> dict[str, float | int | None]:
    x = np.asarray(blocks, dtype=float)
    if not len(x):
        return {"blocks": 0, "total_return": 0.0, "mean_5day_pnl": 0.0, "annualized_sharpe": None, "max_drawdown_5day": 0.0, "win_rate": 0.0}
    mean = float(np.mean(x))
    sd = float(np.std(x, ddof=1)) if len(x) > 1 else 0.0
    sharpe = mean / sd * math.sqrt(365.25 / REBALANCE_DAYS) if sd > 0 else None
    equity = 1.0 + np.cumsum(x)
    peaks = np.maximum.accumulate(np.concatenate(([1.0], equity)))
    equity_with_start = np.concatenate(([1.0], equity))
    drawdowns = equity_with_start / peaks - 1.0
    return {
        "blocks": int(len(x)), "total_return": float(np.sum(x)), "mean_5day_pnl": mean,
        "annualized_sharpe": float(sharpe) if sharpe is not None and math.isfinite(sharpe) else None,
        "max_drawdown_5day": float(np.min(drawdowns)), "win_rate": float(np.mean(x > 0)),
    }


def relative_strength_backtest_pair(i: int, j: int, symbols: list[str], opens: np.ndarray,
                                   log_closes: np.ndarray, funding_rates: np.ndarray,
                                   start_open: int, end_exclusive: int):
    """Five-day non-overlapping relative-strength pair; signals use prior close."""
    signal_indices = list(range(start_open - 1, end_exclusive - 6, REBALANCE_DAYS))
    if not signal_indices:
        raise ValueError("no complete five-day blocks in evaluation window")
    previous_pair_qty: dict[int, float] = {}
    previous_long_qty = previous_short_qty = 0.0
    previous_long_idx = previous_short_idx = None
    pair_gross, long_gross, short_gross = [], [], []
    pair_turnover, long_turnover, short_turnover = [], [], []
    funding_blocks = []
    net_exposure_ratios, gross_exposures = [], []
    for t in signal_indices:
        momentum_i = log_closes[i, t] - log_closes[i, t - RELATIVE_LOOKBACK]
        momentum_j = log_closes[j, t] - log_closes[j, t - RELATIVE_LOOKBACK]
        long_idx, short_idx = (i, j) if momentum_i >= momentum_j else (j, i)
        entry, exit_idx = t + 1, t + 6
        target_pair = {long_idx: 0.5, short_idx: -0.5}
        old_pair = {a: q * opens[a, entry] for a, q in previous_pair_qty.items()}
        pair_turn = sum(abs(target_pair.get(a, 0.0) - old_pair.get(a, 0.0))
                        for a in set(target_pair) | set(old_pair))
        old_long = previous_long_qty * opens[previous_long_idx, entry] if previous_long_idx is not None else 0.0
        old_short = previous_short_qty * opens[previous_short_idx, entry] if previous_short_idx is not None else 0.0
        if previous_long_idx is None:
            long_turn = 1.0
        elif previous_long_idx == long_idx:
            long_turn = abs(1.0 - old_long)
        else:
            long_turn = 1.0 + abs(old_long)  # close old asset and open the new long.
        if previous_short_idx is None:
            short_turn = 1.0
        elif previous_short_idx == short_idx:
            short_turn = abs(-1.0 - old_short)
        else:
            short_turn = 1.0 + abs(old_short)  # close old asset and open the new short.
        pair_qty = {long_idx: 0.5 / opens[long_idx, entry], short_idx: -0.5 / opens[short_idx, entry]}
        long_qty = 1.0 / opens[long_idx, entry]
        short_qty = -1.0 / opens[short_idx, entry]
        p_pair = p_long = p_short = fund_pair = 0.0
        for day in range(entry, exit_idx):
            pair_day = long_qty * (opens[long_idx, day + 1] - opens[long_idx, day]) - long_qty * opens[long_idx, day] * funding_rates[long_idx, day]
            pair_day += short_qty * (opens[short_idx, day + 1] - opens[short_idx, day]) - short_qty * opens[short_idx, day] * funding_rates[short_idx, day]
            p_pair += pair_day
            p_long += long_qty * (opens[long_idx, day + 1] - opens[long_idx, day]) - long_qty * opens[long_idx, day] * funding_rates[long_idx, day]
            p_short += short_qty * (opens[short_idx, day + 1] - opens[short_idx, day]) - short_qty * opens[short_idx, day] * funding_rates[short_idx, day]
            fund_pair += -long_qty * opens[long_idx, day] * funding_rates[long_idx, day] - short_qty * opens[short_idx, day] * funding_rates[short_idx, day]
            net = pair_qty[long_idx] * opens[long_idx, day] + pair_qty[short_idx] * opens[short_idx, day]
            gross = abs(pair_qty[long_idx] * opens[long_idx, day]) + abs(pair_qty[short_idx] * opens[short_idx, day])
            if gross > 0:
                net_exposure_ratios.append(abs(net) / gross)
                gross_exposures.append(gross)
        pair_gross.append(float(p_pair)); long_gross.append(float(p_long)); short_gross.append(float(p_short))
        pair_turnover.append(float(pair_turn)); long_turnover.append(float(long_turn)); short_turnover.append(float(short_turn))
        funding_blocks.append(float(fund_pair))
        previous_pair_qty = pair_qty
        previous_long_qty, previous_short_qty = long_qty, short_qty
        previous_long_idx, previous_short_idx = long_idx, short_idx
    terminal_idx = signal_indices[-1] + 6
    pair_flatten = sum(abs(q * opens[a, terminal_idx]) for a, q in previous_pair_qty.items())
    long_flatten = abs(previous_long_qty * opens[previous_long_idx, terminal_idx])
    short_flatten = abs(previous_short_qty * opens[previous_short_idx, terminal_idx])
    scenarios = {}
    for slip_bps in SLIPPAGE_BPS:
        per_side = FEE_PER_SIDE + slip_bps / 10000.0
        pair_blocks = [g - per_side * t for g, t in zip(pair_gross, pair_turnover)]
        long_blocks = [g - per_side * t for g, t in zip(long_gross, long_turnover)]
        short_blocks = [g - per_side * t for g, t in zip(short_gross, short_turnover)]
        pair_blocks[-1] -= per_side * pair_flatten
        long_blocks[-1] -= per_side * long_flatten
        short_blocks[-1] -= per_side * short_flatten
        scenarios[slip_bps] = {
            "pair": block_metrics(pair_blocks), "single_y": block_metrics(long_blocks), "single_x": block_metrics(short_blocks),
            "no_trade_baseline": block_metrics([0.0] * len(pair_blocks)),
            "pair_block_returns": pair_blocks, "single_y_block_returns": long_blocks, "single_x_block_returns": short_blocks,
            "pair_turnover": float(sum(pair_turnover) + pair_flatten),
            "single_y_turnover": float(sum(long_turnover) + long_flatten),
            "single_x_turnover": float(sum(short_turnover) + short_flatten),
            "funding_cashflow": float(sum(funding_blocks)),
            "pair_transaction_cost": float(per_side * (sum(pair_turnover) + pair_flatten)),
        }
    diagnostics = {
        "signal_blocks": len(signal_indices),
        "pair_entries_or_rebalances": len(signal_indices),
        "mean_absolute_net_exposure_fraction": float(np.mean(net_exposure_ratios)) if net_exposure_ratios else None,
        "p90_absolute_net_exposure_fraction": float(np.quantile(net_exposure_ratios, 0.90)) if net_exposure_ratios else None,
        "max_absolute_net_exposure_fraction": float(np.max(net_exposure_ratios)) if net_exposure_ratios else None,
        "mean_gross_exposure": float(np.mean(gross_exposures)) if gross_exposures else None,
    }
    return {"signals": signal_indices, "diagnostics": diagnostics, "scenarios": scenarios}


def cointegration_backtest_pair(i: int, j: int, symbols: list[str], opens: np.ndarray,
                                log_closes: np.ndarray, funding_rates: np.ndarray,
                                start_open: int, end_exclusive: int):
    """Five-day rebalanced, rolling-120d residual mean-reversion pair simulation.

    All decisions use close[t] and trailing history only; rebalancing/execution is
    at open[t+1]. Positions are held in fixed quantities for five daily intervals.
    The hedge-ratio position is gross-normalized to 1.0; this is not beta-neutral.
    """
    signal_indices = list(range(start_open - 1, end_exclusive - 6, REBALANCE_DAYS))
    if not signal_indices:
        raise ValueError("no complete five-day blocks in evaluation window")
    side = 0
    held_days = 0
    qty_y = qty_x = qty_y_only = qty_x_only = 0.0
    previous_entry = None
    pair_gross_blocks, y_gross_blocks, x_gross_blocks = [], [], []
    pair_turnover_blocks, y_turnover_blocks, x_turnover_blocks = [], [], []
    funding_blocks = []
    beta_values = []
    stationary_windows = invalid_windows = 0
    entries = exits = forced_exits = signal_windows = 0
    for t in signal_indices:
        signal_windows += 1
        fit = fit_pair_window(log_closes[i, t - COINTEGRATION_WINDOW + 1:t + 1],
                              log_closes[j, t - COINTEGRATION_WINDOW + 1:t + 1])
        entry, exit_idx = t + 1, t + 6
        model_ok = fit is not None and fit["stationary"]
        if model_ok:
            beta_values.append(float(fit["beta"]))
            stationary_windows += 1
        else:
            invalid_windows += 1
        new_side = side
        if not model_ok:
            if side != 0:
                new_side = 0
                forced_exits += 1
        elif side != 0:
            if abs(float(fit["z"])) <= EXIT_Z or held_days >= MAX_HOLD_DAYS:
                new_side = 0
                exits += 1
        else:
            if float(fit["z"]) >= ENTRY_Z:
                new_side = -1
                entries += 1
            elif float(fit["z"]) <= -ENTRY_Z:
                new_side = 1
                entries += 1
            else:
                new_side = 0
        if new_side != 0 and model_ok:
            beta = float(fit["beta"])
            target_y = new_side / (1.0 + beta)
            target_x = -new_side * beta / (1.0 + beta)
        else:
            target_y = target_x = 0.0
        old_y = qty_y * opens[j, entry] if previous_entry is not None else 0.0
        old_x = qty_x * opens[i, entry] if previous_entry is not None else 0.0
        old_y_only = qty_y_only * opens[j, entry] if previous_entry is not None else 0.0
        old_x_only = qty_x_only * opens[i, entry] if previous_entry is not None else 0.0
        pair_turnover = abs(target_y - old_y) + abs(target_x - old_x)
        y_target = float(new_side) if new_side != 0 else 0.0
        x_target = float(-new_side) if new_side != 0 else 0.0
        y_turnover = abs(y_target - old_y_only)
        x_turnover = abs(x_target - old_x_only)
        qty_y = target_y / opens[j, entry] if target_y else 0.0
        qty_x = target_x / opens[i, entry] if target_x else 0.0
        qty_y_only = y_target / opens[j, entry] if y_target else 0.0
        qty_x_only = x_target / opens[i, entry] if x_target else 0.0
        gross_pair = gross_y = gross_x = funding_pair = 0.0
        for day in range(entry, exit_idx):
            fy = funding_rates[j, day]
            fx = funding_rates[i, day]
            py = qty_y * (opens[j, day + 1] - opens[j, day]) - qty_y * opens[j, day] * fy
            px = qty_x * (opens[i, day + 1] - opens[i, day]) - qty_x * opens[i, day] * fx
            py_only = qty_y_only * (opens[j, day + 1] - opens[j, day]) - qty_y_only * opens[j, day] * fy
            px_only = qty_x_only * (opens[i, day + 1] - opens[i, day]) - qty_x_only * opens[i, day] * fx
            gross_pair += py + px
            gross_y += py_only
            gross_x += px_only
            funding_pair += -qty_y * opens[j, day] * fy - qty_x * opens[i, day] * fx
        pair_gross_blocks.append(float(gross_pair))
        y_gross_blocks.append(float(gross_y))
        x_gross_blocks.append(float(gross_x))
        pair_turnover_blocks.append(float(pair_turnover))
        y_turnover_blocks.append(float(y_turnover))
        x_turnover_blocks.append(float(x_turnover))
        funding_blocks.append(float(funding_pair))
        if new_side == 0:
            held_days = 0
        elif side == 0:
            held_days = REBALANCE_DAYS
        else:
            held_days += REBALANCE_DAYS
        side = new_side
        previous_entry = entry
    terminal_idx = signal_indices[-1] + 6
    pair_flatten = abs(qty_y * opens[j, terminal_idx]) + abs(qty_x * opens[i, terminal_idx])
    y_flatten = abs(qty_y_only * opens[j, terminal_idx])
    x_flatten = abs(qty_x_only * opens[i, terminal_idx])
    outputs = {}
    for slip_bps in SLIPPAGE_BPS:
        per_side = FEE_PER_SIDE + slip_bps / 10000.0
        pair_blocks = [g - per_side * t for g, t in zip(pair_gross_blocks, pair_turnover_blocks)]
        y_blocks = [g - per_side * t for g, t in zip(y_gross_blocks, y_turnover_blocks)]
        x_blocks = [g - per_side * t for g, t in zip(x_gross_blocks, x_turnover_blocks)]
        pair_blocks[-1] -= per_side * pair_flatten
        y_blocks[-1] -= per_side * y_flatten
        x_blocks[-1] -= per_side * x_flatten
        outputs[slip_bps] = {
            "pair": block_metrics(pair_blocks), "single_y": block_metrics(y_blocks), "single_x": block_metrics(x_blocks),
            "no_trade_baseline": block_metrics([0.0] * len(pair_blocks)),
            "pair_block_returns": pair_blocks, "single_y_block_returns": y_blocks, "single_x_block_returns": x_blocks,
            "pair_turnover": float(sum(pair_turnover_blocks) + pair_flatten),
            "single_y_turnover": float(sum(y_turnover_blocks) + y_flatten),
            "single_x_turnover": float(sum(x_turnover_blocks) + x_flatten),
            "funding_cashflow": float(sum(funding_blocks)),
            "pair_transaction_cost": float(per_side * (sum(pair_turnover_blocks) + pair_flatten)),
        }
    beta_arr = np.asarray(beta_values, dtype=float)
    net_exposure = np.abs((1.0 - beta_arr) / (1.0 + beta_arr)) if len(beta_arr) else np.asarray([], dtype=float)
    beta_summary = {
        "beta_observations": int(len(beta_arr)),
        "beta_median": float(np.median(beta_arr)) if len(beta_arr) else None,
        "beta_min": float(np.min(beta_arr)) if len(beta_arr) else None,
        "beta_max": float(np.max(beta_arr)) if len(beta_arr) else None,
        "beta_coefficient_of_variation": float(np.std(beta_arr, ddof=1) / abs(np.mean(beta_arr))) if len(beta_arr) > 1 and abs(float(np.mean(beta_arr))) > 1e-12 else None,
        "median_absolute_net_dollar_exposure_fraction": float(np.median(net_exposure)) if len(net_exposure) else None,
        "p90_absolute_net_dollar_exposure_fraction": float(np.quantile(net_exposure, 0.90)) if len(net_exposure) else None,
        "stationary_windows": stationary_windows, "invalid_or_nonstationary_windows": invalid_windows,
        "stationary_window_fraction": stationary_windows / signal_windows if signal_windows else 0.0,
        "entries": entries, "convergence_or_time_exits": exits, "forced_nonstationary_exits": forced_exits,
    }
    return {"signals": signal_indices, "diagnostics": beta_summary, "scenarios": outputs}


def validation_rejection_reasons(result: dict[str, Any]) -> list[str]:
    reasons = []
    qkeys = ("q_pair_positive_BY", "q_pair_beats_y_BY", "q_pair_beats_x_BY")
    if not all(result.get(k, 1.0) <= FDR_Q for k in qkeys):
        reasons.append("validation_BY_FDR_gate_failed")
    for slip in SLIPPAGE_BPS:
        s = result["scenarios"][str(slip)]
        if not (s["pair"]["total_return"] > 0.0 and
                s["pair"]["total_return"] > s["single_y"]["total_return"] and
                s["pair"]["total_return"] > s["single_x"]["total_return"]):
            reasons.append(f"net_outperformance_gate_failed_at_{slip:g}bp")
    d = result["diagnostics"]
    if result["family"] == "cointegration":
        if d.get("stationary_window_fraction", 0.0) < MIN_COINTEGRATION_STATIONARY_FRACTION:
            reasons.append("rolling_stationarity_fraction_below_60pct")
        beta_cv = d.get("beta_coefficient_of_variation")
        if beta_cv is None or beta_cv > MAX_COINTEGRATION_BETA_CV:
            reasons.append("hedge_ratio_instability_beta_cv_above_0_50_or_unavailable")
        med_net = d.get("median_absolute_net_dollar_exposure_fraction")
        p90_net = d.get("p90_absolute_net_dollar_exposure_fraction")
        if med_net is None or med_net > MAX_COINTEGRATION_MEDIAN_ABS_NET_EXPOSURE:
            reasons.append("median_abs_net_dollar_exposure_above_25pct")
        if p90_net is None or p90_net > MAX_COINTEGRATION_P90_ABS_NET_EXPOSURE:
            reasons.append("p90_abs_net_dollar_exposure_above_50pct")
        if d.get("entries", 0) < MIN_COINTEGRATION_ENTRIES:
            reasons.append("fewer_than_three_pair_entries")
    elif result["family"] == "relative_strength":
        p90 = d.get("p90_absolute_net_exposure_fraction")
        if p90 is None or p90 > MAX_RELATIVE_STRENGTH_P90_ABS_NET_EXPOSURE:
            reasons.append("p90_abs_net_exposure_above_25pct")
    return reasons


def validation_promotion_gate(result: dict[str, Any]) -> bool:
    """Predeclared evidence gate; no pair quota and no forced promotion."""
    return len(validation_rejection_reasons(result)) == 0


def evaluate_validation_candidates(candidates: list[dict[str, Any]], symbols: list[str], opens: np.ndarray,
                                   log_closes: np.ndarray, funding_rates: np.ndarray,
                                   start_open: int, end_exclusive: int):
    evaluated = []
    for candidate in candidates:
        i = symbols.index(candidate["symbol_x"])
        j = symbols.index(candidate["symbol_y"])
        if candidate["family"] == "cointegration":
            sim = cointegration_backtest_pair(i, j, symbols, opens, log_closes, funding_rates, start_open, end_exclusive)
            selection_p = candidate["symmetric_p_value"]
        else:
            sim = relative_strength_backtest_pair(i, j, symbols, opens, log_closes, funding_rates, start_open, end_exclusive)
            selection_p = candidate["p_value_one_sided_positive"]
        base = sim["scenarios"][BASE_SLIPPAGE_BPS]
        p_pair = one_sided_hac_mean_pvalue(base["pair_block_returns"])
        p_y = one_sided_hac_mean_pvalue(np.asarray(base["pair_block_returns"]) - np.asarray(base["single_y_block_returns"]))
        p_x = one_sided_hac_mean_pvalue(np.asarray(base["pair_block_returns"]) - np.asarray(base["single_x_block_returns"]))
        row = {
            "family": candidate["family"], "symbol_x": candidate["symbol_x"], "symbol_y": candidate["symbol_y"],
            "development_selection_p": selection_p, "development_q_BY": candidate["q_value_BY"],
            "validation_blocks": base["pair"]["blocks"],
            "p_pair_positive": p_pair, "p_pair_beats_y": p_y, "p_pair_beats_x": p_x,
            "diagnostics": sim["diagnostics"], "scenarios": {},
        }
        for slip, sc in sim["scenarios"].items():
            row["scenarios"][str(slip)] = {k: sc[k] for k in ("pair", "single_y", "single_x", "no_trade_baseline", "pair_turnover", "single_y_turnover", "single_x_turnover", "funding_cashflow", "pair_transaction_cost")}
            if slip == BASE_SLIPPAGE_BPS:
                row["_pair_blocks"] = sc["pair_block_returns"]
                row["_y_blocks"] = sc["single_y_block_returns"]
                row["_x_blocks"] = sc["single_x_block_returns"]
        evaluated.append(row)
    # One validation BY family covers all three predeclared hypotheses for every
    # candidate, across both strategy families. This avoids separate-family alpha inflation.
    all_p = [p for row in evaluated for p in (row["p_pair_positive"], row["p_pair_beats_y"], row["p_pair_beats_x"])]
    all_q = adjust_fdr(np.asarray(all_p, dtype=float), "BY")
    for k, row in enumerate(evaluated):
        row["q_pair_positive_BY"] = float(all_q[k * 3])
        row["q_pair_beats_y_BY"] = float(all_q[k * 3 + 1])
        row["q_pair_beats_x_BY"] = float(all_q[k * 3 + 2])
        row["validation_rejection_reasons"] = validation_rejection_reasons(row)
        row["validation_pass"] = not row["validation_rejection_reasons"]
        row.pop("_pair_blocks", None); row.pop("_y_blocks", None); row.pop("_x_blocks", None)
    return evaluated


def write_csv(path: Path, rows: list[dict[str, Any]], fields: list[str]):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields, lineterminator="\n", extrasaction="ignore")
        w.writeheader()
        for row in rows:
            w.writerow(row)


def run(output_dir: Path = STUDY_DIR, data_dir: Path = DEFAULT_DATA, skip_source_manifest_hash_check: bool = False):
    candles, funding, manifest = load_panels(data_dir)
    symbols = sorted(candles)
    if len(symbols) != EXPECTED_SYMBOLS:
        raise ValueError("frozen cohort symbol count mismatch")
    if manifest["source_artifact"]["artifact_id"] != EXPECTED_ARTIFACT_ID or manifest["source_artifact"]["sha256"] != EXPECTED_ARTIFACT_SHA256:
        raise ValueError("unexpected source artifact identity")
    if manifest["selection_summary"]["eligible"] != EXPECTED_SYMBOLS:
        raise ValueError("frozen eligible symbol count mismatch")
    candle_path = data_dir / "candles_panel.csv.gz"
    funding_path = data_dir / "funding_panel.csv.gz"
    if sha256_file(candle_path) != EXPECTED_CANDLE_SHA256 or sha256_file(funding_path) != EXPECTED_FUNDING_SHA256:
        raise ValueError("pinned compact panel hash mismatch")
    manifest_sha = sha256_file(data_dir / "source_manifest.json")
    if not skip_source_manifest_hash_check and manifest_sha != EXPECTED_SOURCE_MANIFEST_SHA256:
        raise ValueError("pinned source manifest SHA-256 mismatch")
    calendar, opens_full, closes_full, log_closes_full, funding_full = build_aligned_panels(candles, funding, symbols)
    # The final 147 bars are compromised and must never enter a research routine.
    # Retain calendar bounds as metadata only; model arrays end at 2026-07-13.
    opens, closes, log_closes, funding_rates = restrict_to_development_validation(
        opens_full, closes_full, log_closes_full, funding_full)
    del opens_full, closes_full, log_closes_full, funding_full
    gc.collect()
    if opens.shape[1] != VALIDATION_END or funding_rates.shape[1] != VALIDATION_END - 1:
        raise AssertionError("research arrays unexpectedly include compromised holdout bars")
    pairs = enumerate_pairs(symbols)
    if len(pairs) != 32640:
        raise ValueError("complete pair enumeration failed")
    # Development pair screens: no forward-looking data beyond the 60% boundary.
    # Compact each 32,640-row result immediately and release Python dictionaries
    # before the next large calculation to keep the full-universe run memory-safe.
    pair_list = pairs
    pair_count = len(pair_list)
    rs_rows, rs_signals = relative_strength_screen(symbols, opens, log_closes)
    rs_p = np.fromiter((r["p_value_one_sided_positive"] for r in rs_rows), dtype=float, count=pair_count)
    rs_mean = np.fromiter((r["mean_5day_net_pnl"] for r in rs_rows), dtype=float, count=pair_count)
    del rs_rows
    gc.collect()
    coint_rows = cointegration_development_screen(symbols, log_closes)
    coint_pxy = np.fromiter((r["p_x_on_y"] for r in coint_rows), dtype=float, count=pair_count)
    coint_pyx = np.fromiter((r["p_y_on_x"] for r in coint_rows), dtype=float, count=pair_count)
    coint_p = np.fromiter((r["symmetric_p_value"] for r in coint_rows), dtype=float, count=pair_count)
    del coint_rows
    gc.collect()
    # Global family-wise BY/BH adjustments across BOTH preregistered rule families.
    dev_p_all = np.concatenate((rs_p, coint_p))
    dev_q_by_all = adjust_fdr(dev_p_all, "BY")
    dev_q_bh_all = adjust_fdr(dev_p_all, "BH")
    rs_q_by, coint_q_by = dev_q_by_all[:pair_count], dev_q_by_all[pair_count:]
    rs_q_bh, coint_q_bh = dev_q_bh_all[:pair_count], dev_q_bh_all[pair_count:]
    rs_selected_idx = np.flatnonzero(rs_q_by <= FDR_Q)
    coint_selected_idx = np.flatnonzero(coint_q_by <= FDR_Q)
    rs_selected = [{
        "family": "relative_strength", "symbol_x": symbols[pair_list[k][0]], "symbol_y": symbols[pair_list[k][1]],
        "p_value_one_sided_positive": float(rs_p[k]), "q_value_BY": float(rs_q_by[k]),
    } for k in rs_selected_idx]
    coint_selected = [{
        "family": "cointegration", "symbol_x": symbols[pair_list[k][0]], "symbol_y": symbols[pair_list[k][1]],
        "symmetric_p_value": float(coint_p[k]), "q_value_BY": float(coint_q_by[k]),
    } for k in coint_selected_idx]
    development_candidates = rs_selected + coint_selected
    rs_by = int(len(rs_selected_idx))
    rs_bh = int(np.sum(rs_q_bh <= FDR_Q))
    ci_by = int(len(coint_selected_idx))
    ci_bh = int(np.sum(coint_q_bh <= FDR_Q))
    ci_raw = int(np.sum(coint_p < 0.05))
    candidate_degree = collections.Counter()
    for k in coint_selected_idx:
        candidate_degree[symbols[pair_list[k][0]]] += 1
        candidate_degree[symbols[pair_list[k][1]]] += 1
    candidate_symbol_degrees = [{"symbol": symbol, "selected_pair_count": count}
                                for symbol, count in candidate_degree.most_common(20)]
    # Validation data begins at index 438. The signal at index 437 executes at open 438.
    validation = evaluate_validation_candidates(development_candidates, symbols, opens, log_closes, funding_rates,
                                                DEVELOPMENT_END, VALIDATION_END)
    validation_passes = [r for r in validation if r["validation_pass"]]
    # The nominal final holdout was exposed by an earlier exploratory look-ahead pass.
    # It is permanently unavailable for this experiment, even if a candidate passes validation.
    # The arrays passed to every research function are physically truncated at index 583.
    holdout = []
    # Reconstruct the complete 32,640-row pair-level development screen.
    screen_rows = []
    for k, (i, j) in enumerate(pair_list):
        screen_rows.append({
            "symbol_x": symbols[i], "symbol_y": symbols[j],
            "relative_strength_development_blocks": len(rs_signals),
            "relative_strength_development_mean_5day_net_pnl": float(rs_mean[k]),
            "relative_strength_development_p": float(rs_p[k]),
            "relative_strength_development_q_BY": float(rs_q_by[k]),
            "relative_strength_selected_BY": bool(rs_q_by[k] <= FDR_Q),
            "cointegration_p_x_on_y": float(coint_pxy[k]), "cointegration_p_y_on_x": float(coint_pyx[k]),
            "cointegration_symmetric_p": float(coint_p[k]),
            "cointegration_development_q_BY": float(coint_q_by[k]),
            "cointegration_selected_BY": bool(coint_q_by[k] <= FDR_Q),
        })
    # Candidate validation CSV includes every development-selected candidate, including rejects.
    val_csv = []
    for r in validation:
        d = r["diagnostics"]
        base = r["scenarios"][str(BASE_SLIPPAGE_BPS)]
        val_csv.append({
            "family": r["family"], "symbol_x": r["symbol_x"], "symbol_y": r["symbol_y"],
            "development_selection_p": r["development_selection_p"], "development_q_BY": r["development_q_BY"],
            "validation_blocks": r["validation_blocks"], "p_pair_positive_HAC": r["p_pair_positive"],
            "p_pair_beats_y_HAC": r["p_pair_beats_y"], "p_pair_beats_x_HAC": r["p_pair_beats_x"],
            "q_pair_positive_BY": r["q_pair_positive_BY"], "q_pair_beats_y_BY": r["q_pair_beats_y_BY"],
            "q_pair_beats_x_BY": r["q_pair_beats_x_BY"], "validation_pass": r["validation_pass"],
            "rejection_reasons": ";".join(r["validation_rejection_reasons"]),
            "stationary_windows": d.get("stationary_windows"),
            "invalid_or_nonstationary_windows": d.get("invalid_or_nonstationary_windows"),
            "stationary_window_fraction": d.get("stationary_window_fraction"),
            "entries": d.get("entries"), "forced_nonstationary_exits": d.get("forced_nonstationary_exits"),
            "beta_median": d.get("beta_median"), "beta_min": d.get("beta_min"), "beta_max": d.get("beta_max"),
            "beta_cv": d.get("beta_coefficient_of_variation"),
            "median_abs_net_dollar_exposure": d.get("median_absolute_net_dollar_exposure_fraction"),
            "p90_abs_net_exposure": d.get("p90_absolute_net_exposure_fraction", d.get("p90_absolute_net_dollar_exposure_fraction")),
            **{f"{slip}bp_pair_return": r["scenarios"][str(slip)]["pair"]["total_return"] for slip in SLIPPAGE_BPS},
            **{f"{slip}bp_single_y_return": r["scenarios"][str(slip)]["single_y"]["total_return"] for slip in SLIPPAGE_BPS},
            **{f"{slip}bp_single_x_return": r["scenarios"][str(slip)]["single_x"]["total_return"] for slip in SLIPPAGE_BPS},
            "base_pair_sharpe": base["pair"]["annualized_sharpe"],
            "base_pair_max_drawdown_5day": base["pair"]["max_drawdown_5day"],
            "base_pair_funding_cashflow": base["funding_cashflow"],
            "base_pair_transaction_cost": base["pair_transaction_cost"],
        })
    holdout_csv = []
    for r in holdout:
        holdout_csv.append({
            "family": r["family"], "symbol_x": r["symbol_x"], "symbol_y": r["symbol_y"],
            "q_pair_positive_BY": r["q_pair_positive_BY"], "q_pair_beats_y_BY": r["q_pair_beats_y_BY"],
            "q_pair_beats_x_BY": r["q_pair_beats_x_BY"], "validation_pass": r["validation_pass"],
            "base_pair_return": r["scenarios"][str(BASE_SLIPPAGE_BPS)]["pair"]["total_return"],
            "base_single_y_return": r["scenarios"][str(BASE_SLIPPAGE_BPS)]["single_y"]["total_return"],
            "base_single_x_return": r["scenarios"][str(BASE_SLIPPAGE_BPS)]["single_x"]["total_return"],
        })
    # Exact data bounds and explicit caveats.
    validation_start = utc_text(calendar[DEVELOPMENT_END])
    validation_end = utc_text(calendar[VALIDATION_END - 1])
    holdout_start = utc_text(calendar[VALIDATION_END])
    holdout_end = utc_text(calendar[-1])
    result = {
        "study": "MEXC all-pairs systematic long/short development and validation",
        "disposition": "NO_PAIR_PASSED_VALIDATION_FINAL_HOLDOUT_COMPROMISED" if not validation_passes else "VALIDATION_ONLY_CANDIDATES_REMAIN_UNCONFIRMED_FINAL_HOLDOUT_COMPROMISED",
        "data": {
            "venue": "MEXC", "product": "USDT-margined perpetual contracts", "symbols": len(symbols),
            "all_unordered_pairs": len(pairs), "calendar_days": len(calendar),
            "calendar_start_utc": utc_text(calendar[0]), "calendar_end_utc": utc_text(calendar[-1]),
            "source_artifact_id": EXPECTED_ARTIFACT_ID, "source_artifact_sha256": EXPECTED_ARTIFACT_SHA256,
            "source_manifest_sha256_expected": EXPECTED_SOURCE_MANIFEST_SHA256,
            "source_manifest_sha256_observed": manifest_sha,
            "source_manifest_sha256_matches_expected": manifest_sha == EXPECTED_SOURCE_MANIFEST_SHA256,
            "source_selection_summary": manifest.get("selection_summary", {}),
            "pair_eligibility": {"unordered_pairs_enumerated": len(pairs), "pairs_with_complete_aligned_price_history": len(pairs), "pair_data_exclusions": 0, "reason_level_pair_exclusions": {}},
            "candles_panel_sha256": sha256_file(candle_path), "funding_panel_sha256": sha256_file(funding_path),
            "membership_scope": "fixed 256-symbol current-catalogue survivor cohort; not a historically complete MEXC universe",
            "source_acceptance": "NOT_ESTABLISHED", "historical_universe_acceptance": "NOT_ESTABLISHED",
            "funding_availability_time": "NOT_PROVIDED_BY_ENDPOINT; funding used only as realized settlement cash flow during validation; never a predictor",
        },
        "split": {
            "development_indices": [0, DEVELOPMENT_END - 1], "development_days": DEVELOPMENT_END,
            "development_end_utc": utc_text(calendar[DEVELOPMENT_END - 1]),
            "validation_indices": [DEVELOPMENT_END, VALIDATION_END - 1],
            "validation_days": VALIDATION_END - DEVELOPMENT_END,
            "validation_start_utc": validation_start, "validation_end_utc": validation_end,
            "final_holdout_indices": [VALIDATION_END, EXPECTED_DAYS - 1],
            "final_holdout_days": EXPECTED_DAYS - VALIDATION_END,
            "final_holdout_start_utc": holdout_start, "final_holdout_end_utc": holdout_end,
            "final_holdout_status": "COMPROMISED_DO_NOT_USE_FOR_SELECTION_OR_CONFIRMATORY_EVALUATION",
            "split_rule": "chronological floor(60%)/floor(80%) boundaries on the 731-day common calendar; nominal final 20% is unusable due prior exploratory output exposure",
        },
        "design": {
            "pair_enumeration_complete": True, "pair_enumeration_count": len(pairs),
            "relative_strength": {
                "rule": "At five-day boundaries, compute each leg's prior 50 completed daily-close log momentum; long the stronger and short the weaker; execute at next daily open.",
                "development_test": f"one-sided Newey-West HAC mean test on net non-overlapping five-day pair P&L blocks; Bartlett bandwidth={HAC_BANDWIDTH_BLOCKS}",
                "notional": "equal absolute 0.5 initial-capital notional per leg; gross 1.0; quantities fixed between rebalance boundaries",
                "development_blocks": len(rs_signals), "slippage_base_bps_per_side": BASE_SLIPPAGE_BPS,
                "development_candidates_BH_5pct": int(rs_bh), "development_candidates_BY_5pct": int(rs_by),
            },
            "cointegration": {
                "rule": "Symmetric Engle-Granger test in both regression orientations, fixed ADF lag 5, first-stage intercept; pair p=max(p_xy,p_yx); Benjamini-Yekutieli q<=0.05.",
                "rolling_window_days": COINTEGRATION_WINDOW, "ADF_lags": COINTEGRATION_ADF_LAGS,
                "rebalance_days": REBALANCE_DAYS, "entry_z": ENTRY_Z, "exit_z": EXIT_Z,
                "maximum_holding_days": MAX_HOLD_DAYS, "development_candidates_BH_5pct": int(ci_bh),
                "development_candidates_BY_5pct": int(ci_by),
                "hedge_sizing": "log-price regression hedge ratio; gross normalized to 1.0; long and short signs opposite for beta>0; not beta-neutral or market-neutral",
                "rolling_window_gate": "both Engle-Granger directions must have p<0.05 at each fixed five-day re-estimation boundary; invalid/nonstationary windows fail closed and force-close an open position",
                "validation_stability_gate": {"minimum_stationary_window_fraction": MIN_COINTEGRATION_STATIONARY_FRACTION, "maximum_hedge_ratio_cv": MAX_COINTEGRATION_BETA_CV, "maximum_median_abs_net_dollar_exposure_fraction": MAX_COINTEGRATION_MEDIAN_ABS_NET_EXPOSURE, "maximum_p90_abs_net_dollar_exposure_fraction": MAX_COINTEGRATION_P90_ABS_NET_EXPOSURE, "minimum_entries": MIN_COINTEGRATION_ENTRIES},
            },
            "multiple_testing": {
                "primary": "Benjamini-Yekutieli FDR q=0.05, chosen because pair hypotheses share assets and dependence is arbitrary",
                "sensitivity": "Benjamini-Hochberg counts also reported; not used for promotion",
                "relative_strength_tests": pair_count, "cointegration_tests": pair_count,
                "development_tests_total_across_both_families": 2 * pair_count,
                "validation_tests_total_across_both_families_and_three_gates": 3 * len(validation),
                "validation_pvalue_method": f"one-sided Newey-West HAC mean tests with Bartlett weights, bandwidth={HAC_BANDWIDTH_BLOCKS} non-overlapping 5-day block",
            },
            "costs": {
                "taker_fee_bps_per_side": FEE_PER_SIDE * 10000,
                "slippage_scenarios_bps_per_side": list(SLIPPAGE_BPS),
                "cost_application": "per-side fee plus per-side slippage multiplied by absolute change in signed notional; includes entry, re-hedging, reversal and terminal flatten",
                "funding": "settlement cash flows only during the fully funding-observed validation period; daily-open notional is the proxy; no missing pre-common-start funding is imputed",
            },
            "no_parameter_search": True, "no_new_market_data_requests": True,
            "no_forward_paper_or_live_trading": True,
            "prior_exploratory_pass_exposed_nominal_final_holdout": True,
            "final_holdout_compromised": FINAL_HOLDOUT_COMPROMISED,
            "no_final_holdout_opened_by_this_implementation": True,
            "no_final_holdout_evaluation_in_this_experiment": True,
            "research_arrays_truncated_at_validation_end": True,
            "research_price_bars_exposed_to_models": VALIDATION_END,
            "research_funding_intervals_exposed_to_models": VALIDATION_END - 1,
        },
        "screening": {
            "relative_strength": {"pairs_tested": pair_count, "BH_candidates": int(rs_bh), "BY_candidates": int(rs_by),
                                  "best_development_p": float(np.min(rs_p)),
                                  "best_development_q_BY": float(np.min(rs_q_by))},
            "cointegration": {"pairs_tested": pair_count, "raw_p_below_0_05": ci_raw,
                              "BH_candidates": int(ci_bh), "BY_candidates": int(ci_by),
                              "best_symmetric_p": float(np.min(coint_p)),
                              "best_symmetric_q_BY": float(np.min(coint_q_by)),
                              "selected_candidate_symbol_degrees_top20": candidate_symbol_degrees,
                              "selected_candidate_distinct_symbols": len(candidate_degree)},
        },
        "validation": {
            "candidates_tested_total": len(validation),
            "relative_strength_candidates_tested": sum(r["family"] == "relative_strength" for r in validation),
            "cointegration_candidates_tested": sum(r["family"] == "cointegration" for r in validation),
            "pairs_passing_all_validation_and_cost_gates": len(validation_passes),
            "pairs_passing_relative_strength": sum(r["family"] == "relative_strength" for r in validation_passes),
            "pairs_passing_cointegration": sum(r["family"] == "cointegration" for r in validation_passes),
            "validation_candidates": val_csv,
            "funding_window_used": "2026-02-18 onward; all validation intervals are inside the pinned common funding history",
            "final_holdout_evaluated": False,
            "final_holdout_candidates_evaluated": 0,
            "final_holdout_status": "COMPROMISED_DO_NOT_USE_FOR_SELECTION_OR_CONFIRMATORY_EVALUATION",
            "prior_exploratory_pass_exposed_nominal_final_holdout": True,
            "final_holdout": [],
            "validation_rejection_reason_counts": {reason: sum(reason in r["validation_rejection_reasons"] for r in validation) for reason in sorted({reason for r in validation for reason in r["validation_rejection_reasons"]})},
        },
        "limitations": [
            "The 256 symbols are selected from a single observed current-catalogue snapshot; historical listing/delisting completeness and independent catalogue exhaustiveness are NOT_ESTABLISHED.",
            "The nominal final 20% was exposed by an earlier exploratory pass that had a same-open look-ahead timing defect. It is permanently compromised and excluded from selection, validation claims and confirmatory evaluation.",
            "The source loader verifies the full pinned panel, but all arrays passed to screening/backtest/evaluation functions are physically truncated at the validation boundary; the compromised nominal final segment is never exposed to research functions.",
            "A symmetric Engle-Granger rejection is a statistical relationship, not proof of economic substitutability or tradable mean reversion.",
            "The fixed 120-day rolling Engle-Granger gate is strict and can leave candidates inactive; this is an intentional fail-closed rule.",
            "The 8 bp taker fee is a stress proxy, not a fully reconstructed historical fee schedule; slippage is assumed, not measured.",
            "Funding endpoint timestamps are settlement event times, not publication/availability timestamps; funding is used only as realized cash flow after settlement, with daily-open notional proxy.",
            "Daily OHLC cannot model intraday order-book walking, market impact, historical short availability, contract margin, leverage limits or liquidation mechanics. Implementability remains unresolved.",
            "Equal gross normalization does not imply dollar neutrality when beta differs from one, nor market/factor neutrality.",
            "All returns use additive fixed initial-capital accounting; they are historical test statistics, not simulated account equity or forward paper trading.",
        ],
    }
    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / "RESULTS.json").write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    write_csv(output_dir / "PAIR_LEVEL_SCREEN.csv", screen_rows, [
        "symbol_x", "symbol_y", "relative_strength_development_blocks", "relative_strength_development_mean_5day_net_pnl",
        "relative_strength_development_p", "relative_strength_development_q_BY", "relative_strength_selected_BY",
        "cointegration_p_x_on_y", "cointegration_p_y_on_x", "cointegration_symmetric_p",
        "cointegration_development_q_BY", "cointegration_selected_BY",
    ])
    validation_fields = list(val_csv[0].keys()) if val_csv else ["family", "symbol_x", "symbol_y", "development_selection_p", "development_q_BY", "validation_pass", "rejection_reasons"]
    write_csv(output_dir / "PAIR_VALIDATION.csv", val_csv, validation_fields)
    write_csv(output_dir / "FINAL_HOLDOUT.csv", holdout_csv, list(holdout_csv[0].keys()) if holdout_csv else ["family", "symbol_x", "symbol_y", "validation_pass", "base_pair_return"])
    md = [
        "# MEXC all-pairs systematic long/short research",
        "",
        f"**Disposition: {result['disposition']}**",
        "",
        f"- Frozen cohort: {len(symbols)} MEXC USDT-margined perpetual contracts; {pair_count:,} unordered pairs.",
        f"- Common calendar: {utc_text(calendar[0])} to {utc_text(calendar[-1])} ({len(calendar)} daily bars).",
        f"- Development: {utc_text(calendar[0])} to {utc_text(calendar[DEVELOPMENT_END - 1])}; validation: {validation_start} to {validation_end}; final holdout begins {holdout_start}.",
        f"- Relative-strength pairs: {pair_count:,} tested; BH survivors {rs_bh}; BY survivors {rs_by}.",
        f"- Symmetric cointegration pairs: {pair_count:,} tested; BH survivors {ci_bh}; BY survivors {ci_by}.",
        f"- Cointegration candidates tested in validation: {len(validation)}; validation passes: {len(validation_passes)}.",
        "- Nominal final holdout status: COMPROMISED by prior exploratory look-ahead output exposure; permanently excluded from selection and confirmation.",
        "- This implementation did not read or evaluate the nominal final holdout; a passing validation candidate would still require genuinely new future observations for confirmation.",
        "",
        "## Method",
        "",
        "All 32,640 unordered pairs were enumerated for each of the two frozen rule families. Development Benjamini-Yekutieli and Benjamini-Hochberg adjustments are applied globally across both families (65,280 hypotheses), not in separate pools. Relative-strength inference uses one-sided Newey-West HAC mean tests on non-overlapping five-day net P&L blocks (Bartlett bandwidth one), with 8 bp per-side taker fee and 5 bp per-side base slippage assumption.",
        "",
        "Cointegration screening uses symmetric Engle-Granger tests in both regression orientations, a fixed five-lag residual ADF and the conservative maximum of the two p-values. Benjamini-Yekutieli q-values at 5% are the primary selection rule because the 32,640 hypotheses share assets and may be arbitrarily dependent. Benjamini-Hochberg counts are included only as sensitivity information.",
        "",
        "Validation uses a rolling 120-day relationship re-estimated every five days using only data through the signal close. Both directional residual tests must remain significant at p<0.05; otherwise the model fails closed and any position is closed at the next open. Entry/exit thresholds are |z|>=2.0 and |z|<=0.5; maximum holding period is 20 days. The hedge is gross-normalized to one, not assumed dollar- or market-neutral.",
        "",
        "Validation includes observed funding settlements only, after settlement event times, with daily-open notional as a proxy. No pre-common-start funding is imputed and funding is never a predictor. Cost scenarios are 0, 2.5, 5 and 10 bp slippage per side in addition to the 8 bp taker-fee assumption.",
        "",
        "Validation p-values use one-sided Newey-West HAC mean tests with Bartlett bandwidth one and are corrected globally by BY across all three predeclared gates for all candidates from both families. A candidate must have q<=0.05 for positive pair P&L and improvement versus both single-leg comparators, positive pair net return, and net outperformance at all four cost scenarios. Cointegration candidates must additionally meet the frozen rolling-stationarity, hedge-ratio-variation, net-dollar-exposure and minimum-entry gates; relative-strength candidates must meet the exposure-drift gate. The nominal final holdout is compromised and permanently disabled; no candidate may enter or be evaluated on it.",
        "",
        "## Development screen results",
        "",
        f"- Relative strength: **{rs_by}** candidates survived BY FDR (BH: {rs_bh}). Best unadjusted p-value: {float(np.min(rs_p)):.6g}; best BY q-value: {float(np.min(rs_q_by)):.6g}.",
        f"- Cointegration: **{ci_by}** candidates survived symmetric BY FDR (BH: {ci_bh}); {ci_raw} had raw symmetric p<0.05.",
        f"- Cointegration candidates involve {len(candidate_degree)} distinct symbols; highest-degree symbol: {candidate_symbol_degrees[0]['symbol']} ({candidate_symbol_degrees[0]['selected_pair_count']} of {ci_by} pairs).",
        "",
        "## Validation outcome",
        "",
    ]
    if not validation:
        md.append("No pair from either preregistered rule family survived the global development BY-FDR gate, so no pair entered validation.")
    else:
        stationary_fractions = [r["diagnostics"].get("stationary_window_fraction", 0.0) for r in validation if r["family"] == "cointegration"]
        entry_counts = [r["diagnostics"].get("entries", 0) for r in validation if r["family"] == "cointegration"]
        md.extend([f"- {len(validation)} development-selected candidates across both families were tested over {validation[0]['validation_blocks']} non-overlapping five-day validation blocks.",
                   f"- **{len(validation_passes)}** passed all validation, stability, exposure and cost gates.",
                   f"- Cointegration rolling-stationarity fraction: mean {statistics.mean(stationary_fractions):.1%}, maximum {max(stationary_fractions):.1%}; maximum entry count {max(entry_counts)}."])
        # Sort by 5 bp pair return for concise reporting, retaining full table in CSV.
        top = sorted(validation, key=lambda x: x["scenarios"][str(BASE_SLIPPAGE_BPS)]["pair"]["total_return"], reverse=True)[:10]
        md.extend(["", "| Family / pair | Pair return | Single Y | Single X | Stationary windows | Pass |", "|---|---:|---:|---:|---:|---|"])
        for r in top:
            s = r["scenarios"][str(BASE_SLIPPAGE_BPS)]
            stationary = r["diagnostics"].get("stationary_window_fraction")
            stationary_text = f"{stationary:.1%}" if stationary is not None else "n/a"
            md.append(f"| {r['family']} {r['symbol_x']}/{r['symbol_y']} | {s['pair']['total_return']:.4%} | {s['single_y']['total_return']:.4%} | {s['single_x']['total_return']:.4%} | {stationary_text} | {'yes' if r['validation_pass'] else 'no'} |")
    md.extend([
        "", "## Decision", "",
        ("No pair met the predeclared validation gate. The nominal final holdout was already compromised by an earlier exploratory look-ahead pass and is permanently excluded; this implementation did not evaluate it again. The soft pair preference is therefore not earned by this experiment. Do not force a pair or relax thresholds. A standalone strategy should remain preferred only where its own evidence independently supports it." if not validation_passes else "Some development-selected candidates passed exploratory validation gates, but no confirmatory holdout is available: the nominal final segment is compromised and was not evaluated by this implementation. Further confirmation requires genuinely new future observations under a separate experiment."),
        "", "## Evidence and limitations", "",
        "The complete pair-by-pair development screen is in PAIR_LEVEL_SCREEN.csv. The candidate-by-candidate validation diagnostics, including rejected pairs, rejection reasons and all four cost scenarios, are in PAIR_VALIDATION.csv. The zero-return no-trade baseline is explicit in the one-sample HAC test and per-scenario output.",
        "", *[f"- {item}" for item in result["limitations"]],
        "", "## Reproducibility", "",
        f"- Artifact SHA-256: {EXPECTED_ARTIFACT_SHA256}.",
        f"- Source manifest SHA-256 expected: {EXPECTED_SOURCE_MANIFEST_SHA256}; observed: {manifest_sha}; match: {manifest_sha == EXPECTED_SOURCE_MANIFEST_SHA256}.",
        f"- Candle panel SHA-256: {EXPECTED_CANDLE_SHA256}.",
        f"- Funding panel SHA-256: {EXPECTED_FUNDING_SHA256}.",
        f"- Script SHA-256: {sha256_file(Path(__file__))}.",
        "- No new market-data requests, forward paper simulation, live trading, or final-holdout tuning were performed.", "",
    ])
    (output_dir / "RESULTS.md").write_text("\n".join(md), encoding="utf-8")
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output-dir", type=Path, default=STUDY_DIR)
    parser.add_argument("--allow-local-manifest-hash-mismatch", action="store_true", help=argparse.SUPPRESS)
    args = parser.parse_args()
    result = run(args.output_dir, DEFAULT_DATA, args.allow_local_manifest_hash_mismatch)
    print(json.dumps({
        "pairs": result["data"]["all_unordered_pairs"],
        "relative_strength_BY_candidates": result["screening"]["relative_strength"]["BY_candidates"],
        "cointegration_BY_candidates": result["screening"]["cointegration"]["BY_candidates"],
        "cointegration_validation_tested": result["validation"]["cointegration_candidates_tested"],
        "validation_passes": result["validation"]["pairs_passing_all_validation_and_cost_gates"],
        "final_holdout_evaluated": result["validation"]["final_holdout_evaluated"],
        "final_holdout_status": result["validation"]["final_holdout_status"],
        "disposition": result["disposition"],
    }, indent=2))

if __name__ == "__main__":
    main()
