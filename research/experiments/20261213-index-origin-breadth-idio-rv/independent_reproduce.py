#!/usr/bin/env python3
"""Independent pandas/Statsmodels replay of the indexOrigin breadth diagnostic."""
import argparse, gzip, hashlib, io, json, zipfile, math
from pathlib import Path
import numpy as np
import pandas as pd
import statsmodels.api as sm

EXPECTED="eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de"

def main():
    ap=argparse.ArgumentParser(); ap.add_argument("archive"); ap.add_argument("--output",default="independent.json"); a=ap.parse_args()
    blob=Path(a.archive).read_bytes(); assert hashlib.sha256(blob).hexdigest()==EXPECTED
    with zipfile.ZipFile(io.BytesIO(blob)) as z:
        assert z.testzip() is None
        cat=pd.DataFrame(json.loads(z.read("raw/contract_detail.json"))["data"])
        cov=pd.read_csv(io.BytesIO(z.read("coverage.csv"))).set_index("symbol")
        eligible=cat[(cat.futureType==1)&(cat.positionOpenType.isin([2,3]))&(cat.state==0)&(cat.apiAllowed!=False)].copy()
        assert len(eligible)==1167
        idx=pd.date_range("2026-11-07","2026-12-07",freq="D",tz="UTC")
        rows=[]; hashes=0; not_ready=0
        for r in eligible.to_dict("records"):
            sym=r["symbol"]; c=cov.loc[sym]; raw=z.read(c["candle_file"])
            assert hashlib.sha256(raw).hexdigest()==c["candle_file_sha256"]; hashes+=1
            f=pd.read_csv(io.BytesIO(gzip.decompress(raw)))
            f["dt"]=pd.to_datetime(f.time,unit="s",utc=True)
            # Strictly exclude source-quarantined timestamps.
            qname=c.get("candle_quarantine_file")
            if isinstance(qname,str) and qname and qname in z.namelist():
                try:
                    q=pd.read_csv(io.BytesIO(gzip.decompress(z.read(qname))))
                    if "time" in q: f=f[~f.time.isin(q.time)]
                except Exception: pass
            f=f.set_index("dt").sort_index()
            close=f.close.reindex(idx)
            if close.isna().any() or (close<=0).any(): not_ready+=1; continue
            ret=np.log(close.to_numpy()[1:]/close.to_numpy()[:-1])
            origins=r.get("indexOrigin")
            if not isinstance(origins,list) or not origins: continue
            count=len(set(str(x).strip().upper() for x in origins if str(x).strip()))
            if count==0: continue
            rows.append({"symbol":sym,"ret":ret,"type":str(r.get("typeLabel")),
                         "quote":str(r.get("quoteCoin")),"settle":str(r.get("settleCoin")),
                         "x":math.log1p(count),"count":count})
        assert hashes==1167 and len(rows)==1100
        R=np.stack([r["ret"] for r in rows]); n=len(rows)
        m=R.mean(axis=0); resid=R-(n*m-R)/(n-1)
        y=np.log(np.mean(resid**2,axis=1))
        d=pd.DataFrame([{k:r[k] for k in ("type","quote","settle","x","count")} for r in rows]); d["y"]=y
        full=pd.get_dummies(d[["type","quote"]],drop_first=True,dtype=float)
        full=sm.add_constant(pd.concat([full,d[["x"]]],axis=1))
        # HC3 sensitivity excludes only the singleton raw typeLabel=3 stratum.
        dm=d[d.type!="3"].copy(); fe=pd.get_dummies(dm[["type","quote"]],drop_first=True,dtype=float)
        Xm=sm.add_constant(pd.concat([fe,dm[["x"]]],axis=1))
        fit=sm.OLS(dm.y,Xm).fit(cov_type="HC3")
        # Independent within-stratum permutation on the full sample.
        base=sm.add_constant(pd.get_dummies(d[["type","quote"]],drop_first=True,dtype=float))
        groups=d.groupby(["type","quote"]).indices; rng=np.random.default_rng(20261213)
        B=5000; observed=float(fit.params["x"]); exceed=0
        for _ in range(B):
            xp=d.x.to_numpy().copy()
            for ids in groups.values():
                if len(ids)>=5: xp[ids]=rng.permutation(xp[ids])
            xx=base.copy(); xx["x"]=xp
            coef=float(sm.OLS(d.y,xx).fit().params["x"])
            exceed += abs(coef)>=abs(observed)
        out={"archive_sha256":EXPECTED,"eligible_members":len(eligible),"hashes_verified":hashes,
             "model_ready_including_singleton":len(d),"hc3_sensitivity_n":len(dm),
             "not_ready_30_return_window":not_ready,"coefficient":observed,
             "hc3_se":float(fit.bse["x"]),"hc3_ci95":fit.conf_int().loc["x"].tolist(),
             "adjusted_r2":float(fit.rsquared_adj),"stratified_permutation_p":(1+exceed)/(B+1),
             "permutation_reps":B,"method":"pandas + Statsmodels OLS/HC3; independently parsed archive"}
        Path(a.output).write_text(json.dumps(out,indent=2,sort_keys=True)+"\n")
        print(json.dumps(out,indent=2,sort_keys=True))

if __name__=="__main__": main()
