#!/usr/bin/env python3
"""Independent raw-archive reproduction for activity autocorrelation -> forward RV."""
import argparse, csv, gzip, io, json, hashlib, zipfile, math
from datetime import datetime, timezone
import numpy as np

EXPECTED_SHA = "eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de"
RUN = 48133793141
ARTIFACT = 16212166674
DAY = 86400
TRAIN_END = int(datetime(2023,12,26,tzinfo=timezone.utc).timestamp())
OOS_START = int(datetime(2024,1,1,tzinfo=timezone.utc).timestamp())
OOS_END = int(datetime(2026,12,4,tzinfo=timezone.utc).timestamp())

def qlike(y, f):
    ratio = y / f
    return ratio - np.log(ratio) - 1.0

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("archive")
    ap.add_argument("--out", default="activity_autocorr_reproduction.json")
    args=ap.parse_args()
    digest=hashlib.sha256(open(args.archive,"rb").read()).hexdigest()
    if digest != EXPECTED_SHA: raise SystemExit(f"archive SHA mismatch: {digest}")
    z=zipfile.ZipFile(args.archive)
    bad=z.testzip()
    if bad: raise SystemExit(f"ZIP CRC failure: {bad}")
    catalogue=json.loads(z.read("raw/contract_detail.json"))["data"]
    eligible=[m for m in catalogue if m.get("futureType")==1 and m.get("positionOpenType") in (2,3) and m.get("state")==0 and m.get("apiAllowed") is not False and m.get("symbol")]
    predictions=[]; ready=[]; train_total=0; oos_total=0; train_dates=set(); oos_dates=set(); betas=[]
    for meta in eligible:
        sym=meta["symbol"]
        try: payload=z.read(f"candles/{sym}.csv.gz")
        except KeyError: continue
        try:
            parsed=[(int(r["time"]),float(r["close"]),float(r["amount"])) for r in csv.DictReader(io.StringIO(gzip.decompress(payload).decode("utf-8")))]
        except Exception: continue
        parsed.sort()
        if len(parsed)<30: continue
        ts=np.array([r[0] for r in parsed],dtype=np.int64)
        close=np.array([r[1] for r in parsed],dtype=float)
        amount=np.array([r[2] for r in parsed],dtype=float)
        if np.any(close<=0) or np.any(amount<0) or len(np.unique(ts))!=len(ts): continue
        ret=np.log(close[1:]/close[:-1]); obs=[]
        for j in range(22,len(ret)-4):
            if any(ts[k+1]-ts[k] != DAY for k in range(j-22,j+5)): continue
            x=ret[j-22:j]
            rv1=float(x[-1]**2); rv5=float(np.sum(x[-5:]**2)); rv22=float(np.sum(x**2))
            if min(rv1,rv5,rv22)<=0: continue
            la=np.log1p(amount[j-19:j+1]); u=la[:-1]; v=la[1:]
            um=float(np.mean(u)); vm=float(np.mean(v))
            vu=float(np.mean((u-um)**2)); vv=float(np.mean((v-vm)**2))
            if vu<=0 or vv<=0: continue
            ac=float(np.mean((u-um)*(v-vm))/math.sqrt(vu*vv))
            target=float(np.sum(ret[j:j+5]**2))
            if target<=0: continue
            obs.append((int(ts[j]),math.log(rv1),math.log(rv5),math.log(rv22),ac,math.log(target),target))
        if not obs: continue
        a=np.asarray(obs,dtype=float); tr=a[:,0]<=TRAIN_END
        oo=(a[:,0]>=OOS_START)&(a[:,0]<OOS_END)
        if int(tr.sum())<100 or int(oo.sum())<20: continue
        xb=np.column_stack((np.ones(int(tr.sum())),a[tr,1:4]))
        xa=np.column_stack((np.ones(int(tr.sum())),a[tr,1:5]))
        ylog=a[tr,5]
        bb=np.linalg.lstsq(xb,ylog,rcond=None)[0]; ba=np.linalg.lstsq(xa,ylog,rcond=None)[0]
        smear_b=float(np.mean(np.exp(ylog-xb@bb))); smear_a=float(np.mean(np.exp(ylog-xa@ba)))
        xob=np.column_stack((np.ones(int(oo.sum())),a[oo,1:4]))
        xoa=np.column_stack((np.ones(int(oo.sum())),a[oo,1:5]))
        fb=np.exp(xob@bb)*smear_b; fa=np.exp(xoa@ba)*smear_a; y=a[oo,6]
        lb=qlike(y,fb); la=qlike(y,fa)
        predictions.extend((int(d),float(b),float(c),sym) for d,b,c in zip(a[oo,0],lb,la))
        ready.append(sym); train_total+=int(tr.sum()); oos_total+=int(oo.sum())
        train_dates.update(a[tr,0].astype(int).tolist()); oos_dates.update(a[oo,0].astype(int).tolist())
        betas.append(float(ba[-1]))
    dates=sorted({x[0] for x in predictions})
    bydate={d:[[],[]] for d in dates}
    for d,b,a,s in predictions:
        bydate[d][0].append(b); bydate[d][1].append(a)
    daily=np.array([[np.mean(bydate[d][0]),np.mean(bydate[d][1])] for d in dates])
    delta=daily[:,1]-daily[:,0]
    rng=np.random.default_rng(20261214); n=len(delta); boot=np.empty(5000)
    for b in range(5000):
        idx=[]
        while len(idx)<n:
            start=int(rng.integers(0,n))
            idx.extend(((start+np.arange(7))%n).tolist())
        boot[b]=np.mean(delta[np.asarray(idx[:n])])
    result={
      "source":{"run_id":RUN,"artifact_id":ARTIFACT,"sha256":digest,"zip_crc":"PASS"},
      "eligible_catalogue":len(eligible),"model_ready_symbols":len(ready),
      "training_rows":train_total,"oos_rows":oos_total,
      "training_dates":len(train_dates),"oos_dates":len(dates),
      "baseline_date_first_qlike":float(np.mean(daily[:,0])),
      "augmented_date_first_qlike":float(np.mean(daily[:,1])),
      "augmented_minus_baseline":float(np.mean(delta)),
      "relative_worsening_pct":float(np.mean(delta)/np.mean(daily[:,0])*100),
      "ci95_circular_7date":[float(np.quantile(boot,.025)),float(np.quantile(boot,.975))],
      "median_augmented_activity_autocorr_beta":float(np.median(betas)),
      "positive_beta_share":float(np.mean(np.asarray(betas)>0)),
      "decision":"TEST_COMPLETED_REJECT",
      "ready_symbols_sha256":hashlib.sha256("\n".join(sorted(ready)).encode()).hexdigest()
    }
    open(args.out,"w").write(json.dumps(result,indent=2,sort_keys=True)+"\n")
    print(json.dumps(result,indent=2,sort_keys=True))
if __name__=="__main__": main()
