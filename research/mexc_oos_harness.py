#!/usr/bin/env python3
"""Fail-closed, one-shot MEXC historical OOS harness. No collection or paper state."""
from __future__ import annotations

import argparse
import bisect
import csv
import datetime as dt
import gzip
import hashlib
import json
import math
import os
import random
import statistics
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[1]
EXPERIMENT = ROOT / "research/experiments/20261207-data-eligible-crypto-usdt-perps"
PREREG = EXPERIMENT / "OOS_PREREGISTRATION.json"
CAPTURE = ROOT / "data/mexc/oos_raw_capture_20261208_20270728"
ATTEMPT = EXPERIMENT / "FINAL_OOS_EVALUATION_ATTEMPT.json"

BASELINE = {
    "strategy_git_blob_sha1": "2600fc329ded5eff4f1dfead8b3fc02001cce0ad",
    "manifest_git_blob_sha1": "bc72e39ddf082af838c317861c5818d746b50ead",
    "candle_panel_sha256": "82e7b3f7599b90bcf178a72d66e098a03105c21ea1ffabfa5baff8adab0f9f24",
    "funding_panel_sha256": "f9c5319a769870b6f6efe150bf21a9d96f84733acd9c6ec682720b52bc6c62ed",
    "results_md_git_blob_sha1": "8cfaced1ecb85ac9c3cbd1fd1623c6716e09fc2b",
    "results_json_git_blob_sha1": "029eda77843e927ca753218edc07539eb1bcf6f0",
    "per_symbol_csv_git_blob_sha1": "e54d257ddf97c7ddaf21f2cf98fc0b8aac2bc5e6",
}
CAPTURE_START = dt.date(2026, 12, 8)
CAPTURE_END = dt.date(2027, 7, 27)  # inclusive: final terminal proxy has this UTC date
SAMPLE_START = dt.date(2027, 1, 28)
SAMPLE_END = dt.date(2027, 7, 27)  # inclusive terminal proxy
INTERVALS = 180
MAX_EXECUTION_DELAY_SECONDS = 900
FEE_PER_SIDE = 0.0008
SLIPPAGE_CASES_BPS = (0.0, 2.5, 5.0, 10.0)
BLOCK_DAYS = 30
BOOTSTRAP_REPS = 2000
BOOTSTRAP_SEED = 20261207


