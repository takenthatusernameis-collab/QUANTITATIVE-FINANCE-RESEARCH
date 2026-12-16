#!/usr/bin/env python3
"""Primary pandas reconstruction of the frozen idiosyncratic-volatility portfolio test."""
from __future__ import annotations
import argparse, csv, gzip, hashlib, io, json, math, zipfile
from collections import defaultdict
from pathlib import Path
import numpy as np
import pandas as pd

EXPECTED_SHA = "eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de"
START = pd.Timestamp("2021-01-01", tz="UTC")
END = pd.Timestamp("2026-12-08", tz="UTC")
REBALANCE_START = pd.Timestamp("2025-01-01", tz="UTC")
REBALANCE_END = pd.Timestamp("2026-12-03", tz="UTC")
COST_BPS = 13
SEED = 20261216

def sha(data):
    return hashlib.sha256(data).hexdigest()

def bootstrap_mean(values, block=7, reps=5000, seed=SEED):
    x = np.asarray(values, dtype=float)
    n = len(x)
    rng = np.random.default_rng(seed)
    blocks = (n + block - 1) // block
    out = np.empty(reps)
    for i in range(reps):
        starts = rng.integers(0, n, size=blocks)
        idx = np.concatenate([(s + np.arange(block)) % n for s in starts])[:n]
        out[i] = x[idx].mean()
    return [float(v) for v in np.quantile(out, [0.025, 0.975])]

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--archive", required=True)
    ap.add_argument("--output", required=True)
    ap.add_argument("--daily-output", required=True)
    ap.add_argument("--reference", required=True)
    args = ap.parse_args()
    raw = Path(args.archive).read_bytes()
    if sha(raw) != EXPECTED_SHA:
        raise SystemExit("pinned archive SHA-256 mismatch")
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        if z.testzip() is not None:
            raise SystemExit("ZIP CRC failure")
        manifest = json.loads(z.read("manifest.json"))
        catalogue = json.loads(z.read("raw/contract_detail.json"))["data"]
        coverage = {r["symbol"]: r for r in csv.DictReader(io.StringIO(z.read("coverage.csv").decode()))}
        eligible = sorted([r for r in catalogue
            if int(r.get("futureType", 0)) == 1
            and int(r.get("positionOpenType", 0)) in (2, 3)
            and int(r.get("state", 0)) == 0
            and r.get("apiAllowed") is not False
            and str(r.get("symbol", "")).strip()], key=lambda r: r["symbol"])
        if str(manifest.get("run_id")) != "48133793141" or len(catalogue) != 1180 or len(eligible) != 1167 or len(coverage) != 1180:
            raise SystemExit("pinned catalogue/cohort mismatch")
        if not manifest.get("funding_history_all_pages_reconciled"):
            raise SystemExit("funding page reconciliation is not PASS")
        symbols = [r["symbol"] for r in eligible]
        meta = {r["symbol"]: {
            "peer_group": (str(r.get("typeLabel")), str(r.get("quoteCoin"))),
            "sleeve": (str(r.get("typeLabel")), str(r.get("quoteCoin")), str(r.get("settleCoin")))
        } for r in eligible}
        parts = []
        funding = {}
        first_ms = {}
        last_ms = {}
        candle_hashes = funding_hashes = 0
        for r in eligible:
            symbol = r["symbol"]
            cov = coverage[symbol]
            candle_bytes = z.read(cov["candle_file"])
            funding_bytes = z.read(cov["funding_file"])
            if sha(candle_bytes) != cov["candle_file_sha256"]:
                raise SystemExit(symbol + ": candle member hash mismatch")
            if sha(funding_bytes) != cov["funding_file_sha256"]:
                raise SystemExit(symbol + ": funding member hash mismatch")
            candle_hashes += 1
            funding_hashes += 1
            frame = pd.read_csv(io.BytesIO(gzip.decompress(candle_bytes)))
            if len(frame) != int(cov["candle_rows"]):
                raise SystemExit(symbol + ": candle row-count mismatch")
            if len(frame):
                frame["time"] = pd.to_numeric(frame["time"], errors="raise").astype("int64")
                for col in ("open", "high", "low", "close", "vol"):
                    frame[col] = pd.to_numeric(frame[col], errors="raise")
                bad = ((frame[["open", "high", "low", "close"]].min(axis=1) <= 0)
                    | (frame["vol"] < 0)
                    | (frame["high"] < frame[["open", "close", "low"]].max(axis=1))
                    | (frame["low"] > frame[["open", "close", "high"]].min(axis=1)))
                if bad.any() or not frame["time"].is_monotonic_increasing or frame["time"].duplicated().any():
                    raise SystemExit(symbol + ": sanitized OHLCV validation failure")
                frame["date"] = pd.to_datetime(frame["time"], unit="s", utc=True).dt.normalize()
                frame["symbol"] = symbol
                parts.append(frame[["date", "symbol", "open", "close"]])
            ff = pd.read_csv(io.BytesIO(gzip.decompress(funding_bytes)))
            if len(ff) != int(cov["funding_rows"]) or len(ff) != int(cov["funding_total_count_reported"]) or cov["funding_count_reconciliation"] != "PASS" or int(cov["funding_duplicate_rows"]) != 0:
                raise SystemExit(symbol + ": funding reconciliation mismatch")
            funding[symbol] = (ff["settle_time_ms"].to_numpy(dtype=np.int64), ff["funding_rate"].to_numpy(dtype=float))
            first_ms[symbol] = int(pd.Timestamp(cov["funding_first_settle_utc"]).timestamp() * 1000) if cov["funding_first_settle_utc"] else None
            last_ms[symbol] = int(pd.Timestamp(cov["funding_last_settle_utc"]).timestamp() * 1000) if cov["funding_last_settle_utc"] else None
        if candle_hashes != 1167 or funding_hashes != 1167:
            raise SystemExit("eligible member hash count mismatch")

    panel = pd.concat(parts, ignore_index=True)
    dates = pd.date_range(START, END, freq="D")
    open_w = panel.pivot(index="date", columns="symbol", values="open").reindex(index=dates, columns=symbols)
    close_w = panel.pivot(index="date", columns="symbol", values="close").reindex(index=dates, columns=symbols)
    returns = np.log(close_w / close_w.shift(1))
    peer = pd.DataFrame(np.nan, index=dates, columns=symbols, dtype=float)
    peer_groups = defaultdict(list)
    sleeves = defaultdict(list)
    for symbol in symbols:
        peer_groups[meta[symbol]["peer_group"]].append(symbol)
        sleeves[meta[symbol]["sleeve"]].append(symbol)
    for _, cols in peer_groups.items():
        block = returns[cols]
        sums = block.sum(axis=1, min_count=1)
        counts = block.count(axis=1)
        for symbol in cols:
            peers = counts - block[symbol].notna().astype(int)
            peer[symbol] = np.where(peers >= 9, (sums - block[symbol]) / peers, np.nan)
    residual = returns - peer
    idio = residual.rolling(60, min_periods=60).std(ddof=1)
    open_np = open_w.to_numpy(dtype=float)
    idio_np = idio.to_numpy(dtype=float)
    date_index = {d: i for i, d in enumerate(dates)}
    symbol_index = {s: i for i, s in enumerate(symbols)}
    rebalance_dates = pd.date_range(REBALANCE_START, REBALANCE_END, freq="5D")
    records = []
    for day in rebalance_dates:
        i = date_index[day]
        forward = open_np[i + 1:i + 7, :]
        if len(forward) != 6:
            continue
        valid = np.isfinite(forward).all(axis=0) & (forward > 0).all(axis=0)
        asset_return = np.zeros(len(symbols), dtype=float)
        asset_return[valid] = forward[-1, valid] / forward[0, valid] - 1.0
        entry_ms = int(dates[i + 1].timestamp() * 1000)
        exit_ms = int(dates[i + 6].timestamp() * 1000)
        for sleeve, cols in sleeves.items():
            idxs = np.array([symbol_index[s] for s in cols], dtype=int)
            vals = idio_np[i, idxs]
            ready = [(cols[j], float(vals[j])) for j in np.flatnonzero(np.isfinite(vals))]
            n = len(ready)
            if n < 20:
                continue
            ready.sort(key=lambda x: (x[1], x[0]))
            k = max(1, int(math.floor(0.20 * n)))
            longs = [s for s, _ in ready[:k]]
            shorts = [s for s, _ in ready[-k:]]
            li = np.array([symbol_index[s] for s in longs], dtype=int)
            si = np.array([symbol_index[s] for s in shorts], dtype=int)
            lv, sv = valid[li], valid[si]
            long_gross = float(asset_return[li].sum() / k)
            short_pnl = float(-asset_return[si].sum() / k)
            long_fraction, short_fraction = float(lv.sum() / k), float(sv.sum() / k)
            gross = long_gross + short_pnl
            cost = (COST_BPS / 10000.0) * 2.0 * (long_fraction + short_fraction)
            long_funding = short_funding = 0.0
            covered_slots = funding_events = 0
            if sleeve[1] == sleeve[2]:
                for chosen, valid_mask, direction in ((longs, lv, 1), (shorts, sv, -1)):
                    for symbol, is_valid in zip(chosen, valid_mask):
                        if not is_valid:
                            continue
                        f0, f1 = first_ms[symbol], last_ms[symbol]
                        if f0 is None or f1 is None or entry_ms < f0 or exit_ms > f1:
                            continue
                        ts, rates = funding[symbol]
                        lo = np.searchsorted(ts, entry_ms, side="right")
                        hi = np.searchsorted(ts, exit_ms, side="left")
                        value = float(rates[lo:hi].sum()) if hi > lo else 0.0
                        if direction == 1:
                            long_funding -= value / k
                        else:
                            short_funding += value / k
                        covered_slots += 1
                        funding_events += int(hi - lo)
            funding_partial = long_funding + short_funding
            # Same-sleeve equal-weight long-only benchmark.
            all_idx = np.array([symbol_index[s] for s, _ in ready], dtype=int)
            all_valid = valid[all_idx]
            long_only_gross = float(asset_return[all_idx].sum() / n)
            long_only_cost = (COST_BPS / 10000.0) * 2.0 * float(all_valid.sum() / n)
            long_only_net = long_only_gross - long_only_cost
            # Deterministic SHA-256 parity split; no outcome-dependent partition.
            hlong, hshort = [], []
            for symbol, _ in ready:
                parity = int(hashlib.sha256(symbol.encode()).hexdigest()[-1], 16) % 2
                (hlong if parity == 0 else hshort).append(symbol)
            hli = np.array([symbol_index[s] for s in hlong], dtype=int)
            hsi = np.array([symbol_index[s] for s in hshort], dtype=int)
            hvalid_l, hvalid_s = valid[hli], valid[hsi]
            hash_net = float(asset_return[hli].sum() / len(hli) - asset_return[hsi].sum() / len(hsi))
            hash_cost = (COST_BPS / 10000.0) * 2.0 * (float(hvalid_l.sum() / len(hli)) + float(hvalid_s.sum() / len(hsi)))
            records.append({
                "date": day.date().isoformat(), "sleeve": "|".join(sleeve), "n": n, "k": k,
                "long_gross": long_gross, "short_pnl_gross": short_pnl, "gross_spread": gross,
                "cost13": cost, "net_no_funding": gross - cost, "funding_partial": funding_partial,
                "net_observed_funding_partial": gross - cost + funding_partial,
                "long_only_net13": long_only_net, "hash_mn_net13": hash_net - hash_cost,
                "funding_coverage_fraction": covered_slots / (2 * k),
                "funding_covered_slots": covered_slots, "funding_events": funding_events,
                "turnover": 2.0 * (long_fraction + short_fraction),
                "valid_long_fraction": long_fraction, "valid_short_fraction": short_fraction
            })
    frame = pd.DataFrame(records)
    daily = frame.groupby("date").agg(
        gross=("gross_spread", "mean"), cost=("cost13", "mean"),
        net_no_funding=("net_no_funding", "mean"),
        net_observed_funding_partial=("net_observed_funding_partial", "mean"),
        funding_adjustment=("funding_partial", "mean"),
        long_only=("long_only_net13", "mean"), hash_mn=("hash_mn_net13", "mean"),
        funding_coverage=("funding_coverage_fraction", "mean")
    )
    per_sleeve = {}
    for sleeve, group in frame.groupby("sleeve"):
        per_sleeve[sleeve] = {
            "blocks": int(len(group)), "mean_names": float(group["n"].mean()),
            "mean_names_per_leg": float(group["k"].mean()),
            "mean_gross": float(group["gross_spread"].mean()),
            "mean_net_no_funding": float(group["net_no_funding"].mean()),
            "ci95_no_funding": bootstrap_mean(group["net_no_funding"].to_numpy()),
            "mean_partial_funding_adjustment": float(group["funding_partial"].mean()),
            "mean_net_observed_funding_partial": float(group["net_observed_funding_partial"].mean()),
            "mean_long_only_net": float(group["long_only_net13"].mean()),
            "mean_hash_mn_net": float(group["hash_mn_net13"].mean()),
            "mean_funding_coverage": float(group["funding_coverage_fraction"].mean()),
            "mean_turnover": float(group["turnover"].mean())
        }
    summary = {
        "source_sha256": EXPECTED_SHA, "catalogue_records": len(catalogue),
        "eligible_contracts": len(eligible), "candle_members_verified": candle_hashes,
        "funding_members_verified": funding_hashes, "candle_rows": int(len(panel)),
        "rebalance_dates": int(len(daily)), "sleeve_date_observations": int(len(frame)),
        "eligible_sleeves": int(frame["sleeve"].nunique()),
        "gross_mean_per_5d": float(daily["gross"].mean()),
        "cost_mean_per_5d": float(daily["cost"].mean()),
        "net_no_funding_mean_per_5d": float(daily["net_no_funding"].mean()),
        "net_no_funding_ci95": bootstrap_mean(daily["net_no_funding"].to_numpy()),
        "partial_funding_adjustment_mean_per_5d": float(daily["funding_adjustment"].mean()),
        "net_observed_funding_partial_mean_per_5d": float(daily["net_observed_funding_partial"].mean()),
        "long_only_benchmark_mean_per_5d": float(daily["long_only"].mean()),
        "hash_market_neutral_benchmark_mean_per_5d": float(daily["hash_mn"].mean()),
        "mean_funding_coverage_fraction": float(daily["funding_coverage"].mean()),
        "per_sleeve": per_sleeve
    }
    reference = json.loads(Path(args.reference).read_text(encoding="utf-8"))
    expected = reference["composite"]
    checks = {
        "net_no_funding_mean_per_5d": summary["net_no_funding_mean_per_5d"],
        "gross_mean_per_5d": summary["gross_mean_per_5d"],
        "cost_mean_per_5d": summary["cost_mean_per_5d"],
        "partial_funding_adjustment_mean_per_5d": summary["partial_funding_adjustment_mean_per_5d"]
    }
    for key, value in checks.items():
        if abs(value - expected[{"cost_mean_per_5d": "mean_cost_per_5d", "partial_funding_adjustment_mean_per_5d": "observed_partial_funding_adjustment_mean_per_5d"}.get(key, key)]) > 1e-10:
            raise SystemExit(f"reference mismatch for {key}: {value} != {expected[key]}")
    Path(args.output).write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n")
    frame.to_csv(args.daily_output, index=False, float_format="%.12g")
    print(json.dumps(summary, indent=2, sort_keys=True))

if __name__ == "__main__":
    main()
