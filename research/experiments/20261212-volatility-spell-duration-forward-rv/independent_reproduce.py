#!/usr/bin/env python3
"""Independent stdlib/NumPy reproduction; deliberately does not import analyze.py."""
from __future__ import annotations
import argparse, csv, gzip, hashlib, io, json, zipfile, datetime as dt
from collections import Counter, defaultdict
from pathlib import Path
import numpy as np

SHA='eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de'
RUN='48133793141'; MIN_TR=100; MIN_OOS=20; NBOOT=5000; BLOCK=7; SEED=20261212
TR0=dt.date(2021,1,21); TR1=dt.date(2023,12,26); OO0=dt.date(2024,1,1); OO1=dt.date(2026,12,3)

def eligible(x):
    try: return int(x.get('futureType',0))==1 and int(x.get('positionOpenType',0)) in (2,3) and int(x.get('state',0))==0 and x.get('apiAllowed') is not False and bool(str(x.get('symbol','')).strip())
    except (TypeError,ValueError): return False

def category(x):
    labels=[]
    for key in ('underlyingType','underlyingSubType','category','conceptPlate','assetClass','displayNameEn','baseCoinName'):
        v=x.get(key)
        if isinstance(v,(list,tuple)): labels.extend(str(y).lower() for y in v)
        elif v is not None: labels.append(str(v).lower())
    s=' '.join(labels)
    tests=[('crypto',['crypto','digital asset','digital_asset','trade-zone-mainly','layer1','layer 1','layer2','layer 2','pow','proof of work','defi','meme','nft','web3','gaming','depin','infrastructure','0fees']),('equity',['equity','stock','share','etf']),('index',['index','indices']),('commodity',['commodity','commodities','energy','oil','gas']),('precious_metal',['precious metal','gold','silver','copper']),('fx',['forex','foreign exchange','fx'])]
    for name,words in tests:
        if any(w in s for w in words): return name
    return 'unclassified'

def read_bars(z,symbol):
    blob=z.read('candles/'+symbol+'.csv.gz')
    raw=gzip.decompress(blob).decode('utf-8')
    rows=list(csv.DictReader(io.StringIO(raw)))
    times=np.fromiter((int(q['time']) for q in rows),dtype=np.int64,count=len(rows))
    close=np.fromiter((float(q['close']) for q in rows),dtype=np.float64,count=len(rows))
    if len(times)>1 and (np.any(np.diff(times)<=0) or len(np.unique(times))!=len(times)): raise AssertionError('bad time order '+symbol)
    return blob,times,close

def independently_compute(times,close):
    n=len(times)
    r=np.full(n,np.nan); r2=np.full(n,np.nan)
    valid=(np.diff(times)==86400) & np.isfinite(close[1:]) & np.isfinite(close[:-1]) & (close[1:]>0) & (close[:-1]>0)
    r[1:][valid]=np.log(close[1:][valid]/close[:-1][valid]); r2=r*r
    rv1=r2.copy()
    def rolling_mean(values,width):
        ans=np.full(n,np.nan)
        if n>=width:
            windows=np.lib.stride_tricks.sliding_window_view(values,width)
            ok=np.isfinite(windows).all(axis=1)
            means=np.full(len(windows),np.nan)
            means[ok]=windows[ok].mean(axis=1)
            ans[width-1:]=means
        return ans
    rv5=rolling_mean(r2,5); rv22=rolling_mean(r2,22)
    age=np.full(n,np.nan)
    if n>=127:
        past=np.lib.stride_tricks.sliding_window_view(rv5,127)[:,:126]
        ok=np.isfinite(past).all(axis=1) & np.isfinite(rv5[126:])
        cut=np.full(n,np.nan)
        q=np.full(len(past),np.nan)
        q[ok]=np.quantile(past[ok],0.75,axis=1,method='linear')
        cut[126:]=q
        for i in range(126,n):
            if np.isfinite(cut[i]) and np.isfinite(rv5[i]):
                high=rv5[i]>cut[i]
                if high: age[i]=age[i-1]+1 if i>0 and np.isfinite(age[i-1]) and age[i-1]>0 else 1
                else: age[i]=0
    target=np.full(n,np.nan)
    if n>=6:
        wins=np.lib.stride_tricks.sliding_window_view(r2[1:],5)
        ok=np.isfinite(wins).all(axis=1)
        vals=np.full(len(wins),np.nan); vals[ok]=wins[ok].sum(axis=1)
        target[:len(vals)]=vals
    return rv1,rv5,rv22,age,target

