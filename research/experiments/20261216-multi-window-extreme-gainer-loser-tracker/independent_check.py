#!/usr/bin/env python3
"""Independent pandas/groupby reproduction of the multi-window tracker.

This path re-reads and verifies every raw archive member, computes per-symbol
rolling formation returns and forward outcomes with pandas shifts, then uses
cross-sectional groupby ranks. It does not import or call the primary builder.
"""
from __future__ import annotations
import argparse, csv, gzip, hashlib, io, json, math, zipfile
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
import numpy as np
import pandas as pd
from supertrend_overlay.independent_check import run_independent_overlay_check

EXPECTED_SHA = "eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de"
RUN_ID = "48133793141"
START_TS = 1609459200
SIGNAL_END_TS = 1796256000
FORMATION_WINDOWS = (1, 3, 5, 7, 14, 30)
FORWARD_HORIZONS = (1, 3, 5, 7, 14, 30)
BOOTSTRAP_BLOCK = 30
BOOTSTRAP_REPS = 5000
BOOTSTRAP_SEED = 20261216


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def eligible(row):
    return (int(row.get("futureType", 0)) == 1 and int(row.get("positionOpenType", 0)) in (2, 3)
            and int(row.get("state", 0)) == 0 and row.get("apiAllowed") is not False
            and bool(str(row.get("symbol", "")).strip()))


def bootstrap(values, rng):
    x = np.asarray([np.nan if v is None else float(v) for v in values], dtype=float)
    valid = x[np.isfinite(x)]
    if not len(valid):
        return {"n": 0, "mean": None, "median": None, "std": None,
                "q01": None, "q05": None, "q25": None, "q75": None, "q95": None, "q99": None,
                "min": None, "max": None, "lower_5pct_mean": None, "upper_5pct_mean": None,
                "ci95": [None, None], "p_two_sided": None, "positive_fraction": None}
    # Maintain one explicitly seeded random stream over the full fixed 36-cell
    # family; the order is L asc, then H asc, in both the primary and this path.
    n = len(x)
    n_blocks = int(math.ceil(n / BOOTSTRAP_BLOCK))
    samples = np.empty(BOOTSTRAP_REPS)
    offsets = np.arange(BOOTSTRAP_BLOCK, dtype=np.int64)
    for start in range(0, BOOTSTRAP_REPS, 500):
        stop = min(BOOTSTRAP_REPS, start + 500)
        starts = rng.integers(0, n, size=(stop-start, n_blocks), dtype=np.int64)
        ix = ((starts[:, :, None] + offsets[None, None, :]) % n).reshape(stop-start, -1)[:, :n]
        samples[start:stop] = np.nanmean(x[ix], axis=1)
    p = min(1.0, 2 * min(float(np.mean(samples <= 0)), float(np.mean(samples >= 0))))
    ordered = np.sort(valid); tail_n = max(1, int(math.ceil(len(ordered)*.05)))
    return {"n": int(len(valid)), "mean": float(valid.mean()), "median": float(np.median(valid)),
            "std": float(valid.std(ddof=1)) if len(valid)>1 else 0.0,
            "q01": float(np.quantile(valid,.01)), "q05": float(np.quantile(valid,.05)),
            "q25": float(np.quantile(valid,.25)), "q75": float(np.quantile(valid,.75)),
            "q95": float(np.quantile(valid,.95)), "q99": float(np.quantile(valid,.99)),
            "min": float(ordered[0]), "max": float(ordered[-1]),
            "lower_5pct_mean": float(ordered[:tail_n].mean()), "upper_5pct_mean": float(ordered[-tail_n:].mean()),
            "ci95": [float(v) for v in np.quantile(samples,[.025,.975])],
            "p_two_sided": p, "positive_fraction": float(np.mean(valid>0))}


