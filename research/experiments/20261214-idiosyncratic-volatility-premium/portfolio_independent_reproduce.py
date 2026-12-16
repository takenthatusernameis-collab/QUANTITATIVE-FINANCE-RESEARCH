#!/usr/bin/env python3
"""Independent stdlib/NumPy reproduction of the frozen portfolio test."""
from __future__ import annotations
import argparse, csv, gzip, hashlib, io, json, math, zipfile
from datetime import datetime, timezone
from collections import defaultdict
from pathlib import Path
import numpy as np

EXPECTED_SHA = "eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de"
START_TS = 1609459200
END_TS = 1796688000
REBALANCE_START_TS = 1735689600
REBALANCE_END_TS = 1796256000
COST_BPS = 13
SEED = 20261216

def digest(data):
    return hashlib.sha256(data).hexdigest()

def bootstrap_mean(values, block=7, reps=5000, seed=SEED):
    x = np.asarray(values, dtype=float)
    n = len(x)
    rng = np.random.default_rng(seed)
    blocks = (n + block - 1) // block
    samples = np.empty(reps)
    for r in range(reps):
        starts = rng.integers(0, n, size=blocks)
        chosen = []
        for start in starts:
            chosen.extend((int(start) + j) % n for j in range(block))
        samples[r] = np.mean(x[np.asarray(chosen[:n], dtype=int)])
    return [float(v) for v in np.quantile(samples, [0.025, 0.975])]

