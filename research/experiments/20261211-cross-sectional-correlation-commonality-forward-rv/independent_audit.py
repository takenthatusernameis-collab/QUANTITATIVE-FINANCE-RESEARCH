#!/usr/bin/env python3
"""Independent statsmodels reproduction of the commonality forecast results."""
import argparse, csv, gzip, hashlib, io, json, math, pathlib, zipfile
import numpy as np
import pandas as pd
import statsmodels.api as sm

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--artifact-zip",type=pathlib.Path,required=True)
    ap.add_argument("--design-csv",type=pathlib.Path,required=True)
    ap.add_argument("--output",type=pathlib.Path,required=True)
    a=ap.parse_args()
    expected="eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de"
    assert hashlib.sha256(a.artifact_zip.read_bytes()).hexdigest()==expected
    z=zipfile.ZipFile(a.artifact_zip); assert z.testzip() is None
    m=json.loads(z.read("manifest.json")); assert m["run_id"]=="48133793141"
    covraw=z.read("coverage.csv"); assert hashlib.sha256(covraw).hexdigest()==m["coverage_file"]["sha256"]
    cov=list(csv.DictReader(io.StringIO(covraw.decode())))
    cat=json.loads(z.read("raw/contract_detail.json"))["data"]
    def eligible(x):
        return int(x.get("futureType",0))==1 and int(x.get("positionOpenType",0)) in (2,3) and int(x.get("state",0))==0 and x.get("apiAllowed") is not False and bool(str(x.get("symbol","")).strip())
    symbols=sorted(x["symbol"] for x in cat if eligible(x))
    assert len(symbols)==1167
    cm={x["symbol"]:x for x in cov}; assert set(symbols).issubset(cm)
    checks=0
    for s in symbols:
        c=cm[s]
        for p,h,k in ((c["candle_file"],c["candle_file_sha256"],"candle_rows"),(c["funding_file"],c["funding_file_sha256"],"funding_rows")):
            b=z.read(p); assert hashlib.sha256(b).hexdigest()==h
            n=len(gzip.decompress(b).splitlines())-1; assert n==int(c[k]); checks+=1
        assert int(c["funding_rows"])==int(c["funding_total_count_reported"])
        assert c["funding_count_reconciliation"]=="PASS"
    d=pd.read_csv(a.design_csv)
    tr=d[d.split=="train"].copy(); oo=d[d.split=="oos"].copy()
    assert len(tr)==446 and len(oo)==1068
    mu=tr.avg_pairwise_corr.mean(); sd=tr.avg_pairwise_corr.std(ddof=0)
    tr["z_corr"]=(tr.avg_pairwise_corr-mu)/sd; oo["z_corr"]=(oo.avg_pairwise_corr-mu)/sd
    for f in ("rv1","rv7","rv28"):
        tr["log_"+f]=np.log(tr[f]); oo["log_"+f]=np.log(oo[f])
    tr["log_z_corr"]=tr.z_corr; oo["log_z_corr"]=oo.z_corr
    tr["y"]=np.log(tr.target_5d_rv); oo["y"]=np.log(oo.target_5d_rv)
    def fit(cols):
        x=sm.add_constant(tr[cols],has_constant="add"); model=sm.OLS(tr.y,x).fit()
        smear=float(np.exp(model.resid).mean())
        xo=sm.add_constant(oo[cols],has_constant="add")
        pred=np.exp(model.predict(xo))*smear
        ratio=pred.to_numpy()/oo.target_5d_rv.to_numpy()
        loss=ratio-np.log(ratio)-1
        return model,smear,loss
    m0,s0,l0=fit(["log_rv1","log_rv7","log_rv28"])
    m1,s1,l1=fit(["log_rv1","log_rv7","log_rv28","log_z_corr"])
    delta=l1-l0; rng=np.random.default_rng(20261211); boots=np.empty(5000); n=len(delta)
    for b in range(len(boots)):
        starts=rng.integers(0,n,size=math.ceil(n/7))
        idx=np.concatenate([(np.arange(st,st+7)%n) for st in starts])[:n]
        boots[b]=delta[idx].mean()
    ci=np.quantile(boots,[.025,.975])
    result={"archive_sha256":expected,"zip_crc":"PASS","coverage_sha256":"PASS",
      "eligible_symbols":len(symbols),"per_symbol_member_checks":checks,
      "training_rows":len(tr),"oos_rows":len(oo),
      "baseline_qlike":float(l0.mean()),"augmented_qlike":float(l1.mean()),
      "delta":float(delta.mean()),"ci95":ci.tolist(),
      "training_corr_coefficient":float(m1.params["log_z_corr"]),
      "independent_reproduction":"PASS"}
    a.output.write_text(json.dumps(result,indent=2,sort_keys=True)+"\n")
    print(json.dumps(result,indent=2))
if __name__=="__main__": main()
