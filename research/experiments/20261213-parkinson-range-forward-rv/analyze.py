# Reproduction runner. Place the pinned artifact at ./mexc-research.zip and extract it to ./mexc_run.
import os,glob,gzip,json,hashlib,zipfile,math
import numpy as np,pandas as pd
ZIP=os.environ.get("MEXC_ARCHIVE","mexc-research.zip"); ROOT=os.environ.get("MEXC_EXTRACTED","mexc_run")
EXPECTED="eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de"
assert hashlib.sha256(open(ZIP,"rb").read()).hexdigest()==EXPECTED
with zipfile.ZipFile(ZIP) as z:
 assert z.testzip() is None
 rec=[json.loads(x) for x in gzip.decompress(z.read("catalogue_snapshot.jsonl.gz")).decode().splitlines() if json.loads(x).get("record_type")=="instrument"]
 assert len(rec)==1180
 elig=[r for r in rec if r["future_type"]==1 and r["raw_fields"].get("positionOpenType") in (2,3) and r["raw_fields"].get("state")==0 and r["raw_fields"].get("apiAllowed") is not False and r["symbol"]]
 assert len(elig)==1167
 cov=pd.read_csv(__import__("io").BytesIO(z.read("coverage.csv"))); cv=dict(zip(cov.symbol,cov.candle_file_sha256))
 hashes={r["symbol"]:hashlib.sha256(z.read("candles/"+r["symbol"]+".csv.gz")).hexdigest() for r in elig}
 assert all(hashes[s]==cv[s] for s in hashes)
files={os.path.basename(f)[:-7]:f for f in glob.glob(ROOT+"/candles/*.csv.gz")}; rows=[]; excluded={}
for r in elig:
 s=r["symbol"]; f=files.get(s)
 if not f: excluded[s]="NO_CANDLE_FILE"; continue
 d=pd.read_csv(f,compression="gzip")
 if len(d)==0: excluded[s]="ZERO_ROWS"; continue
 d=d.sort_values("time").drop_duplicates("time",keep=False); cols=["open","high","low","close","vol","amount"]
 for c in cols: d[c]=pd.to_numeric(d[c],errors="coerce")
 ok=np.isfinite(d[cols]).all(axis=1)&(d[["open","high","low","close"]]>0).all(axis=1)&(d.vol>=0)&(d.amount>=0)&(d.high>=d[["open","close","low"]].max(axis=1))&(d.low<=d[["open","close"]].min(axis=1))
 d=d.loc[ok].copy(); d["date"]=pd.to_datetime(d.time,unit="s",utc=True).dt.floor("D"); d=d.drop_duplicates("date",keep=False).sort_values("date")
 if len(d)<30: excluded[s]="INSUFFICIENT_VALID_BARS"; continue
 dates=d.date.to_numpy(); c=d.close.to_numpy(float); h=d.high.to_numpy(float); l=d.low.to_numpy(float); lr=np.full(len(d),np.nan); lr[1:]=np.log(c[1:]/c[:-1])
 for i in range(22,len(d)-5):
  if not np.all(np.diff(dates[i-22:i+6]).astype("timedelta64[D]").astype(int)==1): continue
  rv1=lr[i]**2; rv5=np.sum(lr[i-4:i+1]**2); rv22=np.sum(lr[i-21:i+1]**2); park=np.log(h[i]/l[i])**2/(4*np.log(2)); y=np.sum(lr[i+1:i+6]**2)
  if min(rv1,rv5,rv22,park,y)<=0 or not np.isfinite([rv1,rv5,rv22,park,y]).all(): continue
  rows.append((s,pd.Timestamp(dates[i]).strftime("%Y-%m-%d"),np.log(rv1),np.log(rv5),np.log(rv22),np.log(park),y))
D=pd.DataFrame(rows,columns=["symbol","date","x1","x5","x22","xp","y"]); D["date"]=pd.to_datetime(D.date,utc=True)
pred=[]; beta=[]; ntr=noos=0
for s,g in D.groupby("symbol"):
 tr=g[g.date<=pd.Timestamp("2023-12-26",tz="UTC")]; te=g[g.date>=pd.Timestamp("2024-01-01",tz="UTC")]
 if len(tr)<100 or len(te)<20: continue
 X=np.column_stack([np.ones(len(tr)),tr[["x1","x5","x22"]].to_numpy()]); XA=np.column_stack([X,tr.xp.to_numpy()]); y=np.log(tr.y.to_numpy())
 b=np.linalg.lstsq(X,y,rcond=None)[0]; ba=np.linalg.lstsq(XA,y,rcond=None)[0]; sm=np.mean(np.exp(y-X@b)); sma=np.mean(np.exp(y-XA@ba))
 E=np.column_stack([np.ones(len(te)),te[["x1","x5","x22"]].to_numpy()]); EA=np.column_stack([E,te.xp.to_numpy()])
 for date,yv,p0,p1 in zip(te.date,te.y,np.exp(E@b)*sm,np.exp(EA@ba)*sma): pred.append((s,date,yv,p0,p1))
 beta.append(ba[-1]); ntr+=len(tr); noos+=len(te)
P=pd.DataFrame(pred,columns=["symbol","date","actual","base","aug"]); P["q0"]=np.log(P.base/P.actual)+P.actual/P.base-1; P["q1"]=np.log(P.aug/P.actual)+P.actual/P.aug-1
by=P.groupby("date")[["q0","q1"]].mean(); delta=(by.q1-by.q0).to_numpy(); rng=np.random.default_rng(20261213); n=len(delta); boot=[]
for _ in range(5000):
 st=rng.integers(0,n,size=math.ceil(n/7)); ix=np.concatenate([(s+np.arange(7))%n for s in st])[:n]; boot.append(delta[ix].mean())
out={"cohort":len(elig),"model_ready_symbols":len(beta),"training_rows":ntr,"oos_rows":noos,"oos_dates":n,"baseline_qlike":by.q0.mean(),"augmented_qlike":by.q1.mean(),"delta":by.q1.mean()-by.q0.mean(),"ci95":np.quantile(boot,[.025,.975]).tolist(),"median_beta":float(np.median(beta))}
print(json.dumps(out,indent=2)); open("reproduced_results.json","w").write(json.dumps(out,indent=2)+"\n")
