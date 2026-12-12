#!/usr/bin/env python3
"""Primary pandas/NumPy reproduction for the MEXC wick-rejection skewness test."""
import argparse,hashlib,io,json,zipfile
import numpy as np,pandas as pd
EXPECTED="eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de"
def skew(a):
 a=np.asarray(a,float);m=a.mean();s=np.sqrt(np.mean((a-m)**2))
 return np.nan if s<=1e-14 else float(np.mean((a-m)**3)/s**3)
def run(path,out):
 h=hashlib.sha256(open(path,"rb").read()).hexdigest()
 if h!=EXPECTED:raise SystemExit("archive SHA mismatch: "+h)
 z=zipfile.ZipFile(path)
 if z.testzip():raise SystemExit("ZIP CRC failure")
 raw=json.loads(z.read("raw/contract_detail.json"))["data"]
 elig=[x for x in raw if x.get("futureType")==1 and x.get("positionOpenType") in (2,3) and x.get("state")==0 and x.get("apiAllowed") is not False and str(x.get("symbol","")).strip()]
 if len(raw)!=1180 or len(elig)!=1167 or len({x["symbol"] for x in elig})!=1167:raise SystemExit("cohort mismatch")
 q={}
 for n in z.namelist():
  if n.startswith("quarantine/") and n.endswith(".jsonl"):
   for line in z.read(n).decode().splitlines():
    if line.strip():
     v=json.loads(line);q.setdefault(v["symbol"],set()).add(int(v["time"]))
 pred=[];betas=[];syms=[]
 for meta in elig:
  s=meta["symbol"];name=f"candles/{s}.csv.gz"
  if name not in z.namelist():continue
  d=pd.read_csv(io.BytesIO(z.read(name)),compression="gzip").drop_duplicates("time",keep=False).sort_values("time")
  if s in q:d=d[~d.time.isin(q[s])]
  d["date"]=pd.to_datetime(d.time,unit="s",utc=True).dt.floor("D")
  d=d.drop_duplicates("date",keep=False).set_index("date")
  if d.empty:continue
  idx=pd.date_range(d.index.min(),d.index.max(),freq="D",tz="UTC");x=d.reindex(idx)
  o,hi,lo,c=[pd.to_numeric(x[k],errors="coerce") for k in ("open","high","low","close")]
  valid=(o>0)&(hi>0)&(lo>0)&(c>0)&(hi>=pd.concat([o,lo,c],axis=1).max(axis=1))&(lo<=pd.concat([o,hi,c],axis=1).min(axis=1))
  r=np.log(c/c.shift(1)).where(valid&valid.shift(1,fill_value=False))
  rg=(hi-lo).where(valid&(hi>lo))
  wick=((hi-pd.concat([o,c],axis=1).max(axis=1))-(pd.concat([o,c],axis=1).min(axis=1)-lo))/rg
  hs=pd.Series([skew(r.iloc[i-21:i+1]) if i>=21 and np.isfinite(r.iloc[i-21:i+1]).all() else np.nan for i in range(len(r))],index=idx)
  target=pd.Series([skew(r.iloc[i+1:i+6]) if i+5<len(r) and np.isfinite(r.iloc[i+1:i+6]).all() else np.nan for i in range(len(r))],index=idx)
  ds=pd.DataFrame({"hist_sk":hs,"wick":wick,"target":target}).replace([np.inf,-np.inf],np.nan).dropna()
  tr=ds.loc[("2021-01-22"<=ds.index)&(ds.index<="2023-12-26")];te=ds.loc[("2024-01-01"<=ds.index)&(ds.index<="2026-12-03")]
  if len(tr)<100 or len(te)<20:continue
  mu=float(tr.wick.mean());sd=float(tr.wick.std(ddof=0))
  if not np.isfinite(sd) or sd<1e-10:continue
  X=np.column_stack([np.ones(len(tr)),tr.hist_sk]);Xt=np.column_stack([np.ones(len(te)),te.hist_sk])
  Xa=np.column_stack([X,(tr.wick-mu)/sd]);Xat=np.column_stack([Xt,(te.wick-mu)/sd])
  y=tr.target.to_numpy();yt=te.target.to_numpy()
  b0,_,r0,_=np.linalg.lstsq(X,y,rcond=None);b1,_,r1,_=np.linalg.lstsq(Xa,y,rcond=None)
  if r0!=2 or r1!=3:raise SystemExit("rank failure "+s)
  for date,a,b in zip(te.index.astype(str),(yt-Xt@b0)**2,(yt-Xat@b1)**2):pred.append((date,s,float(a),float(b)))
  betas.append(float(b1[-1]));syms.append((s,len(tr),len(te)))
 p=pd.DataFrame(pred,columns=["date","symbol","base","aug"]);d=p.groupby("date")[["base","aug"]].mean().sort_index();delta=(d.aug-d.base).to_numpy();n=len(delta)
 rng=np.random.default_rng(20261212);boot=[]
 for _ in range(5000):
  starts=rng.integers(0,n,size=int(np.ceil(n/7)));ix=np.concatenate([(s+np.arange(7))%n for s in starts])[:n];boot.append(float(delta[ix].mean()))
 lo,up=np.quantile(boot,[.025,.975]);m=float(delta.mean())
 outj={"model_ready":len(syms),"training":sum(x[1] for x in syms),"oos":sum(x[2] for x in syms),"dates":n,"baseline_mse":float(d.base.mean()),"augmented_mse":float(d.aug.mean()),"delta":m,"relative_pct":100*m/float(d.base.mean()),"ci95":[float(lo),float(up)],"median_beta":float(np.median(betas)),"positive_share":float(np.mean(np.array(betas)>0))}
 json.dump(outj,open(out,"w"),indent=2,sort_keys=True);print(json.dumps(outj,indent=2))
if __name__=="__main__":
 a=argparse.ArgumentParser();a.add_argument("archive");a.add_argument("--out",default="results.json");x=a.parse_args();run(x.archive,x.out)
