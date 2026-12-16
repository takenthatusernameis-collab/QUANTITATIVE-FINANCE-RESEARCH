#!/usr/bin/env python3
"""Rebuild durable event/coverage ledgers from the pinned offline MEXC archive."""
from __future__ import annotations
import argparse, csv, gzip, hashlib, io, json, math, zipfile
from pathlib import Path
from datetime import datetime, timezone
import numpy as np

EXPECTED_SHA = "eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de"
RUN_ID = "48133793141"
START_TS = 1609459200  # 2021-01-01 UTC
END_TS = 1796688000    # 2026-12-08 UTC
SIGNAL_END_TS = 1796256000  # 2026-12-03 UTC
HORIZONS = (1, 2, 3, 5, 7, 14, 30)
COHORT = lambda r: (
    int(r.get("futureType", 0)) == 1
    and int(r.get("positionOpenType", 0)) in (2, 3)
    and int(r.get("state", 0)) == 0
    and r.get("apiAllowed") is not False
    and bool(str(r.get("symbol", "")).strip())
)

def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()

def fmt(value):
    if value is None:
        return ""
    if isinstance(value, (float, np.floating)):
        return format(float(value), ".12g") if math.isfinite(float(value)) else ""
    return value

def holm_adjust(p_values):
    order = sorted(range(len(p_values)), key=lambda i: p_values[i])
    adjusted = [0.0] * len(p_values)
    running = 0.0
    for rank, index in enumerate(order):
        running = max(running, min(1.0, (len(p_values) - rank) * p_values[index]))
        adjusted[index] = running
    return adjusted

def block_inference(values, block=30, reps=5000, seed=20261216):
    x = np.asarray([float(v) if v is not None else np.nan for v in values], dtype=float)
    valid = x[np.isfinite(x)]
    if not len(valid):
        return {"n": 0, "mean": None, "ci95": [None, None], "p_two_sided": None}
    rng = np.random.default_rng(seed)
    n = len(x)
    n_blocks = int(math.ceil(n / block))
    samples = np.empty(reps)
    offsets = np.arange(block)
    for r in range(reps):
        starts = rng.integers(0, n, size=n_blocks)
        idx = np.concatenate([(s + offsets) % n for s in starts])[:n]
        samples[r] = float(np.nanmean(x[idx]))
    p = 2.0 * min(float(np.mean(samples <= 0)), float(np.mean(samples >= 0)))
    return {"n": int(len(valid)), "mean": float(valid.mean()),
            "ci95": [float(v) for v in np.quantile(samples, [0.025, 0.975])],
            "p_two_sided": min(1.0, p)}

def write_csv(path: Path, fields, rows):
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, extrasaction="ignore", lineterminator="\n")
        writer.writeheader()
        for row in rows:
            writer.writerow({k: fmt(v) for k, v in row.items()})

