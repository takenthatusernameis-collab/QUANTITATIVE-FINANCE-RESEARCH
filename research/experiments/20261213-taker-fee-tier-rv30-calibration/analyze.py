#!/usr/bin/env python3
"""Primary reproduction for the MEXC taker-fee/RV30 calibration study."""
import argparse, csv, gzip, hashlib, io, json, zipfile
import numpy as np
import pandas as pd
import statsmodels.api as sm

EXPECTED="eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de"
ap=argparse.ArgumentParser()
ap.add_argument("archive")
args=ap.parse_args()
raw=open(args.archive,"rb").read()
assert hashlib.sha256(raw).hexdigest()==EXPECTED
z=zipfile.ZipFile(io.BytesIO(raw)); assert z.testzip() is None
manifest=json.loads(z.read("manifest.json"))
coverage=pd.read_csv(io.BytesIO(z.read("coverage.csv"))).set_index("symbol")
records=[json.loads(x) for x in gzip.decompress(z.read("catalogue_snapshot.jsonl.gz")).decode().splitlines()[1:]]
eligible=[]
for rec in records:
    f=rec["raw_fields"]
    if f.get("futureType")==1 and f.get("positionOpenType") in (2,3) and f.get("state")==0 and f.get("apiAllowed") is not False and str(f.get("symbol","")).strip():
        eligible.append((rec["symbol"],f))
assert len(eligible)==1167
dates=pd.date_range("2026-11-08","2026-12-07",freq="D",tz="UTC")
rows=[]
for symbol,f in eligible:
    c=coverage.loc[symbol]; blob=z.read(c.candle_file)
    assert hashlib.sha256(blob).hexdigest()==c.candle_file_sha256
    d=pd.read_csv(io.BytesIO(gzip.decompress(blob)))
    for k in ("open","high","low","close","time"): d[k]=pd.to_numeric(d[k],errors="coerce")
    d["date"]=pd.to_datetime(d.time,unit="s",utc=True).dt.floor("D")
    d=d.sort_values("time")
    window=d[d.date.between(pd.Timestamp("2026-11-07",tz="UTC"),pd.Timestamp("2026-12-07",tz="UTC"))]
    assert not window.date.duplicated().any(), f"duplicate daily candle date: {symbol}"
    valid=np.isfinite(d[["open","high","low","close"]].to_numpy(float)).all(axis=1)
    valid &= (d.low<=d[["open","close"]].min(axis=1)) & (d.high>=d[["open","close"]].max(axis=1)) & (d.low<=d.high) & (d[["open","high","low","close"]]>0).all(axis=1)
    d=d.loc[valid,["date","close"]].drop_duplicates("date",keep="last").set_index("date").sort_index()
    close=d.close.reindex(pd.date_range("2026-11-07","2026-12-07",freq="D",tz="UTC"))
    if close.notna().all() and np.isfinite(close.to_numpy()).all() and (close>0).all():
        r=np.log(close.to_numpy()[1:]/close.to_numpy()[:-1])
        fee=float(f["takerFeeRate"]); lev=float(f["maxLeverage"])
        if np.isfinite(fee) and fee>=0 and np.isfinite(lev) and lev>=0:
            rows.append((symbol,np.log1p(10000*fee),np.log1p(lev),np.log(np.mean(r*r)),str(f["quoteCoin"]),str(f["typeLabel"])))
df=pd.DataFrame(rows,columns=["symbol","x","loglev","y","quote","type"])
assert len(df)==1100
q=pd.get_dummies(df.quote,prefix="quote",drop_first=True,dtype=float)
X0=sm.add_constant(pd.concat([q,df[["loglev"]]],axis=1))
X1=X0.join(df[["x"]])
m0=sm.OLS(df.y,X0).fit()
m1=sm.OLS(df.y,X1).fit(cov_type="HC3")
# Frisch-Waugh residualization and fixed-stratum permutation.
b=np.asarray(X0,float); y=df.y.to_numpy(); x=df.x.to_numpy()
yr=y-b@np.linalg.lstsq(b,y,rcond=None)[0]; xr=x-b@np.linalg.lstsq(b,x,rcond=None)[0]
groups=[]
for _,ix in df.groupby(["type","quote"]).indices.items():
    ix=np.asarray(ix)
    if len(ix)>=5 and np.std(xr[ix])>1e-12: groups.append(ix)
rng=np.random.default_rng(20261213); obs=np.dot(xr,yr)/np.dot(xr,xr); sims=np.empty(5000)
for k in range(5000):
    xp=xr.copy()
    for ix in groups: xp[ix]=rng.permutation(xp[ix])
    sims[k]=np.dot(xp,yr)/np.dot(xp,xp)
out={"n":len(df),"coefficient":float(m1.params.x),"hc3_se":float(m1.bse.x),"ci95":m1.conf_int().loc["x"].tolist(),"adj_r2_base":float(m0.rsquared_adj),"adj_r2_aug":float(m1.rsquared_adj),"permutation_p":float((1+(sims<=obs).sum())/5001),"permutation_strata":[len(g) for g in groups],"max_leverage":float(m1.get_influence().hat_matrix_diag.max())}
print(json.dumps(out,indent=2))
