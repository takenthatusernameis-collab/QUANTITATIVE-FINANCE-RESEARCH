import os,hashlib,json,gzip
import pandas as pd,numpy as np
ROOT=os.environ.get('MEXC_RECOVERY_DIR','data/mexc/recovery_artifact')
ARTIFACT_PATH=os.environ.get('MEXC_ARTIFACT_ZIP','mexc-recovery-16097339015.zip')
EXPECTED={'zip':'901008ea4d4e35297e21903bb3d958c39d0269be9aa21f72300cba685d152ef6','coverage':'e797a7f7fc9771ead9ab5e5cb99683d51f6cfa4af153da2c25b6f3cffbe2664f','raw':'53ad457038f46ef703fd1dbcb0f327ac342645cd59233d839ae688c29b257f51','catalogue':'8b6aee4664dcf624119e179942233de3975dad40b55e62af5b0784a22c17ac50','symbols':'79cf56bd20e48e99a48d34aa091769205cc78d4f531b975edb1740bf6c0ae9f0'}
def sha(p):
 h=hashlib.sha256()
 with open(p,'rb') as f:
  for b in iter(lambda:f.read(1024*1024),b''): h.update(b)
 return h.hexdigest()
assert sha(ARTIFACT_PATH)==EXPECTED['zip']
assert sha(ROOT+'/coverage.csv')==EXPECTED['coverage']
assert sha(ROOT+'/raw/contract_detail.json')==EXPECTED['raw']
assert sha(ROOT+'/catalogue_snapshot.jsonl.gz')==EXPECTED['catalogue']
coverage=pd.read_csv(ROOT+'/coverage.csv')
request_rows=[json.loads(line) for line in open(ROOT+'/source_requests.jsonl')]
fund_req={}
for q in request_rows:
 if q.get('data_type')=='funding_history' and q.get('outcome')=='SUCCESS' and q.get('http_status')==200:
  fund_req.setdefault(q['symbol'],set()).add(int(q['page']))
selected=[]
for r in coverage.itertuples(index=False):
 s=r.symbol
 if not s.endswith('_USDT') or 'STOCK' in s: continue
 if r.candle_source_status not in ('COMPLETED','REUSED_VALIDATED'): continue
 if int(r.candle_rows)<730 or int(r.candle_missing_internal_days)!=0: continue
 if r.candle_last_utc!='2026-12-07T00:00:00Z': continue
 if r.funding_source_status not in ('COMPLETED','REUSED_VALIDATED'): continue
 if r.funding_count_reconciliation!='PASS' or int(r.funding_duplicate_rows)!=0: continue
 if int(r.funding_rows)!=int(r.funding_total_count_reported): continue
 first=pd.Timestamp(r.funding_first_settle_utc); last=pd.Timestamp(r.funding_last_settle_utc)
 if (last-first).total_seconds()<31536000 or last<pd.Timestamp('2026-12-06T00:00:00Z'): continue
 selected.append(s)
symbols=sorted(selected)
digest=hashlib.sha256(('\n'.join(symbols)+'\n').encode()).hexdigest()
assert len(symbols)==256 and digest==EXPECTED['symbols'],(len(symbols),digest)
raw=json.load(open(ROOT+'/raw/contract_detail.json'))
records=raw['data']; by={}
for x in records: by.setdefault(x['symbol'],[]).append(x)
assert len(records)==1184 and len(by)==1184
for s in symbols:
 assert len(by.get(s,[]))==1,s
 x=by[s][0]
 assert x.get('futureType')==1 and x.get('quoteCoin')=='USDT' and x.get('settleCoin')=='USDT' and float(x.get('contractSize',0))>0,s
