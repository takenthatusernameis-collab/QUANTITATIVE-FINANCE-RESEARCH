#!/usr/bin/env python3
"""Primary analysis: MEXC minimum-order notional feasibility, offline pinned artifact."""
from __future__ import annotations
import csv, gzip, hashlib, io, json, math, zipfile, pathlib, datetime as dt, argparse
from collections import Counter, defaultdict
import numpy as np

DEFAULT_ZIP = '/mnt/data/mexc-historical-acquisition-48133793141.zip'
EXPECTED_SHA = 'eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de'
EXPECTED_RUN = '48133793141'
EXPECTED_ARTIFACT = 16212166674
CUTOFF = int(dt.datetime(2026,12,7,0,0,tzinfo=dt.timezone.utc).timestamp())
N_PERM = 5000
SEED = 20261213

def sha(b: bytes) -> str: return hashlib.sha256(b).hexdigest()
def number(x):
    try:
        v=float(x)
        return v if math.isfinite(v) else None
    except (TypeError, ValueError): return None

def eligible(x):
    try:
        return (int(x.get('futureType',0))==1 and int(x.get('positionOpenType',0)) in (2,3)
                and int(x.get('state',0))==0 and x.get('apiAllowed') is not False
                and bool(str(x.get('symbol','')).strip()))
    except (TypeError, ValueError): return False

def category(*values):
    parts=[]
    for value in values:
        if value is None: continue
        if isinstance(value,(list,tuple,set)): parts.extend(str(v).lower() for v in value)
        else: parts.append(str(value).lower())
    s=' '.join(parts)
    rules=(
      ('crypto',('crypto','digital asset','digital_asset','trade-zone-mainly','layer1','layer 1','layer2','layer 2','pow','proof of work','defi','meme','nft','web3','gaming','depin','infrastructure','0fees')),
      ('equity',('equity','stock','share','etf')),
      ('index',('index','indices')),
      ('commodity',('commodity','commodities','energy','oil','gas')),
      ('precious_metal',('precious metal','gold','silver','copper')),
      ('fx',('forex','foreign exchange','fx')))
    for lab, marks in rules:
        if any(m in s for m in marks): return lab
    return 'unclassified'

def valid_bar(row):
    try:
        ts=int(row['time']); vals={k:float(row[k]) for k in ('open','high','low','close','vol')}
        if ts%86400: return False
        if not all(math.isfinite(v) for v in vals.values()): return False
        if min(vals[k] for k in ('open','high','low','close'))<=0 or vals['vol']<0: return False
        if vals['high']<max(vals['open'],vals['close'],vals['low']): return False
        if vals['low']>min(vals['open'],vals['close'],vals['high']): return False
        amt=row.get('amount')
        if amt not in (None,'') and (not math.isfinite(float(amt)) or float(amt)<0): return False
        return True
    except (KeyError,TypeError,ValueError,OverflowError): return False

