#!/usr/bin/env python3
"""Chronological OOS replay of fixed-quantity and intrablock rebalance cadences.

Validation follow-up: this script is executed by the main-branch workflow.

The OOS boundary is 2025-01-01 UTC. Signals use trailing completed daily
returns only; each cadence is replayed from the same OOS start and source archive.
"""
from __future__ import annotations
import argparse, csv, hashlib, json, math, sys
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent
BASE_DIR = HERE.parent / "20261218-sortino-spread-matrix"
FREQ_DIR = HERE.parent / "20261219-sortino-rebalance-frequency"
sys.path.insert(0, str(BASE_DIR))
sys.path.insert(0, str(FREQ_DIR))
import sortino_spread_matrix as base
import rebalance_frequency_experiment as freq

ARCHIVE_SHA256 = "eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de"
OOS_START_EPOCH = 1735689600
FIRST_EPOCH = 1609459200
CENTRES = ((290,262),(38,306),(61,198),(66,200),(39,305),(39,306))
CADENCES = (0,3,14,30)

def finite(x):
    return x is not None and math.isfinite(float(x))

def summarize_neighbourhood(rows):
    vals = [r for r in rows if r["status"] in ("COMPUTED","COMPUTED_PARTIAL") and finite(r["sortino"])]
    def stats(field):
        x=[float(r[field]) for r in vals if finite(r.get(field))]
        return {"mean":float(np.mean(x)) if x else None,
                "median":float(np.median(x)) if x else None,
                "minimum":float(np.min(x)) if x else None,
                "maximum":float(np.max(x)) if x else None}
    return {
        "computed_cells":len(vals),"expected_cells":9,
        "positive_sortino_cells":sum(float(r["sortino"])>0 for r in vals),
        "sortino":stats("sortino"),"cagr":stats("cagr"),
        "cumulative_return":stats("cumulative_return"),
        "annualized_volatility":stats("annualized_volatility"),
        "max_drawdown":stats("max_drawdown"),
    }

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--archive",type=Path,required=True)
    ap.add_argument("--output-dir",type=Path,required=True)
    args=ap.parse_args()
    digest=hashlib.sha256(args.archive.read_bytes()).hexdigest()
    if digest != ARCHIVE_SHA256:
        raise ValueError(f"pinned archive SHA-256 mismatch: {digest}")
    symbols,instruments,opens,closes,meta=base.load_archive(args.archive)
    inverse=meta["inverse_mask"]
    returns=base._returns(closes,inverse)
    prefixes=base._prepare_prefixes(returns)
    oos_start=(OOS_START_EPOCH-FIRST_EPOCH)//base.DAY_SECONDS
    first=base.FIRST_SIGNAL_INDEX
    n_days=opens.shape[1]
    if oos_start<=first or n_days-oos_start<365:
        raise RuntimeError("Insufficient strictly chronological OOS window")
    offset=oos_start-first
    cells=set()
    for lb,hp in CENTRES:
        for l in range(max(1,lb-1),min(366,lb+1)+1):
            for h in range(max(1,hp-1),min(366,hp+1)+1):
                cells.add((l,h))
    rows=[]
    cache={}
    for lookback in sorted({p[0] for p in cells}):
        sig=base._signal_for_lookback(lookback,returns,symbols,first,prefixes)
        dates,li,si,lv,sv,ls,ss=sig
        cache[lookback]=(dates[offset:],li[offset:],si[offset:],lv[offset:],sv[offset:])
    for lookback,holding in sorted(cells):
        dates,li,si,lv,sv=cache[lookback]
        for cadence in CADENCES:
            (daily,turnover_daily,valid_blocks,invalid_blocks,no_signal,zero_vol,
             entry_missing,scheduled,events,turnover,max_turnover,stopped_gap,
             exhausted,stop_index,observed)=freq._simulate_frequency_kernel(
                holding,cadence,li,si,lv,sv,opens,inverse,oos_start,n_days)
            metrics=base._metrics(daily)
            scheduled_days=max(0,n_days-oos_start-2)
            coverage=observed/scheduled_days if scheduled_days else 0.0
            if exhausted and observed>=365 and valid_blocks>=1: status="NAV_EXHAUSTED"
            elif stopped_gap and observed>=365 and valid_blocks>=1: status="COMPUTED_PARTIAL"
            elif observed<365 or valid_blocks<1 or metrics["sortino"] is None: status="INSUFFICIENT_HISTORY_OR_COVERAGE"
            elif stopped_gap: status="INSUFFICIENT_HISTORY_OR_GAP"
            else: status="COMPUTED"
            rows.append({
                "lookback_days":lookback,"holding_period_days":holding,
                "frequency_days":cadence,"status":status,
                **metrics,"valid_daily_observations":observed,
                "valid_holding_blocks":int(valid_blocks),
                "invalid_holding_blocks":int(invalid_blocks),
                "scheduled_holding_blocks":int(scheduled),
                "intrablock_rebalance_events":int(events),
                "gross_rebalance_turnover_to_nav":float(turnover),
                "mean_gross_turnover_per_rebalance":float(turnover/events) if events else 0.0,
                "max_gross_turnover_per_rebalance":float(max_turnover),
                "calendar_daily_coverage":coverage,"nav_exhausted":bool(exhausted),
                "stopped_due_data_gap":bool(stopped_gap),"stop_index":int(stop_index) if stop_index>=0 else None,
            })
    rowmap={(r["lookback_days"],r["holding_period_days"],r["frequency_days"]):r for r in rows}
    for r in rows:
        r["neighbourhood_centres"]=";".join(f"{a}/{b}" for a,b in CENTRES
            if abs(r["lookback_days"]-a)<=1 and abs(r["holding_period_days"]-b)<=1)
        r["is_centre"]=any((r["lookback_days"],r["holding_period_days"])==(a,b) for a,b in CENTRES)
    args.output_dir.mkdir(parents=True,exist_ok=True)
    fields=list(rows[0])
    with (args.output_dir/"OOS_REBALANCE_NEIGHBOURHOODS.csv").open("w",newline="",encoding="utf-8") as f:
        w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(rows)
    summaries=[]
    for cadence in CADENCES:
        for centre in CENTRES:
            neighbourhood=[rowmap[(l,h,cadence)]
                for l in range(max(1,centre[0]-1),min(366,centre[0]+1)+1)
                for h in range(max(1,centre[1]-1),min(366,centre[1]+1)+1)]
            centre_row=rowmap[(centre[0],centre[1],cadence)]
            summaries.append({
                "frequency_days":cadence,"centre":f"{centre[0]}/{centre[1]}",
                "centre_metrics":centre_row,
                "neighbourhood":summarize_neighbourhood(neighbourhood),
                "neighbours_excluding_centre":summarize_neighbourhood(
                    [r for r in neighbourhood if (r["lookback_days"],r["holding_period_days"]) != centre]),
            })
    report={
        "validation":"PASS" if len(rows)==len(cells)*len(CADENCES) and all(len([rowmap[(l,h,c)] for l in range(max(1,a-1),min(366,a+1)+1) for h in range(max(1,b-1),min(366,b+1)+1)])==9 for a,b in CENTRES for c in CADENCES) else "FAIL",
        "experiment":"expanded chronological OOS neighbourhood robustness for top six Sortino-ranked rows",
        "archive_sha256":digest,"verified_perpetuals":meta["verified_candle_members"],
        "training_period":{"end":"2024-12-31"},
        "oos_period":{"signal_start":"2025-01-01","first_return":"2025-01-03","end":meta["date_end_utc"]},
        "oos_start_index":oos_start,"cadences_days":list(CADENCES),
        "centres":[f"{a}/{b}" for a,b in CENTRES],
        "top_six_unique_centres":["39/305","38/306","39/306"],
        "top_six_mapping":{"ranks_1_to_4":"39/305 (cadences 14, 30, 3, 0)","rank_5":"38/306 (cadence 0)","rank_6":"39/306 (cadence 0)"},
        "unique_parameter_pairs":len(cells),"rows":len(rows),
        "costs":"GROSS; funding, fees, spread, slippage and market impact are not modeled. Gross rebalance turnover is reported for later cost sensitivity.",
        "method":"Signals and selected pair are frozen within each scheduled holding block; entries at next daily open; weights inverse-vol at entry; rebalance cadence resets weights at intervening daily opens; no rebalance at block expiry. Identical archive, signal formation and OOS boundary across all cadences.",
        "frequency_neighbourhood_summaries":summaries,
        "warning":"These are OOS results for a small, previously examined candidate set, not a pristine confirmatory holdout. Candidate selection and centre choices informed by prior ranking; multiple testing and data reuse remain. No trading costs or funding are deducted.",
        "outputs":["OOS_REBALANCE_NEIGHBOURHOODS.csv"]
    }
    (args.output_dir/"OOS_REBALANCE_QA.json").write_text(json.dumps(report,indent=2,sort_keys=True,allow_nan=False)+"\n")
    md=["# Chronological OOS rebalance cadence neighbourhoods","",
        f"- OOS: {report['oos_period']['signal_start']} signals; first return {report['oos_period']['first_return']}; through {report['oos_period']['end']}.",
        f"- Unique parameter pairs: {len(cells)}; cadence rows: {len(rows)}.",
        "- Metrics are gross of fees, funding, spread and slippage.","",
        "| Cadence | Centre | Centre Sortino | CAGR | Cum. return | Volatility | Max DD | Neighbour Sortino median / min | Computed / 9 |",
        "|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for s in summaries:
        c=s["centre_metrics"]; n=s["neighbourhood"]
        def p(v): return "—" if not finite(v) else f"{float(v):.3%}"
        def q(v): return "—" if not finite(v) else f"{float(v):.3f}"
        md.append(f"| {s['frequency_days']}d | {s['centre']} | {q(c['sortino'])} | {p(c['cagr'])} | {p(c['cumulative_return'])} | {p(c['annualized_volatility'])} | {p(c['max_drawdown'])} | {q(n['sortino']['median'])} / {q(n['sortino']['minimum'])} | {n['computed_cells']}/9 |")
    md += ["","## Interpretation limits","",report["warning"],report["costs"],""]
    (args.output_dir/"OOS_REBALANCE_RESULTS.md").write_text("\n".join(md),encoding="utf-8")
    if report["validation"]!="PASS": raise SystemExit(1)
    print(json.dumps({"validation":report["validation"],"rows":len(rows),"unique_parameter_pairs":len(cells),"summaries":summaries},indent=2,allow_nan=False))

if __name__=="__main__": main()