cand_rows=fund_rows=files=0
cal=pd.date_range('2024-12-07',periods=731,freq='D',tz='UTC')
opens=np.empty((731,256)); closes=np.empty((731,256)); rates=np.zeros((731,256))
for j,s in enumerate(symbols):
 r=coverage.loc[coverage.symbol.eq(s)].iloc[0]
 cp=ROOT+f'/candles/{s}.csv.gz'; fp=ROOT+f'/funding/{s}.csv.gz'
 assert sha(cp)==r.candle_file_sha256,s+' candle hash'
 assert sha(fp)==r.funding_file_sha256,s+' funding hash'
 c=pd.read_csv(cp); cand_rows+=len(c); files+=1
 assert len(c)==int(r.candle_rows),s+' candle row count'
 assert len(c)>=731 and c.time.is_unique and c.time.is_monotonic_increasing,s+' candle rows/time'
 ts=pd.to_datetime(c.time,unit='s',utc=True)
 assert (ts.diff().dropna()==pd.Timedelta(days=1)).all(),s+' full candle gap'
 assert (c[['vol','amount']].to_numpy(float)>0).all(),s+' nonpositive volume/amount'
 c=c.assign(_ts=ts).set_index('_ts').reindex(cal)
 assert len(c)==731 and c.open.notna().all() and c.close.notna().all(),s+' common calendar coverage'
 for k in ['open','high','low','close','vol','amount']:
  a=c[k].to_numpy(float); assert np.isfinite(a).all(),s+' '+k
 assert (c[['open','high','low','close']].to_numpy()>0).all(),s+' nonpositive OHLC'
 assert (c.low<=c[['open','close']].min(axis=1)).all() and (c.high>=c[['open','close']].max(axis=1)).all(),s+' OHLC order'
 assert (c.high>=c.low).all(),s+' high low'
 opens[:,j]=c.open.to_numpy(float); closes[:,j]=c.close.to_numpy(float)
 f=pd.read_csv(fp); fund_rows+=len(f); files+=1
 assert len(f)==int(r.funding_rows)==int(r.funding_total_count_reported),s+' funding count'
 assert int(r.funding_total_pages_reported)>=1 and int(r.funding_requests)==int(r.funding_total_pages_reported),s+' funding page count metadata'
 if fund_req.get(s): assert fund_req[s]==set(range(1,int(r.funding_total_pages_reported)+1)),s+' funding page request log'
 else: assert r.funding_resume_disposition=='REUSED_VALIDATED',s+' missing funding page provenance'
 assert str(pd.to_datetime(f.settle_time_ms.iloc[0],unit='ms',utc=True))==str(pd.Timestamp(r.funding_first_settle_utc)),s+' funding first timestamp'
 assert str(pd.to_datetime(f.settle_time_ms.iloc[-1],unit='ms',utc=True))==str(pd.Timestamp(r.funding_last_settle_utc)),s+' funding last timestamp'
 assert f.symbol.eq(s).all(),s+' funding symbol'
 assert f.settle_time_ms.is_unique and f.settle_time_ms.is_monotonic_increasing,s+' funding order'
 assert np.isfinite(f.funding_rate.to_numpy(float)).all(),s+' funding finite'
 dt=pd.to_datetime(f.settle_time_ms,unit='ms',utc=True)
 assert dt.equals(pd.to_datetime(f.settle_time_utc,utc=True)),s+' funding timestamp crosscheck'
 assert (dt.diff().dropna()>pd.Timedelta(0)).all(),s+' funding strictly ordered'
 f=f[(dt>=cal[0])&(dt<cal[-1]+pd.Timedelta(days=1))]
 day=((pd.to_datetime(f.settle_time_ms,unit='ms',utc=True).dt.floor('D')-cal[0]).dt.days).to_numpy(int)
 np.add.at(rates[:,j],day,f.funding_rate.to_numpy(float))
assert cand_rows==347594 and fund_rows==679301 and files==512
assert np.isfinite(opens).all() and np.isfinite(closes).all() and (opens>0).all() and (closes>0).all()
assert rates.shape==(731,256)
report={'status':'PASS','zip_sha256':EXPECTED['zip'],'coverage_sha256':EXPECTED['coverage'],'raw_contract_sha256':EXPECTED['raw'],'catalogue_snapshot_sha256':EXPECTED['catalogue'],'symbols':len(symbols),'symbol_sha256':digest,'raw_contract_records':len(records),'selected_contract_identity_checks':256,'candle_rows':cand_rows,'funding_rows':fund_rows,'selected_raw_members_verified':files,'funding_page_count_metadata_reconciled':256,'funding_request_logs_present_and_checked':sum(s in fund_req for s in symbols),'reused_validated_funding_sources':sum(s not in fund_req for s in symbols),'calendar':'2024-12-07 through 2026-12-07 UTC, 731 bars each','funding_first_common_utc':'2025-06-16T16:00:00Z','funding_publication_availability':'NOT_PROVIDED','source_acceptance':'NOT_ESTABLISHED','historical_universe_acceptance':'NOT_ESTABLISHED'}
with open(ROOT+'/SOURCE_GATE.json','w') as f: json.dump(report,f,indent=2,sort_keys=True)
print(json.dumps(report,indent=2))
np.savez_compressed(ROOT+'/verified_panel.npz',symbols=np.array(symbols),opens=opens,closes=closes,funding_rates=rates)