def parse_gzip_csv(data: bytes):
    with gzip.GzipFile(fileobj=io.BytesIO(data)) as handle:
        return list(csv.DictReader(io.TextIOWrapper(handle, encoding="utf-8")))

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--archive", required=True)
    ap.add_argument("--output-dir", required=True)
    ap.add_argument("--reference", required=True)
    args = ap.parse_args()
    archive = Path(args.archive).read_bytes()
    if sha(archive) != EXPECTED_SHA:
        raise SystemExit("pinned archive SHA-256 mismatch")
    out = Path(args.output_dir)
    out.mkdir(parents=True, exist_ok=True)

    with zipfile.ZipFile(io.BytesIO(archive)) as z:
        if z.testzip() is not None:
            raise SystemExit("pinned archive ZIP CRC failure")
        manifest = json.loads(z.read("manifest.json"))
        catalogue = json.loads(z.read("raw/contract_detail.json"))["data"]
        coverage_rows = list(csv.DictReader(io.StringIO(z.read("coverage.csv").decode("utf-8"))))
        coverage = {r["symbol"]: r for r in coverage_rows}
        if str(manifest.get("run_id")) != RUN_ID or len(catalogue) != 1180 or len(coverage_rows) != 1180:
            raise SystemExit("pinned run/catalogue/coverage mismatch")
        if not manifest.get("funding_history_all_pages_reconciled"):
            raise SystemExit("archive funding pagination reconciliation is not PASS")
        eligible = sorted((r for r in catalogue if COHORT(r)), key=lambda r: r["symbol"])
        if len(eligible) != 1167:
            raise SystemExit(f"active cross-margin cohort mismatch: {len(eligible)}")

        quarantine_counts = {}
        quarantine_members = [n for n in z.namelist() if n.startswith("quarantine/") and n.endswith(".jsonl")]
        for name in quarantine_members:
            symbol = Path(name).name.split(".daily_kline.")[0]
            raw_lines = [line for line in z.read(name).splitlines() if line.strip()]
            quarantine_counts[symbol] = len(raw_lines)

        coverage_ledger = []
        verified_candles = verified_funding = all_candle_rows = all_funding_rows = cohort_candle_rows = cohort_funding_rows = 0
        arrays = {}
        n_dates = (END_TS - START_TS) // 86400 + 1
        symbols = [r["symbol"] for r in eligible]
        for meta in sorted(catalogue, key=lambda r: str(r.get("symbol", ""))):
            symbol = str(meta.get("symbol", ""))
            cov = coverage.get(symbol)
            if cov is None:
                raise SystemExit(f"{symbol}: missing coverage row")
            cb = z.read(cov["candle_file"])
            fb = z.read(cov["funding_file"])
            candle_hash = sha(cb)
            funding_hash = sha(fb)
            candle_ok = candle_hash == cov["candle_file_sha256"]
            funding_ok = funding_hash == cov["funding_file_sha256"]
            if not candle_ok or not funding_ok:
                raise SystemExit(f"{symbol}: member hash mismatch")
            verified_candles += 1
            verified_funding += 1
            candle_rows = parse_gzip_csv(cb)
            funding_rows = parse_gzip_csv(fb)
            if len(candle_rows) != int(cov["candle_rows"]):
                raise SystemExit(f"{symbol}: candle row-count mismatch")
            if len(funding_rows) != int(cov["funding_rows"]) or len(funding_rows) != int(cov["funding_total_count_reported"]):
                raise SystemExit(f"{symbol}: funding row-count mismatch")
            if cov["funding_count_reconciliation"] != "PASS" or int(cov["funding_duplicate_rows"]) != 0:
                raise SystemExit(f"{symbol}: funding reconciliation mismatch")
            all_candle_rows += len(candle_rows)
            all_funding_rows += len(funding_rows)
            is_eligible = COHORT(meta)
            if is_eligible:
                cohort_candle_rows += len(candle_rows)
                cohort_funding_rows += len(funding_rows)
                o = np.full(n_dates, np.nan, dtype=float)
                h = np.full(n_dates, np.nan, dtype=float)
                l = np.full(n_dates, np.nan, dtype=float)
                c = np.full(n_dates, np.nan, dtype=float)
                previous = None
                for row in candle_rows:
                    ts = int(row["time"])
                    if ts % 86400 != 0:
                        raise SystemExit(f"{symbol}: non-UTC-daily timestamp {ts}")
                    if previous is not None and ts <= previous:
                        raise SystemExit(f"{symbol}: timestamps not strictly increasing")
                    previous = ts
                    values = [float(row[k]) for k in ("open", "high", "low", "close", "vol")]
                    op, hi, lo, cl, vol = values
                    if min(op, hi, lo, cl) <= 0 or vol < 0 or hi < max(op, cl, lo) or lo > min(op, cl, hi):
                        raise SystemExit(f"{symbol}: invalid sanitized OHLCV row at {ts}")
                    ix = (ts - START_TS) // 86400
                    if 0 <= ix < n_dates:
                        o[ix], h[ix], l[ix], c[ix] = op, hi, lo, cl
                arrays[symbol] = (o, h, l, c)
            if not candle_rows:
                status = "ZERO_CANDLE_ROWS"
            elif not is_eligible:
                status = "OUTSIDE_RANKING_COHORT"
            else:
                status = "RANKING_COHORT_MEMBER"
            if bool(meta.get("apiAllowed") is False):
                exclusion = "API_NOT_ALLOWED"
            elif not is_eligible:
                exclusion = "NOT_CROSS_MARGIN"
            else:
                exclusion = ""
            coverage_ledger.append({
                "symbol": symbol, "futureType": meta.get("futureType"),
                "positionOpenType": meta.get("positionOpenType"), "state": meta.get("state"),
                "apiAllowed": meta.get("apiAllowed"), "typeLabel": meta.get("typeLabel"),
                "quoteCoin": meta.get("quoteCoin"), "settleCoin": meta.get("settleCoin"),
                "eligible_active_cross_margin": int(is_eligible), "exclusion_reason": exclusion,
                "status": status, "candle_file": cov["candle_file"],
                "candle_rows": len(candle_rows), "candle_sha256_expected": cov["candle_file_sha256"],
                "candle_sha256_actual": candle_hash, "candle_hash_status": "PASS",
                "funding_file": cov["funding_file"], "funding_rows": len(funding_rows),
                "funding_sha256_expected": cov["funding_file_sha256"],
                "funding_sha256_actual": funding_hash, "funding_hash_status": "PASS",
                "funding_count_reconciliation": cov["funding_count_reconciliation"],
                "funding_duplicate_rows": cov["funding_duplicate_rows"],
                "funding_first_settle_utc": cov.get("funding_first_settle_utc", ""),
                "funding_last_settle_utc": cov.get("funding_last_settle_utc", ""),
                "quarantined_ohlcv_rows": quarantine_counts.get(symbol, 0)
            })
        if (verified_candles, verified_funding, all_candle_rows, all_funding_rows, cohort_candle_rows, cohort_funding_rows) != (1180, 1180, 620033, 1812557, 619271, 1808234):
            raise SystemExit("source-wide member/row-count reconciliation mismatch")
        if sum(quarantine_counts.values()) != 6:
            raise SystemExit(f"quarantine row count mismatch: {sum(quarantine_counts.values())}")
        if sorted(s for s, a in arrays.items() if not np.isfinite(a[0]).any()) != ["BSTOCK_USDT", "MODSTOCK_USDT"]:
            raise SystemExit("zero-candle symbol reconciliation mismatch")

    # Daily close-to-close signal returns; matrix positions are exact UTC dates.
    open_w = np.column_stack([arrays[s][0] for s in symbols])
    high_w = np.column_stack([arrays[s][1] for s in symbols])
    low_w = np.column_stack([arrays[s][2] for s in symbols])
    close_w = np.column_stack([arrays[s][3] for s in symbols])
    signal_returns = np.full_like(close_w, np.nan)
    valid = (np.isfinite(close_w[1:]) & np.isfinite(close_w[:-1])
             & (close_w[1:] > 0) & (close_w[:-1] > 0))
    signal_returns[1:] = np.where(valid, close_w[1:] / close_w[:-1] - 1.0, np.nan)
    symbol_index = {s: i for i, s in enumerate(symbols)}
    observed = [np.flatnonzero(np.isfinite(open_w[:, j]) & np.isfinite(close_w[:, j])) for j in range(len(symbols))]
    dates = np.arange(START_TS, END_TS + 1, 86400, dtype=np.int64)
    signal_end_index = (SIGNAL_END_TS - START_TS) // 86400
    event_rows = []
    horizon_stats = {str(h): {"winner": [], "loser": [], "spread": [], "universe": [], "top_decile": [], "bottom_decile": [], "middle_40_60": []} for h in HORIZONS}
    winner_symbols, loser_symbols, breadths, gaps = [], [], [], []
    meta_by_symbol = {r["symbol"]: r for r in eligible}

    def outcome(j, signal_i, horizon):
        obs = observed[j]
        p = int(np.searchsorted(obs, signal_i, side="right"))
        entry_pos, exit_pos = p, p + horizon
        if entry_pos >= len(obs) or exit_pos >= len(obs):
            return None
        entry_i, exit_i = int(obs[entry_pos]), int(obs[exit_pos])
        entry, exit_price = float(open_w[entry_i, j]), float(open_w[exit_i, j])
        if not (math.isfinite(entry) and math.isfinite(exit_price) and entry > 0 and exit_price > 0):
            return None
        hi = high_w[entry_i:exit_i + 1, j]
        lo = low_w[entry_i:exit_i + 1, j]
        max_hi, min_lo = float(np.nanmax(hi)), float(np.nanmin(lo))
        return {
            "return": exit_price / entry - 1.0,
            "entry_ts": int(dates[entry_i]), "exit_ts": int(dates[exit_i]),
            "elapsed_hours": (int(dates[exit_i]) - int(dates[entry_i])) / 3600.0,
            "mfe_long": max_hi / entry - 1.0, "mae_long": min_lo / entry - 1.0,
            "mfe_short": entry / min_lo - 1.0, "mae_short": entry / max_hi - 1.0,
        }

    def c2c(j, signal_i, horizon):
        obs = observed[j]
        p = int(np.searchsorted(obs, signal_i, side="right"))
        exit_pos = p + horizon - 1
        if p >= len(obs) or exit_pos >= len(obs):
            return None
        exit_i = int(obs[exit_pos])
        start = float(close_w[signal_i, j])
        finish = float(close_w[exit_i, j])
        if not (math.isfinite(start) and math.isfinite(finish) and start > 0 and finish > 0):
            return None
        return finish / start - 1.0

    signal_indices = [i for i in range(1, signal_end_index + 1) if np.isfinite(signal_returns[i]).any()]
    for i in signal_indices:
        valid_idx = np.flatnonzero(np.isfinite(signal_returns[i]))
        ranked = sorted(valid_idx.tolist(), key=lambda j: (float(signal_returns[i, j]), symbols[j]))
        if not ranked:
            continue
        minimum_return = float(signal_returns[i, ranked[0]])
        maximum_return = float(signal_returns[i, ranked[-1]])
        loser_i = min((j for j in valid_idx if float(signal_returns[i, j]) == minimum_return), key=lambda j: symbols[j])
        winner_i = min((j for j in valid_idx if float(signal_returns[i, j]) == maximum_return), key=lambda j: symbols[j])
        loser_symbol, winner_symbol = symbols[loser_i], symbols[winner_i]
        winner_ret, loser_ret = float(signal_returns[i, winner_i]), float(signal_returns[i, loser_i])
        breadth = len(ranked)
        winner_ties = int(np.sum(signal_returns[i, valid_idx] == winner_ret))
        loser_ties = int(np.sum(signal_returns[i, valid_idx] == loser_ret))
        winner_symbols.append(winner_symbol); loser_symbols.append(loser_symbol)
        breadths.append(breadth); gaps.append(winner_ret - loser_ret)
        row = {
            "signal_date": datetime.fromtimestamp(int(dates[i]), tz=timezone.utc).date().isoformat(),
            "signal_ts": int(dates[i]), "breadth": breadth, "winner_symbol": winner_symbol,
            "winner_typeLabel": meta_by_symbol[winner_symbol].get("typeLabel"),
            "winner_quoteCoin": meta_by_symbol[winner_symbol].get("quoteCoin"),
            "winner_settleCoin": meta_by_symbol[winner_symbol].get("settleCoin"),
            "winner_signal_return": winner_ret, "winner_ties": winner_ties,
            "loser_symbol": loser_symbol,
            "loser_typeLabel": meta_by_symbol[loser_symbol].get("typeLabel"),
            "loser_quoteCoin": meta_by_symbol[loser_symbol].get("quoteCoin"),
            "loser_settleCoin": meta_by_symbol[loser_symbol].get("settleCoin"),
            "loser_signal_return": loser_ret, "loser_ties": loser_ties,
            "extreme_return_gap": winner_ret - loser_ret
        }
        for h in HORIZONS:
            w = outcome(winner_i, i, h)
            l = outcome(loser_i, i, h)
            for side, result in (("winner", w), ("loser", l)):
                for key in ("return", "entry_ts", "exit_ts", "elapsed_hours"):
                    row[f"{side}_h{h}_{key}"] = result[key] if result else None
                row[f"{side}_h{h}_mfe"] = (result["mfe_long"] if side == "winner" else result["mfe_short"]) if result else None
                row[f"{side}_h{h}_mae"] = (result["mae_long"] if side == "winner" else result["mae_short"]) if result else None
                row[f"{side}_h{h}_close_to_close"] = c2c(winner_i if side == "winner" else loser_i, i, h)
            horizon_stats[str(h)]["winner"].append(w["return"] if w else np.nan)
            horizon_stats[str(h)]["loser"].append(l["return"] if l else np.nan)
            horizon_stats[str(h)]["spread"].append(w["return"] - l["return"] if w and l else np.nan)
            valid_forward = []
            for rank_pos, j in enumerate(ranked):
                res = outcome(j, i, h)
                if res:
                    valid_forward.append((rank_pos, res["return"]))
            all_values = [value for _, value in valid_forward]
            decile = max(1, int(math.ceil(0.10 * len(ranked))))
            lower_cut, upper_cut = int(math.floor(0.40 * len(ranked))), int(math.ceil(0.60 * len(ranked)))
            bottom_values = [value for pos, value in valid_forward if pos < decile]
            top_values = [value for pos, value in valid_forward if pos >= len(ranked) - decile]
            middle_values = [value for pos, value in valid_forward if lower_cut <= pos < upper_cut]
            row[f"h{h}_universe_mean"] = float(np.mean(all_values)) if all_values else None
            row[f"h{h}_bottom_decile_mean"] = float(np.mean(bottom_values)) if bottom_values else None
            row[f"h{h}_top_decile_mean"] = float(np.mean(top_values)) if top_values else None
            row[f"h{h}_middle_40_60_mean"] = float(np.mean(middle_values)) if middle_values else None
            row[f"h{h}_forward_count"] = len(all_values)
            horizon_stats[str(h)]["universe"].append(float(np.mean(all_values)) if all_values else np.nan)
            horizon_stats[str(h)]["top_decile"].append(float(np.mean(top_values)) if top_values else np.nan)
            horizon_stats[str(h)]["bottom_decile"].append(float(np.mean(bottom_values)) if bottom_values else np.nan)
            horizon_stats[str(h)]["middle_40_60"].append(float(np.mean(middle_values)) if middle_values else np.nan)
        event_rows.append(row)

    if len(event_rows) != 2162:
        raise SystemExit(f"event-date count mismatch: {len(event_rows)} != 2162")
    fields = list(event_rows[0].keys())
    event_path = out / "EVENT_LEDGER.csv"
    coverage_path = out / "COVERAGE_LEDGER.csv"
    write_csv(event_path, fields, event_rows)
    coverage_fields = list(coverage_ledger[0].keys())
    write_csv(coverage_path, coverage_fields, coverage_ledger)

    reference_path = Path(args.reference)
    reference = json.loads(reference_path.read_text(encoding="utf-8"))
    if reference["sample"]["signal_dates"] != len(event_rows):
        raise SystemExit("reference event-date count mismatch")
    if reference["sample"]["winner_unique_symbols"] != len(set(winner_symbols)):
        raise SystemExit("reference winner unique-symbol count mismatch")
    if reference["sample"]["loser_unique_symbols"] != len(set(loser_symbols)):
        raise SystemExit("reference loser unique-symbol count mismatch")
    inferential = {}
    raw_p = {"winner": [], "loser": [], "spread": []}
    for h in HORIZONS:
        stats = horizon_stats[str(h)]
        inferential[str(h)] = {side: block_inference(stats[side]) for side in ("winner", "loser", "spread", "universe")}
        for side in ("winner", "loser", "spread"):
            raw_p[side].append(inferential[str(h)][side]["p_two_sided"] if inferential[str(h)][side]["p_two_sided"] is not None else 1.0)
    for side in ("winner", "loser", "spread"):
        adjusted = holm_adjust(raw_p[side])
        for pos, h in enumerate(HORIZONS):
            inferential[str(h)][side]["holm_p"] = adjusted[pos]
    split_bounds = {
        "development": (1609459200, 1703980800),
        "validation": (1706745600, 1735603200),
        "later_exploratory_not_untouched": (1738368000, SIGNAL_END_TS)
    }
    split_stats = {}
    for name, (start_ts, end_ts) in split_bounds.items():
        subset = [r for r in event_rows if start_ts <= int(r["signal_ts"]) <= end_ts]
        kept = [r for r in subset if r["winner_h30_exit_ts"] not in (None, "")
                and r["loser_h30_exit_ts"] not in (None, "")
                and max(int(r["winner_h30_exit_ts"]), int(r["loser_h30_exit_ts"])) <= end_ts]
        split_stats[name] = {"before_purge": len(subset), "after_purge": len(kept),
            "spread_h1": float(np.mean([float(r["winner_h1_return"]) - float(r["loser_h1_return"]) for r in kept if r["winner_h1_return"] not in ("", None) and r["loser_h1_return"] not in ("", None)])) if kept else None,
            "spread_h5": float(np.mean([float(r["winner_h5_return"]) - float(r["loser_h5_return"]) for r in kept if r["winner_h5_return"] not in ("", None) and r["loser_h5_return"] not in ("", None)])) if kept else None,
            "spread_h30": float(np.mean([float(r["winner_h30_return"]) - float(r["loser_h30_return"]) for r in kept if r["winner_h30_return"] not in ("", None) and r["loser_h30_return"] not in ("", None)])) if kept else None}
    from collections import Counter
    winner_counts, loser_counts = Counter(winner_symbols), Counter(loser_symbols)
    summary = {
        "event_dates": len(event_rows), "coverage_rows": len(coverage_ledger),
        "eligible_cohort": len(eligible), "candle_member_hashes_verified": verified_candles,
        "funding_member_hashes_verified": verified_funding, "candle_rows_all_catalogue": all_candle_rows,
        "funding_rows_all_catalogue": all_funding_rows, "candle_rows_ranking_cohort": cohort_candle_rows,
        "funding_rows_ranking_cohort": cohort_funding_rows, "quarantined_ohlcv_rows": sum(quarantine_counts.values()),
        "mean_breadth": float(np.mean(breadths)), "median_breadth": float(np.median(breadths)),
        "min_breadth": int(np.min(breadths)), "max_breadth": int(np.max(breadths)),
        "mean_extreme_return_gap": float(np.mean(gaps)), "median_extreme_return_gap": float(np.median(gaps)),
        "winner_unique_symbols": len(winner_counts), "loser_unique_symbols": len(loser_counts),
        "winner_top10_event_share": float(sum(n for _, n in winner_counts.most_common(10)) / len(winner_symbols)),
        "loser_top10_event_share": float(sum(n for _, n in loser_counts.most_common(10)) / len(loser_symbols)),
        "horizon_means": {h: {k: float(np.nanmean(v)) if np.isfinite(v).any() else None for k, v in d.items()} for h, d in horizon_stats.items()},
        "horizon_inference": inferential, "chronological_splits": split_stats,
        "event_ledger_bytes": event_path.stat().st_size, "event_ledger_sha256": sha(event_path.read_bytes()),
        "coverage_ledger_bytes": coverage_path.stat().st_size, "coverage_ledger_sha256": sha(coverage_path.read_bytes())
    }
    (out / "LEDGER_BUILD_SUMMARY.json").write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(summary, indent=2, sort_keys=True))

if __name__ == "__main__":
    main()
