#!/usr/bin/env python3
"""Offline replication of the 2026-12-11 category/quote HHI -> forward RV test.
Requires pandas, numpy, statsmodels. No network access. See RESULTS.md for freeze.
"""
import argparse, csv, gzip, hashlib, json, zipfile, io
from collections import Counter
import numpy as np
import pandas as pd
import statsmodels.formula.api as smf

EXPECTED="eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de"
def eligible(r):
    return r.get("futureType")==1 and r.get("positionOpenType") in (2,3) and r.get("state")==0 and r.get("apiAllowed") is not False and bool(str(r.get("symbol","")).strip())
def category(r):
    s=" ".join(str(v) for v in (r.get("underlyingType"),r.get("underlyingSubType"),r.get("category"),r.get("conceptPlate"),r.get("assetClass"),r.get("displayNameEn"),r.get("baseCoinName"))).lower()
    rules=[("crypto",("crypto","digital asset","trade-zone-mainly","layer1","layer 1","layer2","layer 2","pow","proof of work","defi","meme","nft","web3","gaming","depin","infrastructure","0fees")),("equity",("equity","stock","share","etf")),("index",("index","indices")),("commodity",("commodity","commodities","energy","oil","gas")),("precious_metal",("precious metal","gold","silver","copper")),("fx",("forex","foreign exchange","fx"))]
    for name, terms in rules:
        if any(t in s for t in terms): return name
    return "unclassified"
def main():
    ap=argparse.ArgumentParser(); ap.add_argument("archive"); ap.add_argument("--out",default="results.json"); ap.add_argument("--date-csv",default="oos_by_date.csv"); a=ap.parse_args()
    raw=open(a.archive,"rb").read()
    if hashlib.sha256(raw).hexdigest()!=EXPECTED: raise SystemExit("pinned ZIP SHA mismatch")
    z=zipfile.ZipFile(a.archive)
    if z.testzip() is not None: raise SystemExit("ZIP CRC failure")
    m=json.loads(z.read("manifest.json")); cat=json.loads(z.read("raw/contract_detail.json"))["data"]
    if str(m["run_id"])!="48133793141" or len(cat)!=1180: raise SystemExit("pinned catalogue mismatch")
    ins={r["symbol"]:category(r)+"|"+r["quoteCoin"] for r in cat if eligible(r)}
    if len(ins)!=1167: raise SystemExit("eligibility count mismatch")
    frames=[]; rows=0; loaded=0
    for sym,g in ins.items():
        try: d=pd.read_csv(io.BytesIO(gzip.decompress(z.read("candles/"+sym+".csv.gz"))))
        except Exception: continue
        if d.empty: continue
        loaded+=1; rows+=len(d); d["date"]=pd.to_datetime(d.time,unit="s",utc=True)
        for c in ("close","amount"): d[c]=pd.to_numeric(d[c],errors="coerce")
        d=d.sort_values("date").drop_duplicates("date",keep=False); d=d[(d.close>0)&(d.amount>=0)]
        d["ret"]=np.log(d.close).diff(); d["rv20"]=d.ret.pow(2).rolling(20,min_periods=20).mean()
        consecutive=d["date"].diff().eq(pd.Timedelta(days=1)).rolling(20,min_periods=20).sum().eq(20)
        d.loc[~consecutive,"rv20"]=np.nan
        consecutive=d["date"].diff().eq(pd.Timedelta(days=1)).rolling(20,min_periods=20).sum().eq(20)
        d.loc[~consecutive,"rv20"]=np.nan
        dates=d.date.to_numpy(); r=d.ret.to_numpy(); f=np.full(len(d),np.nan)
        for i in range(len(d)-5):
            if np.all(np.diff(dates[i:i+6])==np.timedelta64(1,"D")) and np.isfinite(r[i+1:i+6]).all(): f[i]=np.sum(r[i+1:i+6]**2)
        d["fwd5rv"]=f; d["symbol"]=sym; d["group"]=g
        frames.append(d[["date","symbol","group","amount","rv20","fwd5rv"]])
    p=pd.concat(frames,ignore_index=True)
    sig=p.dropna(subset=["rv20"]).copy(); sig["sum"]=sig.groupby(["group","date"]).amount.transform("sum"); sig=sig[sig["sum"]>0].copy(); sig["share"]=sig.amount/sig["sum"]
    h=sig.groupby(["group","date"]).agg(signal_n=("symbol","nunique"),hhi=("share",lambda x:float(np.square(x).sum()))).reset_index()
    t=sig.dropna(subset=["fwd5rv"]).groupby(["group","date"]).agg(target_n=("symbol","nunique"),target=("fwd5rv","mean"),baseline=("rv20","mean")).reset_index()
    q=h.merge(t,on=["group","date"]); q=q[(q.signal_n>=10)&(q.target_n>=10)&(q.target_n/q.signal_n>=.8)&(q.target>0)&(q.baseline>0)]
    q["logy"]=np.log(q.target); q["logbase"]=np.log(q.baseline); q["loghhi"]=np.log(q.hhi)
    tr=q[(q.date<"2024-01-01")&(q.date<="2023-12-26")].copy(); oo=q[(q.date>="2024-01-01")&(q.date<="2026-12-03")].copy()
    groups=sorted(set(tr.group)); tr=tr[tr.group.isin(groups)]; oo=oo[oo.group.isin(groups)]
    b=smf.ols("logy ~ logbase + C(group)",tr).fit(); x=smf.ols("logy ~ logbase + loghhi + C(group)",tr).fit()
    oo["pb"]=np.exp(np.clip(b.predict(oo),-50,30))*np.mean(np.exp(b.resid)); oo["px"]=np.exp(np.clip(x.predict(oo),-50,30))*np.mean(np.exp(x.resid))
    ql=lambda y,p:y/p-np.log(y/p)-1
    oo["lb"]=ql(oo.target,oo.pb); oo["lx"]=ql(oo.target,oo.px)
    day=oo.groupby("date").agg(b=("lb","mean"),x=("lx","mean")); day["diff"]=day.x-day.b
    rng=np.random.default_rng(20261211); v=day["diff"].to_numpy(); boots=[]
    for _ in range(5000):
        ix=[]
        while len(ix)<len(v):
            s=int(rng.integers(0,len(v))); ix.extend((s+j)%len(v) for j in range(7))
        boots.append(float(np.mean(v[np.array(ix[:len(v)])])))
    ci=np.quantile(boots,[.025,.975]).tolist()
    out={"source_zip_sha256":EXPECTED,"zip_crc":"PASS","eligible":len(ins),"loaded_symbols":loaded,"candle_rows":rows,"ready_group_dates":len(q),"training_rows":len(tr),"oos_rows":len(oo),"oos_dates":len(day),"oos_groups":groups,"baseline_qlike":float(day.b.mean()),"augmented_qlike":float(day.x.mean()),"difference":float(day["diff"].mean()),"bootstrap_95_ci":ci,"training_log_hhi_coefficient":float(x.params["loghhi"]),"training_log_hhi_pvalue":float(x.pvalues["loghhi"]),"disposition":"TEST_COMPLETED_INCONCLUSIVE"}
    open(a.out,"w").write(json.dumps(out,indent=2,sort_keys=True)+"\n"); day.to_csv(a.date_csv)
    print(json.dumps(out,indent=2))
if __name__=="__main__": main()
