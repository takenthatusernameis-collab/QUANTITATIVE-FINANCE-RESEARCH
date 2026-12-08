import os, json, hashlib, zipfile
import numpy as np, pandas as pd
from pathlib import Path
ART=Path(os.environ.get('MEXC_ARTIFACT_ZIP','mexc-recovery-16097339015.zip')); ROOT=Path(os.environ.get('MEXC_RECOVERY_DIR','data/mexc/recovery_artifact')); OUT=Path(os.environ.get('MEXC_OUTPUT_DIR','research/experiments/20261209-salience-replication'))
EXPECTED_ART='901008ea4d4e35297e21903bb3d958c39d0269be9aa21f72300cba685d152ef6'
EXPECTED_COV='e797a7f7fc9771ead9ab5e5cb99683d51f6cfa4af153da2c25b6f3cffbe2664f'
EXPECTED_CANDLE='82e7b3f7599b90bcf178a72d66e098a03105c21ea1ffabfa5baff8adab0f9f24'
EXPECTED_FUND='f9c5319a769870b6f6efe150bf21a9d96f84733acd9c6ec682720b52bc6c62ed'
EXPECTED_SYMBOL='79cf56bd20e48e99a48d34aa091769205cc78d4f531b975edb1740bf6c0ae9f0'
N=731; START=pd.Timestamp('2024-12-07',tz='UTC'); CAL=pd.date_range(START,periods=N,freq='D'); DEV=438; VAL=584

