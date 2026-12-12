#!/usr/bin/env python3
"""Offline MEXC volatility-spell duration forecast test. Requires pandas + NumPy."""
from __future__ import annotations
import argparse, csv, gzip, hashlib, io, json, zipfile
from collections import Counter, defaultdict
from pathlib import Path
import numpy as np
import pandas as pd

ZIP_SHA = 'eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de'
RUN_ID = '48133793141'
ARTIFACT_ID = 16212166674
MIN_TRAIN = 100
MIN_OOS = 20
BOOTSTRAPS = 5000
BLOCK = 7
SEED = 20261212
TRAIN_START = '2021-01-21'
TRAIN_END = '2023-12-26'
OOS_START = '2024-01-01'
OOS_END = '2026-12-03'

def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()

def is_eligible(x: dict) -> bool:
    try:
        return (int(x.get('futureType', 0)) == 1 and int(x.get('positionOpenType', 0)) in (2, 3)
                and int(x.get('state', 0)) == 0 and x.get('apiAllowed') is not False
                and bool(str(x.get('symbol', '')).strip()))
    except (TypeError, ValueError):
        return False

def classify(x: dict) -> str:
    vals = [x.get(k) for k in ('underlyingType','underlyingSubType','category','conceptPlate','assetClass','displayNameEn','baseCoinName')]
    parts = []
    for value in vals:
        if value is None: continue
        if isinstance(value, (list, tuple, set)): parts.extend(str(v).lower() for v in value)
        else: parts.append(str(value).lower())
    s = ' '.join(parts)
    rules = (
        ('crypto', ('crypto','digital asset','digital_asset','trade-zone-mainly','layer1','layer 1','layer2','layer 2','pow','proof of work','defi','meme','nft','web3','gaming','depin','infrastructure','0fees')),
        ('equity', ('equity','stock','share','etf')),
        ('index', ('index','indices')),
        ('commodity', ('commodity','commodities','energy','oil','gas')),
        ('precious_metal', ('precious metal','gold','silver','copper')),
        ('fx', ('forex','foreign exchange','fx')),
    )
    for label, markers in rules:
        if any(m in s for m in markers): return label
    return 'unclassified'

def spell_age_from_rv5(rv5: np.ndarray, window: int = 126, quantile: float = 0.75) -> tuple[np.ndarray, np.ndarray]:
    """Strictly lagged rolling threshold; unavailable rows reset duration state."""
    s = pd.Series(rv5, dtype='float64')
    threshold = s.rolling(window=window, min_periods=window).quantile(quantile).shift(1).to_numpy()
    age = np.full(len(rv5), np.nan, dtype='float64')
    for i in range(len(rv5)):
        if not (np.isfinite(rv5[i]) and np.isfinite(threshold[i])):
            continue
        high = rv5[i] > threshold[i]
        if high:
            age[i] = age[i-1] + 1 if i > 0 and np.isfinite(age[i-1]) and age[i-1] > 0 else 1
        else:
            age[i] = 0
    return threshold, age