def fit_one(tr,oo):
    def design(arr, include_age):
        m=np.column_stack([np.ones(len(arr)),np.log(np.clip(arr[:,0],1e-14,None)),np.log(np.clip(arr[:,1],1e-14,None)),np.log(np.clip(arr[:,2],1e-14,None))])
        if include_age: m=np.column_stack([m,np.log1p(arr[:,3])])
        return m
    y=np.log(np.clip(tr[:,4],1e-14,None))
    xb=design(tr,False); xa=design(tr,True)
    cb,_,rb,svb=np.linalg.lstsq(xb,y,rcond=None); ca,_,ra,sva=np.linalg.lstsq(xa,y,rcond=None)
    sb=float(np.exp(y-xb@cb).mean()); sa=float(np.exp(y-xa@ca).mean())
    if not (np.isfinite(sb) and sb>0 and np.isfinite(sa) and sa>0): raise AssertionError('invalid smearing factor')
    pb=np.exp(np.clip(design(oo,False)@cb,-30,10))*sb
    pa=np.exp(np.clip(design(oo,True)@ca,-30,10))*sa
    if not (np.isfinite(pb).all() and (pb>0).all() and np.isfinite(pa).all() and (pa>0).all()): raise AssertionError('invalid forecast')
    yy=np.clip(oo[:,4],1e-14,None)
    qb=yy/pb-np.log(yy/pb)-1; qa=yy/pa-np.log(yy/pa)-1
    diag={'baseline_rank':int(rb),'baseline_columns':int(xb.shape[1]),'baseline_singular_values':[float(v) for v in svb], 'augmented_rank':int(ra),'augmented_columns':int(xa.shape[1]),'augmented_singular_values':[float(v) for v in sva], 'spell_age_coefficient':float(ca[-1]),'smearing_baseline':sb,'smearing_augmented':sa}
    return qb,qa,float(ca[-1]),diag

