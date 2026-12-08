import os, json, hashlib, math
import numpy as np, pandas as pd
from statsmodels.regression.linear_model import OLS

ROOT=os.environ.get('MEXC_RECOVERY_DIR','data/mexc/recovery_artifact')
OUT=os.environ.get('MEXC_OUTPUT_DIR','research/experiments/20261209-50d-cross-sectional-momentum')
N=731; VAL_END=584; FEE_BPS=8.0; SLIPS=(0.0,2.5,5.0,10.0)
SEED=20261209
CAL=pd.date_range('2024-12-07',periods=N,freq='D',tz='UTC')

def sha(path):
 h=hashlib.sha256()
 with open(path,'rb') as f:
  for b in iter(lambda:f.read(1024*1024),b''): h.update(b)
 return h.hexdigest()

def load_panel():
 z=np.load(ROOT+'/verified_panel.npz',allow_pickle=False)
 symbols=z['symbols'].tolist(); opens=z['opens']; closes=z['closes']
 if len(symbols)!=256 or opens.shape!=(N,256) or closes.shape!=(N,256): raise ValueError('verified panel shape')
 funding=[]
 for s in symbols:
  f=pd.read_csv(ROOT+f'/funding/{s}.csv.gz')
  ts=pd.to_datetime(f.settle_time_ms,unit='ms',utc=True).astype('int64').to_numpy()
  rates=f.funding_rate.to_numpy(float)
  funding.append((ts,rates))
 return symbols,opens,closes,funding

def weights(close, symbols, t, mode):
 score=close[t,:]/close[t-50,:]-1.0
 if not np.isfinite(score).all(): raise ValueError('nonfinite momentum')
 order=sorted(range(len(symbols)),key=lambda i:(-score[i],symbols[i]))
 long_idx=order[:64]; short_idx=order[-64:]
 w=np.zeros(len(symbols),float)
 if mode in ('LS','LONG'):
  w[long_idx]=1/64
 if mode in ('LS','SHORT'):
  w[short_idx]=-1/64
 if mode=='COHORT':
  w[:]=1/len(symbols)
 return w,score

