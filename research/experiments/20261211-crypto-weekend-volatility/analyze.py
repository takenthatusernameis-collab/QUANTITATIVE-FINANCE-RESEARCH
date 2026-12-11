#!/usr/bin/env python3
"""Reproduce the MEXC crypto weekend absolute-return comparison from the pinned ZIP."""
import argparse, csv, gzip, io, json, math, os, zipfile, collections
import numpy as np
import pandas as pd

def classify(r):
    tags=r.get("conceptPlate") or []
    if not isinstance(tags,list): tags=[tags]
    s=" ".join([str(r.get("typeLabel") or "").lower(),*(str(x).lower() for x in tags)])
    if any(x in s for x in ("mc-trade-zone-stock","usstocks","hkstocks","jpstocks","twstocks","etf")) or str(r.get("typeLabel"))=="2": return "equity_stock_etf"
    if any(x in s for x in ("oil","commodit","energy")) or str(r.get("typeLabel"))=="4": return "commodity_energy"
    if any(x in s for x in ("precious","gold","silver","copper","metals")): return "precious_metals"
    if any(x in s for x in ("forex","foreign-exchange","mc-trade-zone-fx")): return "fx"
    if any(x in s for x in ("index","indices","stockindex")) or str(r.get("typeLabel"))=="3": return "index"
    if any(x in s for x in ("mainly","meme","defi","web3","layer","pow","gaming","depin","ai","0fees","nft")): return "crypto_digital_asset"
    return "unclassified"

def main(path):
    z=zipfile.ZipFile(path)
    cat=json.loads(z.read("raw/contract_detail.json"))["data"]
    symbols={r["symbol"] for r in cat if int(r.get("futureType",0) or 0)==1 and int(r.get("positionOpenType",0) or 0) in (2,3) and int(r.get("state",0) or 0)==0 and r.get("apiAllowed") is not False and classify(r)=="crypto_digital_asset"}
    daily=collections.defaultdict(list)
    for name in z.namelist():
        if not name.startswith("candles/") or not name.endswith(".csv.gz"): continue
        sym=os.path.basename(name)[:-7]
        if sym not in symbols: continue
        with gzip.GzipFile(fileobj=io.BytesIO(z.read(name))) as f:
            prev=None
            for r in csv.DictReader(io.TextIOWrapper(f)):
                t=int(r["time"]); close=float(r["close"])
                if prev and t-prev[0]==86400 and close>0 and prev[1]>0:
                    d=pd.to_datetime(t,unit="s",utc=True).date()
                    daily[d].append(abs(math.log(close/prev[1])))
                prev=(t,close)
    weeks=collections.defaultdict(lambda:{"we":[],"wd":[]})
    for d,vals in daily.items():
        m=d-pd.Timedelta(days=d.weekday())
        (weeks[m]["we"] if d.weekday()>=5 else weeks[m]["wd"]).append(sum(vals)/len(vals))
    oos=[]
    for m,v in weeks.items():
        if len(v["we"])==2 and len(v["wd"])>=4 and pd.Timestamp("2024-01-01").date()<=m<pd.Timestamp("2026-12-08").date():
            oos.append(sum(v["we"])/2-sum(v["wd"])/len(v["wd"]))
    x=np.asarray(sorted(oos),float); rng=np.random.default_rng(20261211); B=10000; L=4; k=math.ceil(len(x)/L); boot=np.empty(B)
    for b in range(B):
        starts=rng.integers(0,len(x),size=k); ix=np.concatenate([(s+np.arange(L))%len(x) for s in starts])[:len(x)]; boot[b]=x[ix].mean()
    print(json.dumps({"selected_symbols":len(symbols),"dates":len(daily),"oos_weeks":len(x),"mean_difference":float(x.mean()),"ci95":np.quantile(boot,[.025,.975]).tolist()},indent=2))
if __name__=="__main__":
    p=argparse.ArgumentParser(); p.add_argument("archive"); main(p.parse_args().archive)
