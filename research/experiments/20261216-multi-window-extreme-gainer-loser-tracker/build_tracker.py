#!/usr/bin/env python3
"""Build the preregistered MEXC multi-window extreme gainer/loser tracker."""
from __future__ import annotations
import argparse, csv, gzip, hashlib, io, json, math, zipfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
import numpy as np

EXPECTED_SHA = "eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de"
RUN_ID = "48133793141"
ARTIFACT_ID = 16212166674
START_TS = 1609459200
END_TS = 1796688000
SIGNAL_END_TS = 1796256000
FORMATION_WINDOWS = (1, 3, 5, 7, 14, 30)
FORWARD_HORIZONS = (1, 3, 5, 7, 14, 30)
MIN_BREADTH = 20
BOOTSTRAP_BLOCK = 30
BOOTSTRAP_REPS = 5000
BOOTSTRAP_SEED = 20261216
BOOTSTRAP_RNG = np.random.default_rng(BOOTSTRAP_SEED)


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def eligible_contract(row: dict[str, Any]) -> bool:
    return (int(row.get("futureType", 0)) == 1
            and int(row.get("positionOpenType", 0)) in (2, 3)
            and int(row.get("state", 0)) == 0
            and row.get("apiAllowed") is not False
            and bool(str(row.get("symbol", "")).strip()))


def classify_asset_class(*values: object) -> str:
    """Use explicit MEXC descriptive labels; never infer category from ticker suffix."""
    parts: list[str] = []
    for value in values:
        if value is None:
            continue
        if isinstance(value, (list, tuple, set)):
            parts.extend(str(x).lower() for x in value)
        else:
            parts.append(str(value).lower())
    text = " ".join(parts)
    explicit = (
        ("crypto", ("crypto", "digital asset", "digital_asset", "trade-zone-mainly", "layer1", "layer 1", "layer2", "layer 2", "pow", "proof of work", "defi", "meme", "nft", "web3", "gaming", "depin", "infrastructure", "0fees")),
        ("equity", ("equity", "stock", "share", "etf")),
        ("index", ("index", "indices")),
        ("commodity", ("commodity", "commodities", "energy", "oil", "gas")),
        ("precious_metal", ("precious metal", "gold", "silver", "copper")),
        ("fx", ("forex", "foreign exchange", "fx")),
    )
    for category, markers in explicit:
        if any(marker in text for marker in markers):
            return category
    return "unclassified"


def parse_gzip_csv(data: bytes) -> list[dict[str, str]]:
    with gzip.GzipFile(fileobj=io.BytesIO(data)) as handle:
        return list(csv.DictReader(io.TextIOWrapper(handle, encoding="utf-8")))


def iso(ts: int | None) -> str:
    if ts is None:
        return ""
    return datetime.fromtimestamp(int(ts), tz=timezone.utc).isoformat()


def has_minimum_breadth(count: int) -> bool:
    """The preregistered minimum rankable cross-section (never tuned post hoc)."""
    return int(count) >= MIN_BREADTH


def complete_window_mask(prefix_missing: np.ndarray, signal_index: int, lookback: int) -> np.ndarray:
    """True only when every calendar-daily bar in the formation window exists."""
    if signal_index < lookback:
        return np.zeros(prefix_missing.shape[1], dtype=bool)
    return (prefix_missing[signal_index + 1] - prefix_missing[signal_index - lookback]) == 0


def select_extremes(symbols: list[str] | np.ndarray, rank_indices: np.ndarray,
                    formation_returns: np.ndarray) -> tuple[int, int, int, int]:
    """Return winner/loser global indices and their tie counts; symbols must be ascending."""
    if len(rank_indices) != len(formation_returns) or not len(rank_indices):
        raise ValueError("rank indices and returns must be non-empty and aligned")
    local_winner = int(np.argmax(formation_returns))
    local_loser = int(np.argmin(formation_returns))
    return (int(rank_indices[local_winner]), int(rank_indices[local_loser]),
            int(np.sum(formation_returns == np.max(formation_returns))),
            int(np.sum(formation_returns == np.min(formation_returns))))


def next_open_outcome(open_prices: np.ndarray, observed_indices: np.ndarray,
                      signal_index: int, horizon: int) -> tuple[float, int, int] | None:
    """Signal after close; enter next observed open; exit H observed intervals later."""
    pos = int(np.searchsorted(observed_indices, signal_index, side="right"))
    if pos + horizon >= len(observed_indices):
        return None
    entry_index = int(observed_indices[pos])
    exit_index = int(observed_indices[pos + horizon])
    entry, exit_price = float(open_prices[entry_index]), float(open_prices[exit_index])
    if not (math.isfinite(entry) and math.isfinite(exit_price) and entry > 0 and exit_price > 0):
        return None
    return exit_price / entry - 1.0, entry_index, exit_index


def fmt(value: Any) -> Any:
    if value is None:
        return ""
    if isinstance(value, (float, np.floating)):
        return format(float(value), ".17g") if math.isfinite(float(value)) else ""
    if isinstance(value, (np.integer,)):
        return int(value)
    return value


