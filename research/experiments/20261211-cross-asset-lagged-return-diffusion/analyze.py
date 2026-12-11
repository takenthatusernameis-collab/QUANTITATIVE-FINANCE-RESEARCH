#!/usr/bin/env python3
import argparse,gzip,hashlib,io,json,zipfile
from collections import Counter
import numpy as np,pandas as pd
ZIP_SHA="eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de"
def cat(x):
 r=x.get("raw_fields",{}); s=" ".join(str(v).lower() for v in [r.get("conceptPlate",[]),r.get("displayNameEn"),r.get("baseCoinName")] if v is not None)
 rules=[("crypto",("crypto","digital asset","digital_asset","trade-zone-mainly","layer1","layer 1","layer2","layer 2","pow","proof of work","defi","meme","nft","web3","gaming","depin","infrastructure","0fees")),("equity",("equity","stock","share","etf")),("index",("index","indices")),("commodity",("commodity","commodities","energy","oil","gas")),("precious_metal",("precious metal","gold","silver","copper")),("fx",("forex","foreign exchange","fx"))]
 for n,ms in rules:
  if any(m in s for m in ms): return n
 return "unclassified"
def run(path):
 b=open(path,"rb").read(); sha=hashlib.sha256(b).hexdigest()
 if sha!=ZIP_SHA: raise ValueError("ZIP SHA mismatch")
 z=zipfile.ZipFile(io.BytesIO(b))
 if z.testzip(): raise ValueError("ZIP CRC failure")
 m=json.loads(z.read("manifest.json"))
 if str(m.get("run_id"))!="48133793141" or m.get("execution_status")!="COMPLETED": raise ValueError("manifest mismatch")
 lines=gzip.decompress(z.read("catalogue_snapshot.jsonl.gz")).decode().splitlines(); c=[json.loads(s) for s in lines[1:]]
 e=[x for x in c if x.get("future_type")==1 and x.get("raw_fields",{}).get("positionOpenType") in (2,3) and x.get("state")==0 and x.get("api_allowed") is not False and x.get("symbol")]
 if len(e)!=1167: raise ValueError("eligible cohort mismatch")
 fs=[]; missing=[]
 for x in e:
  try:
   d=pd.read_csv(io.BytesIO(gzip.decompress(z.read("candles/"+x["symbol"]+".csv.gz"))),usecols=["time","close"])
   if d.empty: missing.append(x["symbol"]); continue
   d["symbol"]=x["symbol"]; d["category"]=cat(x); fs.append(d)
  except Exception: missing.append(x["symbol"])
 p=pd.concat(fs,ignore_index=True).sort_values(["symbol","time"]); p.time=p.time.astype("int64"); p.close=p.close.astype(float)
 g=p.groupby("symbol",sort=False); p["ret"]=np.log(p.close/g.close.shift()); p.loc[g.time.diff().ne(86400),"ret"]=np.nan
 p["target"]=g.ret.shift(-1); p["target_time"]=g.time.shift(-1); p=p[p.target_time-p.time==86400].copy()
 p["date"]=pd.to_datetime(p.time,unit="s",utc=True).dt.strftime("%Y-%m-%d"); p["target_date"]=pd.to_datetime(p.target_time,unit="s",utc=True).dt.strftime("%Y-%m-%d")
 cd=p.groupby(["category","date"]).ret.agg(["sum","count"]); p=p.join(cd,on=["category","date"]); p["own_lag"]=p.ret; p["peer"]=(p["sum"]-p.ret)/(p["count"]-1); p.loc[p["count"]<6,"peer"]=np.nan
 tr=p[(p.date>="2021-01-21")&(p.date<="2023-12-26")].dropna(subset=["target","own_lag","peer"]); oo=p[(p.target_date>="2024-01-01")&(p.target_date<="2026-12-03")].dropna(subset=["target","own_lag","peer"])
 nt=tr.groupby("symbol").size(); no=oo.groupby("symbol").size(); sy=sorted(set(nt[nt>=100].index)&set(no[no>=20].index)); tr=tr[tr.symbol.isin(sy)].copy(); oo=oo[oo.symbol.isin(sy)].copy()
 mu=tr.groupby("symbol")[["target","own_lag","peer"]].mean()
 for d in (tr,oo):
  for col in ("target","own_lag","peer"): d["d_"+col]=d[col]-d.symbol.map(mu[col])
 cb=np.linalg.lstsq(tr[["d_own_lag"]],tr.d_target,rcond=None)[0]; ca=np.linalg.lstsq(tr[["d_own_lag","d_peer"]],tr.d_target,rcond=None)[0]
 oo["pb"]=oo.symbol.map(mu.target)+oo.d_own_lag*cb[0]; oo["pa"]=oo.symbol.map(mu.target)+oo.d_own_lag*ca[0]+oo.d_peer*ca[1]
 oo["eb"]=(oo.target-oo.pb)**2; oo["ea"]=(oo.target-oo.pa)**2; dm=oo.groupby("target_date")[["eb","ea"]].mean().sort_index(); dif=(dm.ea-dm.eb).to_numpy()
 rng=np.random.default_rng(20261211); boot=np.empty(5000); n=len(dif)
 for k in range(5000):
  ix=[]
  while len(ix)<n:
   s=int(rng.integers(0,n)); ix.extend((s+j)%n for j in range(7))
  boot[k]=dif[np.asarray(ix[:n])].mean()
 ci=np.quantile(boot,[.025,.975]); cats=oo.groupby("category").agg(symbols=("symbol","nunique"),observations=("target","size"),dates=("target_date","nunique")).to_dict("index")
 return {"hypothesis_id":"MEXC-CROSS-ASSET-LAGGED-RETURN-DIFFUSION-2026-12-11","disposition":"TEST_COMPLETED_REJECT" if ci[0]>0 else ("TEST_COMPLETED_ADVANCE" if ci[1]<0 else "TEST_COMPLETED_INCONCLUSIVE"),"claim_type":"FORECAST_DIAGNOSTIC_NOT_TRADING_ALPHA","source":{"run_id":"48133793141","artifact_id":16212166674,"zip_sha256":sha,"catalogue_records":len(c),"eligible_instruments":len(e),"category_counts":dict(Counter(cat(x) for x in e)),"candle_files_loaded":len(fs),"missing_or_unreadable":missing,"source_acceptance":"NOT_ESTABLISHED","historical_universe_acceptance":"NOT_ESTABLISHED"},"counts":{"model_ready_symbols":len(sy),"training_rows":len(tr),"oos_rows":len(oo),"oos_dates":len(dm),"oos_category":cats},"coefficients":{"baseline_own_lag":float(cb[0]),"augmented_own_lag":float(ca[0]),"peer_lag":float(ca[1])},"metrics":{"baseline_date_first_mse":float(dm.eb.mean()),"augmented_date_first_mse":float(dm.ea.mean()),"difference":float(dm.ea.mean()-dm.eb.mean()),"relative_change":float(dm.ea.mean()/dm.eb.mean()-1),"bootstrap_95_interval":[float(ci[0]),float(ci[1])]},"limitations":["forecast only, not trading alpha","daily bars cannot resolve intraday lead-lag","current-catalogue survivor cohort","only crypto and unclassified contributed OOS","in-session exploratory freeze"]}
if __name__=="__main__":
 ap=argparse.ArgumentParser(); ap.add_argument("--zip",required=True); ap.add_argument("--out",required=True); a=ap.parse_args(); o=run(a.zip); open(a.out,"w").write(json.dumps(o,indent=2,sort_keys=True)+"\n"); print(json.dumps(o,indent=2,sort_keys=True))