def make_symbol_frame(rows: list[dict[str, str]], symbol: str, category: str) -> pd.DataFrame:
    if not rows:
        return pd.DataFrame()
    f = pd.DataFrame(rows)
    f['time'] = pd.to_numeric(f['time'], errors='raise').astype('int64')
    for col in ('open','high','low','close'):
        f[col] = pd.to_numeric(f[col], errors='raise').astype('float64')
    f['vol'] = pd.to_numeric(f['vol'], errors='raise').astype('float64')
    if f['time'].duplicated().any():
        raise ValueError(f'{symbol}: duplicate candle timestamps')
    if not f['time'].is_monotonic_increasing:
        raise ValueError(f'{symbol}: source candles are not already time ordered')
    o, h, l, close = (f[c].to_numpy() for c in ('open','high','low','close'))
    if not (np.isfinite(o).all() and np.isfinite(h).all() and np.isfinite(l).all() and np.isfinite(close).all() and np.isfinite(f['vol'].to_numpy()).all()):
        raise ValueError(f'{symbol}: non-finite retained OHLCV row')
    if not ((o > 0).all() and (h > 0).all() and (l > 0).all() and (close > 0).all() and (f['vol'].to_numpy() >= 0).all()):
        raise ValueError(f'{symbol}: invalid retained OHLCV value')
    if not ((h >= np.maximum.reduce([o,l,close])).all() and (l <= np.minimum.reduce([o,h,close])).all()):
        raise ValueError(f'{symbol}: retained OHLC bounds invalid')
    times = f['time'].to_numpy()
    good_close = np.isfinite(close) & (close > 0)
    ret = np.full(len(f), np.nan, dtype='float64')
    consecutive = np.diff(times) == 86400
    pair_valid = good_close[1:] & good_close[:-1] & consecutive
    ret[1:][pair_valid] = np.log(close[1:][pair_valid] / close[:-1][pair_valid])
    r2 = ret * ret
    s = pd.Series(r2)
    rv1 = r2.copy()
    rv5 = s.rolling(5, min_periods=5).mean().to_numpy()
    rv22 = s.rolling(22, min_periods=22).mean().to_numpy()
    rv20sum = s.rolling(20, min_periods=20).sum().to_numpy()
    _, age = spell_age_from_rv5(rv5)
    future = pd.DataFrame({f'f{k}': s.shift(-k) for k in range(1, 6)})
    target = future.sum(axis=1, min_count=5).to_numpy()
    out = pd.DataFrame({
        'symbol': symbol, 'category': category, 'time': times,
        'rv1': rv1, 'rv5': rv5, 'rv22': rv22, 'rv20sum': rv20sum,
        'spell_age': age, 'target5': target,
    })
    out['date'] = pd.to_datetime(out['time'], unit='s', utc=True).dt.strftime('%Y-%m-%d')
    return out

def load_panel(zip_path: Path) -> tuple[pd.DataFrame, dict]:
    raw_zip = zip_path.read_bytes()
    actual = sha256(raw_zip)
    if actual != ZIP_SHA:
        raise ValueError(f'archive SHA mismatch: expected {ZIP_SHA}, got {actual}')
    with zipfile.ZipFile(io.BytesIO(raw_zip)) as z:
        bad = z.testzip()
        if bad: raise ValueError(f'ZIP CRC failure: {bad}')
        names = set(z.namelist())
        required = {'manifest.json','coverage.csv','raw/contract_detail.json'}
        if not required.issubset(names): raise ValueError(f'missing archive members: {required-names}')
        manifest = json.loads(z.read('manifest.json'))
        if str(manifest.get('run_id')) != RUN_ID or manifest.get('execution_status') != 'COMPLETED':
            raise ValueError('pinned source manifest mismatch')
        if manifest.get('source_acceptance') != 'NOT_ESTABLISHED' or manifest.get('historical_universe_acceptance') != 'NOT_ESTABLISHED':
            raise ValueError('unexpected source acceptance state; stop for review')
        catalogue = json.loads(z.read('raw/contract_detail.json'))
        if catalogue.get('success') is not True: raise ValueError('MEXC catalogue envelope unsuccessful')
        eligible = [x for x in catalogue['data'] if is_eligible(x)]
        if len(eligible) != 1167: raise ValueError(f'eligible cohort mismatch: {len(eligible)}')
        coverage = {x['symbol']: x for x in csv.DictReader(io.StringIO(z.read('coverage.csv').decode('utf-8')))}
        if len(coverage) != len(catalogue['data']):
            raise ValueError('coverage rows do not reconcile to source catalogue')
        frames = []
        missing_members = []
        candle_member_hash_failures = []
        quarantined_rows = 0
        for inst in eligible:
            symbol = str(inst['symbol'])
            category = classify(inst)
            member = f'candles/{symbol}.csv.gz'
            if member not in names:
                missing_members.append(symbol)
                continue
            payload = z.read(member)
            cov = coverage.get(symbol)
            if cov is None or sha256(payload) != cov.get('candle_file_sha256'):
                candle_member_hash_failures.append(symbol)
                continue
            quarantined_rows += int(cov.get('candle_quarantined_rows') or 0)
            try:
                content = gzip.decompress(payload).decode('utf-8')
                rows = list(csv.DictReader(io.StringIO(content)))
                if rows:
                    frames.append(make_symbol_frame(rows, symbol, category))
            except Exception as exc:
                raise ValueError(f'{symbol}: invalid retained candle member: {exc}') from exc
        if missing_members or candle_member_hash_failures:
            raise ValueError(f'missing candle members={missing_members[:8]}, hash failures={candle_member_hash_failures[:8]}')
        panel = pd.concat(frames, ignore_index=True) if frames else pd.DataFrame()
        eligible_coverage = [coverage[str(x['symbol'])] for x in eligible]
        coverage_summary = {
            'zero_candle_rows_symbols': sum(int(x.get('candle_rows') or 0) == 0 for x in eligible_coverage),
            'internal_gap_symbols': sum(int(x.get('candle_missing_internal_days') or 0) > 0 for x in eligible_coverage),
            'internal_missing_days': sum(int(x.get('candle_missing_internal_days') or 0) for x in eligible_coverage),
            'leading_gap_symbols': sum(int(x.get('candle_missing_leading_days_before_first_bar') or 0) > 0 for x in eligible_coverage),
            'leading_missing_days': sum(int(x.get('candle_missing_leading_days_before_first_bar') or 0) for x in eligible_coverage),
            'trailing_unobserved_symbols': sum(int(x.get('candle_unobserved_trailing_days_after_last_bar') or 0) > 0 for x in eligible_coverage),
            'trailing_unobserved_days': sum(int(x.get('candle_unobserved_trailing_days_after_last_bar') or 0) for x in eligible_coverage),
            'quarantined_symbols': sum(int(x.get('candle_quarantined_rows') or 0) > 0 for x in eligible_coverage),
            'quarantined_rows': sum(int(x.get('candle_quarantined_rows') or 0) for x in eligible_coverage),
        }
        source = {
            'run_id': RUN_ID, 'artifact_id': ARTIFACT_ID, 'zip_sha256': actual,
            'catalogue_records': len(catalogue['data']), 'eligible_instruments': len(eligible),
            'candle_files_loaded': len(frames), 'candle_rows': int(len(panel)),
            'quarantined_rows_reported': quarantined_rows,
            'category_counts': dict(sorted(Counter(classify(x) for x in eligible).items())),
            'quote_coin_counts': dict(sorted(Counter(str(x.get('quoteCoin') or '') for x in eligible).items())),
            'settle_coin_counts': dict(sorted(Counter(str(x.get('settleCoin') or '') for x in eligible).items())),
            'source_acceptance': manifest.get('source_acceptance'),
            'historical_universe_acceptance': manifest.get('historical_universe_acceptance'),
            'catalogue_pagination': manifest.get('catalogue_summary', {}).get('catalogue_pagination'),
            'coverage_summary': coverage_summary,
        }
        return panel, source

