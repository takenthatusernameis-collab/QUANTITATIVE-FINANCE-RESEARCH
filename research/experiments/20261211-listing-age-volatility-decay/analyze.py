#!/usr/bin/env python3
"""Reproduce the frozen MEXC listing-age volatility-decay event study."""
import argparse, csv, gzip, hashlib, io, json, math, zipfile
from collections import Counter
from pathlib import Path
import numpy as np

EXPECTED_SHA = 'eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de'
SEED = 20261211
BOOTSTRAPS = 10_000

def run(archive: Path):
    digest = hashlib.sha256(archive.read_bytes()).hexdigest()
    if digest != EXPECTED_SHA:
        raise ValueError(f'archive SHA mismatch: {digest}')
    with zipfile.ZipFile(archive) as z:
        bad = z.testzip()
        if bad:
            raise ValueError(f'ZIP CRC failure: {bad}')
        raw = json.loads(z.read('raw/contract_detail.json'))['data']
        selected = [x for x in raw if x.get('state') == 0 and x.get('apiAllowed') is True and x.get('positionOpenType') == 3]
        if len(selected) != 1167:
            raise ValueError(f'cohort count mismatch: {len(selected)}')
        members = set(z.namelist())
        rows, reasons, composition = [], Counter(), Counter()
        for item in selected:
            symbol = item['symbol']
            opening = item.get('openingTime', 0)
            if not opening:
                reasons['OPENING_TIME_ZERO_OR_UNKNOWN'] += 1
                continue
            member = f'candles/{symbol}.csv.gz'
            if member not in members:
                reasons['CANDLE_FILE_MISSING'] += 1
                continue
            data = z.read(member)
            with gzip.GzipFile(fileobj=io.BytesIO(data), mode='rb') as f:
                parsed = list(csv.DictReader(io.TextIOWrapper(f, encoding='utf-8')))
            first = (int(opening // 1000) // 86400 + 1) * 86400
            by_time = {int(r['time']): r for r in parsed}
            stamps = [first + j * 86400 for j in range(15)]
            if not all(t in by_time for t in stamps):
                reasons['15_CONSECUTIVE_POST_OPEN_BARS_UNAVAILABLE'] += 1
                continue
            closes, valid = [], True
            for stamp in stamps:
                r = by_time[stamp]
                o, h, l, c = [float(r[k]) for k in ('open', 'high', 'low', 'close')]
                if min(o, h, l, c) <= 0 or h < max(o, c) or l > min(o, c) or h < l:
                    valid = False
                    break
                closes.append(c)
            if not valid:
                reasons['OHLC_INVARIANT_FAILURE'] += 1
                continue
            returns = [math.log(closes[j] / closes[j-1]) for j in range(1, 15)]
            early = sum(v*v for v in returns[:7])
            late = sum(v*v for v in returns[7:])
            if early <= 0 or late <= 0:
                reasons['ZERO_WINDOW_VARIANCE'] += 1
                continue
            log_ratio = math.log(early / late)
            rows.append({'symbol': symbol, 'log_variance_ratio': log_ratio,
                         'early_rv': early, 'late_rv': late,
                         'typeLabel': item.get('typeLabel'), 'quoteCoin': item.get('quoteCoin')})
            composition[(str(item.get('typeLabel')), str(item.get('quoteCoin')))] += 1
    values = np.array([r['log_variance_ratio'] for r in rows], dtype=float)
    if len(values) != 791:
        raise ValueError(f'event sample mismatch: {len(values)}')
    rng = np.random.default_rng(SEED)
    draws = rng.choice(values, size=(BOOTSTRAPS, len(values)), replace=True).mean(axis=1)
    ci = np.quantile(draws, [0.025, 0.975])
    npos = int((values > 0).sum())
    sign_p = sum(math.comb(len(values), k) for k in range(npos, len(values)+1)) / (2 ** len(values))
    result = {
      'task_id': 'MEXC-LISTING-AGE-VOL-DECAY-2026-12-11',
      'archive_sha256': digest, 'cohort_count': len(selected), 'event_count': len(rows),
      'exclusion_counts': dict(reasons), 'mean_log_variance_ratio': float(values.mean()),
      'median_log_variance_ratio': float(np.median(values)),
      'geometric_mean_early_to_late_rv_ratio': float(np.exp(values.mean())),
      'median_early_to_late_rv_ratio': float(np.exp(np.median(values))),
      'positive_count': npos, 'negative_count': int((values < 0).sum()),
      'one_sided_sign_test_p': float(sign_p),
      'positive_share': float((values > 0).mean()),
      'bootstrap_replicates': BOOTSTRAPS, 'bootstrap_seed': SEED,
      'mean_log_ratio_bootstrap_95pct': [float(ci[0]), float(ci[1])],
      'ratio_scale_bootstrap_95pct': [float(np.exp(ci[0])), float(np.exp(ci[1]))],
      'one_sided_bootstrap_p_floor': float((1 + (draws <= 0).sum()) / (BOOTSTRAPS + 1)),
      'composition_typeLabel_quoteCoin': {f'{k[0]}|{k[1]}': v for k,v in sorted(composition.items())},
      'disposition': 'TEST_COMPLETED_ADVANCE',
      'claim_class': 'EXPLORATORY_SURVIVOR_CONDITIONED_EVENT_STUDY_NOT_TRADING_ALPHA'
    }
    return result, rows

if __name__ == '__main__':
    ap=argparse.ArgumentParser(); ap.add_argument('archive',type=Path); ap.add_argument('--out',type=Path,default=Path('results.json'))
    args=ap.parse_args(); result, rows=run(args.archive)
    args.out.write_text(json.dumps(result,indent=2,sort_keys=True)+'\n')
    with args.out.with_name('event_level.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    print(json.dumps(result,sort_keys=True))
