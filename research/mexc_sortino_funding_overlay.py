#!/usr/bin/env python3
"""Offline MEXC Sortino-ranked long/short portfolio with realized funding attribution."""
from __future__ import annotations

import argparse
import csv
import gzip
import hashlib
import io
import json
import math
import zipfile
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np

EXPECTED_ARCHIVE_SHA256 = "eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de"
DAY_SECONDS = 86_400
DAY_MS = DAY_SECONDS * 1_000
SAMPLE_START = 1_750_204_800  # 2025-06-18 UTC
SAMPLE_END = 1_796_601_600    # 2026-12-07 UTC, inclusive decision date
SPLIT = 1_782_864_000         # 2026-07-01 UTC
BOOTSTRAP_SEED = 20_261_214
BOOTSTRAP_REPLICATIONS = 5_000


def sortino_score(returns: list[float] | np.ndarray) -> float:
    """Annualized zero-target Sortino using downside RMS over all 60 returns."""
    values = np.asarray(returns, dtype=float)
    if values.shape != (60,) or not np.isfinite(values).all():
        raise ValueError("Sortino requires exactly 60 finite daily returns")
    downside = np.minimum(values, 0.0)
    denominator = float(np.sqrt(np.mean(downside * downside)))
    mean = float(np.mean(values))
    if denominator == 0.0:
        raw = math.inf if mean > 0 else -math.inf if mean < 0 else 0.0
    else:
        raw = mean / denominator
    return raw * math.sqrt(365.0)


def funding_sum_for_interval(events: list[tuple[int, float]], start_ms: int, end_ms: int) -> tuple[float, int]:
    """Sum realized funding strictly inside (start_ms, end_ms); both boundaries excluded."""
    selected = [rate for timestamp, rate in events if start_ms < timestamp < end_ms]
    return float(sum(selected)), len(selected)


