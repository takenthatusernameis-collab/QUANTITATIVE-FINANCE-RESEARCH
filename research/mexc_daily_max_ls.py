"""Deterministic core for the frozen MEXC daily MAX replication."""
from __future__ import annotations
import math
import pandas as pd

WINDOW = 30
LEG_SIZE = 51
FEE_PER_SIDE = 0.0008
SLIPPAGE_BPS = (0.0, 2.5, 5.0, 10.0)
FINAL_START_INDEX = 584

def max_signal(close: pd.DataFrame) -> pd.DataFrame:
    """Maximum of the last 30 completed close-to-close simple returns, inclusive of t."""
    if close.shape[1] != 256 or close.isna().any().any():
        raise ValueError("fixed 256-symbol cohort must be complete")
    return close.pct_change().rolling(WINDOW, min_periods=WINDOW).max()

def select_legs(signal: pd.Series, symbols: list[str]) -> tuple[list[str], list[str]]:
    """Return (long highest MAX, short lowest MAX), deterministic symbol tie-break."""
    if len(symbols) != 256 or len(signal) != 256 or signal.isna().any():
        raise ValueError("fixed cohort signal unavailable")
    ordered = sorted(symbols, key=lambda s: (float(signal[s]), s))
    return ordered[-LEG_SIZE:], ordered[:LEG_SIZE]

def interval_indices(signal_index: int) -> tuple[int, int]:
    """Close t signal, next-open entry t+1, exit at open t+8."""
    return signal_index + 1, signal_index + 8

def signed_leg_returns(entry_open: pd.Series, exit_open: pd.Series,
                       longs: list[str], shorts: list[str]) -> tuple[float, float]:
    """Initial-NAV additive price P&L for 1x equal-dollar long and short legs."""
    if len(longs) != LEG_SIZE or len(shorts) != LEG_SIZE:
        raise ValueError("each leg must contain exactly 51 contracts")
    long_pnl = sum((float(exit_open[s]) / float(entry_open[s]) - 1.0) / LEG_SIZE for s in longs)
    short_pnl = -sum((float(exit_open[s]) / float(entry_open[s]) - 1.0) / LEG_SIZE for s in shorts)
    return long_pnl, short_pnl

def funding_cashflows(events: pd.DataFrame, entry_time, exit_time,
                      entry_open: pd.Series, event_day_open: pd.DataFrame,
                      longs: list[str], shorts: list[str]) -> tuple[float, float]:
    """Funding only for strict entry < settle < exit; daily-open notional proxy."""
    required = {"symbol", "settle_time", "funding_rate"}
    if not required.issubset(events.columns):
        raise ValueError("funding event schema incomplete")
    q = events[(events.settle_time > entry_time) & (events.settle_time < exit_time)]
    long_cash = short_cash = 0.0
    for row in q.itertuples(index=False):
        ratio = float(event_day_open.loc[row.settle_time.floor("D"), row.symbol]) / float(entry_open[row.symbol])
        cash = float(row.funding_rate) * ratio / LEG_SIZE
        if row.symbol in longs:
            long_cash -= cash
        elif row.symbol in shorts:
            short_cash += cash
    return long_cash, short_cash

def turnover_and_costs(slippage_bps: float) -> tuple[float, float, float]:
    """Per weekly interval: 2x close/open turnover, 8bp fee and stated slippage."""
    if slippage_bps not in SLIPPAGE_BPS:
        raise ValueError("unregistered slippage scenario")
    turnover = 4.0
    return turnover, turnover * FEE_PER_SIDE, turnover * slippage_bps / 10000.0

def assert_evaluation_index(signal_index: int, segment: str) -> tuple[int, int]:
    entry, exit_ = interval_indices(signal_index)
    if segment == "development" and exit_ >= 438:
        raise ValueError("development interval crosses validation boundary")
    if segment == "validation" and exit_ >= FINAL_START_INDEX:
        raise ValueError("validation interval reads sealed final segment")
    if segment not in {"development", "validation"}:
        raise ValueError("unknown segment")
    return entry, exit_