def compute_peer_residuals(returns, peer_groups, minimum_peers=9):
    """Compute leave-one-out peer residuals only where the asset return exists.

    A missing own return must remain missing; a peer mean alone is not an
    asset-specific residual and must never make a signal window eligible.
    """
    residual = np.full_like(returns, np.nan, dtype=float)
    for indices in peer_groups.values():
        idx = np.asarray(indices, dtype=int)
        block = returns[:, idx]
        valid = np.isfinite(block)
        counts = valid.sum(axis=1)
        sums = np.where(valid, block, 0.0).sum(axis=1)
        for col, j in enumerate(idx):
            own_ok = valid[:, col]
            peer_n = counts - own_ok.astype(int)
            good = own_ok & (peer_n >= minimum_peers)
            residual[good, j] = (
                block[good, col]
                - (sums[good] - block[good, col]) / peer_n[good]
            )
    return residual

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--archive", required=True)
    ap.add_argument("--output", required=True)
    ap.add_argument("--daily-output", required=True)
    args = ap.parse_args()
    archive_bytes = Path(args.archive).read_bytes()
    if digest(archive_bytes) != EXPECTED_SHA:
        raise SystemExit("pinned archive SHA mismatch")
    with zipfile.ZipFile(io.BytesIO(archive_bytes)) as z:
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
            raise SystemExit("pinned cohort mismatch")
        symbols = [r["symbol"] for r in eligible]
        sym_index = {s: i for i, s in enumerate(symbols)}
        meta = {r["symbol"]: (str(r.get("typeLabel")), str(r.get("quoteCoin")), str(r.get("settleCoin"))) for r in eligible}
        peer_groups, sleeves = defaultdict(list), defaultdict(list)
        for s in symbols:
            peer_groups[meta[s][:2]].append(sym_index[s])
            sleeves[meta[s]].append(sym_index[s])
        date_count = (END_TS - START_TS) // 86400 + 1
        opens = np.full((date_count, len(symbols)), np.nan, dtype=float)
        closes = np.full((date_count, len(symbols)), np.nan, dtype=float)
        funding, first_ms, last_ms = {}, {}, {}
        candle_hashes = funding_hashes = 0
        for r in eligible:
            s = r["symbol"]; j = sym_index[s]; cov = coverage[s]
            cb = z.read(cov["candle_file"]); fb = z.read(cov["funding_file"])
            if digest(cb) != cov["candle_file_sha256"] or digest(fb) != cov["funding_file_sha256"]:
                raise SystemExit(s + ": member hash mismatch")
            candle_hashes += 1; funding_hashes += 1
            with gzip.GzipFile(fileobj=io.BytesIO(cb)) as gz:
                for row in csv.DictReader(io.TextIOWrapper(gz, encoding="utf-8")):
                    ts = int(row["time"])
                    ix = (ts - START_TS) // 86400
                    if 0 <= ix < date_count:
                        opens[ix, j] = float(row["open"])
                        closes[ix, j] = float(row["close"])
            with gzip.GzipFile(fileobj=io.BytesIO(fb)) as gz:
                fr = list(csv.DictReader(io.TextIOWrapper(gz, encoding="utf-8")))
            if len(fr) != int(cov["funding_rows"]) or len(fr) != int(cov["funding_total_count_reported"]) or cov["funding_count_reconciliation"] != "PASS" or int(cov["funding_duplicate_rows"]) != 0:
                raise SystemExit(s + ": funding count reconciliation mismatch")
            funding[s] = (np.array([int(x["settle_time_ms"]) for x in fr], dtype=np.int64),
                          np.array([float(x["funding_rate"]) for x in fr], dtype=float))
            first_ms[s] = int(datetime.fromisoformat(cov["funding_first_settle_utc"].replace("Z", "+00:00")).timestamp() * 1000) if cov["funding_first_settle_utc"] else None
            last_ms[s] = int(datetime.fromisoformat(cov["funding_last_settle_utc"].replace("Z", "+00:00")).timestamp() * 1000) if cov["funding_last_settle_utc"] else None
    if candle_hashes != 1167 or funding_hashes != 1167:
        raise SystemExit("member hash count mismatch")

    # Independent daily log returns and leave-one-out peer residuals.
    returns = np.full_like(closes, np.nan)
    valid = np.isfinite(closes[1:]) & np.isfinite(closes[:-1]) & (closes[1:] > 0) & (closes[:-1] > 0)
    returns[1:][valid] = np.log(closes[1:][valid] / closes[:-1][valid])
    residual = compute_peer_residuals(returns, peer_groups, minimum_peers=9)

    records = []
    rebalance_ts = np.arange(REBALANCE_START_TS, REBALANCE_END_TS + 1, 5 * 86400, dtype=np.int64)
    for signal_ts in rebalance_ts:
        i = (int(signal_ts) - START_TS) // 86400
        forward = opens[i + 1:i + 7, :]
        if len(forward) != 6:
            continue
        path_ok = np.isfinite(forward).all(axis=0) & (forward > 0).all(axis=0)
        asset_returns = np.zeros(len(symbols), dtype=float)
        asset_returns[path_ok] = forward[-1, path_ok] / forward[0, path_ok] - 1.0
        entry_ms = int(signal_ts + 86400) * 1000
        exit_ms = int(signal_ts + 6 * 86400) * 1000
        for sleeve, indices in sleeves.items():
            ready = []
            for j in indices:
                window = residual[i - 59:i + 1, j]
                if len(window) == 60 and np.isfinite(window).all():
                    ready.append((symbols[j], float(np.std(window, ddof=1)), j))
            n = len(ready)
            if n < 20:
                continue
            ready.sort(key=lambda x: (x[1], x[0]))
            k = max(1, int(math.floor(0.20 * n)))
            longs = ready[:k]; shorts = ready[-k:]
            li = np.array([x[2] for x in longs], dtype=int)
            si = np.array([x[2] for x in shorts], dtype=int)
            lv, sv = path_ok[li], path_ok[si]
            long_gross = float(asset_returns[li].sum() / k)
            short_pnl = float(-asset_returns[si].sum() / k)
            lf, sf = float(lv.sum() / k), float(sv.sum() / k)
            gross = long_gross + short_pnl
            cost = COST_BPS / 10000.0 * 2.0 * (lf + sf)
            fund = 0.0; covered = events = 0
            if sleeve[1] == sleeve[2]:
                for chosen, okmask, direction in ((longs, lv, 1), (shorts, sv, -1)):
                    for (symbol, _, _), ok in zip(chosen, okmask):
                        if not ok:
                            continue
                        f0, f1 = first_ms[symbol], last_ms[symbol]
                        if f0 is None or f1 is None or entry_ms < f0 or exit_ms > f1:
                            continue
                        ts, rates = funding[symbol]
                        lo = np.searchsorted(ts, entry_ms, side="right")
                        hi = np.searchsorted(ts, exit_ms, side="left")
                        rate_sum = float(rates[lo:hi].sum()) if hi > lo else 0.0
                        fund += (-direction) * rate_sum / k
                        covered += 1; events += int(hi - lo)
            all_idx = np.array([x[2] for x in ready], dtype=int)
            all_ok = path_ok[all_idx]
            long_only = float(asset_returns[all_idx].sum() / n) - COST_BPS / 10000.0 * 2.0 * float(all_ok.sum() / n)
            hlong, hshort = [], []
            for symbol, _, j in ready:
                parity = int(hashlib.sha256(symbol.encode()).hexdigest()[-1], 16) % 2
                (hlong if parity == 0 else hshort).append(j)
            hli, hsi = np.array(hlong, dtype=int), np.array(hshort, dtype=int)
            hash_net = float(asset_returns[hli].sum() / len(hli) - asset_returns[hsi].sum() / len(hsi))
            hash_cost = COST_BPS / 10000.0 * 2.0 * (float(path_ok[hli].sum() / len(hli)) + float(path_ok[hsi].sum() / len(hsi)))
            records.append({
                "date": datetime.fromtimestamp(int(signal_ts), tz=timezone.utc).date().isoformat(),
                "sleeve": "|".join(sleeve), "n": n, "k": k,
                "long_gross": long_gross, "short_pnl_gross": short_pnl, "gross_spread": gross,
                "cost13": cost, "net_no_funding": gross - cost, "funding_partial": fund,
                "net_observed_funding_partial": gross - cost + fund,
                "long_only_net13": long_only, "hash_mn_net13": hash_net - hash_cost,
                "funding_coverage_fraction": covered / (2 * k), "funding_covered_slots": covered,
                "funding_events": events, "turnover": 2.0 * (lf + sf),
                "valid_long_fraction": lf, "valid_short_fraction": sf
            })
    by_date = defaultdict(list)
    by_sleeve = defaultdict(list)
    for row in records:
        by_date[row["date"]].append(row)
        by_sleeve[row["sleeve"]].append(row)
    daily = []
    for day in sorted(by_date):
        rows = by_date[day]
        daily.append({key: float(np.mean([r[key] for r in rows])) for key in
            ("gross_spread", "cost13", "net_no_funding", "net_observed_funding_partial",
             "funding_partial", "long_only_net13", "hash_mn_net13", "funding_coverage_fraction")})
    summary = {
        "source_sha256": EXPECTED_SHA, "catalogue_records": len(catalogue),
        "eligible_contracts": len(eligible), "candle_members_verified": candle_hashes,
        "funding_members_verified": funding_hashes,
        "rebalance_dates": len(daily), "sleeve_date_observations": len(records),
        "eligible_sleeves": len(by_sleeve),
        "gross_mean_per_5d": float(np.mean([x["gross_spread"] for x in daily])),
        "cost_mean_per_5d": float(np.mean([x["cost13"] for x in daily])),
        "net_no_funding_mean_per_5d": float(np.mean([x["net_no_funding"] for x in daily])),
        "net_no_funding_ci95": bootstrap_mean([x["net_no_funding"] for x in daily]),
        "partial_funding_adjustment_mean_per_5d": float(np.mean([x["funding_partial"] for x in daily])),
        "net_observed_funding_partial_mean_per_5d": float(np.mean([x["net_observed_funding_partial"] for x in daily])),
        "long_only_benchmark_mean_per_5d": float(np.mean([x["long_only_net13"] for x in daily])),
        "hash_market_neutral_benchmark_mean_per_5d": float(np.mean([x["hash_mn_net13"] for x in daily])),
        "mean_funding_coverage_fraction": float(np.mean([x["funding_coverage_fraction"] for x in daily])),
        "per_sleeve": {s: {
            "blocks": len(rows),
            "mean_gross": float(np.mean([x["gross_spread"] for x in rows])),
            "mean_net_no_funding": float(np.mean([x["net_no_funding"] for x in rows])),
            "mean_partial_funding_adjustment": float(np.mean([x["funding_partial"] for x in rows])),
            "mean_long_only_net": float(np.mean([x["long_only_net13"] for x in rows])),
            "mean_hash_mn_net": float(np.mean([x["hash_mn_net13"] for x in rows]))
        } for s, rows in by_sleeve.items()}
    }
    Path(args.output).write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n")
    with Path(args.daily_output).open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(records[0].keys()))
        writer.writeheader(); writer.writerows(records)
    print(json.dumps(summary, indent=2, sort_keys=True))

if __name__ == "__main__":
    main()
