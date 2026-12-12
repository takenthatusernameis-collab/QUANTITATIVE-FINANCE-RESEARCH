#!/usr/bin/env python3
"""Reproduce asymmetric return shock -> five-session forward total RV."""
import argparse,csv,gzip,hashlib,io,json,zipfile
import numpy as np
import pandas as pd
EXPECTED="eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de"
def sha(p):
 h=hashlib.sha256()
 with open(p,"rb") as f:
  for b in iter(lambda:f.read(1<<20),b""): h.update(b)
 return h.hexdigest()
def main():
 ap=argparse.ArgumentParser(); ap.add_argument("archive"); ap.add_argument("--out",default="results.json"); a=ap.parse_args()
 digest=sha(a.archive)
 if digest!=EXPECTED: raise SystemExit(f"archive SHA mismatch: {digest}")
 with zipfile.ZipFile(a.archive) as z:
  raw=json.loads(z.read("raw/contract_detail.json"))["data"]
  eligible=[x for x in raw if x.get("futureType")==1 and x.get("positionOpenType") in (2,3) and x.get("state")==0 and x.get("apiAllowed") is not False and str(x.get("symbol","")).strip()]
  if len(raw)!=1180 or len(eligible)!=1167 or len({x["symbol"] for x in eligible})!=1167: raise SystemExit("membership mismatch")
  quarantine={}
  for name in z.namelist():
   if name.startswith("quarantine/") and name.endswith(".jsonl"):
    for line in z.read(name).decode().splitlines():
     if line.strip():
      q=json.loads(line); quarantine.setdefault(q["symbol"],set()).add(int(q["time"]))
  preds=[]; betas=[]; symbol_rows=[]
  for meta in eligible:
   sym=meta["symbol"]; member=f"candles/{sym}.csv.gz"
   if member not in z.namelist(): continue
   df=pd.read_csv(io.BytesIO(z.read(member)),compression="gzip")
   if not {"time","close"}.issubset(df.columns): continue
   df=df.drop_duplicates("time",keep=False).sort_values("time")
   if sym in quarantine: df=df[~df.time.isin(quarantine[sym])]
   df["date"]=pd.to_datetime(df.time,unit="s",utc=True).dt.floor("D")
   df=df.drop_duplicates("date",keep=False).set_index("date")
   if len(df)==0: continue
   idx=pd.date_range(df.index.min(),df.index.max(),freq="D",tz="UTC")
   close=pd.to_numeric(df.close,errors="coerce").reindex(idx)
   ret=close.pct_change(fill_method=None); rv=ret.pow(2)
   rv5=rv.rolling(5,min_periods=5).sum(); rv22=rv.rolling(22,min_periods=22).sum()
   fwd=sum(rv.shift(-k) for k in range(1,6))
   count=sum(rv.shift(-k).notna().astype(int) for k in range(1,6))
   x=pd.DataFrame({"ret":ret,"rv1":rv,"rv5":rv5,"rv22":rv22,"target":fwd.where(count==5)}).replace([np.inf,-np.inf],np.nan).dropna()
   x=x[(x[["rv1","rv5","rv22","target"]]>0).all(axis=1)]
   tr=x.loc[(x.index>="2021-01-21")&(x.index<="2023-12-26")]
   te=x.loc[(x.index>="2024-01-01")&(x.index<="2026-12-03")]
   if len(tr)<100 or len(te)<20: continue
   ytr=np.log(np.maximum(tr.target.to_numpy(),1e-14)); yte=te.target.to_numpy()
   X=np.column_stack([np.ones(len(tr)),np.log(np.maximum(tr.rv1,1e-14)),np.log(np.maximum(tr.rv5,1e-14)),np.log(np.maximum(tr.rv22,1e-14))])
   Xt=np.column_stack([np.ones(len(te)),np.log(np.maximum(te.rv1,1e-14)),np.log(np.maximum(te.rv5,1e-14)),np.log(np.maximum(te.rv22,1e-14))])
   Xa=np.column_stack([X,tr.ret.to_numpy()]); Xat=np.column_stack([Xt,te.ret.to_numpy()])
   b0,_,r0,_=np.linalg.lstsq(X,ytr,rcond=None); b1,_,r1,_=np.linalg.lstsq(Xa,ytr,rcond=None)
   if r0!=4 or r1!=5: raise SystemExit(f"rank failure {sym}")
   f0=np.exp(Xt@b0)*np.exp(ytr-X@b0).mean(); f1=np.exp(Xat@b1)*np.exp(ytr-Xa@b1).mean()
   if not (np.isfinite(f0).all() and np.isfinite(f1).all() and (f0>0).all() and (f1>0).all()): raise SystemExit(f"invalid forecast {sym}")
   q0=yte/f0-np.log(yte/f0)-1; q1=yte/f1-np.log(yte/f1)-1
   if not (np.isfinite(q0).all() and np.isfinite(q1).all()): raise SystemExit(f"invalid loss {sym}")
   preds.extend(zip(te.index.astype(str),[sym]*len(te),q0.tolist(),q1.tolist()))
   betas.append(float(b1[-1])); symbol_rows.append({"symbol":sym,"train_n":len(tr),"oos_n":len(te),"beta":float(b1[-1])})
 p=pd.DataFrame(preds,columns=["date","symbol","baseline","augmented"])
 d=p.groupby("date")[["baseline","augmented"]].mean().sort_index(); d["delta"]=d.augmented-d.baseline
 delta=d.delta.to_numpy(); rng=np.random.default_rng(20261212); boot=np.empty(5000); n=len(delta)
 for b in range(5000):
  starts=rng.integers(0,n,size=int(np.ceil(n/7))); ix=np.concatenate([(s+np.arange(7))%n for s in starts])[:n]; boot[b]=delta[ix].mean()
 lo,hi=np.quantile(boot,[.025,.975])
 disposition="TEST_COMPLETED_ADVANCE" if delta.mean()<0 and hi<0 else ("TEST_COMPLETED_REJECT" if delta.mean()>0 and lo>0 else "TEST_COMPLETED_INCONCLUSIVE")
 result={"experiment_id":"20261212-asymmetric-return-forward-rv","disposition":disposition,"claim_class":"FORECAST_ONLY_NOT_TRADING_ALPHA","archive_sha256":digest,"run_id":48133793141,"artifact_id":16212166674,"catalogue_records":len(raw),"eligible_cross_margin_perpetuals":len(eligible),"model_ready_symbols":len(symbol_rows),"training_observations":int(sum(x["train_n"] for x in symbol_rows)),"oos_observations":int(sum(x["oos_n"] for x in symbol_rows)),"oos_dates":n,"oos_start":str(d.index.min()),"oos_end":str(d.index.max()),"baseline_date_first_qlike":float(d.baseline.mean()),"augmented_date_first_qlike":float(d.augmented.mean()),"augmented_minus_baseline_qlike":float(delta.mean()),"relative_change_pct":float(delta.mean()/d.baseline.mean()*100),"block_bootstrap":{"replications":5000,"block_length_dates":7,"seed":20261212,"ci95":[float(lo),float(hi)]},"signed_return_beta":{"median":float(np.median(betas)),"positive_share":float(np.mean(np.array(betas)>0)),"negative_share":float(np.mean(np.array(betas)<0))},"per_symbol":symbol_rows,"limitations":["current-catalogue survivor cohort; historical listing/delisting completeness NOT_ESTABLISHED","daily close-to-close squared-return proxy, not intraday realized variance","forecast result, not trading alpha or causal evidence"]}
 with open(a.out,"w") as f: json.dump(result,f,indent=2,sort_keys=True)
 print(json.dumps({k:v for k,v in result.items() if k!="per_symbol"},indent=2))
if __name__=="__main__": main()