def select_tails(candidates: list[dict[str, Any]], fraction: float = 0.30) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Select top normal-return Sortino longs and top inverted-return Sortino shorts."""
    if not candidates or not 0 < fraction <= 0.5:
        raise ValueError("invalid cross-section or tail fraction")
    n = max(1, int(math.floor(fraction * len(candidates))))
    longs = sorted(candidates, key=lambda x: (-x["long_score"], x["symbol"]))[:n]
    shorts = sorted(candidates, key=lambda x: (-x["short_score"], x["symbol"]))[:n]
    if {x["symbol"] for x in longs} & {x["symbol"] for x in shorts}:
        raise ValueError("long/short overlap; do not substitute candidates")
    return longs, shorts


def funding_contribution(side: str, funding_rate_sum: float) -> float:
    """Signed realized funding return per unit notional; positive rate debits longs."""
    if side == "long":
        return -float(funding_rate_sum)
    if side == "short":
        return float(funding_rate_sum)
    raise ValueError("side must be long or short")


def portfolio_turnover(current: dict[str, float], previous: dict[str, float] | None = None) -> float:
    """One-way traded notional as a fraction of NAV for a weight transition."""
    if previous is None:
        return float(sum(abs(x) for x in current.values()))
    return float(sum(abs(current.get(s, 0.0) - previous.get(s, 0.0)) for s in set(current) | set(previous)))


def _read_csv_gzip(zf: zipfile.ZipFile, member: str) -> list[dict[str, str]]:
    return list(csv.DictReader(io.StringIO(gzip.decompress(zf.read(member)).decode("utf-8"))))


def _utc_ms(value: str) -> int:
    return int(datetime.fromisoformat(value.replace("Z", "+00:00")).timestamp() * 1_000)


def _metrics(values: list[float] | np.ndarray) -> dict[str, Any]:
    a = np.asarray(values, dtype=float)
    nav = 1.0 + np.cumsum(a)
    peaks = np.maximum.accumulate(np.r_[1.0, nav])[1:]
    drawdown = nav / peaks - 1.0
    compounded_nav = np.cumprod(1.0 + a)
    compounded_peaks = np.maximum.accumulate(np.r_[1.0, compounded_nav])[1:]
    compounded_drawdown = compounded_nav / compounded_peaks - 1.0
    volatility = float(np.std(a, ddof=1)) if len(a) > 1 else float("nan")
    downside = float(np.sqrt(np.mean(np.minimum(a, 0.0) ** 2)))
    mean = float(a.mean())
    return {
        "n_days": int(len(a)),
        "additive_total_return": float(a.sum()),
        "compounded_total_return": float(compounded_nav[-1] - 1.0) if len(compounded_nav) else 0.0,
        "annualized_arithmetic_return": mean * 365.0,
        "annualized_volatility": volatility * math.sqrt(365.0) if volatility > 0 else None,
        "sharpe": mean / volatility * math.sqrt(365.0) if volatility > 0 else None,
        "sortino": mean / downside * math.sqrt(365.0) if downside > 0 else (math.inf if mean > 0 else -math.inf if mean < 0 else 0.0),
        "max_drawdown_additive_nav": float(drawdown.min()) if len(drawdown) else None,
        "max_drawdown_compounded_nav": float(compounded_drawdown.min()) if len(compounded_drawdown) else None,
        "win_rate": float(np.mean(a > 0)),
        "mean_daily_return": mean,
    }


def _block_bootstrap_ci(values: list[float] | np.ndarray) -> list[float]:
    """Circular moving-block bootstrap over seven consecutive calendar days."""
    x = np.asarray(values, dtype=float)
    n = len(x)
    rng = np.random.default_rng(BOOTSTRAP_SEED)
    blocks = math.ceil(n / 7)
    starts = rng.integers(0, n, size=(BOOTSTRAP_REPLICATIONS, blocks))
    indices = (starts[:, :, None] + np.arange(7)[None, None, :]) % n
    sample = x[indices.reshape(BOOTSTRAP_REPLICATIONS, -1)[:, :n]]
    return [float(v) for v in np.quantile(sample.mean(axis=1), [0.025, 0.5, 0.975])]


def load_source_archive(archive: Path) -> tuple[dict[str, Any], list[dict[str, Any]], dict[str, dict[str, str]], dict[str, dict[str, Any]]]:
    """Hash-check the pinned archive and every member in the exact 1,167-contract cohort."""
    digest = hashlib.sha256(archive.read_bytes()).hexdigest()
    if digest != EXPECTED_ARCHIVE_SHA256:
        raise ValueError(f"pinned archive SHA-256 mismatch: {digest}")
    with zipfile.ZipFile(archive) as zf:
        manifest = json.loads(zf.read("manifest.json"))
        catalogue = json.loads(zf.read("raw/contract_detail.json"))["data"]
        coverage_rows = list(csv.DictReader(io.StringIO(zf.read("coverage.csv").decode("utf-8"))))
        coverage = {row["symbol"]: row for row in coverage_rows}
        eligible = [
            row for row in catalogue
            if int(row.get("futureType") or 0) == 1
            and int(row.get("positionOpenType") or 0) in (2, 3)
            and int(row.get("state") or 0) == 0
            and row.get("apiAllowed") is not False
            and bool(str(row.get("symbol") or "").strip())
        ]
        if len(eligible) != 1_167 or len(coverage) != len(catalogue):
            raise ValueError("catalogue/coverage universe count mismatch")
        source_data: dict[str, Any] = {}
        verified = 0
        for instrument in eligible:
            symbol = instrument["symbol"]
            row = coverage[symbol]
            if row["candle_source_status"] != "COMPLETED" or row["funding_source_status"] != "COMPLETED":
                raise ValueError(f"source status incomplete for {symbol}")
            if row["funding_count_reconciliation"] != "PASS" or int(row["funding_duplicate_rows"] or 0) != 0:
                raise ValueError(f"funding pagination/count reconciliation failed for {symbol}")
            for kind, sha_key in (("candles", "candle_file_sha256"), ("funding", "funding_file_sha256")):
                member = f"{kind}/{symbol}.csv.gz"
                if hashlib.sha256(zf.read(member)).hexdigest() != row[sha_key]:
                    raise ValueError(f"{kind} member hash mismatch for {symbol}")
            verified += 1
            if instrument.get("settleCoin") != "USDT":
                continue
            candle_rows = _read_csv_gzip(zf, f"candles/{symbol}.csv.gz")
            funding_rows = _read_csv_gzip(zf, f"funding/{symbol}.csv.gz")
            if len(candle_rows) != int(row["candle_rows"]):
                raise ValueError(f"candle row count mismatch for {symbol}")
            if len(funding_rows) != int(row["funding_rows"]) or len(funding_rows) != int(row["funding_total_count_reported"]):
                raise ValueError(f"funding row count mismatch for {symbol}")
            timestamps = [int(x["time"]) for x in candle_rows]
            if any(b <= a for a, b in zip(timestamps, timestamps[1:])):
                raise ValueError(f"candle timestamps not strictly increasing for {symbol}")
            funding = [(int(x["settle_time_ms"]), float(x["funding_rate"])) for x in funding_rows]
            if any(b[0] <= a[0] for a, b in zip(funding, funding[1:])):
                raise ValueError(f"funding timestamps not strictly increasing for {symbol}")
            first = _utc_ms(row["funding_first_settle_utc"]) if row["funding_first_settle_utc"] else 0
            last = _utc_ms(row["funding_last_settle_utc"]) if row["funding_last_settle_utc"] else 0
            source_data[symbol] = {
                "instrument": instrument,
                "coverage": row,
                "candles": {int(x["time"]): float(x["close"]) for x in candle_rows},
                "candle_times": np.asarray(timestamps, dtype=np.int64),
                "closes": np.asarray([float(x["close"]) for x in candle_rows], dtype=float),
                "funding": funding,
                "funding_times": np.asarray([x[0] for x in funding], dtype=np.int64),
                "funding_rates": np.asarray([x[1] for x in funding], dtype=float),
                "funding_first_ms": first,
                "funding_last_ms": last,
            }
        if verified != 1_167 or len(source_data) != 1_095:
            raise ValueError(f"verified cohort mismatch: {verified} / {len(source_data)}")
        return manifest, eligible, coverage, source_data


def _funding_sum(data: dict[str, Any], start_ms: int, end_ms: int) -> tuple[float, int]:
    times = data["funding_times"]
    rates = data["funding_rates"]
    left = int(np.searchsorted(times, start_ms, side="right"))
    right = int(np.searchsorted(times, end_ms, side="left"))
    return float(rates[left:right].sum()), right - left


def run_analysis(archive: Path, output_dir: Path) -> dict[str, Any]:
    manifest, eligible, coverage, source_data = load_source_archive(archive)
    by_date: dict[int, list[dict[str, Any]]] = defaultdict(list)
    ready_symbols: set[str] = set()
    type_counts = Counter(str(x["instrument"].get("typeLabel")) for x in source_data.values())
    for symbol, data in source_data.items():
        times = data["candle_times"]
        closes = data["closes"]
        if len(times) < 62:
            continue
        consecutive = np.diff(times) == DAY_SECONDS
        returns = closes[1:] / closes[:-1] - 1.0
        for end_idx in range(59, len(returns)):
            if not consecutive[end_idx - 59:end_idx + 1].all():
                continue
            candle_idx = end_idx + 1
            decision_time = int(times[candle_idx] + DAY_SECONDS)
            if not SAMPLE_START <= decision_time <= SAMPLE_END:
                continue
            window = returns[end_idx - 59:end_idx + 1]
            long_score = sortino_score(window)
            short_score = sortino_score(-window)
            next_idx = candle_idx + 1
            forward_return = None
            if next_idx < len(times) and int(times[next_idx]) == decision_time:
                forward_return = float(closes[next_idx] / closes[candle_idx] - 1.0)
            funding_covered = data["funding_first_ms"] <= decision_time * 1_000 and data["funding_last_ms"] >= (decision_time + DAY_SECONDS) * 1_000
            funding_sum, event_count = (None, 0)
            if funding_covered:
                funding_sum, event_count = _funding_sum(data, decision_time * 1_000, (decision_time + DAY_SECONDS) * 1_000)
            by_date[decision_time].append({
                "symbol": symbol, "long_score": long_score, "short_score": short_score,
                "forward_return": forward_return, "funding_covered": funding_covered,
                "funding_sum": funding_sum, "funding_events": event_count,
            })
            ready_symbols.add(symbol)

    daily_active: list[dict[str, Any]] = []
    memberships: list[dict[str, Any]] = []
    dropped = Counter()
    signal_counts: list[int] = []
    for decision_time in sorted(by_date):
        candidates = by_date[decision_time]
        signal_counts.append(len(candidates))
        if len(candidates) < 100:
            dropped["cross_section_below_100"] += 1
            continue
        try:
            longs, shorts = select_tails(candidates)
        except ValueError:
            dropped["long_short_overlap"] += 1
            continue
        selected = longs + shorts
        if any(x["forward_return"] is None for x in selected):
            dropped["selected_forward_candle_missing"] += 1
            continue
        if any(not x["funding_covered"] for x in selected):
            dropped["selected_funding_coverage_not_bracketed"] += 1
            continue
        n = len(longs)
        long_price = float(np.mean([x["forward_return"] for x in longs]))
        short_price = float(np.mean([-x["forward_return"] for x in shorts]))
        long_funding = float(np.mean([funding_contribution("long", x["funding_sum"]) for x in longs]))
        short_funding = float(np.mean([funding_contribution("short", x["funding_sum"]) for x in shorts]))
        weights = {x["symbol"]: 1.0 / n for x in longs}
        weights.update({x["symbol"]: -1.0 / n for x in shorts})
        daily_active.append({
            "timestamp": decision_time,
            "date": datetime.fromtimestamp(decision_time, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "n_signal_ready": len(candidates), "n_per_leg": n,
            "long_price": long_price, "short_price": short_price,
            "price_spread": long_price + short_price,
            "long_funding": long_funding, "short_funding": short_funding,
            "funding_contribution": long_funding + short_funding,
            "combined_gross": long_price + short_price + long_funding + short_funding,
            "funding_events": sum(x["funding_events"] for x in selected),
            "weights": weights,
        })
        for side, picks in (("long", longs), ("short", shorts)):
            for item in picks:
                memberships.append({"date": daily_active[-1]["date"], "side": side, "symbol": item["symbol"], "weight": (1.0 / n if side == "long" else -1.0 / n)})

    if not daily_active:
        raise ValueError("no evaluable dates")

    # Include entry, every rebalance, close-before-gap, re-entry and terminal close turnover.
    fee_rate = 0.0008
    previous_weights: dict[str, float] = {}
    previous_time: int | None = None
    for index, row in enumerate(daily_active):
        weights = row.pop("weights")
        consecutive = previous_time is not None and row["timestamp"] - previous_time == DAY_SECONDS
        if previous_weights and not consecutive:
            daily_active[index - 1]["turnover"] += portfolio_turnover({}, previous_weights)
            turnover = portfolio_turnover(weights)
        elif previous_weights:
            turnover = portfolio_turnover(weights, previous_weights)
        else:
            turnover = portfolio_turnover(weights)
        row["turnover"] = float(turnover)
        previous_weights = weights
        previous_time = row["timestamp"]
    daily_active[-1]["turnover"] += portfolio_turnover({}, previous_weights)

    active_by_time = {x["timestamp"]: x for x in daily_active}
    calendar_times = list(range(SAMPLE_START, SAMPLE_END + 1, DAY_SECONDS))
    daily: list[dict[str, Any]] = []
    for timestamp in calendar_times:
        active = active_by_time.get(timestamp)
        row: dict[str, Any] = {
            "date": datetime.fromtimestamp(timestamp, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "active": active is not None,
            "n_signal_ready": active["n_signal_ready"] if active else 0,
            "n_per_leg": active["n_per_leg"] if active else 0,
            "long_price": active["long_price"] if active else 0.0,
            "short_price": active["short_price"] if active else 0.0,
            "price_spread": active["price_spread"] if active else 0.0,
            "long_funding": active["long_funding"] if active else 0.0,
            "short_funding": active["short_funding"] if active else 0.0,
            "funding_contribution": active["funding_contribution"] if active else 0.0,
            "combined_gross": active["combined_gross"] if active else 0.0,
            "funding_events": active["funding_events"] if active else 0,
            "turnover": active["turnover"] if active else 0.0,
        }
        for slip_bp in (0, 2.5, 5, 10):
            cost = row["turnover"] * (fee_rate + slip_bp / 10_000)
            row[f"net_{slip_bp:g}bp_slippage"] = row["combined_gross"] - cost
            row[f"price_only_net_{slip_bp:g}bp_slippage"] = row["price_spread"] - cost
        daily.append(row)

    def segment(rows: list[dict[str, Any]]) -> dict[str, Any]:
        funding = np.asarray([x["funding_contribution"] for x in rows], dtype=float)
        long_funding = np.asarray([x["long_funding"] for x in rows], dtype=float)
        short_funding = np.asarray([x["short_funding"] for x in rows], dtype=float)
        price = np.asarray([x["price_spread"] for x in rows], dtype=float)
        combined = np.asarray([x["combined_gross"] for x in rows], dtype=float)
        active = [x for x in rows if x["active"]]
        return {
            "calendar_dates": len(rows), "active_dates": len(active),
            "first_date": rows[0]["date"], "last_date": rows[-1]["date"],
            "funding_mean_per_calendar_day": float(funding.mean()),
            "funding_mean_per_active_day": float(np.mean([x["funding_contribution"] for x in active])),
            "funding_total_additive": float(funding.sum()),
            "funding_positive_calendar_day_share": float(np.mean(funding > 0)),
            "funding_positive_active_day_share": float(np.mean([x["funding_contribution"] > 0 for x in active])),
            "funding_ci_95_block7": _block_bootstrap_ci(funding),
            "long_funding_total_additive": float(long_funding.sum()),
            "short_funding_total_additive": float(short_funding.sum()),
            "price_spread": _metrics(price), "combined_gross": _metrics(combined),
            "combined_net_8bp_fee_5bp_slippage": _metrics([x["net_5bp_slippage"] for x in rows]),
            "price_only_net_8bp_fee_5bp_slippage": _metrics([x["price_only_net_5bp_slippage"] for x in rows]),
            "cost_sensitivity": {str(bp): _metrics([x[f"net_{bp:g}bp_slippage"] for x in rows]) for bp in (0, 2.5, 5, 10)},
        }

    development = [x for x in daily if int(datetime.fromisoformat(x["date"].replace("Z", "+00:00")).timestamp()) < SPLIT]
    validation = [x for x in daily if int(datetime.fromisoformat(x["date"].replace("Z", "+00:00")).timestamp()) >= SPLIT]
    summary = {
        "archive_sha256": EXPECTED_ARCHIVE_SHA256,
        "source": {
            "run_id": manifest["run_id"], "catalogue_perpetuals": int(manifest["perpetual_catalogue_count"]),
            "active_cross_margin_perpetuals": len(eligible), "verified_candle_funding_member_pairs": len(eligible),
            "all_cohort_candle_rows": int(manifest["candle_rows_total"]), "all_cohort_funding_rows": int(manifest["funding_rows_total"]),
            "funding_all_pages_reconciled": manifest["funding_history_all_pages_reconciled"],
            "zero_candle_symbols": int(manifest["coverage_summary"].get("candle_symbols_without_rows", 0)),
            "quarantined_ohlcv_rows": int(manifest["candle_rows_quarantined_total"]),
            "quarantined_symbols": int(manifest["candle_symbols_with_row_quarantine"]),
            "source_acceptance": manifest["source_acceptance"], "historical_universe_acceptance": manifest["historical_universe_acceptance"],
        },
        "portfolio_universe": {
            "usdt_settled_contracts": len(source_data), "non_usdt_settlements_preserved_but_not_mixed": len(eligible) - len(source_data),
            "usdt_candle_rows": sum(len(x["candle_times"]) for x in source_data.values()),
            "usdt_funding_rows": sum(len(x["funding_times"]) for x in source_data.values()),
            "type_label_counts": dict(type_counts), "symbols_with_any_signal_date": len(ready_symbols),
        },
        "readiness": {
            "signal_ready_dates": len(by_date), "signal_ready_min": int(min(signal_counts)),
            "signal_ready_median": float(np.median(signal_counts)), "signal_ready_max": int(max(signal_counts)),
            "evaluable_dates": len(daily_active), "dropped_reason_counts": dict(dropped),
            "flat_dates": len(daily) - len(daily_active),
        },
        "sample": {
            "calendar_dates": len(daily), "active_dates": len(daily_active),
            "first_date": daily[0]["date"], "last_date": daily[-1]["date"],
            "development": segment(development), "exploratory_validation": segment(validation),
        },
        "turnover": {
            "total_traded_notional_multiple_of_nav": float(sum(x["turnover"] for x in daily)),
            "mean_calendar_daily_turnover": float(np.mean([x["turnover"] for x in daily])),
            "mean_active_daily_turnover": float(np.mean([x["turnover"] for x in daily if x["active"]])),
        },
        "funding_events": {"selected_position_settlement_events": int(sum(x["funding_events"] for x in daily_active))},
        "limitations": [
            "Current-active survivor cohort; historical listing/delisting universe is not established.",
            "Funding settleTime is an event timestamp, not publication/availability time; funding is used only as realized P&L.",
            "Funding cash flows use entry-notional proxy; no intraday mark/index history is present.",
            "No historical spread/depth/market-impact/fill data; fee/slippage are explicit assumptions.",
            "Primary portfolio uses USDT settlement for common numeraire; all 1,167 source contracts remain preserved.",
            "Exploratory validation is not pristine OOS because the source panel has prior repository exposure.",
        ],
    }

    output_dir.mkdir(parents=True, exist_ok=True)
    daily_fields = list(daily[0])
    with (output_dir / "daily.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=daily_fields)
        writer.writeheader(); writer.writerows(daily)
    with (output_dir / "membership.csv").open("w", newline="", encoding="utf-8") as handle:
        fields = ["date", "side", "symbol", "weight"]
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader(); writer.writerows(memberships)
    summary["outputs"] = {
        "daily_csv_sha256": hashlib.sha256((output_dir / "daily.csv").read_bytes()).hexdigest(),
        "membership_csv_sha256": hashlib.sha256((output_dir / "membership.csv").read_bytes()).hexdigest(),
    }
    (output_dir / "summary.json").write_text(json.dumps(summary, indent=2, sort_keys=True, allow_nan=False) + "\n", encoding="utf-8")
    return summary


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--archive", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(run_analysis(args.archive, args.output_dir), indent=2, sort_keys=True, allow_nan=False))


if __name__ == "__main__":
    main()
