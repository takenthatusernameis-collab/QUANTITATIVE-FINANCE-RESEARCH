"""Deterministic primitives for the idiosyncratic-volatility portfolio validation."""
from __future__ import annotations
import hashlib, math
from typing import Iterable

def rank_long_short(signals: Iterable[tuple[str, float]], fraction: float = 0.20, minimum_names: int = 20):
    rows = [(str(symbol), float(value)) for symbol, value in signals if math.isfinite(float(value))]
    rows.sort(key=lambda row: (row[1], row[0]))
    if len(rows) < minimum_names:
        return [], []
    k = max(1, int(math.floor(fraction * len(rows))))
    return [symbol for symbol, _ in rows[:k]], [symbol for symbol, _ in rows[-k:]]

def round_trip_cost_per_nav(per_side_bps: float, valid_long_fraction: float = 1.0, valid_short_fraction: float = 1.0):
    if not (0 <= valid_long_fraction <= 1 and 0 <= valid_short_fraction <= 1):
        raise ValueError("valid fractions must be in [0, 1]")
    return (float(per_side_bps) / 10_000.0) * 2.0 * (valid_long_fraction + valid_short_fraction)

def funding_pnl_fraction(funding_rate_sum: float, direction: int, position_weight: float):
    if direction not in (-1, 1):
        raise ValueError("direction must be +1 long or -1 short")
    return -direction * float(funding_rate_sum) * float(position_weight)

def sha256_parity(symbol: str):
    return int(hashlib.sha256(symbol.encode("utf-8")).hexdigest()[-1], 16) % 2

def valid_forward_open_path(opens):
    return bool(opens) and all(math.isfinite(float(x)) and float(x) > 0 for x in opens)
