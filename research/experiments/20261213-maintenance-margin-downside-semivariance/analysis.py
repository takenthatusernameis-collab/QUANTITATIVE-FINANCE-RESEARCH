#!/usr/bin/env python3
"""Primary reproduction for the exploratory MEXC maintenance-margin study."""
import argparse, csv, gzip, hashlib, io, json, zipfile
import numpy as np
import pandas as pd
import statsmodels.api as sm
from scipy.stats import spearmanr

SHA="eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de"
RUN="48133793141"
def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("archive")
    args=ap.parse_args()
    raw=open(args.archive,"rb").read()
    assert hashlib.sha256(raw).hexdigest()==SHA
    z=zipfile.ZipFile(io.BytesIO(raw)); assert z.testzip() is None
    m=json.loads(z.read("manifest.json")); assert str(m["run_id"])==RUN
    cat=json.loads(z.read("raw/contract_detail.json"))["data"]
    cov=list(csv.DictReader(io.StringIO(z.read("coverage.csv").decode())))
    cb={r["symbol"]:r for r in cov}
    eligible=[r for r in cat if int(r["futureType"])==1 and int(r["positionOpenType"]) in (2,3) and int(r["state"])==0 and r.get("apiAllowed") is not False and r.get("symbol")]
    assert len(eligible)==1167 and len({r["symbol"] for r in eligible})==1167
    dates=set(int(pd.Timestamp(d,tz="UTC").timestamp()) for d in pd.date_range("2026-11-07","2026-12-07",freq="D"))
    rows=[]
    for r in eligible:
        sym=r["symbol"]; member=cb[sym]["candle_file"]
        payload=z.read(member); assert hashlib.sha256(payload).hexdigest()==cb[sym]["candle_file_sha256"]
        df=pd.read_csv(io.BytesIO(gzip.decompress(payload)))
        df=df[df.time.isin(dates)].sort_values("time")
        if len(df)!=31 or df.time.tolist()!=sorted(dates): continue
        c=df.close.to_numpy(float)
        if not np.isfinite(c).all() or (c<=0).any(): continue
        ret=np.diff(np.log(c)); ds=float(np.minimum(ret,0).dot(np.minimum(ret,0)))
        mm=float(r["maintenanceMarginRate"]); ml=float(r["maxLeverage"])
        if ds<=0 or mm<=0 or ml<=0: continue
        rows.append({"symbol":sym,"y":np.log(ds),"log_mm":np.log(mm),"log_ml":np.log(ml),"typeLabel":str(r.get("typeLabel")),"quoteCoin":str(r.get("quoteCoin"))})
    d=pd.DataFrame(rows); assert len(d)==1100
    fe=pd.get_dummies(d[["typeLabel","quoteCoin"]],drop_first=True,dtype=float)
    X0=sm.add_constant(pd.concat([fe,d[["log_ml"]]],axis=1))
    X1=X0.copy(); X1["log_mm"]=d.log_mm
    a=sm.OLS(d.y,X0).fit(cov_type="HC3"); b=sm.OLS(d.y,X1).fit(cov_type="HC3")
    x=d.log_mm.to_numpy(); y=d.y.to_numpy(); X=X0.to_numpy()
    fitx=X@np.linalg.lstsq(X,x,rcond=None)[0]; rx=x-fitx
    ry=y-X@np.linalg.lstsq(X,y,rcond=None)[0]
    observed=abs(np.corrcoef(ry,rx)[0,1])
    groups=[np.array(ix,dtype=int) for _,ix in d.groupby(["typeLabel","quoteCoin"],sort=True).indices.items() if len(ix)>1]
    rng=np.random.default_rng(20261213); exceed=0
    for _ in range(5000):
        rp=rx.copy()
        for ix in groups: rp[ix]=rng.permutation(rp[ix])
        xp=fitx+rp
        rpx=xp-X@np.linalg.lstsq(X,xp,rcond=None)[0]
        exceed += abs(np.corrcoef(ry,rpx)[0,1]) >= observed
    print(json.dumps({"n":len(d),"baseline_adj_r2":a.rsquared_adj,"augmented_adj_r2":b.rsquared_adj,"coef":b.params.log_mm,"hc3_se":b.bse.log_mm,"p":b.pvalues.log_mm,"ci":b.conf_int().loc["log_mm"].tolist(),"partial_correlation":observed,"freedman_lane_permutation_p":(exceed+1)/5001,"spearman":spearmanr(np.exp(d.log_mm),np.exp(d.y)).statistic},indent=2))
if __name__=="__main__": main()
