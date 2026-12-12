#!/usr/bin/env python3
"""Independent stdlib CSV/gzip implementation; NumPy only for OLS/bootstrap."""
import argparse,csv,gzip,hashlib,io,json,math,statistics,zipfile
from collections import defaultdict
import numpy as np
EXPECTED="eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de"
def main():
 ap=argparse.ArgumentParser();ap.add_argument("archive");a=ap.parse_args()
 h=hashlib.sha256(open(a.archive,"rb").read()).hexdigest()
 if h!=EXPECTED:raise SystemExit("archive hash mismatch: "+h)
 z=zipfile.ZipFile(a.archive)
 if z.testzip():raise SystemExit("ZIP CRC failure")
 raw=json.loads(z.read("raw/contract_detail.json"))["data"]
 eligible=[x for x in raw if x.get("futureType")==1 and x.get("positionOpenType") in (2,3) and x.get("state")==0 and x.get("apiAllowed") is not False and str(x.get("symbol","")).strip()]
 if len(raw)!=1180 or len(eligible)!=1167 or len({x["symbol"] for x in eligible})!=1167:raise SystemExit("membership mismatch")
 q=defaultdict(set)
 for n in z.namelist():
  if n.startswith("quarantine/") and n.endswith(".jsonl"):
   for line in z.read(n).decode().splitlines():
    if line.strip():
     v=json.loads(line);q[v["symbol"]].add(int(v["time"]))
 bydate=defaultdict(list);betas=[];ntr=noos=ready=0
 for meta in eligible:
  s=meta["symbol"];name=f"candles/{s}.csv.gz"
  if name not in z.namelist():continue
  rows={}
  with gzip.GzipFile(fileobj=io.BytesIO(z.read(name))) as g:
   rd=csv.DictReader(io.TextIOWrapper(g,encoding="utf-8"))
   for a in rd:
    t=int(a["time"])
    if t in q[s]:continue
    try:c=float(a["close"])
    except:continue
    if not math.isfinite(c) or c<=0:continue
    rows[t]=c if t not in rows else None
  rows={t:c for t,c in rows.items() if c is not None}
  ts=sorted(rows);ret={};rv={}
  for j,t in enumerate(ts):
   if j and t-ts[j-1]==86400:
    x=math.log(rows[t]/rows[ts[j-1]]);ret[t]=x;rv[t]=x*x
  dates=sorted(ret);tr=[];te=[];tedates=[]
  for t in dates:
   prior=[t-86400*k for k in range(22)];future=[t+86400*k for k in range(1,6)]
   if any(x not in rv for x in prior+future):continue
   r5=[ret[t-86400*k] for k in range(4,-1,-1)];den=sum(abs(x) for x in r5);ch=0.0 if den==0 else 1-abs(sum(r5))/den
   v1=rv[t];v5=sum(rv[t-86400*k] for k in range(5));v22=sum(rv[t-86400*k] for k in range(22));target=sum(rv[x] for x in future)
   if min(v1,v5,v22,target)<=0:continue
   row=(math.log(v1),math.log(v5),math.log(v22),ch,math.log(target),target)
   if 1611187200<=t<=1703548800:tr.append(row)
   if 1704067200<=t<=1796256000:te.append(row);tedates.append(t)
  if len(tr)<100 or len(te)<20:continue
  X=np.array([[1,a,b,c] for a,b,c,ch,y,tar in tr]);Xa=np.array([[1,a,b,c,ch] for a,b,c,ch,y,tar in tr]);y=np.array([v[4] for v in tr])
  Xt=np.array([[1,a,b,c] for a,b,c,ch,y,tar in te]);Xat=np.array([[1,a,b,c,ch] for a,b,c,ch,y,tar in te]);yt=np.array([v[5] for v in te])
  b0,_,r0,_=np.linalg.lstsq(X,y,rcond=None);b1,_,r1,_=np.linalg.lstsq(Xa,y,rcond=None)
  if r0!=4 or r1!=5:raise SystemExit("rank failure "+s)
  f0=np.exp(Xt@b0)*np.exp(y-X@b0).mean();f1=np.exp(Xat@b1)*np.exp(y-Xa@b1).mean()
  q0=yt/f0-np.log(yt/f0)-1;q1=yt/f1-np.log(yt/f1)-1
  for t,a,b in zip(tedates,q0,q1):bydate[t].append((float(a),float(b)))
  betas.append(float(b1[-1]));ntr+=len(tr);noos+=len(te);ready+=1
 if ready!=160:raise SystemExit(f"readiness mismatch {ready}")
 ds=sorted(bydate);base=[];aug=[]
 for t in ds:
  base.append(statistics.mean(x[0] for x in bydate[t]));aug.append(statistics.mean(x[1] for x in bydate[t]))
 delta=np.array(aug)-np.array(base);rng=np.random.default_rng(20261212);boot=[];n=len(delta)
 for _ in range(5000):
  starts=rng.integers(0,n,size=math.ceil(n/7));ix=np.concatenate([(s+np.arange(7))%n for s in starts])[:n];boot.append(float(delta[ix].mean()))
 lo,hi=np.quantile(boot,[.025,.975])
 out={"ready":ready,"training":ntr,"oos":noos,"dates":n,"baseline":statistics.mean(base),"augmented":statistics.mean(aug),"delta":float(delta.mean()),"ci95":[float(lo),float(hi)],"median_beta":statistics.median(betas),"positive_share":sum(x>0 for x in betas)/len(betas)}
 print(json.dumps(out,indent=2))
if __name__=="__main__":main()
