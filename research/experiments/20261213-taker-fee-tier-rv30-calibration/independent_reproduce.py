#!/usr/bin/env python3
"""Independent stdlib CSV/gzip + NumPy reproduction; no pandas/statsmodels."""
import argparse,csv,gzip,hashlib,io,json,math,zipfile
import numpy as np
EXPECTED="eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de"
p=argparse.ArgumentParser(); p.add_argument("archive"); a=p.parse_args()
blob=open(a.archive,"rb").read(); assert hashlib.sha256(blob).hexdigest()==EXPECTED
z=zipfile.ZipFile(io.BytesIO(blob)); assert z.testzip() is None
coverage={r["symbol"]:r for r in csv.DictReader(io.StringIO(z.read("coverage.csv").decode()))}
catalog=[json.loads(s) for s in gzip.decompress(z.read("catalogue_snapshot.jsonl.gz")).decode().splitlines()[1:]]
members=[]
for rec in catalog:
 f=rec["raw_fields"]
 if f.get("futureType")==1 and f.get("positionOpenType") in (2,3) and f.get("state")==0 and f.get("apiAllowed") is not False and str(f.get("symbol","")).strip(): members.append((rec["symbol"],f))
assert len(members)==1167
start=20764 # 2026-11-07 UTC day number
end=start+30
data=[]; hashes=0
for sym,f in members:
 c=coverage[sym]; raw=z.read(c["candle_file"]); assert hashlib.sha256(raw).hexdigest()==c["candle_file_sha256"]; hashes+=1
 byday={}
 for row in csv.DictReader(io.StringIO(gzip.decompress(raw).decode())):
  t=int(row["time"]); day=t//86400
  if start<=day<=end:
   assert t % 86400 == 0, f"non-midnight daily bar: {sym}"
   assert day not in byday, f"duplicate daily bar: {sym} {day}"
   o,h,l,cl=[float(row[k]) for k in ("open","high","low","close")]
   if all(math.isfinite(v) and v>0 for v in (o,h,l,cl)) and l<=min(o,cl)<=max(o,cl)<=h and l<=h: byday[day]=cl
 if len(byday)!=31 or sorted(byday)!=list(range(start,end+1)): continue
 rr=[math.log(byday[d]/byday[d-1]) for d in range(start+1,end+1)]
 rv=sum(x*x for x in rr)/30; fee=float(f["takerFeeRate"]); lev=float(f["maxLeverage"])
 if math.isfinite(fee) and fee>=0 and math.isfinite(lev) and lev>=0:
  data.append((sym,math.log1p(10000*fee),math.log1p(lev),math.log(rv),str(f["quoteCoin"]),str(f["typeLabel"])))
assert len(data)==1100 and hashes==1167
y=np.array([r[3] for r in data]); x=np.array([r[1] for r in data]); lev=np.array([r[2] for r in data])
quotes=[r[4] for r in data]; types=[r[5] for r in data]
ql=sorted(set(quotes))[1:]
B=np.column_stack([np.ones(len(y))]+[(np.array(quotes)==q).astype(float) for q in ql]+[lev])
X=np.column_stack([B,x]); beta=np.linalg.lstsq(X,y,rcond=None)[0]; e=y-X@beta
inv=np.linalg.inv(X.T@X); h=np.sum((X@inv)*X,axis=1); meat=X.T@(((e/(1-h))**2)[:,None]*X); cov=inv@meat@inv
se=math.sqrt(cov[-1,-1]); ci=[beta[-1]-1.959963984540054*se,beta[-1]+1.959963984540054*se]
r2=1-np.sum(e*e)/np.sum((y-y.mean())**2); adj=1-(1-r2)*(len(y)-1)/(len(y)-X.shape[1])
yr=y-B@np.linalg.lstsq(B,y,rcond=None)[0]; xr=x-B@np.linalg.lstsq(B,x,rcond=None)[0]
groups=[]
for key in sorted(set(zip(types,quotes))):
 ids=np.array([i for i,(t,q) in enumerate(zip(types,quotes)) if (t,q)==key],int)
 if len(ids)>=5 and np.std(xr[ids])>1e-12: groups.append(ids)
rng=np.random.default_rng(20261213); obs=np.dot(xr,yr)/np.dot(xr,xr); sims=np.empty(5000)
for k in range(5000):
 xp=xr.copy()
 for ids in groups: xp[ids]=rng.permutation(xp[ids])
 sims[k]=np.dot(xp,yr)/np.dot(xp,xp)
out={"cohort":len(members),"hashes_verified":hashes,"model_ready":len(data),"coefficient":float(beta[-1]),"hc3_se":se,"ci95":ci,"adjusted_r2":adj,"permutation_p":float((1+(sims<=obs).sum())/5001),"permutation_strata":[len(g) for g in groups],"max_leverage":float(h.max())}
print(json.dumps(out,indent=2))