def main():
    ap=argparse.ArgumentParser(); ap.add_argument('--zip',required=True,type=Path); ap.add_argument('--out',required=True,type=Path); a=ap.parse_args()
    binary=a.zip.read_bytes(); actual=hashlib.sha256(binary).hexdigest(); assert actual==SHA,actual
    with zipfile.ZipFile(io.BytesIO(binary)) as z:
        assert z.testzip() is None
        manifest=json.loads(z.read('manifest.json')); assert str(manifest.get('run_id'))==RUN and manifest.get('execution_status')=='COMPLETED'
        cat=json.loads(z.read('raw/contract_detail.json')); assert cat.get('success') is True
        instruments=[x for x in cat['data'] if eligible(x)]; assert len(instruments)==1167
        coverage={x['symbol']:x for x in csv.DictReader(io.StringIO(z.read('coverage.csv').decode()))}
        cat_count=Counter(category(x) for x in instruments); quotes=Counter(str(x.get('quoteCoin') or '') for x in instruments)
        data_by_date=defaultdict(lambda:[[],[]]); coeff=[]; diagnostics=[]; ntrain=0; noos=0; nsymbols=0; ready_cats=Counter(); nrows=0
        for ins in instruments:
            sym=ins['symbol']; payload,times,close=read_bars(z,sym); nrows+=len(times)
            if hashlib.sha256(payload).hexdigest()!=coverage[sym]['candle_file_sha256']: raise AssertionError('member SHA mismatch '+sym)
            if not len(times): continue
            rv1,rv5,rv22,age,target=independently_compute(times,close)
            trix=[]; ooix=[]
            for i,t in enumerate(times):
                if not (np.isfinite(rv1[i]) and np.isfinite(rv5[i]) and np.isfinite(rv22[i]) and np.isfinite(age[i]) and np.isfinite(target[i])): continue
                date=dt.datetime.fromtimestamp(int(t),dt.timezone.utc).date()
                if TR0<=date<=TR1: trix.append(i)
                elif OO0<=date<=OO1: ooix.append(i)
            if len(trix)<MIN_TR or len(ooix)<MIN_OOS: continue
            nsymbols+=1; ready_cats[category(ins)]+=1; ntrain+=len(trix); noos+=len(ooix)
            ix=np.array(trix,dtype=np.int64); jx=np.array(ooix,dtype=np.int64)
            tr=np.column_stack([rv1[ix],rv5[ix],rv22[ix],age[ix],target[ix]])
            oo=np.column_stack([rv1[jx],rv5[jx],rv22[jx],age[jx],target[jx]])
            qb,qa,beta,diag=fit_one(tr,oo); diag['symbol']=sym; diagnostics.append(diag); coeff.append(beta)
            for t,bb,aa in zip(jx,qb,qa):
                date=dt.datetime.fromtimestamp(int(times[t]),dt.timezone.utc).strftime('%Y-%m-%d')
                data_by_date[date][0].append(float(bb)); data_by_date[date][1].append(float(aa))
    dates=sorted(data_by_date); b=np.array([np.mean(data_by_date[d][0]) for d in dates]); aa=np.array([np.mean(data_by_date[d][1]) for d in dates]); diff=aa-b
    rng=np.random.default_rng(SEED); reps=np.empty(NBOOT); nn=len(diff)
    for k in range(NBOOT):
        draw=[]
        while len(draw)<nn:
            start=int(rng.integers(0,nn)); draw.extend((start+j)%nn for j in range(BLOCK))
        reps[k]=float(np.mean(diff[np.asarray(draw[:nn],dtype=np.int64)]))
    out={
      'zip_sha256':actual,'catalogue_records':len(cat['data']),'eligible_instruments':len(instruments),'candle_rows':nrows,
      'category_counts':dict(sorted(cat_count.items())),'quote_coin_counts':dict(sorted(quotes.items())),
      'ready_symbols':nsymbols,'ready_category_counts':dict(sorted(ready_cats.items())),
      'training_observations':ntrain,'oos_observations':noos,'oos_dates':nn,
      'baseline_mean_date_qlike':float(b.mean()),'augmented_mean_date_qlike':float(aa.mean()),
      'augmented_minus_baseline':float(diff.mean()),'relative_loss_change_pct':float(100*(aa.mean()/b.mean()-1)),
      'bootstrap_95_interval':[float(x) for x in np.quantile(reps,[.025,.975])],
      'median_spell_age_coefficient':float(np.median(coeff)),'positive_coefficient_share':float(np.mean(np.asarray(coeff)>0)),
      'baseline_rank_counts':dict(sorted(Counter(str(x['baseline_rank']) for x in diagnostics).items())),
      'augmented_rank_counts':dict(sorted(Counter(str(x['augmented_rank']) for x in diagnostics).items())),
      'baseline_rank_deficient_symbols':[x['symbol'] for x in diagnostics if x['baseline_rank']<x['baseline_columns']],
      'augmented_rank_deficient_symbols':[x['symbol'] for x in diagnostics if x['augmented_rank']<x['augmented_columns']],
    }
    a.out.write_text(json.dumps(out,indent=2,sort_keys=True)+'\n')
    print(json.dumps(out,indent=2,sort_keys=True))
if __name__=='__main__': main()
