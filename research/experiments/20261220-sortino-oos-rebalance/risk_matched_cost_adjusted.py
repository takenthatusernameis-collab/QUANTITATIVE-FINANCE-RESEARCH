#!/usr/bin/env python3
"""Risk-matched cost-sensitivity OOS replay for 39/306 and 290/262."""
from __future__ import annotations
import csv,hashlib,json,math,sys
from pathlib import Path
import numpy as np
HERE=Path(__file__).resolve().parent
BASE=HERE.parent/"20261218-sortino-spread-matrix"
FREQ=HERE.parent/"20261219-sortino-rebalance-frequency"
sys.path.insert(0,str(BASE));sys.path.insert(0,str(FREQ))
import sortino_spread_matrix as base
import rebalance_frequency_experiment as freq
SHA="eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de"
CENTRES=((290,262),(39,306)); BPS=(2.,5.,10.)
TARGET_VOL=.20604866624268722
def finite(x): return x is not None and math.isfinite(float(x))
def summary(rows,key):
 v=[float(r[key]) for r in rows if finite(r.get(key))]
 return {"n":len(v),"mean":float(np.mean(v)) if v else None,"median":float(np.median(v)) if v else None,"min":float(np.min(v)) if v else None,"max":float(np.max(v)) if v else None}
def main():
 import argparse
 p=argparse.ArgumentParser();p.add_argument("--archive",type=Path,required=True);p.add_argument("--output-dir",type=Path,required=True);a=p.parse_args()
 digest=hashlib.sha256(a.archive.read_bytes()).hexdigest()
 if digest!=SHA: raise ValueError("Pinned archive SHA mismatch: "+digest)
 symbols,instruments,opens,closes,meta=base.load_archive(a.archive); inverse=meta["inverse_mask"]
 rets=base._returns(closes,inverse); prefixes=base._prepare_prefixes(rets)
 start=(1735689600-1609459200)//base.DAY_SECONDS; first=base.FIRST_SIGNAL_INDEX; off=start-first; nd=opens.shape[1]
 cells={(l,h) for x,y in CENTRES for l in range(x-1,x+2) for h in range(y-1,y+2)}
 rows=[]
 for lb in sorted({x for x,y in cells}):
  sig=base._signal_for_lookback(lb,rets,symbols,first,prefixes)
  dates,li,si,lv,sv,*_=sig
  li,si,lv,sv=li[off:],si[off:],lv[off:],sv[off:]
  for l,h in sorted(c for c in cells if c[0]==lb):
   _,gross,_,ledger=freq.simulate_reference(h,0,dates[off:],li,si,lv,sv,opens,inverse,symbols,start,nd)
   events=np.zeros(nd);entries=exits=0
   for block in ledger:
    if block.get("status")!="COMPLETE": continue
    e=int(block["entry_date_index"])+1; z=int(block["exit_or_mark_date_index"])
    if 0<=e<nd: events[e]+=1.;entries+=1
    if 0<=z<nd: events[z]+=1.;exits+=1
   x=gross[np.isfinite(gross)]
   vol=float(np.std(x,ddof=1)*math.sqrt(365)) if len(x)>1 else None
   if not finite(vol) or vol<=0: continue
   lev=TARGET_VOL/vol; years=len(x)/365; total=float(events.sum())
   for bps in BPS:
    net=np.full(nd,np.nan);dead=False
    for d in range(nd):
     if not math.isfinite(float(gross[d])): continue
     if dead: net[d]=0.;continue
     r=lev*(float(gross[d])-events[d]*bps/10000.)
     if r<=-1.: net[d]=-1.;dead=True
     else: net[d]=r
    m=base._metrics(net)
    centre=next(f"{cx}/{cy}" for cx,cy in CENTRES if abs(l-cx)<=1 and abs(h-cy)<=1)
    rows.append({"centre":centre,"lookback_days":l,"holding_period_days":h,"cost_bps":bps,
      "status":"NAV_EXHAUSTED" if dead else "COMPUTED","gross_sortino":base._metrics(gross)["sortino"],
      "gross_volatility":vol,"risk_target_volatility":TARGET_VOL,"risk_match_leverage":lev,
      "net_sortino":m["sortino"],"net_cagr":m["cagr"],"net_cumulative_return":m["cumulative_return"],
      "net_volatility":m["annualized_volatility"],"net_max_drawdown":m["max_drawdown"],
      "annualized_gross_turnover":total/years if years else None,"total_gross_turnover":total,
      "entry_events":entries,"exit_events":exits,"observations":m["valid_daily_observations"]})
 a.output_dir.mkdir(parents=True,exist_ok=True)
 with (a.output_dir/"RISK_MATCHED_COST_ADJUSTED.csv").open("w",newline="",encoding="utf-8") as f:
  w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
 lookup={(r["lookback_days"],r["holding_period_days"],r["cost_bps"]):r for r in rows}; summaries=[]
 for cx,cy in CENTRES:
  for bps in BPS:
   ns=[lookup[(l,h,bps)] for l in range(cx-1,cx+2) for h in range(cy-1,cy+2) if (l,h)!=(cx,cy)]
   c=lookup[(cx,cy,bps)]
   summaries.append({"centre":f"{cx}/{cy}","cost_bps":bps,"centre_metrics":c,"neighbour_count":len(ns),
    "neighbour_net_sortino":summary(ns,"net_sortino"),"neighbour_net_cagr":summary(ns,"net_cagr"),
    "neighbour_net_volatility":summary(ns,"net_volatility"),"neighbour_net_max_drawdown":summary(ns,"net_max_drawdown"),
    "neighbour_annualized_turnover":summary(ns,"annualized_gross_turnover"),
    "positive_sortino_neighbours":sum(finite(r["net_sortino"]) and r["net_sortino"]>0 for r in ns)})
 qa={"validation":"PASS" if len(rows)==len(cells)*len(BPS) and len(cells)==18 else "FAIL",
  "archive_sha256":digest,"oos_signal_start":"2025-01-01","first_return":"2025-01-03","oos_end":meta["date_end_utc"],
  "observations":705,"perpetuals":meta["verified_candle_members"],"centres":[f"{x}/{y}" for x,y in CENTRES],
  "unique_parameter_cells":len(cells),"rows":len(rows),"risk_target_annualized_volatility":TARGET_VOL,
  "cost_bps_per_one_way_gross_notional":list(BPS),
  "cost_model":"Each completed holding block incurs 1.0x gross turnover on entry and 1.0x on exit. All-in execution cost sensitivity is 2/5/10 bps per one-way traded notional. Each cell's gross return stream is scaled to 20.6049% annualized volatility before costs.",
  "funding":"Unavailable in pinned OHLC archive; excluded, not assumed zero.",
  "limitations":["Execution costs are sensitivities, not verified historical MEXC fee/spread/slippage observations.",
  "Daily OHLC cannot identify intraday fills, market impact, queue position or liquidation path.",
  "No intrablock rebalancing; this compares the fixed-quantity variants.",
  "Candidate selection used earlier research; this is not a pristine confirmatory holdout."],"summaries":summaries}
 (a.output_dir/"RISK_MATCHED_COST_ADJUSTED_QA.json").write_text(json.dumps(qa,indent=2,allow_nan=False)+"\n")
 md=["# Risk-matched, cost-adjusted OOS: 39/306 vs 290/262","",
  f"- OOS: {qa['oos_signal_start']} signals; first return {qa['first_return']}; through {qa['oos_end']}.",
  f"- Common gross-volatility target: {TARGET_VOL:.4%}. Cost sensitivities: 2/5/10 bps per one-way gross notional.",
  "- Funding unavailable in pinned archive; excluded, not assumed zero.","",
  "| Centre | Cost bps | Net Sortino | Net CAGR | Net cumulative | Net vol | Net MDD | Ann. gross turnover | Neighbour Sortino median / min |",
  "|---|---:|---:|---:|---:|---:|---:|---:|---:|"]
 for s in summaries:
  c=s["centre_metrics"];n=s["neighbour_net_sortino"]
  def f(v,p=False): return "—" if not finite(v) else (f"{v:.2%}" if p else f"{v:.3f}")
  md.append(f"| {s['centre']} | {s['cost_bps']:.0f} | {f(c['net_sortino'])} | {f(c['net_cagr'],1)} | {f(c['net_cumulative_return'],1)} | {f(c['net_volatility'],1)} | {f(c['net_max_drawdown'],1)} | {f(c['annualized_gross_turnover'])}x | {f(n['median'])} / {f(n['min'])} |")
 md+=["","## Method and limitations","",qa["cost_model"],qa["funding"],*["- "+x for x in qa["limitations"]],""]
 (a.output_dir/"RISK_MATCHED_COST_ADJUSTED_RESULTS.md").write_text("\n".join(md),encoding="utf-8")
 if qa["validation"]!="PASS": raise SystemExit(1)
 print(json.dumps({"validation":qa["validation"],"rows":len(rows),"summaries":summaries},indent=2,allow_nan=False))
if __name__=="__main__": main()
