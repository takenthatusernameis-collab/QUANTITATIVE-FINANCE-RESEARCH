#!/usr/bin/env python3
"""Offline reproducible HAR-RV forecast diagnostic from the pinned MEXC archive."""
import argparse, csv, gzip, hashlib, io, json, zipfile
from collections import defaultdict
import numpy as np
import pandas as pd

ZIP_SHA = "eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de"
RUN_ID = "48133793141"
ARTIFACT_ID = 16212166674
MIN_TRAIN = 100
BOOTSTRAPS = 5000
BLOCK = 7
SEED = 20261211

def classify(row):
    vals=[row.get("conceptPlate",[]),row.get("displayNameEn"),row.get("baseCoinName")]
    s=" ".join(str(v).lower() for v in vals if v is not None)
    rules=[
      ("crypto",("crypto","digital asset","digital_asset","trade-zone-mainly","layer1","layer 1","layer2","layer 2","pow","proof of work","defi","meme","nft","web3","gaming","depin","infrastructure","0fees")),
      ("equity",("equity","stock","share","etf")),("index",("index","indices")),
      ("commodity",("commodity","commodities","energy","oil","gas")),
      ("precious_metal",("precious metal","gold","silver","copper")),("fx",("forex","foreign exchange","fx"))]
    for name,markers in rules:
        if any(m in s for m in markers): return name
    return "unclassified"

