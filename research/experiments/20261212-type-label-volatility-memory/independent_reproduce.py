#!/usr/bin/env python3
"""Independent pandas/statsmodels reconstruction from the original MEXC ZIP."""
import argparse,gzip,hashlib,json,math,zipfile
from datetime import datetime,timezone
from pathlib import Path
import numpy as np,pandas as pd,statsmodels.formula.api as smf
from scipy.stats import spearmanr
SHA="eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de"
def run(path):
 assert hashlib.sha256(path.read_bytes()).hexdigest()==SHA
 rows=[]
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
  with gzip.GzipFile(fileobj=z.open("catalogue_snapshot.jsonl.gz")) as f:
   cat=[json.loads(line) for line in f]
  cat=[x for x in cat if x.get("record_type")=="instrument" and x["raw_fields"].get("futureType")==1 and x["raw_fields"].get("positionOpenType") in (2,3) and x["raw_fields"].get("state")==0 and x["raw_fields"].get("apiAllowed") is not False]
  assert len(cat)==1167
  end=int(datetime(2026,12,7,tzinfo=timezone.utc).timestamp()); start=end-30*86400; times=np.arange(start,end+86400,86400)
  for x in cat:
   r=x["raw_fields"]; lev=r.get("maxLeverage")
   if not isinstance(lev,(int,float)) or lev<=0: continue
   try:
    with gzip.GzipFile(fileobj=z.open("candles/"+x["symbol"]+".csv.gz")) as f: d=pd.read_csv(f,usecols=["time","close"])
   except KeyError: continue
   d=d.dropna().drop_duplicates("time").set_index("time").sort_index()
   if not np.isin(times,d.index.to_numpy()).all(): continue
   c=d.loc[times,"close"].to_numpy(float); ret=c[1:]/c[:-1]-1; rv=float(np.dot(ret,ret))
   if rv>0 and math.isfinite(rv): rows.append((x["symbol"],str(r.get("typeLabel")),str(r.get("quoteCoin")),float(lev),math.log(rv)))
 df=pd.DataFrame(rows,columns=["symbol","type_label","quote","max_lev","log_rv"]); assert len(df)==1100
 df["log_lev"]=np.log(df.max_lev)
 m0=smf.ols("log_rv ~ C(type_label)+C(quote)",data=df).fit()
 m1=smf.ols("log_rv ~ C(type_label)+C(quote)+log_lev",data=df).fit(cov_type="HC3")
 sp=spearmanr(df.max_lev,df.log_rv)
 return {"n":len(df),"groups":df.type_label.value_counts().sort_index().to_dict(),"quotes":df.quote.value_counts().sort_index().to_dict(),"baseline_adjusted_r2":float(m0.rsquared_adj),"augmented_adjusted_r2":float(m1.rsquared_adj),"beta":float(m1.params.log_lev),"hc3_se":float(m1.bse.log_lev),"hc3_z":float(m1.tvalues.log_lev),"hc3_p":float(m1.pvalues.log_lev),"ci95":[float(v) for v in m1.conf_int().loc["log_lev"]],"spearman_rho":float(sp.statistic),"spearman_p":float(sp.pvalue)}
if __name__=="__main__":
 a=argparse.ArgumentParser();a.add_argument("archive",type=Path);a.add_argument("--out",type=Path,default=Path("independent.json"));x=a.parse_args();res=run(x.archive);x.out.write_text(json.dumps(res,sort_keys=True,indent=2)+"\n");print(json.dumps(res,indent=2,sort_keys=True))
