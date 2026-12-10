#!/usr/bin/env python3
"""Reproduce the frozen MEXC turnover-surprise -> forward-RV panel test.

Standard-library only. The script verifies the committed panel hash, uses no
observations dated 2024-12-07 or later, and performs no network requests.
"""
from __future__ import annotations

import argparse
import collections
import csv
import datetime as dt
import gzip
import hashlib
import json
import math
import pathlib
import random
import statistics
from typing import Any

EXPECTED_PANEL_SHA256 = "5c468688311fa8866500e21ca235f864fa5aa9fcebbea919837668470e3e45e3"
EXPECTED_COHORT = 1167
DECISION_START = int(dt.datetime(2021, 2, 1, tzinfo=dt.timezone.utc).timestamp())
TRAIN_CUTOFF = int(dt.datetime(2023, 1, 1, tzinfo=dt.timezone.utc).timestamp())
OOS_DECISION_END = int(dt.datetime(2024, 12, 1, tzinfo=dt.timezone.utc).timestamp())
MAX_DATA_TIMESTAMP = int(dt.datetime(2024, 12, 6, tzinfo=dt.timezone.utc).timestamp())
GRID_ORIGIN_DAY = TRAIN_CUTOFF // 86400
BAR_SECONDS = 86400


class TestError(RuntimeError):
    pass


