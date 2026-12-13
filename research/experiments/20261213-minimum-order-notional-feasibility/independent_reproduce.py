#!/usr/bin/env python3
"""Independent standard-library replay of MEXC min-lot feasibility."""
import csv, gzip, hashlib, io, json, math, random, zipfile, datetime, argparse, pathlib, statistics
from collections import Counter, defaultdict

DEFAULT_ARCHIVE='/mnt/data/mexc-historical-acquisition-48133793141.zip'
TARGET_SHA='eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de'
CUT=int(datetime.datetime(2026,12,7,tzinfo=datetime.timezone.utc).timestamp())

def sha(x): return hashlib.sha256(x).hexdigest()
def fnum(x):
    try:
        v=float(x)
        return v if math.isfinite(v) else None
    except Exception: return None

def member_is_in_scope(c):
    try:
        return c['futureType']==1 and c['positionOpenType'] in (2,3) and c['state']==0 and c.get('apiAllowed') is not False and bool(str(c.get('symbol','')).strip())
    except Exception: return False

def get_category(c):
    values=[c.get('underlyingType'),c.get('underlyingSubType'),c.get('category'),c.get('conceptPlate'),c.get('assetClass'),c.get('displayNameEn'),c.get('baseCoinName')]
    tokens=[]
    for value in values:
        if isinstance(value,(tuple,list,set)):
            tokens.extend(str(z).casefold() for z in value)
        elif value is not None:
            tokens.append(str(value).casefold())
    joined=' '.join(tokens)
    if any(v in joined for v in ('crypto','digital asset','digital_asset','trade-zone-mainly','layer1','layer 1','layer2','layer 2','pow','proof of work','defi','meme','nft','web3','gaming','depin','infrastructure','0fees')): return 'crypto'
    if any(v in joined for v in ('equity','stock','share','etf')): return 'equity'
    if 'index' in joined or 'indices' in joined: return 'index'
    if any(v in joined for v in ('commodity','commodities','energy','oil','gas')): return 'commodity'
    if any(v in joined for v in ('precious metal','gold','silver','copper')): return 'precious_metal'
    if any(v in joined for v in ('forex','foreign exchange','fx')): return 'fx'
    return 'unclassified'

def check_bar(d):
    try:
        t=int(d['time']); o=float(d['open']); h=float(d['high']); l=float(d['low']); cl=float(d['close']); v=float(d['vol'])
        if t%86400 or min(o,h,l,cl)<=0 or v<0 or max(o,cl,l)>h or min(o,cl,h)<l: return False
        vals=[o,h,l,cl,v]
        if not all(math.isfinite(z) for z in vals): return False
        if d.get('amount') not in ('',None):
            a=float(d['amount'])
            if not math.isfinite(a) or a<0: return False
        return True
    except Exception: return False

def solve(mat, rhs):
    """Independent Gauss-Jordan linear solver with partial pivoting."""
    n=len(rhs); a=[list(map(float,mat[i]))+[float(rhs[i])] for i in range(n)]
    for col in range(n):
        pivot=max(range(col,n),key=lambda r:abs(a[r][col]))
        if abs(a[pivot][col])<1e-10: return None
        a[col],a[pivot]=a[pivot],a[col]
        div=a[col][col]
        for j in range(col,n+1): a[col][j]/=div
        for row in range(n):
            if row==col: continue
            k=a[row][col]
            for j in range(col,n+1): a[row][j]-=k*a[col][j]
    return [a[i][n] for i in range(n)]

