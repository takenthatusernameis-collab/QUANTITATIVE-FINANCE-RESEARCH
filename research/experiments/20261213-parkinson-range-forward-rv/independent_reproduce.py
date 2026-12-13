# Independent standard-library CSV/gzip + NumPy reproduction; no pandas/shared loader.
import csv,gzip,glob,os,json,hashlib,zipfile,math,datetime
import numpy as np
ZIP=os.environ.get("MEXC_ARCHIVE","mexc-research.zip"); ROOT=os.environ.get("MEXC_EXTRACTED","mexc_run"); EXPECTED="eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de"
assert hashlib.sha256(open(ZIP,"rb").read()).hexdigest()==EXPECTED
with zipfile.ZipFile(ZIP) as z:
 assert z.testzip() is None
 rec=[json.loads(x) for x in gzip.decompress(z.read("catalogue_snapshot.jsonl.gz")).decode().splitlines() if json.loads(x).get("record_type")=="instrument"]
 elig=[x for x in rec if x["future_type"]==1 and x["raw_fields"].get("positionOpenType") in (2,3) and x["raw_fields"].get("state")==0 and x["raw_fields"].get("apiAllowed") is not False and x.get("symbol")]
 assert len(rec)==1180 and len(elig)==1167
 cov={r["symbol"]:r["candle_file_sha256"] for r in csv.DictReader(z.read("coverage.csv").decode().splitlines())}; names=set(z.namelist())
 hashes={s:hashlib.sha256(z.read("candles/"+s+".csv.gz")).hexdigest() for s in [x["symbol"] for x in elig]}
 assert len(hashes)==1167 and all(hashes[s]==cov[s] for s in hashes)
fm={os.path.basename(f)[:-7]:f for f in glob.glob(ROOT+"/candles/*.csv.gz")}; rows=[]
for rec in elig:
 s=rec["symbol"]; f=fm.get(s)
 if not f: continue
 with gzip.open(f,"rt",newline="") as q: data=list(csv.DictReader(q))
 if not data: continue
 data.sort(key=lambda x:int(x["time"])); seen=set(); clean=[]
 for x in data:
  try:
   day=datetime.datetime.fromtimestamp(int(x["time"]),datetime.timezone.utc).date(); o,h,l,c,v,a=[float(x[k]) for k in ("open","high","low","close","vol","amount")]
   if day in seen or not all(math.isfinite(z) for z in [o,h,l,c,v,a]) or min(o,h,l,c)<=0 or min(v,a)<0 or h<max(o,c,l) or l>min(o,c): continue
   seen.add(day); clean.append((day,o,h,l,c,v,a))
  except Exception: continue
 if len(clean)<30: continue
 dates=[x[0] for x in clean]; c=np.array([x[4] for x in clean]); h=np.array([x[2] for x in clean]); l=np.array([x[3] for x in clean]); lr=np.full(len(c),np.nan); lr[1:]=np.log(c[1:]/c[:-1])
 for i in range(22,len(clean)-5):
  if any((dates[j+1]-dates[j]).days!=1 for j in range(i-22,i+5)): continue
  rv1=lr[i]**2; rv5=np.sum(lr[i-4:i+1]**2); rv22=np.sum(lr[i-21:i+1]**2); park=np.log(h[i]/l[i])**2/(4*np.log(2)); y=np.sum(lr[i+1:i+6]**2)
  if min(rv1,rv5,rv22,park,y)<=0 or not np.isfinite([rv1,rv5,rv22,park,y]).all(): continue
  rows.append((s,dates[i],np.log(rv1),np.log(rv5),np.log(rv22),np.log(park),y))
groups={}
for x in rows: groups.setdefault(x[0],[]).append(x)
tr_end=datetime.date(2023,12,26); os_start=datetime.date(2024,1,1); preds=[]; betas=[]; ntr=noos=0
for s,rr in groups.items():
 tr=[x for x in rr if x[1]<=tr_end]; te=[x for x in rr if x[1]>=os_start]
 if len(tr)<100 or len(te)<20: continue
 X=np.column_stack([np.ones(len(tr)),np.array([x[2:5] for x in tr])]); XA=np.column_stack([X,np.array([x[5] for x in tr])]); y=np.log([x[6] for x in tr])
 b=np.linalg.lstsq(X,y,rcond=None)[0]; ba=np.linalg.lstsq(XA,y,rcond=None)[0]; sm=np.mean(np.exp(y-X@b)); sma=np.mean(np.exp(y-XA@ba))
 E=np.column_stack([np.ones(len(te)),np.array([x[2:5] for x in te])]); EA=np.column_stack([E,np.array([x[5] for x in te])])
 for x,p0,p1 in zip(te,np.exp(E@b)*sm,np.exp(EA@ba)*sma): preds.append((x[1],x[6],p0,p1))
 betas.append(ba[-1]); ntr+=len(tr); noos+=len(te)
bydate={}
for d,y,p0,p1 in preds:
 q0=np.log(p0/y)+y/p0-1; q1=np.log(p1/y)+y/p1-1; bydate.setdefault(d,[]).append((q0,q1))
dates=sorted(bydate); delta=np.array([np.mean([x[1]-x[0] for x in bydate[d]]) for d in dates]); bmean=np.mean([np.mean([x[0] for x in bydate[d]]) for d in dates]); amean=np.mean([np.mean([x[1] for x in bydate[d]]) for d in dates])
rng=np.random.default_rng(20261213); n=len(delta); boot=[]
for _ in range(5000):
 st=rng.integers(0,n,size=math.ceil(n/7)); ix=np.concatenate([(s+np.arange(7))%n for s in st])[:n]; boot.append(delta[ix].mean())
out={"cohort":len(elig),"model_ready_symbols":len(betas),"training_rows":ntr,"oos_rows":noos,"oos_dates":n,"baseline_qlike":bmean,"augmented_qlike":amean,"delta":amean-bmean,"ci95":np.quantile(boot,[.025,.975]).tolist(),"median_beta":float(np.median(betas))}
print(json.dumps(out,indent=2))
