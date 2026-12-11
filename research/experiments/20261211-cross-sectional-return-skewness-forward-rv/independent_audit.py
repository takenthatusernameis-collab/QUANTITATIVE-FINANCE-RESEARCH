# Independent audit implementation is maintained separately from analyze.py.
# Requires the same exact archive path; standard-library CSV/gzip parsing and NumPy OLS.
import gzip,csv,json,zipfile,hashlib,math,argparse
from datetime import datetime,timezone
import numpy as np
ap=argparse.ArgumentParser(); ap.add_argument('--archive',required=True); a=ap.parse_args(); Z=a.archive
H='eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de'
assert hashlib.sha256(open(Z,'rb').read()).hexdigest()==H
with zipfile.ZipFile(Z) as z:
 assert z.testzip() is None
 raw=[json.loads(s) for s in gzip.decompress(z.read('catalogue_snapshot.jsonl.gz')).decode().splitlines()]
 cohort={r['symbol'] for r in raw if r.get('record_type')=='instrument' and r.get('future_type')==1 and r.get('raw_fields',{}).get('positionOpenType') in (2,3) and r.get('state')==0 and r.get('api_allowed') is not False and r.get('symbol')}
 assert len(cohort)==1167
 quarantine={}
 for name in z.namelist():
  if name.startswith('quarantine/') and name.endswith('.jsonl'):
   for s in z.read(name).decode().splitlines():
    q=json.loads(s); quarantine.setdefault(q['symbol'],set()).add(int(q['time']))
 cross={}
 for name in z.namelist():
  if not name.startswith('candles/') or not name.endswith('.csv.gz'): continue
  sym=name.split('/')[-1][:-7]
  if sym not in cohort: continue
  rows=list(csv.DictReader(gzip.decompress(z.read(name)).decode().splitlines()))
  rows=[r for r in rows if int(r['time']) not in quarantine.get(sym,set())]; rows.sort(key=lambda r:int(r['time']))
  t=[int(r['time']) for r in rows]; c=[float(r['close']) for r in rows]; ret=[float('nan')]*len(rows)
  for i in range(1,len(rows)):
   if t[i]-t[i-1]==86400 and c[i]>0 and c[i-1]>0: ret[i]=math.log(c[i]/c[i-1])
  for i in range(20,len(rows)-5):
   if t[i+5]-t[i]!=432000: continue
   w=ret[i-19:i+1]; f=ret[i+1:i+6]
   if not all(math.isfinite(x) for x in w+f): continue
   v20=sum(x*x for x in w); v5=sum(x*x for x in f); scale=math.sqrt(sum(x*x for x in w[:-1])/19)
   if v20<=0 or v5<=0 or scale<=0: continue
   cross.setdefault(t[i],[]).append((w[-1]/scale,v20,v5))
A=[]
for t,v in sorted(cross.items()):
 if len(v)<100: continue
 z=np.array([x[0] for x in v]); z=z-z.mean(); sd=np.sqrt(np.mean(z*z)); n=len(z)
 if sd==0 or n<=2: continue
 g=float(np.mean((z/sd)**3)); s=-math.sqrt(n*(n-1))/(n-2)*g
 v20=float(np.median([x[1] for x in v])); v5=float(np.median([x[2] for x in v]))
 if v20>0 and v5>0: A.append((t,s,v20,v5,n))
A=np.array(A,float); t=A[:,0].astype('int64')
tr=(t>=int(datetime(2021,2,1,tzinfo=timezone.utc).timestamp()))&(t<=int(datetime(2023,12,26,tzinfo=timezone.utc).timestamp()))
te=(t>=int(datetime(2024,1,1,tzinfo=timezone.utc).timestamp()))&(t<=int(datetime(2026,12,1,tzinfo=timezone.utc).timestamp()))
T=A[tr]; O=A[te]
ols=lambda X,y:np.linalg.solve(X.T@X,X.T@y)
X0=np.column_stack([np.ones(len(T)),np.log(T[:,2])]); X1=np.column_stack([X0,np.clip(T[:,1],-20,20)]); y=np.log(T[:,3])
b0=ols(X0,y); b1=ols(X1,y); s0=np.mean(np.exp(y-X0@b0)); s1=np.mean(np.exp(y-X1@b1))
Y=O[:,3]; P0=np.exp(np.clip(np.column_stack([np.ones(len(O)),np.log(O[:,2])])@b0,-60,40))*s0
P1=np.exp(np.clip(np.column_stack([np.ones(len(O)),np.log(O[:,2]),np.clip(O[:,1],-20,20)])@b1,-60,40))*s1
loss=lambda y,p:y/p-np.log(y/p)-1; D=loss(Y,P1)-loss(Y,P0)
rng=np.random.default_rng(20261211); n=len(D); boot=[]
for _ in range(5000):
 ix=[]
 while len(ix)<n:
  j=int(rng.integers(n)); ix.extend((j+np.arange(7))%n)
 boot.append(float(D[np.asarray(ix[:n])].mean()))
print(json.dumps({'symbols':len(cohort),'dates':len(A),'train':len(T),'oos':len(O),'train_beta':float(b1[-1]),'base_qlike':float(loss(Y,P0).mean()),'aug_qlike':float(loss(Y,P1).mean()),'delta':float(D.mean()),'ci':np.quantile(boot,[.025,.975]).tolist(),'median_n':float(np.median(A[:,4]))},indent=2))
