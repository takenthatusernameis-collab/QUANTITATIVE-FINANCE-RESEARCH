"""Independent pandas reconstruction of the daily Supertrend event overlay.

This module reads the pinned raw MEXC archive and the already validated parent
tracker event ledgers. It deliberately does not import the primary strategy.
"""
from __future__ import annotations

import csv
import gzip
import hashlib
import io
import json
import math
import zipfile
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

EXPECTED_SHA = "eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de"
ATR_N = 10
ATR_M = 3.0
BLOCK_N = 30
BOOT_N = 5000
BOOT_SEED = 20261217
FORMATIONS = (1, 3, 5, 7, 14, 30)
HORIZONS = (1, 3, 5, 7, 14, 30)
NO_TRADE = {"NO_POST_EVENT_FLIP", "FLIP_TOO_LATE_FOR_HORIZON"}
KNOWN = NO_TRADE | {"TRADE"}
TRADE_SUFFIXES = (
    "status", "trend_at_event", "entry_flip_ts", "entry_ts",
    "exit_flip_ts", "exit_ts", "exit_reason", "entry_price", "exit_price",
    "return", "entry_delay_observed_bars", "held_observed_intervals", "elapsed_hours",
)


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _pandas_trend(frame: pd.DataFrame) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Build direction from daily rows with pandas Wilder-EWM and gap groups."""
    ordered = frame.sort_values("time", kind="mergesort").reset_index(drop=True).copy()
    times = ordered["time"].to_numpy(dtype=np.int64)
    open_prices = ordered["open"].to_numpy(dtype=np.float64)
    high = ordered["high"].to_numpy(dtype=np.float64)
    low = ordered["low"].to_numpy(dtype=np.float64)
    close = ordered["close"].to_numpy(dtype=np.float64)

    if len(times) and (np.any(np.diff(times) <= 0) or np.any(times % 86400 != 0)):
        raise ValueError("raw candle timestamps are not unique, increasing UTC daily bars")
    if np.any(~np.isfinite(open_prices)) or np.any(open_prices <= 0):
        raise ValueError("raw daily open is missing or invalid")

    # Pandas contiguous-run labels reset rolling ATR at every missing calendar bar.
    gap = pd.Series(times).diff().fillna(86400).ne(86400)
    run_id = gap.cumsum().to_numpy(dtype=np.int64)
    direction = np.zeros(len(ordered), dtype=np.int8)

    for run in np.unique(run_id):
        indices = np.flatnonzero(run_id == run)
        if len(indices) < ATR_N:
            continue
        hi = pd.Series(high[indices], dtype="float64")
        lo = pd.Series(low[indices], dtype="float64")
        cl = pd.Series(close[indices], dtype="float64")
        previous_close = cl.shift(1)
        true_range = pd.concat(
            [
                hi - lo,
                (hi - previous_close).abs(),
                (lo - previous_close).abs(),
            ],
            axis=1,
        ).max(axis=1, skipna=True)
        true_range.iloc[0] = hi.iloc[0] - lo.iloc[0]

        # Explicit SMA seed followed by pandas adjust=False exponential recursion.
        seeded = pd.Series(np.nan, index=true_range.index, dtype="float64")
        seeded.iloc[ATR_N - 1] = float(true_range.iloc[:ATR_N].mean())
        if len(indices) > ATR_N:
            seeded.iloc[ATR_N:] = true_range.iloc[ATR_N:].to_numpy()
        atr = seeded.ewm(alpha=1.0 / ATR_N, adjust=False, min_periods=1).mean()

        midpoint = (hi + lo) / 2.0
        basic_upper = midpoint + ATR_M * atr
        basic_lower = midpoint - ATR_M * atr
        upper = float(basic_upper.iloc[ATR_N - 1])
        lower = float(basic_lower.iloc[ATR_N - 1])
        trend = -1
        direction[indices[ATR_N - 1]] = trend

        for local in range(ATR_N, len(indices)):
            prior_close = float(cl.iloc[local - 1])
            current_upper = float(basic_upper.iloc[local])
            current_lower = float(basic_lower.iloc[local])
            upper = (
                current_upper if current_upper < upper or prior_close > upper else upper
            )
            lower = (
                current_lower if current_lower > lower or prior_close < lower else lower
            )
            if trend == -1:
                trend = 1 if float(cl.iloc[local]) > upper else -1
            else:
                trend = -1 if float(cl.iloc[local]) < lower else 1
            direction[indices[local]] = trend

    return times, open_prices, direction


def _read_symbol_series(
    zf: zipfile.ZipFile,
    symbol: str,
    coverage: dict[str, dict[str, str]],
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    row = coverage.get(symbol)
    if row is None:
        raise ValueError(f"{symbol}: missing pinned coverage record")
    raw_compressed = zf.read(row["candle_file"])
    if _sha(raw_compressed) != row["candle_file_sha256"]:
        raise ValueError(f"{symbol}: candle member hash mismatch in independent check")
    raw = gzip.decompress(raw_compressed)
    frame = pd.read_csv(io.BytesIO(raw))
    required = {"time", "open", "high", "low", "close"}
    if not required.issubset(frame.columns):
        raise ValueError(f"{symbol}: raw candle schema is incomplete")
    times, opens, direction = _pandas_trend(frame)
    return times, opens, direction


def _number(value: str | None) -> float | None:
    if value is None or value == "":
        return None
    parsed = float(value)
    return parsed if math.isfinite(parsed) else None


def _timestamp(value: str | None) -> int | None:
    number = _number(value)
    return None if number is None else int(number)


def _simulate_independently(
    times: np.ndarray,
    opens: np.ndarray,
    direction: np.ndarray,
    signal_ts: int,
    horizon: int,
    target: int,
) -> dict[str, Any]:
    event_position = int(np.searchsorted(times, signal_ts))
    if event_position >= len(times) or int(times[event_position]) != signal_ts:
        raise ValueError("selected signal close is not present in the selected symbol's daily data")
    state: dict[str, Any] = {
        "status": "", "trend_at_event": int(direction[event_position]),
        "entry_flip_ts": None, "entry_ts": None, "exit_flip_ts": None,
        "exit_ts": None, "exit_reason": "", "entry_price": None,
        "exit_price": None, "return": None, "entry_delay_observed_bars": None,
        "held_observed_intervals": None, "elapsed_hours": None,
    }
    first_open = int(np.searchsorted(times, signal_ts, side="right"))
    cap_position = first_open + horizon
    if horizon < 1 or cap_position >= len(times):
        state["status"] = "HORIZON_ENDPOINT_UNAVAILABLE"
        return state

    trigger = None
    trigger_open = None
    late = False
    for pos in range(max(1, event_position), cap_position):
        if direction[pos - 1] == -target and direction[pos] == target:
            next_open = pos + 1
            if next_open < len(times) and next_open < cap_position:
                trigger = pos
                trigger_open = next_open
                break
            late = True
            break

    if trigger is None or trigger_open is None:
        state["status"] = "FLIP_TOO_LATE_FOR_HORIZON" if late else "NO_POST_EVENT_FLIP"
        return state

    entry_price = float(opens[trigger_open])
    reversal = None
    reversal_open = None
    for pos in range(max(1, trigger_open), cap_position):
        if direction[pos - 1] == target and direction[pos] == -target:
            next_open = pos + 1
            if next_open < len(times) and next_open <= cap_position:
                reversal = pos
                reversal_open = next_open
                break

    if reversal_open is None:
        exit_position = cap_position
        exit_reason = "HORIZON_CAP"
    else:
        exit_position = reversal_open
        exit_reason = "OPPOSITE_SUPERTREND_FLIP"
    exit_price = float(opens[exit_position])
    if not (math.isfinite(entry_price) and entry_price > 0):
        state["status"] = "INVALID_ENTRY_PRICE"
        return state
    if not (math.isfinite(exit_price) and exit_price > 0):
        state["status"] = "INVALID_EXIT_PRICE"
        return state

    raw = exit_price / entry_price - 1.0
    return {
        "status": "TRADE",
        "trend_at_event": state["trend_at_event"],
        "entry_flip_ts": int(times[trigger]),
        "entry_ts": int(times[trigger_open]),
        "exit_flip_ts": int(times[reversal]) if reversal is not None else None,
        "exit_ts": int(times[exit_position]),
        "exit_reason": exit_reason,
        "entry_price": entry_price,
        "exit_price": exit_price,
        "return": float(raw if target == 1 else -raw),
        "entry_delay_observed_bars": int(trigger_open - first_open),
        "held_observed_intervals": int(exit_position - trigger_open),
        "elapsed_hours": float((int(times[exit_position]) - int(times[trigger_open])) / 3600.0),
    }


def _dist(values: list[float | None]) -> dict[str, Any]:
    array = np.asarray([np.nan if x is None else float(x) for x in values], dtype=np.float64)
    array = array[np.isfinite(array)]
    if not len(array):
        return {"n": 0, "mean": None, "median": None, "q05": None, "q95": None, "positive_fraction": None}
    return {
        "n": int(len(array)), "mean": float(array.mean()), "median": float(np.median(array)),
        "q05": float(np.quantile(array, 0.05)), "q95": float(np.quantile(array, 0.95)),
        "positive_fraction": float(np.mean(array > 0)),
    }


def _bootstrap(values: list[float | None], rng: np.random.Generator) -> dict[str, Any]:
    array = np.asarray([np.nan if x is None else float(x) for x in values], dtype=np.float64)
    valid = array[np.isfinite(array)]
    if not len(valid):
        return {"n": 0, "mean": None, "median": None, "ci95": [None, None], "p_two_sided": None}
    n_blocks = int(math.ceil(len(array) / BLOCK_N))
    offsets = np.arange(BLOCK_N, dtype=np.int64)
    samples = np.full(BOOT_N, np.nan, dtype=np.float64)
    for start in range(0, BOOT_N, 500):
        stop = min(BOOT_N, start + 500)
        starts = rng.integers(0, len(array), size=(stop - start, n_blocks), dtype=np.int64)
        positions = ((starts[:, :, None] + offsets[None, None, :]) % len(array)).reshape(stop-start, -1)[:, :len(array)]
        picked = array[positions]
        mask = np.isfinite(picked)
        counts = mask.sum(axis=1)
        sums = np.where(mask, picked, 0.0).sum(axis=1)
        okay = counts > 0
        samples[start:stop][okay] = sums[okay] / counts[okay]
    samples = samples[np.isfinite(samples)]
    p_value = min(1.0, 2.0 * min(float(np.mean(samples <= 0)), float(np.mean(samples >= 0))))
    return {
        "n": int(len(valid)), "mean": float(valid.mean()), "median": float(np.median(valid)),
        "ci95": [float(x) for x in np.quantile(samples, [0.025, 0.975])],
        "p_two_sided": p_value,
    }


def _holm(values: list[float | None]) -> list[float | None]:
    pairs = [(i, float(p)) for i, p in enumerate(values) if p is not None and math.isfinite(float(p))]
    pairs.sort(key=lambda pair: pair[1])
    output: list[float | None] = [None] * len(values)
    running = 0.0
    for rank, (index, p_value) in enumerate(pairs):
        running = max(running, min(1.0, (len(pairs) - rank) * p_value))
        output[index] = running
    return output


def _assert_close(name: str, actual: Any, expected: Any, tolerance: float = 1e-10) -> float:
    if actual is None or actual == "":
        if expected is not None:
            raise AssertionError(f"{name}: expected {expected!r}, found empty")
        return 0.0
    if expected is None:
        raise AssertionError(f"{name}: expected missing, found {actual!r}")
    if isinstance(expected, (int, np.integer)) and not isinstance(expected, bool):
        if int(float(actual)) != int(expected):
            raise AssertionError(f"{name}: {actual!r} != {expected!r}")
        return 0.0
    difference = abs(float(actual) - float(expected))
    if difference > tolerance:
        raise AssertionError(f"{name}: difference {difference} exceeds {tolerance}")
    return difference


def run_independent_overlay_check(
    archive_path: Path,
    tracker_dir: Path,
) -> dict[str, Any]:
    """Rebuild the overlay from archive bytes, then compare every trade and cell."""
    archive_path = Path(archive_path)
    tracker_dir = Path(tracker_dir)
    overlay_dir = tracker_dir / "supertrend_overlay"
    archive = archive_path.read_bytes()
    if _sha(archive) != EXPECTED_SHA:
        raise ValueError("pinned archive SHA mismatch in independent Supertrend check")

    with zipfile.ZipFile(io.BytesIO(archive)) as zf:
        bad_member = zf.testzip()
        if bad_member:
            raise ValueError(f"archive CRC failure at {bad_member}")
        manifest = json.loads(zf.read("manifest.json"))
        if str(manifest.get("run_id")) != "48133793141":
            raise ValueError("unexpected source acquisition run")
        coverage_rows = list(csv.DictReader(io.StringIO(zf.read("coverage.csv").decode("utf-8"))))
        coverage = {row["symbol"]: row for row in coverage_rows}
        if len(coverage) != 1180:
            raise ValueError("pinned source coverage manifest is incomplete")

        series_cache: dict[str, tuple[np.ndarray, np.ndarray, np.ndarray]] = {}
        event_count = 0
        trade_checks = 0
        pair_checks = 0
        max_trade_difference = 0.0
        max_pair_difference = 0.0
        independent_summary: list[dict[str, Any]] = []
        p_values: list[float | None] = []

        # Parent independent_check is invoked after the main builder, before final compression.
        rng = np.random.default_rng(BOOT_SEED)
        for formation in FORMATIONS:
            parent_path = tracker_dir / f"EVENT_LEDGER_L{formation:02d}.csv"
            overlay_path = overlay_dir / f"EVENT_LEDGER_L{formation:02d}.csv"
            with parent_path.open(newline="", encoding="utf-8") as handle:
                parent_rows = list(csv.DictReader(handle))
            with overlay_path.open(newline="", encoding="utf-8") as handle:
                overlay_rows = list(csv.DictReader(handle))
            if len(parent_rows) != len(overlay_rows):
                raise AssertionError(f"L{formation}: event ledger row count mismatch")

            summaries_for_formation = []
            for horizon in HORIZONS:
                gain_trade_values: list[float] = []
                lose_trade_values: list[float] = []
                gain_durations: list[float] = []
                lose_durations: list[float] = []
                delta_sequence: list[float | None] = []
                paired_strategy: list[float] = []
                paired_passive: list[float] = []
                gain_known = lose_known = gain_n = lose_n = pair_n = 0

                for parent, overlay in zip(parent_rows, overlay_rows):
                    if (parent["signal_ts"] != overlay["signal_ts"]
                            or parent["top_gainer_symbol"] != overlay["top_gainer_symbol"]
                            or parent["top_loser_symbol"] != overlay["top_loser_symbol"]):
                        raise AssertionError(f"L{formation}: event identity changed")
                    if horizon == HORIZONS[0]:
                        event_count += 1
                    signal_ts = int(parent["signal_ts"])
                    for side, target in (("gainer", 1), ("loser", -1)):
                        symbol = parent["top_gainer_symbol"] if side == "gainer" else parent["top_loser_symbol"]
                        if symbol not in series_cache:
                            series_cache[symbol] = _read_symbol_series(zf, symbol, coverage)
                        times, opens, trend = series_cache[symbol]
                        actual = _simulate_independently(times, opens, trend, signal_ts, horizon, target)
                        prefix = f"{side}_h{horizon}_"
                        actual_status = actual["status"]
                        stored_status = overlay[prefix + "status"]
                        if actual_status != stored_status:
                            raise AssertionError(
                                f"L{formation} H{horizon} {side} {signal_ts}: "
                                f"status {stored_status} != independent {actual_status}"
                            )
                        for suffix in TRADE_SUFFIXES:
                            expected = actual.get(suffix)
                            found = overlay.get(prefix + suffix, "")
                            if suffix in ("status", "exit_reason"):
                                if str(found or "") != str(expected or ""):
                                    raise AssertionError(
                                        f"L{formation} H{horizon} {side} {suffix}: "
                                        f"{found!r} != {expected!r}"
                                    )
                                diff = 0.0
                            else:
                                diff = _assert_close(
                                    f"L{formation} H{horizon} {side} {suffix}",
                                    found, expected,
                                )
                            max_trade_difference = max(max_trade_difference, diff)
                            trade_checks += 1
                        if actual_status == "TRADE":
                            if side == "gainer":
                                gain_n += 1
                                gain_trade_values.append(float(actual["return"]))
                                gain_durations.append(float(actual["held_observed_intervals"]))
                            else:
                                lose_n += 1
                                lose_trade_values.append(float(actual["return"]))
                                lose_durations.append(float(actual["held_observed_intervals"]))
                        if side == "gainer" and actual_status in KNOWN:
                            gain_known += 1
                        if side == "loser" and actual_status in KNOWN:
                            lose_known += 1

                    gain_raw = _number(parent.get(f"gainer_h{horizon}_return"))
                    lose_raw = _number(parent.get(f"loser_h{horizon}_return"))
                    gain_status = overlay[f"gainer_h{horizon}_status"]
                    lose_status = overlay[f"loser_h{horizon}_status"]
                    available = (
                        gain_raw is not None and lose_raw is not None
                        and gain_status in KNOWN and lose_status in KNOWN
                    )
                    expected_available = "1" if available else "0"
                    if overlay[f"pair_available_h{horizon}"] != expected_available:
                        raise AssertionError("pair availability flag mismatch")
                    pair_checks += 1
                    if available:
                        gain_return = _number(overlay[f"gainer_h{horizon}_return"]) or 0.0
                        lose_return = _number(overlay[f"loser_h{horizon}_return"]) or 0.0
                        if gain_status != "TRADE":
                            gain_return = 0.0
                        if lose_status != "TRADE":
                            lose_return = 0.0
                        strategy_pair = 0.5 * (gain_return + lose_return)
                        passive_pair = 0.5 * (gain_raw - lose_raw)
                        delta = strategy_pair - passive_pair
                        for field, expected_value in (
                            (f"supertrend_pair_h{horizon}_return", strategy_pair),
                            (f"passive_pair_h{horizon}_return", passive_pair),
                            (f"incremental_h{horizon}_return", delta),
                        ):
                            diff = _assert_close(
                                f"L{formation} H{horizon} {field}",
                                overlay[field], expected_value,
                            )
                            max_pair_difference = max(max_pair_difference, diff)
                        paired_strategy.append(strategy_pair)
                        paired_passive.append(passive_pair)
                        delta_sequence.append(delta)
                        pair_n += 1
                    else:
                        delta_sequence.append(None)
                        for field in (
                            f"supertrend_pair_h{horizon}_return",
                            f"passive_pair_h{horizon}_return",
                            f"incremental_h{horizon}_return",
                        ):
                            _assert_close(field, overlay[field], None)

                # Bootstrap values were calculated from the independent raw-data reconstruction above.
                boot = _bootstrap(delta_sequence, rng)
                p_values.append(boot["p_two_sided"])
                gain_dist = _dist(gain_trade_values)
                lose_dist = _dist(lose_trade_values)
                strategy_dist = _dist(paired_strategy)
                passive_dist = _dist(paired_passive)
                summaries_for_formation.append({
                    "formation_window": formation,
                    "forward_horizon": horizon,
                    "event_n": len(parent_rows),
                    "gainer_horizon_known_n": gain_known,
                    "loser_horizon_known_n": lose_known,
                    "gainer_trade_n": gain_n,
                    "loser_trade_n": lose_n,
                    "gainer_entry_rate": gain_n / gain_known if gain_known else None,
                    "loser_entry_rate": lose_n / lose_known if lose_known else None,
                    "pair_n": pair_n,
                    "supertrend_pair_mean": strategy_dist["mean"],
                    "supertrend_pair_median": strategy_dist["median"],
                    "supertrend_pair_positive_fraction": strategy_dist["positive_fraction"],
                    "passive_pair_mean": passive_dist["mean"],
                    "incremental_mean": boot["mean"],
                    "incremental_median": boot["median"],
                    "incremental_ci95_low": boot["ci95"][0],
                    "incremental_ci95_high": boot["ci95"][1],
                    "incremental_bootstrap_p": boot["p_two_sided"],
                    "incremental_holm_p": None,
                    "gainer_trade_mean": gain_dist["mean"],
                    "gainer_trade_median": gain_dist["median"],
                    "gainer_trade_win_rate": gain_dist["positive_fraction"],
                    "gainer_mean_held_intervals": float(np.mean(gain_durations)) if gain_durations else None,
                    "loser_trade_mean": lose_dist["mean"],
                    "loser_trade_median": lose_dist["median"],
                    "loser_trade_win_rate": lose_dist["positive_fraction"],
                    "loser_mean_held_intervals": float(np.mean(lose_durations)) if lose_durations else None,
                })
            independent_summary.extend(summaries_for_formation)

        # Verify the full summary against the independently rebuilt date/event sequence.
        adjusted = _holm(p_values)
        for row, adj in zip(independent_summary, adjusted):
            row["incremental_holm_p"] = adj

        primary_results = json.loads((overlay_dir / "RESULTS.json").read_text())
        primary_cells = {
            (int(row["formation_window"]), int(row["forward_horizon"])): row
            for row in primary_results["results"]
        }
        summary_rows = list(csv.DictReader((overlay_dir / "SUMMARY_36_CELLS.csv").open(newline="", encoding="utf-8")))
        csv_cells = {
            (int(row["formation_window"]), int(row["forward_horizon"])): row
            for row in summary_rows
        }
        if len(independent_summary) != 36 or len(primary_cells) != 36 or len(csv_cells) != 36:
            raise AssertionError("Supertrend summary must contain exactly 36 cells")

        summary_checks = 0
        max_summary_difference = 0.0
        for expected in independent_summary:
            key = (expected["formation_window"], expected["forward_horizon"])
            for label, actual in (
                ("json", primary_cells[key]),
                ("csv", csv_cells[key]),
            ):
                for metric, expected_value in expected.items():
                    found = actual.get(metric)
                    if metric in ("formation_window", "forward_horizon", "event_n",
                                  "gainer_horizon_known_n", "loser_horizon_known_n",
                                  "gainer_trade_n", "loser_trade_n", "pair_n"):
                        diff = _assert_close(f"{label} {key} {metric}", found, expected_value, tolerance=0)
                    else:
                        diff = _assert_close(f"{label} {key} {metric}", found, expected_value, tolerance=1e-10)
                    max_summary_difference = max(max_summary_difference, diff)
                    summary_checks += 1

        output = {
            "status": "PASS",
            "claim_class": "independent_pandas_raw_archive_reproduction_not_trading_alpha",
            "archive_sha256": EXPECTED_SHA,
            "unique_selected_symbols_reloaded": len(series_cache),
            "event_rows_reproduced": event_count,
            "trade_field_checks": trade_checks,
            "pair_field_checks": pair_checks,
            "summary_metric_checks": summary_checks,
            "summary_cells_reproduced": len(independent_summary),
            "max_trade_difference": max_trade_difference,
            "max_pair_difference": max_pair_difference,
            "max_summary_difference": max_summary_difference,
            "bootstrap_seed": BOOT_SEED,
            "bootstrap_repetitions": BOOT_N,
            "bootstrap_block_observations": BLOCK_N,
            "results": independent_summary,
        }
        (overlay_dir / "INDEPENDENT_CHECK.json").write_text(
            json.dumps(output, indent=2, sort_keys=True) + "\n", encoding="utf-8"
        )
        return output
