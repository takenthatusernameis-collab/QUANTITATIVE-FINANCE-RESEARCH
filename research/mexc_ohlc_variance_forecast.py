#!/usr/bin/env python3
"""Frozen MEXC Garman–Klass incremental variance forecast replication."""
from pathlib import Path
import argparse,csv,gzip,hashlib,io,json,zipfile
import numpy as np,pandas as pd
from sklearn.linear_model import LinearRegression

ZIP="901008ea4d4e35297e21903bb3d958c39d0269be9aa21f72300cba685d152ef6"
COV="e797a7f7fc9771ead9ab5e5cb99683d51f6cfa4af153da2c25b6f3cffbe2664f"
RAW="53ad457038f46ef703fd1dbcb0f327ac342645cd59233d839ae688c29b257f51"
CAT="8b6aee4664dcf624119e179942233de3975dad40b55e62af5b0784a22c17ac50"
SYMS="79cf56bd20e48e99a48d34aa091769205cc78d4f531b975edb1740bf6c0ae9f0"
N=584; START=pd.Timestamp("2024-12-07",tz="UTC"); CAL=pd.date_range(START,periods=N,freq="D")
DEV=np.arange(28,431); VAL=np.arange(438,577); EPS=1e-12
def sha(b): return hashlib.sha256(b).hexdigest()
def qlike(y,f):
    if not np.isfinite(f).all() or (f<=0).any(): raise ValueError("invalid forecast")
    r=y/f; return r-np.log(r)-1
def select_symbols(cov):
    out=[]
    for r in cov.itertuples(index=False):
        s=r.symbol
        if not s.endswith("_USDT") or "STOCK" in s: continue
        if r.candle_source_status not in ("COMPLETED","REUSED_VALIDATED") or int(r.candle_rows)<730 or int(r.candle_missing_internal_days)!=0: continue
        if r.candle_last_utc!="2026-12-07T00:00:00Z": continue
        if r.funding_source_status not in ("COMPLETED","REUSED_VALIDATED") or r.funding_count_reconciliation!="PASS" or int(r.funding_duplicate_rows)!=0: continue
        if int(r.funding_rows)!=int(r.funding_total_count_reported): continue
        if (pd.Timestamp(r.funding_last_settle_utc)-pd.Timestamp(r.funding_first_settle_utc)).total_seconds()<31536000: continue
        if pd.Timestamp(r.funding_last_settle_utc)<pd.Timestamp("2026-12-06T00:00:00Z"): continue
        out.append(s)
    return sorted(out)
def load_prefix(path):
    z=zipfile.ZipFile(path)
    if z.testzip() is not None or sha(Path(path).read_bytes())!=ZIP: raise ValueError("archive integrity/SHA failure")
    cb=z.read("coverage.csv")
    if sha(cb)!=COV: raise ValueError("coverage SHA mismatch")
    raw=z.read("raw/contract_detail.json")
    if sha(raw)!=RAW or sha(z.read("catalogue_snapshot.jsonl.gz"))!=CAT: raise ValueError("catalogue evidence hash mismatch")
    cov=pd.read_csv(io.BytesIO(cb)); syms=select_symbols(cov)
    if len(syms)!=256 or sha(("\n".join(syms)+"\n").encode())!=SYMS: raise ValueError("cohort mismatch")
    recs=json.loads(raw)["data"]; by={x["symbol"]:x for x in recs}
    if len(recs)!=1184 or len(by)!=1184: raise ValueError("catalogue cardinality mismatch")
    arr=[np.empty((N,256)) for _ in range(4)]
    start=int(START.timestamp()); stop=int(pd.Timestamp("2026-07-14T00:00:00Z").timestamp())
    for j,s in enumerate(syms):
        r=cov.loc[cov.symbol.eq(s)].iloc[0]; identity=by[s]
        if not (identity.get("futureType")==1 and identity.get("quoteCoin")=="USDT" and identity.get("settleCoin")=="USDT" and float(identity.get("contractSize",0))>0): raise ValueError("contract identity: "+s)
        for file_col,hash_col in [("candle_file","candle_file_sha256"),("funding_file","funding_file_sha256")]:
            if sha(z.read(r[file_col]))!=r[hash_col]: raise ValueError("raw member hash: "+s+" "+file_col)
        if r.funding_count_reconciliation!="PASS" or int(r.funding_rows)!=int(r.funding_total_count_reported) or int(r.funding_requests)!=int(r.funding_total_pages_reported): raise ValueError("funding reconciliation: "+s)
        blob=z.read(r.candle_file); rows=[]
        with gzip.GzipFile(fileobj=io.BytesIO(blob)) as gz:
            for row in csv.DictReader(io.TextIOWrapper(gz,encoding="utf-8")):
                t=int(row["time"])
                if t>=stop: break
                if t>=start: rows.append(row)
        if len(rows)!=N: raise ValueError("allowed prefix row count: "+s)
        df=pd.DataFrame(rows); ts=pd.to_datetime(df.time.astype("int64"),unit="s",utc=True)
        if list(ts)!=list(CAL): raise ValueError("calendar: "+s)
        v=df[["open","high","low","close"]].to_numpy(float)
        if not np.isfinite(v).all() or (v<=0).any(): raise ValueError("invalid OHLC: "+s)
        o,h,l,c=v.T
        if not (np.all(l<=np.minimum(o,c)) and np.all(h>=np.maximum(o,c)) and np.all(h>=l)): raise ValueError("OHLC order: "+s)
        for a,x in zip(arr,(o,h,l,c)): a[:,j]=x
    return syms,*arr
