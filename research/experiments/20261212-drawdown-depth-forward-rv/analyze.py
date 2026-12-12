#!/usr/bin/env python3
import argparse, csv, gzip, io, json, zipfile, hashlib, math
from collections import defaultdict
from datetime import datetime, timezone
import numpy as np
import pandas as pd

EXPECTED="eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de"
def eligible(x):
    try:
        return int(x.get("futureType",0))==1 and int(x.get("positionOpenType",0)) in (2,3) and int(x.get("state",0))==0 and x.get("apiAllowed") is not False and bool(str(x.get("symbol","")).strip())
    except (TypeError,ValueError): return False
def category(x):
    s=" ".join(str(x.get(k,"")).lower() for k in ("underlyingType","underlyingSubType","category","conceptPlate","assetClass","displayNameEn","baseCoinName"))
    rules=[("crypto",("crypto","digital asset","digital_asset","trade-zone-mainly","layer1","layer 1","layer2","layer 2","pow","proof of work","defi","meme","nft","web3","gaming","depin","infrastructure","0fees")),("equity",("equity","stock","share","etf")),("index",("index","indices")),("commodity",("commodity","energy","oil","gas")),("precious_metal",("precious metal","gold","silver","copper")),("fx",("forex","foreign exchange","fx"))]
    for c,ms in rules:
        if any(m in s for m in ms): return c
    return "unclassified"
def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--archive",required=True); ap.add_argument("--out",required=True)
    a=ap.parse_args()
    raw=open(a.archive,"rb").read()
    assert hashlib.sha256(raw).hexdigest()==EXPECTED
    z=zipfile.ZipFile(io.BytesIO(raw)); assert z.testzip() is None
    manifest=json.loads(z.read("manifest.json")); assert manifest["run_id"]=="48133793141"
    cat=json.loads(z.read("raw/contract_detail.json"))["data"]
    cohort=sorted((x for x in cat if eligible(x)),key=lambda x:x["symbol"]); assert len(cohort)==1167
    quarantine={}
    for n in z.namelist():
        if n.startswith("quarantine/") and n.endswith(".jsonl"):
            for line in z.read(n).decode().splitlines():
                q=json.loads(line); quarantine.setdefault(q["symbol"],set()).add(int(q["time"]))
    rows=[]
    for inst in cohort:
        sym=inst["symbol"]; member="candles/"+sym+".csv.gz"
        if member not in z.namelist(): continue
        d=pd.read_csv(io.BytesIO(z.read(member)),compression="gzip")
        d=d[~d.time.astype("int64").isin(quarantine.get(sym,set()))].sort_values("time")
        ts=d.time.to_numpy(np.int64); c=d.close.to_numpy(float); n=len(d)
        r=np.full(n,np.nan); ok=np.zeros(n,bool)
        if n>1:
            ok[1:]=np.diff(ts)==86400; r[1:]=np.log(c[1:]/c[:-1]); r[1:][~ok[1:]]=np.nan
        for i in range(28,n-5):
            if not ok[i] or ts[i+5]-ts[i]!=432000 or not np.isfinite(r[i-27:i+6]).all(): continue
            dd=math.log(c[i]/np.max(c[i-19:i+1]))
            rv1=r[i]**2; rv7=float(np.sum(r[i-6:i+1]**2)); rv28=float(np.sum(r[i-27:i+1]**2)); y=float(np.sum(r[i+1:i+6]**2))
            if min(rv1,rv7,rv28,y)<=0: continue
            rows.append((sym,category(inst),str(inst.get("quoteCoin","")),int(ts[i]),dd,rv1,rv7,rv28,y))
    d=pd.DataFrame(rows,columns=["symbol","category","quote","ts","dd20","rv1","rv7","rv28","rv5"])
    d["date"]=pd.to_datetime(d.ts,unit="s",utc=True)
    tr=d[(d.date>="2021-01-01")&(d.date<="2023-12-26")]; te=d[(d.date>="2024-01-01")&(d.date<="2026-12-07")]
    pred=[]
    for sym,g in tr.groupby("symbol"):
        if len(g)<100: continue
        X=np.column_stack([np.ones(len(g)),np.log(g.rv1),np.log(g.rv7),np.log(g.rv28)])
        Xa=np.column_stack([X,g.dd20]); y=np.log(g.rv5.to_numpy())
        b=np.linalg.lstsq(X,y,rcond=None)[0]; ba=np.linalg.lstsq(Xa,y,rcond=None)[0]
        sm=np.exp(y-X@b).mean(); sma=np.exp(y-Xa@ba).mean()
        h=te[te.symbol==sym]
        if h.empty: continue
        Xo=np.column_stack([np.ones(len(h)),np.log(h.rv1),np.log(h.rv7),np.log(h.rv28)])
        Xao=np.column_stack([Xo,h.dd20]); yy=h.rv5.to_numpy()
        pb=np.exp(np.clip(Xo@b,-60,40))*sm; pa=np.exp(np.clip(Xao@ba,-60,40))*sma
        lb=yy/pb-np.log(yy/pb)-1; la=yy/pa-np.log(yy/pa)-1
        for j,(_,v) in enumerate(h.iterrows()): pred.append((v.date,sym,v.category,v.quote,v.dd20,lb[j],la[j]))
    p=pd.DataFrame(pred,columns=["date","symbol","category","quote","dd20","base_loss","aug_loss"])
    daily=p.groupby("date")[["base_loss","aug_loss"]].mean(); daily["delta"]=daily.aug_loss-daily.base_loss
    rng=np.random.default_rng(20261212); x=daily.delta.to_numpy(); boot=[]
    for _ in range(5000):
        ix=[]
        while len(ix)<len(x):
            s=int(rng.integers(0,len(x))); ix.extend((s+np.arange(7))%len(x))
        boot.append(float(x[np.asarray(ix[:len(x)])].mean()))
    out={"rows":len(d),"train_rows":len(tr),"eligible_symbols":int(d[d.date<="2023-12-26"].groupby("symbol").size().ge(100).sum()),"oos_rows":len(p),"oos_symbols":int(p.symbol.nunique()),"oos_dates":len(daily),"baseline_qlike":float(daily.base_loss.mean()),"augmented_qlike":float(daily.aug_loss.mean()),"delta":float(daily.delta.mean()),"ci95":np.quantile(boot,[.025,.975]).tolist()}
    import os
    os.makedirs(a.out,exist_ok=True); daily.to_csv(a.out+"/daily_losses.csv"); p.to_csv(a.out+"/oos_predictions.csv.gz",index=False,compression="gzip"); json.dump(out,open(a.out+"/results.json","w"),indent=2)
    print(json.dumps(out,indent=2))
if __name__=="__main__": main()
