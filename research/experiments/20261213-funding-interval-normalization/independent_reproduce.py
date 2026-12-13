#!/usr/bin/env python3
"""Independent pandas/groupby reproduction for funding interval normalization."""
import argparse,csv,gzip,hashlib,io,json,zipfile
from pathlib import Path
import numpy as np
import pandas as pd
from scipy import stats
SHA="eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de"
def h(b): return hashlib.sha256(b).hexdigest()
def absorb(f,col):
    r=f[col].to_numpy(float).copy(); w=f.weight.to_numpy(float)
    for it in range(5000):
        old=r.copy()
        sw=pd.Series(w,index=f.index).groupby(f.symbol).transform("sum").to_numpy()
        sx=pd.Series(r*w,index=f.index).groupby(f.symbol).transform("sum").to_numpy(); r-=sx/sw
        dw=pd.Series(w,index=f.index).groupby(f.date).transform("sum").to_numpy()
        dx=pd.Series(r*w,index=f.index).groupby(f.date).transform("sum").to_numpy(); r-=dx/dw
        if np.max(np.abs(r-old))<1e-12: return r,it+1
    raise RuntimeError("pandas absorber did not converge")
def fit(f):
    f=f.reset_index(drop=True).copy(); x,ix=absorb(f,"x"); y,iy=absorb(f,"y"); w=f.weight.to_numpy(float)
    xx=np.sum(w*x*x); b=np.sum(w*x*y)/xx; e=y-b*x; sc=w*x*e
    g=pd.DataFrame({"symbol":f.symbol,"date":f.date,"score":sc})
    ss=g.groupby("symbol").score.sum().to_numpy(); sd=g.groupby("date").score.sum().to_numpy()
    si=g.groupby(["symbol","date"]).score.sum().to_numpy(); n=len(f); ns=f.symbol.nunique(); nd=f.date.nunique(); k=ns+nd
    meat=ns/(ns-1)*(n-1)/(n-k)*np.dot(ss,ss)+nd/(nd-1)*(n-1)/(n-k)*np.dot(sd,sd)-(ns*nd)/(ns*nd-1)*(n-1)/(n-k)*np.dot(si,si)
    se=np.sqrt(max(meat/xx**2,0)); df=min(ns-1,nd-1); t=stats.t.ppf(.975,df)
    return {"cells":n,"events":int(w.sum()),"symbols":ns,"dates":nd,"beta":float(b),"se":float(se),
      "ci":[float(b-t*se),float(b+t*se)],"p":float(2*stats.t.sf(abs(b/se),df)),
      "partial_r2":float(1-np.sum(w*e*e)/np.sum(w*y*y)),"within_x_variance":float(xx/w.sum()),
      "projection_iterations":[ix,iy]}
def main():
    ap=argparse.ArgumentParser(); ap.add_argument("archive",nargs="?",default="/mnt/data/mexc-historical-acquisition-48133793141.zip"); ap.add_argument("--out",default="independent_results.json"); a=ap.parse_args()
    raw=Path(a.archive).read_bytes()
    if h(raw)!=SHA: raise SystemExit("SHA mismatch")
    z=zipfile.ZipFile(io.BytesIO(raw))
    if z.testzip() is not None: raise SystemExit("CRC failure")
    cat=json.loads(z.read("raw/contract_detail.json"))["data"]
    cohort=[r for r in cat if r.get("futureType")==1 and r.get("positionOpenType") in (2,3) and r.get("state")==0 and r.get("apiAllowed") is not False and str(r.get("symbol","")).strip()]
    symbols=sorted(r["symbol"] for r in cohort); cov={r["symbol"]:r for r in csv.DictReader(io.StringIO(z.read("coverage.csv").decode()))}
    if len(symbols)!=1167: raise SystemExit("cohort mismatch")
    rows=[]; total=invalid=dups=irregular=0
    for sym in symbols:
        c=cov[sym]
        for kind in ("candle","funding"):
            if h(z.read(c[kind+"_file"]))!=c[kind+"_file_sha256"]: raise SystemExit("file hash mismatch")
        df=pd.read_csv(io.BytesIO(gzip.decompress(z.read(c["funding_file"]))))
        total+=len(df); ts=pd.to_numeric(df.settle_time_ms,errors="coerce"); rate=pd.to_numeric(df.funding_rate,errors="coerce")
        if not ts.is_monotonic_increasing: raise SystemExit("timestamp order mismatch")
        dt=ts.diff()/3600000.; dups+=int((dt==0).sum()); invalid+=int((~np.isfinite(rate)).sum()+ts.isna().sum())
        choices=np.array([1.,4.,8.]); nearest=choices[np.abs(dt.to_numpy()[:,None]-choices).argmin(axis=1)]
        ok=(dt>0)&(np.abs(dt-nearest)<=2/60)&np.isfinite(rate); irregular+=int(((dt>0)&~ok).sum())
        if ok.any():
            q=pd.DataFrame({"symbol":sym,"ts":ts[ok].astype("int64"),"interval":nearest[ok],"rate":rate[ok]})
            q["date"]=pd.to_datetime(q.ts,unit="ms",utc=True).dt.strftime("%Y-%m-%d")
            q["x"]=np.log(q.interval/4.); q["y"]=np.log1p(10000*np.abs(q.rate)); rows.append(q[["symbol","date","x","y"]])
    ev=pd.concat(rows,ignore_index=True)
    if len(ev)!=1801193 or invalid or dups: raise SystemExit("event integrity mismatch")
    cells=ev.groupby(["symbol","date"],sort=True).agg(x=("x","mean"),y=("y","mean"),weight=("x","size")).reset_index()
    full=fit(cells); train=fit(cells[cells.date<"2026-04-01"]); hold=fit(cells[cells.date>="2026-04-01"])
    out={"archive_sha256":SHA,"zip_crc":"PASS","cohort":len(symbols),"verified_member_hashes":2334,
      "funding_rows":total,"admitted_intervals":len(ev),"irregular_intervals":irregular,"invalid_rows":invalid,
      "duplicate_timestamps":dups,"symbol_date_cells":len(cells),"full":full,"train":train,"holdout":hold}
    Path(a.out).write_text(json.dumps(out,indent=2,sort_keys=True)+"\n")
    print("INDEPENDENT PASS",json.dumps(out,indent=2,sort_keys=True))
if __name__=="__main__": main()