def ols_reduced_rss(y, groups, labels):
    """Quote-demeaned category OLS; return RSS and estimable rank using NumPy."""
    y=np.asarray(y,dtype=float)
    groups=np.asarray(groups,dtype=object)
    labels=np.asarray(labels,dtype=object)
    uniq=sorted(set(labels.tolist()))
    if len(uniq)<2: return None, 0, 0
    X=np.column_stack([(labels==lab).astype(float) for lab in uniq[1:]])
    yd=y.copy(); Xd=X.copy()
    for g in sorted(set(groups.tolist())):
        ix=np.where(groups==g)[0]
        if len(ix):
            yd[ix]-=yd[ix].mean()
            Xd[ix]-=Xd[ix].mean(axis=0)
    rank=int(np.linalg.matrix_rank(Xd, tol=1e-10))
    if rank < Xd.shape[1]: return None, rank, Xd.shape[1]
    beta=np.linalg.lstsq(Xd,yd,rcond=None)[0]
    resid=yd-Xd@beta
    rss=float(resid@resid)
    return rss, rank, Xd.shape[1]

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--artifact', default=DEFAULT_ZIP, help='Pinned MEXC acquisition ZIP')
    parser.add_argument('--output-dir', default='.', help='Directory for JSON/CSV outputs')
    args=parser.parse_args()
    zip_path=pathlib.Path(args.artifact)
    outdir=pathlib.Path(args.output_dir); outdir.mkdir(parents=True,exist_ok=True)
    raw=zip_path.read_bytes()
    actual=sha(raw)
    if actual!=EXPECTED_SHA: raise SystemExit(f'archive SHA mismatch {actual}')
    with zipfile.ZipFile(zip_path) as zf:
        bad=zf.testzip()
        if bad: raise SystemExit(f'ZIP CRC failure: {bad}')
        manifest=json.loads(zf.read('manifest.json'))
        if str(manifest.get('run_id'))!=EXPECTED_RUN or manifest.get('execution_status')!='COMPLETED': raise SystemExit('manifest run/status mismatch')
        if manifest.get('source_acceptance')!='NOT_ESTABLISHED' or manifest.get('historical_universe_acceptance')!='NOT_ESTABLISHED': raise SystemExit('unexpected source acceptance state')
        cat_json=json.loads(zf.read('raw/contract_detail.json'))
        if cat_json.get('success') is not True: raise SystemExit('contract detail unsuccessful')
        catalogue=cat_json['data']
        coverage_bytes=zf.read('coverage.csv')
        expected_cov_sha=manifest.get('coverage_file',{}).get('sha256')
        if expected_cov_sha and sha(coverage_bytes)!=expected_cov_sha: raise SystemExit('coverage.csv hash mismatch')
        cov_rows=list(csv.DictReader(io.StringIO(coverage_bytes.decode('utf-8'))))
        cov={x['symbol']:x for x in cov_rows}
        if len(catalogue)!=1180 or len(cov_rows)!=1180 or set(cov)!=set(x.get('symbol') for x in catalogue): raise SystemExit('catalogue/coverage mismatch')
        cohort=sorted((x for x in catalogue if eligible(x)),key=lambda x:x['symbol'])
        if len(cohort)!=1167: raise SystemExit(f'expected 1167, got {len(cohort)}')
        observations=[]; hash_count=0; invalid_rows=0; row_count=0; gap_symbols=0; empty_symbols=0
        for x in cohort:
            sym=x['symbol']; c=cov[sym]
            member=c.get('candle_file') or ''
            if not member.startswith('candles/'): raise SystemExit(f'{sym}: invalid candle member')
            compressed=zf.read(member)
            if sha(compressed)!=str(c.get('candle_file_sha256','')).lower(): raise SystemExit(f'{sym}: candle hash mismatch')
            hash_count+=1
            rows=list(csv.DictReader(io.StringIO(gzip.decompress(compressed).decode('utf-8'))))
            if len(rows)!=int(c.get('candle_rows') or 0): raise SystemExit(f'{sym}: candle row-count mismatch')
            if int(c.get('candle_missing_internal_days') or 0)>0: gap_symbols+=1
            if not rows: empty_symbols+=1
            prev=-1; chosen=None
            for row in rows:
                row_count+=1
                ts=int(row['time'])
                if ts<=prev: raise SystemExit(f'{sym}: timestamps not strictly increasing')
                prev=ts
                if not valid_bar(row):
                    invalid_rows+=1
                    continue
                if ts<=CUTOFF: chosen=(ts,float(row['close']))
            cat=category(x.get('underlyingType'),x.get('underlyingSubType'),x.get('category'),x.get('conceptPlate'),x.get('assetClass'),x.get('displayNameEn'),x.get('baseCoinName'))
            quote=str(x.get('quoteCoin') or ''); settle=str(x.get('settleCoin') or '')
            rec={'symbol':sym,'category':cat,'quoteCoin':quote,'settleCoin':settle,
                 'price_status':'PRICE_READY' if chosen else 'PRICE_NOT_READY',
                 'last_bar_utc':dt.datetime.fromtimestamp(chosen[0],tz=dt.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ') if chosen else None,
                 'last_close':chosen[1] if chosen else None,'candle_rows':len(rows),
                 'internal_gaps':int(c.get('candle_missing_internal_days') or 0),
                 'quarantined_rows':int(c.get('candle_quarantined_rows') or 0)}
            minvol=number(x.get('minVol')); volunit=number(x.get('volUnit')); csize=number(x.get('contractSize'))
            rec.update({'minVol':minvol,'volUnit':volunit,'contractSize':csize})
            if minvol is None or volunit is None or csize is None or minvol<=0 or volunit<=0 or csize<=0:
                rec.update(notional=None,assessability='MIN_LOT_FIELDS_INVALID',mechanics=None)
            elif not chosen:
                rec.update(notional=None,assessability='PRICE_NOT_READY',mechanics=None)
            else:
                lot=math.ceil((minvol/volunit)-1e-12)*volunit
                if quote==settle and quote:
                    mechanics='LINEAR'; notional=lot*csize*chosen[1]
                elif quote=='USD' and settle and settle!=quote:
                    mechanics='INVERSE_USD_QUOTED'; notional=lot*csize
                else:
                    mechanics=None; notional=None
                if notional is None or not math.isfinite(notional) or notional<=0:
                    rec.update(notional=None,assessability='MECHANICS_NOT_ASSESSABLE',mechanics=mechanics)
                else:
                    rec.update(notional=notional,assessability='ASSESSABLE',mechanics=mechanics,minimum_lot_volume=lot)
            observations.append(rec)

    if hash_count!=1167: raise SystemExit(f'only checked {hash_count} candle hashes')
    if invalid_rows: raise SystemExit(f'found {invalid_rows} invalid retained source rows; investigate, do not repair')
    category_counts=dict(sorted(Counter(x['category'] for x in observations).items()))
    quote_counts=dict(sorted(Counter(x['quoteCoin'] for x in observations).items()))
    settle_counts=dict(sorted(Counter(x['settleCoin'] for x in observations).items()))
    if category_counts!={'crypto':776,'equity':162,'commodity':22,'fx':6,'unclassified':201}: raise SystemExit(f'category reconstruction mismatch: {category_counts}')
    if quote_counts!={'USD':10,'USD1':21,'USDC':41,'USDT':1095}: raise SystemExit(f'quote count mismatch: {quote_counts}')
    n=len(observations); assess=[x for x in observations if x['assessability']=='ASSESSABLE']
    nonass=[x for x in observations if x['assessability']!='ASSESSABLE']
    def band(budget):
        feas=[x for x in assess if x['notional']<=budget]; over=[x for x in assess if x['notional']>budget]
        return {'budget_quote_units':budget,'feasible_count':len(feas),'feasible_pct_full_cohort':100*len(feas)/n,
                'over_budget_count':len(over),'over_budget_pct_full_cohort':100*len(over)/n,
                'nonassessable_count':len(nonass),'nonassessable_pct_full_cohort':100*len(nonass)/n,
                'materially_infeasible_count':len(over)+len(nonass),'materially_infeasible_pct_full_cohort':100*(len(over)+len(nonass))/n}
    bands={str(k):band(k) for k in (5,50)}
    by_cat={}
    for cat in sorted(category_counts):
        arr=[x for x in observations if x['category']==cat]; a=[x for x in arr if x['assessability']=='ASSESSABLE']
        by_cat[cat]={'cohort_count':len(arr),'assessable_count':len(a),'nonassessable_count':len(arr)-len(a),
          'feasible_at_5_count':sum(x['notional']<=5 for x in a),'over_5_count':sum(x['notional']>5 for x in a),
          'feasible_at_5_pct_full_category':100*sum(x['notional']<=5 for x in a)/len(arr),
          'feasible_at_50_count':sum(x['notional']<=50 for x in a),'over_50_count':sum(x['notional']>50 for x in a),
          'feasible_at_50_pct_full_category':100*sum(x['notional']<=50 for x in a)/len(arr)}
    by_quote={}
    for q in sorted(quote_counts):
        arr=[x for x in observations if x['quoteCoin']==q]; a=[x for x in arr if x['assessability']=='ASSESSABLE']
        by_quote[q]={'cohort_count':len(arr),'assessable_count':len(a),'nonassessable_count':len(arr)-len(a),
          'feasible_5_count':sum(x['notional']<=5 for x in a),'over_5_count':sum(x['notional']>5 for x in a),
          'feasible_50_count':sum(x['notional']<=50 for x in a),'over_50_count':sum(x['notional']>50 for x in a)}
    mechanics_counts=dict(sorted(Counter(x.get('mechanics') or 'NOT_ASSESSABLE' for x in observations).items()))
    reason_counts=dict(sorted(Counter(x['assessability'] for x in observations).items()))
    inv=[x for x in observations if x.get('mechanics')=='INVERSE_USD_QUOTED']
    if len(inv)!=10: raise SystemExit(f'expected 10 inverse USD coin-settled contracts, got {len(inv)}')

    valid=[x for x in assess if x['notional']>0]
    y=np.log(np.asarray([x['notional'] for x in valid],dtype=float))
    groups=np.asarray([x['quoteCoin'] for x in valid],dtype=object)
    labels=np.asarray([x['category'] for x in valid],dtype=object)
    quote_strata={q:sorted(set(labels[groups==q].tolist())) for q in sorted(set(groups.tolist()))}
    mutable=sum(int(np.sum(groups==q)) for q in quote_strata if len(quote_strata[q])>1)
    obs_rss, rank, ncol=ols_reduced_rss(y,groups,labels)
    perm={'status':'NOT_ESTIMABLE','reason':None,'statistic':'quote-demeaned category partial R-squared','n':len(valid),
          'permutations':N_PERM,'seed':SEED,'category_levels':sorted(set(labels.tolist())),
          'quote_strata_category_levels':quote_strata,'mutable_observations':mutable}
    if obs_rss is None:
        perm['reason']=f'category design rank deficient after quoteCoin demeaning ({rank}/{ncol})'
    elif mutable==0:
        perm['reason']='no within-quoteCoin category variation available for permutation'
    else:
        y0=y.copy()
        for q in sorted(set(groups.tolist())):
            ii=np.where(groups==q)[0]; y0[ii]-=y0[ii].mean()
        rss0=float(y0@y0); observed=(rss0-obs_rss)/rss0 if rss0>0 else 0.0
        rng=np.random.default_rng(SEED); ge=0
        idx_by_q={q:np.where(groups==q)[0] for q in sorted(set(groups.tolist()))}
        for _ in range(N_PERM):
            permuted=labels.copy()
            for q,ii in idx_by_q.items():
                if len(ii)>1 and len(set(labels[ii].tolist()))>1: permuted[ii]=rng.permutation(permuted[ii])
            rss,_,_=ols_reduced_rss(y,groups,permuted)
            if rss is not None and (rss0-rss)/rss0>=observed-1e-14: ge+=1
        perm.update({'status':'COMPLETED','quote_only_rss':rss0,'category_partial_r2':observed,
                     'permutation_p_value':(ge+1)/(N_PERM+1),'ge_count':ge})

    def dist(arr):
        vals=np.asarray([x['notional'] for x in arr if x['assessability']=='ASSESSABLE'],dtype=float)
        if not len(vals): return {'assessable_n':0}
        return {'assessable_n':int(len(vals)),'min':float(vals.min()),'p25':float(np.quantile(vals,.25)),
          'median':float(np.median(vals)),'p75':float(np.quantile(vals,.75)),'p90':float(np.quantile(vals,.90)),'max':float(vals.max())}
    by_settlement={}
    for settle in sorted(set(x['settleCoin'] for x in observations)):
        arr=[x for x in observations if x['settleCoin']==settle]
        by_settlement[settle]={'cohort_count':len(arr),'assessable_count':sum(x['assessability']=='ASSESSABLE' for x in arr),**dist(arr)}
    by_category_dist={cat:{'cohort_count':category_counts[cat],**dist([x for x in observations if x['category']==cat])} for cat in sorted(category_counts)}
    by_quote_dist={q:{'cohort_count':quote_counts[q],**dist([x for x in observations if x['quoteCoin']==q])} for q in sorted(quote_counts)}
    cross_groups={}
    for key in sorted(set((x['category'],x['quoteCoin'],x['settleCoin']) for x in observations)):
        cat,quote,settle=key; arr=[x for x in observations if (x['category'],x['quoteCoin'],x['settleCoin'])==key]
        cross_groups['|'.join(key)]={'cohort_count':len(arr),'assessable_count':sum(x['assessability']=='ASSESSABLE' for x in arr),
          'feasible_at_5_count':sum(x['assessability']=='ASSESSABLE' and x['notional']<=5 for x in arr),
          'over_5_count':sum(x['assessability']=='ASSESSABLE' and x['notional']>5 for x in arr),**dist(arr)}
    summary={'schema_version':1,'experiment_id':'20261213-minimum-order-notional-feasibility',
      'source':{'run_id':EXPECTED_RUN,'artifact_id':EXPECTED_ARTIFACT,'archive_sha256':actual,'zip_crc':'PASS','coverage_sha256':sha(coverage_bytes),'coverage_manifest_sha256':expected_cov_sha},
      'cohort':{'catalogue_records':len(catalogue),'eligible_active_cross_margin':n,'eligible_hashes_verified':hash_count,
        'category_counts':category_counts,'quote_coin_counts':quote_counts,'settlement_coin_counts':settle_counts,
        'candle_rows_in_cohort':row_count,'symbols_with_internal_gaps':gap_symbols,'symbols_with_zero_candle_rows':empty_symbols,
        'source_quarantined_rows':sum(int(x['quarantined_rows']) for x in observations),'invalid_retained_rows':invalid_rows,
        'price_not_ready_symbols':sum(x['price_status']!='PRICE_READY' for x in observations),'cutoff_bar_open_utc':'2026-12-07T00:00:00Z'},
      'mechanics_counts':mechanics_counts,'assessability_reason_counts':reason_counts,
      'minimum_lot_notional':{'all_assessable_count':len(assess),'min':min(x['notional'] for x in assess),
        'p25':float(np.quantile([x['notional'] for x in assess],.25)),'median':float(np.median([x['notional'] for x in assess])),
        'p75':float(np.quantile([x['notional'] for x in assess],.75)),'p90':float(np.quantile([x['notional'] for x in assess],.90)),
        'max':max(x['notional'] for x in assess)},
      'budget_scenarios':bands,'by_category':by_cat,'by_quote_coin':by_quote,
      'notional_distribution_by_category':by_category_dist,'notional_distribution_by_quote_coin':by_quote_dist,
      'notional_distribution_by_settlement_coin':by_settlement,'category_quote_settlement_cells':cross_groups,
      'inverse_usd_coin_settled':{'count':len(inv),'symbols':sorted(x['symbol'] for x in inv),'notionals':{x['symbol']:x['notional'] for x in inv}},
      'secondary_category_heterogeneity':perm,
      'decision_rule':{'advance_if_infeasible_pct_at_5_ge_10_and_10x_budget_improves_feasibility':True,
        'observed_infeasible_at_5_pct':bands['5']['materially_infeasible_pct_full_cohort'],
        'observed_infeasible_at_50_pct':bands['50']['materially_infeasible_pct_full_cohort'],
        'tenfold_budget_improvement_percentage_points':bands['5']['materially_infeasible_pct_full_cohort']-bands['50']['materially_infeasible_pct_full_cohort']},
      'claims':{'claim_class':'current_snapshot_operational_feasibility_diagnostic_only','source_acceptance':'NOT_ESTABLISHED',
        'historical_universe_acceptance':'NOT_ESTABLISHED','validated_promotable_trading_alpha':'NONE_ESTABLISHED'}}
    summary['decision_rule']['disposition']='TEST_COMPLETED_REJECT' if (bands['5']['materially_infeasible_pct_full_cohort'] < 10 or bands['50']['materially_infeasible_pct_full_cohort'] >= bands['5']['materially_infeasible_pct_full_cohort']) else 'TEST_COMPLETED_ADVANCE'
    (outdir/'results.json').write_text(json.dumps(summary,indent=2,sort_keys=True)+'\n')
    rows=sorted(observations,key=lambda x:x['symbol'])
    with (outdir/'contract_level.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    print(json.dumps(summary,indent=2))

if __name__=='__main__': main()