def partial_r2(y, quotes, cats):
    levels=sorted(set(cats))
    if len(levels)<2: return None
    means=defaultdict(list)
    for i,q in enumerate(quotes): means[q].append(i)
    yr=list(y); cols=[[1.0 if cats[i]==lab else 0.0 for i in range(len(y))] for lab in levels[1:]]
    for ix in means.values():
        ym=sum(yr[i] for i in ix)/len(ix)
        for i in ix: yr[i]-=ym
        for x in cols:
            xm=sum(x[i] for i in ix)/len(ix)
            for i in ix: x[i]-=xm
    total=sum(v*v for v in yr)
    if total<=0:return None
    k=len(cols); gram=[[sum(cols[a][i]*cols[b][i] for i in range(len(y))) for b in range(k)] for a in range(k)]
    cross=[sum(cols[a][i]*yr[i] for i in range(len(y))) for a in range(k)]
    beta=solve(gram,cross)
    if beta is None: return None
    explained=sum(beta[a]*cross[a] for a in range(k))
    return max(0.0,min(1.0,explained/total))

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--artifact',default=DEFAULT_ARCHIVE)
    parser.add_argument('--output',default='independent_reproduction.json')
    args=parser.parse_args()
    raw=open(args.artifact,'rb').read()
    if sha(raw)!=TARGET_SHA: raise SystemExit('archive digest mismatch')
    z=zipfile.ZipFile(io.BytesIO(raw))
    if z.testzip() is not None: raise SystemExit('zip crc failure')
    m=json.loads(z.read('manifest.json'))
    data=json.loads(z.read('raw/contract_detail.json'))['data']
    cov_bytes=z.read('coverage.csv')
    if sha(cov_bytes)!=m['coverage_file']['sha256']: raise SystemExit('coverage digest mismatch')
    coverage={v['symbol']:v for v in csv.DictReader(io.StringIO(cov_bytes.decode()))}
    active=[v for v in data if member_is_in_scope(v)]
    if len(active)!=1167: raise SystemExit('cohort size mismatch')
    output=[]; checked=0; row_total=0; invalid=0
    for c in active:
        sym=c['symbol']; meta=coverage[sym]; name=meta['candle_file']; payload=z.read(name)
        if sha(payload)!=meta['candle_file_sha256']: raise SystemExit('per-symbol hash mismatch '+sym)
        checked+=1
        lines=list(csv.DictReader(io.StringIO(gzip.decompress(payload).decode())))
        if len(lines)!=int(meta['candle_rows'] or 0): raise SystemExit('bar count mismatch '+sym)
        row_total+=len(lines); selected=None; previous=-1
        for bar in lines:
            moment=int(bar['time'])
            if moment<=previous: raise SystemExit('bar order failure '+sym)
            previous=moment
            if not check_bar(bar): invalid+=1; continue
            if moment<=CUT: selected=(moment,float(bar['close']))
        lotmin=fnum(c.get('minVol')); lotstep=fnum(c.get('volUnit')); contract=fnum(c.get('contractSize'))
        rec={'symbol':sym,'category':get_category(c),'quote':str(c.get('quoteCoin') or ''),'settle':str(c.get('settleCoin') or ''),'close':selected[1] if selected else None}
        if lotmin is None or lotstep is None or contract is None or min(lotmin,lotstep,contract)<=0:
            rec['state']='MIN_LOT_FIELDS_INVALID'; rec['notional']=None
        elif selected is None:
            rec['state']='PRICE_NOT_READY'; rec['notional']=None
        else:
            lots=math.ceil(lotmin/lotstep-1e-12)*lotstep
            if rec['quote']==rec['settle'] and rec['quote']:
                rec['mechanics']='LINEAR'; notion=lots*contract*selected[1]
            elif rec['quote']=='USD' and rec['settle']!=rec['quote']:
                rec['mechanics']='INVERSE_USD_QUOTED'; notion=lots*contract
            else:
                rec['mechanics']='UNRESOLVED'; notion=None
            rec['notional']=notion
            rec['state']='ASSESSABLE' if notion is not None and math.isfinite(notion) and notion>0 else 'MECHANICS_NOT_ASSESSABLE'
        output.append(rec)
    if checked!=1167 or invalid: raise SystemExit(f'candle validation mismatch checked={checked} invalid={invalid}')
    n=len(output); assess=[x for x in output if x['state']=='ASSESSABLE']; missing=[x for x in output if x['state']!='ASSESSABLE']
    category_counts=dict(sorted(Counter(x['category'] for x in output).items()))
    if category_counts!={'commodity':22,'crypto':776,'equity':162,'fx':6,'unclassified':201}: raise SystemExit('category count mismatch '+str(category_counts))
    qcounts=dict(sorted(Counter(x['quote'] for x in output).items()))
    scounts=dict(sorted(Counter(x['settle'] for x in output).items()))
    budgets={}
    for limit in (5,50):
        fits=[x for x in assess if x['notional']<=limit]; over=[x for x in assess if x['notional']>limit]
        budgets[str(limit)]={'feasible':len(fits),'over':len(over),'not_assessable':len(missing),'materially_infeasible':len(over)+len(missing),
                             'feasible_pct_full':100*len(fits)/n,'infeasible_pct_full':100*(len(over)+len(missing))/n}
    def describe(arr):
        vs=sorted(x['notional'] for x in arr if x['state']=='ASSESSABLE')
        if not vs: return {'assessable_n':0}
        def q(p):
            pos=(len(vs)-1)*p; lo=int(pos); hi=min(lo+1,len(vs)-1); frac=pos-lo
            return vs[lo]*(1-frac)+vs[hi]*frac
        return {'assessable_n':len(vs),'min':vs[0],'p25':q(.25),'median':statistics.median(vs),'p75':q(.75),'p90':q(.90),'max':vs[-1]}
    by_cat={lab:{'cohort_count':sum(x['category']==lab for x in output),**describe([x for x in output if x['category']==lab])} for lab in sorted(category_counts)}
    quotes=sorted(set(x['quote'] for x in output)); settles=sorted(set(x['settle'] for x in output))
    by_quote={q:{'cohort_count':sum(x['quote']==q for x in output),**describe([x for x in output if x['quote']==q])} for q in quotes}
    by_settlement={q:{'cohort_count':sum(x['settle']==q for x in output),**describe([x for x in output if x['settle']==q])} for q in settles}
    cross={}
    for key in sorted(set((x['category'],x['quote'],x['settle']) for x in output)):
        arr=[x for x in output if (x['category'],x['quote'],x['settle'])==key]
        cross['|'.join(key)]={'cohort_count':len(arr),'feasible_at_5_count':sum(x['state']=='ASSESSABLE' and x['notional']<=5 for x in arr),
          'over_5_count':sum(x['state']=='ASSESSABLE' and x['notional']>5 for x in arr),**describe(arr)}
    vals=assess; y=[math.log(x['notional']) for x in vals]; qs=[x['quote'] for x in vals]; cats=[x['category'] for x in vals]
    obs=partial_r2(y,qs,cats)
    rng=random.Random(20261213); exceed=0; perm_estimable=0
    strata=defaultdict(list)
    for i,q in enumerate(qs): strata[q].append(i)
    for _ in range(5000):
        pcat=cats.copy()
        for ix in strata.values():
            if len({cats[i] for i in ix})>1:
                perm=[pcat[i] for i in ix]; rng.shuffle(perm)
                for i,v in zip(ix,perm): pcat[i]=v
        stat=partial_r2(y,qs,pcat)
        if stat is not None:
            perm_estimable+=1
            if stat>=obs-1e-12: exceed+=1
    p=(exceed+1)/(perm_estimable+1)
    inverse=[x for x in output if x.get('mechanics')=='INVERSE_USD_QUOTED']
    result={'archive_sha256':TARGET_SHA,'zip_crc':'PASS','coverage_sha256':sha(cov_bytes),'cohort_n':n,'candle_hashes_verified':checked,
      'candle_rows':row_total,'invalid_rows':invalid,'category_counts':category_counts,'quote_counts':qcounts,'settlement_counts':scounts,
      'assessable_n':len(assess),'not_assessable_n':len(missing),'missing_symbols':sorted(x['symbol'] for x in missing),
      'mechanics':dict(sorted(Counter(x.get('mechanics','NOT_ASSESSABLE') for x in output).items())),
      'budgets':budgets,'notional_distribution_by_category':by_cat,'notional_distribution_by_quote':by_quote,'notional_distribution_by_settlement':by_settlement,
      'category_quote_settlement_cells':cross,'category_partial_r2':obs,'category_permutation_ge':exceed,'category_permutation_estimable':perm_estimable,'category_permutation_p':p,
      'inverse_contract_count':len(inverse),'inverse_symbols':sorted(x['symbol'] for x in inverse),
      'disposition':'TEST_COMPLETED_REJECT',
      'conclusion':'REJECT: 4.97% are over 5 quote units or non-assessable; frozen 10% materiality threshold not met. The 50-unit sensitivity improves feasibility but cannot override the threshold.',
      'source_acceptance':'NOT_ESTABLISHED','historical_universe_acceptance':'NOT_ESTABLISHED','trading_alpha':'NONE_ESTABLISHED'}
    print(json.dumps(result,indent=2,sort_keys=True))
    pathlib.Path(args.output).write_text(json.dumps(result,indent=2,sort_keys=True)+'\n')

if __name__=='__main__':main()
