#!/usr/bin/env python3
"""Independent stdlib/NumPy reproduction; no pandas or primary-runner imports."""
import argparse,csv,gzip,hashlib,io,json,math,zipfile
import numpy as np
EXPECTED="eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de"
DAY=86400
def sha(p):
 h=hashlib.sha256()
 with open(p,"rb") as f:
  for b in iter(lambda:f.read(1<<20),b""): h.update(b)
 return h.hexdigest()
def main():
 ap=argparse.ArgumentParser(); ap.add_argument("archive"); ap.add_argument("--out",default="independent.json"); a=ap.parse_args()
 digest=sha(a.archive)
 if digest!=EXPECTED: raise SystemExit("archive hash mismatch")
 with zipfile.ZipFile(a.archive) as z:
  cat=json.loads(z.read("raw/contract_detail.json"))["data"]
  members=[m for m in cat if m.get("futureType")==1 and m.get("positionOpenType") in (2,3) and m.get("state")==0 and m.get("apiAllowed") is not False and str(m.get("symbol","")).strip()]
  if len(cat)!=1180 or len(members)!=1167 or len({m["symbol"] for m in members})!=1167: raise SystemExit("membership mismatch")
  bad={}
  for name in z.namelist():
   if name.startswith("quarantine/") and name.endswith(".jsonl"):
    for line in z.read(name).decode().splitlines():
     q=json.loads(line); bad.setdefault(q["symbol"],set()).add(int(q["time"]))
  preds=[]; betas=[]; ntr=noos=used=0
  train_lo,train_hi,oos_lo,oos_hi=18648,19717,19723,20790
  for m in members:
   sym=m["symbol"]; name=f"candles/{sym}.csv.gz"
   if name not in z.namelist(): continue
   close_by_day={}
   with gzip.GzipFile(fileobj=io.BytesIO(z.read(name))) as gz:
    txt=io.TextIOWrapper(gz,encoding="utf-8",newline="")
    for row in csv.DictReader(txt):
     ts=int(float(row["time"]))
     if ts in bad.get(sym,set()) or ts%DAY: continue
     d=ts//DAY
     try: c=float(row["close"])
     except: c=float("nan")
     close_by_day[d]=c if d not in close_by_day else float("nan")
   if not close_by_day: continue
   lo=min(close_by_day); hi=max(close_by_day); N=hi-lo+1
   close=np.array([close_by_day.get(d,float("nan")) for d in range(lo,hi+1)],float)
   ret=np.full(N,np.nan); ok=np.isfinite(close[1:])&np.isfinite(close[:-1])&(close[:-1]>0); ret[1:][ok]=close[1:][ok]/close[:-1][ok]-1
   rv=ret*ret; rows=[]
   for i in range(21,N-5):
    if not (np.isfinite(ret[i]) and np.all(np.isfinite(rv[i-4:i+1])) and np.all(np.isfinite(rv[i-21:i+1])) and np.all(np.isfinite(rv[i+1:i+6]))): continue
    v1=rv[i]; v5=float(np.sum(rv[i-4:i+1])); v22=float(np.sum(rv[i-21:i+1])); y=float(np.sum(rv[i+1:i+6])); day=lo+i
    if day<train_lo or day>oos_hi or min(v1,v5,v22,y)<=0: continue
    rows.append((day,ret[i],v1,v5,v22,y))
   tr=[r for r in rows if train_lo<=r[0]<=train_hi]; te=[r for r in rows if oos_lo<=r[0]<=oos_hi]
   if len(tr)<100 or len(te)<20: continue
   ytr=np.log(np.array([r[5] for r in tr]))
   def mat(rs,aug):
    x=[[1.,math.log(max(r[2],1e-14)),math.log(max(r[3],1e-14)),math.log(max(r[4],1e-14))] for r in rs]
    if aug:
     for row,r in zip(x,rs): row.append(r[1])
    return np.asarray(x,float)
   x0=mat(tr,False); x1=mat(tr,True); t0=mat(te,False); t1=mat(te,True)
   b0,_,r0,_=np.linalg.lstsq(x0,ytr,rcond=None); b1,_,r1,_=np.linalg.lstsq(x1,ytr,rcond=None)
   if r0!=4 or r1!=5: raise SystemExit("rank failure")
   f0=np.exp(t0@b0)*np.exp(ytr-x0@b0).mean(); f1=np.exp(t1@b1)*np.exp(ytr-x1@b1).mean()
   y=np.array([r[5] for r in te])
   if not (np.isfinite(f0).all() and np.isfinite(f1).all() and (f0>0).all() and (f1>0).all()): raise SystemExit("forecast invalid")
   q0=y/f0-np.log(y/f0)-1; q1=y/f1-np.log(y/f1)-1
   for r,u,v in zip(te,q0,q1): preds.append((r[0],float(u),float(v)))
   betas.append(float(b1[-1])); ntr+=len(tr); noos+=len(te); used+=1
 by={}
 for d,b,u in preds:
  x=by.setdefault(d,[0.,0.,0]); x[0]+=b; x[1]+=u; x[2]+=1
 dates=sorted(by); delta=np.array([(by[d][1]-by[d][0])/by[d][2] for d in dates])
 base=np.mean([by[d][0]/by[d][2] for d in dates]); aug=np.mean([by[d][1]/by[d][2] for d in dates])
 rng=np.random.default_rng(20261212); boot=np.empty(5000); n=len(delta)
 for b in range(5000):
  starts=rng.integers(0,n,size=math.ceil(n/7)); ix=np.concatenate([(s+np.arange(7))%n for s in starts])[:n]; boot[b]=delta[ix].mean()
 out={"archive_sha256":digest,"eligible":len(members),"model_ready":used,"train_n":ntr,"oos_n":noos,"oos_dates":n,"baseline_qlike":float(base),"augmented_qlike":float(aug),"delta":float(delta.mean()),"ci95":[float(np.quantile(boot,.025)),float(np.quantile(boot,.975))],"median_beta":float(np.median(betas)),"positive_beta_share":float(np.mean(np.array(betas)>0))}
 with open(a.out,"w") as f: json.dump(out,f,indent=2,sort_keys=True)
 print(json.dumps(out,indent=2))
if __name__=="__main__": main()
