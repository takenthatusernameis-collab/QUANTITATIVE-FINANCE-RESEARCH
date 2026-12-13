import csv,gzip,json,zipfile,hashlib,math,sys,io
import numpy as np
ZIP=sys.argv[1] if len(sys.argv)>1 else "mexc-research.zip"
EXPECTED="eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de"
assert hashlib.sha256(open(ZIP,"rb").read()).hexdigest()==EXPECTED
z=zipfile.ZipFile(ZIP); assert z.testzip() is None
catalog=[json.loads(x) for x in gzip.decompress(z.read("catalogue_snapshot.jsonl.gz")).decode().splitlines() if json.loads(x).get("record_type")=="instrument"]
rows=[r for r in catalog if r["future_type"]==1 and r["raw_fields"].get("positionOpenType") in (2,3) and r["raw_fields"].get("state")==0 and r["raw_fields"].get("apiAllowed") is not False and r.get("symbol")]
assert len(catalog)==1180 and len(rows)==1167
coverage={r["symbol"]:r["candle_file_sha256"] for r in csv.DictReader(io.StringIO(z.read("coverage.csv").decode()))}
assert len(coverage)==1180
for r in rows:
 name="candles/"+r["symbol"]+".csv.gz"
 assert hashlib.sha256(z.read(name)).hexdigest()==coverage[r["symbol"]]
symbols=[]; meta={}; close={}
for r in rows:
 s=r["symbol"]; symbols.append(s); meta[s]=(str(r["raw_fields"].get("typeLabel") or "unclassified"),str(r.get("quote_coin") or "UNKNOWN"))
 name="candles/"+s+".csv.gz"
 if name not in z.namelist(): continue
 data={}
 for line in gzip.decompress(z.read(name)).decode().splitlines()[1:]:
  a=line.split(",")
  try:
   t=int(a[0]); o,h,l,c,v,amt=map(float,a[1:7])
   if not all(map(math.isfinite,[o,h,l,c,v,amt])) or min(o,h,l,c)<=0 or v<0 or amt<0 or h<max(o,c,l) or l>min(o,c): continue
   day=t//86400
   if day in data: data.pop(day,None); continue
   data[day]=c
  except: continue
 close[s]=data
days=sorted(set(d for x in close.values() for d in x)); ret={s:{} for s in symbols}
for s,vals in close.items():
 for d in days:
  if d in vals and d-1 in vals: ret[s][d]=math.log(vals[d]/vals[d-1])
groups={}
for s in symbols: groups.setdefault(meta[s],[]).append(s)
epoch_start=math.floor(__import__("datetime").datetime(2024,1,1,tzinfo=__import__("datetime").timezone.utc).timestamp()/86400)
mondays=[d for d in days if (d+3)%7==0 and d>=epoch_start and all(d+k in days for k in range(1,6))]
blocks=[]; prev={}
for d in mondays:
 active={}
 for g,ss in groups.items():
  if len(ss)<20: continue
  valid=[s for s in ss if all(d-k in ret[s] for k in range(59,-1,-1))]
  if len(valid)<20: continue
  X=np.array([[ret[s][d-k] for s in valid] for k in range(59,-1,-1)],float); n=len(valid); b=[]
  for j in range(n):
   y=(X.sum(axis=1)-X[:,j])/(n-1); x=X[:,j]; vy=np.var(y,ddof=1)
   b.append(np.cov(x,y,ddof=1)[0,1]/vy if vy>0 else np.nan)
  ix=np.argsort(np.array(b)); q=max(1,int(math.floor(n*.2)))
  lo=[valid[i] for i in ix[:q] if all(d+k in ret[valid[i]] for k in range(1,6))]
  sh=[valid[i] for i in ix[-q:] if all(d+k in ret[valid[i]] for k in range(1,6))]
  if lo and sh: active[g]=(lo,sh)
 if not active: continue
 w={}; G=len(active)
 for lo,sh in active.values():
  for s in lo:w[s]=w.get(s,0)+1/(G*len(lo))
  for s in sh:w[s]=w.get(s,0)-1/(G*len(sh))
 gross=np.prod([1+sum(w[s]*ret[s][d+k] for s in w) for k in range(1,6)])-1
 turn=sum(abs(v-prev.get(s,0)) for s,v in w.items())+sum(abs(v) for s,v in prev.items() if s not in w)
 blocks.append((d,gross,turn,G)); prev=w
exitturn=sum(abs(v) for v in prev.values())
net=np.array([b[1]-(b[2]+(exitturn if i==len(blocks)-1 else 0))*.0013 for i,b in enumerate(blocks)])
rng=np.random.default_rng(20261213); n=len(net); boot=[]
for _ in range(5000):
 starts=rng.integers(0,n,size=math.ceil(n/5)); ix=np.concatenate([(s+np.arange(5))%n for s in starts])[:n]; boot.append(net[ix].mean())
print(json.dumps({"catalogue":len(catalog),"cohort":len(rows),"symbols_with_valid_candles":sum(bool(v) for v in close.values()),"blocks":len(blocks),"gross_mean":float(np.mean([b[1] for b in blocks])),"net_mean":float(net.mean()),"ci95":np.quantile(boot,[.025,.975]).tolist(),"mean_turnover":float(np.mean([b[2] for b in blocks]))},indent=2))
