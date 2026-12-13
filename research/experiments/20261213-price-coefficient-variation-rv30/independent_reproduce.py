#!/usr/bin/env python3
"""Independent stdlib/NumPy reproduction; no pandas or Statsmodels."""
import csv,gzip,hashlib,io,json,math,sys,zipfile
import numpy as np
p=sys.argv[1]; expected="eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de"
assert hashlib.sha256(open(p,"rb").read()).hexdigest()==expected
z=zipfile.ZipFile(p); assert z.testzip() is None
cat=json.loads(z.read("raw/contract_detail.json"))["data"]
eligible=[c for c in cat if c.get("futureType")==1 and c.get("positionOpenType") in (2,3) and c.get("state")==0 and c.get("apiAllowed") is not False and c.get("symbol")]
assert len(eligible)==1167
cov={r["symbol"]:r for r in csv.DictReader(io.StringIO(z.read("coverage.csv").decode()))}
st=int(1762473600); en=int(1796601600) # 2025-11-07..2026-12-07; reset exact below
import datetime
st=int(datetime.datetime(2026,11,7,tzinfo=datetime.timezone.utc).timestamp()); en=int(datetime.datetime(2026,12,7,tzinfo=datetime.timezone.utc).timestamp())
rows=[]
for c in eligible:
 s=c["symbol"]; cr=cov[s]; member="candles/"+s+".csv.gz"
 if not cr.get("candle_file_sha256"): continue
 raw=z.read(member); assert hashlib.sha256(raw).hexdigest()==cr["candle_file_sha256"]
 with gzip.GzipFile(fileobj=io.BytesIO(raw)) as f: rr=list(csv.DictReader(io.TextIOWrapper(f)))
 rr=[r for r in rr if st<=int(r["time"])<=en]
 if [int(r["time"]) for r in rr]!=list(range(st,en+1,86400)): continue
 closes=np.array([float(r["close"]) for r in rr]); rets=np.diff(np.log(closes)); rv=np.mean(rets**2)
 rows.append((math.log(rv),math.log(float(c["priceCoefficientVariation"])),str(c.get("typeLabel","MISSING")),str(c.get("quoteCoin","MISSING")),math.log1p(float(c.get("maxLeverage") or 0))))
assert len(rows)==1100
y=np.array([r[0] for r in rows]); x=np.array([r[1] for r in rows]); typ=[r[2] for r in rows]; quote=[r[3] for r in rows]; lev=np.array([r[4] for r in rows])
def dummies(vals):
 cats=sorted(set(vals)); return np.column_stack([np.array([v==c for v in vals],float) for c in cats[1:]]) if len(cats)>1 else np.empty((len(vals),0))
C=np.column_stack([np.ones(len(rows)),dummies(typ),dummies(quote),lev])
X=np.column_stack([C,x])
def fit(A,b):
 beta=np.linalg.lstsq(A,b,rcond=None)[0]; resid=b-A@beta; rank=np.linalg.matrix_rank(A); r2=1-(resid@resid)/np.sum((b-b.mean())**2); adj=1-(1-r2)*(len(b)-1)/(len(b)-rank); return beta,resid,rank,adj
b0,e0,r0,a0=fit(C,y); b1,e1,r1,a1=fit(X,y)
# Partial coefficient equals residualized x/y slope.
rx=np.linalg.lstsq(C,x,rcond=None)[1] if False else x-C@np.linalg.lstsq(C,x,rcond=None)[0]
ry=y-C@np.linalg.lstsq(C,y,rcond=None)[0]
obs=float(rx@ry/(rx@rx)); assert abs(obs-b1[-1])<1e-9
rng=np.random.default_rng(20261213); groups={}
for i,(t,q) in enumerate(zip(typ,quote)): groups.setdefault((t,q),[]).append(i)
perm_groups=[np.array(v) for v in groups.values() if len(v)>=5]
small=[len(v) for v in groups.values() if len(v)<5]
ge=0
for _ in range(5000):
 xp=rx.copy()
 for ix in perm_groups: xp[ix]=rng.permutation(xp[ix])
 val=float(xp@ry/(xp@xp))
 if abs(val)>=abs(obs): ge+=1
pval=(ge+1)/5001
print({"n":len(rows),"baseline_adj_r2":a0,"augmented_adj_r2":a1,"coefficient":float(b1[-1]),"permutation_p":pval,"permutable_strata":len(perm_groups),"small_strata":small})
# HC3 sensitivity, exclude the singleton typeLabel=3 only; this is not the primary sample.
keep=np.array([t!="3" for t in typ]); A=X[keep]; yy=y[keep]; beta=np.linalg.lstsq(A,yy,rcond=None)[0]; resid=yy-A@beta
inv=np.linalg.pinv(A.T@A); h=np.sum((A@inv)*A,axis=1); meat=A.T@((resid/(1-h))[:,None]**2*A); covhc=inv@meat@inv
se=float(np.sqrt(covhc[-1,-1])); ci=[float(beta[-1]-1.96*se),float(beta[-1]+1.96*se)]
print({"singleton_excluded_n":int(keep.sum()),"sensitivity_coef":float(beta[-1]),"hc3_se":se,"ci95":ci,"max_hat":float(h.max())})
