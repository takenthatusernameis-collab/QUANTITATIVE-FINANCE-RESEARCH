#!/usr/bin/env python3
"""Build a compact, deterministic strategy input panel from the pinned MEXC recovery ZIP."""
from __future__ import annotations
import argparse, csv, datetime as dt, gzip, hashlib, io, json, math, zipfile
from pathlib import Path

ARTIFACT = Path('artifacts/mexc-recovery-47902763003.zip')
OUT = Path('data/mexc/strategy_inputs/20261207-data-eligible-crypto-usdt-perps')
EXPECTED_ZIP_SHA = '901008ea4d4e35297e21903bb3d958c39d0269be9aa21f72300cba685d152ef6'
CANDLE_MIN_ROWS = 730
FUNDING_MIN_SECONDS = 365 * 86400
FINAL_CANDLE_UTC = '2026-12-07T00:00:00Z'
FUNDING_LAST_MIN_UTC = '2026-12-06T00:00:00Z'
PERMITTED_SOURCE_STATUS = {'COMPLETED', 'REUSED_VALIDATED'}


def sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def utc(ts: int) -> str:
    return dt.datetime.fromtimestamp(ts, dt.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')


def deterministic_gzip(path: Path, header: list[str], rows: list[list[str]]) -> str:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('wb') as raw:
        with gzip.GzipFile(fileobj=raw, mode='wb', filename='', mtime=0, compresslevel=9) as gz:
            with io.TextIOWrapper(gz, encoding='utf-8', newline='') as text:
                writer = csv.writer(text, lineterminator='\n')
                writer.writerow(header)
                writer.writerows(rows)
    return sha(path.read_bytes())


def main() -> None:
    global ARTIFACT, OUT
    parser = argparse.ArgumentParser(description='Build the 256-contract MEXC strategy panel from one pinned recovery artifact.')
    parser.add_argument('--artifact', type=Path, default=ARTIFACT)
    parser.add_argument('--output-dir', type=Path, default=OUT)
    args = parser.parse_args()
    ARTIFACT, OUT = args.artifact, args.output_dir
    zip_bytes = ARTIFACT.read_bytes()
    if sha(zip_bytes) != EXPECTED_ZIP_SHA:
        raise SystemExit('recovery ZIP SHA mismatch')
    z = zipfile.ZipFile(io.BytesIO(zip_bytes))
    members = set(z.namelist())
    coverage_bytes = z.read('coverage.csv')
    coverage_sha = sha(coverage_bytes)
    if coverage_sha != 'e797a7f7fc9771ead9ab5e5cb99683d51f6cfa4af153da2c25b6f3cffbe2664f':
        raise SystemExit('coverage.csv SHA mismatch')
    coverage = list(csv.DictReader(io.StringIO(coverage_bytes.decode('utf-8'))))
    if len(coverage) != 1184 or len({r['symbol'] for r in coverage}) != 1184:
        raise SystemExit('catalogue coverage count/uniqueness mismatch')

    raw_summary = {
        'catalogue_records': len(coverage),
        'usdt_non_stock_perpetuals': 0,
        'source_status_complete_candles': 0,
        'candle_history_at_least_730_rows': 0,
        'candle_history_contiguous_and_current': 0,
        'funding_sources_complete_and_reconciled': 0,
        'funding_history_at_least_365_days': 0,
        'eligible': 0,
    }
    reason_counts = {}
    def reject(reason: str) -> None:
        reason_counts[reason] = reason_counts.get(reason, 0) + 1

    candidates = []
    candle_rows_all: list[list[str]] = []
    funding_rows_all: list[list[str]] = []
    for r in sorted(coverage, key=lambda x: x['symbol']):
        sym = r['symbol']
        if int(r['future_type']) != 1 or r['state_label_at_catalogue_snapshot'] != 'ENABLED':
            reject('not_enabled_perpetual_at_catalogue_snapshot'); continue
        if not sym.endswith('_USDT'):
            reject('non_USDT_quote_product'); continue
        if 'STOCK' in sym:
            reject('stock_future_excluded_from_crypto_asset_study'); continue
        raw_summary['usdt_non_stock_perpetuals'] += 1

        if r['candle_source_status'] not in PERMITTED_SOURCE_STATUS or not r['candle_file']:
            reject('candle_source_not_complete'); continue
        raw_summary['source_status_complete_candles'] += 1
        candle_count = int(r['candle_rows'])
        if candle_count < CANDLE_MIN_ROWS:
            reject('fewer_than_730_daily_candles'); continue
        raw_summary['candle_history_at_least_730_rows'] += 1
        if int(r['candle_missing_internal_days']) != 0:
            reject('internal_daily_candle_gaps'); continue
        if r['candle_last_utc'] != FINAL_CANDLE_UTC:
            reject('candle_series_not_current_through_2026_12_07'); continue
        if r['candle_unobserved_trailing_days_after_last_bar'] not in ('0', ''):
            reject('unobserved_trailing_candle_days'); continue

        candle_member = r['candle_file']
        if candle_member not in members or candle_member.startswith('/') or '..' in Path(candle_member).parts:
            reject('candle_member_missing_or_unsafe'); continue
        candle_bytes = z.read(candle_member)
        if sha(candle_bytes) != r['candle_file_sha256']:
            reject('candle_source_hash_mismatch'); continue
        try:
            with gzip.GzipFile(fileobj=io.BytesIO(candle_bytes), mode='rb') as f:
                candle_text = f.read().decode('utf-8')
            candle_file_rows = list(csv.DictReader(io.StringIO(candle_text)))
        except Exception:
            reject('candle_gzip_or_csv_invalid'); continue
        if len(candle_file_rows) != candle_count:
            reject('candle_row_count_mismatch'); continue
        ts_list = []
        local_candle_rows = []
        valid = True
        for x in candle_file_rows:
            try:
                t = int(x['time']); o=float(x['open']); h=float(x['high']); l=float(x['low']); c=float(x['close'])
                if (t % 86400 != 0 or not all(math.isfinite(v) and v > 0 for v in (o,h,l,c))
                    or not (l <= min(o,c) <= max(o,c) <= h)):
                    valid = False; break
                ts_list.append(t)
                local_candle_rows.append([sym, str(t), format(o,'.15g'), format(h,'.15g'), format(l,'.15g'), format(c,'.15g')])
            except Exception:
                valid = False; break
        if not valid or ts_list != sorted(ts_list) or len(ts_list) != len(set(ts_list)) or any(b-a != 86400 for a,b in zip(ts_list,ts_list[1:])):
            reject('candle_timestamp_or_OHLC_validation_failed'); continue
        if utc(ts_list[0]) != r['candle_first_utc'] or utc(ts_list[-1]) != FINAL_CANDLE_UTC:
            reject('candle_coverage_boundary_mismatch'); continue
        raw_summary['candle_history_contiguous_and_current'] += 1

        if r['funding_source_status'] not in PERMITTED_SOURCE_STATUS or r['funding_count_reconciliation'] != 'PASS' or int(r['funding_duplicate_rows']) != 0:
            reject('funding_source_not_complete_or_reconciled'); continue
        funding_member = r['funding_file']
        if not funding_member or funding_member not in members or funding_member.startswith('/') or '..' in Path(funding_member).parts:
            reject('funding_member_missing_or_unsafe'); continue
        funding_bytes = z.read(funding_member)
        if sha(funding_bytes) != r['funding_file_sha256']:
            reject('funding_source_hash_mismatch'); continue
        try:
            with gzip.GzipFile(fileobj=io.BytesIO(funding_bytes), mode='rb') as f:
                funding_text = f.read().decode('utf-8')
            funding_file_rows = list(csv.DictReader(io.StringIO(funding_text)))
        except Exception:
            reject('funding_gzip_or_csv_invalid'); continue
        if len(funding_file_rows) != int(r['funding_rows']) or len(funding_file_rows) != int(r['funding_total_count_reported']):
            reject('funding_row_count_reconciliation_failed'); continue
        if int(r['funding_total_pages_reported']) < 1:
            reject('funding_page_reconciliation_failed'); continue
        prev = -1
        local_funding_rows = []
        valid = True
        for x in funding_file_rows:
            try:
                t_ms=int(x['settle_time_ms']); rate=float(x['funding_rate'])
                if x['symbol'] != sym or t_ms % 1000 or t_ms // 1000 <= prev or not math.isfinite(rate):
                    valid=False; break
                ts=t_ms//1000
                if utc(ts) != x['settle_time_utc']:
                    valid=False; break
                prev=ts
                local_funding_rows.append([sym,str(t_ms),x['settle_time_utc'],format(rate,'.15g')])
            except Exception:
                valid=False; break
        if not valid or prev < 0 or len(local_funding_rows) != len(funding_file_rows):
            reject('funding_timestamp_or_value_validation_failed'); continue
        first_f = local_funding_rows[0][2]
        last_f = local_funding_rows[-1][2]
        first_dt=dt.datetime.fromisoformat(first_f.replace('Z','+00:00'))
        last_dt=dt.datetime.fromisoformat(last_f.replace('Z','+00:00'))
        if (last_dt-first_dt).total_seconds() < FUNDING_MIN_SECONDS:
            reject('funding_history_shorter_than_365_days'); continue
        if last_f < FUNDING_LAST_MIN_UTC:
            reject('funding_history_stale'); continue
        raw_summary['funding_sources_complete_and_reconciled'] += 1
        raw_summary['funding_history_at_least_365_days'] += 1

        meta = {
            'symbol': sym,
            'future_type': int(r['future_type']),
            'state_at_catalogue_snapshot': r['state_label_at_catalogue_snapshot'],
            'opening_time_known': r['opening_time_known'].lower() == 'true',
            'opening_time_utc': r['opening_time_utc'] or None,
            'candle_member_path': candle_member,
            'candle_member_sha256': r['candle_file_sha256'],
            'candle_sha256_verified': sha(candle_bytes),
            'candle_rows': len(local_candle_rows),
            'candle_first_utc': utc(ts_list[0]),
            'candle_last_utc': utc(ts_list[-1]),
            'candle_internal_gap_days': 0,
            'funding_member_path': funding_member,
            'funding_member_sha256': r['funding_file_sha256'],
            'funding_sha256_verified': sha(funding_bytes),
            'funding_rows': len(local_funding_rows),
            'funding_first_utc': first_f,
            'funding_last_utc': last_f,
            'funding_reported_count': int(r['funding_total_count_reported']),
            'funding_reported_pages': int(r['funding_total_pages_reported']),
            'funding_count_reconciliation': r['funding_count_reconciliation'],
            'funding_duplicate_rows': int(r['funding_duplicate_rows']),
            'funding_availability_time': r['funding_availability_time'],
            'historical_eligibility': r['historical_eligibility'],
            'eligibility': 'PASS_FIXED_SYMBOL_PRICE_AND_FUNDING_DATA_GATES',
        }
        candidates.append(meta)
        candle_rows_all.extend(local_candle_rows)
        funding_rows_all.extend(local_funding_rows)

    raw_summary['eligible'] = len(candidates)
    if len(candidates) != 256:
        raise SystemExit(f'expected deterministic eligible cohort 256, got {len(candidates)}; reasons={reason_counts}')
    candle_rows_all.sort(key=lambda x:(x[0],int(x[1])))
    funding_rows_all.sort(key=lambda x:(x[0],int(x[1])))
    c_hash = deterministic_gzip(OUT/'candles_panel.csv.gz',['symbol','time','open','high','low','close'],candle_rows_all)
    f_hash = deterministic_gzip(OUT/'funding_panel.csv.gz',['symbol','settle_time_ms','settle_time_utc','funding_rate'],funding_rows_all)
    manifest = {
        'dataset':'MEXC fixed-data-eligibility cohort for daily 50-day trend research',
        'created_utc':'2026-12-07T20:56:00Z',
        'source_artifact':{
            'run_id':'47902763003','artifact_id':16097339015,'sha256':EXPECTED_ZIP_SHA,
            'bytes':len(zip_bytes),'members':len(members),'coverage_csv_sha256':coverage_sha,
            'catalogue_snapshot_id':'20261207T183128Z','catalogue_records':1184,
            'catalogue_independent_exhaustiveness':'NOT_ESTABLISHED',
            'catalogue_historical_universe_acceptance':'NOT_ESTABLISHED'
        },
        'selection_policy':{
            'market':'MEXC USDT-margined perpetual contracts only',
            'catalogue_state':'ENABLED at pinned catalogue snapshot',
            'instrument_class':'exclude explicit STOCK futures by symbol marker; retain non-stock USDT perpetual products',
            'minimum_daily_candles':CANDLE_MIN_ROWS,
            'daily_candle_end':'2026-12-07T00:00:00Z',
            'daily_candles':'strict UTC daily alignment, increasing unique timestamps, no internal gaps, positive OHLC and strict OHLC bounds',
            'funding_history_min_seconds':FUNDING_MIN_SECONDS,
            'funding':'complete/reused-validated source, pages/count reconciled, zero duplicates, unique increasing timestamps, finite rate, last event no earlier than 2026-12-06T00:00:00Z',
            'no_top_n_or_performance_based_filtering':True,
            'fixed_cohort':'all instruments passing every rule; no strategy-performance-based exclusions',
            'limitations':'current catalogue survivor cohort; opening/delisting history is not accepted; never interpret as the full historical MEXC universe'
        },
        'selection_summary':{
            **raw_summary,
            'reason_counts_first_failed_gate':reason_counts,
            'unique_symbol_count':len({m['symbol'] for m in candidates}),
            'total_daily_candle_rows':len(candle_rows_all),
            'total_funding_rows':len(funding_rows_all),
            'common_candle_first_utc':max(m['candle_first_utc'] for m in candidates),
            'common_candle_last_utc':min(m['candle_last_utc'] for m in candidates),
            'common_funding_first_utc':max(m['funding_first_utc'] for m in candidates),
            'common_funding_last_utc':min(m['funding_last_utc'] for m in candidates)
        },
        'panel_files':{
            'candles_panel.csv.gz':{'sha256':c_hash,'rows':len(candle_rows_all),'bytes':(OUT/'candles_panel.csv.gz').stat().st_size},
            'funding_panel.csv.gz':{'sha256':f_hash,'rows':len(funding_rows_all),'bytes':(OUT/'funding_panel.csv.gz').stat().st_size}
        },
        'symbols':candidates
    }
    (OUT/'source_manifest.json').write_text(json.dumps(manifest,indent=2,sort_keys=True)+'\n',encoding='utf-8')
    print(json.dumps({
        'selection_summary':manifest['selection_summary'],
        'panel_files':manifest['panel_files'],
        'common_candle_first_utc':manifest['selection_summary']['common_candle_first_utc'],
        'common_funding_first_utc':manifest['selection_summary']['common_funding_first_utc'],
        'manifest':str(OUT/'source_manifest.json')
    },indent=2))

if __name__ == '__main__':
    main()
