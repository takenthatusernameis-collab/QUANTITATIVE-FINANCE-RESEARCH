#!/usr/bin/env python3
"""Frozen MEXC cross-sectional dispersion forecast; offline only."""
import argparse,csv,datetime as dt,gzip,hashlib,io,json,math,zipfile
from pathlib import Path
import numpy as np
EXPECTED={"zip":"901008ea4d4e35297e21903bb3d958c39d0269be9aa21f72300cba685d152ef6",
"coverage":"e797a7f7fc9771ead9ab5e5cb99683d51f6cfa4af153da2c25b6f3cffbe2664f",
"candle":"82e7b3f7599b90bcf178a72d66e098a03105c21ea1ffabfa5baff8adab0f9f24",
"funding":"f9c5319a769870b6f6efe150bf21a9d96f84733acd9c6ec682720b52bc6c62ed",
"cohort":"79cf56bd20e48e99a48d34aa091769205cc78d4f531b975edb1740bf6c0ae9f0"}
def sha(b): return hashlib.sha256(b).hexdigest()
def build(zip_path,out):
    zb=Path(zip_path).read_bytes()
    if sha(zb)!=EXPECTED["zip"]: raise ValueError("ZIP hash mismatch")
    z=zipfile.ZipFile(io.BytesIO(zb)); cb=z.read("coverage.csv")
    if sha(cb)!=EXPECTED["coverage"]: raise ValueError("coverage hash mismatch")
    rows=list(csv.DictReader(io.StringIO(cb.decode())))
    syms=[]; crows=[]; frows=[]; metas=[]
    members=set(z.namelist())
    for r in sorted(rows,key=lambda x:x["symbol"]):
        s=r["symbol"]
        if int(r["future_type"])!=1 or r["state_label_at_catalogue_snapshot"]!="ENABLED" or not s.endswith("_USDT") or "STOCK" in s: continue
        if r["candle_source_status"] not in ("COMPLETED","REUSED_VALIDATED") or not r["candle_file"]: continue
        if int(r["candle_rows"])<730 or int(r["candle_missing_internal_days"])!=0 or r["candle_last_utc"]!="2026-12-07T00:00:00Z" or r["candle_unobserved_trailing_days_after_last_bar"] not in ("0",""): continue
        cp=z.read(r["candle_file"])
        if sha(cp)!=r["candle_file_sha256"]: raise ValueError("raw candle member hash")
        with gzip.GzipFile(fileobj=io.BytesIO(cp)) as f: cr=list(csv.DictReader(io.StringIO(f.read().decode())))
        ts=[]; localc=[]
        for x in cr:
            t=int(x["time"]); o,h,l,c=map(float,(x["open"],x["high"],x["low"],x["close"]))
            if t%86400 or not all(math.isfinite(v) and v>0 for v in (o,h,l,c)) or not(l<=min(o,c)<=max(o,c)<=h): raise ValueError("bad OHLC")
            ts.append(t); localc.append([s,str(t),format(o,'.15g'),format(h,'.15g'),format(l,'.15g'),format(c,'.15g')])
        if len(cr)!=int(r["candle_rows"]) or ts!=sorted(ts) or len(set(ts))!=len(ts) or any(b-a!=86400 for a,b in zip(ts,ts[1:])): raise ValueError("candle continuity")
        if r["funding_source_status"] not in ("COMPLETED","REUSED_VALIDATED") or r["funding_count_reconciliation"]!="PASS" or int(r["funding_duplicate_rows"])!=0: continue
        fp=z.read(r["funding_file"])
        if sha(fp)!=r["funding_file_sha256"]: raise ValueError("raw funding member hash")
        with gzip.GzipFile(fileobj=io.BytesIO(fp)) as f: fr=list(csv.DictReader(io.StringIO(f.read().decode())))
        if len(fr)!=int(r["funding_rows"]) or len(fr)!=int(r["funding_total_count_reported"]): raise ValueError("funding count")
        prev=-1; localf=[]
        for x in fr:
            t=int(x["settle_time_ms"]); rate=float(x["funding_rate"])
            if x["symbol"]!=s or t%1000 or t//1000<=prev or not math.isfinite(rate): raise ValueError("funding invalid")
            prev=t//1000; localf.append([s,str(t),x["settle_time_utc"],format(rate,'.15g')])
        a=dt.datetime.fromisoformat(localf[0][2].replace("Z","+00:00")); b=dt.datetime.fromisoformat(localf[-1][2].replace("Z","+00:00"))
        if (b-a).total_seconds()<365*86400 or localf[-1][2]<"2026-12-06T00:00:00Z": continue
        syms.append(s); crows.extend(localc); frows.extend(localf)
        metas.append({"symbol":s,"candle_rows":len(localc),"funding_rows":len(localf),"candle_member_sha256":r["candle_file_sha256"],"funding_member_sha256":r["funding_file_sha256"]})
    digest=sha(("\n".join(sorted(syms))+"\n").encode())
    if len(syms)!=256 or digest!=EXPECTED["cohort"]: raise ValueError(f"cohort mismatch {len(syms)} {digest}")
    crows.sort(key=lambda x:(x[0],int(x[1]))); frows.sort(key=lambda x:(x[0],int(x[1])))
    out=Path(out); out.mkdir(parents=True,exist_ok=True)
    def gz(name,header,rr):
        p=out/name
        with p.open("wb") as raw:
            with gzip.GzipFile(fileobj=raw,mode="wb",filename="",mtime=0,compresslevel=9) as g:
                with io.TextIOWrapper(g,encoding="utf-8",newline="") as t:
                    w=csv.writer(t,lineterminator="\n"); w.writerow(header); w.writerows(rr)
        return sha(p.read_bytes())
    ch=gz("candles_panel.csv.gz",["symbol","time","open","high","low","close"],crows)
    fh=gz("funding_panel.csv.gz",["symbol","settle_time_ms","settle_time_utc","funding_rate"],frows)
    if ch!=EXPECTED["candle"] or fh!=EXPECTED["funding"]: raise ValueError("compact panel hash mismatch")
    return {"symbols":sorted(syms),"cohort_sha256":digest,"candle_rows":len(crows),"funding_rows":len(frows),"candle_sha256":ch,"funding_sha256":fh,"members":metas}
