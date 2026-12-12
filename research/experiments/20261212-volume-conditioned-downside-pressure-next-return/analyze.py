#!/usr/bin/env python3
import argparse, gzip, hashlib, io, json, math, zipfile
from collections import Counter
from pathlib import Path
import numpy as np
import pandas as pd

ARCHIVE_SHA='eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de'
RUN_ID=48133793141
ARTIFACT_ID=16212166674
SEED=20261212
BLOCK=7
BOOT=5000
TRAIN_END='2024-12-30'
OOS_START='2025-01-01'

def sha256(path):
    h=hashlib.sha256()
    with open(path,'rb') as f:
        for b in iter(lambda:f.read(1024*1024),b''): h.update(b)
    return h.hexdigest()

def load_archive(path):
    if sha256(path)!=ARCHIVE_SHA: raise ValueError('archive SHA-256 mismatch')
    rows=[]
    with zipfile.ZipFile(path) as z:
        if z.testzip() is not None: raise ValueError('ZIP CRC failure')
        raw=json.loads(z.read('raw/contract_detail.json'))['data']
        catalogue=[x for x in raw if x.get('futureType')==1 and x.get('positionOpenType') in (2,3) and x.get('state')==0 and x.get('apiAllowed') is not False and x.get('symbol')]
        if len(catalogue)!=1167 or len({x['symbol'] for x in catalogue})!=1167: raise ValueError('eligible catalogue predicate mismatch')
        eligible={x['symbol'] for x in catalogue}
        for name in z.namelist():
            if name.startswith('candles/') and name.endswith('.csv.gz'):
                sym=name.split('/',1)[1][:-7]
                if sym in eligible:
                    frame=pd.read_csv(io.BytesIO(gzip.decompress(z.read(name))))
                    frame['symbol']=sym
                    rows.append(frame)
    return pd.concat(rows,ignore_index=True),catalogue

def classify(x):
    vals=[x.get(k) for k in ('underlyingType','underlyingSubType','category','conceptPlate','assetClass','displayNameEn','baseCoinName')]
    t=' '.join(str(v).lower() for v in vals if v is not None)
    groups=(("crypto",("crypto","digital asset","digital_asset","trade-zone-mainly","layer1","layer 1","layer2","layer 2","pow","proof of work","defi","meme","nft","web3","gaming","depin","infrastructure","0fees")),("equity",("equity","stock","share","etf")),("index",("index","indices")),("commodity",("commodity","commodities","energy","oil","gas")),("precious_metal",("precious metal","gold","silver","copper")),("fx",("forex","foreign exchange","fx")))
    for name,markers in groups:
        if any(m in t for m in markers): return 'commodity' if name=='precious_metal' else name
    return 'unclassified'

def build_panel(df,catalogue):
    cats={x['symbol']:classify(x) for x in catalogue}
    meta={x['symbol']:x for x in catalogue}
    df=df.copy()
    numeric=['time','open','high','low','close','vol','amount']
    for c in numeric: df[c]=pd.to_numeric(df[c],errors='coerce')
    valid=(df[numeric].notna().all(axis=1)&(df[['open','high','low','close']]>0).all(axis=1)&(df['amount']>=0)&(df['high']>=df[['open','close','low']].max(axis=1))&(df['low']<=df[['open','close','high']].min(axis=1)))
    invalid=int((~valid).sum()); df=df.loc[valid].copy()
    df['time']=df['time'].astype('int64')
    df=df.sort_values(['symbol','time']).drop_duplicates(['symbol','time'],keep=False)
    out=[]; reason=Counter()
    for sym,g in df.groupby('symbol',sort=False):
        g=g.sort_values('time').reset_index(drop=True)
        close=g.close.to_numpy(float); amount=g.amount.to_numpy(float); ts=g.time.to_numpy('int64')
        if len(g)<22: reason['under_22_bars']+=1; continue
        ret=np.full(len(g),np.nan); ret[1:]=np.log(close[1:]/close[:-1])
        logamt=np.log1p(amount)
        for i in range(21,len(g)-1):
            prev_r=ret[i-20:i]
            if not np.isfinite(prev_r).all(): reason['prior_return_history']+=1; continue
            scale=float(np.std(prev_r,ddof=1))
            if not np.isfinite(scale) or scale<=1e-12: reason['nonpositive_scale']+=1; continue
            v=float(logamt[i]-np.median(logamt[i-20:i])); r=float(ret[i])
            target=float(np.log(close[i+1]/close[i])/scale)
            if not all(map(np.isfinite,[v,r,target])): reason['nonfinite']+=1; continue
            pressure=max(-r/scale,0.0)*max(v,0.0)
            out.append((sym,ts[i],ts[i+1],r/scale,v,pressure,target,(ts[i+1]-ts[i])/86400.0))
    p=pd.DataFrame(out,columns=['symbol','feature_ts','target_ts','r_scaled','turnover_surprise','pressure','y','elapsed_days'])
    p['target_date']=pd.to_datetime(p.target_ts,unit='s',utc=True).dt.strftime('%Y-%m-%d')
    p['category']=p.symbol.map(cats)
    p['quote']=p.symbol.map(lambda s:meta[s].get('quoteCoin','unknown'))
    train=p[p.target_date<=TRAIN_END].copy()
    purge=p[p.target_date=='2024-12-31'].copy()
    oos=p[p.target_date>=OOS_START].copy()
    counts=train.groupby('symbol').size()
    ready=set(counts[counts>=100].index)
    train=train[train.symbol.isin(ready)].copy(); oos=oos[oos.symbol.isin(ready)].copy()
    return p,train,purge,oos,invalid,reason,cats,meta

