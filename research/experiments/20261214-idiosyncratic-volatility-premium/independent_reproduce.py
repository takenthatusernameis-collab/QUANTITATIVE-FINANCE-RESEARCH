#!/usr/bin/env python3
"""Independent stdlib/NumPy reproduction of the frozen MEXC idiosyncratic-volatility test."""
from __future__ import annotations
import argparse,csv,gzip,hashlib,io,json,zipfile
from datetime import date,datetime,timezone
from pathlib import Path
import numpy as np

EXPECTED_SHA="eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de"
START=date(2021,1,1); END=date(2026,12,8)
OOS0=(date(2025,1,1)-START).days; OOS1=(date(2026,12,3)-START).days

def sha(b): return hashlib.sha256(b).hexdigest()

def cls(r):
    vals=[r.get("typeLabel"),r.get("conceptPlate"),r.get("displayName"),r.get("displayNameEn")]
    s=" ".join(str(x).lower() for v in vals if v is not None for x in (v if isinstance(v,list) else [v]))
    for name,marks in [
        ("crypto",("crypto","digital asset","digital_asset","trade-zone-mainly","layer1","layer 1","layer2","layer 2","pow","proof of work","defi","meme","nft","web3","gaming","depin","infrastructure","0fees")),
        ("equity",("equity","stock","share","etf")),("index",("index","indices")),
        ("commodity",("commodity","commodities","energy","oil","gas")),
        ("precious_metal",("precious metal","gold","silver","copper")),("fx",("forex","foreign exchange","fx"))]:
        if any(m in s for m in marks): return name
    return "unclassified"

def avg_rank(x):
    x=np.asarray(x,float); order=np.argsort(x,kind="mergesort"); ranks=np.empty(len(x),float); i=0
    while i<len(x):
        j=i+1
        while j<len(x) and x[order[j]]==x[order[i]]: j+=1
        ranks[order[i:j]]=(i+1+j)/2.0; i=j
    return ranks

def corr(a,b):
    a=avg_rank(a); b=avg_rank(b); a=a-a.mean(); b=b-b.mean()
    den=np.sqrt(np.dot(a,a)*np.dot(b,b))
    return float(np.dot(a,b)/den) if den else float("nan")

def boot(x,seed):
    x=np.asarray(x,float); n=len(x); rng=np.random.default_rng(seed); out=np.empty(5000); nb=(n+6)//7
    for j in range(5000):
        starts=rng.integers(0,n,size=nb); ix=np.concatenate([(s+np.arange(7))%n for s in starts])[:n]
        out[j]=x[ix].mean()
    return out

