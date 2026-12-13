#!/usr/bin/env python3
"""Independent offline reproduction. Usage: python independent_reproduce.py artifact.zip"""
import sys,json,gzip,zipfile,hashlib
from io import BytesIO
from pathlib import Path
import numpy as np,pandas as pd,statsmodels.api as sm
from numpy.lib.stride_tricks import sliding_window_view
SHA="eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de"
def main(path):
    assert hashlib.sha256(Path(path).read_bytes()).hexdigest()==SHA
    with zipfile.ZipFile(path) as z:
        assert z.testzip() is None
        manifest=json.loads(z.read("manifest.json"))
        cov=pd.read_csv(BytesIO(z.read("coverage.csv"))).set_index("symbol")
        assert hashlib.sha256(z.read("coverage.csv")).hexdigest()==manifest["coverage_file"]["sha256"]
        cat=[json.loads(x) for x in gzip.decompress(z.read("catalogue_snapshot.jsonl.gz")).decode().splitlines() if x]
        syms={r["symbol"] for r in cat if r.get("record_type")=="instrument" and r.get("future_type")==1 and r.get("raw_fields",{}).get("positionOpenType") in (2,3) and r.get("raw_fields",{}).get("state")==0 and r.get("raw_fields",{}).get("apiAllowed") is not False}
        assert len(syms)==1167
        parts=[]; total=0
        for sym in sorted(syms):
            row=cov.loc[sym]; blob=z.read(row.candle_file)
            assert hashlib.sha256(blob).hexdigest()==row.candle_file_sha256
            d=pd.read_csv(BytesIO(gzip.decompress(blob))).sort_values("time").drop_duplicates("time")
            total+=len(d)
            if len(d)<40: continue
            o,h,l,c=(d[k].to_numpy(float) for k in ("open","high","low","close"))
            assert np.all(h>=np.maximum.reduce([o,c,l])) and np.all(l<=np.minimum.reduce([o,c,h]))
            t=d.time.to_numpy(np.int64); a=d.amount.to_numpy(float); n=len(d)
            r=np.full(n,np.nan); r[1:]=c[1:]/c[:-1]-1; r[~np.r_[False,np.diff(t)==86400]]=np.nan
            with np.errstate(divide="ignore",invalid="ignore"): ill=np.abs(r)/a
            sq=r*r; s=pd.Series(sq)
            rv=[s.rolling(k,min_periods=k).sum().to_numpy() for k in (1,7,28)]
            am=pd.Series(ill).rolling(20,min_periods=20).mean().to_numpy()
            f=np.full(n,np.nan); f[:-5]=sliding_window_view(sq[1:],5).sum(axis=1)
            ok=np.isfinite(rv[0])&np.isfinite(rv[1])&np.isfinite(rv[2])&np.isfinite(am)&np.isfinite(f)&(rv[0]>0)&(rv[1]>0)&(rv[2]>0)&(am>0)&(f>0)
            if ok.any(): parts.append(pd.DataFrame({"symbol":sym,"time":t[ok],"rv1":rv[0][ok],"rv7":rv[1][ok],"rv28":rv[2][ok],"y":f[ok],"am":am[ok]}))
    p=pd.concat(parts,ignore_index=True); p["date"]=pd.to_datetime(p.time,unit="s",utc=True).dt.strftime("%Y-%m-%d")
    p["ly"]=np.log(p.y)
    for c in ("rv1","rv7","rv28"): p["x"+c]=np.log(p[c])
    p["xam"]=np.log(1e8*p.am)
    tr=p[p.date<="2025-12-26"]; te=p[p.date>="2026-01-01"].copy()
    means=tr.groupby("symbol")[["ly","xrv1","xrv7","xrv28","xam"]].mean(); te=te[te.symbol.isin(means.index)]
    def run(cols):
        m=tr.groupby("symbol")[["ly"]+cols].mean()
        yw=tr.ly.to_numpy()-tr.symbol.map(m.ly).to_numpy()
        X=np.column_stack([tr[c].to_numpy()-tr.symbol.map(m[c]).to_numpy() for c in cols])
        fit=sm.OLS(yw,X).fit(); smear=np.mean(np.exp(fit.resid))
        Xt=np.column_stack([te[c].to_numpy()-te.symbol.map(m[c]).to_numpy() for c in cols])
        lp=te.symbol.map(m.ly).to_numpy()+Xt@fit.params
        return fit,lp,np.exp(np.clip(lp,-40,40))*smear,m
    cols=["xrv1","xrv7","xrv28"]
    b,lb,fb,mb=run(cols); a,la,fa,ma=run(cols+["xam"])
    y=te.y.to_numpy(); q0=y/fb-np.log(y/fb)-1; q1=y/fa-np.log(y/fa)-1
    dates=pd.DataFrame({"date":te.date.to_numpy(),"d":q1-q0}).groupby("date").d.mean().sort_index().to_numpy()
    rng=np.random.default_rng(20261213); boot=np.empty(5000); n=len(dates)
    for i in range(len(boot)):
        starts=rng.integers(0,n,size=int(np.ceil(n/7)))
        ix=np.concatenate([(s+np.arange(7))%n for s in starts])[:n]; boot[i]=dates[ix].mean()
    # Two-way symbol/date clustered covariance for the augmented within estimator.
    cols2=cols+["xam"]; X=np.column_stack([tr[c].to_numpy()-tr.symbol.map(ma[c]).to_numpy() for c in cols2])
    yw=tr.ly.to_numpy()-tr.symbol.map(ma.ly).to_numpy(); e=yw-X@a.params
    sc=pd.DataFrame(X*e[:,None],columns=list("abcd")); sc["symbol"]=tr.symbol.to_numpy(); sc["date"]=tr.date.to_numpy()
    def meat(k):
        v=sc.groupby(k)[list("abcd")].sum().to_numpy(); return v.T@v,len(v)
    ms,gs=meat("symbol"); md,gd=meat("date"); mi,_=meat(["symbol","date"])
    ntr=len(tr); k=4; bread=np.linalg.inv(X.T@X)
    V=bread@(gs/(gs-1)*(ntr-1)/(ntr-k)*ms+gd/(gd-1)*(ntr-1)/(ntr-k)*md-mi)@bread
    se=np.sqrt(np.diag(V)); diff=dates.mean()
    print(json.dumps({"active_members":len(syms),"verified_candle_rows":total,"model_ready_symbols":p.symbol.nunique(),"train_rows":len(tr),"train_symbols":tr.symbol.nunique(),"train_dates":tr.date.nunique(),"oos_rows":len(te),"oos_symbols":te.symbol.nunique(),"oos_dates":n,"baseline_qlike":q0.mean(),"augmented_qlike":q1.mean(),"relative_qlike_reduction":1-q1.mean()/q0.mean(),"baseline_log_rmse":np.sqrt(np.mean((np.log(y)-lb)**2)),"augmented_log_rmse":np.sqrt(np.mean((np.log(y)-la)**2)),"illiq_beta":a.params[-1],"illiq_cluster_se":se[-1],"illiq_ci95":[a.params[-1]-1.96*se[-1],a.params[-1]+1.96*se[-1]],"mean_date_qlike_delta":diff,"block_ci95":np.quantile(boot,[.025,.975]).tolist()},indent=2))
if __name__=="__main__": main(sys.argv[1])