def load(path):
    blob=open(path,"rb").read()
    sha=hashlib.sha256(blob).hexdigest()
    if sha!=ZIP_SHA: raise ValueError(f"ZIP SHA mismatch: {sha}")
    z=zipfile.ZipFile(io.BytesIO(blob))
    if z.testzip(): raise ValueError("ZIP CRC failure")
    m=json.loads(z.read("manifest.json"))
    if str(m.get("run_id"))!=RUN_ID or m.get("execution_status")!="COMPLETED": raise ValueError("manifest mismatch")
    c=json.loads(z.read("raw/contract_detail.json"))
    if c.get("success") is not True: raise ValueError("catalogue failure")
    instruments=[r for r in c["data"] if r.get("futureType")==1 and r.get("positionOpenType") in (2,3) and r.get("state")==0 and r.get("apiAllowed") is not False and str(r.get("symbol","")).strip()]
    if len(instruments)!=1167: raise ValueError("eligible cohort count mismatch")
    frames=[]
    for inst in instruments:
        raw=gzip.decompress(z.read(f"candles/{inst['symbol']}.csv.gz"))
        df=pd.read_csv(io.BytesIO(raw))
        if df.empty: continue
        df["symbol"]=inst["symbol"]; df["category"]=classify(inst)
        frames.append(df)
    panel=pd.concat(frames,ignore_index=True)
    return panel, instruments, sha

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--zip",required=True); ap.add_argument("--out",required=True)
    a=ap.parse_args()
    p,instruments,sha=load(a.zip)
    eligible_candle_rows=len(p)
    p=p.sort_values(["symbol","time"])
    p["date"]=pd.to_datetime(p.time,unit="s",utc=True)
    g=p.groupby("symbol",sort=False)
    p["ret"]=g.close.transform(lambda x:np.log(x).diff())
    p.loc[g.time.diff().ne(86400),"ret"]=np.nan
    p["r2"]=p.ret.pow(2)
    p["rv1"]=p.r2
    p["rv5"]=g.r2.transform(lambda x:x.rolling(5,min_periods=5).mean())
    p["rv22"]=g.r2.transform(lambda x:x.rolling(22,min_periods=22).mean())
    p["rv20sum"]=g.r2.transform(lambda x:x.rolling(20,min_periods=20).sum())
    future=[g.r2.shift(-k).rename(f"f{k}") for k in range(1,6)]
    p=pd.concat([p,*future],axis=1)
    p["target5"]=p[[f"f{k}" for k in range(1,6)]].sum(axis=1,min_count=5)
    cols=["rv1","rv5","rv22","rv20sum","target5"]
    p=p.dropna(subset=cols).copy()
    for c in ["rv1","rv5","rv22","rv20sum"]: p["l_"+c]=np.log(p[c].clip(lower=1e-14))
    p["logy"]=np.log(p.target5.clip(lower=1e-14))
    train=p[(p.date>="2021-01-21")&(p.date<="2023-12-26")]
    oos=p[(p.date>="2024-01-01")&(p.date<="2026-12-03")]
    predictions=[]; train_eligible=0
    for sym,a0 in train.groupby("symbol"):
        b=oos[oos.symbol==sym]
        if len(a0)<MIN_TRAIN or len(b)<20: continue
        train_eligible+=1
        y=a0.logy.to_numpy()
        xb=np.column_stack([np.ones(len(a0)),a0.l_rv20sum.to_numpy()])
        xh=np.column_stack([np.ones(len(a0)),a0.l_rv1.to_numpy(),a0.l_rv5.to_numpy(),a0.l_rv22.to_numpy()])
        cb=np.linalg.lstsq(xb,y,rcond=None)[0]; ch=np.linalg.lstsq(xh,y,rcond=None)[0]
        sb=np.mean(np.exp(y-xb@cb)); sh=np.mean(np.exp(y-xh@ch))
        for row in b.itertuples():
            pb=float(np.exp(np.clip(np.array([1.,row.l_rv20sum])@cb,-30,10))*sb)
            ph=float(np.exp(np.clip(np.array([1.,row.l_rv1,row.l_rv5,row.l_rv22])@ch,-30,10))*sh)
            yy=float(row.target5)
            if min(pb,ph,yy)>0:
                q=lambda pred: yy/pred-np.log(yy/pred)-1
                predictions.append((sym,int(row.time),row.category,q(pb),q(ph)))
    d=defaultdict(lambda:[[],[]]); cats=defaultdict(lambda:[set(),0])
    for sym,t,c,lb,lh in predictions:
        d[t][0].append(lb); d[t][1].append(lh); cats[c][0].add(sym); cats[c][1]+=1
    dates=sorted(d); diff=np.array([np.mean(d[t][1])-np.mean(d[t][0]) for t in dates])
    rng=np.random.default_rng(SEED); boot=np.empty(BOOTSTRAPS); n=len(diff)
    for k in range(BOOTSTRAPS):
        ix=[]
        while len(ix)<n:
            st=int(rng.integers(0,n)); ix.extend((st+j)%n for j in range(BLOCK))
        boot[k]=np.mean(diff[np.array(ix[:n])])
    base=float(np.mean([np.mean(d[t][0]) for t in dates]))
    aug=float(np.mean([np.mean(d[t][1]) for t in dates]))
    ci=np.quantile(boot,[.025,.975])
    out={
      "hypothesis_id":"MEXC-HAR-RV-MULTI-HORIZON-MEMORY-2026-12-11",
      "disposition":"TEST_COMPLETED_INCONCLUSIVE" if ci[0]<=0<=ci[1] else ("TEST_COMPLETED_ADVANCE" if aug<base else "TEST_COMPLETED_REJECT"),
      "claim_type":"FORECAST_DIAGNOSTIC_NOT_TRADING_ALPHA",
      "source":{"run_id":RUN_ID,"artifact_id":ARTIFACT_ID,"zip_sha256":sha,"catalogue_records":1180,"eligible_instruments":len(instruments),"candle_rows":eligible_candle_rows,"source_acceptance":"NOT_ESTABLISHED","historical_universe_acceptance":"NOT_ESTABLISHED"},
      "design":{"mechanism":"heterogeneous-horizon volatility memory (HAR-RV)","train_utc":["2021-01-21","2023-12-26"],"oos_utc":["2024-01-01","2026-12-03"],"target":"sum of next five squared daily close-to-close log returns","baseline":"per-symbol OLS log(target RV5) ~ intercept + log(trailing 20-day RV sum)","augmented":"per-symbol OLS log(target RV5) ~ intercept + log(daily RV1) + log(mean daily RV5) + log(mean daily RV22)","minimum_training_observations_per_symbol":MIN_TRAIN,"training_target_purge":"last training decision 2023-12-26; all five forward returns end by 2023-12-31","evaluation":"date-first mean QLIKE, equal symbol weight within date","uncertainty":f"{BOOTSTRAPS} circular moving-block bootstrap draws, {BLOCK} dates/block, seed {SEED}"},
      "counts":{"training_symbols_available":int(train.symbol.nunique()),"training_symbols_eligible":train_eligible,"oos_symbols":len(set(x[0] for x in predictions)),"training_observations":int(sum(len(x) for _,x in train.groupby("symbol") if len(x)>=MIN_TRAIN)),"oos_observations":len(predictions),"oos_dates":len(dates),"category_coverage":{k:{"symbols":len(v[0]),"observations":v[1]} for k,v in cats.items()}},
      "metrics":{"baseline_mean_date_qlike":base,"augmented_mean_date_qlike":aug,"augmented_minus_baseline":float(aug-base),"relative_loss_change":float(aug/base-1),"bootstrap_95_interval":[float(ci[0]),float(ci[1])],"bootstrap_median":float(np.median(boot))},
      "interpretation_limits":["forecast diagnostic only; not strategy alpha or causal evidence","current-catalogue survivor cohort, not a point-in-time historical universe","eligible sample excludes instruments without 100 training observations","category readiness is model-specific; no crypto/USDT filter was applied","no funding predictors or portfolio returns used"]}
    with open(a.out,"w") as f: json.dump(out,f,indent=2,sort_keys=True); f.write("\n")
    print(json.dumps(out,indent=2,sort_keys=True))
if __name__=="__main__": main()
