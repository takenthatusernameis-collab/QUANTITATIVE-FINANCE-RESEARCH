"""Deterministic primitives for the daily extreme-perpetual event study."""
from __future__ import annotations
import hashlib, json, math
from typing import Iterable, Mapping, Sequence

def valid_daily_return(previous_ts: int, current_ts: int, previous_close: float, current_close: float):
    if current_ts - previous_ts != 86_400:
        return None
    if not (math.isfinite(previous_close) and math.isfinite(current_close)):
        return None
    if previous_close <= 0 or current_close <= 0:
        return None
    return current_close / previous_close - 1.0

def rank_extremes(rows: Iterable[tuple[str, float]]):
    valid = [(str(symbol), float(value)) for symbol, value in rows if math.isfinite(float(value))]
    if not valid:
        raise ValueError("no rankable observations")
    maximum = max(value for _, value in valid)
    minimum = min(value for _, value in valid)
    winner = min((symbol for symbol, value in valid if value == maximum))
    loser = min((symbol for symbol, value in valid if value == minimum))
    return {"winner_symbol": winner, "loser_symbol": loser, "winner_return": maximum,
            "loser_return": minimum, "winner_ties": sum(value == maximum for _, value in valid),
            "loser_ties": sum(value == minimum for _, value in valid), "breadth": len(valid)}

def next_observed_open_outcome(times: Sequence[int], opens: Sequence[float], signal_index: int, horizon: int):
    if horizon < 1:
        raise ValueError("horizon must be at least one observed interval")
    entry_index = signal_index + 1
    exit_index = entry_index + horizon
    if signal_index < 0 or exit_index >= len(times) or exit_index >= len(opens):
        return None
    entry, exit_price = float(opens[entry_index]), float(opens[exit_index])
    if not (math.isfinite(entry) and math.isfinite(exit_price) and entry > 0 and exit_price > 0):
        return None
    entry_ts, exit_ts = int(times[entry_index]), int(times[exit_index])
    if exit_ts <= entry_ts:
        return None
    return {"return": exit_price / entry - 1.0, "entry_ts": entry_ts, "exit_ts": exit_ts,
            "elapsed_hours": (exit_ts - entry_ts) / 3600.0}

def directional_excursions(entry_open: float, highs: Sequence[float], lows: Sequence[float], direction: int):
    if direction not in (-1, 1):
        raise ValueError("direction must be +1 or -1")
    if not math.isfinite(entry_open) or entry_open <= 0 or not highs or not lows:
        return None
    hi = max(float(x) for x in highs if math.isfinite(float(x)))
    lo = min(float(x) for x in lows if math.isfinite(float(x)))
    if lo <= 0 or not math.isfinite(hi):
        return None
    if direction == 1:
        return {"mfe": hi / entry_open - 1.0, "mae": lo / entry_open - 1.0}
    return {"mfe": entry_open / lo - 1.0, "mae": entry_open / hi - 1.0}

def holm_adjust(p_values: Sequence[float]):
    values = [min(1.0, max(0.0, float(p))) for p in p_values]
    order = sorted(range(len(values)), key=lambda i: values[i])
    adjusted, running = [0.0] * len(values), 0.0
    for rank, index in enumerate(order):
        running = max(running, min(1.0, (len(values) - rank) * values[index]))
        adjusted[index] = running
    return adjusted

def stable_json_bytes(rows: Sequence[Mapping]):
    return (json.dumps(list(rows), sort_keys=True, separators=(",", ":"), ensure_ascii=False) + "\n").encode("utf-8")
