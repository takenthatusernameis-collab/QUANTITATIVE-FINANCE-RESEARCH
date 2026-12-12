#!/usr/bin/env python3
"""Primary NumPy implementation for the pinned MEXC maxLeverage/RV30 study."""
import argparse,csv,gzip,hashlib,io,json,math,zipfile
from collections import Counter
from datetime import datetime,timezone
from pathlib import Path
import numpy as np
from scipy.stats import norm,spearmanr
SHA="eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de"
def run(path):
 assert hashlib.sha256(path.read_bytes()).hexdigest()==SHA
 with zipfile.ZipFile(path) as z:
  assert z.testzip() is None
  coverage=list(csv.DictReader(z.read("coverage.csv").decode().splitlines()))
  verified=0
  for row in coverage:
   name=row.get("candle_file"); expected=row.get("candle_file_sha256")
   if name and expected:
    if hashlib.sha256(z.read(name)).hexdigest()!=expected: raise ValueError("candle member hash mismatch: "+name)
    verified+=1
  assert len(coverage)==1180 and verified==1180
  cat=[]
  with gzip.GzipFile(fileobj=z.open("catalogue_snapshot.jsonl.gz")) as f:
   for line in f:
    x=json.loads(line)
    if x.get("record_type")!="instrument": continue
    r=x["raw_fields"]
    if r.get("futureType")==1 and r.get("positionOpenType") in (2,3) and r.get("state")==0 and r.get("apiAllowed") is not False and x.get("symbol"): cat.append(x)
  assert len(cat)==1167 and len({x["symbol"] for x in cat})==1167
  end=int(datetime(2026,12,7,tzinfo=timezone.utc).timestamp()); start=end-30*86400
  rows=[]
  for x in cat:
   r=x["raw_fields"]; lev=r.get("maxLeverage"); sym=x["symbol"]
   if not isinstance(lev,(int,float)) or lev<=0: continue
   try:
    with gzip.GzipFile(fileobj=z.open("candles/"+sym+".csv.gz")) as f:
     d={int(a["time"]):float(a["close"]) for a in csv.DictReader(io.TextIOWrapper(f,encoding="utf-8",newline="")) if a.get("time") and a.get("close")}
   except KeyError: continue
   ts=range(start,end+86400,86400)
   if any(t not in d for t in ts): continue
   c=[d[t] for t in ts]; ret=np.diff(c)/np.asarray(c[:-1]); rv=float(ret@ret)
   if rv>0 and math.isfinite(rv): rows.append((sym,str(r.get("typeLabel")),str(r.get("quoteCoin")),math.log(float(lev)),math.log(rv),float(lev)))
 n=len(rows); assert n==1100
 y=np.array([r[4] for r in rows]); groups=sorted({r[1] for r in rows}); quotes=sorted({r[2] for r in rows})
 cols=[np.ones(n)]
 for g in groups[1:]: cols.append(np.array([r[1]==g for r in rows],float))
 for q in quotes[1:]: cols.append(np.array([r[2]==q for r in rows],float))
 X0=np.column_stack(cols); X1=np.column_stack(cols+[np.array([r[3] for r in rows])])
 def fit(X,robust=False):
  b=np.linalg.lstsq(X,y,rcond=None)[0]; e=y-X@b; k=X.shape[1]; r2=1-(e@e)/np.sum((y-y.mean())**2); adj=1-(1-r2)*(n-1)/(n-k)
  out={"r2":float(r2),"adjusted_r2":float(adj),"coefficients":b.tolist()}
  if robust:
   inv=np.linalg.inv(X.T@X); h=np.sum((X@inv)*X,axis=1); meat=X.T@(((e/(1-h))**2)[:,None]*X); cov=inv@meat@inv; se=np.sqrt(np.diag(cov)); z=b[-1]/se[-1]
   out.update({"leverage_beta":float(b[-1]),"hc3_se":float(se[-1]),"hc3_z":float(z),"hc3_p_two_sided":float(2*norm.sf(abs(z))),"hc3_ci95":[float(b[-1]-norm.ppf(.975)*se[-1]),float(b[-1]+norm.ppf(.975)*se[-1])]})
  return out
 b0=fit(X0); b1=fit(X1,True); sp=spearmanr([r[5] for r in rows],y)
 return {"archive_sha256":SHA,"catalogue_members":len(cat),"ready_30_consecutive_returns":n,"not_ready":len(cat)-n,"raw_typeLabel_counts":dict(Counter(str(x["raw_fields"].get("typeLabel")) for x in cat)),"ready_typeLabel_counts":dict(Counter(r[1] for r in rows)),"ready_quote_counts":dict(Counter(r[2] for r in rows)),"baseline":b0,"augmented":b1,"adjusted_r2_change":b1["adjusted_r2"]-b0["adjusted_r2"],"spearman_rho_unadjusted":float(sp.statistic),"spearman_p_unadjusted":float(sp.pvalue)}
if __name__=="__main__":
 a=argparse.ArgumentParser();a.add_argument("archive",type=Path);a.add_argument("--out",type=Path,default=Path("results.json"));x=a.parse_args();res=run(x.archive);x.out.write_text(json.dumps(res,sort_keys=True,indent=2)+"\n");print(json.dumps(res,indent=2,sort_keys=True))
