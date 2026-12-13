#!/usr/bin/env python3
"""Independent pandas/statsmodels implementation of frozen index-origin test."""
import argparse,csv,gzip,hashlib,json,os,zipfile
import numpy as np,pandas as pd,statsmodels.formula.api as smf
p=argparse.ArgumentParser();p.add_argument('--data-dir',required=True);p.add_argument('--archive',required=True);a=p.parse_args()
expected='eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de'
assert hashlib.sha256(open(a.archive,'rb').read()).hexdigest()==expected
with zipfile.ZipFile(a.archive) as z:assert z.testzip() is None
root=a.data_dir;meta=json.load(open(root+'/manifest.json'));assert hashlib.sha256(open(root+'/coverage.csv','rb').read()).hexdigest()==meta['coverage_file']['sha256']
cov={r['symbol']:r for r in csv.DictReader(open(root+'/coverage.csv',newline=''))};cat=json.load(open(root+'/raw/contract_detail.json'))['data']
co=[r for r in cat if r['futureType']==1 and r['positionOpenType'] in (2,3) and r['state']==0 and r['apiAllowed'] is not False and r.get('symbol')]
assert len(co)==1167;start=1794009600;end=1796688000;rows=[]
for c in co:
 info=cov[c['symbol']];fpath=os.path.join(root,info['candle_file'])
 assert hashlib.sha256(open(fpath,'rb').read()).hexdigest()==info['candle_file_sha256']
 with gzip.open(fpath,'rt',newline='') as f: bars=[r for r in csv.DictReader(f) if start<=int(r['time'])<end]
 ts=[int(r['time']) for r in bars]
 if len(bars)!=31 or ts[0]!=start or ts[-1]!=end-86400 or any(y-x!=86400 for x,y in zip(ts,ts[1:])):continue
 close=np.array([float(r['close']) for r in bars])
 if not np.isfinite(close).all() or (close<=0).any():continue
 ret=np.log(close[1:]/close[:-1]); origins=c.get('indexOrigin') or []
 if origins:rows.append({'symbol':c['symbol'],'y':float(np.log(np.mean(ret**2))),'x':len(set(origins)),'type':str(c['typeLabel']),'quote':str(c['quoteCoin'])})
D=pd.DataFrame(rows);assert len(D)==1100;D['stratum']=D.type+'|'+D.quote
sz=D.groupby('stratum').size();nu=D.groupby('stratum').x.nunique();keep=[k for k in sz.index if sz[k]>=5 and nu[k]>1]
D=D[D.stratum.isin(keep)].reset_index(drop=True);assert len(D)==1087
fit=smf.ols('y ~ x + C(type) + C(quote)',data=D).fit(cov_type='HC3');base=smf.ols('y ~ C(type) + C(quote)',data=D).fit()
xr=smf.ols('x ~ C(type) + C(quote)',data=D).fit().resid.to_numpy();yr=base.resid.to_numpy();obs=float(xr@yr/(xr@xr))
rng=np.random.default_rng(20261213);groups=[g.index.to_numpy() for _,g in D.groupby('stratum')];vals=np.empty(5000)
for j in range(len(vals)):
 xp=xr.copy()
 for ix in groups:xp[ix]=rng.permutation(xp[ix])
 vals[j]=xp@yr/(xp@xp)
term='x';ci=fit.conf_int().loc[term]
out={'n':len(D),'coefficient':float(fit.params[term]),'hc3_se':float(fit.bse[term]),'ci95':[float(ci.iloc[0]),float(ci.iloc[1])],'p_two_sided':float(fit.pvalues[term]),'baseline_adjusted_r2':float(base.rsquared_adj),'augmented_adjusted_r2':float(fit.rsquared_adj),'permutation_p_two_sided':float((1+np.sum(np.abs(vals)>=abs(obs)))/(len(vals)+1)),'permutation_p_negative':float((1+np.sum(vals<=obs))/(len(vals)+1)),'max_leverage':float(fit.get_influence().hat_matrix_diag.max()),'verified_candle_hashes':1167,'archive_sha256':expected}
print(json.dumps(out,indent=2));json.dump(out,open('independent_reproduction.json','w'),indent=2,sort_keys=True)
