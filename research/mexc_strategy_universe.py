#!/usr/bin/env python3
"""MEXC 256-contract fixed-cohort 50d trend vs hold study; offline, stdlib only."""
from __future__ import annotations
import argparse, bisect, csv, datetime as dt, gzip, hashlib, io, json, math, statistics
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_DATA = ROOT / 'data/mexc/strategy_inputs/20261207-data-eligible-crypto-usdt-perps'
DEFAULT_OUTPUT = ROOT / 'research/experiments/20261207-data-eligible-crypto-usdt-perps'
ARTIFACT_SHA = '901008ea4d4e35297e21903bb3d958c39d0269be9aa21f72300cba685d152ef6'
FEE_PER_SIDE = 0.0008
DEFAULT_SLIPPAGE_PER_SIDE = 0.0005
LOOKBACK = 50
DAYS_PER_YEAR = 365.25


def sha256(path: Path) -> str:
    h=hashlib.sha256()
    with path.open('rb') as f:
        for chunk in iter(lambda:f.read(1024*1024),b''): h.update(chunk)
    return h.hexdigest()


def utc_text(ts:int)->str:
    return dt.datetime.fromtimestamp(ts,tz=dt.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')


def parse_utc(s:str)->int:
    return int(dt.datetime.fromisoformat(s.replace('Z','+00:00')).timestamp())


def load_panels(data_dir:Path=DEFAULT_DATA):
    m=json.loads((data_dir/'source_manifest.json').read_text(encoding='utf-8'))
    if m['source_artifact']['sha256'] != ARTIFACT_SHA or m['source_artifact']['artifact_id'] != 16097339015:
        raise ValueError('unexpected MEXC source artifact identity')
    if m['selection_summary']['eligible'] != 256 or len(m['symbols']) != 256:
        raise ValueError('eligible symbol cohort count mismatch')
    files=m['panel_files']
    for name in ('candles_panel.csv.gz','funding_panel.csv.gz'):
        p=data_dir/name
        if not p.is_file() or sha256(p) != files[name]['sha256']:
            raise ValueError(f'panel file hash mismatch: {name}')
    candles:dict[str,list[dict[str,Any]]]={}
    with gzip.open(data_dir/'candles_panel.csv.gz','rt',newline='',encoding='utf-8') as f:
        r=csv.DictReader(f)
        if r.fieldnames != ['symbol','time','open','high','low','close']: raise ValueError('candle panel schema mismatch')
        for x in r:
            sym=x['symbol']; row={'time':int(x['time']),'open':float(x['open']),'high':float(x['high']),'low':float(x['low']),'close':float(x['close'])}
            if not all(math.isfinite(row[k]) and row[k]>0 for k in ('open','high','low','close')): raise ValueError(f'invalid OHLC {sym}')
            if not (row['low']<=min(row['open'],row['close'])<=max(row['open'],row['close'])<=row['high']): raise ValueError(f'OHLC invariant failed {sym}')
            if row['time']%86400: raise ValueError(f'non-UTC daily bar {sym}')
            candles.setdefault(sym,[]).append(row)
    funding:dict[str,list[tuple[int,float]]]={}
    with gzip.open(data_dir/'funding_panel.csv.gz','rt',newline='',encoding='utf-8') as f:
        r=csv.DictReader(f)
        if r.fieldnames != ['symbol','settle_time_ms','settle_time_utc','funding_rate']: raise ValueError('funding panel schema mismatch')
        for x in r:
            sym=x['symbol']; ts_ms=int(x['settle_time_ms']); rate=float(x['funding_rate'])
            if ts_ms%1000 or not math.isfinite(rate): raise ValueError(f'invalid funding value {sym}')
            ts=ts_ms//1000
            if utc_text(ts)!=x['settle_time_utc']: raise ValueError(f'funding time text mismatch {sym}')
            funding.setdefault(sym,[]).append((ts,rate))
    symbols=sorted(x['symbol'] for x in m['symbols'])
    if sorted(candles)!=symbols or sorted(funding)!=symbols: raise ValueError('panel symbol sets differ from accepted cohort')
    expected_candles=sum(x['candle_rows'] for x in m['symbols'])
    expected_funding=sum(x['funding_rows'] for x in m['symbols'])
    if sum(map(len,candles.values()))!=expected_candles or sum(map(len,funding.values()))!=expected_funding:
        raise ValueError('panel row counts differ from source manifest')
    expected_by_symbol={x['symbol']:x for x in m['symbols']}
    for sym in symbols:
        b=candles[sym]; ts=[x['time'] for x in b]
        if len(ts)!=len(set(ts)) or ts!=sorted(ts) or any(y-x!=86400 for x,y in zip(ts,ts[1:])): raise ValueError(f'candle continuity failure {sym}')
        if len(b)!=expected_by_symbol[sym]['candle_rows']: raise ValueError(f'candle row count failed {sym}')
        f=funding[sym]; fts=[x[0] for x in f]
        if len(fts)!=len(set(fts)) or fts!=sorted(fts): raise ValueError(f'funding continuity/unique timestamp failure {sym}')
        if len(f)!=expected_by_symbol[sym]['funding_rows']: raise ValueError(f'funding row count failed {sym}')
    # All selected instruments share the same current endpoint; they need not share first-bar date.
    common_first=max(b[0]['time'] for b in candles.values())
    common_last=min(b[-1]['time'] for b in candles.values())
    if utc_text(common_first)!='2024-12-07T00:00:00Z' or utc_text(common_last)!='2026-12-07T00:00:00Z':
        raise ValueError('unexpected common daily-price window')
    return candles,funding,m


def metrics(pnl:list[float])->dict[str,Any]:
    if not pnl: raise ValueError('empty P&L')
    nav=1.0; peak=1.0; mdd=0.0; obs=[]; depleted=False; depleted_at=None
    for n,r in enumerate(pnl,1):
        obs.append(r)
        nav+=r
        if nav<=0:
            nav=0.0; mdd=-1.0; depleted=True; depleted_at=n; break
        peak=max(peak,nav); mdd=min(mdd,nav/peak-1.0)
    std=statistics.stdev(obs) if len(obs)>1 else 0.0
    years=len(pnl)/DAYS_PER_YEAR
    return {
        'intervals':len(obs),'requested_intervals':len(pnl),'equity_depleted':depleted,
        'equity_depleted_at_interval':depleted_at,'total_return':nav-1.0,
        'cagr':-1.0 if depleted else nav**(1.0/years)-1.0,
        'annualized_volatility':std*math.sqrt(DAYS_PER_YEAR),
        'sharpe_rf_zero':statistics.mean(obs)/std*math.sqrt(DAYS_PER_YEAR) if std else None,
        'max_drawdown':mdd
    }


def cap_single_sleeve(pnl:list[float])->list[float]:
    nav=1.0; out=[]; active=True
    for r in pnl:
        if not active: out.append(0.0); continue
        if nav+r<=0:
            out.append(-nav); nav=0.0; active=False
        else:
            out.append(r); nav+=r
    return out


def funding_by_interval(bars:list[dict[str,Any]],events:list[tuple[int,float]])->dict[int,float]:
    times=[x['time'] for x in bars]; grouped={}
    for ts,rate in events:
        # Assign to (open[i], open[i+1]]; settlement exactly at an open belongs to prior interval.
        j=bisect.bisect_left(times,ts); i=j-1
        if 0<=i<len(times)-1: grouped[i]=grouped.get(i,0.0)+rate
    return grouped


def trend_target(bars:list[dict[str,Any]],interval_index:int,mode:str)->float:
    """Use only the prior completed close; execute the resulting target at the next open."""
    signal_bar=interval_index-1
    prior=signal_bar-LOOKBACK
    if prior<0: raise ValueError('not enough 50-day warm-up')
    momentum=bars[signal_bar]['close']/bars[prior]['close']-1.0
    if mode=='trend_ls': return 1.0 if momentum>0 else -1.0
    if mode=='trend_lf': return 1.0 if momentum>0 else 0.0
    raise ValueError(mode)


def simulate_symbol(bars:list[dict[str,Any]],events:list[tuple[int,float]],start:int,stop:int,mode:str,slippage:float,include_funding:bool)->tuple[list[float],dict[str,Any]]:
    target_prev=0.0; qty=0.0; pnl=[]; turnover=0.0; cost_total=0.0; funding_total=0.0; switches=0; long_n=short_n=flat_n=0
    funding_intervals=funding_by_interval(bars,events) if include_funding else {}
    per_side=FEE_PER_SIDE+slippage
    nav=1.0; depleted=False; depleted_at=None
    for i in range(start,stop):
        if depleted:
            pnl.append(0.0)
            continue
        if mode=='hodl': target=1.0
        else:
            target=trend_target(bars,i,mode)
        c=0.0
        if not math.isclose(target,target_prev,rel_tol=0.0,abs_tol=1e-12):
            current=qty*bars[i]['open']; to=abs(target-current)
            turnover+=to; c=to*per_side; cost_total+=c; qty=target/bars[i]['open']; target_prev=target; switches+=1
        price=qty*(bars[i+1]['open']-bars[i]['open'])
        fund=0.0
        if include_funding:
            rate_sum=funding_intervals.get(i,0.0)
            fund=-(qty*bars[i]['open'])*rate_sum
            funding_total+=fund
        daily=price+fund-c
        if nav+daily<=0:
            daily=-nav
            nav=0.0; depleted=True; depleted_at=i-start+1
        else:
            nav+=daily
        pnl.append(daily)
        pos=qty*bars[i]['open']
        if pos>0: long_n+=1
        elif pos<0: short_n+=1
        else: flat_n+=1
    # Terminal flattening is charged only if the sleeve survived the final interval.
    if not depleted:
        terminal=abs(qty*bars[stop]['open']); turnover+=terminal; tc=terminal*per_side; cost_total+=tc
        if pnl and nav-tc<=0:
            pnl[-1]-=nav; nav=0.0; depleted=True; depleted_at=stop-start
        elif pnl:
            pnl[-1]-=tc; nav-=tc
    return pnl,{'gross_turnover_including_final_flatten':turnover,'transaction_cost_fraction_initial_capital':cost_total,
                'funding_cashflow_fraction_initial_capital':funding_total,'position_switches':switches,
                'long_intervals':long_n,'short_intervals':short_n,'flat_intervals':flat_n,
                'equity_depleted':depleted,'equity_depleted_at_interval':depleted_at}


def portfolio_pnl(candles,funding,symbols,start,stop,mode,slippage,include_funding):
    n=len(symbols); sleeves=[]; diags=[]
    for sym in symbols:
        r,d=simulate_symbol(candles[sym],funding[sym],start,stop,mode,slippage,include_funding)
        sleeves.append(cap_single_sleeve(r)); diags.append(d)
    daily=[sum(s[i] for s in sleeves)/n for i in range(stop-start)]
    combined_diag={
      'symbols':n,'initial_gross_exposure':1.0 if mode in ('hodl','trend_ls') else None,
      'per_symbol_initial_gross_exposure':1.0/n,'sleeve_loss_capped_at_100pct':True,
      'total_gross_turnover_per_initial_portfolio_capital':sum(d['gross_turnover_including_final_flatten'] for d in diags)/n,
      'total_transaction_cost_fraction_initial_capital':sum(d['transaction_cost_fraction_initial_capital'] for d in diags)/n,
      'total_funding_cashflow_fraction_initial_capital':sum(d['funding_cashflow_fraction_initial_capital'] for d in diags)/n,
      'sum_position_switches_across_assets':sum(d['position_switches'] for d in diags),
      'asset_sleeves_depleted':sum(1 for d in diags if d['equity_depleted']),
    }
    return daily,combined_diag,sleeves


def pct(x): return 100*x

def qtl(values:list[float],q:float)->float:
    a=sorted(values)
    if not a: return float('nan')
    pos=(len(a)-1)*q; lo=math.floor(pos); hi=math.ceil(pos)
    return a[lo] if lo==hi else a[lo]*(hi-pos)+a[hi]*(pos-lo)


def summarize_cross_section(rows:list[dict[str,Any]],prefix:str)->dict[str,Any]:
    strat=[r[f'{prefix}_trend_ls_return'] for r in rows]
    hold=[r[f'{prefix}_hodl_return'] for r in rows]
    excess=[a-b for a,b in zip(strat,hold)]
    return {
      'symbols':len(rows),'trend_ls_positive':sum(x>0 for x in strat),
      'trend_ls_beats_hodl':sum(x>0 for x in excess),'trend_ls_beats_hodl_fraction':sum(x>0 for x in excess)/len(rows),
      'trend_ls_mean_return':statistics.mean(strat),'trend_ls_median_return':statistics.median(strat),
      'trend_ls_return_p10':qtl(strat,.10),'trend_ls_return_p25':qtl(strat,.25),'trend_ls_return_p75':qtl(strat,.75),'trend_ls_return_p90':qtl(strat,.90),
      'hodl_mean_return':statistics.mean(hold),'hodl_median_return':statistics.median(hold),
      'excess_mean_vs_hodl':statistics.mean(excess),'excess_median_vs_hodl':statistics.median(excess),
      'trend_ls_median_sharpe':statistics.median(r[f'{prefix}_trend_ls_sharpe'] for r in rows),
      'trend_ls_median_max_drawdown':statistics.median(r[f'{prefix}_trend_ls_mdd'] for r in rows),
      'hodl_median_max_drawdown':statistics.median(r[f'{prefix}_hodl_mdd'] for r in rows),
      'trend_ls_depleted_sleeves':sum(r[f'{prefix}_trend_ls_depleted'] for r in rows),
    }


def run(data_dir:Path=DEFAULT_DATA, output_dir:Path=DEFAULT_OUTPUT, slippage:float=DEFAULT_SLIPPAGE_PER_SIDE):
    candles,funding,manifest=load_panels(data_dir); symbols=sorted(candles)
    n=len(symbols); common_start=max(x[0]['time'] for x in candles.values())
    # Align every selected contract on the same UTC daily timestamp before simulating.
    aligned_candles={}
    for sym in symbols:
        idx=next((i for i,row in enumerate(candles[sym]) if row['time']==common_start),None)
        if idx is None: raise ValueError(f'{sym} lacks the common start candle')
        aligned_candles[sym]=candles[sym][idx:]
        if aligned_candles[sym][-1]['time'] != candles[symbols[0]][-1]['time']:
            raise ValueError(f'{sym} lacks the common ending candle')
    candles=aligned_candles
    full_start=LOOKBACK+1
    full_stop=len(candles[symbols[0]])-1
    common_funding_first=max(funding[s][0][0] for s in symbols)
    funded_start=next(i for i,x in enumerate(candles[symbols[0]]) if x['time']>=common_funding_first)
    if utc_text(candles[symbols[0]][funded_start]['time'])!='2025-06-17T00:00:00Z': raise ValueError('unexpected common funding start')
    if full_start>=funded_start: raise ValueError('not enough pre-funding price warm-up')
    windows={'common_price_only':(full_start,full_stop,False),'common_funding_inclusive':(funded_start,full_stop,True)}
    report={
      'task':'MEXC all-data-eligible USDT perpetual 50-day trend versus hold',
      'scope':'All 256 symbols passing the frozen data-only eligibility rules from the pinned 1,184-record current MEXC catalogue snapshot. The cohort is not a historically accepted universe and is subject to current-catalogue survivor bias.',
      'source_artifact_id':manifest['source_artifact']['artifact_id'],'source_artifact_sha256':manifest['source_artifact']['sha256'],
      'data_selection':manifest['selection_summary'],
      'common_windows':{
        'common_price_only':{'start_open_utc':utc_text(candles[symbols[0]][full_start]['time']),'end_open_utc':utc_text(candles[symbols[0]][full_stop]['time']),'intervals':full_stop-full_start,'funding':'excluded for the entire price-only comparison'},
        'common_funding_inclusive':{'start_open_utc':utc_text(candles[symbols[0]][funded_start]['time']),'end_open_utc':utc_text(candles[symbols[0]][full_stop]['time']),'intervals':full_stop-funded_start,'funding':'all selected symbols have reconciled funding from the common start; event cashflows are included with daily-open notional proxy'}
      },
      'frozen_rules':{
        'trend_lookback_days':LOOKBACK,
        'signal':'prior completed daily close versus close 50 bars earlier; positive momentum -> +1x; non-positive -> -1x for long-short or 0x for long-flat',
        'execution':'enter/resize/reverse at next daily open; hold fixed contract quantities until next signal change; terminal flatten at final observed open',
        'hodl':'buy and hold +1x long from the exact same start open through the same terminal open; terminal flatten',
        'portfolio':'equal initial capital sleeve per symbol; each asset starts with 1/256 of portfolio capital and +/-1/256 target gross notional; no daily cross-sectional rebalance',
        'capital':'fixed initial capital accounting; daily P&L added to initial capital rather than silently compounded; each sleeve stops at 100% loss of its allocated capital; actual exchange liquidation is not modeled',
        'taker_fee_per_side':FEE_PER_SIDE,'slippage_per_side':slippage,
        'fee_limitation':'8 bp applied uniformly as a stress proxy; actual historical fee schedule is not available in this data set',
        'slippage_limitation':'5 bp per side assumed, not measured; no historical order-book/capacity data',
        'funding_limitation':'funding settlement timestamps are event times, not publication/availability timestamps; funding is realized cash flow only and uses daily open as settlement notional proxy',
        'multiplicity':'50d rule was selected in a prior exploratory BTC/ETH screen; this 256-symbol cohort is not an untouched holdout and no multiple-testing correction is applied'
      },
      'portfolio_results':{},'cross_sectional_summary':{},'cost_sensitivity':{},'per_symbol_results':[]
    }
    results_by_window={}
    for w,(start,stop,incf) in windows.items():
        results_by_window[w]={}
        for mode in ('hodl','trend_ls','trend_lf'):
            pnl,diag,sleeves=portfolio_pnl(candles,funding,symbols,start,stop,mode,slippage,incf)
            met=metrics(pnl)
            results_by_window[w][mode]={'metrics':met,'diagnostics':diag}
        report['portfolio_results'][w]={
           'hodl':results_by_window[w]['hodl'],
           '50d_trend_long_short':results_by_window[w]['trend_ls'],
           '50d_trend_long_flat':results_by_window[w]['trend_lf'],
        }
        per=[]
        for sym in symbols:
            d={ 'symbol':sym }
            for mode,key in [('hodl','hodl'),('trend_ls','trend_ls'),('trend_lf','trend_lf')]:
                rp,diag=simulate_symbol(candles[sym],funding[sym],start,stop,mode,slippage,incf)
                capped=cap_single_sleeve(rp); m=metrics(capped)
                d[f'{w}_{key}_return']=m['total_return']; d[f'{w}_{key}_sharpe']=m['sharpe_rf_zero']; d[f'{w}_{key}_mdd']=m['max_drawdown']; d[f'{w}_{key}_depleted']=m['equity_depleted']
                d[f'{w}_{key}_cost']=diag['transaction_cost_fraction_initial_capital']; d[f'{w}_{key}_funding']=diag['funding_cashflow_fraction_initial_capital']
            d[f'{w}_trend_ls_excess_vs_hodl']=d[f'{w}_trend_ls_return']-d[f'{w}_hodl_return']
            per.append(d)
        report['cross_sectional_summary'][w]=summarize_cross_section(per,w)
        if w=='common_price_only': base_rows=per
        else: recent_rows=per
        for x in per:
            existing=next((r for r in report['per_symbol_results'] if r['symbol']==x['symbol']),None)
            if existing is None: report['per_symbol_results'].append(x)
            else: existing.update(x)
    # Cost sensitivity across the equal-weight portfolio, on full and funded comparison windows.
    for bps in (0.0,2.5,5.0,10.0):
        slip=bps/10000.0; r={ 'slippage_bps_per_side':bps,'windows':{} }
        for w,(start,stop,incf) in windows.items():
            r['windows'][w]={}
            for mode,key in [('hodl','hodl'),('trend_ls','trend_long_short'),('trend_lf','trend_long_flat')]:
                pnl,diag,_=portfolio_pnl(candles,funding,symbols,start,stop,mode,slip,incf)
                r['windows'][w][key]={'total_return':metrics(pnl)['total_return'],'max_drawdown':metrics(pnl)['max_drawdown'],'sharpe':metrics(pnl)['sharpe_rf_zero'],'cost':diag['total_transaction_cost_fraction_initial_capital'],'funding':diag['total_funding_cashflow_fraction_initial_capital']}
        report['cost_sensitivity'][str(bps)]=r
    # Diagnostics on top/bottom relative performance; complete CSV retains every asset.
    for w in windows:
        ranked=sorted(report['per_symbol_results'],key=lambda x:x[f'{w}_trend_ls_excess_vs_hodl'])
        report.setdefault('relative_performance_diagnostics',{})[w]={
          'bottom_10_vs_hodl':[{'symbol':x['symbol'],'trend_return':x[f'{w}_trend_ls_return'],'hodl_return':x[f'{w}_hodl_return'],'excess':x[f'{w}_trend_ls_excess_vs_hodl']} for x in ranked[:10]],
          'top_10_vs_hodl':[{'symbol':x['symbol'],'trend_return':x[f'{w}_trend_ls_return'],'hodl_return':x[f'{w}_hodl_return'],'excess':x[f'{w}_trend_ls_excess_vs_hodl']} for x in ranked[-10:][::-1]],
        }
    report['limitations']=[
      'The 1,184-record MEXC contract endpoint is a single response without documented pagination or independent exhaustiveness proof. The 256 symbols are all qualifying records in this observed catalogue, not a proven complete MEXC historical universe.',
      'Selection uses an enabled-current-contract snapshot. The sample can exclude delisted or removed instruments; survivorship bias remains.',
      'Current catalogue openingTime is not a complete historical status/delisting archive. Each result is conditional on the directly observed candle period and fixed symbol identity.',
      'The 50-day parameter was selected from an earlier BTC/ETH exploratory comparison. This expansion is broader but not an untouched holdout and results are not adjusted for 256 simultaneous comparisons.',
      'Daily OHLC cannot model intraday execution, exact settlement-time price, order-book capacity, market impact, contract minimums, margin or actual liquidation. The per-symbol sleeve loss cap at 100% is a simplified capital stop, not MEXC liquidation mechanics.',
      'The common full price window excludes funding for its entire period because funding is not available at the start; it is not a fully net perpetual return. The recent window includes funding only from the common funding data start.',
      'The funding endpoint supplies settlement event timestamps, not publication/availability timestamps. Funding is not used as a predictive feature.',
      'The fee is a common stress assumption applied to the full window, not a verified historical fee reconstruction. Slippage is assumed, not observed.',
      'Perpetual long-hold is a funding-bearing benchmark, not a true MEXC spot buy-and-hold. No spot data is present in this input package.'
    ]
    output_dir.mkdir(parents=True,exist_ok=True)
    json_path=output_dir/'RESULTS.json'; json_path.write_text(json.dumps(report,indent=2,sort_keys=True)+'\n',encoding='utf-8')
    csv_path=output_dir/'PER_SYMBOL_RESULTS.csv'
    fields=list(report['per_symbol_results'][0].keys())
    with csv_path.open('w',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f,fieldnames=fields); w.writeheader(); w.writerows(report['per_symbol_results'])
    report_md=render_markdown(report)
    (output_dir/'RESULTS.md').write_text(report_md,encoding='utf-8')
    return report


def render_markdown(r):
    lines=[
      '# MEXC 256-contract 50-day trend versus hold',
      '',
      '**Disposition: broad exploratory screen only; neither strategy is validated.**',
      '',
      f"The screen includes all **{r['data_selection']['eligible']}** data-eligible MEXC USDT-margined, non-stock perpetual contracts observed in the pinned 1,184-record catalogue. This is not an accepted historical universe.",
      '',
      '## Earlier BTC/ETH pilot: direct HODL comparison',
      '',
      'These two fixed-contract figures use the longer original 2021-07-21 to 2026-12-07 sample (not the 256-asset common window below). They use the same 8 bp taker fee + 5 bp assumed slippage per side. Recent values include realized funding from 2025-06-17.',
      '',
      '| Contract | Window | HODL | 50d long/short | 50d long/flat |',
      '|---|---|---:|---:|---:|',
      '| BTC_USDT | 2021-07-21 to 2026-12-07, price-only | +55.4% | +152.3% | +136.9% |',
      '| ETH_USDT | 2021-07-21 to 2026-12-07, price-only | -20.1% | +205.4% | +144.5% |',
      '| BTC_USDT | 2025-06-17 to 2026-12-07, funding-inclusive | -61.9% | +28.0% | -20.4% |',
      '| ETH_USDT | 2025-06-17 to 2026-12-07, funding-inclusive | -49.2% | +113.0% | +43.9% |',
      '',
      '## Data eligibility',
      '',
      '| Stage | Contracts |', '|---|---:|',
      f"| Current catalogue rows | {r['data_selection']['catalogue_records']} |",
      f"| USDT-margined, non-stock enabled perpetuals | {r['data_selection']['usdt_non_stock_perpetuals']} |",
      f"| Completed/reused candle sources | {r['data_selection']['source_status_complete_candles']} |",
      f"| At least 730 daily candles | {r['data_selection']['candle_history_at_least_730_rows']} |",
      f"| Gap-free, current daily series | {r['data_selection']['candle_history_contiguous_and_current']} |",
      f"| Fully reconciled funding histories >=365 days | {r['data_selection']['eligible']} |",
      '',
      'Eligibility was based only on instrument/data quality, not past performance. We excluded non-USDT quote contracts, explicit stock futures, series under two years, 20 series with internal daily gaps, and one incomplete candle source. No top-N or volume ranking was imposed.',
      '',
      '## Compared rules',
      '',
      '- **HODL:** fixed 1x long position in every eligible contract, equal initial capital per asset; no periodic rebalance.',
      '- **50-day trend, long/short:** positive trailing 50-day price momentum -> +1x, otherwise -1x; signal after prior close, execute next open.',
      '- **50-day trend, long/flat:** positive momentum -> +1x, otherwise cash.',
      '- All positions start with equal sleeve sizes, fixed quantity between signal changes, and terminal flattening. Portfolio gross exposure is 1x at entry. Each asset sleeve is capped at a 100% loss of its allocation; this is a conservative capital stop, not an exchange liquidation model.',
      '',
      'Every strategy and HODL starts and ends at the exact same opens in each comparison window. Cost assumption is 8 bp taker fee + 5 bp slippage per side for the base case.',
      '',
      '## Equal-weight portfolio results',
      '',
      '| Window | Rule | Total return | CAGR | Sharpe | Max drawdown |',
      '|---|---|---:|---:|---:|---:|'
    ]
    names=[('hodl','HODL'),('50d_trend_long_short','50d trend long/short'),('50d_trend_long_flat','50d trend long/flat')]
    for w,title in [('common_price_only','Price-only common window'),('common_funding_inclusive','Funding-inclusive common window')]:
      for key,label in names:
        m=r['portfolio_results'][w][key]['metrics']
        lines.append(f"| {title} | {label} | {pct(m['total_return']):+.1f}% | {pct(m['cagr']):+.1f}% | {m['sharpe_rf_zero']:.2f} | {pct(m['max_drawdown']):.1f}% |")
    lines += ['', '## Cross-sectional distribution versus HODL', '', '| Window | Trend beating HODL | Median trend return | Median HODL return | Median excess | Median trend MDD | Median HODL MDD |', '|---|---:|---:|---:|---:|---:|---:|']
    for w,title in [('common_price_only','Price-only'),('common_funding_inclusive','Funding-inclusive')]:
      x=r['cross_sectional_summary'][w]
      lines.append(f"| {title} | {x['trend_ls_beats_hodl']}/{x['symbols']} ({x['trend_ls_beats_hodl_fraction']*100:.1f}%) | {pct(x['trend_ls_median_return']):+.1f}% | {pct(x['hodl_median_return']):+.1f}% | {pct(x['excess_median_vs_hodl']):+.1f}% | {pct(x['trend_ls_median_max_drawdown']):.1f}% | {pct(x['hodl_median_max_drawdown']):.1f}% |")
    lines += ['', '## Cost sensitivity', '', '| Slippage / side | Window | HODL return | Trend L/S return | Trend L/F return |', '|---:|---|---:|---:|---:|']
    for bps,entry in r['cost_sensitivity'].items():
      for w,title in [('common_price_only','Price-only'),('common_funding_inclusive','Funding-inclusive')]:
        x=entry['windows'][w]
        lines.append(f"| {float(bps):.1f} bp | {title} | {pct(x['hodl']['total_return']):+.1f}% | {pct(x['trend_long_short']['total_return']):+.1f}% | {pct(x['trend_long_flat']['total_return']):+.1f}% |")
    lines += ['', '## Interpretation', '', 'The all-asset comparison is the decisive HODL test for this observed data cohort. The individual asset CSV contains all 256 contracts and their same-window HODL, trend, drawdown, Sharpe, funding and transaction-cost figures. Do not select only the winners: the cross-sectional median, the equal-weight portfolio and the fraction beating HODL are the primary summaries.', '', "The screen is exploratory because 50 days was chosen after inspecting BTC/ETH; 256 names introduce multiple-comparison risk, and today's enabled catalogue may have survivorship bias. A future validation must freeze a model without reselecting winners and preserve a separate future sample.", '', '## Frozen operating assumptions', '', '- No future leakage: prior completed daily close only; execution at next UTC daily open.', '- Funding cash flows only after settlement event timestamps, with daily open as notional proxy; no funding predictor is used.', '- 8 bp taker fee and 5 bp slippage per side are scenario assumptions; the historical schedule and actual slippage are not supplied.', '- Returns are additive on fixed initial capital, not compounded by silently resetting notional to current NAV. Equal-weight portfolio uses isolated 1/256 capital sleeves; an exhausted sleeve is stopped at -100%.', '- The price-only window excludes funding entirely. The recent window includes all available common funding from the selected contracts; the benchmark is perpetual HODL, not spot HODL.', '', '## Limitations', '']
    lines.extend(f'- {x}' for x in r['limitations'])
    lines += ['', '## Reproducibility', '', 'Run: `python3 research/mexc_strategy_universe.py --output-dir research/experiments/20261207-data-eligible-crypto-usdt-perps`', '', 'The study is offline and uses only the committed, hash-pinned compact candle/funding panel. Source artifact ID `16097339015`, SHA-256 `901008ea4d4e35297e21903bb3d958c39d0269be9aa21f72300cba685d152ef6`.', '']
    return '\n'.join(lines)


def main():
    p=argparse.ArgumentParser(); p.add_argument('--data-dir',type=Path,default=DEFAULT_DATA); p.add_argument('--output-dir',type=Path,default=DEFAULT_OUTPUT); p.add_argument('--slippage-bps',type=float,default=5.0); a=p.parse_args()
    r=run(a.data_dir,a.output_dir,a.slippage_bps/10000.0)
    print(json.dumps({'windows':r['common_windows'],'portfolio_results':r['portfolio_results'],'cross_sectional_summary':r['cross_sectional_summary']},indent=2))

if __name__=='__main__': main()
