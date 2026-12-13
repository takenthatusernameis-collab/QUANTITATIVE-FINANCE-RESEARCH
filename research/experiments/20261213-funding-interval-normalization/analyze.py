#!/usr/bin/env python3
"""Offline primary analysis for 20261213-funding-interval-normalization."""
import argparse,csv,gzip,hashlib,io,json,math,zipfile
from collections import defaultdict,Counter
from datetime import datetime,timezone
from pathlib import Path
import numpy as np
from scipy import stats

SHA="eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de"
def h(b): return hashlib.sha256(b).hexdigest()
def gm(v,g,w,n):
    den=np.bincount(g,weights=w,minlength=n); num=np.bincount(g,weights=w*v,minlength=n)
    z=np.zeros(n); ok=den>0; z[ok]=num[ok]/den[ok]; return z
def absorb(v,s,ns,d,nd,w):
    r=np.asarray(v,float).copy()
    for it in range(5000):
        old=r.copy(); r-=gm(r,s,w,ns)[s]; r-=gm(r,d,w,nd)[d]
        if np.max(np.abs(r-old))<1e-12: return r,it+1
    raise RuntimeError("two-way absorption did not converge")
def fit(x,y,s,d,w):
    us,si=np.unique(s,return_inverse=True); ud,di=np.unique(d,return_inverse=True)
    ns,nd=len(us),len(ud); xr,ix=absorb(x,si,ns,di,nd,w); yr,iy=absorb(y,si,ns,di,nd,w)
    xx=np.dot(w*xr,xr); b=np.dot(w*xr,yr)/xx; e=yr-b*xr; sc=w*xr*e
    ss=np.bincount(si,weights=sc,minlength=ns); sd=np.bincount(di,weights=sc,minlength=nd)
    pair=si.astype(np.int64)*nd+di; sp=np.bincount(pair,weights=sc,minlength=ns*nd)
    n=len(x); k=ns+nd
    meat=(ns/(ns-1)*(n-1)/(n-k))*np.dot(ss,ss)+(nd/(nd-1)*(n-1)/(n-k))*np.dot(sd,sd)-((ns*nd)/(ns*nd-1)*(n-1)/(n-k))*np.dot(sp,sp)
    se=math.sqrt(max(meat/(xx*xx),0)); df=min(ns-1,nd-1); t=stats.t.ppf(.975,df)
    return dict(cells=n,events=int(w.sum()),symbols=ns,dates=nd,beta=float(b),se=float(se),
      ci=[float(b-t*se),float(b+t*se)],p=float(2*stats.t.sf(abs(b/se),df)),
      partial_r2=float(1-np.dot(w*e,e)/np.dot(w*yr,yr)),within_x_variance=float(xx/w.sum()),
      score_symbol=np.bincount(si,weights=sc,minlength=ns),score_date=np.bincount(di,weights=sc,minlength=nd),
      xr=xr,yr=yr,score=sc,si=si,di=di)
