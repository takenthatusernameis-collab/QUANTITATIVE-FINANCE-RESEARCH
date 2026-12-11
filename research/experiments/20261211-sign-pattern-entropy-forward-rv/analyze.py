#!/usr/bin/env python3
"""Reproduce the 2026-12-11 MEXC sign-pattern entropy forecast diagnostic.
Requires pandas and numpy. Offline only; verifies the pinned ZIP SHA first.
"""
import argparse, gzip, hashlib, io, json, zipfile
import numpy as np
import pandas as pd

EXPECTED = "eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de"
RUN_ID = "48133793141"

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--archive",required=True)
    ap.add_argument("--output",required=True)
    a=ap.parse_args()
    raw=open(a.archive,"rb").read()
    sha=hashlib.sha256(raw).hexdigest()
    if sha!=EXPECTED: raise SystemExit(f"archive SHA mismatch: {sha}")
    z=zipfile.ZipFile(io.BytesIO(raw))
    if z.testzip(): raise SystemExit("ZIP CRC failure")
    manifest=json.loads(z.read("manifest.json"))
    if str(manifest["run_id"])!=RUN_ID: raise SystemExit("wrong source run")
    catalogue=json.loads(z.read("raw/contract_detail.json"))["data"]
    eligible=[r for r in catalogue if r.get("futureType")==1 and r.get("positionOpenType") in (2,3) and r.get("state")==0 and r.get("apiAllowed") is not False and r.get("symbol")]
    parts=[]
    for rec in eligible:
        sym=rec["symbol"]; member=f"candles/{sym}.csv.gz"
        try: d=pd.read_csv(io.BytesIO(gzip.decompress(z.read(member))))
        except KeyError: continue
        d["date"]=pd.to_datetime(d.time,unit="s",utc=True).dt.floor("D")
        d=d.sort_values("date").drop_duplicates("date")
        r=np.log(d.close/d.close.shift(1))
        r.loc[d.date.diff()!=pd.Timedelta(days=1)]=np.nan
        x=pd.DataFrame({"date":d.date,"r":r})
        for w in (1,7,28): x[f"rv{w}"]=r.pow(2).rolling(w,min_periods=w).sum()
        s=(r>=0).astype(float); s[r.isna()]=np.nan
        code=(s.shift(2)*4+s.shift(1)*2+s).to_numpy()
        ent=np.full(len(x),np.nan)
        for i in range(37,len(x)):
            q=code[i-37:i+1]
            if np.isfinite(q).all():
                p=np.bincount(q.astype(int),minlength=8)/38
                p=p[p>0]; ent[i]=-(p*np.log(p)).sum()/np.log(8)
        fwd=np.full(len(x),np.nan); rr=r.to_numpy()
        for i in range(len(x)-5):
            q=rr[i+1:i+6]
            if np.isfinite(q).all(): fwd[i]=(q*q).sum()
        x["entropy"]=ent; x["target"]=fwd; x["symbol"]=sym
        parts.append(x.drop(columns="r"))
    panel=pd.concat(parts,ignore_index=True)
    cols=["rv1","rv7","rv28","entropy","target"]
    v=panel.dropna(subset=cols)
    train_end=pd.Timestamp("2023-12-26",tz="UTC")
    oos_start=pd.Timestamp("2024-01-01",tz="UTC")
    oos_end=pd.Timestamp("2026-12-03",tz="UTC")
    cnt=v[v.date<=train_end].groupby("symbol").size()
    symbols=sorted(cnt[cnt>=60].index); cats={s:i for i,s in enumerate(symbols)}
    v=v[v.symbol.isin(symbols)]
    tr=v[v.date<=train_end].copy()
    te=v[(v.date>=oos_start)&(v.date<=oos_end)].copy()
    mu,sd=tr.entropy.mean(),tr.entropy.std()
    tr["entropy"]=(tr.entropy-mu)/sd; te["entropy"]=(te.entropy-mu)/sd
    tr["y"]=np.log(np.maximum(tr.target,1e-14))
    def X(df,aug):
        n=len(df); k=len(symbols)-1
        mat=np.zeros((n,1+k+3+int(aug)))
        ix=df.symbol.map(cats).to_numpy()
        m=ix>0; mat[np.arange(n)[m],1+ix[m]-1]=1
        mat[:,1+k:1+k+3]=np.log(np.maximum(df[["rv1","rv7","rv28"]].to_numpy(),1e-14))
        if aug: mat[:,-1]=df.entropy.to_numpy()
        return mat
    xb,xa=X(tr,False),X(tr,True); tb,ta=X(te,False),X(te,True)
    y=tr.y.to_numpy()
    bb=np.linalg.lstsq(xb,y,rcond=None)[0]; ba=np.linalg.lstsq(xa,y,rcond=None)[0]
    sb=np.mean(np.exp(y-xb@bb)); sa=np.mean(np.exp(y-xa@ba))
    actual=te.target.to_numpy()
    pb=np.exp(np.clip(tb@bb,-60,40))*sb; pa=np.exp(np.clip(ta@ba,-60,40))*sa
    qb=pb/actual-np.log(pb/actual)-1; qa=pa/actual-np.log(pa/actual)-1
    d=pd.DataFrame({"date":te.date.to_numpy(),"b":qb,"a":qa}).groupby("date").mean()
    diff=(d.a-d.b).to_numpy(); rng=np.random.default_rng(20261211); boot=np.empty(5000); n=len(diff)
    for j in range(5000):
        ix=[]
        while len(ix)<n:
            st=rng.integers(0,n); ix.extend((st+np.arange(7))%n)
        boot[j]=diff[np.array(ix[:n])].mean()
    out={"source_sha256":sha,"eligible_universe":len(eligible),"candle_members":len(parts),"model_symbols":len(symbols),"train_rows":len(tr),"oos_rows":len(te),"oos_dates":n,"baseline_qlike":float(d.b.mean()),"augmented_qlike":float(d.a.mean()),"difference":float(diff.mean()),"entropy_slope":float(ba[-1]),"bootstrap_95":[float(x) for x in np.quantile(boot,[.025,.975])]}
    open(a.output,"w").write(json.dumps(out,indent=2)+"\n")
    print(json.dumps(out,indent=2))
if __name__=="__main__": main()
