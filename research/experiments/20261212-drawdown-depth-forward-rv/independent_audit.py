#!/usr/bin/env python3
"""Independent standard-library ingestion and feature reconstruction for drawdown test."""
import argparse,csv,gzip,io,json,zipfile,hashlib,math
from collections import defaultdict
from datetime import datetime,timezone
import numpy as np
EXPECTED="eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de"
def main():
 p=argparse.ArgumentParser();p.add_argument("--archive",required=True);a=p.parse_args()
 raw=open(a.archive,"rb").read();assert hashlib.sha256(raw).hexdigest()==EXPECTED
 z=zipfile.ZipFile(io.BytesIO(raw));assert z.testzip() is None
 cat=json.loads(z.read("raw/contract_detail.json"))["data"];eligible=[]
 for x in cat:
  try:
   if int(x.get("futureType",0))==1 and int(x.get("positionOpenType",0)) in (2,3) and int(x.get("state",0))==0 and x.get("apiAllowed") is not False and x.get("symbol"):eligible.append(x)
  except (TypeError,ValueError):pass
 assert len(eligible)==1167
 bad={}
 for n in z.namelist():
  if n.startswith("quarantine/") and n.endswith(".jsonl"):
   for line in z.read(n).decode().splitlines():
    q=json.loads(line);bad.setdefault(q["symbol"],set()).add(int(q["time"]))
 bysym=defaultdict(list)
 for inst in eligible:
  sym=inst["symbol"];name="candles/"+sym+".csv.gz"
  if name not in z.namelist():continue
  with gzip.GzipFile(fileobj=io.BytesIO(z.read(name))) as g: rr=list(csv.DictReader(io.TextIOWrapper(g,encoding="utf-8")))
  rr=[x for x in rr if int(x["time"]) not in bad.get(sym,set())];rr.sort(key=lambda x:int(x["time"]))
  t=[int(x["time"]) for x in rr];c=[float(x["close"]) for x in rr];r=[float("nan")]*len(t);ok=[False]*len(t)
  for i in range(1,len(t)):
   if t[i]-t[i-1]==86400:r[i]=math.log(c[i]/c[i-1]);ok[i]=True
  for i in range(28,len(t)-5):
   if not all(ok[j] for j in range(i-27,i+6)) or t[i+5]-t[i]!=432000:continue
   dd=math.log(c[i]/max(c[i-19:i+1]));a1=r[i]**2;a7=sum(v*v for v in r[i-6:i+1]);a28=sum(v*v for v in r[i-27:i+1]);y=sum(v*v for v in r[i+1:i+6])
   if min(a1,a7,a28,y)>0:bysym[sym].append((t[i],dd,a1,a7,a28,y))
 lo=int(datetime(2021,1,1,tzinfo=timezone.utc).timestamp());cut=int(datetime(2023,12,27,tzinfo=timezone.utc).timestamp());oo=int(datetime(2024,1,1,tzinfo=timezone.utc).timestamp());end=int(datetime(2026,12,8,tzinfo=timezone.utc).timestamp())
 daily=defaultdict(lambda:[[],[]]);co=[];nrows=0
 for sym,rows in bysym.items():
  tr=[v for v in rows if lo<=v[0]<cut];te=[v for v in rows if oo<=v[0]<end]
  if len(tr)<100 or not te:continue
  X=np.array([[1,math.log(v[2]),math.log(v[3]),math.log(v[4])] for v in tr]);Xa=np.column_stack((X,[v[1] for v in tr]));y=np.log([v[5] for v in tr])
  b=np.linalg.lstsq(X,y,rcond=None)[0];ba=np.linalg.lstsq(Xa,y,rcond=None)[0];sm=np.exp(y-X@b).mean();sma=np.exp(y-Xa@ba).mean();co.append(float(ba[-1]))
  for t,dd,a1,a7,a28,yv in te:
   xb=np.array([1,math.log(a1),math.log(a7),math.log(a28)]);xa=np.append(xb,dd)
   pb=math.exp(max(-60,min(40,float(xb@b))))*sm;pa=math.exp(max(-60,min(40,float(xa@ba))))*sma
   daily[t][0].append(yv/pb-math.log(yv/pb)-1);daily[t][1].append(yv/pa-math.log(yv/pa)-1);nrows+=1
 dates=sorted(daily);base=np.array([np.mean(daily[t][0]) for t in dates]);aug=np.array([np.mean(daily[t][1]) for t in dates]);delta=aug-base
 rng=np.random.default_rng(20261212);boot=[]
 for _ in range(5000):
  ix=[]
  while len(ix)<len(delta):
   s=int(rng.integers(0,len(delta)));ix.extend((s+np.arange(7))%len(delta))
  boot.append(float(delta[np.array(ix[:len(delta)])].mean()))
 print(json.dumps({"oos_rows":nrows,"oos_symbols":len(co),"oos_dates":len(dates),"baseline":float(base.mean()),"augmented":float(aug.mean()),"delta":float(delta.mean()),"ci95":np.quantile(boot,[.025,.975]).tolist(),"median_coefficient":float(np.median(co))},indent=2))
if __name__=="__main__":main()