def funding_pnl(weights, opens, funding, entry, exit_):
 entry_ns=CAL[entry].value; exit_ns=CAL[exit_].value
 total=0.0; per_symbol=np.zeros(len(weights),float)
 for j,(ts,rr) in enumerate(funding):
  lo=np.searchsorted(ts,entry_ns,side='right'); hi=np.searchsorted(ts,exit_ns,side='left')
  if hi<=lo or weights[j]==0: continue
  for k in range(lo,hi):
   day=int((ts[k]-CAL[0].value)//86_400_000_000_000)
   if day<0 or day>=N: continue
   notional=opens[day,j]/opens[entry,j]
   per_symbol[j]+=-weights[j]*rr[k]*notional
  total+=per_symbol[j]
 return float(total),per_symbol

def one_interval(target, prev_w, prev_entry, entry, exit_, opens, funding, slip, use_funding=True):
 drift=np.zeros_like(target) if prev_entry is None else prev_w*(opens[entry]/opens[prev_entry])
 long_turnover=float(np.abs(np.maximum(target,0)-np.maximum(drift,0)).sum())
 short_turnover=float(np.abs(np.minimum(target,0)-np.minimum(drift,0)).sum())
 turnover=long_turnover+short_turnover
 price=opens[exit_]/opens[entry]-1.0
 p_long=float(np.dot(np.maximum(target,0),price)); p_short=float(np.dot(np.minimum(target,0),price))
 gross=p_long+p_short
 if use_funding:
  fund, fs=funding_pnl(target,opens,funding,entry,exit_)
  fund_long=float(fs[target>0].sum()); fund_short=float(fs[target<0].sum())
 else: fund=fund_long=fund_short=0.0
 fee_long=long_turnover*FEE_BPS/10000.0; fee_short=short_turnover*FEE_BPS/10000.0
 slip_long=long_turnover*slip/10000.0; slip_short=short_turnover*slip/10000.0
 fee=fee_long+fee_short; slippage=slip_long+slip_short
 net=gross+fund-fee-slippage
 return {'signal_index':entry-1,'signal_date':str(CAL[entry-1].date()),'entry_index':entry,'entry_date':str(CAL[entry].date()),'exit_index':exit_,'exit_date':str(CAL[exit_].date()),'price_long':p_long,'price_short':p_short,'price':gross,'funding_long':fund_long,'funding_short':fund_short,'funding':fund,'turnover':turnover,'long_turnover':long_turnover,'short_turnover':short_turnover,'fee_long':fee_long,'fee_short':fee_short,'fee':fee,'slippage_long':slip_long,'slippage_short':slip_short,'slippage':slippage,'net':net,'gross_exposure':float(np.abs(target).sum()),'net_exposure':float(target.sum()),'holdings':int(np.count_nonzero(target)),'max_abs_weight':float(np.abs(target).max()),'long_holdings':int((target>0).sum()),'short_holdings':int((target<0).sum())}

def run_series(name, indices, symbols, opens, closes, funding, slip, funded):
 records=[]; prev_w=None; prev_entry=None
 for t in indices:
  target,_=weights(closes,symbols,t,{'LS':'LS','LONG':'LONG','SHORT':'SHORT','COHORT':'COHORT','HODL':'COHORT'}[name])
  entry=t+1; exit_=t+2
  if exit_>=VAL_END: raise AssertionError('outcome boundary exceeded')
  rec=one_interval(target,prev_w,prev_entry,entry,exit_,opens,funding,slip,funded and name!='HODL')
  if name=='HODL':
   if not records: hodl_base=opens[entry].copy()
   hodl_pnl=float(np.mean((opens[exit_]-opens[entry])/hodl_base))
   rec['price_long']=hodl_pnl; rec['price_short']=0.; rec['price']=hodl_pnl
   rec['turnover']=0.; rec['fee']=rec['fee_long']=rec['fee_short']=0.; rec['slippage']=rec['slippage_long']=rec['slippage_short']=0.; rec['funding']=rec['funding_long']=rec['funding_short']=0.; rec['net']=hodl_pnl
  records.append(rec); prev_w=target.copy(); prev_entry=entry
 if records and name!='HODL':
  last=records[-1]; drift=prev_w*(opens[last['exit_index']]/opens[prev_entry])
  close_long=float(np.maximum(drift,0).sum()); close_short=float(-np.minimum(drift,0).sum()); close_turn=close_long+close_short
  fee_long=close_long*FEE_BPS/10000.; fee_short=close_short*FEE_BPS/10000.
  slip_long=close_long*slip/10000.; slip_short=close_short*slip/10000.
  fee=fee_long+fee_short; slipcost=slip_long+slip_short
  last['terminal_close_turnover']=close_turn; last['terminal_close_fee']=fee; last['terminal_close_slippage']=slipcost
  last['turnover']+=close_turn; last['long_turnover']+=close_long; last['short_turnover']+=close_short
  last['fee']+=fee; last['slippage']+=slipcost; last['fee_long']+=fee_long; last['fee_short']+=fee_short; last['slippage_long']+=slip_long; last['slippage_short']+=slip_short; last['net']-=fee+slipcost
 return records

def bootstrap_ci(x, reps=5000, block=7, seed=SEED):
 x=np.asarray(x,float); n=len(x); rng=np.random.default_rng(seed)
 blocks=int(math.ceil(n/block))
 starts=rng.integers(0,n,size=(reps,blocks))
 offsets=np.arange(block,dtype=int)
 ix=(starts[:,:,None]+offsets[None,None,:])%n
 ix=ix.reshape(reps,-1)[:,:n]
 out=x[ix].mean(axis=1)
 return [float(np.quantile(out,.025)),float(np.quantile(out,.975))]

def metrics(records):
 x=np.array([r['net'] for r in records],float); n=len(x)
 eq=np.r_[0,np.cumsum(x)]; peak=np.maximum.accumulate(eq); dd=eq-peak
 sd=float(x.std(ddof=1)) if n>1 else float('nan')
 hac_t=hac_se=hac_p=float('nan')
 if n>8:
  fit=OLS(x,np.ones((n,1))).fit(cov_type='HAC',cov_kwds={'maxlags':7})
  hac_t=float(fit.tvalues[0]); hac_se=float(fit.bse[0]); hac_p=float(fit.pvalues[0])
 return {'n':n,'additive_net_return':float(x.sum()),'mean_daily_net':float(x.mean()),'annualized_arithmetic_mean':float(x.mean()*365),'annualized_volatility':float(sd*np.sqrt(365)),'daily_sharpe':float(x.mean()/sd*np.sqrt(365)) if sd>0 else None,'additive_max_drawdown':float(dd.min()),'win_rate':float((x>0).mean()),'hac_lag7_t':hac_t,'hac_lag7_se':hac_se,'hac_lag7_p':hac_p,'circular_block_bootstrap_ci95_daily_mean':bootstrap_ci(x),'mean_turnover':float(np.mean([r['turnover'] for r in records])),'mean_gross_exposure':float(np.mean([r['gross_exposure'] for r in records])),'mean_net_exposure':float(np.mean([r['net_exposure'] for r in records])),'max_single_name_weight':float(max(r['max_abs_weight'] for r in records))}

def run_all():
 symbols,opens,closes,funding=load_panel()
 dev=list(range(50,436)); funded_dev=list(range(191,436)); val=list(range(438,582))
 all_results={}; daily=[]
 for segment,indices,usefund in [('development_price_cost_only',dev,False),('development_fully_funded',funded_dev,True),('validation_exploratory',val,True)]:
  all_results[segment]={}
  for name in ['LS','LONG','SHORT','COHORT','HODL']:
   all_results[segment][name]={}
   for slip in SLIPS:
    recs=run_series(name,indices,symbols,opens,closes,funding,slip,usefund)
    all_results[segment][name][str(slip)+'bp_slippage']=metrics(recs)
    if segment=='validation_exploratory' and slip==5.0:
     for r in recs: daily.append({'portfolio':name,'slippage_bps':slip,**r})
 v=all_results['validation_exploratory']['LS']['5.0bp_slippage']
 d=all_results['development_fully_funded']['LS']['5.0bp_slippage']
 b=all_results['validation_exploratory']['COHORT']['5.0bp_slippage']
 all_results['decision_inputs']={'validation_ls_5bp':v,'funded_development_ls_5bp':d,'validation_1x_cohort_5bp':b,'source_acceptance':'NOT_ESTABLISHED','historical_universe_acceptance':'NOT_ESTABLISHED','validation_status':'EXPLORATORY_NOT_PRISTINE_OOS'}
 main=[x for x in daily if x['portfolio']=='LS']
 attrib={k:float(sum(r[k] for r in main)) for k in ['price_long','price_short','funding_long','funding_short','fee_long','fee_short','slippage_long','slippage_short']}
 all_results['leg_attribution_validation_5bp']=attrib
 os.makedirs(OUT,exist_ok=True)
 with open(OUT+'/RESULTS.json','w') as f: json.dump(all_results,f,indent=2,sort_keys=True,allow_nan=False)
 pd.DataFrame([x for x in daily if x['portfolio']=='LS']).to_csv(OUT+'/VALIDATION_DAILY.csv',index=False,float_format='%.12g')
 manifest={'artifact_sha256':'901008ea4d4e35297e21903bb3d958c39d0269be9aa21f72300cba685d152ef6','coverage_sha256':'e797a7f7fc9771ead9ab5e5cb99683d51f6cfa4af153da2c25b6f3cffbe2664f','raw_contract_sha256':'53ad457038f46ef703fd1dbcb0f327ac342645cd59233d839ae688c29b257f51','catalogue_snapshot_sha256':'8b6aee4664dcf624119e179942233de3975dad40b55e62af5b0784a22c17ac50','symbol_count':256,'symbol_sha256':'79cf56bd20e48e99a48d34aa091769205cc78d4f531b975edb1740bf6c0ae9f0','candle_rows':347594,'funding_rows':679301,'raw_members_verified':512,'common_calendar':'2024-12-07..2026-12-07 UTC, 731 daily bars','common_funding_start':'2025-06-16T16:00:00Z','funding_availability':'SETTLEMENT EVENT TIME ONLY; PUBLICATION AVAILABILITY UNKNOWN','source_acceptance':'NOT_ESTABLISHED','historical_universe_acceptance':'NOT_ESTABLISHED','implementation_sha256':sha(__file__),'source_gate_sha256':sha(os.path.join(ROOT,'SOURCE_GATE.json'))}
 with open(OUT+'/SOURCE_MANIFEST.json','w') as f: json.dump(manifest,f,indent=2,sort_keys=True)
 return all_results
if __name__=='__main__':
 r=run_all(); print(json.dumps({k:r[k] for k in ['decision_inputs','leg_attribution_validation_5bp']},indent=2))
