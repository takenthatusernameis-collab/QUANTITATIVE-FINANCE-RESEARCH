#!/usr/bin/env python3
"""Independent stdlib CSV/gzip implementation; NumPy only for OLS/bootstrap."""
import argparse,csv,gzip,hashlib,io,json,math,statistics,zipfile
from collections import defaultdict
import numpy as np
EXPECTED="eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de"
def skew(a):
 m=sum(a)/len(a);v=sum((x-m)**2 for x in a)/len(a)
 return None if v<=1e-28 else sum((x-m)**3 for x in a)/len(a)/(v**1.5)
def run(path):
 h=hashlib.sha256(open(path,"rb").read()).hexdigest()
 if h!=EXPECTED:raise SystemExit("archive SHA mismatch")
 z=zipfile.ZipFile(path)
 if z.testzip():raise SystemExit("ZIP CRC failure")
 raw=json.loads(z.read("raw/contract_detail.json"))["data"]
 elig=[x for x in raw if x.get("futureType")==1 and x.get("positionOpenType") in (2,3) and x.get("state")==0 and x.get("apiAllowed") is not False and str(x.get("symbol","")).strip()]
 if len(raw)!=1180 or len(elig)!=1167 or len({x["symbol"] for x in elig})!=1167:raise SystemExit("cohort mismatch")
 q=defaultdict(set)
 for n in z.namelist():
  if n.startswith("quarantine/") and n.endswith(".jsonl"):
   for line in z.read(n).decode().splitlines():
    if line.strip():
     x=json.loads(line);q[x["symbol"]].add(int(x["time"]))
 sym=defaultdict(lambda:{"tr":[],"te":[]})
 for meta in elig:
  s=meta["symbol"];name=f"candles/{s}.csv.gz"
  if name not in z.namelist():continue
  rows={}
  with gzip.GzipFile(fileobj=io.BytesIO(z.read(name))) as g:
   for x in csv.DictReader(io.TextIOWrapper(g,encoding="utf-8")):
    t=int(x["time"])
    if t in q[s]:continue
    try:o,hi,lo,c=map(float,(x["open"],x["high"],x["low"],x["close"]))
    except:continue
    if not all(math.isfinite(v) and v>0 for v in (o,hi,lo,c)) or hi<max(o,lo,c) or lo>min(o,hi,c):continue
    if t in rows:rows[t]=None
    else:rows[t]=(o,hi,lo,c)
  rows={t:v for t,v in rows.items() if v is not None};ts=sorted(rows);ret={};wick={}
  for i,t in enumerate(ts):
   o,hi,lo,c=rows[t]
   if hi>lo:wick[t]=((hi-max(o,c))-(min(o,c)-lo))/(hi-lo)
   if i and t-ts[i-1]==86400:ret[t]=math.log(c/rows[ts[i-1]][3])
  for t in ret:
   prior=[t-86400*k for k in range(21,-1,-1)];future=[t+86400*k for k in range(1,6)]
   if t not in wick or any(x not in ret for x in prior+future):continue
   hs=skew([ret[x] for x in prior]);ys=skew([ret[x] for x in future])
   if hs is None or ys is None:continue
   row=(hs,wick[t],ys)
   if 1611273600<=t<=1703548800:sym[s]["tr"].append((t,row))
   if 1704067200<=t<=1796256000:sym[s]["te"].append((t,row))
 losses=defaultdict(list);betas=[];ntr=noos=0
 for s,v in sym.items():
  tr=sorted(v["tr"]);te=sorted(v["te"])
  if len(tr)<100 or len(te)<20:continue
  w=np.array([x[1][1] for x in tr]);mu=float(w.mean());sd=float(w.std())
  if sd<1e-10:continue
  X=np.array([[1,x[1][0]] for x in tr],float);Xa=np.column_stack([X,(w-mu)/sd]);y=np.array([x[1][2] for x in tr])
  Xt=np.array([[1,x[1][0]] for x in te],float);Xat=np.column_stack([Xt,(np.array([x[1][1] for x in te])-mu)/sd]);yt=np.array([x[1][2] for x in te])
  b0,_,r0,_=np.linalg.lstsq(X,y,rcond=None);b1,_,r1,_=np.linalg.lstsq(Xa,y,rcond=None)
  if r0!=2 or r1!=3:raise SystemExit("rank failure "+s)
  for (t,_),a,b in zip(te,(yt-Xt@b0)**2,(yt-Xat@b1)**2):losses[t].append((float(a),float(b)))
  betas.append(float(b1[-1]));ntr+=len(tr);noos+=len(te)
 dates=sorted(losses);base=[];aug=[]
 for t in dates:base.append(statistics.mean(x[0] for x in losses[t]));aug.append(statistics.mean(x[1] for x in losses[t]))
 delta=np.array(aug)-np.array(base);n=len(delta);rng=np.random.default_rng(20261212);boot=[]
 for _ in range(5000):
  starts=rng.integers(0,n,size=math.ceil(n/7));ix=np.concatenate([(s+np.arange(7))%n for s in starts])[:n];boot.append(float(delta[ix].mean()))
 lo,hi=np.quantile(boot,[.025,.975])
 print(json.dumps({"model_ready":len(betas),"training":ntr,"oos":noos,"dates":n,"baseline_mse":statistics.mean(base),"augmented_mse":statistics.mean(aug),"delta":float(delta.mean()),"ci95":[float(lo),float(hi)],"median_beta":statistics.median(betas),"positive_share":sum(x>0 for x in betas)/len(betas)},indent=2))
if __name__=="__main__":
 p=argparse.ArgumentParser();p.add_argument("archive");a=p.parse_args();run(a.archive)
