#!/usr/bin/env python3
"""Reproduce the frozen MEXC UTC open-gap -> next-day RV forecast test."""
import hashlib,json,pathlib,zipfile
import numpy as np,pandas as pd
from sklearn.linear_model import LinearRegression
ARCHIVE=pathlib.Path("mexc-archive-48133793141.zip")
EXPECTED="eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de"
def eligible(r):
 return r.get("futureType")==1 and r.get("positionOpenType") in (2,3) and r.get("state")==0 and r.get("apiAllowed") is not False and bool(r.get("symbol"))
def category(r):
 s=" ".join(str(r.get(k,"")).lower() for k in ("typeLabel","conceptPlate","baseCoinName","displayNameEn","displayName"))
 for n,terms in (("crypto",("crypto","digital asset","trade-zone-mainly","layer1","layer 1","layer2","layer 2","pow","proof of work","defi","meme","nft","web3","gaming","depin","infrastructure","0fees")),("equity",("equity","stock","share","etf")),("index",("index","indices")),("commodity",("commodity","commodities","energy","oil","gas")),("precious_metal",("precious metal","gold","silver","copper")),("fx",("forex","foreign exchange","fx"))):
  if any(t in s for t in terms): return n
 return "unclassified"
def build_panel():
 assert hashlib.sha256(ARCHIVE.read_bytes()).hexdigest()==EXPECTED
 with zipfile.ZipFile(ARCHIVE) as z:
  assert z.testzip() is None
  m=json.loads(z.read("manifest.json")); assert m["run_id"]=="48133793141"
  cat=json.loads(z.read("raw/contract_detail.json"))["data"]
  names=set(z.namelist()); cohort=[r for r in cat if eligible(r)]; assert len(cohort)==1167
  parts=[]
  for r in cohort:
   member="candles/"+r["symbol"]+".csv.gz"
   if member not in names: continue
   d=pd.read_csv(z.open(member),compression="gzip")[["time","open","close"]].copy()
   d[["open","close"]]=d[["open","close"]].apply(pd.to_numeric,errors="coerce")
   d["date"]=pd.to_datetime(d.time,unit="s",utc=True).dt.floor("D")
   d=d.sort_values("date").drop_duplicates("date")
   d["prev"]=d.close.shift(1); d["gap"]=np.abs(np.log(d.open/d.prev))
   d["ret"]=np.log(d.close/d.prev); d["target"]=d.ret.shift(-1)**2
   for k in range(1,11): d[f"r{k}"]=d.ret.shift(k-1)
   d["base"]=d[[f"r{k}" for k in range(1,11)]].pow(2).mean(axis=1)
   ts=d.date.astype("int64")//86400000000000; c=ts.diff()==1; valid=c.copy()
   for k in range(1,10): valid &= c.shift(k,fill_value=False)
   valid &= c.shift(-1,fill_value=False)
   d=d[valid & d.gap.notna() & d.target.notna() & d.base.notna() & (d.base>0) & (d.target>0)].copy()
   if len(d):
    d["symbol"]=r["symbol"]; d["category"]=category(r); d["quote"]=r.get("quoteCoin","UNK")
    parts.append(d[["date","symbol","category","quote","gap","base","target"]])
 panel=pd.concat(parts,ignore_index=True); panel.to_csv("paired_panel.csv",index=False,float_format="%.17g"); return panel
def run(d):
 dates=sorted(d.date.unique()); cut=dates[int(.70*len(dates))]
 tr=d[d.date<pd.Timestamp(cut)-pd.Timedelta(days=1)]; te=d[d.date>=pd.Timestamp(cut)]
 xb=np.log(tr.base.to_numpy()); xa=np.column_stack([xb,np.log1p(tr.gap.to_numpy())]); y=np.log(tr.target.to_numpy())
 b=LinearRegression().fit(xb[:,None],y); a=LinearRegression().fit(xa,y)
 sb=np.exp(y-b.predict(xb[:,None])).mean(); sa=np.exp(y-a.predict(xa)).mean()
 xt=np.log(te.base.to_numpy()); xat=np.column_stack([xt,np.log1p(te.gap.to_numpy())])
 pb=np.exp(b.predict(xt[:,None]))*sb; pa=np.exp(a.predict(xat))*sa
 te=te.copy(); te["b"]=np.log(pb)+te.target.to_numpy()/pb; te["a"]=np.log(pa)+te.target.to_numpy()/pa
 q=te.groupby("date")[["b","a"]].mean(); v=(q.a-q.b).to_numpy(); rng=np.random.default_rng(20261212); boot=[]
 for _ in range(5000):
  st=rng.integers(0,len(v),size=int(np.ceil(len(v)/7))); ix=np.concatenate([(x+np.arange(7))%len(v) for x in st])[:len(v)]; boot.append(v[ix].mean())
 return {"cut":str(pd.Timestamp(cut).date()),"train_rows":len(tr),"oos_rows":len(te),"oos_dates":len(v),"baseline_qlike":float(q.b.mean()),"augmented_qlike":float(q.a.mean()),"delta":float(v.mean()),"ci95":np.quantile(boot,[.025,.975]).tolist(),"train_nonzero_gaps":int((tr.gap!=0).sum()),"oos_nonzero_gaps":int((te.gap!=0).sum())}
if __name__=="__main__":
 print(json.dumps(run(build_panel()),indent=2))