def load():
 assert hashlib.sha256(ART.read_bytes()).hexdigest()==EXPECTED_ART
 ROOT.mkdir(parents=True,exist_ok=True)
 with zipfile.ZipFile(ART) as z:
  assert z.testzip() is None
  assert len(z.namelist())==len(set(z.namelist()))
  z.extractall(ROOT)
 covp=ROOT/'coverage.csv'; assert hashlib.sha256(covp.read_bytes()).hexdigest()==EXPECTED_COV
 cov=pd.read_csv(covp); rows=[]
 for r in cov.itertuples(index=False):
  s=r.symbol
  if not s.endswith('_USDT') or 'STOCK' in s: continue
  if r.candle_source_status not in ('COMPLETED','REUSED_VALIDATED') or int(r.candle_rows)<730 or int(r.candle_missing_internal_days)!=0 or r.candle_last_utc!='2026-12-07T00:00:00Z': continue
  if r.funding_source_status not in ('COMPLETED','REUSED_VALIDATED') or r.funding_count_reconciliation!='PASS' or int(r.funding_duplicate_rows)!=0 or int(r.funding_rows)!=int(r.funding_total_count_reported): continue
  if (pd.Timestamp(r.funding_last_settle_utc)-pd.Timestamp(r.funding_first_settle_utc)).total_seconds()<31536000 or pd.Timestamp(r.funding_last_settle_utc)<pd.Timestamp('2026-12-06T00:00:00Z'): continue
  rows.append(s)
 syms=sorted(rows); assert len(syms)==256
 assert hashlib.sha256(('\n'.join(syms)+'\n').encode()).hexdigest()==EXPECTED_SYMBOL
 opens=np.empty((N,256)); closes=np.empty_like(opens); fund_events=[]; raw=0; cr=fr=0
 epochs=(CAL.view('int64')//10**9).astype('int64')
 for j,s in enumerate(syms):
  r=cov.loc[cov.symbol.eq(s)].iloc[0]
  cp=ROOT/r.candle_file; fp=ROOT/r.funding_file
  assert hashlib.sha256(cp.read_bytes()).hexdigest()==r.candle_file_sha256
  assert hashlib.sha256(fp.read_bytes()).hexdigest()==r.funding_file_sha256
  raw+=2
  c=pd.read_csv(cp).set_index('time').reindex(epochs); assert len(c)==N and c.open.notna().all() and c.close.notna().all()
  opens[:,j]=c.open.to_numpy(float); closes[:,j]=c.close.to_numpy(float); cr+=len(pd.read_csv(cp))
  f=pd.read_csv(fp); fr+=len(f); assert f.settle_time_ms.is_monotonic_increasing and f.settle_time_ms.is_unique and np.isfinite(f.funding_rate).all()
  ts=f.settle_time_ms.to_numpy('int64'); rates=f.funding_rate.to_numpy(float); lo=int(CAL[0].value//10**6); hi=int((CAL[-1]+pd.Timedelta(days=1)).value//10**6); mask=(ts>=lo)&(ts<hi); fund_events.append((ts[mask],rates[mask]))
 assert cr==347594 and fr==679301 and raw==512 and np.isfinite(opens).all() and np.isfinite(closes).all() and (opens>0).all() and (closes>0).all()
 return syms,opens,closes,fund_events,{'symbols':len(syms),'symbol_sha256':EXPECTED_SYMBOL,'candle_rows':cr,'funding_rows':fr,'raw_member_files_verified':raw,'calendar_bars':N,'calendar_start':str(CAL[0]),'calendar_end':str(CAL[-1])}

def signal(closes,t):
 r=closes[t-29:t+1]/closes[t-30:t]-1
 ref=r.mean(axis=1,keepdims=True)
 sal=np.abs(r-ref)/(np.abs(r)+np.abs(ref)+0.1)
 order=np.argsort(-sal,axis=0,kind='stable')
 ranks=np.empty_like(order); ranks[order,np.arange(256)[None,:]]=np.arange(1,31)[:,None]
 weights=(0.7**ranks); weights=weights/weights.mean(axis=0,keepdims=True)
 st=(weights*r).mean(axis=0)-r.mean(axis=0)
 assert np.isfinite(st).all()
 return st

def funding_pnl(w,opens,fund_events,en,ex):
 lo=int(CAL[en].value//10**6); hi=int(CAL[ex].value//10**6); total=0.0
 for j,(ts,rates) in enumerate(fund_events):
  m=(ts>lo)&(ts<hi)
  if np.any(m):
   days=((ts[m]//86400000)-(lo//86400000)).astype(int)+en
   notionals=opens[days,j]/opens[en,j]
   total+=float(np.sum(-w[j]*rates[m]*notionals))
 return total

def metrics(recs):
 x=np.array([r['net'] for r in recs]); n=len(x); eq=np.r_[0,np.cumsum(x)]; dd=eq-np.maximum.accumulate(eq)
 sd=x.std(ddof=1); annvol=sd*np.sqrt(365/7); sharpe=x.mean()/sd*np.sqrt(365/7) if sd else np.nan
 import statsmodels.api as sm
 fit=sm.OLS(x,np.ones((n,1))).fit(cov_type='HAC',cov_kwds={'maxlags':2})
 rng=np.random.default_rng(20261209); starts=rng.integers(0,n,size=(5000,(n+1)//2)); idx=np.empty((5000,((n+1)//2)*2),dtype=int); idx[:,0::2]=starts; idx[:,1::2]=(starts+1)%n; boots=x[idx[:,:n]].mean(axis=1)
 return {'n':n,'net_cumulative':float(x.sum()),'annualized_arithmetic_mean':float(x.mean()*365/7),'annualized_volatility':float(annvol),'sharpe_weekly':float(sharpe),'max_drawdown_additive':float(dd.min()),'weekly_win_rate':float((x>0).mean()),'mean_weekly_net':float(x.mean()),'hac_lag2_p_two_sided':float(fit.pvalues[0]),'hac_mean_ci95_weekly':fit.conf_int()[0].tolist(),'bootstrap_block2_5000_seed20261209_ci95_weekly_mean':np.quantile(boots,[.025,.975]).tolist(),'gross_exposure_mean':float(np.mean([r['gross_exposure'] for r in recs])),'net_exposure_mean':float(np.mean([r['net_exposure'] for r in recs])),'turnover_total_incl_close':float(sum(r['turnover']+r.get('close_turnover',0) for r in recs)),'fees_total':float(sum(r['fee']+r.get('close_fee',0) for r in recs)),'slippage_total':float(sum(r['slippage']+r.get('close_slippage',0) for r in recs))}

def weights_from_signal(st, symbols, kind):
 rank=sorted(range(len(symbols)),key=lambda j:(st[j],symbols[j]))
 w=np.zeros(len(symbols))
 if kind in ('LS','LONG'): w[rank[:64]]=1/64
 if kind in ('LS','SHORT'): w[rank[-64:]]=-1/64
 if kind=='EQ': w[:]=1/len(symbols)
 return w

def run_portfolio(kind,idx,syms,o,c,f_events,slip):
 prev=np.zeros(256); prev_open=None; rec=[]
 for t in idx:
  st=signal(c,t); w=weights_from_signal(st,syms,kind)
  en,ex=t+1,t+8
  assert ex < (DEV if idx[-1]<DEV else VAL)
  drift=np.zeros(256) if prev_open is None else prev*(o[en]/o[prev_open])
  turn=float(np.abs(w-drift).sum()); turn_l=float(np.abs(np.maximum(w,0)-np.maximum(drift,0)).sum()); turn_s=float(np.abs(np.minimum(w,0)-np.minimum(drift,0)).sum()); fee=turn*.0008; sl=turn*slip/10000
  ret=o[ex]/o[en]-1; gross=float(w@ret); fl=float(np.maximum(w,0)@ret); fs=float(np.minimum(w,0)@ret)
  ftotal=funding_pnl(w,o,f_events,en,ex); fL=funding_pnl(np.maximum(w,0),o,f_events,en,ex); fS=funding_pnl(np.minimum(w,0),o,f_events,en,ex)
  rec.append({'signal_index':t,'signal_date':str(CAL[t].date()),'entry_date':str(CAL[en].date()),'exit_date':str(CAL[ex].date()),'gross_price':gross,'long_price':fl,'short_price':fs,'funding':ftotal,'funding_long':fL,'funding_short':fS,'turnover':turn,'turnover_long':turn_l,'turnover_short':turn_s,'fee':fee,'fee_long':turn_l*.0008,'fee_short':turn_s*.0008,'slippage':sl,'slippage_long':turn_l*slip/10000,'slippage_short':turn_s*slip/10000,'net':gross+ftotal-fee-sl,'gross_exposure':float(abs(w).sum()),'net_exposure':float(w.sum()),'max_abs_weight':float(abs(w).max()),'long_count':int((w>0).sum()),'short_count':int((w<0).sum())})
  prev=w; prev_open=en
 drift=prev*(o[idx[-1]+8]/o[prev_open]); ct=float(abs(drift).sum()); ctl=float(abs(np.maximum(drift,0)).sum()); cts=float(abs(np.minimum(drift,0)).sum()); rec[-1]['close_turnover']=ct; rec[-1]['close_turnover_long']=ctl; rec[-1]['close_turnover_short']=cts; rec[-1]['close_fee']=ct*.0008; rec[-1]['close_fee_long']=ctl*.0008; rec[-1]['close_fee_short']=cts*.0008; rec[-1]['close_slippage']=ct*slip/10000; rec[-1]['close_slippage_long']=ctl*slip/10000; rec[-1]['close_slippage_short']=cts*slip/10000; rec[-1]['net']-=rec[-1]['close_fee']+rec[-1]['close_slippage']
 return rec

def main():
 syms,o,c,f_events,counts=load()
 dev=[t for t in range(30,DEV) if t+8<DEV and (t-30)%7==0]
 dev_funded=[t for t in dev if t>=191]
 val=[t for t in range(30,VAL) if t>=DEV and t+8<VAL and (t-30)%7==0]
 assert dev[0]==30 and val[0]==443 and len(val)==19,(dev,val)
 out={}; weekly=[]; hodl={}
 for split,idx in [('development',dev),('development_fully_funded',dev_funded),('validation_exploratory',val)]:
  for kind in ['LS','LONG','SHORT','EQ']:
   for slip in [0,2.5,5,10]:
    rec=run_portfolio(kind,idx,syms,o,c,f_events,slip); out[f'{kind}_{split}_{slip:g}bps']=metrics(rec)
    if slip==5:
     for r in rec: weekly.append({'portfolio':kind,'split':split,**r})
 for split,idx in [('development',dev),('development_fully_funded',dev_funded),('validation_exploratory',val)]:
  first=idx[0]+1; last=idx[-1]+8; w=np.ones(256)/256
  gross=float(np.dot(w,o[last]/o[first]-1)); terminal=float(np.dot(w,o[last]/o[first])); turn=1.0+terminal
  for slip in [0,2.5,5,10]:
   hodl[f'{split}_{slip:g}bps']={'period_days':int(last-first),'gross_price_return':gross,'net_return':gross-turn*(8+slip)/10000,'initial_turnover':1.0,'terminal_turnover':terminal,'total_turnover':turn,'fees':turn*8/10000,'slippage':turn*slip/10000,'funding':0.0,'weighting':'buy-and-hold equal initial dollar allocation; price-only; no rebalancing'}
 payload={'task_id':'MEXC-SALIENCE-REPLICATION-2026-12-09','input':{'artifact_id':16097339015,'artifact_sha256':EXPECTED_ART,'coverage_sha256':EXPECTED_COV,'candle_panel_expected_sha256':EXPECTED_CANDLE,'funding_panel_expected_sha256':EXPECTED_FUND,'compact_panel_hashes_recomputed':False,'source_acceptance':'NOT_ESTABLISHED','historical_universe_acceptance':'NOT_ESTABLISHED',**counts},'method':{'lookback_days':30,'theta':0.1,'delta':0.7,'reference':'equal-weight mean daily return across pinned 256 cohort','direction':'long low ST / short high ST','quartile':64,'gross':2,'signal':'close t; next open t+1; exit open t+8','fee_bps_per_side':8,'slippage_bps_per_side':[0,2.5,5,10],'funding':'settlement cashflows, daily-open notional proxy; settlement not publication time','development_bars':438,'validation_bars':146,'final_147_bars_not_read':True,'development_signal_count':len(dev),'development_fully_funded_signal_count':len(dev_funded),'development_funding_incomplete_signal_count':len(dev)-len(dev_funded),'common_funding_start_utc':'2025-06-16T16:00:00Z','validation_signal_count':len(val),'bootstrap':{'type':'circular block','block_length':2,'replicates':5000,'seed':20261209},'hac_lag':2},'results':out,'passive_equal_weight_hodl_price_only':hodl,'code_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'tests_sha256':hashlib.sha256((Path(__file__).resolve().parents[1]/'tests'/'test_mexc_salience_replication.py').read_bytes()).hexdigest(),'limitations':['current-catalogue survivor cohort, not historical universe','validation segment previously exposed by earlier research; exploratory only','development funding history is incomplete for the first 23 of 58 weekly intervals; full-development net is not fully costed; a 35-interval fully-funded development subset is reported separately','funding publication availability unknown','daily-open notional funding proxy','8bp fee and slippage assumptions not actual historical fills','no order-book depth/spread/market impact or borrow/short-availability data','compact panel hashes referenced from source manifest; artifact and every raw member hash independently verified']}
 OUT.mkdir(parents=True,exist_ok=True)
 weekly_df=pd.DataFrame(weekly); validation_df=weekly_df[weekly_df.split.eq('validation_exploratory')]
 validation_df.to_csv(OUT/'VALIDATION.csv',index=False,float_format='%.10f')
 payload['validation_output_sha256']=hashlib.sha256((OUT/'VALIDATION.csv').read_bytes()).hexdigest()
 json.dump(payload,open(OUT/'RESULTS.json','w'),indent=2,allow_nan=False)
 print(json.dumps({'counts':counts,'dev':len(dev),'val':len(val),'summary':{k:v for k,v in out.items() if k.endswith('5bps')}},indent=2))
if __name__=='__main__': main()