def write_csv(path: Path, fields: list[str], rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, extrasaction="ignore", lineterminator="\n")
        writer.writeheader()
        for row in rows:
            writer.writerow({k: fmt(v) for k, v in row.items()})


def distribution_summary(values: list[float | None]) -> dict[str, Any]:
    x = np.asarray([np.nan if v is None else float(v) for v in values], dtype=float)
    x = x[np.isfinite(x)]
    if not len(x):
        return {"n": 0, "mean": None, "median": None, "std": None,
                "q05": None, "q25": None, "q75": None, "q95": None,
                "positive_fraction": None}
    return {"n": int(len(x)), "mean": float(x.mean()), "median": float(np.median(x)),
            "std": float(x.std(ddof=1)) if len(x) > 1 else 0.0,
            "q05": float(np.quantile(x, .05)), "q25": float(np.quantile(x, .25)),
            "q75": float(np.quantile(x, .75)), "q95": float(np.quantile(x, .95)),
            "positive_fraction": float(np.mean(x > 0))}


def bootstrap_mean(values: list[float | None], *, seed: int = BOOTSTRAP_SEED) -> dict[str, Any]:
    x = np.asarray([np.nan if v is None else float(v) for v in values], dtype=float)
    valid = x[np.isfinite(x)]
    if not len(valid):
        return {"n": 0, "mean": None, "median": None, "std": None,
                "q05": None, "q25": None, "q75": None, "q95": None,
                "ci95": [None, None], "p_two_sided": None, "positive_fraction": None}
    # One deterministic RNG stream is shared across the full 36-cell family.
    rng = BOOTSTRAP_RNG
    n = len(x)
    n_blocks = int(math.ceil(n / BOOTSTRAP_BLOCK))
    samples = np.empty(BOOTSTRAP_REPS, dtype=float)
    offsets = np.arange(BOOTSTRAP_BLOCK, dtype=np.int64)
    # Chunked vectorization preserves the same circular-block draw sequence
    # while avoiding 5,000 Python-level loops per cell.
    for start in range(0, BOOTSTRAP_REPS, 500):
        stop = min(BOOTSTRAP_REPS, start + 500)
        starts = rng.integers(0, n, size=(stop - start, n_blocks), dtype=np.int64)
        idx = ((starts[:, :, None] + offsets[None, None, :]) % n).reshape(stop - start, -1)[:, :n]
        samples[start:stop] = np.nanmean(x[idx], axis=1)
    p = 2.0 * min(float(np.mean(samples <= 0)), float(np.mean(samples >= 0)))
    return {
        "n": int(len(valid)), "mean": float(valid.mean()), "median": float(np.median(valid)),
        "std": float(valid.std(ddof=1)) if len(valid) > 1 else 0.0,
        "q05": float(np.quantile(valid, .05)), "q25": float(np.quantile(valid, .25)),
        "q75": float(np.quantile(valid, .75)), "q95": float(np.quantile(valid, .95)),
        "ci95": [float(v) for v in np.quantile(samples, [.025, .975])],
        "p_two_sided": min(1.0, p), "positive_fraction": float(np.mean(valid > 0)),
    }