def sha256_file(path: pathlib.Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def read_categories(path: pathlib.Path) -> dict[str, str]:
    with path.open("r", encoding="utf-8", newline="") as stream:
        reader = csv.DictReader(stream)
        if not reader.fieldnames or "symbol" not in reader.fieldnames or "category" not in reader.fieldnames:
            raise TestError("universe.csv schema mismatch")
        return {row["symbol"]: row["category"] for row in reader}


def finite_float(value: str, field: str) -> float:
    try:
        x = float(value)
    except (TypeError, ValueError) as exc:
        raise TestError(f"invalid {field}") from exc
    if not math.isfinite(x):
        raise TestError(f"non-finite {field}")
    return x


def make_symbol_samples(symbol: str, bars: list[tuple[int, float, float]], category: str) -> list[tuple]:
    # Each bar: (UTC timestamp seconds, close, quote turnover amount).
    out: list[tuple] = []
    if len(bars) < 26:
        return out
    days = [row[0] // BAR_SECONDS for row in bars]
    closes = [row[1] for row in bars]
    amounts = [row[2] for row in bars]
    log_closes = [math.log(x) if x > 0 else float("nan") for x in closes]

    for i in range(20, len(bars) - 5):
        day = days[i]
        decision_ts = bars[i][0]
        if decision_ts < DECISION_START or decision_ts > OOS_DECISION_END:
            continue
        if (day - GRID_ORIGIN_DAY) % 5 != 0:
            continue
        # The complete trailing/forward 26-bar window must be consecutive UTC days.
        if any(days[j + 1] - days[j] != 1 for j in range(i - 20, i + 5)):
            continue
        amount_history = amounts[i - 20:i]
        amount_now = amounts[i]
        if amount_now <= 0 or any((not math.isfinite(x) or x <= 0) for x in amount_history):
            continue
        if any(not math.isfinite(x) for x in log_closes[i - 20:i + 6]):
            continue

        rv20 = sum((log_closes[j] - log_closes[j - 1]) ** 2 for j in range(i - 19, i + 1))
        rv5 = sum((log_closes[j] - log_closes[j - 1]) ** 2 for j in range(i + 1, i + 6))
        if rv20 <= 0 or rv5 <= 0:
            continue
        turnover_surprise = math.log(amount_now / statistics.median(amount_history))
        if not math.isfinite(turnover_surprise):
            continue
        out.append((symbol, day, math.log(rv20), math.log(rv5), turnover_surprise, category))
    return out


def load_samples(data_dir: pathlib.Path) -> tuple[list[tuple], dict[str, Any]]:
    manifest_path = data_dir / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if manifest.get("counts", {}).get("active_cross_margin_perpetuals") != EXPECTED_COHORT:
        raise TestError("unexpected broad-panel cohort count")
    panel_path = data_dir / "candles_panel.csv.gz"
    actual_sha = sha256_file(panel_path)
    if actual_sha != EXPECTED_PANEL_SHA256:
        raise TestError(f"candle panel hash mismatch: {actual_sha}")
    expected = manifest.get("files", {}).get("candles_panel.csv.gz", {}).get("sha256")
    if expected != actual_sha:
        raise TestError("candle panel digest does not match manifest")
    categories = read_categories(data_dir / "universe.csv")

    all_samples: list[tuple] = []
    current_symbol: str | None = None
    bars: list[tuple[int, float, float]] = []

    def flush(symbol: str | None, symbol_bars: list[tuple[int, float, float]]) -> None:
        if symbol is None:
            return
        all_samples.extend(make_symbol_samples(symbol, symbol_bars, categories.get(symbol, "unclassified")))

    with gzip.open(panel_path, "rt", encoding="utf-8", newline="") as stream:
        reader = csv.DictReader(stream)
        expected_columns = ["symbol", "time", "open", "high", "low", "close", "vol", "amount"]
        if reader.fieldnames != expected_columns:
            raise TestError(f"unexpected candle-panel schema: {reader.fieldnames}")
        for row in reader:
            timestamp = int(row["time"])
            # Hard stop: don't pass later timestamps to any feature/target calculation.
            if timestamp > MAX_DATA_TIMESTAMP:
                continue
            symbol = row["symbol"]
            if symbol != current_symbol:
                flush(current_symbol, bars)
                current_symbol = symbol
                bars = []
            close = finite_float(row["close"], f"{symbol}.close")
            amount = finite_float(row["amount"], f"{symbol}.amount")
            if timestamp % BAR_SECONDS:
                raise TestError(f"{symbol}: non-UTC-midnight candle")
            bars.append((timestamp, close, amount))
        flush(current_symbol, bars)

    if not all_samples:
        raise TestError("no usable samples were created")
    return all_samples, {
        "panel_sha256": actual_sha,
        "catalogue_active_cross_margin_contracts": EXPECTED_COHORT,
        "symbols_with_any_test_sample": len({r[0] for r in all_samples}),
        "sample_rows_before_minimum_training_history": len(all_samples),
    }


def fit_fixed_effect_model(rows: list[tuple], include_turnover: bool) -> dict[str, Any]:
    grouped: dict[str, list[tuple]] = collections.defaultdict(list)
    for row in rows:
        grouped[row[0]].append(row)
    grouped = {s: rs for s, rs in grouped.items() if len(rs) >= 20}
    if not grouped:
        raise TestError("no instruments pass the predeclared 20-training-observation minimum")

    means: dict[str, tuple[float, float, float]] = {}
    n = 0
    for symbol, rs in grouped.items():
        means[symbol] = (
            sum(x[2] for x in rs) / len(rs),
            sum(x[3] for x in rs) / len(rs),
            sum(x[4] for x in rs) / len(rs),
        )
        n += len(rs)

    sxx = sxy = szz = sxz = szy = 0.0
    for symbol, rs in grouped.items():
        mx, my, mz = means[symbol]
        for row in rs:
            x, y, z = row[2] - mx, row[3] - my, row[4] - mz
            sxx += x * x
            sxy += x * y
            if include_turnover:
                szz += z * z
                sxz += x * z
                szy += z * y

    if not include_turnover:
        if sxx <= 0:
            raise TestError("baseline design has zero variance")
        beta_x = sxy / sxx
        beta_z = 0.0
    else:
        det = sxx * szz - sxz * sxz
        if det <= 0:
            raise TestError("augmented design is singular")
        beta_x = (sxy * szz - szy * sxz) / det
        beta_z = (szy * sxx - sxy * sxz) / det

    residual_exp_sum = 0.0
    for symbol, rs in grouped.items():
        mx, my, mz = means[symbol]
        for row in rs:
            pred = my + beta_x * (row[2] - mx) + beta_z * (row[4] - mz)
            residual_exp_sum += math.exp(row[3] - pred)
    smearing = residual_exp_sum / n
    return {
        "means": means,
        "beta_log_rv20": beta_x,
        "beta_turnover_surprise": beta_z,
        "smearing": smearing,
        "symbols": set(grouped),
        "train_observations": n,
        "train_dates": len({row[1] for rs in grouped.values() for row in rs}),
    }


def score_model(model: dict[str, Any], rows: list[tuple]) -> list[tuple[int, str, float]]:
    scored: list[tuple[int, str, float]] = []
    for row in rows:
        symbol, day, log_rv20, log_rv5, turnover, _category = row
        if symbol not in model["symbols"]:
            continue
        mx, my, mz = model["means"][symbol]
        log_forecast = my + model["beta_log_rv20"] * (log_rv20 - mx)
        log_forecast += model["beta_turnover_surprise"] * (turnover - mz)
        forecast = math.exp(max(-60.0, min(40.0, log_forecast))) * model["smearing"]
        target = math.exp(log_rv5)
        ratio = target / forecast
        qlike = ratio - math.log(ratio) - 1.0
        scored.append((day, symbol, qlike))
    return scored


def moving_block_bootstrap(date_deltas: list[float], block_length: int, replicates: int, seed: int) -> list[float]:
    n = len(date_deltas)
    if n < block_length:
        raise TestError("not enough OOS dates for the declared moving-block bootstrap")
    starts = list(range(n - block_length + 1))
    blocks_per_rep = math.ceil(n / block_length)
    rng = random.Random(seed)
    output: list[float] = []
    for _ in range(replicates):
        selected: list[float] = []
        for _ in range(blocks_per_rep):
            start = rng.choice(starts)
            selected.extend(date_deltas[start:start + block_length])
        output.append(sum(selected[:n]) / n)
    return output


def run_test(data_dir: pathlib.Path) -> dict[str, Any]:
    samples, source_info = load_samples(data_dir)
    train = [r for r in samples if r[1] < TRAIN_CUTOFF // BAR_SECONDS]
    oos = [r for r in samples if TRAIN_CUTOFF // BAR_SECONDS <= r[1] <= OOS_DECISION_END // BAR_SECONDS]

    baseline = fit_fixed_effect_model(train, include_turnover=False)
    augmented = fit_fixed_effect_model(train, include_turnover=True)
    if baseline["symbols"] != augmented["symbols"]:
        raise TestError("baseline and augmented instrument sets differ")
    base_scores = score_model(baseline, oos)
    aug_scores = score_model(augmented, oos)
    base_map = {(day, symbol): loss for day, symbol, loss in base_scores}
    aug_map = {(day, symbol): loss for day, symbol, loss in aug_scores}
    keys = sorted(set(base_map) & set(aug_map))
    if len(keys) != len(base_map) or len(keys) != len(aug_map):
        raise TestError("baseline and augmented OOS sample keys differ")

    daily: dict[int, list[tuple[float, float]]] = collections.defaultdict(list)
    category_by_symbol = {r[0]: r[5] for r in samples}
    for day, symbol in keys:
        daily[day].append((base_map[(day, symbol)], aug_map[(day, symbol)]))
    date_deltas: list[float] = []
    date_base: list[float] = []
    date_aug: list[float] = []
    per_category: dict[str, dict[str, Any]] = collections.defaultdict(lambda: {"symbols": set(), "observations": 0, "delta_sum": 0.0})
    for day in sorted(daily):
        pairs = daily[day]
        b = sum(x[0] for x in pairs) / len(pairs)
        a = sum(x[1] for x in pairs) / len(pairs)
        date_base.append(b)
        date_aug.append(a)
        date_deltas.append(a - b)
        for key in [k for k in keys if k[0] == day]:
            symbol = key[1]
            cat = category_by_symbol.get(symbol, "unclassified")
            item = per_category[cat]
            item["symbols"].add(symbol)
            item["observations"] += 1
            item["delta_sum"] += aug_map[key] - base_map[key]

    boot = moving_block_bootstrap(date_deltas, block_length=4, replicates=2000, seed=20261210)
    boot.sort()
    low = boot[int(0.025 * (len(boot) - 1))]
    high = boot[int(0.975 * (len(boot) - 1))]
    delta = sum(date_deltas) / len(date_deltas)
    category_result = {
        cat: {
            "symbols": len(item["symbols"]),
            "observations": item["observations"],
            "mean_paired_qlike_delta": item["delta_sum"] / item["observations"],
        }
        for cat, item in sorted(per_category.items())
    }

    return {
        "test_id": "20261210-volume-surprise-forward-rv",
        "test_disposition": (
            "TEST_COMPLETED_ADVANCE"
            if augmented["beta_turnover_surprise"] > 0 and delta < 0 and high < 0
            else "TEST_COMPLETED_REJECT"
            if augmented["beta_turnover_surprise"] <= 0 or low > 0
            else "TEST_COMPLETED_INCONCLUSIVE"
        ),
        "source": source_info,
        "windows": {
            "training_decision_dates": ["2021-02-01", "2022-12-31"],
            "oos_decision_dates": ["2023-01-01", "2024-12-01"],
            "latest_forward_target_date": "2024-12-06",
            "no_data_on_or_after_2024-12-07_used": True,
            "grid": "one decision date every five calendar days, anchored at 2023-01-01",
            "required_window": "20 prior returns plus 5 future returns; 26 consecutive daily closes",
        },
        "training": {
            "symbols": len(augmented["symbols"]),
            "observations": augmented["train_observations"],
            "decision_dates": augmented["train_dates"],
            "baseline_beta_log_rv20": baseline["beta_log_rv20"],
            "augmented_beta_log_rv20": augmented["beta_log_rv20"],
            "augmented_beta_turnover_surprise": augmented["beta_turnover_surprise"],
            "baseline_smearing": baseline["smearing"],
            "augmented_smearing": augmented["smearing"],
        },
        "oos": {
            "symbols": len({symbol for _day, symbol in keys}),
            "observations": len(keys),
            "decision_dates": len(daily),
            "baseline_mean_date_qlike": sum(date_base) / len(date_base),
            "augmented_mean_date_qlike": sum(date_aug) / len(date_aug),
            "delta_augmented_minus_baseline": delta,
            "delta_ci95_moving_block": [low, high],
            "bootstrap": {"block_length_decision_dates": 4, "replicates": 2000, "seed": 20261210},
            "observations_per_date": {
                "minimum": min(len(v) for v in daily.values()),
                "maximum": max(len(v) for v in daily.values()),
            },
            "by_category": category_result,
        },
        "interpretation": [
            "Current-catalogue survivor cohort: not a historical point-in-time universe.",
            "Only crypto and unclassified instruments met the training-history minimum in this pre-2024-12-07 test window.",
            "This is a variance-forecasting diagnostic, not a net-return or executable trading-strategy backtest.",
            "Turnover ratios are within-symbol and dimensionless; no cross-quote P&L aggregation is performed.",
        ],
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", type=pathlib.Path, required=True)
    parser.add_argument("--output", type=pathlib.Path)
    args = parser.parse_args()
    result = run_test(args.data_dir)
    rendered = json.dumps(result, indent=2, sort_keys=True) + "\n"
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(rendered, encoding="utf-8")
    print(rendered, end="")


if __name__ == "__main__":
    main()