def dist(values):
    x = np.asarray([np.nan if v is None else float(v) for v in values], dtype=float)
    x = x[np.isfinite(x)]
    if not len(x):
        return {"n": 0, "mean": None, "median": None, "std": None,
                "q01": None, "q05": None, "q25": None, "q75": None, "q95": None, "q99": None,
                "min": None, "max": None, "lower_5pct_mean": None, "upper_5pct_mean": None,
                "positive_fraction": None}
    ordered=np.sort(x); tail_n=max(1,int(math.ceil(len(ordered)*.05)))
    return {"n": int(len(x)), "mean": float(x.mean()), "median": float(np.median(x)),
            "std": float(x.std(ddof=1)) if len(x)>1 else 0.0,
            "q01": float(np.quantile(x,.01)), "q05": float(np.quantile(x,.05)),
            "q25": float(np.quantile(x,.25)), "q75": float(np.quantile(x,.75)),
            "q95": float(np.quantile(x,.95)), "q99": float(np.quantile(x,.99)),
            "min": float(ordered[0]), "max": float(ordered[-1]),
            "lower_5pct_mean": float(ordered[:tail_n].mean()), "upper_5pct_mean": float(ordered[-tail_n:].mean()),
            "positive_fraction": float(np.mean(x>0))}


def classify_independent(meta):
    # Match the event-ledger category definition: MEXC's descriptive concept/display fields.
    parts = []
    for key in ("typeLabel", "conceptPlate", "displayNameEn", "displayName"):
        value = meta.get(key)
        if value is None:
            continue
        if isinstance(value, (list, tuple, set)):
            parts.extend(str(item).lower() for item in value)
        else:
            parts.append(str(value).lower())
    value = " ".join(parts)
    groups = (
        ("crypto", ("crypto", "digital asset", "digital_asset", "trade-zone-mainly", "layer1", "layer 1", "layer2", "layer 2", "pow", "proof of work", "defi", "meme", "nft", "web3", "gaming", "depin", "infrastructure", "0fees")),
        ("equity", ("equity", "stock", "share", "etf")),
        ("index", ("index", "indices")),
        ("commodity", ("commodity", "commodities", "energy", "oil", "gas")),
        ("precious_metal", ("precious metal", "gold", "silver", "copper")),
        ("fx", ("forex", "foreign exchange", "fx")),
    )
    for category, markers in groups:
        if any(marker in value for marker in markers):
            return category
    return "unclassified"


def holm(ps):
    order=sorted(range(len(ps)),key=lambda i:ps[i]); out=[0.0]*len(ps); running=0.0
    for rank,idx in enumerate(order):
        running=max(running,min(1.0,(len(ps)-rank)*ps[idx]));out[idx]=running
    return out


def eq(a,b,tol=1e-10):
    empty_a = a is None or (isinstance(a,str) and a=="") or (isinstance(a,(float,np.floating)) and math.isnan(float(a)))
    empty_b = b is None or (isinstance(b,str) and b=="") or (isinstance(b,(float,np.floating)) and math.isnan(float(b)))
    if empty_a or empty_b:
        return empty_a and empty_b
    try: return math.isclose(float(a),float(b),rel_tol=0.0,abs_tol=tol)
    except (TypeError,ValueError): return str(a)==str(b)


def utc_iso(value):
    if value is None or not math.isfinite(float(value)):
        return ""
    return datetime.fromtimestamp(int(value),tz=timezone.utc).isoformat()