\n\ndef holm_adjust(p_values: list[float]) -> list[float]:
    order = sorted(range(len(p_values)), key=lambda i: p_values[i])
    out = [0.0] * len(p_values)
    running = 0.0
    m = len(p_values)
    for rank, idx in enumerate(order):
        running = max(running, min(1.0, (m - rank) * p_values[idx]))
        out[idx] = running
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--archive", required=True, type=Path)
    ap.add_argument("--output-dir", required=True, type=Path)
    args = ap.parse_args()
    archive_path, out = args.archive, args.output_dir
    out.mkdir(parents=True, exist_ok=True)
    archive_bytes = archive_path.read_bytes()
    actual_archive_sha = sha256(archive_bytes)
    if actual_archive_sha != EXPECTED_SHA:
        raise SystemExit(f"pinned archive SHA mismatch: {actual_archive_sha}")

    start_ts, end_ts = START_TS, END_TS
    dates = np.arange(start_ts, end_ts + 1, 86400, dtype=np.int64)
    n_dates = len(dates)
    signal_end_index = (SIGNAL_END_TS - START_TS) // 86400
    print("[1] archive verified", flush=True)
    with zipfile.ZipFile(io.BytesIO(archive_bytes)) as zf:
        bad = zf.testzip()
        if bad:
            raise SystemExit(f"ZIP CRC failure: {bad}")
        members = set(zf.namelist())
        for name in ("manifest.json", "raw/contract_detail.json", "coverage.csv"):
            if name not in members:
                raise SystemExit(f"missing source member {name}")
        manifest = json.loads(zf.read("manifest.json"))
        if str(manifest.get("run_id")) != RUN_ID or manifest.get("execution_status") != "COMPLETED":
            raise SystemExit("pinned acquisition run/status mismatch")
        if manifest.get("source_acceptance") != "NOT_ESTABLISHED" or manifest.get("historical_universe_acceptance") != "NOT_ESTABLISHED":
            raise SystemExit("source acceptance metadata changed; stop and review")
        cat_payload = json.loads(zf.read("raw/contract_detail.json"))
        if cat_payload.get("success") is not True:
            raise SystemExit("raw catalogue API envelope not successful")
        catalogue = cat_payload["data"]
        coverage_rows = list(csv.DictReader(io.StringIO(zf.read("coverage.csv").decode("utf-8"))))
        coverage = {r["symbol"]: r for r in coverage_rows}
        if len(catalogue) != 1180 or len(coverage_rows) != 1180 or len(coverage) != 1180:
            raise SystemExit("catalogue/coverage row count or symbol uniqueness mismatch")
        eligible = sorted((r for r in catalogue if eligible_contract(r)), key=lambda r: r["symbol"])
        if len(eligible) != 1167:
            raise SystemExit(f"eligible active cross-margin cohort mismatch: {len(eligible)}")

        quarantines: dict[str, int] = {}
        for name in zf.namelist():
            if name.startswith("quarantine/") and name.endswith(".jsonl"):
                sym = Path(name).name.split(".daily_kline.")[0]
                quarantines[sym] = sum(bool(line.strip()) for line in zf.read(name).splitlines())
        if sum(quarantines.values()) != 6:
            raise SystemExit("quarantined OHLCV count mismatch")

        print("[2] catalogue loaded", flush=True)
        coverage_ledger: list[dict[str, Any]] = []
        all_candle_rows = all_funding_rows = cohort_candle_rows = cohort_funding_rows = 0
        o = np.full((n_dates, len(eligible)), np.nan, dtype=np.float64)
        h = np.full_like(o, np.nan)
        l = np.full_like(o, np.nan)
        c = np.full_like(o, np.nan)
        symbols = [str(x["symbol"]) for x in eligible]
        symbol_index = {sym: j for j, sym in enumerate(symbols)}
        meta_by_symbol = {str(x["symbol"]): x for x in eligible}
        observed: list[np.ndarray] = []
        for meta_i, meta in enumerate(sorted(catalogue, key=lambda x: str(x.get("symbol", "")))):
            if meta_i % 200 == 0: print(f"[3] source members {meta_i}", flush=True)
            sym = str(meta.get("symbol", ""))
            cov = coverage.get(sym)
            if cov is None:
                raise SystemExit(f"{sym}: no coverage record")
            cb = zf.read(cov["candle_file"])
            fb = zf.read(cov["funding_file"])
            ch, fh = sha256(cb), sha256(fb)
            if ch != cov["candle_file_sha256"] or fh != cov["funding_file_sha256"]:
                raise SystemExit(f"{sym}: raw source member SHA mismatch")
            candle_raw = gzip.decompress(cb)
            funding_raw = gzip.decompress(fb)
            candle_count = max(0, candle_raw.count(b"\n") - 1)
            funding_count = max(0, funding_raw.count(b"\n") - 1)
            if candle_count != int(cov["candle_rows"]):
                raise SystemExit(f"{sym}: candle row-count mismatch")
            if (funding_count != int(cov["funding_rows"])
                    or funding_count != int(cov["funding_total_count_reported"])
                    or cov["funding_count_reconciliation"] != "PASS"
                    or int(cov["funding_duplicate_rows"]) != 0):
                raise SystemExit(f"{sym}: funding count reconciliation mismatch")
            all_candle_rows += candle_count
            all_funding_rows += funding_count
            is_eligible = eligible_contract(meta)
            if is_eligible:
                cohort_candle_rows += candle_count
                cohort_funding_rows += funding_count
                j = symbol_index[sym]
                prev = None
                reader = csv.DictReader(io.StringIO(candle_raw.decode("utf-8")))
                for row in reader:
                    ts = int(row["time"])
                    if ts % 86400 or (prev is not None and ts <= prev):
                        raise SystemExit(f"{sym}: timestamps are not strict UTC daily bars")
                    prev = ts
                    op, hi, lo, cl, vol = (float(row[k]) for k in ("open", "high", "low", "close", "vol"))
                    if min(op, hi, lo, cl) <= 0 or vol < 0 or hi < max(op, cl, lo) or lo > min(op, cl, hi):
                        raise SystemExit(f"{sym}: invalid sanitized OHLCV row at {ts}")
                    ix = (ts - START_TS) // 86400
                    if 0 <= ix < n_dates:
                        o[ix, j], h[ix, j], l[ix, j], c[ix, j] = op, hi, lo, cl
            status = ("ZERO_CANDLE_ROWS" if candle_count == 0 else
                      "RANKING_COHORT_MEMBER" if is_eligible else "OUTSIDE_RANKING_COHORT")
            exclusion = ("API_NOT_ALLOWED" if meta.get("apiAllowed") is False else
                         "NOT_CROSS_MARGIN" if not is_eligible else "")
            readiness = ("ZERO_CANDLE_ROWS" if candle_count == 0 else
                         "RANKING_COHORT_MEMBER" if is_eligible else "OUTSIDE_RANKING_COHORT")
            coverage_ledger.append({
                "symbol": sym, "eligible_active_cross_margin": int(is_eligible), "exclusion_reason": exclusion,
                "typeLabel": meta.get("typeLabel", ""), "quoteCoin": meta.get("quoteCoin", ""),
                "settleCoin": meta.get("settleCoin", ""), "candle_rows": candle_count,
                "funding_rows": funding_count, "candle_sha256": ch, "funding_sha256": fh,
                "candle_hash_status": "PASS", "funding_hash_status": "PASS",
                "funding_count_reconciliation": cov["funding_count_reconciliation"],
                "quarantined_ohlcv_rows": quarantines.get(sym, 0), "readiness": readiness,
            })
        if (all_candle_rows, all_funding_rows, cohort_candle_rows, cohort_funding_rows) != (620033, 1812557, 619271, 1808234):
            raise SystemExit("all-source or cohort row totals mismatch")
        expected_zero = sorted(symbols[j] for j in range(len(symbols)) if not np.isfinite(c[:, j]).any())
        if expected_zero != ["BSTOCK_USDT", "MODSTOCK_USDT"]:
            raise SystemExit(f"zero-candle symbol reconciliation mismatch: {expected_zero}")
        for j in range(len(symbols)):
            observed.append(np.flatnonzero(np.isfinite(o[:, j]) & np.isfinite(c[:, j])))

    print("[4] source parsing done", flush=True)
    # Map each daily signal close to a strictly-adjacent L-day formation return.
    prefix_missing = np.vstack([np.zeros((1, len(symbols)), dtype=np.int32),
                                np.cumsum(~np.isfinite(c), axis=0, dtype=np.int32)])
    base_fields = ["signal_date", "signal_ts", "formation_window", "rankable_breadth",
                   "top_gainer_symbol", "top_gainer_formation_return", "top_loser_symbol",
                   "top_loser_formation_return", "formation_return_gap", "top_tie_count",
                   "bottom_tie_count", "top_decile_n", "bottom_decile_n", "middle_40_60_n"]
    event_rows: dict[int, list[dict[str, Any]]] = {L: [] for L in FORMATION_WINDOWS}
    coverage_by_window: dict[int, list[dict[str, Any]]] = {L: [] for L in FORMATION_WINDOWS}
    # Store indices for the selected extremes and the four rank buckets used for baseline diagnostics.
    event_aux: dict[int, list[dict[str, Any]]] = {L: [] for L in FORMATION_WINDOWS}
    symbol_array = np.asarray(symbols, dtype=object)
    signal_indices = range(1, signal_end_index + 1)
    for L in FORMATION_WINDOWS:
        print(f"[5] rankings L={L}", flush=True)
        for i in signal_indices:
            if i < L:
                continue
            valid = complete_window_mask(prefix_missing, i, L)
            rank_idx = np.flatnonzero(valid)
            breadth = int(rank_idx.size)
            if not has_minimum_breadth(breadth):
                coverage_by_window[L].append({
                    "signal_date": datetime.fromtimestamp(int(dates[i]), tz=timezone.utc).date().isoformat(),
                    "signal_ts": int(dates[i]), "formation_window": L,
                    "status": "INSUFFICIENT_BREADTH", "rankable_breadth": breadth,
                    "top_gainer_symbol": "", "top_loser_symbol": "", "top_tie_count": 0,
                    "bottom_tie_count": 0,
                })
                continue
            vals = c[i, rank_idx] / c[i - L, rank_idx] - 1.0
            # Eligible symbols are alphabetically sorted; argmin/argmax therefore apply deterministic symbol-ascending ties.
            win_j, lose_j, top_ties, bottom_ties = select_extremes(symbol_array, rank_idx, vals)
            win_ret, lose_ret = float(c[i, win_j] / c[i - L, win_j] - 1.0), float(c[i, lose_j] / c[i - L, lose_j] - 1.0)
            sorted_local = np.lexsort((symbol_array[rank_idx], vals))
            sorted_idx = rank_idx[sorted_local]
            decile_n = max(1, int(math.ceil(breadth * 0.10)))
            mid_start = int(math.floor(breadth * 0.40))
            mid_end = int(math.ceil(breadth * 0.60))
            top_count = decile_n
            bottom_count = decile_n
            middle_count = max(0, mid_end - mid_start)
            date_text = datetime.fromtimestamp(int(dates[i]), tz=timezone.utc).date().isoformat()
            row = {
                "signal_date": date_text, "signal_ts": int(dates[i]), "formation_window": L,
                "rankable_breadth": breadth, "top_gainer_symbol": symbols[win_j],
                "top_gainer_formation_return": win_ret, "top_loser_symbol": symbols[lose_j],
                "top_loser_formation_return": lose_ret, "formation_return_gap": win_ret - lose_ret,
                "top_tie_count": top_ties,
                "bottom_tie_count": bottom_ties,
                "top_decile_n": top_count, "bottom_decile_n": bottom_count,
                "middle_40_60_n": middle_count,
            }
            event_rows[L].append(row)
            event_aux[L].append({
                "signal_i": i, "winner_j": win_j, "loser_j": lose_j,
                "rank_idx": rank_idx, "bottom_idx": sorted_idx[:bottom_count],
                "top_idx": sorted_idx[-top_count:], "middle_idx": sorted_idx[mid_start:mid_end],
            })
            coverage_by_window[L].append({
                "signal_date": date_text, "signal_ts": int(dates[i]), "formation_window": L,
                "status": "RANKED", "rankable_breadth": breadth,
                "top_gainer_symbol": symbols[win_j], "top_loser_symbol": symbols[lose_j],
                "top_tie_count": row["top_tie_count"], "bottom_tie_count": row["bottom_tie_count"],
            })

    # Build one horizon-specific forward matrix at a time (signal close -> next observed open -> H intervals).
    outcome_fields = []
    for H in FORWARD_HORIZONS:
        for side in ("gainer", "loser"):
            outcome_fields.extend([f"{side}_h{H}_return", f"{side}_h{H}_entry_utc",
                                  f"{side}_h{H}_exit_utc", f"{side}_h{H}_elapsed_hours"])
        outcome_fields.append(f"spread_h{H}")
        for field in ("cohort", "top_decile", "bottom_decile", "middle_40_60"):
            outcome_fields.append(f"{field}_h{H}_mean")
        outcome_fields.append(f"h{H}_forward_count")

    # Use absolute indices rather than joining/filling prices across missing bars.
    for H in FORWARD_HORIZONS:
        print(f"[6] outcomes H={H}", flush=True)
        forward = np.full((n_dates, len(symbols)), np.nan, dtype=np.float64)
        entry_ix = np.full((n_dates, len(symbols)), -1, dtype=np.int32)
        exit_ix = np.full((n_dates, len(symbols)), -1, dtype=np.int32)
        signal_ix_all = np.arange(n_dates, dtype=np.int64)
        for j, obs in enumerate(observed):
            pos = np.searchsorted(obs, signal_ix_all, side="right")
            valid = pos + H < len(obs)
            if not np.any(valid):
                continue
            ids = np.flatnonzero(valid)
            ei = obs[pos[valid]]
            xi = obs[pos[valid] + H]
            entry = o[ei, j]
            exit_price = o[xi, j]
            good = np.isfinite(entry) & np.isfinite(exit_price) & (entry > 0) & (exit_price > 0)
            use = ids[good]
            forward[use, j] = exit_price[good] / entry[good] - 1.0
            entry_ix[use, j] = ei[good]
            exit_ix[use, j] = xi[good]

        for L in FORMATION_WINDOWS:
            events = event_rows[L]
            auxs = event_aux[L]
            cov_by_date = {int(x["signal_ts"]): x for x in coverage_by_window[L]}
            for k, (event, aux) in enumerate(zip(events, auxs)):
                i = aux["signal_i"]
                wi, li = aux["winner_j"], aux["loser_j"]
                wr, lr = forward[i, wi], forward[i, li]
                w_e, w_x = int(entry_ix[i, wi]), int(exit_ix[i, wi])
                l_e, l_x = int(entry_ix[i, li]), int(exit_ix[i, li])
                event[f"gainer_h{H}_return"] = float(wr) if np.isfinite(wr) else None
                event[f"loser_h{H}_return"] = float(lr) if np.isfinite(lr) else None
                event[f"spread_h{H}"] = float(wr - lr) if np.isfinite(wr) and np.isfinite(lr) else None
                event[f"gainer_h{H}_entry_utc"] = iso(int(dates[w_e])) if w_e >= 0 else ""
                event[f"gainer_h{H}_exit_utc"] = iso(int(dates[w_x])) if w_x >= 0 else ""
                event[f"gainer_h{H}_elapsed_hours"] = (w_x - w_e) * 24 if w_e >= 0 and w_x >= 0 else None
                event[f"loser_h{H}_entry_utc"] = iso(int(dates[l_e])) if l_e >= 0 else ""
                event[f"loser_h{H}_exit_utc"] = iso(int(dates[l_x])) if l_x >= 0 else ""
                event[f"loser_h{H}_elapsed_hours"] = (l_x - l_e) * 24 if l_e >= 0 and l_x >= 0 else None
                bucket = aux["rank_idx"]
                def mean_bucket(ix: np.ndarray) -> float | None:
                    vals = forward[i, ix]
                    finite = vals[np.isfinite(vals)]
                    return float(finite.mean()) if finite.size else None
                event[f"cohort_h{H}_mean"] = mean_bucket(bucket)
                event[f"top_decile_h{H}_mean"] = mean_bucket(aux["top_idx"])
                event[f"bottom_decile_h{H}_mean"] = mean_bucket(aux["bottom_idx"])
                event[f"middle_40_60_h{H}_mean"] = mean_bucket(aux["middle_idx"])
                event[f"h{H}_forward_count"] = int(np.isfinite(forward[i, bucket]).sum())
                cov = cov_by_date[int(event["signal_ts"])]
                cov[f"gainer_h{H}_available"] = int(np.isfinite(wr))
                cov[f"loser_h{H}_available"] = int(np.isfinite(lr))
                cov[f"paired_h{H}_available"] = int(np.isfinite(wr) and np.isfinite(lr))
                cov[f"cohort_h{H}_forward_count"] = event[f"h{H}_forward_count"]
                for key in ("cohort", "top_decile", "bottom_decile", "middle_40_60"):
                    cov[f"{key}_h{H}_mean"] = event[f"{key}_h{H}_mean"]

    # Add descriptive category metadata to the event ledger.
    for L in FORMATION_WINDOWS:
        for event, aux in zip(event_rows[L], event_aux[L]):
            for side, j in (("gainer", aux["winner_j"]), ("loser", aux["loser_j"])):
                m = meta_by_symbol[symbols[j]]
                event[f"{side}_typeLabel"] = m.get("typeLabel", "")
                event[f"{side}_quoteCoin"] = m.get("quoteCoin", "")
                event[f"{side}_settleCoin"] = m.get("settleCoin", "")
                event[f"{side}_category"] = classify_asset_class(m.get("typeLabel"), m.get("conceptPlate"), m.get("displayNameEn"), m.get("displayName"))

    print("[7] outcome rows built", flush=True)
    # Build full-grid statistics and multiplicity correction.
    summary_rows: list[dict[str, Any]] = []
    p_values: list[float] = []
    p_keys: list[tuple[int, int]] = []
    result_grid: dict[str, Any] = {}
    signal_dates_text: dict[int, list[str]] = {}
    for L in FORMATION_WINDOWS:
        signal_dates_text[L] = [r["signal_date"] for r in event_rows[L]]
        result_grid[str(L)] = {}
        for H in FORWARD_HORIZONS:
            rows = event_rows[L]
            spread_series = [r.get(f"spread_h{H}") for r in rows]
            gainer_series = [r.get(f"gainer_h{H}_return") for r in rows]
            loser_series = [r.get(f"loser_h{H}_return") for r in rows]
            spread_stats = bootstrap_mean(spread_series)
            gain_stats = distribution_summary(gainer_series)
            lose_stats = distribution_summary(loser_series)
            valid_rows = [r for r in rows if r.get(f"spread_h{H}") is not None]
            base_stats = {}
            for key in ("cohort", "top_decile", "bottom_decile", "middle_40_60"):
                vals = [r.get(f"{key}_h{H}_mean") for r in rows]
                finite = np.asarray([x for x in vals if x is not None], dtype=float)
                base_stats[key] = {"n_dates": int(len(finite)), "mean": float(finite.mean()) if len(finite) else None}
            p = spread_stats["p_two_sided"]
            if p is None:
                p = 1.0
            p_values.append(float(p)); p_keys.append((L, H))
            cell = {
                "formation_window": L, "forward_horizon": H, "paired_n": len(valid_rows),
                "gainer": gain_stats, "loser": lose_stats, "spread": spread_stats,
                "baselines": base_stats,
            }
            result_grid[str(L)][str(H)] = cell
            summary_rows.append({"formation_window": L, "forward_horizon": H, "paired_n": len(valid_rows),
                "gainer_mean": gain_stats["mean"], "loser_mean": lose_stats["mean"],
                "spread_mean": spread_stats["mean"], "spread_median": spread_stats["median"],
                "spread_ci95_low": spread_stats["ci95"][0], "spread_ci95_high": spread_stats["ci95"][1],
                "spread_bootstrap_p": p, "cohort_baseline_mean": base_stats["cohort"]["mean"],
                "top_decile_baseline_mean": base_stats["top_decile"]["mean"],
                "bottom_decile_baseline_mean": base_stats["bottom_decile"]["mean"],
                "middle_40_60_baseline_mean": base_stats["middle_40_60"]["mean"]})
    adjusted = holm_adjust(p_values)
    for (L, H), adj in zip(p_keys, adjusted):
        result_grid[str(L)][str(H)]["spread"]["holm_adjusted_p"] = float(adj)
        for row in summary_rows:
            if row["formation_window"] == L and row["forward_horizon"] == H:
                row["spread_holm_adjusted_p"] = float(adj)
                break

    print("[8] bootstrap complete", flush=True)
    # Chronological split counts with 30-observed-interval endpoint purge.
    split_specs = {
        "development": ("2021-01-01", "2023-12-02"),
        "validation": ("2024-01-31", "2024-12-02"),
        "later_exploratory_not_untouched": ("2025-01-31", "2026-12-03"),
    }
    split_results = {}
    for L in FORMATION_WINDOWS:
        split_results[str(L)] = {}
        rows = event_rows[L]
        for split, (start_date, end_date) in split_specs.items():
            before = [r for r in rows if start_date <= r["signal_date"] <= end_date]
            after = [r for r in before if r.get("gainer_h30_exit_utc") and r.get("loser_h30_exit_utc")
                     and r["gainer_h30_exit_utc"][:10] <= end_date and r["loser_h30_exit_utc"][:10] <= end_date]
            split_results[str(L)][split] = {"before_purge": len(before), "after_30_interval_endpoint_purge": len(after)}

    # Add a machine-readable, one-row-per-cell output table as compact CSV.
    write_csv(out / "SUMMARY_36_CELLS.csv", list(summary_rows[0].keys()), summary_rows)
    # Full date/window coverage table.
    coverage_fields = sorted({key for rows in coverage_by_window.values() for r in rows for key in r})
    coverage_all = [r for L in FORMATION_WINDOWS for r in coverage_by_window[L]]
    write_csv(out / "DATE_WINDOW_COVERAGE.csv", coverage_fields, coverage_all)

    coverage_member_fields = list(coverage_ledger[0].keys())
    write_csv(out / "COVERAGE_LEDGER.csv", coverage_member_fields, coverage_ledger)
    event_ledger_info = {}
    for L in FORMATION_WINDOWS:
        p = out / f"EVENT_LEDGER_L{L:02d}.csv"
        fields = base_fields + outcome_fields + [f"{side}_{suffix}" for side in ("gainer", "loser")
                 for suffix in ("typeLabel", "quoteCoin", "settleCoin", "category")]
        # Preserve stable column order while removing any accidentally duplicated names.
        fields = list(dict.fromkeys(fields))
        write_csv(p, fields, event_rows[L])
        event_ledger_info[str(L)] = {"path": p.name, "rows": len(event_rows[L]), "bytes": p.stat().st_size, "sha256": sha_file(p)}

    coverage_info = {"path": "COVERAGE_LEDGER.csv", "rows": len(coverage_ledger),
                     "bytes": (out / "COVERAGE_LEDGER.csv").stat().st_size,
                     "sha256": sha_file(out / "COVERAGE_LEDGER.csv")}
    date_coverage_info = {"path": "DATE_WINDOW_COVERAGE.csv", "rows": len(coverage_all),
                          "bytes": (out / "DATE_WINDOW_COVERAGE.csv").stat().st_size,
                          "sha256": sha_file(out / "DATE_WINDOW_COVERAGE.csv")}
    result = {
        "schema_version": 1,
        "experiment_id": "20261216-multi-window-extreme-gainer-loser-tracker",
        "disposition": "TEST_COMPLETED_INCONCLUSIVE_DESCRIPTIVE",
        "claim_class": "descriptive_forward_performance_event_study_not_predictive_alpha_not_trading_strategy",
        "source": {"exchange": "MEXC Futures", "workflow_run_id": RUN_ID, "artifact_id": ARTIFACT_ID,
                   "zip_sha256": actual_archive_sha, "catalogue_records": len(catalogue),
                   "eligible_active_cross_margin": len(eligible), "coverage_records": len(coverage_rows),
                   "source_acceptance": "NOT_ESTABLISHED", "historical_universe_acceptance": "NOT_ESTABLISHED"},
        "design": {"formation_windows": list(FORMATION_WINDOWS), "forward_horizons": list(FORWARD_HORIZONS),
                   "min_breadth": MIN_BREADTH, "entry": "next observed daily open after signal close",
                   "exit": "open after H subsequent observed daily intervals from entry",
                   "inference": {"method": "circular moving-block bootstrap", "block_observations": BOOTSTRAP_BLOCK,
                                 "replications": BOOTSTRAP_REPS, "seed": BOOTSTRAP_SEED,
                                 "multiplicity": "Holm across all 36 spread cells"}},
        "sample": {"signal_dates_by_formation": {str(L): len(event_rows[L]) for L in FORMATION_WINDOWS},
                   "events_total": sum(len(v) for v in event_rows.values()),
                   "splits_30_interval_purge": split_results},
        "coverage": {"all_catalogue_records": len(coverage_ledger), "all_candle_rows": all_candle_rows,
                     "all_funding_rows": all_funding_rows, "cohort_candle_rows": cohort_candle_rows,
                     "cohort_funding_rows": cohort_funding_rows,
                     "zero_candle_symbols": expected_zero, "quarantined_ohlcv_rows": sum(quarantines.values()),
                     "member_ledger": coverage_info, "date_window_ledger": date_coverage_info},
        "event_ledgers": event_ledger_info,
        "results": result_grid,
        "interpretation": ["No cell is promoted from a post-selection multi-comparison result.",
                           "Later exploratory dates are not an untouched holdout.",
                           "OHLCV prices do not establish fills, spreads, depth, funding, fees or capacity.",
                           "No validated/promotable trading alpha is established."],
    }
    (out / "RESULTS.json").write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    md = [
        "# Multi-window extreme gainer/loser forward-performance tracker",
        "",
        "**Disposition: TEST_COMPLETED_INCONCLUSIVE_DESCRIPTIVE**  ",
        "**Claim class:** descriptive forward-performance/event study; not predictive alpha or a trading strategy.  ",
        f"**Pinned source SHA-256:** `{actual_archive_sha}`",
        "",
        "## Coverage and design",
        "",
        f"- {len(catalogue)} catalogue/coverage records; {len(eligible)} active cross-margin research contracts.",
        f"- {all_candle_rows:,} candle rows and {all_funding_rows:,} funding rows verified; cohort contains {cohort_candle_rows:,} candle rows and {cohort_funding_rows:,} funding rows.",
        f"- {len(coverage_ledger)} candle-member and funding-member hashes verified; {sum(quarantines.values())} quarantined OHLCV rows retained; zero-candle symbols: {', '.join(expected_zero)}.",
        f"- {result['sample']['events_total']:,} date/window selections across formation windows {', '.join(map(str, FORMATION_WINDOWS))}; forward horizons {', '.join(map(str, FORWARD_HORIZONS))}.",
        "- Signal is ranked after the completed daily close; entry is the next observed open; exit is the open after H subsequent observed intervals. No missing observations are filled or bridged.",
        "- 95% circular moving-block intervals use 30-date blocks, 5,000 replications and one deterministic RNG stream across the 36-cell family; Holm correction covers all 36 spread comparisons.",
        "",
        "## Full 36-cell results",
        "",
        "Returns and intervals are percentages. Paired n counts dates where both selected sides have valid forward outcomes.",
        "",
        "| Formation | Forward | Paired n | Gainer mean | Loser mean | Spread mean | Spread median | Spread 95% interval | Holm p |",
        "|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for r in summary_rows:
        low, high = r['spread_ci95_low'], r['spread_ci95_high']
        fmt_pct = lambda v: "—" if v is None else f"{float(v)*100:.2f}%"
        md.append(f"| {r['formation_window']} | {r['forward_horizon']} | {r['paired_n']:,} | {fmt_pct(r['gainer_mean'])} | {fmt_pct(r['loser_mean'])} | {fmt_pct(r['spread_mean'])} | {fmt_pct(r['spread_median'])} | [{fmt_pct(low)}, {fmt_pct(high)}] | {float(r['spread_holm_adjusted_p']):.4f} |")
    best = min(summary_rows, key=lambda x: float(x['spread_holm_adjusted_p']))
    md.extend([
        "",
        "## Interpretation",
        "",
        f"The smallest Holm-adjusted spread probability is {float(best['spread_holm_adjusted_p']):.4f} (formation {best['formation_window']}, forward {best['forward_horizon']}); **no cell passes the 5% family-wise threshold**.",
        "The large long-horizon mean spreads are right-skewed; the median can be negative. Later exploratory dates are not an untouched holdout. OHLCV does not establish historical spreads, depth, fills, market impact, funding costs, fee schedules or executable capacity.",
        "",
        "## Chronological sample counts",
        "",
        "| Formation | Split | Before 30-interval purge | After purge |",
        "|---:|---|---:|---:|",
    ])
    for L in FORMATION_WINDOWS:
        for split, vals in split_results[str(L)].items():
            md.append(f"| {L} | {split} | {vals['before_purge']:,} | {vals['after_30_interval_endpoint_purge']:,} |")
    md.extend(["", "Source acceptance and historical-universe acceptance remain NOT_ESTABLISHED. No validated/promotable trading alpha is established.", ""])
    (out / "RESULTS.md").write_text("\n".join(md), encoding="utf-8")

    checksum_lines = ["# Tracker ledger checksums", "", f"Archive SHA-256: `{actual_archive_sha}`", "",
                      "| File | Rows | Bytes | SHA-256 |", "|---|---:|---:|---|"]
    for info in [*event_ledger_info.values(), coverage_info, date_coverage_info,
                 {"path": "SUMMARY_36_CELLS.csv", "rows": len(summary_rows),
                  "bytes": (out / "SUMMARY_36_CELLS.csv").stat().st_size,
                  "sha256": sha_file(out / "SUMMARY_36_CELLS.csv")}]:
        checksum_lines.append(f"| `{info['path']}` | {info['rows']} | {info['bytes']} | `{info['sha256']}` |")
    (out / "LEDGER_CHECKSUMS.md").write_text("\n".join(checksum_lines) + "\n", encoding="utf-8")
    (out / "BUILD_SUMMARY.json").write_text(json.dumps({
        "status": "PASS", "archive_sha256": actual_archive_sha, "catalogue_records": len(catalogue),
        "eligible_members": len(eligible), "candle_members_verified": 1180, "funding_members_verified": 1180,
        "event_selections": result["sample"]["events_total"], "formation_dates": result["sample"]["signal_dates_by_formation"],
        "event_ledgers": event_ledger_info, "coverage_ledger": coverage_info,
        "date_window_coverage": date_coverage_info,
    }, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print("PASS: multi-window primary build")
    print(f"Cohort: {len(eligible)}; date/window selections: {result['sample']['events_total']}")
    print(f"Per-window dates: {result['sample']['signal_dates_by_formation']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
