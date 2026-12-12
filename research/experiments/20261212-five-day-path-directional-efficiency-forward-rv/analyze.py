#!/usr/bin/env python3
"""Reproduce the frozen MEXC path-choppiness -> forward-RV forecast test."""
import argparse,hashlib,io,json,zipfile
import numpy as np,pandas as pd
EXPECTED="eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de"
def sha(p):
 h=hashlib.sha256()
 with open(p,"rb") as f:
  for b in iter(lambda:f.read(1<<20),b""):h.update(b)
 return h.hexdigest()
def main():
 ap=argparse.ArgumentParser();ap.add_argument("archive");ap.add_argument("--out",default="results.json");a=ap.parse_args()
 digest=sha(a.archive)
 if digest!=EXPECTED:raise SystemExit(f"archive SHA mismatch: {digest}")
 z=zipfile.ZipFile(a.archive)
 if z.testzip():raise SystemExit("ZIP CRC failure")
 raw=json.loads(z.read("raw/contract_detail.json"))["data"]
 eligible=[x for x in raw if x.get("futureType")==1 and x.get("positionOpenType") in (2,3) and x.get("state")==0 and x.get("apiAllowed") is not False and str(x.get("symbol","")).strip()]
 if len(raw)!=1180 or len(eligible)!=1167 or len({x["symbol"] for x in eligible})!=1167:raise SystemExit("membership mismatch")
 q={}
 for n in z.namelist():
  if n.startswith("quarantine/") and n.endswith(".jsonl"):
   for line in z.read(n).decode().splitlines():
    if line.strip():
     v=json.loads(line);q.setdefault(v["symbol"],set()).add(int(v["time"]))
 preds=[];betas=[];syms=[]
 for meta in eligible:
  s=meta["symbol"];name=f"candles/{s}.csv.gz"
  if name not in z.namelist():continue
  d=pd.read_csv(io.BytesIO(z.read(name)),compression="gzip")
  if not {"time","close"}.issubset(d.columns):continue
  d=d.drop_duplicates("time",keep=False).sort_values("time")
  if s in q:d=d[~d.time.isin(q[s])]
  d["date"]=pd.to_datetime(d.time,unit="s",utc=True).dt.floor("D")
  d=d.drop_duplicates("date",keep=False).set_index("date")
  if not len(d):continue
  idx=pd.date_range(d.index.min(),d.index.max(),freq="D",tz="UTC")
  c=pd.to_numeric(d.close,errors="coerce").reindex(idx);r=np.log(c/c.shift(1));v=r.pow(2)
  rv1=v;rv5=v.rolling(5,min_periods=5).sum();rv22=v.rolling(22,min_periods=22).sum()
  sr=r.rolling(5,min_periods=5).sum();sa=r.abs().rolling(5,min_periods=5).sum()
  chop=(1-sr.abs()/sa).where(sa>0,0.0)
  fwd=sum(v.shift(-k) for k in range(1,6));cnt=sum(v.shift(-k).notna().astype(int) for k in range(1,6))
  x=pd.DataFrame({"rv1":rv1,"rv5":rv5,"rv22":rv22,"chop":chop,"target":fwd.where(cnt==5)}).replace([np.inf,-np.inf],np.nan).dropna()
  x=x[(x[["rv1","rv5","rv22","target"]]>0).all(axis=1)]
  tr=x.loc[(x.index>="2021-01-21")&(x.index<="2023-12-26")]
  te=x.loc[(x.index>="2024-01-01")&(x.index<="2026-12-03")]
  if len(tr)<100 or len(te)<20:continue
  y=np.log(tr.target.to_numpy());yt=te.target.to_numpy()
  X=np.column_stack([np.ones(len(tr)),np.log(tr.rv1),np.log(tr.rv5),np.log(tr.rv22)])
  Xt=np.column_stack([np.ones(len(te)),np.log(te.rv1),np.log(te.rv5),np.log(te.rv22)])
  Xa=np.column_stack([X,tr.chop]);Xat=np.column_stack([Xt,te.chop])
  b0,_,r0,_=np.linalg.lstsq(X,y,rcond=None);b1,_,r1,_=np.linalg.lstsq(Xa,y,rcond=None)
  if r0!=4 or r1!=5:raise SystemExit("rank failure "+s)
  f0=np.exp(Xt@b0)*np.exp(y-X@b0).mean();f1=np.exp(Xat@b1)*np.exp(y-Xa@b1).mean()
  if not(np.isfinite(f0).all() and np.isfinite(f1).all() and (f0>0).all() and (f1>0).all()):raise SystemExit("invalid forecast "+s)
  q0=yt/f0-np.log(yt/f0)-1;q1=yt/f1-np.log(yt/f1)-1
  preds.extend(zip(te.index.astype(str),[s]*len(te),q0.tolist(),q1.tolist()))
  betas.append(float(b1[-1]));syms.append({"symbol":s,"train_n":len(tr),"oos_n":len(te),"beta":float(b1[-1])})
 p=pd.DataFrame(preds,columns=["date","symbol","base","aug"]);d=p.groupby("date")[["base","aug"]].mean().sort_index();delta=(d.aug-d.base).to_numpy()
 rng=np.random.default_rng(20261212);boot=[];n=len(delta)
 for _ in range(5000):
  starts=rng.integers(0,n,size=int(np.ceil(n/7)));ix=np.concatenate([(s+np.arange(7))%n for s in starts])[:n];boot.append(float(delta[ix].mean()))
 lo,hi=np.quantile(boot,[.025,.975]);m=float(delta.mean())
 disp="TEST_COMPLETED_ADVANCE" if m<0 and hi<0 else ("TEST_COMPLETED_REJECT" if m>0 and lo>0 else "TEST_COMPLETED_INCONCLUSIVE")
 out={"experiment_id":"20261212-five-day-path-directional-efficiency-forward-rv","disposition":disp,"archive_sha256":digest,"run_id":48133793141,"artifact_id":16212166674,"catalogue_records":len(raw),"eligible":len(eligible),"model_ready_symbols":len(syms),"training_observations":sum(x["train_n"] for x in syms),"oos_observations":sum(x["oos_n"] for x in syms),"oos_dates":n,"baseline_qlike":float(d.base.mean()),"augmented_qlike":float(d.aug.mean()),"delta":m,"ci95":[float(lo),float(hi)],"median_beta":float(np.median(betas)),"positive_share":float(np.mean(np.array(betas)>0)),"per_symbol":syms}
 with open(a.out,"w") as f:json.dump(out,f,indent=2,sort_keys=True)
 print(json.dumps({k:v for k,v in out.items() if k!="per_symbol"},indent=2))
if __name__=="__main__":main()
