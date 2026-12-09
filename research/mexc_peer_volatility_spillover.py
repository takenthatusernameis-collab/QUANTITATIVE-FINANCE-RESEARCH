#!/usr/bin/env python3
"""Frozen MEXC leave-one-out peer-volatility forecast replication; offline only."""
from __future__ import annotations
import argparse, csv, datetime as dt, hashlib, json, math
from pathlib import Path
import numpy as np
from mexc_strategy_universe import load_panels, DEFAULT_DATA

EPS=1e-12
SEED=20261209
BOOTSTRAPS=5000
BLOCK=7
DEV=(0,437)
VAL=(438,583)
FORBIDDEN=(584,730)

def run(data_dir=DEFAULT_DATA, output_dir=Path("research/experiments/20261209-peer-volatility-spillover")):
    candles, _funding, manifest=load_panels(Path(data_dir))
    symbols=sorted(candles)
    if len(symbols)!=256: raise ValueError("fixed cohort mismatch")
    times=[x["time"] for x in candles[symbols[0]] if 1733529600<=x["time"]<=1796601600]
    if len(times)!=731: raise ValueError("731-day calendar mismatch")
    px=np.empty((256,731),float)
    for i,s in enumerate(symbols):
        rows=[x for x in candles[s] if 1733529600<=x["time"]<=1796601600]
        if len(rows)!=731 or [x["time"] for x in rows]!=times: raise ValueError("cohort calendar incomplete: "+s)
        px[i]=[x["close"] for x in rows]
    ret=px[:,1:]/px[:,:-1]-1
    dev=[]; val=[]
    for t in range(28,577):
        if 431<=t<=437 or 577<=t: continue
        seg=dev if t<=430 else val
        rv7=np.sum(ret[:,t-7:t]**2,axis=1)
        rv28=np.sum(ret[:,t-28:t]**2,axis=1)
        peer=(rv7.sum()-rv7)/255
        fwd=np.sum(ret[:,t:t+7]**2,axis=1)
        if not np.all(np.isfinite(np.r_[rv7,rv28,peer,fwd])): raise ValueError("nonfinite feature/target")
        for i in range(256):
            seg.append((i,t,math.log(fwd[i]+EPS),math.log(rv7[i]+EPS),math.log(rv28[i]+EPS),math.log(peer[i]+EPS),fwd[i]))
    A=np.asarray(dev,float); V=np.asarray(val,float)
    if set(A[:,1].astype(int))!=set(range(28,431)) or set(V[:,1].astype(int))!=set(range(438,577)):
        raise ValueError("frozen origin chronology mismatch")
    mu=A[:,3:6].mean(0); sd=A[:,3:6].std(0)
    if np.any(sd<=0): raise ValueError("invalid development scaling")
    X=(A[:,3:6]-mu)/sd; Xv=(V[:,3:6]-mu)/sd
    y=A[:,2]; assets=A[:,0].astype(int); yd=y.copy(); Xd=X.copy()
    for a in range(256):
        m=assets==a
        if not m.any(): raise ValueError("missing development asset")
        yd[m]-=y[m].mean(); Xd[m]-=X[m].mean(0)
    def fit(cols):
        b=np.linalg.lstsq(Xd[:,cols],yd,rcond=None)[0]
        alpha=np.array([np.mean(y[assets==a]-X[assets==a][:,cols]@b) for a in range(256)])
        return b,alpha
    b0,a0=fit([0,1]); b1,a1=fit([0,1,2])
    va=V[:,0].astype(int); yt=V[:,2]; target=V[:,6]
    p0=np.maximum(np.exp(a0[va]+Xv[:,[0,1]]@b0),EPS)
    p1=np.maximum(np.exp(a1[va]+Xv@b1),EPS)
    q0=target/p0+np.log(p0); q1=target/p1+np.log(p1); diff=q0-q1
    dates=np.unique(V[:,1].astype(int)); vd=V[:,1].astype(int)
    daily=np.array([diff[vd==t].mean() for t in dates])
    rng=np.random.default_rng(SEED); boots=[]
    for _ in range(BOOTSTRAPS):
        starts=rng.integers(0,len(dates),size=math.ceil(len(dates)/BLOCK)); ix=[]
        for st in starts: ix.extend((st+j)%len(dates) for j in range(BLOCK))
        boots.append(float(daily[np.asarray(ix[:len(dates)])].mean()))
    ci=np.quantile(boots,[.025,.975])
    per_asset=np.array([diff[va==a].mean() for a in range(256)])
    per_date_positive=int((daily>0).sum())
    positive_asset=np.maximum(per_asset,0).sum()
    positive_date=np.maximum(daily,0).sum()
    top_asset=int(np.argmax(per_asset))
    top_assets=np.sort(np.maximum(per_asset,0))[::-1]
    top_dates=np.sort(np.maximum(daily,0))[::-1]
    result={
      "experiment":"MEXC-LEAVE-ONE-OUT-VOL-SPILLOVER-2026-12-09",
      "symbols":256,"calendar_days":731,"development_asset_dates":len(A),"validation_asset_dates":len(V),
      "development_origins":[28,430],"validation_origins":[438,576],
      "baseline_coefficients":b0.tolist(),"augmented_coefficients":b1.tolist(),
      "development_scaling_mean":mu.tolist(),"development_scaling_std":sd.tolist(),
      "validation_mean_qlike_baseline":float(q0.mean()),
      "validation_mean_qlike_augmented":float(q1.mean()),
      "mean_qlike_improvement":float(diff.mean()),
      "paired_date_block_bootstrap_95_ci":ci.tolist(),
      "bootstrap_replicates":BOOTSTRAPS,"block_length":BLOCK,"seed":SEED,
      "validation_log_rmse_baseline":float(np.sqrt(np.mean((yt-(a0[va]+Xv[:,[0,1]]@b0))**2))),
      "validation_log_rmse_augmented":float(np.sqrt(np.mean((yt-(a1[va]+Xv@b1))**2))),
      "pooled_oos_r2_log_target_vs_development_mean":float(1-np.sum((yt-y.mean())**2)/np.sum((yt-yt.mean())**2)),
      "positive_improvement_dates":per_date_positive,"validation_dates":len(dates),
      "positive_improvement_assets":int((per_asset>0).sum()),
      "top_positive_asset":symbols[top_asset],"top_asset_share_of_positive_asset_contributions":float(max(per_asset[top_asset],0)/positive_asset),
      "top_five_asset_share_of_positive_asset_contributions":float(top_assets[:5].sum()/positive_asset),
      "top_five_date_share_of_positive_date_contributions":float(top_dates[:5].sum()/positive_date),
      "largest_single_date_share_of_positive_date_contributions":float(top_dates[0]/positive_date),
      "source_acceptance":"NOT_ESTABLISHED","historical_universe_acceptance":"NOT_ESTABLISHED",
      "interpretation":"incremental predictive association only; daily squared-return proxy; exploratory survivor cohort"
    }
    output_dir=Path(output_dir); output_dir.mkdir(parents=True,exist_ok=True)
    (output_dir/"RESULTS.json").write_text(json.dumps(result,indent=2,sort_keys=True,allow_nan=False)+"\n")
    with (output_dir/"VALIDATION_DAILY.csv").open("w",newline="") as f:
        w=csv.writer(f,lineterminator="\n"); w.writerow(["origin_index","date_utc","mean_qlike_improvement"])
        for t,x in zip(dates,daily): w.writerow([int(t),dt.datetime.fromtimestamp(times[int(t)],dt.timezone.utc).isoformat(),format(float(x),".12g")])
    print(json.dumps(result,indent=2))
    return result

if __name__=="__main__":
    p=argparse.ArgumentParser(); p.add_argument("--data-dir",type=Path,default=DEFAULT_DATA); p.add_argument("--output-dir",type=Path,default=Path("research/experiments/20261209-peer-volatility-spillover")); a=p.parse_args(); run(a.data_dir,a.output_dir)
