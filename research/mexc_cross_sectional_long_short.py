import os, json, hashlib
import numpy as np, pandas as pd

ROOT=os.environ.get('MEXC_RECOVERY_DIR','data/mexc/recovery_artifact')
OUT=os.environ.get('MEXC_OUTPUT_DIR','research/experiments/20261208-cross-sectional-long-short')
ARTIFACT_PATH=os.environ.get('MEXC_ARTIFACT_ZIP','mexc-recovery-16097339015.zip')
EXPECTED_ARTIFACT_SHA256='901008ea4d4e35297e21903bb3d958c39d0269be9aa21f72300cba685d152ef6'
EXPECTED_SYMBOL_SHA256='79cf56bd20e48e99a48d34aa091769205cc78d4f531b975edb1740bf6c0ae9f0'
EXPECTED_COVERAGE_SHA256='e797a7f7fc9771ead9ab5e5cb99683d51f6cfa4af153da2c25b6f3cffbe2664f'
START='2024-12-07T00:00:00Z'
N=731
CAL=pd.date_range(START, periods=N, freq='D')
DEV_END=438
VAL_END=584
FEE_BPS=8.0
SLIPS=[0.0,2.5,5.0,10.0]


def load_panel():
    coverage_path=ROOT+'/coverage.csv'
    assert hashlib.sha256(open(coverage_path,'rb').read()).hexdigest()==EXPECTED_COVERAGE_SHA256
    cov=pd.read_csv(coverage_path)
    rows=[]
    for r in cov.itertuples(index=False):
        s=r.symbol
        if not s.endswith('_USDT') or 'STOCK' in s: continue
        if r.candle_source_status not in ('COMPLETED','REUSED_VALIDATED'): continue
        if int(r.candle_rows)<730 or int(r.candle_missing_internal_days)!=0: continue
        if r.candle_last_utc!='2026-12-07T00:00:00Z': continue
        if r.funding_source_status not in ('COMPLETED','REUSED_VALIDATED'): continue
        if r.funding_count_reconciliation!='PASS' or int(r.funding_duplicate_rows)!=0: continue
        if int(r.funding_rows)!=int(r.funding_total_count_reported): continue
        first=pd.Timestamp(r.funding_first_settle_utc); last=pd.Timestamp(r.funding_last_settle_utc)
        if (last-first).total_seconds()<31536000 or last<pd.Timestamp('2026-12-06T00:00:00Z'): continue
        rows.append(s)
    symbols=sorted(rows)
    assert len(symbols)==256 and len(set(symbols))==256
    symbol_hash=hashlib.sha256(('\n'.join(symbols)+'\n').encode()).hexdigest()
    assert symbol_hash==EXPECTED_SYMBOL_SHA256, symbol_hash
    opens=np.empty((N,len(symbols))); closes=np.empty_like(opens)
    funding_rates=np.zeros((N,len(symbols)),dtype=float)
    candle_rows_total=0; funding_rows_total=0; raw_files_verified=0
    epoch=(CAL.view('int64')//10**9).astype('int64')
    for j,s in enumerate(symbols):
        cr=cov.loc[cov.symbol.eq(s)].iloc[0]
        candle_path=f'{ROOT}/candles/{s}.csv.gz'
        assert hashlib.sha256(open(candle_path,'rb').read()).hexdigest()==cr.candle_file_sha256, s+' candle hash mismatch'
        c=pd.read_csv(candle_path)
        candle_rows_total+=len(c); raw_files_verified+=1
        c=c.set_index('time').reindex(epoch)
        assert len(c)==N and c.open.notna().all() and c.close.notna().all(),s
        opens[:,j]=c.open.to_numpy(float); closes[:,j]=c.close.to_numpy(float)
        funding_path=f'{ROOT}/funding/{s}.csv.gz'
        assert hashlib.sha256(open(funding_path,'rb').read()).hexdigest()==cr.funding_file_sha256, s+' funding hash mismatch'
        f=pd.read_csv(funding_path)
        funding_rows_total+=len(f); raw_files_verified+=1
        assert f.settle_time_ms.is_monotonic_increasing and f.settle_time_ms.is_unique, s+' funding timestamp defect'
        assert np.isfinite(f.funding_rate.to_numpy(float)).all(), s+' nonfinite funding'
        f['ts']=pd.to_datetime(f.settle_time_ms,unit='ms',utc=True)
        f=f[(f.ts>=CAL[0])&(f.ts<CAL[-1]+pd.Timedelta(days=1))]
        if len(f):
            day=((f.ts.dt.floor('D').astype('int64')-CAL[0].value)//86400000000000).astype(int)
            valid=(day>=0)&(day<N)
            np.add.at(funding_rates[:,j],day[valid],f.funding_rate.to_numpy(float)[valid])
    assert np.isfinite(opens).all() and np.isfinite(closes).all() and (opens>0).all() and (closes>0).all()
    assert candle_rows_total==347594 and funding_rows_total==679301 and raw_files_verified==512
    return symbols,opens,closes,funding_rates,{'candle_rows':candle_rows_total,'funding_rows':funding_rows_total,'raw_files_verified':raw_files_verified}


def momentum_weights(close, symbols, t, mode="LS"):
    score=np.log(close[t-21]/close[t-147])
    assert np.isfinite(score).all()
    order=sorted(range(len(symbols)), key=lambda i:(-score[i],symbols[i]))
    q=51
    w=np.zeros(len(symbols))
    if mode in ("LS","LONG"): w[order[:q]]=1/q
    if mode in ("LS","SHORT"): w[order[-q:]]=-1/q
    return w,score


def bab_weights(logret, symbols, t):
    x=logret[t-126:t,:]
    simple=np.expm1(x)
    total=simple.sum(axis=1,keepdims=True)
    proxy=(total-simple)/(len(symbols)-1)
    xm=x-x.mean(axis=0,keepdims=True); bm=proxy-proxy.mean(axis=0,keepdims=True)
    var=np.mean(bm*bm,axis=0)
    if np.any(~np.isfinite(var)) or np.any(var<=0): return None,None
    betas=np.mean(xm*bm,axis=0)/var
    if not np.isfinite(betas).all(): return None,None
    order=sorted(range(len(symbols)),key=lambda i:(betas[i],symbols[i]))
    q=51; low=order[:q]; high=order[-q:]
    bl=float(betas[low].mean()); bh=float(betas[high].mean())
    if bl<=0 or bh<=0 or not np.isfinite([bl,bh]).all(): return None,betas
    gl=1/bl; gh=1/bh
    scale=min(1.0,2.0/(gl+gh))
    w=np.zeros(len(symbols)); w[low]=scale*gl/q; w[high]=-scale*gh/q
    return w,betas


def funding_pnl(weights, opens, funding_rates, start_idx, end_idx):
    rates=funding_rates[start_idx:end_idx,:]
    notionals=opens[start_idx:end_idx,:]/opens[start_idx,:]
    return float(np.sum(-weights[None,:]*rates*notionals))


def run_strategy(name, signal_indices, symbols, opens, closes, funding_rates, slip_bps):
    logret=np.diff(np.log(closes),axis=0)
    records=[]; prev_w=np.zeros(len(symbols)); prev_open=None
    for t in signal_indices:
        entry=t+1; exit_=t+8
        assert exit_ < VAL_END, 'strategy outcome window accessed beyond frozen validation boundary'
        if name in ('MOM','MOM_LONG','MOM_SHORT'):
            mode={'MOM':'LS','MOM_LONG':'LONG','MOM_SHORT':'SHORT'}[name]
            target,_=momentum_weights(closes,symbols,t,mode)
            _,betas=bab_weights(logret,symbols,t)
        else:
            target,betas=bab_weights(logret,symbols,t)
            if target is None:
                records.append({'signal_index':t,'available':False,'pnl_gross':0.,'funding':0.,'turnover':0.,'fee':0.,'slippage':0.,'net':0.,'weights':None,'beta':None})
                continue
        drift=np.zeros(len(symbols)) if prev_open is None else prev_w*(opens[entry]/opens[prev_open])
        turnover=float(np.abs(target-drift).sum())
        fee=turnover*FEE_BPS/10000
        slip=turnover*slip_bps/10000
        price_ret=opens[exit_]/opens[entry]-1
        gross=float(np.dot(target,price_ret))
        fund=funding_pnl(target,opens,funding_rates,entry,exit_)
        price_long=float(np.dot(np.maximum(target,0),price_ret)); price_short=float(np.dot(np.minimum(target,0),price_ret))
        fund_long=funding_pnl(np.maximum(target,0),opens,funding_rates,entry,exit_)
        fund_short=funding_pnl(np.minimum(target,0),opens,funding_rates,entry,exit_)
        records.append({'signal_index':t,'available':True,'pnl_gross':gross,'price_long':price_long,'price_short':price_short,'funding':fund,'funding_long':fund_long,'funding_short':fund_short,'turnover':turnover,'fee':fee,'slippage':slip,'net':gross+fund-fee-slip,'weights':target.copy(),'beta':betas if name=='BAB' else None,'entry':entry,'exit':exit_,'gross_exposure':float(np.abs(target).sum()),'net_exposure':float(target.sum()),'max_abs_weight':float(np.abs(target).max()),'cohort_proxy_beta':float(np.dot(target,betas)) if betas is not None else None,'beta_long_mean':float(betas[target>0].mean()) if betas is not None and np.any(target>0) else None,'beta_short_mean':float(betas[target<0].mean()) if betas is not None and np.any(target<0) else None,'theoretical_uncapped_gross':float(1/betas[target>0].mean()+1/betas[target<0].mean()) if name=='BAB' and betas is not None else None})
        prev_w=target.copy(); prev_open=entry
    available=[r for r in records if r['available']]
    if available:
        last=available[-1]; end=last['exit']; drift=prev_w*(opens[end]/opens[prev_open]); close_turn=float(np.abs(drift).sum())
        last['close_turnover']=close_turn; last['close_fee']=close_turn*FEE_BPS/10000; last['close_slippage']=close_turn*slip_bps/10000
        last['net']-=last['close_fee']+last['close_slippage']
    return records


def metrics(recs):
    r=np.array([x['net'] for x in recs if x['available']],float)
    gross=np.array([x['pnl_gross']+x['funding'] for x in recs if x['available']],float)
    if len(r)==0: return {'n':0}
    eq=np.r_[0,np.cumsum(r)]
    dd=eq-np.maximum.accumulate(eq)
    vol=r.std(ddof=1)*np.sqrt(365/7) if len(r)>1 else np.nan
    sharpe=(r.mean()/r.std(ddof=1)*np.sqrt(365/7)) if len(r)>1 and r.std(ddof=1)>0 else np.nan
    if len(r)>4:
        import statsmodels.api as sm
        res=sm.OLS(r,np.ones((len(r),1))).fit(cov_type='HAC',cov_kwds={'maxlags':2})
        p=float(res.pvalues[0]); ci=[float(v) for v in res.conf_int()[0]]
        rng=np.random.default_rng(20261208); boot=[]; block=2; reps=5000
        for _ in range(reps):
            sample=[]
            while len(sample)<len(r):
                start=int(rng.integers(0,len(r)))
                sample.extend(r[(start+np.arange(block))%len(r)].tolist())
            boot.append(float(np.mean(sample[:len(r)])))
        boot_ci=[float(v) for v in np.quantile(boot,[0.025,0.975])]
    else: p=np.nan; ci=[np.nan,np.nan]; boot_ci=[np.nan,np.nan]; block=2; reps=5000
    total_fees=float(sum(x.get('fee',0.0)+x.get('close_fee',0.0) for x in recs if x['available']))
    total_slippage=float(sum(x.get('slippage',0.0)+x.get('close_slippage',0.0) for x in recs if x['available']))
    total_turnover=float(sum(x.get('turnover',0.0)+x.get('close_turnover',0.0) for x in recs if x['available']))
    def safe_mean(key):
        a=np.array([x.get(key,np.nan) for x in recs if x['available']],float); a=a[np.isfinite(a)]
        return float(a.mean()) if len(a) else None
    return {'n':int(len(r)),'cumulative_net_additive':float(r.sum()),'annualized_mean_net':float(r.mean()*365/7),'annualized_volatility':float(vol),'sharpe_weekly':float(sharpe),'max_drawdown_additive':float(dd.min()),'weekly_win_rate':float((r>0).mean()),'mean_weekly_net':float(r.mean()),'hac_lag2_p_two_sided':p,'hac_mean_ci95_weekly':ci,'circular_block_bootstrap_block_length':block,'circular_block_bootstrap_reps':reps,'circular_block_bootstrap_seed':20261208,'circular_block_bootstrap_ci95_weekly_mean':boot_ci,'cumulative_gross_plus_funding_additive':float(gross.sum()),'mean_turnover_per_rebalance':float(np.mean([x['turnover'] for x in recs if x['available']])),'total_turnover_including_terminal_close':total_turnover,'total_fees':total_fees,'total_slippage':total_slippage,'mean_gross_exposure':safe_mean('gross_exposure'),'mean_net_exposure':safe_mean('net_exposure'),'mean_max_abs_weight':safe_mean('max_abs_weight'),'mean_cohort_proxy_beta':safe_mean('cohort_proxy_beta'),'mean_beta_long':safe_mean('beta_long_mean'),'mean_beta_short':safe_mean('beta_short_mean'),'mean_theoretical_uncapped_gross':safe_mean('theoretical_uncapped_gross')}


def main():
    artifact_hash=hashlib.sha256(open(ARTIFACT_PATH,'rb').read()).hexdigest()
    assert artifact_hash==EXPECTED_ARTIFACT_SHA256, artifact_hash
    symbols,opens,closes,funding_rates,data_counts=load_panel()
    dev=[t for t in range(147,DEV_END) if t+8<DEV_END and (t-147)%7==0]
    val=[t for t in range(147,VAL_END) if t>=DEV_END and t+8<VAL_END and (t-147)%7==0]
    assert dev and val and val[0]==441 and len(val)==20
    results={}; weekly=[]
    for strategy in ['MOM','MOM_LONG','MOM_SHORT','BAB']:
        for split,idx in [('development',dev),('validation_exploratory',val)]:
            for slip in SLIPS:
                recs=run_strategy(strategy,idx,symbols,opens,closes,funding_rates,slip)
                results[f'{strategy}_{split}_slip_{slip:g}bps']=metrics(recs)
                if slip==5.0:
                    for r in recs:
                        if r['available']:
                            weekly.append({'strategy':strategy,'split':split,'signal_date':str(CAL[r['signal_index']].date()),'entry_date':str(CAL[r['entry']].date()),'exit_date':str(CAL[r['exit']].date()),'gross_price_pnl':r['pnl_gross'],'long_price_contribution':r.get('price_long',0.0),'short_price_contribution':r.get('price_short',0.0),'funding_pnl':r['funding'],'long_funding':r.get('funding_long',0.0),'short_funding':r.get('funding_short',0.0),'turnover':r['turnover'],'fees':r['fee']+r.get('close_fee',0),'slippage':r['slippage']+r.get('close_slippage',0),'terminal_close_turnover':r.get('close_turnover',0.0),'gross_exposure':r.get('gross_exposure',np.nan),'net_exposure':r.get('net_exposure',np.nan),'max_abs_weight':r.get('max_abs_weight',np.nan),'cohort_proxy_beta':r.get('cohort_proxy_beta',np.nan),'beta_long_mean':r.get('beta_long_mean',np.nan),'beta_short_mean':r.get('beta_short_mean',np.nan),'theoretical_uncapped_gross':r.get('theoretical_uncapped_gross',np.nan),'net_pnl':r['net']})
    for split,idx in [('development',dev),('validation_exploratory',val)]:
        for slip in SLIPS:
            recs=[]; prev_w=np.zeros(len(symbols)); prev_open=None; target=np.ones(len(symbols))/len(symbols)
            for t in idx:
                en=t+1; ex=t+8
                drift=np.zeros(len(symbols)) if prev_open is None else prev_w*(opens[en]/opens[prev_open])
                turnover=float(np.abs(target-drift).sum()); fee=turnover*FEE_BPS/10000; sl=turnover*slip/10000
                gross=float(np.dot(target,opens[ex]/opens[en]-1)); fund=funding_pnl(target,opens,funding_rates,en,ex)
                recs.append({'signal_index':t,'available':True,'pnl_gross':gross,'funding':fund,'turnover':turnover,'fee':fee,'slippage':sl,'net':gross+fund-fee-sl,'gross_exposure':1.0,'net_exposure':1.0,'max_abs_weight':1/len(symbols)})
                prev_w=target.copy(); prev_open=en
            end=idx[-1]+8; drift=prev_w*(opens[end]/opens[prev_open]); ct=float(np.abs(drift).sum())
            recs[-1]['close_turnover']=ct; recs[-1]['close_fee']=ct*FEE_BPS/10000; recs[-1]['close_slippage']=ct*slip/10000
            recs[-1]['net']-=recs[-1]['close_fee']+recs[-1]['close_slippage']
            results[f'COHORT_EQ_REBALANCED_{split}_slip_{slip:g}bps']=metrics(recs)
            if slip==5.0:
                for rr in recs:
                    weekly.append({'strategy':'COHORT_EQ_REBALANCED','split':split,'signal_date':str(CAL[rr['signal_index']].date()),'entry_date':str(CAL[rr['signal_index']+1].date()),'exit_date':str(CAL[rr['signal_index']+8].date()),'gross_price_pnl':rr['pnl_gross'],'funding_pnl':rr['funding'],'turnover':rr['turnover'],'fees':rr['fee']+rr.get('close_fee',0.0),'slippage':rr['slippage']+rr.get('close_slippage',0.0),'net_pnl':rr['net']})
    for split,idx in [('development',dev),('validation_exploratory',val)]:
        for slip in SLIPS:
            recs=[]; w=np.ones(len(symbols))/len(symbols); first=idx[0]+1; last_exit=idx[-1]+8
            for k,t in enumerate(idx):
                en=t+1; ex=t+8; turn=float(np.abs(w).sum()) if k==0 else 0.0
                gross=float(np.dot(w,(opens[ex]-opens[en])/opens[first]))
                recs.append({'signal_index':t,'available':True,'pnl_gross':gross,'funding':0.0,'turnover':turn,'fee':turn*FEE_BPS/10000,'slippage':turn*slip/10000,'net':gross-turn*(FEE_BPS+slip)/10000})
            terminal_gross=float(np.dot(w,opens[last_exit]/opens[first])); terminal_turn=terminal_gross
            recs[-1]['close_turnover']=terminal_turn; recs[-1]['close_fee']=terminal_turn*FEE_BPS/10000; recs[-1]['close_slippage']=terminal_turn*slip/10000
            recs[-1]['net']-=recs[-1]['close_fee']+recs[-1]['close_slippage']
            results[f'COHORT_HODL_{split}_slip_{slip:g}bps']=metrics(recs)
    pvals=[results[f'{s}_validation_exploratory_slip_5bps']['hac_lag2_p_two_sided'] for s in ['MOM','BAB']]
    valid=[p for p in pvals if np.isfinite(p)]
    order=np.argsort(valid); adj=[None]*len(valid); running=0
    for rank,k in enumerate(order):
        running=max(running,min(1.0,(len(valid)-rank)*valid[k])); adj[k]=running
    results['primary_validation_holm_p']=dict(zip(['MOM','BAB'],adj))
    def summary_metric(strategy,split):
        x=results[f'{strategy}_{split}_slip_5bps']
        out={'n':x['n'],'net_cumulative_pct':100*x['cumulative_net_additive'],'annualized_mean_pct':100*x['annualized_mean_net'],'annualized_vol_pct':100*x['annualized_volatility'],'sharpe':x['sharpe_weekly'],'max_drawdown_pct':100*x['max_drawdown_additive'],'weekly_win_rate_pct':100*x['weekly_win_rate'],'hac_p':x['hac_lag2_p_two_sided'],'hac_ci_weekly_pct':[100*v for v in x['hac_mean_ci95_weekly']],'block_bootstrap_ci_weekly_pct':[100*v for v in x['circular_block_bootstrap_ci95_weekly_mean']],'gross_plus_funding_pct':100*x['cumulative_gross_plus_funding_additive'],'total_turnover':x['total_turnover_including_terminal_close'],'fees_pct':100*x['total_fees'],'slippage_pct':100*x['total_slippage']}
        for key in ['mean_gross_exposure','mean_net_exposure','mean_cohort_proxy_beta','mean_beta_long','mean_beta_short','mean_theoretical_uncapped_gross']:
            out[key]=x.get(key)
        return out
    validation={s:summary_metric(s,'validation_exploratory') for s in ['MOM','BAB','MOM_LONG','MOM_SHORT','COHORT_EQ_REBALANCED','COHORT_HODL']}
    development={s:summary_metric(s,'development') for s in ['MOM','BAB','MOM_LONG','MOM_SHORT','COHORT_EQ_REBALANCED','COHORT_HODL']}
    cost_sensitivity={s:{v:round(100*results[f'{s}_validation_exploratory_slip_{v}bps']['cumulative_net_additive'],4) for v in ['0','2.5','5','10']} for s in ['MOM','BAB']}
    payload={'experiment_id':'MEXC-INSTITUTIONAL-LS-2026-12-08','input':{'artifact_id':16097339015,'artifact_sha256':artifact_hash,'coverage_sha256':EXPECTED_COVERAGE_SHA256,'cohort_n':len(symbols),'cohort_sha256':EXPECTED_SYMBOL_SHA256,'data_counts':data_counts,'calendar_start':str(CAL[0]),'calendar_end':str(CAL[-1]),'compact_panel_hashes_recomputed':False,'source_acceptance':'NOT_ESTABLISHED','historical_universe_acceptance':'NOT_ESTABLISHED'},'assumptions':{'fee_bps_per_side':FEE_BPS,'slippage_bps_per_side':SLIPS,'funding':'settlement cashflow; daily-open notional proxy','validation':'exploratory; final 147 bars not read'},'development_5bps':development,'validation_5bps':validation,'cost_sensitivity_pct':cost_sensitivity,'holm_adjusted_p':results['primary_validation_holm_p'],'decisions':{'MOM':'INCONCLUSIVE_NOT_ADVANCED','BAB':'INCONCLUSIVE_NOT_ADVANCED','comparison':'INCONCLUSIVE'},'limitations':['current-catalogue survivor cohort','compact-panel byte hashes not rehashed; all raw per-symbol member hashes verified','funding publication availability unknown','daily-open funding notional proxy','no spread/depth/market-impact/fill/borrow/liquidation data','20-week validation is low power and previously exposed']}
    os.makedirs(OUT,exist_ok=True)
    with open(OUT+'/RESULTS.json','w') as f: json.dump(payload,f,indent=2,allow_nan=False)
    val_rows=[x for x in weekly if x['split']=='validation_exploratory' and x['strategy'] in ('MOM','BAB')]
    val_df=pd.DataFrame(val_rows)
    val_df=val_df[['strategy','signal_date','entry_date','exit_date','gross_price_pnl','funding_pnl','fees','slippage','turnover','terminal_close_turnover','net_pnl']]
    val_df.to_csv(OUT+'/VALIDATION.csv',index=False,float_format='%.6f')
    return payload

if __name__=='__main__':
    p=main(); print(json.dumps(p['results'],indent=2))
