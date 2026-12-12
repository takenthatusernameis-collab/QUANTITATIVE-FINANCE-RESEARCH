#!/usr/bin/env python3
"""Independent standard-library CSV + NumPy reproduction; no pandas imports."""
import argparse,csv,gzip,hashlib,io,json,math,zipfile
from collections import defaultdict,Counter
from pathlib import Path
import numpy as np
SHA='eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de'
SEED=20261212; BLOCK=7; BOOT=5000

def digest(p):
 h=hashlib.sha256()
 with open(p,'rb') as f:
  while True:
   b=f.read(1<<20)
   if not b: break
   h.update(b)
 return h.hexdigest()

def main():
 ap=argparse.ArgumentParser()
 ap.add_argument('--archive',required=True)
 ap.add_argument('--out',default='independent_reproduction.json')
 a=ap.parse_args()
 if digest(a.archive)!=SHA: raise SystemExit('archive hash mismatch')
 bysym=defaultdict(list); cats={}
 with zipfile.ZipFile(a.archive) as z:
  if z.testzip() is not None: raise SystemExit('CRC mismatch')
  raw=json.loads(z.read('raw/contract_detail.json'))['data']
  eligible=[x for x in raw if x.get('futureType')==1 and x.get('positionOpenType') in (2,3) and x.get('state')==0 and x.get('apiAllowed') is not False and x.get('symbol')]
  if len(eligible)!=1167 or len({x['symbol'] for x in eligible})!=1167: raise SystemExit('universe mismatch')
  for x in eligible:
   s=x['symbol']
   vals=[x.get(k) for k in ('underlyingType','underlyingSubType','category','conceptPlate','assetClass','displayNameEn','baseCoinName')]
   t=' '.join(str(v).lower() for v in vals if v is not None)
   groups=(("crypto",("crypto","digital asset","digital_asset","trade-zone-mainly","layer1","layer 1","layer2","layer 2","pow","proof of work","defi","meme","nft","web3","gaming","depin","infrastructure","0fees")),("equity",("equity","stock","share","etf")),("index",("index","indices")),("commodity",("commodity","commodities","energy","oil","gas")),("precious_metal",("precious metal","gold","silver","copper")),("fx",("forex","foreign exchange","fx")))
   cats[s]='unclassified'
   for cname,markers in groups:
    if any(m in t for m in markers): cats[s]='commodity' if cname=='precious_metal' else cname; break
  for name in z.namelist():
   if not name.startswith('candles/') or not name.endswith('.csv.gz'): continue
   sym=name[8:-7]
   if sym not in cats: continue
   with gzip.GzipFile(fileobj=io.BytesIO(z.read(name))) as f:
    rd=csv.DictReader(io.TextIOWrapper(f,encoding='utf-8')); arr=[]
    for r in rd:
     try:
      ts=int(r['time']);o=float(r['open']);h=float(r['high']);l=float(r['low']);c=float(r['close']);amt=float(r['amount'])
      if not all(map(math.isfinite,[o,h,l,c,amt])) or min(o,h,l,c)<=0 or amt<0 or h<max(o,c,l) or l>min(o,c,h): continue
      arr.append((ts,c,amt))
     except: continue
   arr.sort(); bysym[sym]=arr
 rows=[]
 for sym,arr in bysym.items():
  if len(arr)<22: continue
  ret=[float('nan')]*len(arr)
  for i in range(1,len(arr)): ret[i]=math.log(arr[i][1]/arr[i-1][1])
  la=[math.log1p(x[2]) for x in arr]
  for i in range(21,len(arr)-1):
   pr=ret[i-20:i]
   if not all(math.isfinite(x) for x in pr): continue
   scale=float(np.std(pr,ddof=1))
   if not math.isfinite(scale) or scale<=1e-12: continue
   v=la[i]-float(np.median(la[i-20:i])); r=ret[i]
   y=math.log(arr[i+1][1]/arr[i][1])/scale
   if not all(map(math.isfinite,[v,r,y])): continue
   pressure=max(-r/scale,0)*max(v,0)
   ts=arr[i+1][0]
   date=__import__('datetime').datetime.fromtimestamp(ts,__import__('datetime').timezone.utc).strftime('%Y-%m-%d')
   rows.append((sym,date,r/scale,v,pressure,y,(arr[i+1][0]-arr[i][0])/86400))
 train=[r for r in rows if r[1]<='2024-12-30']; oos=[r for r in rows if r[1]>='2025-01-01']
 ntrain=Counter(r[0] for r in train); ready={s for s,n in ntrain.items() if n>=100}
 train=[r for r in train if r[0] in ready]; oos=[r for r in oos if r[0] in ready]
 means={}
 for s in ready:
  rr=[r for r in train if r[0]==s]
  means[s]=np.array([np.mean([r[j] for r in rr]) for j in (2,3,4,5)])
 def regress(feats):
  xs=[];ys=[];ws=[]
  for r in train:
   m=means[r[0]]; vals=np.array([r[j] for j in feats]); y=r[5]-m[3]
   xs.append(vals-np.array([m[{2:0,3:1,4:2}[j]] for j in feats])); ys.append(y); ws.append(1/math.sqrt(ntrain[r[0]]))
  X=np.asarray(xs); Y=np.asarray(ys); W=np.asarray(ws)
  return np.linalg.lstsq(X*W[:,None],Y*W,rcond=None)[0]
 b=regress([2,3]); aa=regress([2,3,4])
 bydate=defaultdict(lambda:[[],[]])
 for r in oos:
  m=means[r[0]]; xb=np.array([r[2],r[3]])-m[:2]
  base=m[3]+xb@b
  xa=np.array([r[2],r[3],r[4]])
  aug=m[3]+(xa-m[:3])@aa
  bydate[r[1]][0].append((r[5]-base)**2); bydate[r[1]][1].append((r[5]-aug)**2)
 dates=sorted(bydate); delta=np.array([np.mean(bydate[d][1])-np.mean(bydate[d][0]) for d in dates])
 base=np.mean([np.mean(bydate[d][0]) for d in dates]); aug=np.mean([np.mean(bydate[d][1]) for d in dates])
 rng=np.random.default_rng(SEED); boot=[]; n=len(delta); k=math.ceil(n/BLOCK)
 for _ in range(BOOT):
  idx=[]
  for _ in range(k):
   st=int(rng.integers(0,n)); idx.extend((st+np.arange(BLOCK))%n)
  boot.append(float(delta[np.array(idx[:n])].mean()))
 result={'training_rows':len(train),'training_symbols':len(ready),'oos_rows':len(oos),'oos_symbols':len(set(r[0] for r in oos)),'oos_dates':len(dates),'baseline_mse':float(base),'augmented_mse':float(aug),'delta':float(delta.mean()),'ci95':[float(np.quantile(boot,.025)),float(np.quantile(boot,.975))],'baseline_coefficients':b.tolist(),'augmented_coefficients':aa.tolist()}
 Path(a.out).write_text(json.dumps(result,indent=2)+'\n'); print(json.dumps(result,indent=2))
if __name__=='__main__': main()
