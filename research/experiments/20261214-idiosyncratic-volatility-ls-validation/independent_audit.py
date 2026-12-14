#!/usr/bin/env python3
"""Independent conditional audit of selected portfolio holdings.

Usage: python independent_audit.py --archive /path/to/mexc-pinned.zip --daily portfolio_daily.json
Uses only the Python standard library. It validates price/funding accounting
conditional on frozen holdings; it does not reconstruct the idiosyncratic-vol signal.
"""
import argparse,csv,gzip,hashlib,io,json,statistics,zipfile,datetime
p=argparse.ArgumentParser(); p.add_argument('--archive',required=True); p.add_argument('--daily',required=True); a=p.parse_args()
raw=open(a.archive,'rb').read(); expected='eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de'
assert hashlib.sha256(raw).hexdigest()==expected
z=zipfile.ZipFile(io.BytesIO(raw)); assert z.testzip() is None
manifest=json.loads(z.read('manifest.json')); assert manifest['funding_history_all_pages_reconciled']
coverage={x['symbol']:x for x in csv.DictReader(io.StringIO(z.read('coverage.csv').decode()))}
daily=json.load(open(a.daily)); selected={s for rows in daily.values() for row in rows for s in row['long_syms']+row['short_syms']}
opens={}; funding={}
for s in sorted(selected):
 c=coverage[s]; cb=z.read(c['candle_file']); fb=z.read(c['funding_file'])
 assert hashlib.sha256(cb).hexdigest()==c['candle_file_sha256']
 assert hashlib.sha256(fb).hexdigest()==c['funding_file_sha256']
 opens[s]={int(x['time']):float(x['open']) for x in csv.DictReader(io.StringIO(gzip.decompress(cb).decode()))}
 funding[s]=[(int(x['settle_time_ms']),float(x['funding_rate'])) for x in csv.DictReader(io.StringIO(gzip.decompress(fb).decode()))]
checks=0; maxerr=0.0
for sleeve,rows in daily.items():
 for row in rows:
  ent=int(datetime.datetime.fromisoformat(row['entry']).replace(tzinfo=datetime.timezone.utc).timestamp()*1000)
  ex=int(datetime.datetime.fromisoformat(row['exit']).replace(tzinfo=datetime.timezone.utc).timestamp()*1000)
  long_returns=[]; short_returns=[]; cash=0.0
  for s in row['long_syms']:
   long_returns.append(opens[s][ent//1000] and opens[s][ex//1000]/opens[s][ent//1000]-1)
   ev=[v for t,v in funding[s] if t>ent and t<=ex]
   if funding[s] and min(t for t,v in funding[s])<=ent: cash-=sum(ev)/len(row['long_syms'])
  for s in row['short_syms']:
   short_returns.append(-(opens[s][ex//1000]/opens[s][ent//1000]-1))
   ev=[v for t,v in funding[s] if t>ent and t<=ex]
   if funding[s] and min(t for t,v in funding[s])<=ent: cash+=sum(ev)/len(row['short_syms'])
  gross=statistics.mean(long_returns)+statistics.mean(short_returns); net=gross+cash-0.0052
  err=max(abs(gross-row['gross']),abs(cash-row['funding_observed_complete_only']),abs(net-row['net_observed_funding']))
  maxerr=max(maxerr,err); checks+=1
  assert err<1e-12,(sleeve,row['date'],err)
print(json.dumps({'status':'PASS_CONDITIONAL_ON_FROZEN_HOLDINGS','selected_symbols':len(selected),'member_hashes_reverified':len(selected),'portfolio_blocks_recalculated':checks,'maximum_absolute_error':maxerr,'limitation':'Signal and ranking are not independently reconstructed.'},indent=2))