def main():
    ap=argparse.ArgumentParser(); ap.add_argument("archive",nargs="?",default="/mnt/data/mexc-historical-acquisition-48133793141.zip"); ap.add_argument("--out",default="results.json"); a=ap.parse_args()
    raw=Path(a.archive).read_bytes()
    if h(raw)!=SHA: raise SystemExit("archive SHA mismatch")
    z=zipfile.ZipFile(io.BytesIO(raw))
    if z.testzip() is not None: raise SystemExit("ZIP CRC failure")
    cat=json.loads(z.read("raw/contract_detail.json"))["data"]
    members=[r for r in cat if r.get("futureType")==1 and r.get("positionOpenType") in (2,3) and r.get("state")==0 and r.get("apiAllowed") is not False and str(r.get("symbol","")).strip()]
    syms=sorted(r["symbol"] for r in members)
    if len(syms)!=1167: raise SystemExit("cross-margin cohort count mismatch")
    cov={r["symbol"]:r for r in csv.DictReader(io.StringIO(z.read("coverage.csv").decode()))}
    for sym in syms:
        for kind in ("candle","funding"):
            row=cov[sym]
            if h(z.read(row[kind+"_file"]))!=row[kind+"_file_sha256"]: raise SystemExit("member hash mismatch: "+sym)
    rec=[]; rows=irregular=dup=0
    for sym in syms:
        row=cov[sym]
        with gzip.GzipFile(fileobj=io.BytesIO(z.read(row["funding_file"]))) as f:
            prev=None
            for r in csv.DictReader(io.TextIOWrapper(f,encoding="utf-8")):
                rows+=1; ts=int(r["settle_time_ms"]); rate=float(r["funding_rate"])
                if prev is not None:
                    dt=ts-prev
                    if dt<0: raise SystemExit("out-of-order funding timestamps")
                    if dt==0: dup+=1
                    if dt>0:
                        hours=dt/3600000; nearest=min((1,4,8),key=lambda q:abs(hours-q))
                        if abs(hours-nearest)<=2/60:
                            day=datetime.fromtimestamp(ts/1000,tz=timezone.utc).date().isoformat()
                            rec.append((sym,day,nearest,math.log(nearest/4),math.log1p(10000*abs(rate)),rate))
                        else: irregular+=1
                prev=ts
    if len(rec)!=1801193 or dup: raise SystemExit("event count or duplicate mismatch")
    dates=sorted({r[1] for r in rec}); sm={s:i for i,s in enumerate(syms)}; dm={d:i for i,d in enumerate(dates)}
    ag=defaultdict(lambda:[0.,0.,0])
    for s,d,q,x,y,r in rec:
        v=ag[(sm[s],dm[d])]; v[0]+=x; v[1]+=y; v[2]+=1
    keys=sorted(ag); w=np.array([ag[k][2] for k in keys],float); x=np.array([ag[k][0]/ag[k][2] for k in keys]); y=np.array([ag[k][1]/ag[k][2] for k in keys])
    s=np.array([k[0] for k in keys]); d=np.array([k[1] for k in keys])
    full=fit(x,y,s,d,w); tr=np.array([dates[i]<'2026-04-01' for i in d]); train=fit(x[tr],y[tr],s[tr],d[tr],w[tr]); hold=fit(x[~tr],y[~tr],s[~tr],d[~tr],w[~tr])
    # Linearized circular 7-date-block bootstrap; labelled as a sensitivity, not refit bootstrap.
    rng=np.random.default_rng(20261213); B=5000; block=7; nd=len(dates); boots=[]
    for _ in range(B):
        starts=rng.integers(0,nd,size=math.ceil(nd/block)); ix=((starts[:,None]+np.arange(block))%nd).ravel()[:nd]
        boots.append(full["beta"]+full["score_date"][ix].sum()/np.dot(w*full["xr"],full["xr"]))
    bci=np.quantile(boots,[.025,.5,.975])
    out={"archive_sha256":SHA,"zip_crc":"PASS","cohort":len(syms),"candle_hashes":len(syms),"funding_hashes":len(syms),
      "funding_rows":rows,"admitted_intervals":len(rec),"irregular_intervals":irregular,"duplicate_timestamps":dup,
      "symbol_date_cells":len(keys),"symbols_with_intervals":len(set(r[0] for r in rec)),"dates":len(dates),
      "primary":{k:v for k,v in full.items() if k not in ("score_symbol","score_date","xr","yr","score","si","di")},
      "train":{k:v for k,v in train.items() if k not in ("score_symbol","score_date","xr","yr","score","si","di")},
      "holdout":{k:v for k,v in hold.items() if k not in ("score_symbol","score_date","xr","yr","score","si","di")},
      "bootstrap_ci95":bci.tolist(),"bootstrap_draws":B}
    Path(a.out).write_text(json.dumps(out,indent=2,sort_keys=True,default=lambda v:np.asarray(v).tolist())+"\n")
    print("PASS",json.dumps({k:out[k] for k in ("cohort","funding_rows","admitted_intervals","symbol_date_cells","primary","train","holdout","bootstrap_ci95")},default=str))
if __name__=="__main__": main()