def run(data):
    import pandas as pd
    p=Path(data)
    with gzip.open(p/"candles_panel.csv.gz","rt") as f: d=list(csv.DictReader(f))
    symbols=sorted({x["symbol"] for x in d})
    times=sorted({int(x["time"]) for x in d if 1733529600<=int(x["time"])<=1783900800})
    if len(symbols)!=256 or len(times)!=584: raise ValueError("outcome panel must be physically truncated at index 583")
    ix={t:i for i,t in enumerate(times)}; close=np.full((256,584),np.nan); loc={s:i for i,s in enumerate(symbols)}
    for x in d:
        t=int(x["time"])
        if t in ix: close[loc[x["symbol"]],ix[t]]=float(x["close"])
    if not np.isfinite(close).all(): raise ValueError("incomplete 256 x 584 truncated outcome panel")
    r=close[:,1:]/close[:,:-1]-1; R=r.mean(axis=0); D=r.var(axis=0,ddof=0)
    origins=list(range(28,431))+list(range(438,577)); rec=[]
    for t in origins:
        y=float(np.sum(R[t:t+7]**2)); rv1=float(np.sum(R[t-1:t]**2)); rv7=float(np.sum(R[t-7:t]**2)); rv28=float(np.sum(R[t-28:t]**2))
        rec.append((t,y,rv1,rv7,rv28,float(D[t-1])))
    a=np.asarray(rec,float); dev=a[a[:,0]<=430]; val=a[a[:,0]>=438]
    def fit(train,test,n_features):
        X=train[:,2:2+n_features]; mu=X.mean(0); sd=X.std(0)
        if not np.isfinite(sd).all() or (sd<=0).any(): raise ValueError("invalid predictor scale")
        Z=(X-mu)/sd; Xv=(test[:,2:2+n_features]-mu)/sd; y=np.log(train[:,1])
        coef=np.linalg.lstsq(np.c_[np.ones(len(Z)),Z],y,rcond=None)[0]; yp=np.c_[np.ones(len(Xv)),Xv]@coef; f=np.exp(yp)
        if not np.isfinite(f).all() or (f<=0).any(): raise ValueError("invalid exponentiated forecast")
        return coef,mu,sd,f,yp
    b0,mu0,sd0,f0,lp0=fit(dev,val,3); b1,mu1,sd1,f1,lp1=fit(dev,val,4)
    def qlike(y,f): return y/f-np.log(y/f)-1
    q0=qlike(val[:,1],f0); q1=qlike(val[:,1],f1); diff=q0-q1
    rng=np.random.default_rng(20261209); boots=[]; n=len(diff)
    for _ in range(5000):
        starts=rng.integers(0,n,size=math.ceil(n/7)); ids=[]
        for st in starts: ids.extend((st+j)%n for j in range(7))
        boots.append(float(diff[np.asarray(ids[:n])].mean()))
    ci=np.quantile(boots,[.025,.975])
    base_rmse=float(np.sqrt(np.mean((np.log(val[:,1])-lp0)**2))); aug_rmse=float(np.sqrt(np.mean((np.log(val[:,1])-lp1)**2)))
    mean_target=float(dev[:,1].mean()); r2=float(1-np.sum((val[:,1]-mean_target)**2)/np.sum((val[:,1]-val[:,1].mean())**2))
    result={"task_id":"MEXC-CROSS-SECTIONAL-DISPERSION-VOL-FORECAST-2026-12-09","decision":"INCONCLUSIVE","development_origins":[28,430],"validation_origins":[438,576],"development_n":len(dev),"validation_n":len(val),"features":["aggregate_RV1","aggregate_RV7","aggregate_RV28","cross_sectional_return_variance"],"target":"next-seven-day sum of squared equal-weight cohort returns","baseline_coefficients":b0.tolist(),"augmented_coefficients":b1.tolist(),"augmented_predictor_mean":mu1.tolist(),"augmented_predictor_std":sd1.tolist(),"validation_mean_qlike_baseline":float(q0.mean()),"validation_mean_qlike_augmented":float(q1.mean()),"validation_mean_qlike_improvement":float(diff.mean()),"bootstrap_ci_95":ci.tolist(),"bootstrap_replicates":5000,"block_length":7,"seed":20261209,"validation_log_rmse_baseline":base_rmse,"validation_log_rmse_augmented":aug_rmse,"validation_pooled_oos_r2_vs_development_mean":r2,"validation_target_mean":float(val[:,1].mean()),"validation_forecast_min_max":{"baseline":[float(f0.min()),float(f0.max())],"augmented":[float(f1.min()),float(f1.max())]},"source_acceptance":"NOT_ESTABLISHED","historical_universe_acceptance":"NOT_ESTABLISHED","interpretation":"exploratory aggregate volatility predictive diagnostic; no causal or tradability claim"}
    return result,val,diff
if __name__=="__main__":
    ap=argparse.ArgumentParser(); ap.add_argument("--artifact",required=True); ap.add_argument("--data",required=True); ap.add_argument("--out",required=True); a=ap.parse_args()
    print(json.dumps(build(a.artifact,a.data),indent=2))
    result,_,_=run(a.data); Path(a.out).write_text(json.dumps(result,indent=2,sort_keys=True,allow_nan=False)+"\n")
    print(json.dumps(result,indent=2))
