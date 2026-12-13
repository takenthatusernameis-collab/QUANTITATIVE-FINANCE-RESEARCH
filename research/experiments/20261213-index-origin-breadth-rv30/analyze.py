#!/usr/bin/env python3
"""Primary NumPy reproduction. Unpack the pinned MEXC artifact before running."""
import argparse,csv,gzip,hashlib,json,math,os,zipfile,collections
import numpy as np,pandas as pd
from scipy.stats import norm,spearmanr
p=argparse.ArgumentParser();p.add_argument('--data-dir',required=True);p.add_argument('--archive',required=True);p.add_argument('--output',default='results.json');a=p.parse_args()
root=a.data_dir; expected='eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de'
assert hashlib.sha256(open(a.archive,'rb').read()).hexdigest()==expected
with zipfile.ZipFile(a.archive) as z: assert z.testzip() is None
m=json.load(open(os.path.join(root,'manifest.json'))); cp=os.path.join(root,'coverage.csv')
assert hashlib.sha256(open(cp,'rb').read()).hexdigest()==m['coverage_file']['sha256']
coverage=pd.read_csv(cp).set_index('symbol'); catalogue=json.load(open(os.path.join(root,'raw/contract_detail.json')))['data']
co=[x for x in catalogue if x.get('futureType')==1 and x.get('positionOpenType') in (2,3) and x.get('state')==0 and x.get('apiAllowed') is not False and x.get('symbol')]
assert len(co)==1167 and len({x['symbol'] for x in co})==1167
start=1794009600; end=1796688000; data=[]; reasons=collections.Counter()
for c in co:
 row=coverage.loc[c['symbol']]; path=os.path.join(root,row['candle_file'])
 assert hashlib.sha256(open(path,'rb').read()).hexdigest()==row['candle_file_sha256']
 try:
  with gzip.open(path,'rt',newline='') as f: bars=[r for r in csv.DictReader(f) if start<=int(r['time'])<end]
  ts=[int(r['time']) for r in bars]
  if len(bars)!=31 or ts[0]!=start or ts[-1]!=end-86400 or any(y-x!=86400 for x,y in zip(ts,ts[1:])):
   reasons['WINDOW_COUNT_OR_GAP']+=1; continue
  close=np.array([float(r['close']) for r in bars])
  if not np.isfinite(close).all() or (close<=0).any(): reasons['INVALID_CLOSE']+=1; continue
  ret=np.diff(np.log(close)); rv=float(np.mean(ret**2)); origins=c.get('indexOrigin') or []
  if not origins: reasons['ORIGIN_MISSING']+=1; continue
  data.append((c['symbol'],math.log(rv),len(set(origins)),str(c['typeLabel']),str(c['quoteCoin'])))
 except Exception: reasons['PARSE_ERROR']+=1
D=pd.DataFrame(data,columns=['symbol','y','x','type','quote']); assert len(D)==1100
D['stratum']=D.type+'|'+D.quote
keep=[k for k,g in D.groupby('stratum') if len(g)>=5 and g.x.nunique()>1]
E=D[D.stratum.isin(keep)].reset_index(drop=True); assert len(E)==1087
C=pd.get_dummies(E[['type','quote']],drop_first=True,dtype=float);C.insert(0,'const',1.)
X0=C.to_numpy(float);x=E.x.to_numpy(float);y=E.y.to_numpy(float);X=np.column_stack([X0,x])
assert np.linalg.matrix_rank(X)==6
b=np.linalg.solve(X.T@X,X.T@y);e=y-X@b;n,k=X.shape;inv=np.linalg.inv(X.T@X);h=np.sum((X@inv)*X,axis=1)
V=inv@(X.T@((e/(1-h))[:,None]**2*X))@inv;se=np.sqrt(np.diag(V));coef=float(b[-1]);s=float(se[-1]);z=coef/s
pval=float(2*(1-norm.cdf(abs(z))));ci=[coef-1.959963984540054*s,coef+1.959963984540054*s]
b0=np.linalg.lstsq(X0,y,rcond=None)[0];e0=y-X0@b0;tss=np.sum((y-y.mean())**2)
adj0=1-(1-np.sum(e0**2)/tss)*(n-1)/(n-X0.shape[1]);adj=1-(1-np.sum(e**2)/tss)*(n-1)/(n-k)
rho,sp=spearmanr(x,np.exp(y));xr=x-X0@np.linalg.lstsq(X0,x,rcond=None)[0];yr=y-X0@np.linalg.lstsq(X0,y,rcond=None)[0];obs=float(xr@yr/(xr@xr))
rng=np.random.default_rng(20261213);groups=[g.index.to_numpy() for _,g in E.groupby('stratum')];v=np.empty(5000)
for j in range(len(v)):
 xp=xr.copy()
 for ix in groups:xp[ix]=rng.permutation(xp[ix])
 v[j]=xp@yr/(xp@xp)
out={'n':n,'cohort':len(co),'window_ready':len(D),'not_ready':len(co)-len(D),'estimable':n,'excluded_small_strata':len(D)-n,'coefficient':coef,'hc3_se':s,'ci95':ci,'p_two_sided':pval,'baseline_adjusted_r2':float(adj0),'augmented_adjusted_r2':float(adj),'spearman_rho':float(rho),'spearman_p':float(sp),'permutation_p_two_sided':float((1+np.sum(np.abs(v)>=abs(obs)))/(len(v)+1)),'permutation_p_negative':float((1+np.sum(v<=obs))/(len(v)+1)),'max_leverage':float(h.max()),'verified_candle_hashes':1167,'archive_sha256':expected,'not_ready_reasons':dict(reasons)}
json.dump(out,open(a.output,'w'),indent=2,sort_keys=True);print(json.dumps(out,indent=2))
