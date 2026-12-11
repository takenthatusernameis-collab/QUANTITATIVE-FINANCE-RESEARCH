import os,gzip,json,glob,hashlib,zipfile,math,argparse
import numpy as np,pandas as pd
from scipy.stats import skew
ap=argparse.ArgumentParser()
ap.add_argument('--archive',required=True); ap.add_argument('--data-dir',required=True); ap.add_argument('--output-dir',required=True)
args=ap.parse_args(); ZIP=args.archive; root=args.data_dir
EXPECTED='eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de'
assert hashlib.sha256(open(ZIP,'rb').read()).hexdigest()==EXPECTED
with zipfile.ZipFile(ZIP) as z: assert z.testzip() is None
records=[]
with gzip.open(root+'/catalogue_snapshot.jsonl.gz','rt') as f:
 for line in f:
  x=json.loads(line)
  if x.get('record_type')=='instrument':
   raw=x.get('raw_fields',{})
   if x.get('future_type')==1 and raw.get('positionOpenType') in (2,3) and x.get('state')==0 and x.get('api_allowed') is not False and x.get('symbol'): records.append(x['symbol'])
assert len(records)==1167 and len(set(records))==1167
quarantine={}
for p in glob.glob(root+'/quarantine/*.jsonl'):
 for line in open(p):
  q=json.loads(line); quarantine.setdefault(q['symbol'],set()).add(int(q['time']))
bydate={}; files=glob.glob(root+'/candles/*.csv.gz'); cohort=set(records)
for p in files:
 sym=os.path.basename(p)[:-7]
 if sym not in cohort: continue
 d=pd.read_csv(p,compression='gzip')
 if not {'time','close','amount'}.issubset(d.columns): continue
 d=d[~d.time.astype('int64').isin(quarantine.get(sym,set()))].sort_values('time')
 ts=d.time.to_numpy(dtype=np.int64); c=d.close.to_numpy(float)
 rr=np.full(len(c),np.nan); rr[1:]=np.log(c[1:]/c[:-1]); rr[1:][np.diff(ts)!=86400]=np.nan
 for i in range(20,len(c)-5):
  if ts[i+5]-ts[i]!=432000: continue
  w=rr[i-19:i+1]; fw=rr[i+1:i+6]
  if not np.isfinite(w).all() or not np.isfinite(fw).all(): continue
  rv20=float(np.sum(w*w)); rv5=float(np.sum(fw*fw))
  scale=math.sqrt(float(np.mean(w[:-1]**2))) if np.mean(w[:-1]**2)>0 else np.nan
  if rv20<=0 or rv5<=0 or not np.isfinite(scale) or scale<=0: continue
  bydate.setdefault(int(ts[i]),[]).append((rr[i]/scale,rv20,rv5))
rows=[]
for t,v in sorted(bydate.items()):
 if len(v)<100: continue
 a=np.asarray(v,float); s=-float(skew(a[:,0],bias=False,nan_policy='omit'))
 b=float(np.median(a[:,1])); y=float(np.median(a[:,2]))
 if np.isfinite(s) and b>0 and y>0: rows.append((pd.to_datetime(t,unit='s',utc=True),s,b,y,len(v)))
df=pd.DataFrame(rows,columns=['date','left_skew','rv20','rv5','n'])
train=df[(df.date>='2021-02-01')&(df.date<='2023-12-26')].copy()
oos=df[(df.date>='2024-01-01')&(df.date<='2026-12-01')].copy()
assert len(train)>=300 and len(oos)>=300
Xb=np.column_stack([np.ones(len(train)),np.log(train.rv20.to_numpy())])
Xa=np.column_stack([Xb,np.clip(train.left_skew.to_numpy(),-20,20)])
y=np.log(train.rv5.to_numpy()); bb=np.linalg.lstsq(Xb,y,rcond=None)[0]; ba=np.linalg.lstsq(Xa,y,rcond=None)[0]
sm_b=float(np.mean(np.exp(y-Xb@bb))); sm_a=float(np.mean(np.exp(y-Xa@ba)))
Xbo=np.column_stack([np.ones(len(oos)),np.log(oos.rv20.to_numpy())])
Xao=np.column_stack([Xbo,np.clip(oos.left_skew.to_numpy(),-20,20)])
pb=np.exp(np.clip(Xbo@bb,-60,40))*sm_b; pa=np.exp(np.clip(Xao@ba,-60,40))*sm_a; actual=oos.rv5.to_numpy()
qlike=lambda y,p:y/p-np.log(y/p)-1
lb=qlike(actual,pb); la=qlike(actual,pa); delta=la-lb
rng=np.random.default_rng(20261211); n=len(delta); vals=np.empty(5000)
for k in range(5000):
 ix=[]
 while len(ix)<n:
  s=int(rng.integers(0,n)); ix.extend((s+np.arange(7))%n)
 vals[k]=float(np.mean(delta[np.asarray(ix[:n])]))
ci=np.quantile(vals,[.025,.975]); coef=float(ba[-1])
res={'zip_sha256':EXPECTED,'catalogue_symbols':1180,'trend_quality_cohort':len(records),'dates_total':len(df),'training_dates':len(train),'oos_dates':len(oos),'min_cross_section':int(df.n.min()),'median_cross_section':float(df.n.median()),'max_cross_section':int(df.n.max()),'training_left_skew_coefficient':coef,'baseline_qlike':float(lb.mean()),'augmented_qlike':float(la.mean()),'delta_aug_minus_base':float(delta.mean()),'relative_change_pct':float(100*(la.mean()/lb.mean()-1)),'bootstrap_95_ci':[float(ci[0]),float(ci[1])],'bootstrap_draws':5000,'block_length_eligible_observations':7,'train_start':str(train.date.min()),'train_end':str(train.date.max()),'oos_start':str(oos.date.min()),'oos_end':str(oos.date.max()),'decision':'TEST_COMPLETED_ADVANCE' if coef>0 and delta.mean()<0 and ci[1]<0 else ('TEST_COMPLETED_REJECT' if coef<=0 or ci[0]>0 else 'TEST_COMPLETED_INCONCLUSIVE'),'limitation':'Exploratory current-catalogue survivor cohort; no historical-universe acceptance; forecast only; no trading alpha.'}
os.makedirs(args.output_dir,exist_ok=True)
open(args.output_dir+'/results.json','w').write(json.dumps(res,indent=2)+'\\n'); df.to_csv(args.output_dir+'/daily_series.csv',index=False)
print(json.dumps(res,indent=2))