def fit_symbol(train: pd.DataFrame, oos: pd.DataFrame) -> tuple[list[tuple[str,int,str,float,float,float]], dict]:
    cols = ['rv1','rv5','rv22']
    x_train = np.column_stack([np.ones(len(train)), *[np.log(np.clip(train[c].to_numpy(), 1e-14, None)) for c in cols]])
    x_oos = np.column_stack([np.ones(len(oos)), *[np.log(np.clip(oos[c].to_numpy(), 1e-14, None)) for c in cols]])
    xa_train = np.column_stack([x_train, np.log1p(train['spell_age'].to_numpy())])
    xa_oos = np.column_stack([x_oos, np.log1p(oos['spell_age'].to_numpy())])
    y = np.log(np.clip(train['target5'].to_numpy(), 1e-14, None))
    cb, _, rank_b, sv_b = np.linalg.lstsq(x_train, y, rcond=None)
    ca, _, rank_a, sv_a = np.linalg.lstsq(xa_train, y, rcond=None)
    residual_b = y - x_train @ cb
    residual_a = y - xa_train @ ca
    with np.errstate(over='raise', invalid='raise'):
        smear_b = float(np.mean(np.exp(residual_b)))
        smear_a = float(np.mean(np.exp(residual_a)))
    if not (np.isfinite(smear_b) and smear_b > 0 and np.isfinite(smear_a) and smear_a > 0):
        raise ValueError(f'{train["symbol"].iloc[0]}: invalid smearing factor')
    pb = np.exp(np.clip(x_oos @ cb, -30, 10)) * smear_b
    pa = np.exp(np.clip(xa_oos @ ca, -30, 10)) * smear_a
    if not (np.isfinite(pb).all() and (pb > 0).all() and np.isfinite(pa).all() and (pa > 0).all()):
        raise ValueError(f'{train["symbol"].iloc[0]}: non-finite or non-positive forecasts')
    yy = np.clip(oos['target5'].to_numpy(), 1e-14, None)
    qb = yy / pb - np.log(yy / pb) - 1.0
    qa = yy / pa - np.log(yy / pa) - 1.0
    age_coefficient = float(ca[-1])
    sym = str(train['symbol'].iloc[0])
    records = [(sym, int(t), str(date), float(b), float(a), age_coefficient)
               for t, date, b, a in zip(oos['time'].to_numpy(), oos['date'].to_numpy(), qb, qa)]
    diagnostic = {
        'symbol': sym, 'baseline_rank': int(rank_b), 'baseline_columns': int(x_train.shape[1]),
        'baseline_singular_values': ';'.join(format(float(v), '.17g') for v in sv_b),
        'augmented_rank': int(rank_a), 'augmented_columns': int(xa_train.shape[1]),
        'augmented_singular_values': ';'.join(format(float(v), '.17g') for v in sv_a),
        'spell_age_coefficient': age_coefficient, 'smearing_baseline': smear_b, 'smearing_augmented': smear_a,
    }
    return records, diagnostic

