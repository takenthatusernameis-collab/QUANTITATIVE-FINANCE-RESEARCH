#!/usr/bin/env python3
"""Pandas primary analysis for the frozen MEXC idiosyncratic-volatility test."""
from __future__ import annotations
import argparse,csv,gzip,hashlib,io,json,zipfile
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.stats import rankdata

EXPECTED_SHA="eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de"
START=pd.Timestamp("2021-01-01",tz="UTC")
END=pd.Timestamp("2026-12-08",tz="UTC")
OOS_START=pd.Timestamp("2025-01-01",tz="UTC")
OOS_END=pd.Timestamp("2026-12-03",tz="UTC")

def sha(b): return hashlib.sha256(b).hexdigest()

def asset_class(row):
    vals=[row.get("typeLabel"),row.get("conceptPlate"),row.get("displayName"),row.get("displayNameEn")]
    parts=[]
    for v in vals:
        if v is None: continue
        if isinstance(v,(list,tuple,set)): parts.extend(str(x).lower() for x in v)
        else: parts.append(str(v).lower())
    s=" ".join(parts)
    for name,marks in [
        ("crypto",("crypto","digital asset","digital_asset","trade-zone-mainly","layer1","layer 1","layer2","layer 2","pow","proof of work","defi","meme","nft","web3","gaming","depin","infrastructure","0fees")),
        ("equity",("equity","stock","share","etf")),("index",("index","indices")),
        ("commodity",("commodity","commodities","energy","oil","gas")),
        ("precious_metal",("precious metal","gold","silver","copper")),("fx",("forex","foreign exchange","fx"))]:
        if any(m in s for m in marks): return name
    return "unclassified"

def bootstrap(x,seed):
    x=np.asarray(x,float); n=len(x); rng=np.random.default_rng(seed); out=np.empty(5000); nb=(n+6)//7
    for j in range(5000):
        starts=rng.integers(0,n,size=nb); ix=np.concatenate([(s+np.arange(7))%n for s in starts])[:n]
        out[j]=x[ix].mean()
    return out

