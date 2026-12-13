#!/usr/bin/env python3
"""Frozen MEXC relative-tick-granularity/RV30 cross-sectional diagnostic."""
import argparse, csv, hashlib, io, json, zipfile, gzip
import numpy as np, pandas as pd, statsmodels.api as sm
from scipy.stats import spearmanr
EXPECTED="eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de"
def run(path):
    raw=open(path,"rb").read()
    assert hashlib.sha256(raw).hexdigest()==EXPECTED
    z=zipfile.ZipFile(io.BytesIO(raw)); assert z.testzip() is None
    m=json.loads(z.read("manifest.json")); assert m["run_id"]=="48133793141"
    cat=json.loads(z.read("raw/contract_detail.json"))["data"]
    coverage={q["symbol"]:q for q in csv.DictReader(io.StringIO(z.read("coverage.csv").decode("utf-8")))}
    eligible=[c for c in cat if c.get("futureType")==1 and c.get("positionOpenType") in (2,3) and c.get("state")==0 and c.get("apiAllowed") is not False and c.get("symbol")]
    assert len(eligible)==1167 and len({c["symbol"] for c in eligible})==1167
    dates=pd.date_range("2026-11-07","2026-12-07",freq="D").strftime("%Y-%m-%d")
    rows=[]; member_hashes=0
    for c in eligible:
        name=f'candles/{c["symbol"]}.csv.gz'
        if name not in z.namelist(): continue
        assert hashlib.sha256(z.read(name)).hexdigest()==coverage[c["symbol"]]["candle_file_sha256"]
        member_hashes+=1
        df=pd.read_csv(io.BytesIO(gzip.decompress(z.read(name))))
        dt=pd.to_datetime(df.time,unit="s",utc=True).dt.strftime("%Y-%m-%d")
        if dt.duplicated().any(): continue
        s=pd.Series(df.close.to_numpy(),index=dt)
        if not dates.isin(s.index).all(): continue
        close=s.loc[dates].to_numpy(float)
        pu,lev,mmr=map(float,(c.get("priceUnit") or 0,c.get("maxLeverage") or 0,c.get("maintenanceMarginRate") or 0))
        if not np.isfinite(close).all() or (close<=0).any() or min(pu,lev,mmr)<=0: continue
        ret=np.diff(np.log(close)); rv=float(ret@ret)
        if rv<=0: continue
        rows.append((c["symbol"],str(c.get("typeLabel")),str(c.get("quoteCoin")),close[-1],pu,lev,mmr,rv))
    d=pd.DataFrame(rows,columns=["symbol","typeLabel","quoteCoin","close","priceUnit","maxLev","mmr","rv"])
    assert member_hashes==1167
    assert len(d)==1100 and d.symbol.nunique()==1100
    d["y"]=np.log(d.rv); d["x"]=np.log(d.priceUnit/d.close)
    B=pd.concat([pd.Series(1,index=d.index,name="const"),pd.get_dummies(d.typeLabel,prefix="type",drop_first=True,dtype=float),pd.get_dummies(d.quoteCoin,prefix="quote",drop_first=True,dtype=float),np.log(d[["close","maxLev","mmr"]]).rename(columns={"close":"log_close","maxLev":"log_maxLev","mmr":"log_mmr"})],axis=1).astype(float)
    A=B.copy(); A["log_relative_tick"]=d.x
    b0=sm.OLS(d.y,B).fit(); b1=sm.OLS(d.y,A).fit(cov_type="HC3")
    X=B.to_numpy(); y=d.y.to_numpy(); x=d.x.to_numpy(); fit=X@np.linalg.lstsq(X,y,rcond=None)[0]; e=y-fit
    xr=x-X@np.linalg.lstsq(X,x,rcond=None)[0]; den=xr@xr
    groups=[np.asarray(ix) for _,ix in d.groupby(["typeLabel","quoteCoin"]).groups.items()]
    rng=np.random.default_rng(20261213); sims=np.empty(5000)
    for k in range(5000):
        ep=e.copy()
        for ix in groups: ep[ix]=e[rng.permutation(ix)]
        sims[k]=(xr@ep)/den
    obs=float(b1.params["log_relative_tick"])
    perm=(1+int(np.sum(np.abs(sims)>=abs(obs))))/5001
    return {"n":len(d),"cohort":len(eligible),"base_adj_r2":float(b0.rsquared_adj),"aug_adj_r2":float(b1.rsquared_adj),"coef":obs,"hc3_se":float(b1.bse["log_relative_tick"]),"ci95":b1.conf_int().loc["log_relative_tick"].tolist(),"hc3_p":float(b1.pvalues["log_relative_tick"]),"permutation_p":perm,"permutation_null_q025_q975":np.quantile(sims,[.025,.975]).tolist(),"strata":len(groups),"strata_sizes":sorted([len(g) for g in groups]),"spearman":float(spearmanr(d.x,d.y).statistic),"spearman_p":float(spearmanr(d.x,d.y).pvalue),"quote_counts":d.quoteCoin.value_counts().to_dict(),"typeLabel_counts":d.typeLabel.value_counts().to_dict()}
if __name__=="__main__":
    ap=argparse.ArgumentParser(); ap.add_argument("artifact_zip"); a=ap.parse_args(); print(json.dumps(run(a.artifact_zip),indent=2,sort_keys=True))
