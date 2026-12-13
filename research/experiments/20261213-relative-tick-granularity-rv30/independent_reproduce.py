#!/usr/bin/env python3
"""Independent stdlib ZIP/CSV/GZIP ingestion and NumPy OLS/HC3 reproduction."""
import argparse,csv,gzip,hashlib,io,json,zipfile,datetime as dt
import numpy as np
EXPECTED="eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de"
def run(path):
    raw=open(path,"rb").read(); assert hashlib.sha256(raw).hexdigest()==EXPECTED
    z=zipfile.ZipFile(io.BytesIO(raw)); assert z.testzip() is None
    m=json.loads(z.read("manifest.json")); assert m["run_id"]=="48133793141"
    cat=json.loads(z.read("raw/contract_detail.json"))["data"]
    coverage={q["symbol"]:q for q in csv.DictReader(io.StringIO(z.read("coverage.csv").decode("utf-8")))}
    eligible=[c for c in cat if c.get("futureType")==1 and c.get("positionOpenType") in (2,3) and c.get("state")==0 and c.get("apiAllowed") is not False and c.get("symbol")]
    assert len(eligible)==1167
    dates=[(dt.date(2026,11,7)+dt.timedelta(days=i)).isoformat() for i in range(31)]
    rows=[]; member_hashes=0
    for c in eligible:
        member=f'candles/{c["symbol"]}.csv.gz'
        try:
            member_bytes=z.read(member)
            assert hashlib.sha256(member_bytes).hexdigest()==coverage[c["symbol"]]["candle_file_sha256"]
            member_hashes+=1
            payload=gzip.decompress(member_bytes).decode()
        except KeyError: continue
        bydate={}
        for q in csv.DictReader(io.StringIO(payload)):
            day=dt.datetime.fromtimestamp(int(q["time"]),dt.timezone.utc).date().isoformat()
            if day in bydate: raise ValueError("duplicate daily timestamp")
            bydate[day]=float(q["close"])
        if not all(day in bydate for day in dates): continue
        close=np.array([bydate[x] for x in dates],float)
        pu,lev,mmr=[float(c.get(k) or 0) for k in ("priceUnit","maxLeverage","maintenanceMarginRate")]
        if not np.isfinite(close).all() or np.any(close<=0) or min(pu,lev,mmr)<=0: continue
        r=np.diff(np.log(close)); rv=float(r@r)
        if rv<=0: continue
        rows.append((str(c["symbol"]),str(c.get("typeLabel")),str(c.get("quoteCoin")),close[-1],pu,lev,mmr,rv))
    assert member_hashes==1167
    assert len(rows)==1100 and len({r[0] for r in rows})==1100
    # Explicit reference-level dummy construction, independent of pandas/statsmodels.
    types=sorted({r[1] for r in rows}); quotes=sorted({r[2] for r in rows})
    cols=[np.ones(len(rows))]
    for t in types[1:]: cols.append(np.array([float(r[1]==t) for r in rows]))
    for q in quotes[1:]: cols.append(np.array([float(r[2]==q) for r in rows]))
    cols.extend([np.log([r[3] for r in rows]),np.log([r[5] for r in rows]),np.log([r[6] for r in rows])])
    X=np.column_stack(cols); x=np.log(np.array([r[4]/r[3] for r in rows])); y=np.log([r[7] for r in rows])
    def fit_hc3(A):
        inv=np.linalg.inv(A.T@A); beta=inv@A.T@y; e=y-A@beta
        h=np.sum((A@inv)*A,axis=1); meat=A.T@(((e/(1-h))**2)[:,None]*A)
        cov=inv@meat@inv
        rss=e@e; adj=1-(rss/(len(y)-A.shape[1]))/np.var(y,ddof=1)
        return beta,cov,e,adj
    b0,c0,e0,a0=fit_hc3(X); xr=x-X@np.linalg.lstsq(X,x,rcond=None)[0]
    A=np.column_stack([X,x]); b1,c1,e1,a1=fit_hc3(A)
    coef=float(b1[-1]); se=float(np.sqrt(c1[-1,-1]))
    # HC3 normal interval; two-sided normal approximation.
    ci=[coef-1.959963984540054*se,coef+1.959963984540054*se]
    groups={}
    for i,r in enumerate(rows): groups.setdefault((r[1],r[2]),[]).append(i)
    rng=np.random.default_rng(20261213); sims=np.empty(5000); den=xr@xr
    for k in range(5000):
        ep=e0.copy()
        for key in sorted(groups):
            ix=np.asarray(groups[key]); ep[ix]=e0[rng.permutation(ix)]
        sims[k]=(xr@ep)/den
    p=(1+int(np.sum(np.abs(sims)>=abs(coef))))/5001
    # Spearman via average ranks (no scipy).
    def ranks(a):
        order=np.argsort(a,kind="mergesort"); out=np.empty(len(a)); i=0
        while i<len(a):
            j=i+1
            while j<len(a) and a[order[j]]==a[order[i]]: j+=1
            out[order[i:j]]=(i+j-1)/2+1; i=j
        return out
    rx,ry=ranks(x),ranks(y); rho=float(np.corrcoef(rx,ry)[0,1])
    return {"n":len(rows),"cohort":len(eligible),"base_adj_r2":a0,"aug_adj_r2":a1,"coef":coef,"hc3_se":se,"ci95":ci,"permutation_p":p,"permutation_null_q025_q975":np.quantile(sims,[.025,.975]).tolist(),"strata":len(groups),"strata_sizes":sorted(map(len,groups.values())),"spearman":rho}
if __name__=="__main__":
    ap=argparse.ArgumentParser(); ap.add_argument("artifact_zip"); a=ap.parse_args(); print(json.dumps(run(a.artifact_zip),indent=2,sort_keys=True))