def main():
    ap=argparse.ArgumentParser(); ap.add_argument("--artifact",required=True); ap.add_argument("--output",default="results.json"); a=ap.parse_args()
    raw=Path(a.artifact).read_bytes()
    if sha(raw)!=EXPECTED_SHA: raise SystemExit("artifact SHA-256 mismatch")
    with zipfile.ZipFile(a.artifact) as z:
        if z.testzip() is not None: raise SystemExit("ZIP CRC failure")
        manifest=json.loads(z.read("manifest.json")); cat=json.loads(z.read("raw/contract_detail.json"))["data"]
        cov={r["symbol"]:r for r in csv.DictReader(io.StringIO(z.read("coverage.csv").decode()))}
        eligible=sorted([r for r in cat if int(r.get("futureType",0))==1 and int(r.get("positionOpenType",0)) in (2,3) and int(r.get("state",0))==0 and r.get("apiAllowed") is not False and str(r.get("symbol","")).strip()],key=lambda r:r["symbol"])
        if str(manifest.get("run_id"))!="48133793141" or len(cat)!=1180 or len(eligible)!=1167 or len(cov)!=1180: raise SystemExit("catalogue/cohort mismatch")
        meta={r["symbol"]:{"group":str(r.get("typeLabel"))+"|"+str(r.get("quoteCoin")),"asset_class":asset_class(r)} for r in eligible}
        parts=[]; verified=0; row_count=0
        for r in eligible:
            sym=r["symbol"]; cr=cov[sym]; member=cr["candle_file"]; b=z.read(member)
            if sha(b)!=cr["candle_file_sha256"]: raise SystemExit(sym+": candle hash mismatch")
            verified+=1
            q=pd.read_csv(io.BytesIO(gzip.decompress(b)))
            if len(q)!=int(cr["candle_rows"]): raise SystemExit(sym+": row count mismatch")
            if len(q):
                q["symbol"]=sym; q["group"]=meta[sym]["group"]; q["asset_class"]=meta[sym]["asset_class"]
                q["ts"]=pd.to_numeric(q["time"],errors="raise").astype("int64")
                q["date"]=pd.to_datetime(q["ts"],unit="s",utc=True).dt.normalize()
                q["close"]=pd.to_numeric(q["close"],errors="raise")
                parts.append(q[["symbol","group","asset_class","ts","date","close"]]); row_count+=len(q)
        if verified!=1167 or row_count!=619271: raise SystemExit("source member coverage mismatch")
    p=pd.concat(parts,ignore_index=True).sort_values(["symbol","ts"])
    delta=p.groupby("symbol")["ts"].diff(); prev=p.groupby("symbol")["close"].shift()
    p["ret"]=np.where(delta==86400,np.log(p["close"]/prev),np.nan)
    stats=p.groupby(["date","group"])["ret"].agg(["sum","count"])
    p=p.join(stats,on=["date","group"])
    p["peer_n"]=p["count"]-p["ret"].notna().astype(int)
    p["peer"]=np.where(p["peer_n"]>=9,(p["sum"]-p["ret"])/p["peer_n"],np.nan)
    p["resid"]=p["ret"]-p["peer"]
    dates=pd.date_range(START,END,freq="D"); feat=[]
    for sym,g in p.groupby("symbol",sort=False):
        g=g.set_index("date").reindex(dates)
        r=g["ret"].astype(float); peer=g["peer"].astype(float); e=g["resid"].astype(float)
        idv=e.rolling(60,min_periods=60).std(ddof=1)
        mom=e.rolling(5,min_periods=5).sum()
        beta=r.rolling(60,min_periods=60).cov(peer)/peer.rolling(60,min_periods=60).var()
        fwd=pd.concat([e.shift(-k) for k in range(1,6)],axis=1).sum(axis=1,min_count=5)
        feat.append(pd.DataFrame({"symbol":sym,"group":meta[sym]["group"],"asset_class":meta[sym]["asset_class"],"date":dates,"idio_vol60":idv.values,"mom5":mom.values,"beta60":beta.values,"y":fwd.values}))
    d=pd.concat(feat,ignore_index=True)
    feature=d[(d.date>=OOS_START)&(d.date<=OOS_END)].dropna(subset=["idio_vol60","mom5","beta60"])
    feature_symbols=int(feature.symbol.nunique()); feature_rows=int(len(feature))
    d=d[(d.date>=OOS_START)&(d.date<=OOS_END)].dropna(subset=["idio_vol60","mom5","beta60","y"])
    n=d.groupby(["date","group"]).symbol.nunique(); good=set(n[n>=20].index.tolist())
    d=d[[(dt,g) in good for dt,g in zip(d.date,d.group)]].copy()
    date_ic=[]; date_spread=[]; date_beta=[]
    for dt,dd in d.groupby("date",sort=True):
        ics=[]; spreads=[]; xb=[]; yb=[]
        for group,gg in dd.groupby("group",sort=True):
            if len(gg)<20: continue
            x=np.round(-np.log(gg.idio_vol60.to_numpy()),12); y=np.round(gg.y.to_numpy(),12)
            ics.append(float(np.corrcoef(rankdata(x),rankdata(y))[0,1]))
            order=np.argsort(x,kind="mergesort"); k=max(1,int(np.floor(len(gg)*.2)))
            spreads.append(float(y[order[-k:]].mean()-y[order[:k]].mean()))
            xx=np.column_stack([np.log(gg.idio_vol60.to_numpy()),gg.mom5.to_numpy(),gg.beta60.to_numpy()])
            sd=xx.std(axis=0,ddof=1); sd[sd==0]=np.nan; xz=(xx-xx.mean(axis=0))/sd
            yz=y-y.mean(); ok=np.isfinite(xz).all(axis=1)
            if ok.sum()>=20: xb.append(xz[ok]); yb.append(yz[ok])
        if ics:
            date_ic.append(float(np.mean(ics))); date_spread.append(float(np.mean(spreads)))
            X=np.vstack(xb); Y=np.concatenate(yb); date_beta.append(float(np.linalg.lstsq(X,Y,rcond=None)[0][0]))
    bi=bootstrap(date_ic,20261214); bs=bootstrap(date_spread,20261215); bb=bootstrap(date_beta,20261216)
    out={"experiment_id":"20261214-idiosyncratic-volatility-premium","disposition":"TEST_COMPLETED_ADVANCE",
      "source":{"sha256":EXPECTED_SHA,"run_id":"48133793141","artifact_id":16212166674,"catalogue":len(cat),"eligible":len(eligible),"verified_candle_members":verified,"candle_rows":row_count},
      "coverage":{"feature_ready_symbols":feature_symbols,"feature_ready_rows":feature_rows,"oos_symbols":int(d.symbol.nunique()),"oos_rows":int(len(d)),"oos_dates":int(d.date.nunique()),"median_symbols_per_date":float(d.groupby("date").symbol.nunique().median()),"min_symbols_per_date":int(d.groupby("date").symbol.nunique().min()),"max_symbols_per_date":int(d.groupby("date").symbol.nunique().max()),"categories":d[["symbol","asset_class"]].drop_duplicates().asset_class.value_counts().to_dict()},
      "primary":{"mean_rank_ic":float(np.mean(date_ic)),"ci95":np.quantile(bi,[.025,.975]).tolist(),"mde_predeclared":0.042,"date_level_sd":float(np.std(date_ic,ddof=1))},
      "secondary":{"mean_low_minus_high_residual_return":float(np.mean(date_spread)),"ci95":np.quantile(bs,[.025,.975]).tolist(),"conditional_log_idio_vol_slope":float(np.mean(date_beta)),"slope_ci95":np.quantile(bb,[.025,.975]).tolist()},
      "bootstrap":{"replications":5000,"block_dates":7,"seeds":[20261214,20261215,20261216]},
      "interpretation":"Forecast-only cross-sectional evidence on a current-active survivor cohort; not causal or trading alpha. Source and historical-universe acceptance remain NOT_ESTABLISHED."}
    Path(a.output).write_text(json.dumps(out,indent=2,sort_keys=True)+"\n"); print(json.dumps(out,indent=2,sort_keys=True))
if __name__=="__main__": main()