def fit_predict(train,oos,features):
    means=train.groupby('symbol')[features+['y']].mean()
    tr=train.join(means,on='symbol',rsuffix='_mean')
    X=tr[features].to_numpy()-tr[[f+'_mean' for f in features]].to_numpy()
    y=tr.y.to_numpy()-tr.y_mean.to_numpy()
    n=tr.groupby('symbol').symbol.transform('size').to_numpy(float)
    w=1/np.sqrt(n)
    beta=np.linalg.lstsq(X*w[:,None],y*w,rcond=None)[0]
    om=oos.join(means,on='symbol',rsuffix='_mean')
    Xm=om[features].to_numpy()-om[[f+'_mean' for f in features]].to_numpy()
    pred=om.y_mean.to_numpy()+Xm@beta
    return pred,beta

def bootstrap(date_losses):
    x=np.asarray(date_losses,float); n=len(x); rng=np.random.default_rng(SEED); reps=np.empty(BOOT); k=math.ceil(n/BLOCK)
    for b in range(BOOT):
        idx=[]
        for _ in range(k):
            s=int(rng.integers(0,n)); idx.extend((s+np.arange(BLOCK))%n)
        reps[b]=x[np.asarray(idx[:n])].mean()
    return [float(np.quantile(reps,.025)),float(np.quantile(reps,.975))]

def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--archive',required=True)
    ap.add_argument('--out',default='results.json')
    args=ap.parse_args()
    df,cat=load_archive(args.archive)
    panel,tr,purge,oo,invalid,reason,cats,meta=build_panel(df,cat)
    if tr.empty or oo.empty: raise ValueError('empty training or OOS sample')
    bpred,bb=fit_predict(tr,oo,['r_scaled','turnover_surprise'])
    apred,ab=fit_predict(tr,oo,['r_scaled','turnover_surprise','pressure'])
    oo=oo.copy(); oo['baseline_loss']=(oo.y-bpred)**2; oo['augmented_loss']=(oo.y-apred)**2
    bydate=oo.groupby('target_date').agg(base=('baseline_loss','mean'),aug=('augmented_loss','mean'))
    bydate['delta']=bydate.aug-bydate.base
    delta=float(bydate.delta.mean()); ci=bootstrap(bydate.delta.to_numpy())
    base=float(bydate.base.mean()); aug=float(bydate.aug.mean())
    disposition='TEST_COMPLETED_ADVANCE' if ab[2]>0 and delta<0 and ci[1]<0 else 'TEST_COMPLETED_REJECT' if ci[0]>0 or (ab[2]<0 and ci[1]<0) else 'TEST_COMPLETED_INCONCLUSIVE'
    cat_counts=Counter(cats.values()); quote_counts=Counter(x.get('quoteCoin','unknown') for x in cat)
    ready_counts=Counter(oo.drop_duplicates('symbol').category); ready_quote=Counter(oo.drop_duplicates('symbol').quote)
    result={'experiment_id':'20261212-volume-conditioned-downside-pressure-next-return','disposition':disposition,'claim_class':'forecast_only_not_trading_alpha',
      'source':{'run_id':RUN_ID,'artifact_id':ARTIFACT_ID,'archive_sha256':sha256(args.archive),'zip_members':len(zipfile.ZipFile(args.archive).namelist()),'zip_crc':'PASS','catalogue_records':len(json.loads(zipfile.ZipFile(args.archive).read('raw/contract_detail.json'))['data']),'eligible_symbols':len(cat),'validated_candle_rows':len(df),'malformed_rows_in_validated_csvs':invalid},
      'universe':{'category_membership':dict(cat_counts),'quote_membership':dict(quote_counts),'model_ready_symbols_by_category':dict(ready_counts),'model_ready_symbols_by_quote':dict(ready_quote)},
      'sample':{'feature_target_rows':len(panel),'training_rows':len(tr),'training_symbols':int(tr.symbol.nunique()),'purged_2024_12_31_rows':len(purge),'oos_rows':len(oo),'oos_symbols':int(oo.symbol.nunique()),'oos_dates':len(bydate),'oos_start':str(bydate.index.min()),'oos_end':str(bydate.index.max()),'elapsed_days_median':float(oo.elapsed_days.median()),'elapsed_days_p95':float(oo.elapsed_days.quantile(.95)),'training_symbols_by_category':dict(Counter(tr.drop_duplicates('symbol').category))},
      'model':{'baseline_features':['r_scaled','turnover_surprise'],'augmented_features':['r_scaled','turnover_surprise','pressure'],'baseline_coefficients':bb.tolist(),'augmented_coefficients':ab.tolist(),'interaction_coefficient':float(ab[2]),'baseline_date_first_mse':base,'augmented_date_first_mse':aug,'augmented_minus_baseline_mse':delta,'relative_change_pct':100*(aug/base-1),'block_bootstrap_95_ci':ci,'bootstrap_reps':BOOT,'block_length_dates':BLOCK,'seed':SEED},
      'readiness_reason_counts':dict(reason),'notes':['Next observed daily candle is not guaranteed to be exactly 24 hours later; elapsed-time distribution is reported.','No cross-symbol or cross-quote amount comparison is used.','No missing observations are filled or interpolated.','Source acceptance and historical-universe acceptance remain NOT_ESTABLISHED.','Forecast diagnostic only; no trading alpha or causal claim.']}
    Path(args.out).write_text(json.dumps(result,indent=2,sort_keys=True)+'\n')
    print(json.dumps(result,indent=2,sort_keys=True))
if __name__=='__main__': main()
