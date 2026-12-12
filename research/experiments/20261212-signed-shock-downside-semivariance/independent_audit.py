#!/usr/bin/env python3
"""Independent stdlib CSV + NumPy reconstruction; no pandas/shared loader."""
import argparse,csv,gzip,hashlib,io,json,zipfile,datetime as dt
import numpy as np
SHA='eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de'
def category(x):
 t=' '.join(str(x.get(k,'')).lower() for k in ('underlyingType','underlyingSubType','category','conceptPlate','assetClass','displayNameEn','baseCoinName'))
 for c,ms in [('crypto',('crypto','digital asset','digital_asset','trade-zone-mainly','layer1','layer 1','layer2','layer 2','pow','proof of work','defi','meme','nft','web3','gaming','depin','infrastructure','0fees')),('equity',('equity','stock','share','etf')),('index',('index','indices')),('commodity',('commodity','commodities','energy','oil','gas')),('precious_metal',('precious metal','gold','silver','copper')),('fx',('forex','foreign exchange','fx'))]:
  if any(m in t for m in ms):return c
 return 'unclassified'
def main():
 p=argparse.ArgumentParser();p.add_argument('--zip',required=True);p.add_argument('--out',required=True);a=p.parse_args();blob=open(a.zip,'rb').read();assert hashlib.sha256(blob).hexdigest()==SHA
 z=zipfile.ZipFile(io.BytesIO(blob));assert z.testzip() is None;c=json.loads(z.read('raw/contract_detail.json'))['data'];assert len(c)==1180;cov={r['symbol']:r for r in csv.DictReader(io.StringIO(z.read('coverage.csv').decode()))}
 elig=[x for x in c if int(x.get('futureType',0))==1 and int(x.get('positionOpenType',0)) in (2,3) and int(x.get('state',0))==0 and x.get('apiAllowed') is not False and x.get('symbol')];assert len(elig)==1167;groups={}
 for x in elig:
  s=x['symbol'];m=cov[s].get('candle_file','')
  if not m:continue
  rs=list(csv.DictReader(io.StringIO(gzip.decompress(z.read(m)).decode())));v=[]
  for r in rs:
   o,h,l,cl=map(float,(r['open'],r['high'],r['low'],r['close']))
   if not np.isfinite([o,h,l,cl]).all() or min(o,h,l,cl)<=0 or h<max(o,l,cl) or l>min(o,h,cl):continue
   v.append((int(r['time']),cl))
  ret=[None]+[float(np.log(v[i][1]/v[i-1][1])) if v[i][0]-v[i-1][0]==86400 else None for i in range(1,len(v))];arr=[]
  for i in range(20,len(v)-5):
   h=ret[i-19:i+1];f=ret[i+1:i+6]
   if any(q is None for q in h+f):continue
   arr.append((dt.datetime.fromtimestamp(v[i][0],tz=dt.timezone.utc).strftime('%Y-%m-%d'),sum(min(q,0)**2 for q in h[-5:]),sum(q*q for q in h),max(-ret[i],0)*100,max(ret[i],0)*100,sum(min(q,0)**2 for q in f)))
  groups[s]=arr
 rows=[];co=[];eps=1e-10
 for s,rs in groups.items():
  tr=[r for r in rs if r[0]<='2023-12-31'];te=[r for r in rs if r[0]>='2024-01-08']
  if len(tr)<100 or not te:continue
  xb=np.array([[1,np.log(r[1]+eps),np.log(r[2]+eps)] for r in tr]);xa=np.array([[1,np.log(r[1]+eps),np.log(r[2]+eps),r[3],r[4]] for r in tr]);y=np.log(np.array([r[5] for r in tr])+eps);cb=np.linalg.lstsq(xb,y,rcond=None)[0];ca=np.linalg.lstsq(xa,y,rcond=None)[0];sb=np.exp(y-xb@cb).mean();sa=np.exp(y-xa@ca).mean()
  xo=np.array([[1,np.log(r[1]+eps),np.log(r[2]+eps)] for r in te]);xao=np.array([[1,np.log(r[1]+eps),np.log(r[2]+eps),r[3],r[4]] for r in te]);yy=np.array([r[5] for r in te]);pb=np.maximum(np.exp(np.clip(xo@cb,-50,20))*sb,eps);pa=np.maximum(np.exp(np.clip(xao@ca,-50,20))*sa,eps)
  for r,b0,a0 in zip(te,np.log(pb)+yy/pb,np.log(pa)+yy/pa):rows.append((r[0],b0,a0))
  co.append(ca[3:5])
 dates=sorted(set(r[0] for r in rows));diff=[];base_daily=[];aug_daily=[]
 for d in dates:
  q=[r for r in rows if r[0]==d];base_daily.append(np.mean([x[1] for x in q]));aug_daily.append(np.mean([x[2] for x in q]));diff.append(aug_daily[-1]-base_daily[-1])
 diff=np.array(diff);rng=np.random.default_rng(20261212);boot=[];n=len(diff)
 for _ in range(5000):
  ix=[]
  while len(ix)<n:
   st=int(rng.integers(n));ix.extend((st+np.arange(7))%n)
  boot.append(diff[np.asarray(ix[:n])].mean())
 out={'eligible':len(elig),'model_ready_symbols':len(co),'oos_rows':len(rows),'oos_dates':len(dates),'baseline_qlike':float(np.mean(base_daily)),'augmented_qlike':float(np.mean(aug_daily)),'delta':float(diff.mean()),'ci95':np.quantile(boot,[.025,.975]).tolist(),'median_negative_coef':float(np.median([x[0] for x in co])),'median_positive_coef':float(np.median([x[1] for x in co]))}
 open(a.out,'w').write(json.dumps(out,indent=2,sort_keys=True)+'\n');print(json.dumps(out,indent=2,sort_keys=True))
if __name__=='__main__':main()