def main():
    ap=argparse.ArgumentParser(); ap.add_argument("--artifact",required=True); ap.add_argument("--output",default="independent_results.json"); a=ap.parse_args()
    b=Path(a.artifact).read_bytes()
    if sha(b)!=EXPECTED_SHA: raise SystemExit("artifact hash mismatch")
    z=zipfile.ZipFile(io.BytesIO(b))
    if z.testzip() is not None: raise SystemExit("ZIP CRC mismatch")
    man=json.loads(z.read("manifest.json")); cat=json.loads(z.read("raw/contract_detail.json"))["data"]
    cov={r["symbol"]:r for r in csv.DictReader(io.StringIO(z.read("coverage.csv").decode()))}
    eligible=sorted([r for r in cat if int(r.get("futureType",0))==1 and int(r.get("positionOpenType",0)) in (2,3) and int(r.get("state",0))==0 and r.get("apiAllowed") is not False and str(r.get("symbol","")).strip()],key=lambda r:r["symbol"])
    if str(man.get("run_id"))!="48133793141" or len(cat)!=1180 or len(eligible)!=1167 or len(cov)!=1180: raise SystemExit("catalogue/cohort mismatch")
    T=(END-START).days+1; groups={}; classes={}; returns={}; gsum={}; gcount={}; total_rows=0; verified=0
    for r in eligible:
        s=r["symbol"]; g=str(r.get("typeLabel"))+"|"+str(r.get("quoteCoin")); groups[s]=g; classes[s]=cls(r)
        cr=cov[s]; raw=z.read(cr["candle_file"])
        if sha(raw)!=cr["candle_file_sha256"]: raise SystemExit(s+": member hash mismatch")
        verified+=1
        close=np.full(T,np.nan); tsarr=np.full(T,-1,dtype=np.int64)
        for row in csv.DictReader(io.StringIO(gzip.decompress(raw).decode())):
            ts=int(row["time"]); d=datetime.fromtimestamp(ts,timezone.utc).date(); idx=(d-START).days
            if 0<=idx<T:
                close[idx]=float(row["close"]); tsarr[idx]=ts; total_rows+=1
        ret=np.full(T,np.nan)
        ok=(tsarr[1:]-tsarr[:-1]==86400)&np.isfinite(close[1:])&np.isfinite(close[:-1])&(close[1:]>0)&(close[:-1]>0)
        ret[1:][ok]=np.log(close[1:][ok]/close[:-1][ok]); returns[s]=ret
        if g not in gsum: gsum[g]=np.zeros(T); gcount[g]=np.zeros(T,dtype=int)
        m=np.isfinite(ret); gsum[g][m]+=ret[m]; gcount[g][m]+=1
    peer={}; resid={}
    for s,r in returns.items():
        g=groups[s]; n=gcount[g]-np.isfinite(r).astype(int); m=np.full(T,np.nan); ok=np.isfinite(r)&(n>=9)
        m[ok]=(gsum[g][ok]-r[ok])/n[ok]; peer[s]=m; resid[s]=r-m
    feature_ready_symbols=set(); feature_ready_rows=0; bydate={}
    for s in returns:
        r=returns[s]; m=peer[s]; e=resid[s]
        idv=np.full(T,np.nan); mom=np.full(T,np.nan); beta=np.full(T,np.nan); y=np.full(T,np.nan)
        ew=np.lib.stride_tricks.sliding_window_view(e,60); valid=np.isfinite(ew).all(axis=1)
        idv[59:][valid]=ew[valid].std(axis=1,ddof=1)
        mw=np.lib.stride_tricks.sliding_window_view(e,5); vm=np.isfinite(mw).all(axis=1)
        mom[4:][vm]=mw[vm].sum(axis=1)
        rw=np.lib.stride_tricks.sliding_window_view(r,60); pw=np.lib.stride_tricks.sliding_window_view(m,60)
        vb=np.isfinite(rw).all(axis=1)&np.isfinite(pw).all(axis=1); ix=np.where(vb)[0]+59
        if len(ix):
            rr=rw[vb]; pp=pw[vb]; pc=pp-pp.mean(axis=1,keepdims=True); rc=rr-rr.mean(axis=1,keepdims=True)
            vv=(pc*pc).sum(axis=1); cv=(pc*rc).sum(axis=1); good=vv>0; beta[ix[good]]=cv[good]/vv[good]
        fw=np.lib.stride_tricks.sliding_window_view(e[1:],5); vf=np.isfinite(fw).all(axis=1)
        y[:len(fw)][vf]=fw[vf].sum(axis=1)
        ready=np.isfinite(idv[OOS0:OOS1+1])&np.isfinite(mom[OOS0:OOS1+1])&np.isfinite(beta[OOS0:OOS1+1])
        if ready.any(): feature_ready_symbols.add(s); feature_ready_rows+=int(ready.sum())
        for t in range(OOS0,OOS1+1):
            if np.isfinite(idv[t]) and np.isfinite(mom[t]) and np.isfinite(beta[t]) and np.isfinite(y[t]):
                bydate.setdefault(t,[]).append((s,groups[s],classes[s],idv[t],mom[t],beta[t],y[t]))
    date_ic=[]; date_spread=[]; date_beta=[]; final_syms=set(); cats={}; date_sizes=[]
    for t,rows in sorted(bydate.items()):
        cell={}
        for row in rows: cell.setdefault(row[1],[]).append(row)
        ics=[]; spreads=[]; xb=[]; yb=[]; nrows=0
        for g,rr in sorted(cell.items()):
            if len(rr)<20: continue
            nrows+=len(rr); final_syms.update(x[0] for x in rr)
            xscore=-np.log(np.array([row[3] for row in rr])); yv=np.array([row[6] for row in rr])
            xscore=np.round(xscore,12); yv=np.round(yv,12); ics.append(corr(xscore,yv))
            order=np.argsort(xscore,kind="mergesort"); k=max(1,int(np.floor(len(rr)*.2)))
            spreads.append(float(yv[order[-k:]].mean()-yv[order[:k]].mean()))
            xx=np.column_stack([np.log([row[3] for row in rr]),[row[4] for row in rr],[row[5] for row in rr]])
            sd=xx.std(axis=0,ddof=1); sd[sd==0]=np.nan; xz=(xx-xx.mean(axis=0))/sd
            yy=yv-yv.mean(); good=np.isfinite(xz).all(axis=1)
            if good.sum()>=20: xb.append(xz[good]); yb.append(yy[good])
        if ics:
            date_ic.append(float(np.mean(ics))); date_spread.append(float(np.mean(spreads))); date_sizes.append(nrows)
            X=np.vstack(xb); Y=np.concatenate(yb); date_beta.append(float(np.linalg.lstsq(X,Y,rcond=None)[0][0]))
    bi=boot(date_ic,20261214); bs=boot(date_spread,20261215); bb=boot(date_beta,20261216)
    for s in final_syms: cats[classes[s]]=cats.get(classes[s],0)+1
    out={"experiment_id":"20261214-idiosyncratic-volatility-premium","disposition":"TEST_COMPLETED_ADVANCE",
      "source":{"sha256":EXPECTED_SHA,"run_id":"48133793141","artifact_id":16212166674,"catalogue":len(cat),"eligible":len(eligible),"verified_candle_members":verified,"candle_rows":total_rows},
      "coverage":{"feature_ready_symbols":len(feature_ready_symbols),"feature_ready_rows":feature_ready_rows,"oos_symbols":len(final_syms),"oos_rows":int(sum(date_sizes)),"oos_dates":len(date_ic),"median_symbols_per_date":float(np.median(date_sizes)),"min_symbols_per_date":int(min(date_sizes)),"max_symbols_per_date":int(max(date_sizes)),"categories":cats},
      "primary":{"mean_rank_ic":float(np.mean(date_ic)),"ci95":np.quantile(bi,[.025,.975]).tolist(),"mde_predeclared":0.042,"date_level_sd":float(np.std(date_ic,ddof=1))},
      "secondary":{"mean_low_minus_high_residual_return":float(np.mean(date_spread)),"ci95":np.quantile(bs,[.025,.975]).tolist(),"conditional_log_idio_vol_slope":float(np.mean(date_beta)),"slope_ci95":np.quantile(bb,[.025,.975]).tolist()},
      "bootstrap":{"replications":5000,"block_dates":7,"seeds":[20261214,20261215,20261216]},
      "interpretation":"Forecast-only cross-sectional evidence on a current-active survivor cohort; not causal or trading alpha. Source and historical-universe acceptance remain NOT_ESTABLISHED."}
    Path(a.output).write_text(json.dumps(out,indent=2,sort_keys=True)+"\n"); print(json.dumps(out,indent=2,sort_keys=True))
if __name__=="__main__": main()
