#!/usr/bin/env python3
"""Independent close-location/relative-volume forecast reproduction; stdlib + NumPy."""
import argparse,csv,gzip,io,zipfile,json,hashlib,datetime as dt
from collections import defaultdict
import numpy as np
SHA="eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de"
def classify(x):
 t=" ".join(str(x.get(k,"")).lower() for k in ("underlyingType","underlyingSubType","category","conceptPlate","assetClass","displayNameEn","baseCoinName"))
 groups=[("crypto",("crypto","digital asset","digital_asset","trade-zone-mainly","layer1","layer 1","layer2","layer 2","pow","proof of work","defi","meme","nft","web3","gaming","depin","infrastructure","0fees")),("equity",("equity","stock","share","etf")),("index",("index","indices")),("commodity",("commodity","commodities","energy","oil","gas")),("precious_metal",("precious metal","gold","silver","copper")),("fx",("forex","foreign exchange","fx"))]
 for c,markers in groups:
  if any(m in t for m in markers): return c
 return "unclassified"
def run(path):
 blob=open(path,"rb").read()
 assert hashlib.sha256(blob).hexdigest()==SHA
 z=zipfile.ZipFile(io.BytesIO(blob)); assert z.testzip() is None
 cat=json.loads(z.read("raw/contract_detail.json"))["data"]
 eligible=[x for x in cat if int(x.get("futureType",0))==1 and int(x.get("positionOpenType",0)) in (2,3) and int(x.get("state",0))==0 and x.get("apiAllowed") is not False and x.get("symbol")]
 assert len(cat)==1180 and len(eligible)==1167
 by=defaultdict(list)
 for x in eligible:
  s=x["symbol"]
  try: rr=list(csv.DictReader(io.StringIO(gzip.decompress(z.read("candles/"+s+".csv.gz")).decode())))
  except KeyError: continue
  if len(rr)<25: continue
  vals=[]
  for r in rr:
   try:
    t=int(float(r["time"])); o,h,l,c,v=map(float,(r["open"],r["high"],r["low"],r["close"],r["vol"]))
    if not np.isfinite([o,h,l,c,v]).all() or min(o,h,l,c)<=0 or v<0 or h<max(o,l,c) or l>min(o,h,c): continue
    vals.append((t,o,h,l,c,v))
   except (ValueError,TypeError): continue
  vals.sort(); vals=list({q[0]:q for q in vals}.values()); vals.sort()
  t=np.array([q[0] for q in vals]); h=np.array([q[2] for q in vals]); l=np.array([q[3] for q in vals]); c=np.array([q[4] for q in vals]); v=np.array([q[5] for q in vals]); n=len(t)
  ret=np.full(n,np.nan); ret[1:]=np.where(np.diff(t)==86400,np.log(c[1:]/c[:-1]),np.nan)
  for i in range(20,n-1):
   if not np.all(np.diff(t[i-20:i+1])==86400) or t[i+1]-t[i]!=86400 or not np.isfinite(ret[i-19:i+1]).all(): continue
   med=np.median(v[i-20:i]); rv=np.sum(ret[i-19:i+1]**2); r5=np.sum(ret[i-4:i+1])
   clv=0.0 if h[i]==l[i] else (2*c[i]-h[i]-l[i])/(h[i]-l[i])
   pressure=clv*np.log((v[i]+1e-12)/(med+1e-12)); y=ret[i+1]
   day=dt.datetime.fromtimestamp(t[i+1],tz=dt.timezone.utc).strftime("%Y-%m-%d")
   split=0 if day<="2023-12-31" else (1 if "2024-01-08"<=day<="2026-12-03" else -1)
   if split>=0 and np.isfinite([r5,rv,pressure,y]).all(): by[s].append((day,split,y,r5,np.log(rv+1e-12),pressure))
 preds=[]
 for s,rs in by.items():
  tr=[q for q in rs if q[1]==0]; te=[q for q in rs if q[1]==1]
  if len(tr)<100 or not te: continue
  X=np.array([[1,q[3],q[4]] for q in tr]); XA=np.array([[1,q[3],q[4],q[5]] for q in tr]); y=np.array([q[2] for q in tr])
  b=np.linalg.lstsq(X,y,rcond=None)[0]; a=np.linalg.lstsq(XA,y,rcond=None)[0]
  for q in te:
   xb=np.array([1,q[3],q[4]]); xa=np.array([1,q[3],q[4],q[5]])
   preds.append((q[0],s,q[2],float(xb@b),float(xa@a),q[5]))
 days=defaultdict(list)
 for q in preds: days[q[0]].append(q)
 dates=sorted(days); base=[]; aug=[]; ics=[]
 for d in dates:
  q=days[d]; y=np.array([r[2] for r in q]); p=np.array([r[5] for r in q])
  base.append(np.mean((y-np.array([r[3] for r in q]))**2)); aug.append(np.mean((y-np.array([r[4] for r in q]))**2))
  if len(q)>=20 and np.std(p)>0 and np.std(y)>0:
   from scipy.stats import rankdata
   ics.append(np.corrcoef(rankdata(p),rankdata(y))[0,1])
 diff=np.array(aug)-np.array(base); rng=np.random.default_rng(20261212); n=len(diff); boot=[]
 for _ in range(5000):
  starts=rng.integers(0,n,size=(n+6)//7); ix=np.concatenate([(s+np.arange(7))%n for s in starts])[:n]; boot.append(diff[ix].mean())
 return {"eligible":len(eligible),"valid_rows":sum(map(len,by.values())),"model_ready_symbols":len(set(q[1] for q in preds)),"oos_predictions":len(preds),"oos_dates":n,"baseline_mse":float(np.mean(base)),"augmented_mse":float(np.mean(aug)),"delta":float(diff.mean()),"delta_pct":float(diff.mean()/np.mean(base)*100),"ci95":np.quantile(boot,[.025,.975]).tolist(),"median_daily_rank_ic":float(np.median(ics)),"positive_ic_fraction":float(np.mean(np.array(ics)>0))}
if __name__=="__main__":
 p=argparse.ArgumentParser(); p.add_argument("--zip",required=True); p.add_argument("--out",required=True); a=p.parse_args(); r=run(a.zip); open(a.out,"w").write(json.dumps(r,indent=2,sort_keys=True)+"\n"); print(json.dumps(r,indent=2))