def circular_bootstrap(diff: np.ndarray) -> tuple[float,float,float]:
    rng = np.random.default_rng(SEED)
    n = len(diff)
    boot = np.empty(BOOTSTRAPS, dtype='float64')
    for k in range(BOOTSTRAPS):
        ix = []
        while len(ix) < n:
            start = int(rng.integers(0, n))
            ix.extend((start + j) % n for j in range(BLOCK))
        boot[k] = float(np.mean(diff[np.asarray(ix[:n], dtype='int64')]))
    lo, hi = np.quantile(boot, [0.025, 0.975])
    return float(lo), float(hi), float(np.median(boot))

def run(zip_path: Path) -> dict:
    panel, source = load_panel(zip_path)
    panel = panel.replace([np.inf, -np.inf], np.nan)
    model_cols = ['rv1','rv5','rv22','spell_age','target5']
    panel = panel.dropna(subset=model_cols).copy()
    panel = panel[(panel['date'] >= TRAIN_START) & (panel['date'] <= OOS_END)]
    train_all = panel[(panel['date'] >= TRAIN_START) & (panel['date'] <= TRAIN_END)]
    oos_all = panel[(panel['date'] >= OOS_START) & (panel['date'] <= OOS_END)]
    eligible_symbols = []
    pre_counts = {}
    for sym, tr in train_all.groupby('symbol', sort=True):
        oo = oos_all[oos_all['symbol'] == sym]
        if len(tr) >= MIN_TRAIN and len(oo) >= MIN_OOS:
            eligible_symbols.append(sym)
            pre_counts[sym] = (len(tr), len(oo))
    if not eligible_symbols:
        raise ValueError('no model-ready instruments')
    records = []
    coef = {}
    model_diagnostics = []
    for sym in eligible_symbols:
        tr = train_all[train_all['symbol'] == sym]
        oo = oos_all[oos_all['symbol'] == sym]
        recs, diag = fit_symbol(tr, oo)
        records.extend(recs)
        coef[sym] = recs[0][5]
        model_diagnostics.append(diag)
    daily = defaultdict(lambda: [[], []])
    category_by_symbol = dict(panel[['symbol','category']].drop_duplicates().itertuples(index=False, name=None))
    for sym, time_s, date, qb, qa, _ in records:
        daily[date][0].append(qb)
        daily[date][1].append(qa)
    dates = sorted(daily)
    base_daily = np.array([np.mean(daily[d][0]) for d in dates], dtype='float64')
    aug_daily = np.array([np.mean(daily[d][1]) for d in dates], dtype='float64')
    diff = aug_daily - base_daily
    base = float(base_daily.mean())
    aug = float(aug_daily.mean())
    delta = aug - base
    lo, hi, boot_median = circular_bootstrap(diff)
    if aug < base and hi < 0: disposition = 'TEST_COMPLETED_ADVANCE'
    elif lo > 0: disposition = 'TEST_COMPLETED_REJECT'
    else: disposition = 'TEST_COMPLETED_INCONCLUSIVE'
    ready_cats = Counter(category_by_symbol[s] for s in eligible_symbols)
    train_n = sum(v[0] for v in pre_counts.values())
    oos_n = len(records)
    return {
        'experiment_id': '20261212-volatility-spell-duration-forward-rv',
        'disposition': disposition,
        'claim_class': 'FORECAST_DIAGNOSTIC_NOT_TRADING_ALPHA',
        'source': source,
        'design': {
            'hypothesis': 'spell duration of a high own-contract RV5 state improves next-five-session RV forecasts beyond HAR-RV levels',
            'threshold': '75th percentile of prior 126 consecutive valid RV5 observations, strictly excluding current date',
            'state': 'high iff RV5_t > lagged q75; age counts consecutive daily high observations incl current; valid non-high is zero; gaps/unavailable state reset age and require fresh 126-row threshold warm-up',
            'added_feature': 'log1p(spell_age)',
            'baseline': 'per-symbol OLS log(RV5_fwd) ~ intercept + log(RV1) + log(RV5) + log(RV22)',
            'augmented': 'baseline + log1p(spell_age)',
            'train_utc': [TRAIN_START, TRAIN_END], 'oos_utc': [OOS_START, OOS_END],
            'target': 'sum of next five consecutive daily squared close-to-close log returns',
            'minimum_training_observations_per_symbol': MIN_TRAIN,
            'minimum_oos_observations_per_symbol': MIN_OOS,
            'purge': 'last train decision 2023-12-26; its five forward returns end by 2023-12-31',
            'metric': 'date-first mean QLIKE; symbols equally weighted within date, dates equally weighted',
            'uncertainty': f'{BOOTSTRAPS} circular seven-OOS-date moving-block bootstrap draws; seed {SEED}',
            'retransformation': 'training residual exponential smearing; linear predictors clipped to [-30,10] before exponentiation',
        },
        'counts': {
            'eligible_symbols': source['eligible_instruments'], 'model_ready_symbols': len(eligible_symbols),
            'model_ready_category_counts': dict(sorted(ready_cats.items())),
            'training_observations': train_n, 'oos_observations': oos_n, 'oos_dates': len(dates),
            'training_symbols_meeting_minimum': len(eligible_symbols), 'oos_symbols': len({x[0] for x in records}),
            'minimum_train_rows': MIN_TRAIN, 'minimum_oos_rows': MIN_OOS,
        },
        'model_diagnostics': {
            'baseline_rank_counts': dict(sorted(Counter(str(x['baseline_rank']) for x in model_diagnostics).items())),
            'augmented_rank_counts': dict(sorted(Counter(str(x['augmented_rank']) for x in model_diagnostics).items())),
            'baseline_rank_deficient_symbols': [x['symbol'] for x in model_diagnostics if x['baseline_rank'] < x['baseline_columns']],
            'augmented_rank_deficient_symbols': [x['symbol'] for x in model_diagnostics if x['augmented_rank'] < x['augmented_columns']],
        },
        'metrics': {
            'baseline_mean_date_qlike': base, 'augmented_mean_date_qlike': aug,
            'augmented_minus_baseline': delta, 'relative_loss_change_pct': 100*(aug/base-1) if base else None,
            'bootstrap_95_interval_augmented_minus_baseline': [lo, hi], 'bootstrap_median': boot_median,
            'median_training_spell_age_coefficient': float(np.median(list(coef.values()))),
            'positive_training_spell_age_coefficient_share': float(np.mean(np.array(list(coef.values())) > 0)),
        },
        'limitations': [
            'Exploratory forecast diagnostic only; not trading alpha or causal evidence.',
            'Current-catalogue survivor cohort; historical listing/delisting universe and source acceptance remain NOT_ESTABLISHED.',
            'All 1,167 active cross-margin perpetuals retained at universe membership; 149 model-ready instruments may represent a narrow subset; report realized category counts.',
            'The daily OHLCV spell-age proxy is not a latent-state DDMS/HMM; fixed threshold/window is one frozen specification and must not be tuned post hoc.',
            'Funding is unused because settlement time does not establish publication availability.',
        ],
        'source_acceptance': 'NOT_ESTABLISHED',
        'historical_universe_acceptance': 'NOT_ESTABLISHED',
    }

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--zip', required=True, type=Path)
    ap.add_argument('--out', required=True, type=Path)
    ap.add_argument('--diagnostics', type=Path, default=None)
    args = ap.parse_args()
    result, diagnostics = run(args.zip)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(result, indent=2, sort_keys=True) + '\n', encoding='utf-8')
    if args.diagnostics:
        import pandas as pd
        args.diagnostics.parent.mkdir(parents=True, exist_ok=True)
        pd.DataFrame(diagnostics).sort_values('symbol').to_csv(args.diagnostics, index=False)
    print(json.dumps(result, indent=2, sort_keys=True))

if __name__ == '__main__': main()
