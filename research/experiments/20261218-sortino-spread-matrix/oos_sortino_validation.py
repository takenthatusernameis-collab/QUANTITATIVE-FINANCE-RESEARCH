#!/usr/bin/env python3
"""Chronological OOS evaluation of all 366x366 Sortino-spread configurations.

Training window ends 2024-12-31. OOS evaluation begins 2025-01-01 and runs
through the last verified source date. Every signal uses trailing completed
returns only; each OOS path starts flat and selects at its first OOS signal.
"""
from __future__ import annotations
import argparse, csv, json, math
from pathlib import Path
import numpy as np
import sortino_spread_matrix as engine

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--archive",type=Path,required=True)
    ap.add_argument("--output-dir",type=Path,required=True)
    a=ap.parse_args()
    root=a.output_dir
    symbols,instruments,opens,closes,meta=engine.load_archive(a.archive)
    inverse=meta["inverse_mask"]
    returns=engine._returns(closes,inverse)
    prefixes=engine._prepare_prefixes(returns)
    first=engine.FIRST_SIGNAL_INDEX
    # 2025-01-01 UTC: all formation data precedes this date.
    first_epoch=1609459200
    oos_start=(1735689600-first_epoch)//engine.DAY_SECONDS
    n_days=opens.shape[1]
    if oos_start<=first or n_days-oos_start<365:
        raise RuntimeError("Insufficient strictly chronological OOS window")
    rows=[]
    for lookback in range(1,367):
        sig=engine._signal_for_lookback(lookback,returns,symbols,first,prefixes)
        dates,li,si,lv,sv,ls,ss=sig
        offset=oos_start-first
        dates_oos=dates[offset:]
        args=(dates_oos,li[offset:],si[offset:],lv[offset:],sv[offset:],
              ls[offset:],ss[offset:],opens,inverse,symbols,oos_start,n_days)
        for holding in range(1,367):
            train,train_curve=engine._simulate_holding_period(
                holding,dates,li,si,lv,sv,ls,ss,opens,inverse,symbols,first,oos_start)
            oos,oos_curve=engine._simulate_holding_period(holding,*args)
            rows.append({
                "lookback_days":lookback,"holding_period_days":holding,
                "training_status":train["status"],
                "training_sortino":train["sortino"],
                "training_cagr":train["cagr"],
                "training_annualized_volatility":train["annualized_volatility"],
                "training_cumulative_return":train["cumulative_return"],
                "training_observations":train["valid_daily_observations"],
                "oos_status":oos["status"],
                "oos_geometric_sortino":oos["sortino"],
                "oos_arithmetic_sortino_diagnostic":oos["arithmetic_sortino_diagnostic"],
                "oos_cagr":oos["cagr"],
                "oos_annualized_volatility":oos["annualized_volatility"],
                "oos_cumulative_return":oos["cumulative_return"],
                "oos_max_drawdown":oos["max_drawdown"],
                "oos_win_rate":oos["win_rate"],
                "oos_observations":oos["valid_daily_observations"],
                "oos_valid_blocks":oos["valid_holding_blocks"],
                "oos_coverage":oos["calendar_daily_coverage"],
                "oos_nav_exhausted":oos["nav_exhausted"],
            })
    def num(x):
        return x if x is not None and math.isfinite(float(x)) else float("-inf")
    rows.sort(key=lambda r:(num(r["oos_geometric_sortino"]),num(r["oos_cagr"])),reverse=True)
    for i,r in enumerate(rows,1): r["oos_rank_all"]=i
    eligible=[r for r in rows if r["oos_status"] in ("COMPUTED","COMPUTED_PARTIAL")
              and r["oos_observations"]>=365 and r["oos_coverage"]>=0.80
              and r["oos_valid_blocks"]>=1 and r["oos_geometric_sortino"] is not None
              and math.isfinite(float(r["oos_geometric_sortino"]))]
    eligible.sort(key=lambda r:(num(r["oos_geometric_sortino"]),num(r["oos_cagr"])),reverse=True)
    ranks={(r["lookback_days"],r["holding_period_days"]):i for i,r in enumerate(eligible,1)}
    for r in rows: r["oos_rank_evidence_eligible"]=ranks.get((r["lookback_days"],r["holding_period_days"]))
    cols=list(rows[0])
    out=root/"OOS_GRID_RESULTS.csv"
    with out.open("w",newline="",encoding="utf-8") as f:
        w=csv.DictWriter(f,fieldnames=cols); w.writeheader(); w.writerows(rows)
    top=eligible[:100]
    with (root/"OOS_TOP_100_ELIGIBLE.csv").open("w",newline="",encoding="utf-8") as f:
        w=csv.DictWriter(f,fieldnames=cols); w.writeheader(); w.writerows(top)
    # OOS Sortino matrix, indexed by lookback rows and holding-period columns.
    matrix=np.full((366,366),np.nan)
    for r in rows:
        v=r["oos_geometric_sortino"]
        if v is not None and math.isfinite(float(v)):
            matrix[r["lookback_days"]-1,r["holding_period_days"]-1]=float(v)
    with (root/"OOS_SORTINO_MATRIX.csv").open("w",newline="",encoding="utf-8") as f:
        w=csv.writer(f); w.writerow(["lookback_days"]+list(range(1,367)))
        for i in range(366): w.writerow([i+1]+[("" if not math.isfinite(x) else f"{x:.12g}") for x in matrix[i]])
    # Freeze parameter selection using training data only; never choose the
    # final strategy by maximizing the holdout results.
    training_eligible=[r for r in rows
        if r["training_status"]=="COMPUTED"
        and r["training_observations"]>=365
        and r["training_sortino"] is not None
        and math.isfinite(float(r["training_sortino"]))]
    training_eligible.sort(key=lambda r:(num(r["training_sortino"]),num(r["training_cagr"])),reverse=True)
    for i,r in enumerate(training_eligible,1): r["training_rank"]=i
    selected=training_eligible[:100]
    selected.sort(key=lambda r:(num(r["oos_geometric_sortino"]),num(r["oos_cagr"])),reverse=True)
    for i,r in enumerate(selected,1): r["oos_rank_within_training_top100"]=i
    selected_cols=list(rows[0])+["training_rank","oos_rank_within_training_top100"]
    with (root/"TRAINING_SELECTED_OOS_TOP_100.csv").open("w",newline="",encoding="utf-8") as f:
        w=csv.DictWriter(f,fieldnames=selected_cols); w.writeheader()
        for r in selected:
            w.writerow({**r,"training_rank":r["training_rank"],
                "oos_rank_within_training_top100":r["oos_rank_within_training_top100"]})
    roi_vol=[]
    for r in selected:
        vol=r["oos_annualized_volatility"]
        roi=r["oos_cumulative_return"]
        r["oos_roi_vol_ratio"]=(float(roi)/float(vol)
            if roi is not None and vol is not None and math.isfinite(float(roi))
            and math.isfinite(float(vol)) and float(vol)>0 else None)
        if r["oos_status"] in ("COMPUTED","COMPUTED_PARTIAL") and r["oos_observations"]>=365 and r["oos_coverage"]>=0.80 and r["oos_valid_blocks"]>=1 and r["oos_roi_vol_ratio"] is not None:
            roi_vol.append(r)
    roi_vol.sort(key=lambda r:(num(r["oos_roi_vol_ratio"]),num(r["oos_cumulative_return"])),reverse=True)
    for i,r in enumerate(roi_vol,1): r["oos_roi_vol_rank"]=i
    roi_cols=list(rows[0])+["training_rank","oos_roi_vol_ratio","oos_roi_vol_rank"]
    with (root/"TRAINING_SELECTED_OOS_TOP_100_ROI_VOL.csv").open("w",newline="",encoding="utf-8") as f:
        w=csv.DictWriter(f,fieldnames=roi_cols,extrasaction="ignore"); w.writeheader()
        for r in roi_vol:
            w.writerow({**r,"training_rank":r["training_rank"],
                "oos_roi_vol_ratio":r["oos_roi_vol_ratio"],"oos_roi_vol_rank":r["oos_roi_vol_rank"]})
    best=selected[0] if selected else None
    best_roi_vol=roi_vol[0] if roi_vol else None
    best_training=training_eligible[0] if training_eligible else None
    prior=next((r for r in rows if r["lookback_days"]==2 and r["holding_period_days"]==267),None)
    report={
      "validation":"PASS" if len(rows)==133956 and best is not None else "FAIL",
      "grid_rows":len(rows),"unique_parameter_pairs":len({(r["lookback_days"],r["holding_period_days"]) for r in rows}),
      "training_period":{"start":"2022-01-04","end":"2024-12-31"},
      "oos_period":{"signal_start":"2025-01-01","first_return":"2025-01-03","end":meta["date_end_utc"]},
      "oos_days_available":n_days-oos_start,
      "archive_sha256":meta["archive_sha256"],"verified_perpetuals":meta["verified_candle_members"],
      "eligibility_rule":"COMPUTED/COMPUTED_PARTIAL, >=365 OOS daily observations, >=80% calendar coverage, >=1 valid holding block",
      "oos_descriptive_eligible_count":len(eligible),
      "training_eligible_count":len(training_eligible),
      "best_training_selected_oos":best,
      "best_training_selected_roi_vol":best_roi_vol,
      "best_training_selected_candidate":best_training,
      "prior_full_sample_winner_oos":prior,
      "protocol":"Select top 100 configurations by training geometric Sortino (training COMPUTED and >=365 daily observations), freeze parameters, then rank those 100 by OOS geometric Sortino. OOS-only full-grid ranking is descriptive and not used for selection.",
      "warning":"The 2025-01-03 to 2026-12-08 holdout evaluates a training-selected top-100 shortlist. Choosing the best of those 100 by OOS score still incurs shortlist multiple-testing bias; treat it as screening, not a pristine confirmatory estimate. A later untouched holdout or nested walk-forward is needed for confirmation.",
      "files":["OOS_GRID_RESULTS.csv","OOS_TOP_100_ELIGIBLE.csv","OOS_SORTINO_MATRIX.csv","TRAINING_SELECTED_OOS_TOP_100.csv","TRAINING_SELECTED_OOS_TOP_100_ROI_VOL.csv","OOS_QA.json"]
    }
    (root/"OOS_QA.json").write_text(json.dumps(report,indent=2,sort_keys=True)+"\n")
    print(json.dumps(report,indent=2))
    if report["validation"]!="PASS": raise SystemExit(1)
if __name__=="__main__": main()
