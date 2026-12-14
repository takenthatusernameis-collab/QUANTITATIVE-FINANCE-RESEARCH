"""Independent pandas/groupby reconstruction of Sortino + realized funding overlay."""
import argparse, csv, gzip, hashlib, io, json, zipfile, math
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
import numpy as np
import pandas as pd

parser=argparse.ArgumentParser()
parser.add_argument('--archive',type=Path,required=True)
parser.add_argument('--primary-output-dir',type=Path,required=True)
parser.add_argument('--report',type=Path,required=True)
args=parser.parse_args()
ARCHIVE=args.archive
EXPECTED='eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de'
DAY=86400; DAY_MS=DAY*1000; START=1750204800; END=1796601600; SPLIT=1782864000

def load(z,n): return pd.read_csv(io.BytesIO(gzip.decompress(z.read(n))))
def ratio(mean, downside):
    with np.errstate(divide='ignore',invalid='ignore'):
        out=mean/downside
    out=np.where(downside==0,np.where(mean>0,np.inf,np.where(mean<0,-np.inf,0.0)),out)
    return out*math.sqrt(365)

sha=hashlib.sha256(ARCHIVE.read_bytes()).hexdigest()
assert sha==EXPECTED
with zipfile.ZipFile(ARCHIVE) as z:
    catalogue=json.loads(z.read('raw/contract_detail.json'))['data']
    coverage=pd.DataFrame(list(csv.DictReader(io.StringIO(z.read('coverage.csv').decode())))).set_index('symbol')
    universe=[x for x in catalogue if int(x.get('futureType') or 0)==1 and int(x.get('positionOpenType') or 0) in (2,3) and int(x.get('state') or 0)==0 and x.get('apiAllowed') is not False and str(x.get('symbol') or '').strip()]
    assert len(universe)==1167
    # Independent integrity pass over all 1,167 active cross-margin member pairs.
    for ins in universe:
        s=ins['symbol']; cov=coverage.loc[s]
        assert hashlib.sha256(z.read(f'candles/{s}.csv.gz')).hexdigest()==cov['candle_file_sha256']
        assert hashlib.sha256(z.read(f'funding/{s}.csv.gz')).hexdigest()==cov['funding_file_sha256']
    instruments=[x for x in universe if x.get('settleCoin')=='USDT']
    candidates=[]
    for ins in instruments:
        s=ins['symbol']; cov=coverage.loc[s]
        candle_bytes=z.read(f'candles/{s}.csv.gz'); funding_bytes=z.read(f'funding/{s}.csv.gz')
        assert hashlib.sha256(candle_bytes).hexdigest()==cov['candle_file_sha256']
        assert hashlib.sha256(funding_bytes).hexdigest()==cov['funding_file_sha256']
        c=load(z,f'candles/{s}.csv.gz').sort_values('time').reset_index(drop=True)
        f=load(z,f'funding/{s}.csv.gz')
        c['return']=c['close'].pct_change()
        c['gap_ok']=c['time'].diff().eq(DAY)
        c['valid_60']=c['gap_ok'].rolling(60,min_periods=60).sum().eq(60)
        c['long_mean']=c['return'].rolling(60,min_periods=60).mean()
        c['long_downside']=c['return'].clip(upper=0).pow(2).rolling(60,min_periods=60).mean().pow(.5)
        short_ret=-c['return']
        c['short_mean']=short_ret.rolling(60,min_periods=60).mean()
        c['short_downside']=short_ret.clip(upper=0).pow(2).rolling(60,min_periods=60).mean().pow(.5)
        c['long_score']=ratio(c['long_mean'].to_numpy(),c['long_downside'].to_numpy())
        c['short_score']=ratio(c['short_mean'].to_numpy(),c['short_downside'].to_numpy())
        c['T']=c['time']+DAY
        c['next_time']=c['time'].shift(-1)
        c['forward_return']=c['close'].shift(-1)/c['close']-1
        c.loc[c['next_time']!=c['T'],'forward_return']=np.nan
        # Midnight settlements are boundaries, not interior events. Group the remaining events by UTC day.
        f=f[(f['settle_time_ms']%DAY_MS)!=0].copy()
        f['T']=(f['settle_time_ms']//DAY_MS)*DAY
        fsum=f.groupby('T')['funding_rate'].agg(['sum','count'])
        c=c.merge(fsum,left_on='T',right_index=True,how='left')
        c['sum']=c['sum'].fillna(0.0); c['count']=c['count'].fillna(0).astype(int)
        first=int(datetime.fromisoformat(cov['funding_first_settle_utc'].replace('Z','+00:00')).timestamp()*1000) if cov['funding_first_settle_utc'] else 0
        last=int(datetime.fromisoformat(cov['funding_last_settle_utc'].replace('Z','+00:00')).timestamp()*1000) if cov['funding_last_settle_utc'] else 0
        c['funding_covered']=(first<=c['T']*1000)&(last>=(c['T']+DAY)*1000)
        c=c[(c['valid_60'])&(c['T']>=START)&(c['T']<=END)]
        for r in c.itertuples(index=False):
            candidates.append({'T':int(r.T),'symbol':s,'long_score':float(r.long_score),'short_score':float(r.short_score),
              'forward_return':None if pd.isna(r.forward_return) else float(r.forward_return),'funding_covered':bool(r.funding_covered),
              'funding_sum':float(r.sum) if r.funding_covered else None,'funding_events':int(r.count) if r.funding_covered else 0})

bydate={}
for r in candidates: bydate.setdefault(r['T'],[]).append(r)
active=[]; membership=[]; dropped=Counter()
for T, cs in sorted(bydate.items()):
    if len(cs)<100: dropped['cross_section_below_100']+=1; continue
    n=max(1,int(math.floor(.30*len(cs))))
    longs=sorted(cs,key=lambda x:(-x['long_score'],x['symbol']))[:n]
    shorts=sorted(cs,key=lambda x:(-x['short_score'],x['symbol']))[:n]
    if {x['symbol'] for x in longs}&{x['symbol'] for x in shorts}: dropped['long_short_overlap']+=1; continue
    if any(x['forward_return'] is None for x in longs+shorts): dropped['selected_forward_candle_missing']+=1; continue
    if any(not x['funding_covered'] for x in longs+shorts): dropped['selected_funding_coverage_not_bracketed']+=1; continue
    lp=np.mean([x['forward_return'] for x in longs]); sp=np.mean([-x['forward_return'] for x in shorts])
    lf=np.mean([-x['funding_sum'] for x in longs]); sf=np.mean([x['funding_sum'] for x in shorts])
    weights={x['symbol']:1/n for x in longs}; weights.update({x['symbol']:-1/n for x in shorts})
    row={'T':T,'date':datetime.fromtimestamp(T,timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'),'n_signal_ready':len(cs),'n_per_leg':n,
      'long_price':lp,'short_price':sp,'price_spread':lp+sp,'long_funding':lf,'short_funding':sf,'funding_contribution':lf+sf,
      'combined_gross':lp+sp+lf+sf,'funding_events':sum(x['funding_events'] for x in longs+shorts),'weights':weights}
    active.append(row)
    for side,picks in [('long',longs),('short',shorts)]:
        for x in picks: membership.append({'date':row['date'],'side':side,'symbol':x['symbol'],'weight':1/n if side=='long' else -1/n})
# Turnover and gap-close costs
prev={}; prev_T=None
for i,r in enumerate(active):
    w=r.pop('weights'); consecutive=prev_T is not None and r['T']-prev_T==DAY
    if prev and not consecutive:
        active[i-1]['turnover']+=sum(abs(v) for v in prev.values()); turnover=sum(abs(v) for v in w.values())
    elif prev: turnover=sum(abs(w.get(s,0)-prev.get(s,0)) for s in set(w)|set(prev))
    else: turnover=sum(abs(v) for v in w.values())
    r['turnover']=turnover; prev=w; prev_T=r['T']
active[-1]['turnover']+=sum(abs(v) for v in prev.values())
lookup={x['T']:x for x in active}
daily=[]
for T in range(START,END+1,DAY):
    r=lookup.get(T); active_flag=r is not None
    row={'date':datetime.fromtimestamp(T,timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'),'active':active_flag,
      'n_signal_ready':r['n_signal_ready'] if r else 0,'n_per_leg':r['n_per_leg'] if r else 0,
      'long_price':r['long_price'] if r else 0,'short_price':r['short_price'] if r else 0,'price_spread':r['price_spread'] if r else 0,
      'long_funding':r['long_funding'] if r else 0,'short_funding':r['short_funding'] if r else 0,'funding_contribution':r['funding_contribution'] if r else 0,
      'combined_gross':r['combined_gross'] if r else 0,'funding_events':r['funding_events'] if r else 0,'turnover':r['turnover'] if r else 0}
    for bp in (0,2.5,5,10):
        cost=row['turnover']*(.0008+bp/10000)
        row[f'net_{bp:g}bp_slippage']=row['combined_gross']-cost
        row[f'price_only_net_{bp:g}bp_slippage']=row['price_spread']-cost
    daily.append(row)

primary=list(csv.DictReader(open(args.primary_output_dir/'daily.csv')))
primary_summary=json.loads((args.primary_output_dir/'summary.json').read_text())
assert hashlib.sha256((args.primary_output_dir/'daily.csv').read_bytes()).hexdigest()==primary_summary['outputs']['daily_csv_sha256']
assert hashlib.sha256((args.primary_output_dir/'membership.csv').read_bytes()).hexdigest()==primary_summary['outputs']['membership_csv_sha256']
assert len(primary)==len(daily)==538
numeric=['n_signal_ready','n_per_leg','long_price','short_price','price_spread','long_funding','short_funding','funding_contribution','combined_gross','funding_events','turnover','net_0bp_slippage','net_2.5bp_slippage','net_5bp_slippage','net_10bp_slippage','price_only_net_0bp_slippage','price_only_net_2.5bp_slippage','price_only_net_5bp_slippage','price_only_net_10bp_slippage']
maxdiff=0.0
for a,b in zip(primary,daily):
    assert a['date']==b['date'] and a['active'].lower()==str(b['active']).lower()
    for k in numeric:
        d=abs(float(a[k])-float(b[k]));
        if d>maxdiff: maxdiff=d; worst=(a['date'],k,a[k],b[k])
print('worst',worst,'maxdiff',maxdiff)
assert maxdiff<1e-12,maxdiff
pm=list(csv.DictReader(open(args.primary_output_dir/'membership.csv')))
assert len(pm)==len(membership)

assert [(x['date'],x['side'],x['symbol']) for x in pm]==[(x['date'],x['side'],x['symbol']) for x in membership]
assert max(abs(float(a['weight'])-float(b['weight'])) for a,b in zip(pm,membership))<1e-12
membership_buffer=io.StringIO(newline='')
membership_writer=csv.DictWriter(membership_buffer,fieldnames=['date','side','symbol','weight'])
membership_writer.writeheader(); membership_writer.writerows(membership)
independent_membership_sha=hashlib.sha256(membership_buffer.getvalue().encode()).hexdigest()
assert independent_membership_sha==primary_summary['outputs']['membership_csv_sha256']
result={'independent_reproduction':'PASS','archive_sha256':sha,'verified_active_cross_margin_member_pairs':len(universe),'usdt_settled_symbols':len(instruments),'candidate_rows':len(candidates),'signal_dates':len(bydate),'active_dates':len(active),'dropped':dict(dropped),'membership_rows':len(membership),'max_daily_numeric_difference':maxdiff,'primary_daily_sha256':primary_summary['outputs']['daily_csv_sha256'],'primary_membership_sha256':primary_summary['outputs']['membership_csv_sha256'],'funding_total_additive':sum(x['funding_contribution'] for x in daily),'development_active':sum(x['active'] and x['date']<'2026-07-01' for x in daily),'validation_active':sum(x['active'] and x['date']>='2026-07-01' for x in daily)}
args.report.parent.mkdir(parents=True,exist_ok=True)
args.report.write_text(json.dumps(result,indent=2,sort_keys=True)+'\n')
print(json.dumps(result,indent=2,sort_keys=True))