def make_rows(o,h,l,c,origins):
    r=(c[1:]/c[:-1]-1)**2; g=.5*np.log(h/l)**2-(2*np.log(2)-1)*np.log(c/o)**2
    if not np.isfinite(g).all() or (g<=0).any(): raise ValueError("invalid GK")
    return [(t,r[t-7:t].mean(0),r[t-28:t].mean(0),g[t-6:t+1].mean(0),r[t:t+7].sum(0)) for t in origins]
def flatten(rows):
    t=[]; ids=[]; xb=[]; xa=[]; y=[]
    for k,a,b,g,z in rows:
        for j in range(256): t.append(k);ids.append(j);xb.append([a[j],b[j]]);xa.append([a[j],b[j],g[j]]);y.append(z[j])
    return np.array(t),np.array(ids),np.array(xb),np.array(xa),np.array(y)
def fit(xd,xv,yd,di,vi):
    mu=xd.mean(0);sd=xd.std(0)
    if not np.isfinite(sd).all() or (sd<=0).any(): raise ValueError("invalid scaling")
    a=(xd-mu)/sd;b=(xv-mu)/sd
    model=LinearRegression().fit(np.column_stack([a,np.eye(256)[di]]),np.log(yd+EPS))
    lp=model.predict(np.column_stack([b,np.eye(256)[vi]])); f=np.exp(lp)
    if not np.isfinite(f).all() or (f<=0).any(): raise ValueError("invalid forecast")
    return f,lp
def concentration(x):
    p=np.sort(np.maximum(x,0))[::-1];return {"positive_total":float(p.sum()),"top1_share":float(p[0]/p.sum()),"top5_share":float(p[:5].sum()/p.sum())}
def run(path):
    syms,o,h,l,c=load_prefix(path)
    _,di,xbd,xad,yd=flatten(make_rows(o,h,l,c,DEV));_,vi,xbv,xav,yv=flatten(make_rows(o,h,l,c,VAL))
    fb,lb=fit(xbd,xbv,yd,di,vi);fa,la=fit(xad,xav,yd,di,vi)
    qb=qlike(yv,fb);qa=qlike(yv,fa);d=qb-qa;ly=np.log(yv+EPS);date=d.reshape(139,256).mean(1)
    rng=np.random.default_rng(20261209);boot=[]
    for _ in range(5000):
        ix=[]
        while len(ix)<139:
            st=int(rng.integers(0,139));ix.extend([(st+k)%139 for k in range(7)])
        boot.append(float(date[np.array(ix[:139])].mean()))
    den=np.sum((yv-yd.mean())**2)
    return {"task_id":"MEXC-OHLC-RANGE-VARIANCE-FORECAST-2026-12-09","decision":"INCONCLUSIVE_NOT_ADVANCED",
      "source":{"zip_sha256":ZIP,"coverage_sha256":COV,"raw_contract_sha256":RAW,"catalogue_snapshot_sha256":CAT,"cohort_sha256":SYMS,"symbols":256,"eligible_bars":584,"final_indices_584_730_read":False,"raw_candle_and_funding_members_verified":256,"funding_rows_reconciled":679301,"compact_panel_hashes_rebuilt":False},
      "chronology":{"development_origins":[28,430],"development_dates":403,"development_observations":len(yd),"validation_origins":[438,576],"validation_dates":139,"validation_observations":len(yv),"target_horizon":7},
      "validation":{"mean_qlike_baseline":float(qb.mean()),"mean_qlike_augmented":float(qa.mean()),"mean_qlike_improvement_baseline_minus_augmented":float(d.mean()),"bootstrap_95_ci_7_date_circular_5000_seed_20261209":np.quantile(boot,[.025,.975]).tolist(),
      "log_rmse_baseline":float(np.sqrt(np.mean((ly-lb)**2))),"log_rmse_augmented":float(np.sqrt(np.mean((ly-la)**2))),
      "oos_r2_baseline_vs_development_mean":float(1-np.sum((yv-fb)**2)/den),"oos_r2_augmented_vs_development_mean":float(1-np.sum((yv-fa)**2)/den),"development_mean_target":float(yd.mean()),
      "maximum_baseline_forecast":float(fb.max()),"maximum_augmented_forecast":float(fa.max()),
      "asset_concentration":concentration(d.reshape(139,256).sum(0)),"date_concentration":concentration(d.reshape(139,256).sum(1)),"positive_improvement_dates":int((date>0).sum()),"validation_dates":139},
      "implementation_sha256":sha(Path(__file__).read_bytes()),"config_sha256":"bf1501512695a6675dfed2447c9ad0e5849bea1acc032ca0642da477d8dd859f",
      "limitations":["Current-catalogue survivor cohort","Source and historical-universe acceptance NOT_ESTABLISHED","Validation exploratory, not pristine OOS","Daily OHLC proxy is not intraday realized variance","Funding publication availability unknown","Compact panel hashes not rebuilt; shared loader not imported","Implementation hash captured after first outcome calculation","No GitHub-hosted CI run"]}
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("zip");p.add_argument("--out",default="RESULTS.json");a=p.parse_args()
    x=run(a.zip);Path(a.out).write_text(json.dumps(x,indent=2,sort_keys=True)+"\n");print(json.dumps(x,indent=2,sort_keys=True))
