#!/usr/bin/env python3
"""Independent stdlib/NumPy reproduction; no pandas or statsmodels."""
import argparse,csv,gzip,hashlib,io,json,zipfile,math
import numpy as np
SHA="eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de"
def eligible(r):
    try:return int(r.get("futureType",0))==1 and int(r.get("positionOpenType",0)) in (2,3) and int(r.get("state",0))==0 and r.get("apiAllowed") is not False and bool(r.get("symbol"))
    except:return False
def main():
    ap=argparse.ArgumentParser(); ap.add_argument("archive"); args=ap.parse_args()
    raw=open(args.archive,"rb").read(); assert hashlib.sha256(raw).hexdigest()==SHA
    z=zipfile.ZipFile(io.BytesIO(raw)); assert z.testzip() is None
    cat=json.loads(z.read("raw/contract_detail.json"))["data"]
    cov={r["symbol"]:r for r in csv.DictReader(io.StringIO(z.read("coverage.csv").decode()))}
    eligible_rows=sorted([r for r in cat if eligible(r)],key=lambda r:r["symbol"]); assert len(eligible_rows)==1167
    dates=set(range(1794009600,1796601601,86400)) # 2026-11-07 through 2026-12-07 inclusive
    rows=[]
    for r in eligible_rows:
        member=cov[r["symbol"]]["candle_file"]; blob=z.read(member)
        assert hashlib.sha256(blob).hexdigest()==cov[r["symbol"]]["candle_file_sha256"]
        cr=list(csv.DictReader(io.StringIO(gzip.decompress(blob).decode())))
        cr=sorted([x for x in cr if int(x["time"]) in dates],key=lambda x:int(x["time"]))
        if len(cr)!=31 or [int(x["time"]) for x in cr]!=sorted(dates):continue
        close=[float(x["close"]) for x in cr]
        if not all(math.isfinite(x) and x>0 for x in close):continue
        rr=[math.log(close[i]/close[i-1]) for i in range(1,len(close))]
        ds=sum(min(x,0.0)**2 for x in rr)
        mm=float(r["maintenanceMarginRate"]); ml=float(r["maxLeverage"])
        if ds<=0 or mm<=0 or ml<=0:continue
        rows.append((math.log(ds),math.log(ml),math.log(mm),str(r.get("typeLabel")),str(r.get("quoteCoin"))))
    assert len(rows)==1100
    types=sorted(set(x[3] for x in rows)); quotes=sorted(set(x[4] for x in rows))
    def matrix(add):
        cols=[np.ones(len(rows))]
        for v in types[1:]:cols.append(np.array([float(x[3]==v) for x in rows]))
        for v in quotes[1:]:cols.append(np.array([float(x[4]==v) for x in rows]))
        cols.append(np.array([x[1] for x in rows]))
        if add:cols.append(np.array([x[2] for x in rows]))
        return np.column_stack(cols)
    y=np.array([x[0] for x in rows])
    def fit(X):
        inv=np.linalg.pinv(X.T@X); beta=inv@X.T@y; e=y-X@beta
        h=np.sum((X@inv)*X,axis=1); adj=np.zeros_like(e)
        mask=(1-h)>1e-10; adj[mask]=e[mask]/(1-h[mask])
        cov=inv@(X.T@((adj**2)[:,None]*X))@inv
        sse=e@e; sst=((y-y.mean())**2).sum()
        ar2=1-(sse/(len(y)-X.shape[1]))/(sst/(len(y)-1))
        return beta,np.sqrt(np.diag(cov)),ar2,e
    X0=matrix(False); X1=matrix(True); b0,se0,r20,e0=fit(X0); b1,se1,r21,e1=fit(X1)
    j=X1.shape[1]-1; z=b1[j]/se1[j]; p=math.erfc(abs(z)/math.sqrt(2))
    x=np.array([r[2] for r in rows]); X=X0
    fitx=X@np.linalg.lstsq(X,x,rcond=None)[0]; rx=x-fitx
    ry=y-X@np.linalg.lstsq(X,y,rcond=None)[0]
    observed=abs(np.corrcoef(ry,rx)[0,1])
    strata={}
    for k,r in enumerate(rows): strata.setdefault((r[3],r[4]),[]).append(k)
    groups=[np.array(v,dtype=int) for v in strata.values() if len(v)>1]
    rng=np.random.default_rng(20261213); exceed=0
    for _ in range(5000):
        rp=rx.copy()
        for ix in groups: rp[ix]=rng.permutation(rp[ix])
        xp=fitx+rp; rpx=xp-X@np.linalg.lstsq(X,xp,rcond=None)[0]
        exceed += abs(np.corrcoef(ry,rpx)[0,1]) >= observed
    print(json.dumps({"n":len(rows),"baseline_adj_r2":r20,"augmented_adj_r2":r21,"coef":b1[j],"hc3_se":se1[j],"p":p,"ci95":[b1[j]-1.959963984540054*se1[j],b1[j]+1.959963984540054*se1[j]],"partial_correlation":observed,"freedman_lane_permutation_p":(exceed+1)/5001},indent=2))
if __name__=="__main__":main()