def sha256_bytes(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def git_blob_sha1(value: bytes) -> str:
    header = f"blob {len(value)}\0".encode("ascii")
    return hashlib.sha1(header + value).hexdigest()


def parse_utc(value: str) -> dt.datetime:
    parsed = dt.datetime.fromisoformat(value.replace("Z", "+00:00"))
    if parsed.tzinfo is None or parsed.utcoffset() != dt.timedelta(0):
        raise ValueError(f"timestamp must be timezone-aware UTC: {value}")
    return parsed.astimezone(dt.timezone.utc)


def utc_text(value: dt.datetime) -> str:
    return value.astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def day_text(value: dt.date) -> str:
    return value.strftime("%Y-%m-%dT00:00:00Z")


def date_range(start: dt.date, end_inclusive: dt.date) -> list[dt.date]:
    if end_inclusive < start:
        return []
    return [start + dt.timedelta(days=i) for i in range((end_inclusive - start).days + 1)]


def expected_folds() -> list[dict[str, str]]:
    folds = []
    cursor = SAMPLE_START
    for number in range(1, 7):
        end = cursor + dt.timedelta(days=30)
        folds.append({
            "fold": f"F{number}",
            "start_utc": day_text(cursor),
            "end_utc_exclusive": day_text(end),
        })
        cursor = end
    if cursor != dt.date(2027, 7, 27):
        raise AssertionError("frozen fold plan no longer spans exactly 180 days")
    return folds


def validate_preregistration(prereg: dict[str, Any]) -> None:
    if prereg.get("experiment_id") != "MEXC-50D-TREND-VS-PERPETUAL-HODL-OOS-20261207":
        raise ValueError("unexpected experiment identity")
    if prereg.get("evaluation_status") != "OOS_PENDING":
        raise ValueError("pre-registration must remain OOS_PENDING before final evaluation")
    for field in ("frozen_harness_commit_sha", "frozen_harness_source_git_blob_sha1",
                  "frozen_harness_test_git_blob_sha1"):
        value = prereg.get(field, "")
        if not isinstance(value, str) or len(value) != 40 or any(ch not in "0123456789abcdef" for ch in value):
            raise ValueError(f"pre-registration does not pin a frozen harness value: {field}")
    pins = prereg.get("frozen_baseline", {})
    if pins != BASELINE:
        raise ValueError("frozen baseline pins differ from the independently recorded baseline")
    split = prereg.get("sealed_split", {})
    if split.get("raw_capture_start_utc") != day_text(CAPTURE_START):
        raise ValueError("raw capture start mismatch")
    if split.get("capture_end_inclusive_utc") != day_text(CAPTURE_END):
        raise ValueError("capture end mismatch")
    if split.get("final_oos_start_utc") != day_text(SAMPLE_START):
        raise ValueError("OOS start mismatch")
    if split.get("final_oos_terminal_proxy_day_utc") != day_text(SAMPLE_END):
        raise ValueError("OOS terminal date mismatch")
    if split.get("intervals") != INTERVALS or split.get("folds") != expected_folds():
        raise ValueError("frozen final holdout/fold plan mismatch")
    if prereg.get("strategy_rules", {}).get("lookback_completed_daily_closes") != 50:
        raise ValueError("strategy lookback changed")
    if prereg.get("strategy_rules", {}).get("parameter_search") != "NONE":
        raise ValueError("parameter search is prohibited for this confirmatory test")


def verify_frozen_harness(prereg: dict[str, Any], root: Path = ROOT) -> dict[str, str]:
    pins = {
        "frozen_harness_source_git_blob_sha1": root / "research/mexc_oos_harness.py",
        "frozen_harness_test_git_blob_sha1": root / "research/test_mexc_oos_harness.py",
    }
    observed = {}
    for key, path in pins.items():
        if not path.is_file():
            raise ValueError(f"frozen OOS harness file is missing: {path.relative_to(root)}")
        observed[key] = git_blob_sha1(path.read_bytes())
        if observed[key] != prereg[key]:
            raise ValueError(f"frozen OOS harness file changed: {path.relative_to(root)}")
    return observed


def verify_frozen_baseline(root: Path = ROOT) -> dict[str, str]:
    files = {
        "strategy_git_blob_sha1": root / "research/mexc_strategy_universe.py",
        "manifest_git_blob_sha1": root / "data/mexc/strategy_inputs/20261207-data-eligible-crypto-usdt-perps/source_manifest.json",
        "results_md_git_blob_sha1": root / "research/experiments/20261207-data-eligible-crypto-usdt-perps/RESULTS.md",
        "results_json_git_blob_sha1": root / "research/experiments/20261207-data-eligible-crypto-usdt-perps/RESULTS.json",
        "per_symbol_csv_git_blob_sha1": root / "research/experiments/20261207-data-eligible-crypto-usdt-perps/PER_SYMBOL_RESULTS.csv",
    }
    observed: dict[str, str] = {}
    for key, path in files.items():
        if not path.is_file():
            raise ValueError(f"frozen baseline file is missing: {path.relative_to(root)}")
        observed[key] = git_blob_sha1(path.read_bytes())
        if observed[key] != BASELINE[key]:
            raise ValueError(f"frozen baseline file changed: {path.relative_to(root)}")
    panels = {
        "candle_panel_sha256": root / "data/mexc/strategy_inputs/20261207-data-eligible-crypto-usdt-perps/candles_panel.csv.gz",
        "funding_panel_sha256": root / "data/mexc/strategy_inputs/20261207-data-eligible-crypto-usdt-perps/funding_panel.csv.gz",
    }
    for key, path in panels.items():
        if not path.is_file():
            raise ValueError(f"frozen baseline panel is missing: {path.relative_to(root)}")
        observed[key] = sha256_file(path)
        if observed[key] != BASELINE[key]:
            raise ValueError(f"frozen baseline panel changed: {path.relative_to(root)}")
    return observed


def read_gzip_csv(path: Path) -> list[dict[str, str]]:
    with gzip.open(path, "rt", encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def verify_file_record(capture_dir: Path, manifest: dict[str, Any], name: str) -> Path:
    record = manifest.get("files", {}).get(name)
    if not isinstance(record, dict) or not record.get("sha256"):
        raise ValueError(f"capture manifest has no hash record for {name}")
    path = capture_dir / name
    if not path.is_file() or sha256_file(path) != record["sha256"]:
        raise ValueError(f"capture file missing or hash mismatch: {name}")
    return path


def validate_execution_pair(signal_available: str, price_time: str, price_available: str,
                            max_delay: int = MAX_EXECUTION_DELAY_SECONDS) -> None:
    signal = parse_utc(signal_available)
    execution = parse_utc(price_time)
    available = parse_utc(price_available)
    if execution <= signal:
        raise ValueError("execution proxy must be strictly later than signal availability")
    if available > execution:
        raise ValueError("execution cannot precede source availability")
    if available < execution:
        raise ValueError("execution proxy timestamp must equal its source-receipt availability time")
    if (execution - signal).total_seconds() > max_delay:
        raise ValueError("execution proxy exceeds the frozen 15-minute delay limit")


def validate_daily_rows(rows: list[dict[str, str]], symbols: list[str]) -> dict[str, dict[dt.date, dict[str, Any]]]:
    required = {"symbol", "time", "open", "high", "low", "close", "available_at_utc"}
    if rows and not required.issubset(rows[0]):
        raise ValueError("daily candle schema missing required fields")
    expected_days = date_range(CAPTURE_START, CAPTURE_END)
    expected_times = {int(dt.datetime.combine(day, dt.time(), dt.timezone.utc).timestamp()) for day in expected_days}
    grouped: dict[str, dict[dt.date, dict[str, Any]]] = {symbol: {} for symbol in symbols}
    last_timestamp = {symbol: -1 for symbol in symbols}
    for row in rows:
        symbol = row["symbol"]
        if symbol not in grouped:
            raise ValueError(f"unexpected OOS cohort symbol: {symbol}")
        ts = int(row["time"])
        if ts % 86400:
            raise ValueError(f"non-UTC-midnight daily candle: {symbol} {ts}")
        day = dt.datetime.fromtimestamp(ts, dt.timezone.utc).date()
        if ts not in expected_times or day in grouped[symbol]:
            raise ValueError(f"out-of-window or duplicate daily candle: {symbol} {day}")
        if ts <= last_timestamp[symbol]:
            raise ValueError(f"daily candle timestamps are not increasing: {symbol} {day}")
        last_timestamp[symbol] = ts
        values = {key: float(row[key]) for key in ("open", "high", "low", "close")}
        if not all(math.isfinite(x) and x > 0 for x in values.values()):
            raise ValueError(f"non-finite or non-positive OHLC: {symbol} {day}")
        if not (values["low"] <= min(values["open"], values["close"]) <=
                max(values["open"], values["close"]) <= values["high"]):
            raise ValueError(f"OHLC invariant failed: {symbol} {day}")
        available = parse_utc(row["available_at_utc"])
        bar_end = dt.datetime.combine(day + dt.timedelta(days=1), dt.time(), dt.timezone.utc)
        if available < bar_end:
            raise ValueError(f"daily close recorded as available before bar completion: {symbol} {day}")
        grouped[symbol][day] = {"time": ts, **values, "available_at": available}
    for symbol in symbols:
        if set(grouped[symbol]) != set(expected_days):
            missing = sorted(set(expected_days) - set(grouped[symbol]))
            raise ValueError(f"daily candle coverage incomplete for {symbol}; missing={missing[:3]}")
    return grouped


def validate_execution_rows(rows: list[dict[str, str]], symbols: list[str],
                            daily: dict[str, dict[dt.date, dict[str, Any]]]) -> dict[str, dict[dt.date, dict[str, Any]]]:
    required = {"symbol", "decision_day_utc", "signal_available_at_utc",
                "price_observation_time_utc", "price_time_utc", "price", "price_available_at_utc"}
    if rows and not required.issubset(rows[0]):
        raise ValueError("execution proxy schema missing required fields")
    expected_days = date_range(SAMPLE_START, SAMPLE_END)
    expected = set(expected_days)
    grouped: dict[str, dict[dt.date, dict[str, Any]]] = {symbol: {} for symbol in symbols}
    last_decision_day: dict[str, dt.date | None] = {symbol: None for symbol in symbols}
    for row in rows:
        symbol = row["symbol"]
        if symbol not in grouped:
            raise ValueError(f"unexpected execution proxy symbol: {symbol}")
        day = parse_utc(row["decision_day_utc"]).date()
        if day not in expected or day in grouped[symbol]:
            raise ValueError(f"out-of-window or duplicate execution proxy: {symbol} {day}")
        if last_decision_day[symbol] is not None and day <= last_decision_day[symbol]:
            raise ValueError(f"execution decision dates are not increasing: {symbol} {day}")
        last_decision_day[symbol] = day
        prior = daily[symbol].get(day - dt.timedelta(days=1))
        if prior is None:
            raise ValueError(f"signal warm-up bar missing: {symbol} {day}")
        if parse_utc(row["signal_available_at_utc"]) != prior["available_at"]:
            raise ValueError(f"signal availability does not match the prior completed daily bar: {symbol} {day}")
        validate_execution_pair(row["signal_available_at_utc"], row["price_time_utc"],
                                row["price_available_at_utc"])
        observation = parse_utc(row["price_observation_time_utc"])
        signal = parse_utc(row["signal_available_at_utc"])
        receipt = parse_utc(row["price_available_at_utc"])
        if observation <= signal:
            raise ValueError(f"execution price observation predates signal availability: {symbol} {day}")
        if observation > receipt or (receipt - observation).total_seconds() > 60:
            raise ValueError(f"execution price observation is stale or future-dated: {symbol} {day}")
        price = float(row["price"])
        if not math.isfinite(price) or price <= 0:
            raise ValueError(f"invalid execution proxy price: {symbol} {day}")
        grouped[symbol][day] = {
            "decision_day": day,
            "signal_available_at": parse_utc(row["signal_available_at_utc"]),
            "time": parse_utc(row["price_time_utc"]),
            "available_at": parse_utc(row["price_available_at_utc"]),
            "price": price,
        }
    for symbol in symbols:
        if set(grouped[symbol]) != expected:
            missing = sorted(expected - set(grouped[symbol]))
            raise ValueError(f"execution proxy coverage incomplete for {symbol}; missing={missing[:3]}")
        ordered = [grouped[symbol][day] for day in expected_days]
        times = [record["time"] for record in ordered]
        if times != sorted(times) or len(times) != len(set(times)):
            raise ValueError(f"execution proxy timestamps are not unique and increasing: {symbol}")
    return grouped


def validate_funding_rows(rows: list[dict[str, str]], symbols: list[str]) -> dict[str, list[tuple[dt.datetime, float]]]:
    required = {"symbol", "settle_time_utc", "funding_rate", "available_at_utc"}
    if rows and not required.issubset(rows[0]):
        raise ValueError("funding event schema missing required fields")
    grouped: dict[str, list[tuple[dt.datetime, float]]] = {symbol: [] for symbol in symbols}
    seen: set[tuple[str, dt.datetime]] = set()
    last_settlement: dict[str, dt.datetime | None] = {symbol: None for symbol in symbols}
    for row in rows:
        symbol = row["symbol"]
        if symbol not in grouped:
            raise ValueError(f"unexpected funding symbol: {symbol}")
        settled = parse_utc(row["settle_time_utc"])
        available = parse_utc(row["available_at_utc"])
        if available <= settled:
            raise ValueError(f"funding event is not proven available after settlement: {symbol}")
        rate = float(row["funding_rate"])
        if not math.isfinite(rate):
            raise ValueError(f"non-finite funding rate: {symbol}")
        key = (symbol, settled)
        if key in seen:
            raise ValueError(f"duplicate funding settlement: {symbol} {row['settle_time_utc']}")
        if last_settlement[symbol] is not None and settled <= last_settlement[symbol]:
            raise ValueError(f"funding settlements are not increasing: {symbol}")
        last_settlement[symbol] = settled
        seen.add(key)
        grouped[symbol].append((settled, rate))
    for symbol in symbols:
        if not grouped[symbol]:
            raise ValueError(f"funding history missing for fixed cohort member: {symbol}")
    return grouped


def load_and_validate_capture(capture_dir: Path, prereg_path: Path = PREREG) -> dict[str, Any]:
    prereg_bytes = prereg_path.read_bytes()
    prereg = json.loads(prereg_bytes)
    validate_preregistration(prereg)
    manifest_path = capture_dir / "capture_manifest.json"
    if not manifest_path.is_file():
        raise ValueError("sealed OOS capture manifest is missing")
    manifest_bytes = manifest_path.read_bytes()
    manifest = json.loads(manifest_bytes)
    if manifest.get("capture_mode") != "RAW_MARKET_DATA_ONLY" or manifest.get("strategy_outputs_created") is not False:
        raise ValueError("capture must be raw-only and contain no strategy outputs")
    if manifest.get("preregistration_sha256") != sha256_bytes(prereg_bytes):
        raise ValueError("capture was not collected against this exact pre-registration")
    if manifest.get("capture_start_utc") != day_text(CAPTURE_START) or manifest.get("capture_end_inclusive_utc") != day_text(CAPTURE_END):
        raise ValueError("capture window does not match frozen pre-registration")
    baseline_manifest = json.loads((ROOT / "data/mexc/strategy_inputs/20261207-data-eligible-crypto-usdt-perps/source_manifest.json").read_text())
    symbols = sorted(item["symbol"] for item in baseline_manifest["symbols"])
    if manifest.get("symbols") != symbols or len(symbols) != 256:
        raise ValueError("capture does not contain the exact frozen 256-symbol cohort")
    lifecycle = manifest.get("lifecycle_status_by_symbol")
    if not isinstance(lifecycle, dict) or set(lifecycle) != set(symbols):
        raise ValueError("capture lacks exact per-symbol lifecycle reconciliation")
    if any(value != "ACTIVE_THROUGH_HOLDOUT" for value in lifecycle.values()):
        raise ValueError("fixed cohort lifecycle is unresolved or a member did not remain active through the test")
    source_commit = manifest.get("source_commit_sha", "")
    if not isinstance(source_commit, str) or len(source_commit) != 40 or any(ch not in "0123456789abcdef" for ch in source_commit):
        raise ValueError("capture source commit is missing or malformed")
    provenance_path = verify_file_record(capture_dir, manifest, "request_provenance.jsonl.gz")
    provenance_count = 0
    with gzip.open(provenance_path, "rt", encoding="utf-8") as provenance:
        for line_number, line in enumerate(provenance, 1):
            provenance_count += 1
            item = json.loads(line)
            for field in ("url", "request_started_at_utc", "response_received_at_utc",
                          "http_status", "response_sha256"):
                if field not in item:
                    raise ValueError(f"request provenance line {line_number} lacks {field}")
            parsed_url = urlparse(item["url"])
            if parsed_url.scheme != "https" or not parsed_url.hostname or not (
                parsed_url.hostname == "mexc.com" or parsed_url.hostname.endswith(".mexc.com")
            ):
                raise ValueError(f"request provenance contains a non-MEXC or non-HTTPS URL at line {line_number}")
            if int(item["http_status"]) != 200:
                raise ValueError(f"request provenance contains failed HTTP status at line {line_number}")
            if len(item["response_sha256"]) != 64 or any(ch not in "0123456789abcdef" for ch in item["response_sha256"]):
                raise ValueError(f"request provenance response hash is malformed at line {line_number}")
            if parse_utc(item["response_received_at_utc"]) < parse_utc(item["request_started_at_utc"]):
                raise ValueError(f"request provenance timestamps are reversed at line {line_number}")
    if provenance_count == 0:
        raise ValueError("raw capture has no request provenance records")
    candle_path = verify_file_record(capture_dir, manifest, "daily_candles.csv.gz")
    proxy_path = verify_file_record(capture_dir, manifest, "execution_proxies.csv.gz")
    funding_path = verify_file_record(capture_dir, manifest, "funding_events.csv.gz")
    daily = validate_daily_rows(read_gzip_csv(candle_path), symbols)
    proxies = validate_execution_rows(read_gzip_csv(proxy_path), symbols, daily)
    funding = validate_funding_rows(read_gzip_csv(funding_path), symbols)
    return {
        "manifest": manifest,
        "manifest_sha256": sha256_bytes(manifest_bytes),
        "symbols": symbols,
        "daily": daily,
        "proxies": proxies,
        "funding": funding,
    }


def strategy_target(bars: dict[dt.date, dict[str, Any]], decision_day: dt.date, mode: str) -> float:
    signal_day = decision_day - dt.timedelta(days=1)
    old_day = signal_day - dt.timedelta(days=50)
    if signal_day not in bars or old_day not in bars:
        raise ValueError(f"50-day signal warm-up missing for {decision_day}")
    momentum = bars[signal_day]["close"] / bars[old_day]["close"] - 1.0
    if mode == "trend_ls":
        return 1.0 if momentum > 0 else -1.0
    if mode == "trend_lf":
        return 1.0 if momentum > 0 else 0.0
    if mode == "hodl":
        return 1.0
    raise ValueError(f"unknown strategy mode: {mode}")


def simulate_symbol_oos(bars: dict[dt.date, dict[str, Any]],
                        proxies: dict[dt.date, dict[str, Any]],
                        funding: list[tuple[dt.datetime, float]],
                        mode: str, slippage_bps: float) -> tuple[list[float], dict[str, Any]]:
    days = date_range(SAMPLE_START, SAMPLE_END)
    per_side = FEE_PER_SIDE + slippage_bps / 10000.0
    proxy_times = [proxies[day]["time"] for day in days]
    funding_by_interval = [0.0] * INTERVALS
    for settled, rate in funding:
        interval_index = bisect.bisect_left(proxy_times, settled) - 1
        if 0 <= interval_index < INTERVALS:
            funding_by_interval[interval_index] += rate
    qty = 0.0
    previous_target: float | None = None
    nav = 1.0
    depleted = False
    pnl: list[float] = []
    turnover = costs = funding_cash = 0.0
    switches = long_intervals = short_intervals = flat_intervals = 0
    for index in range(INTERVALS):
        day, next_day = days[index], days[index + 1]
        p0, p1 = proxies[day], proxies[next_day]
        price0, price1 = p0["price"], p1["price"]
        if depleted:
            pnl.append(0.0)
            continue
        target = strategy_target(bars, day, mode)
        trade_cost = 0.0
        if previous_target is None or not math.isclose(target, previous_target, abs_tol=1e-12):
            traded_notional = abs(target - qty * price0)
            trade_cost = traded_notional * per_side
            turnover += traded_notional
            costs += trade_cost
            qty = target / price0 if target else 0.0
            previous_target = target
            switches += 1
        gross_price_pnl = qty * (price1 - price0)
        realized_funding = -(qty * price0) * funding_by_interval[index]
        funding_cash += realized_funding
        daily = gross_price_pnl + realized_funding - trade_cost
        if nav + daily <= 0:
            daily = -nav
            nav = 0.0
            depleted = True
        else:
            nav += daily
        pnl.append(daily)
        position = qty * price0
        if position > 0:
            long_intervals += 1
        elif position < 0:
            short_intervals += 1
        else:
            flat_intervals += 1
    if not depleted:
        terminal_cost = abs(qty * proxies[days[-1]]["price"]) * per_side
        costs += terminal_cost
        turnover += abs(qty * proxies[days[-1]]["price"])
        if pnl and nav - terminal_cost <= 0:
            pnl[-1] -= nav
            nav = 0.0
            depleted = True
        elif pnl:
            pnl[-1] -= terminal_cost
            nav -= terminal_cost
    return pnl, {
        "total_turnover_fraction_initial_sleeve": turnover,
        "transaction_cost_fraction_initial_sleeve": costs,
        "realized_funding_fraction_initial_sleeve": funding_cash,
        "position_switches": switches,
        "long_intervals": long_intervals,
        "short_intervals": short_intervals,
        "flat_intervals": flat_intervals,
        "equity_depleted": depleted,
    }


def metrics(pnl: list[float]) -> dict[str, Any]:
    if not pnl:
        raise ValueError("cannot calculate metrics for an empty sample")
    nav = 1.0
    peak = 1.0
    max_drawdown = 0.0
    for value in pnl:
        nav += value
        peak = max(peak, nav)
        max_drawdown = min(max_drawdown, nav / peak - 1.0 if peak > 0 else -1.0)
    standard_deviation = statistics.stdev(pnl) if len(pnl) > 1 else 0.0
    downside = math.sqrt(sum(min(value, 0.0) ** 2 for value in pnl) / len(pnl))
    years = len(pnl) / 365.25
    return {
        "intervals": len(pnl),
        "total_return": nav - 1.0,
        "cagr": nav ** (1.0 / years) - 1.0 if nav > 0 else -1.0,
        "annualized_volatility": standard_deviation * math.sqrt(365.25),
        "sharpe_rf_zero": statistics.mean(pnl) / standard_deviation * math.sqrt(365.25) if standard_deviation else None,
        "sortino_target_zero": statistics.mean(pnl) / downside * math.sqrt(365.25) if downside else None,
        "max_drawdown": max_drawdown,
        "equity_depleted": nav <= 0,
    }


def moving_block_bootstrap_ci(differences: list[float], block_days: int = BLOCK_DAYS,
                              reps: int = BOOTSTRAP_REPS, seed: int = BOOTSTRAP_SEED) -> dict[str, Any]:
    if not differences or len(differences) < block_days:
        raise ValueError("paired bootstrap sample is shorter than one block")
    rng = random.Random(seed)
    n = len(differences)
    totals: list[float] = []
    blocks_needed = math.ceil(n / block_days)
    for _ in range(reps):
        sample: list[float] = []
        for _ in range(blocks_needed):
            start = rng.randrange(n)
            sample.extend(differences[(start + offset) % n] for offset in range(block_days))
        totals.append(sum(sample[:n]))
    totals.sort()
    return {
        "method": "paired circular moving-block bootstrap",
        "block_days": block_days,
        "replications": reps,
        "seed": seed,
        "observed_cumulative_excess": sum(differences),
        "ci_95_lower": totals[int(0.025 * (reps - 1))],
        "ci_95_upper": totals[int(0.975 * (reps - 1))],
    }


def claim_one_time_evaluation(path: Path, prereg_sha256: str, capture_sha256: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    record = {
        "state": "ATTEMPT_STARTED",
        "preregistration_sha256": prereg_sha256,
        "capture_manifest_sha256": capture_sha256,
        "attempted_at_utc": utc_text(dt.datetime.now(dt.timezone.utc)),
        "policy": "at-most-once; an attempted final-holdout evaluation may never be reset or repeated",
    }
    flags = os.O_WRONLY | os.O_CREAT | os.O_EXCL
    fd = os.open(path, flags, 0o644)
    with os.fdopen(fd, "w", encoding="utf-8") as handle:
        json.dump(record, handle, sort_keys=True, indent=2)
        handle.write("\n")


def evaluate(capture: dict[str, Any], root: Path = ROOT) -> dict[str, Any]:
    prereg_bytes = PREREG.read_bytes()
    if (EXPERIMENT / "OOS_RESULTS.json").exists() or (EXPERIMENT / "OOS_RESULTS.md").exists():
        raise ValueError("final OOS result already exists; one-time evaluation must never be repeated")
    claim_one_time_evaluation(ATTEMPT, sha256_bytes(prereg_bytes), capture["manifest_sha256"])
    symbols = capture["symbols"]
    all_symbol_results: dict[str, dict[str, Any]] = {}
    portfolio: dict[str, list[float]] = {}
    diagnostics: dict[str, dict[str, Any]] = {}
    for mode in ("hodl", "trend_ls", "trend_lf"):
        per_symbol_pnl = []
        per_symbol_metrics = {}
        diag_rows = []
        for symbol in symbols:
            pnl, diag = simulate_symbol_oos(capture["daily"][symbol], capture["proxies"][symbol],
                                            capture["funding"][symbol], mode, 5.0)
            per_symbol_pnl.append(pnl)
            per_symbol_metrics[symbol] = metrics(pnl)
            diag_rows.append(diag)
            all_symbol_results.setdefault(symbol, {})[mode] = {
                "metrics": per_symbol_metrics[symbol],
                "diagnostics": diag,
            }
        portfolio[mode] = [sum(rows[i] for rows in per_symbol_pnl) / len(symbols) for i in range(INTERVALS)]
        diagnostics[mode] = {
            "symbols": len(symbols),
            "total_turnover_fraction_initial_portfolio": sum(x["total_turnover_fraction_initial_sleeve"] for x in diag_rows) / len(symbols),
            "transaction_cost_fraction_initial_portfolio": sum(x["transaction_cost_fraction_initial_sleeve"] for x in diag_rows) / len(symbols),
            "realized_funding_fraction_initial_portfolio": sum(x["realized_funding_fraction_initial_sleeve"] for x in diag_rows) / len(symbols),
            "depleted_sleeves": sum(bool(x["equity_depleted"]) for x in diag_rows),
            "mean_long_intervals_per_symbol": statistics.mean(x["long_intervals"] for x in diag_rows),
            "mean_short_intervals_per_symbol": statistics.mean(x["short_intervals"] for x in diag_rows),
            "mean_flat_intervals_per_symbol": statistics.mean(x["flat_intervals"] for x in diag_rows),
        }
    folds = []
    for fold in expected_folds():
        start = parse_utc(fold["start_utc"]).date()
        stop = parse_utc(fold["end_utc_exclusive"]).date()
        first_index = (start - SAMPLE_START).days
        last_index = (stop - SAMPLE_START).days
        folds.append({
            "fold": fold["fold"],
            "start_utc": fold["start_utc"],
            "end_utc_exclusive": fold["end_utc_exclusive"],
            "strategies": {mode: metrics(values[first_index:last_index]) for mode, values in portfolio.items()},
        })
    difference_ls = [a - b for a, b in zip(portfolio["trend_ls"], portfolio["hodl"])]
    difference_lf = [a - b for a, b in zip(portfolio["trend_lf"], portfolio["hodl"])]
    ci_ls = moving_block_bootstrap_ci(difference_ls)
    ci_lf = moving_block_bootstrap_ci(difference_lf)
    folds_beating_hodl = sum(
        fold["strategies"]["trend_ls"]["total_return"] > fold["strategies"]["hodl"]["total_return"]
        for fold in folds
    )
    if ci_ls["ci_95_upper"] <= 0:
        disposition = "FALSIFIED"
    elif ci_ls["ci_95_lower"] > 0 and sum(difference_ls) > 0 and folds_beating_hodl >= 4:
        disposition = "PASS"
    else:
        disposition = "INCONCLUSIVE"
    cost_sensitivity = {}
    for bps in SLIPPAGE_CASES_BPS:
        mode_results = {}
        for mode in ("hodl", "trend_ls", "trend_lf"):
            pnl_by_symbol = [
                simulate_symbol_oos(capture["daily"][symbol], capture["proxies"][symbol],
                                    capture["funding"][symbol], mode, bps)[0]
                for symbol in symbols
            ]
            aggregate = [sum(row[i] for row in pnl_by_symbol) / len(symbols) for i in range(INTERVALS)]
            mode_results[mode] = metrics(aggregate)
        cost_sensitivity[str(bps)] = mode_results
    contributors = sorted(
        ((symbol, result["trend_ls"]["metrics"]["total_return"]) for symbol, result in all_symbol_results.items()),
        key=lambda item: item[1], reverse=True,
    )
    positive_total = sum(max(0.0, item[1]) for item in contributors)
    ls_excess_by_symbol = [
        all_symbol_results[symbol]["trend_ls"]["metrics"]["total_return"] -
        all_symbol_results[symbol]["hodl"]["metrics"]["total_return"]
        for symbol in symbols
    ]
    lf_excess_by_symbol = [
        all_symbol_results[symbol]["trend_lf"]["metrics"]["total_return"] -
        all_symbol_results[symbol]["hodl"]["metrics"]["total_return"]
        for symbol in symbols
    ]
    cross_sectional = {
        "symbols": len(symbols),
        "trend_long_short_beats_hodl_count": sum(value > 0 for value in ls_excess_by_symbol),
        "trend_long_short_beats_hodl_fraction": sum(value > 0 for value in ls_excess_by_symbol) / len(symbols),
        "trend_long_short_mean_excess_vs_hodl": statistics.mean(ls_excess_by_symbol),
        "trend_long_short_median_excess_vs_hodl": statistics.median(ls_excess_by_symbol),
        "trend_long_flat_beats_hodl_count": sum(value > 0 for value in lf_excess_by_symbol),
        "trend_long_flat_mean_excess_vs_hodl": statistics.mean(lf_excess_by_symbol),
        "trend_long_flat_median_excess_vs_hodl": statistics.median(lf_excess_by_symbol),
    }
    result = {
        "schema_version": 1,
        "status": "OOS_COMPLETED_ONCE",
        "hypothesis_disposition": disposition,
        "folds_beating_hodl": folds_beating_hodl,
        "cross_sectional_vs_hodl": cross_sectional,
        "experiment_id": "MEXC-50D-TREND-VS-PERPETUAL-HODL-OOS-20261207",
        "preregistration_sha256": sha256_bytes(prereg_bytes),
        "capture_manifest_sha256": capture["manifest_sha256"],
        "source_acceptance": "NOT_ESTABLISHED",
        "historical_universe_acceptance": "NOT_ESTABLISHED",
        "cohort": {"symbols": len(symbols), "policy": "exact pinned 256-contract cohort; current-catalogue survivors, not a historically complete universe"},
        "sample": {"start_utc": day_text(SAMPLE_START), "terminal_proxy_day_utc": day_text(SAMPLE_END), "intervals": INTERVALS},
        "portfolio": {mode: {"metrics": metrics(values), "diagnostics": diagnostics[mode]} for mode, values in portfolio.items()},
        "paired_excess_ci": {
            "trend_long_short_vs_hodl": ci_ls,
            "trend_long_flat_vs_hodl": ci_lf,
        },
        "folds": folds,
        "cost_sensitivity_slippage_bps_per_side": cost_sensitivity,
        "top_ten_trend_contributor_share_of_positive_symbol_pnl": (
            sum(max(0.0, value) for _, value in contributors[:10]) / positive_total if positive_total else None
        ),
        "limitations": [
            "The 256-contract cohort is survivor-biased and does not establish a complete historical MEXC universe.",
            "Funding is a realized cash flow after settlement, never a predictive feature; endpoint settlement time is not publication time.",
            "The execution proxy is a fresh public-price observation received after signal availability; its receipt time is used as the execution timestamp. It is not a guaranteed fill.",
            "Fees and slippage are scenario assumptions, not measured historical execution costs.",
            "Actual exchange margin, liquidation, order-book capacity and market impact are not modeled.",
            "No strategy parameter search or selection is permitted in this confirmatory experiment.",
        ],
        "per_symbol": all_symbol_results,
    }
    report_dir = EXPERIMENT
    report_dir.mkdir(parents=True, exist_ok=True)
    (report_dir / "OOS_RESULTS.json").write_text(json.dumps(result, sort_keys=True, indent=2) + "\n", encoding="utf-8")
    (report_dir / "OOS_RESULTS.md").write_text(render_markdown(result), encoding="utf-8")
    attempt_record = json.loads(ATTEMPT.read_text(encoding="utf-8"))
    attempt_record["state"] = "COMPLETED"
    ATTEMPT.write_text(json.dumps(attempt_record, sort_keys=True, indent=2) + "\n", encoding="utf-8")
    (report_dir / "OOS_STATUS.json").write_text(json.dumps({
        "status": "OOS_COMPLETED_ONCE",
        "hypothesis_disposition": disposition,
        "evaluation_attempt": "COMPLETED",
        "result": "OOS_RESULTS.json",
        "source_acceptance": "NOT_ESTABLISHED",
        "historical_universe_acceptance": "NOT_ESTABLISHED",
    }, sort_keys=True, indent=2) + "\n", encoding="utf-8")
    return result



def render_markdown(result: dict[str, Any]) -> str:
    lines = [
        "# Frozen MEXC 50-day trend versus perpetual HODL — OOS",
        "",
        f"**Hypothesis disposition: {result['hypothesis_disposition']}**. Evaluation was performed once; source and historical-universe acceptance remain unresolved.",
        "",
        f"- Sample: {result['sample']['start_utc']} through terminal proxy {result['sample']['terminal_proxy_day_utc']}",
        f"- Intervals: {result['sample']['intervals']}",
        f"- Exact fixed cohort: {result['cohort']['symbols']} current-catalogue survivors",
        f"- Pre-registration SHA-256: {result['preregistration_sha256']}",
        f"- Raw capture manifest SHA-256: {result['capture_manifest_sha256']}",
        "",
        "## Portfolio results",
        "",
        "| Strategy | Net return | CAGR | Volatility | Sharpe | Sortino | Max drawdown |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for mode, details in result["portfolio"].items():
        m = details["metrics"]
        lines.append(
            f"| {mode} | {m['total_return']:.2%} | {m['cagr']:.2%} | "
            f"{m['annualized_volatility']:.2%} | {m['sharpe_rf_zero'] if m['sharpe_rf_zero'] is not None else 'n/a'} | "
            f"{m['sortino_target_zero'] if m['sortino_target_zero'] is not None else 'n/a'} | {m['max_drawdown']:.2%} |"
        )
    lines += ["", "## Paired excess-return uncertainty", ""]
    for key, ci in result["paired_excess_ci"].items():
        lines.append(
            f"- {key}: observed excess {ci['observed_cumulative_excess']:.2%}; "
            f"95% interval [{ci['ci_95_lower']:.2%}, {ci['ci_95_upper']:.2%}] "
            f"using {ci['replications']} circular moving-block draws."
        )
    lines += ["", "## Fold diagnostics", "", "| Fold | Start | End (exclusive) | " + " | ".join(result["portfolio"].keys()) + " |", "|---|---|---| " + " | ".join(["---:"] * len(result["portfolio"])) + " |"]
    for fold in result["folds"]:
        values = [f"{fold['strategies'][mode]['total_return']:.2%}" for mode in result["portfolio"]]
        lines.append(f"| {fold['fold']} | {fold['start_utc']} | {fold['end_utc_exclusive']} | " + " | ".join(values) + " |")
    lines += ["", "## Cost and exposure diagnostics", ""]
    for mode, diag in result["portfolio"].items():
        d = diag["diagnostics"]
        lines.append(
            f"- {mode}: turnover {d['total_turnover_fraction_initial_portfolio']:.3f}x; "
            f"transaction costs {d['transaction_cost_fraction_initial_portfolio']:.3%}; "
            f"realized funding {d['realized_funding_fraction_initial_portfolio']:.3%}; "
            f"depleted sleeves {d['depleted_sleeves']}."
        )
    lines += ["", "## Cost sensitivity", "", "| Slippage (bp/side) | HODL | Trend L/S | Trend L/F |", "|---:|---:|---:|---:|"]
    for bps, rows in result["cost_sensitivity_slippage_bps_per_side"].items():
        lines.append(
            f"| {bps} | {rows['hodl']['total_return']:.2%} | "
            f"{rows['trend_ls']['total_return']:.2%} | {rows['trend_lf']['total_return']:.2%} |"
        )
    lines += ["", "## Limitations", ""]
    lines.extend(f"- {item}" for item in result["limitations"])
    lines += [
        "",
        "Source acceptance and historical-universe acceptance remain NOT_ESTABLISHED. "
        "This result cannot be generalized to a complete historical MEXC universe.",
        "",
    ]
    return "\n".join(lines)

def current_status() -> dict[str, Any]:
    if ATTEMPT.is_file():
        attempt = json.loads(ATTEMPT.read_text(encoding="utf-8"))
        if attempt.get("state") != "COMPLETED":
            return {
                "status": "OOS_ATTEMPT_INTERRUPTED_REQUIRES_REVIEW",
                "attempt": attempt,
                "paper_simulation": "PROHIBITED",
            }
        saved = json.loads((EXPERIMENT / "OOS_STATUS.json").read_text(encoding="utf-8")) if (EXPERIMENT / "OOS_STATUS.json").is_file() else {}
        if saved.get("status") != "OOS_COMPLETED_ONCE":
            return {
                "status": "OOS_ATTEMPT_COMPLETED_STATUS_REPAIR_REQUIRED",
                "attempt": attempt,
                "paper_simulation": "PROHIBITED",
            }
        return saved
    if (EXPERIMENT / "OOS_STATUS.json").is_file():
        return json.loads((EXPERIMENT / "OOS_STATUS.json").read_text(encoding="utf-8"))
    return {
        "status": "OOS_PENDING",
        "reason": "No untouched final OOS block has been captured; the existing 2025-01-27 through 2026-12-07 results were already inspected and are exploratory.",
        "next_permitted_action": "collect only immutable raw MEXC market data under the frozen capture contract; evaluate once only after the complete block and all gates pass",
        "source_acceptance": "NOT_ESTABLISHED",
        "historical_universe_acceptance": "NOT_ESTABLISHED",
        "paper_simulation": "PROHIBITED",
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--capture-dir", type=Path, default=CAPTURE)
    parser.add_argument("--status-only", action="store_true")
    args = parser.parse_args()
    prereg = json.loads(PREREG.read_text(encoding="utf-8"))
    validate_preregistration(prereg)
    verify_frozen_harness(prereg)
    verify_frozen_baseline()
    if args.status_only or not (args.capture_dir / "capture_manifest.json").is_file():
        print(json.dumps(current_status(), sort_keys=True, indent=2))
        return 0
    capture = load_and_validate_capture(args.capture_dir)
    result = evaluate(capture)
    print(json.dumps({"status": result["status"], "sample": result["sample"],
                      "portfolio": result["portfolio"], "paired_excess_ci": result["paired_excess_ci"]},
                     sort_keys=True, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