def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--archive",required=True,type=Path)
    ap.add_argument("--output-dir",required=True,type=Path)
    ap.add_argument("--legacy-ledger",type=Path,default=None,
                    help="optional prior one-day event ledger for exact compatibility comparison")
    args=ap.parse_args(); out=args.output_dir
    archive=args.archive.read_bytes()
    if sha256(archive)!=EXPECTED_SHA:
        raise SystemExit("independent checker: archive SHA mismatch")
    with zipfile.ZipFile(io.BytesIO(archive)) as zf:
        if zf.testzip() is not None:
            raise SystemExit("independent checker: ZIP CRC failure")
        manifest=json.loads(zf.read("manifest.json"))
        catalogue=json.loads(zf.read("raw/contract_detail.json"))["data"]
        coverage=list(csv.DictReader(io.StringIO(zf.read("coverage.csv").decode("utf-8"))))
        cov_by_symbol={r["symbol"]:r for r in coverage}
        eligible_rows=sorted([r for r in catalogue if eligible(r)],key=lambda r:r["symbol"])
        meta_by_symbol={str(r["symbol"]):r for r in eligible_rows}
        if str(manifest.get("run_id"))!=RUN_ID or manifest.get("execution_status")!="COMPLETED":
            raise SystemExit("independent checker: source run/status mismatch")
        if len(eligible_rows)!=1167 or len(catalogue)!=1180 or len(coverage)!=1180 or len(cov_by_symbol)!=1180:
            raise SystemExit("independent checker: source cohort/coverage mismatch")
        parts=[]; verified_candles=verified_funding=0
        total_candles=total_funding=cohort_candles=cohort_funding=0
        quarantine_total=0
        for name in zf.namelist():
            if name.startswith("quarantine/") and name.endswith(".jsonl"):
                quarantine_total += sum(bool(line.strip()) for line in zf.read(name).splitlines())
        if quarantine_total!=6:
            raise SystemExit("independent checker: quarantined OHLCV row count mismatch")
        for meta in sorted(catalogue,key=lambda x:str(x.get("symbol",""))):
            sym=str(meta.get("symbol","")); cov=cov_by_symbol[sym]
            cb=zf.read(cov["candle_file"]); fb=zf.read(cov["funding_file"])
            if sha256(cb)!=cov["candle_file_sha256"] or sha256(fb)!=cov["funding_file_sha256"]:
                raise SystemExit(f"independent checker: {sym} source hash mismatch")
            verified_candles+=1; verified_funding+=1
            candle_raw=gzip.decompress(cb); funding_raw=gzip.decompress(fb)
            candle_count=max(0,candle_raw.count(b"\n")-1)
            funding_count=max(0,funding_raw.count(b"\n")-1)
            if candle_count!=int(cov["candle_rows"]):
                raise SystemExit(f"independent checker: {sym} candle row count mismatch")
            if (funding_count!=int(cov["funding_rows"]) or funding_count!=int(cov["funding_total_count_reported"])
                    or cov["funding_count_reconciliation"]!="PASS" or int(cov["funding_duplicate_rows"])!=0):
                raise SystemExit(f"independent checker: {sym} funding reconciliation mismatch")
            total_candles+=candle_count; total_funding+=funding_count
            if not eligible(meta):
                continue
            cohort_candles+=candle_count; cohort_funding+=funding_count
            df=pd.read_csv(io.BytesIO(candle_raw))
            times=df["time"].to_numpy(dtype=np.int64)
            if (len(times)>1 and np.any(np.diff(times)<=0)) or np.any(times%86400!=0):
                raise SystemExit(f"independent checker: {sym} timestamps invalid")
            vals=df[["open","high","low","close","vol"]].to_numpy(dtype=float)
            op,hi,lo,cl,vol=vals.T
            valid=(np.isfinite(vals).all(axis=1)&(op>0)&(hi>0)&(lo>0)&(cl>0)&(vol>=0)
                   &(hi>=np.maximum.reduce([op,cl,lo]))&(lo<=np.minimum.reduce([op,cl,hi])))
            if not bool(np.all(valid)):
                raise SystemExit(f"independent checker: {sym} invalid sanitized OHLCV row")
            part=pd.DataFrame({"signal_ts":times,"symbol":sym,"open":op,"close":cl})
            # Formation and forward fields are built with independent per-symbol pandas shifts.
            for L in FORMATION_WINDOWS:
                prev=part["close"].shift(L)
                adjacent=(part["signal_ts"]-part["signal_ts"].shift(L))==(L*86400)
                form=part["close"]/prev-1.0
                part[f"form_{L}"]=form.where(adjacent & (part["signal_ts"]>=START_TS+L*86400)
                                               &(part["signal_ts"]<=SIGNAL_END_TS))
            for H in FORWARD_HORIZONS:
                part[f"fwd_{H}"]=part["open"].shift(-(H+1))/part["open"].shift(-1)-1.0
                part[f"entry_{H}"]=part["signal_ts"].shift(-1)
                part[f"exit_{H}"]=part["signal_ts"].shift(-(H+1))
            parts.append(part)
        if (total_candles,total_funding,cohort_candles,cohort_funding)!=(620033,1812557,619271,1808234):
            raise SystemExit("independent checker: archive-wide row totals mismatch")

    print("[independent] archive source verification complete",flush=True)
    tracker_dir=out
    primary_results=json.loads((tracker_dir/"RESULTS.json").read_text())
    if primary_results["source"]["zip_sha256"]!=EXPECTED_SHA:
        raise SystemExit("primary result source SHA does not match pinned archive")
    # The long-form panel is built once. Each formation window is then ranked
    # with pandas groupby/rank; this materially differs from the primary matrix path.
    panel=pd.concat(parts,ignore_index=True)
    panel.sort_values(["signal_ts","symbol"],kind="mergesort",inplace=True)
    independent_cells=[]; p_values=[]; p_keys=[]
    independent_selection_breakdowns={}
    identity_matches=formation_matches=forward_matches=timestamp_matches=0
    baseline_series=baseline_values=total_selections=selection_breakdowns_reproduced=0
    max_abs_difference=0.0
    rng=np.random.default_rng(BOOTSTRAP_SEED)

    def compare_num(label,a,b,tol=1e-10):
        nonlocal max_abs_difference
        if not eq(a,b,tol):
            raise SystemExit(f"independent checker: {label}: {a!r} != {b!r}")
        if a is not None and b is not None:
            try: max_abs_difference=max(max_abs_difference,abs(float(a)-float(b)))
            except (TypeError,ValueError): pass
    for L in FORMATION_WINDOWS:
        print(f"[independent] formation window {L}",flush=True)
        use=panel.loc[panel[f"form_{L}"].notna()].copy()
        by_date=use.groupby("signal_ts",sort=False,observed=True)
        use["breadth"]=by_date["symbol"].transform("size")
        use=use.loc[use["breadth"]>=20].copy()
        by_date=use.groupby("signal_ts",sort=False,observed=True)
        # Panel rows are already ordered by timestamp then symbol. rank(method=first)
        # breaks tied returns by symbol ascending, matching the preregistered rule.
        use["rank"]=by_date[f"form_{L}"].rank(method="first")
        use["max_return"]=by_date[f"form_{L}"].transform("max")
        use["min_return"]=by_date[f"form_{L}"].transform("min")
        n=use["breadth"].to_numpy(dtype=np.int64)
        rank=use["rank"].to_numpy(dtype=float)
        use["q_decile"]=np.maximum(1,np.ceil(n*.10).astype(np.int64))
        use["mid_start"]=np.floor(n*.40).astype(np.int64)
        use["mid_end"]=np.ceil(n*.60).astype(np.int64)
        winners=use.loc[use[f"form_{L}"].eq(use["max_return"])].drop_duplicates("signal_ts",keep="first")
        losers=use.loc[use[f"form_{L}"].eq(use["min_return"])].drop_duplicates("signal_ts",keep="first")
        dates=winners[["signal_ts","symbol",f"form_{L}"]].merge(
            losers[["signal_ts","symbol",f"form_{L}"]],on="signal_ts",suffixes=("_gainer","_loser"),validate="one_to_one")
        grouped=use.groupby("signal_ts",sort=False,observed=True)
        date_meta=grouped.agg(rankable_breadth=("symbol","size"),max_return=(f"form_{L}","max"),min_return=(f"form_{L}","min"))
        top_ties=use.loc[use[f"form_{L}"].eq(use["max_return"])].groupby("signal_ts",sort=False).size()
        bottom_ties=use.loc[use[f"form_{L}"].eq(use["min_return"])].groupby("signal_ts",sort=False).size()
        dates=dates.join(date_meta[["rankable_breadth"]],on="signal_ts")
        dates=dates.join(top_ties.rename("top_tie_count"),on="signal_ts")
        dates=dates.join(bottom_ties.rename("bottom_tie_count"),on="signal_ts")
        bucket_means={}
        for H in FORWARD_HORIZONS:
            f=f"fwd_{H}"
            bucket_specs={
                "cohort":use,
                "bottom_decile":use.loc[use["rank"]<=use["q_decile"]],
                "top_decile":use.loc[use["rank"]>(use["breadth"]-use["q_decile"])],
                "middle_40_60":use.loc[(use["rank"]>use["mid_start"])&(use["rank"]<=use["mid_end"])],
            }
            for base,bdf in bucket_specs.items():
                bucket_means[f"{base}_h{H}"]=bdf.groupby("signal_ts",sort=False,observed=True)[f].mean()
        for name,df_side in (("gainer",winners),("loser",losers)):
            keep=["signal_ts"]+[f"fwd_{H}" for H in FORWARD_HORIZONS]+[f"entry_{H}" for H in FORWARD_HORIZONS]+[f"exit_{H}" for H in FORWARD_HORIZONS]
            dates=dates.merge(df_side[keep].rename(columns={c:f"{name}_{c}" for c in keep if c!="signal_ts"}),
                              on="signal_ts",validate="one_to_one")
        for key,series in bucket_means.items():
            dates=dates.join(series.rename(key),on="signal_ts")
        dates.sort_values("signal_ts",inplace=True)
        independent_selection_breakdowns[str(L)]={}
        for side, symbol_col in (("gainer","symbol_gainer"),("loser","symbol_loser")):
            selected=[str(x) for x in dates[symbol_col].tolist()]
            symbol_counts=Counter(selected)
            ranked_symbols=sorted(symbol_counts.items(),key=lambda item:(-item[1],item[0]))
            dim_counts={}
            for dim in ("category","typeLabel","quoteCoin","settleCoin"):
                values=[]
                for symbol in selected:
                    meta=meta_by_symbol[symbol]
                    if dim=="category":
                        values.append(classify_independent(meta))
                    else:
                        values.append(str(meta.get(dim) or "UNKNOWN"))
                dim_counts[dim]=dict(sorted(Counter(values).items()))
            top1_n=ranked_symbols[0][1] if ranked_symbols else 0
            top10_n=sum(count for _,count in ranked_symbols[:10])
            actual={"events":len(selected),"unique_symbols":len(symbol_counts),
                "top1_symbol":ranked_symbols[0][0] if ranked_symbols else None,
                "top1_events":top1_n,"top1_event_share":top1_n/len(selected) if selected else None,
                "top10_events":top10_n,"top10_event_share":top10_n/len(selected) if selected else None,
                "top10_symbols":[{"symbol":symbol,"events":count} for symbol,count in ranked_symbols[:10]],
                "breakdowns":dim_counts}
            independent_selection_breakdowns[str(L)][side]=actual
            expected=primary_results["selection_breakdowns"][str(L)][side]
            if actual!=expected:
                raise SystemExit(f"L={L} {side} breakdown mismatch; independent={json.dumps(actual,sort_keys=True)}; primary={json.dumps(expected,sort_keys=True)}")
            selection_breakdowns_reproduced+=1
        primary_path=tracker_dir/f"EVENT_LEDGER_L{L:02d}.csv"
        with primary_path.open(newline="",encoding="utf-8") as handle:
            primary_rows={int(r["signal_ts"]):r for r in csv.DictReader(handle)}
        if len(dates)!=len(primary_rows):
            raise SystemExit(f"L={L} independent event/date count mismatch {len(dates)} != {len(primary_rows)}")
        print(f"[independent] selection groups {L}: {len(dates)}",flush=True)
        gain_by_h={H:[] for H in FORWARD_HORIZONS}; lose_by_h={H:[] for H in FORWARD_HORIZONS}
        baseline_date_series={key:[] for key in bucket_means}
        split_counts={"development": [0,0],"validation":[0,0],"later_exploratory_not_untouched":[0,0]}
        for row in dates.itertuples(index=False):
            key=int(row.signal_ts); pr=primary_rows.get(key)
            if pr is None: raise SystemExit(f"L={L} missing primary event {key}")
            gsym=row.symbol_gainer; lsym=row.symbol_loser
            if gsym!=pr["top_gainer_symbol"] or lsym!=pr["top_loser_symbol"]:
                raise SystemExit(f"L={L} selected identity mismatch at {key}")
            identity_matches+=1
            gret=float(getattr(row,f"form_{L}_gainer")); lret=float(getattr(row,f"form_{L}_loser"))
            compare_num(f"L={L} gainer formation {key}",gret,pr["top_gainer_formation_return"])
            compare_num(f"L={L} loser formation {key}",lret,pr["top_loser_formation_return"])
            compare_num(f"L={L} breadth {key}",row.rankable_breadth,pr["rankable_breadth"],tol=0)
            compare_num(f"L={L} winner ties {key}",row.top_tie_count,pr["top_tie_count"],tol=0)
            compare_num(f"L={L} loser ties {key}",row.bottom_tie_count,pr["bottom_tie_count"],tol=0)
            compare_num(f"L={L} return gap {key}",gret-lret,pr["formation_return_gap"])
            formation_matches+=1
            event_date=datetime.fromtimestamp(key,tz=timezone.utc).date().isoformat()
            for split,(d0,d1) in {"development":("2021-01-01","2023-12-02"),
                                  "validation":("2024-01-31","2024-12-02"),
                                  "later_exploratory_not_untouched":("2025-01-31","2026-12-03")}.items():
                if d0<=event_date<=d1:
                    split_counts[split][0]+=1
                    ge=getattr(row,"gainer_exit_30"); le=getattr(row,"loser_exit_30")
                    if (math.isfinite(float(ge)) and math.isfinite(float(le))
                            and utc_iso(ge)[:10]<=d1 and utc_iso(le)[:10]<=d1):
                        split_counts[split][1]+=1
            for H in FORWARD_HORIZONS:
                gr=getattr(row,f"gainer_fwd_{H}"); lr=getattr(row,f"loser_fwd_{H}")
                gr=None if not math.isfinite(float(gr)) else float(gr)
                lr=None if not math.isfinite(float(lr)) else float(lr)
                for side,val in (("gainer",gr),("loser",lr)):
                    compare_num(f"L={L} H={H} {side} return {key}",val,pr[f"{side}_h{H}_return"])
                    forward_matches+=1
                    entry=getattr(row,f"{side}_entry_{H}"); exit_=getattr(row,f"{side}_exit_{H}")
                    en=utc_iso(entry) if val is not None and math.isfinite(float(entry)) else ""
                    ex=utc_iso(exit_) if val is not None and math.isfinite(float(exit_)) else ""
                    if en!=pr[f"{side}_h{H}_entry_utc"] or ex!=pr[f"{side}_h{H}_exit_utc"]:
                        raise SystemExit(f"L={L} H={H} {side} timestamp mismatch at {key}")
                    timestamp_matches+=1
                gain_by_h[H].append(gr); lose_by_h[H].append(lr)
                for base in ("cohort","top_decile","bottom_decile","middle_40_60"):
                    val=getattr(row,f"{base}_h{H}")
                    val=None if not math.isfinite(float(val)) else float(val)
                    compare_num(f"L={L} H={H} {base} baseline {key}",val,pr[f"{base}_h{H}_mean"])
                    baseline_values+=1
                    baseline_date_series[f"{base}_h{H}"].append(val)
        total_selections+=len(dates)
        print(f"[independent] selected paths matched {L}",flush=True)
        for split,vals in split_counts.items():
            expected=primary_results["sample"]["splits_30_interval_purge"][str(L)][split]
            compare_num(f"L={L} {split} before purge",vals[0],expected["before_purge"],tol=0)
            compare_num(f"L={L} {split} after purge",vals[1],expected["after_30_interval_endpoint_purge"],tol=0)

        for H in FORWARD_HORIZONS:
            gain=gain_by_h[H]; lose=lose_by_h[H]
            spreads=[None if a is None or b is None else a-b for a,b in zip(gain,lose)]
            gstats=dist(gain); lstats=dist(lose); sstats=bootstrap(spreads,rng)
            primary_cell=primary_results["results"][str(L)][str(H)]
            for name,stats,primary_stats in (("gainer",gstats,primary_cell["gainer"]),
                                             ("loser",lstats,primary_cell["loser"])):
                for metric in ("n","mean","median","std","q01","q05","q25","q75","q95","q99","min","max","lower_5pct_mean","upper_5pct_mean","positive_fraction"):
                    compare_num(f"L={L} H={H} {name} {metric}",stats.get(metric),primary_stats.get(metric))
            for metric in ("n","mean","median","std","q01","q05","q25","q75","q95","q99","min","max","lower_5pct_mean","upper_5pct_mean","positive_fraction"):
                compare_num(f"L={L} H={H} spread {metric}",sstats.get(metric),primary_cell["spread"].get(metric))
            for j,metric in enumerate(("ci95_low","ci95_high")):
                compare_num(f"L={L} H={H} spread {metric}",sstats["ci95"][j],primary_cell["spread"]["ci95"][j])
            compare_num(f"L={L} H={H} spread p",sstats["p_two_sided"],primary_cell["spread"]["p_two_sided"],tol=1e-12)
            base_stats={}
            for base in ("cohort","top_decile","bottom_decile","middle_40_60"):
                vals=[v for v in baseline_date_series[f"{base}_h{H}"] if v is not None]
                base_stats[base]=float(np.mean(vals)) if vals else None
                compare_num(f"L={L} H={H} {base} aggregate",base_stats[base],primary_cell["baselines"][base]["mean"])
                baseline_series+=1
            p_values.append(float(sstats["p_two_sided"])); p_keys.append((L,H))
            independent_cells.append({"formation_window":L,"forward_horizon":H,"paired_n":sstats["n"],
                "gainer_mean":gstats["mean"],"loser_mean":lstats["mean"],"spread_mean":sstats["mean"],
                "spread_median":sstats["median"],"spread_ci95":sstats["ci95"],
                "spread_q01":sstats["q01"],"spread_q99":sstats["q99"],
                "spread_lower_5pct_mean":sstats["lower_5pct_mean"],
                "spread_upper_5pct_mean":sstats["upper_5pct_mean"],
                "spread_bootstrap_p":sstats["p_two_sided"],"baselines":base_stats})

    adjusted=holm(p_values)
    for (L,H),adj in zip(p_keys,adjusted):
        cell=next(x for x in independent_cells if x["formation_window"]==L and x["forward_horizon"]==H)
        cell["spread_holm_adjusted_p"]=adj
        compare_num(f"L={L} H={H} Holm correction",adj,primary_results["results"][str(L)][str(H)]["spread"]["holm_adjusted_p"],tol=1e-12)

    tracker_max_abs_difference=max_abs_difference
    legacy_matches=0
    if args.legacy_ledger:
        primary_l1=tracker_dir/"EVENT_LEDGER_L01.csv"
        with primary_l1.open(newline="",encoding="utf-8") as f:
            primary_one={r["signal_date"]:r for r in csv.DictReader(f)}
        with args.legacy_ledger.open(newline="",encoding="utf-8") as f:
            legacy={r["signal_date"]:r for r in csv.DictReader(f)}
        if len(primary_one)!=len(legacy):
            raise SystemExit("one-day compatibility mismatch: date count")
        for date,cur in primary_one.items():
            old=legacy.get(date)
            if old is None: raise SystemExit(f"one-day compatibility missing date {date}")
            pairs=(("top_gainer_symbol","winner_symbol"),("top_loser_symbol","loser_symbol"),
                   ("top_gainer_formation_return","winner_signal_return"),
                   ("top_loser_formation_return","loser_signal_return"),
                   ("rankable_breadth","breadth"),("top_tie_count","winner_ties"),
                   ("bottom_tie_count","loser_ties"),("formation_return_gap","extreme_return_gap"))
            for a,b in pairs:
                if a in ("top_gainer_symbol","top_loser_symbol","rankable_breadth","top_tie_count","bottom_tie_count"):
                    if str(cur[a])!=str(old[b]):
                        raise SystemExit(f"legacy compatibility {date} {a} mismatch")
                else:
                    compare_num(f"legacy compatibility {date} {a}",cur[a],old[b],tol=1e-8)
            for H in (1,3,5,7,14,30):
                for side,oldside in (("gainer","winner"),("loser","loser")):
                    compare_num(f"legacy compatibility {date} {side} H{H}",
                                cur[f"{side}_h{H}_return"],old[f"{oldside}_h{H}_return"],tol=1e-8)
                    for suffix in ("entry","exit"):
                        current=cur[f"{side}_h{H}_{suffix}_utc"]
                        old_ts=old[f"{oldside}_h{H}_{suffix}_ts"]
                        current_ts=int(datetime.fromisoformat(current).timestamp()) if current else ""
                        if str(current_ts)!=str(old_ts):
                            raise SystemExit(f"legacy compatibility {date} {side} H{H} {suffix} timestamp mismatch")
            legacy_matches+=1

    supertrend_overlay_check = run_independent_overlay_check(args.archive, tracker_dir)
    result={"status":"PASS","claim_class":"independent_raw_archive_reproduction_not_trading_alpha",
        "archive_sha256":EXPECTED_SHA,"catalogue_records":len(catalogue),"coverage_records":len(coverage),
        "eligible_members":len(eligible_rows),"candle_members_rehashed":verified_candles,
        "funding_members_rehashed":verified_funding,"all_candle_rows":total_candles,
        "all_funding_rows":total_funding,"event_selections_reproduced":total_selections,
        "identity_matches":identity_matches,"formation_return_matches":formation_matches,
        "selected_forward_return_matches":forward_matches,"entry_exit_timestamp_matches":timestamp_matches,
        "date_level_baseline_series":baseline_series,"date_level_baseline_values":baseline_values,
        "full_36_cell_summary_matches":len(independent_cells),"max_absolute_summary_difference":tracker_max_abs_difference,
        "legacy_one_day_compatibility_rows":legacy_matches,
        "selection_breakdowns_reproduced":selection_breakdowns_reproduced,
        "selection_breakdowns":independent_selection_breakdowns,"results":independent_cells,
        "supertrend_overlay":supertrend_overlay_check}
    (tracker_dir/"INDEPENDENT_CHECK.json").write_text(json.dumps(result,indent=2,sort_keys=True)+"\n")
    print("PASS: independent pandas/groupby raw-archive reproduction")
    print(f"Selections: {total_selections}; selected forward returns: {forward_matches}; baseline values: {baseline_values}")
    print(f"All {len(independent_cells)} summary cells reproduced; legacy one-day rows: {legacy_matches}.")
    return 0


if __name__=="__main__":
    raise SystemExit(main())
