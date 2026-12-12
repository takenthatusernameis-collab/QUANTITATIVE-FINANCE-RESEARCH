#!/usr/bin/env python3
"""Pandas implementation for the pinned MEXC signed-shock forecast test."""
import argparse,gzip,hashlib,io,json,zipfile
import numpy as np,pandas as pd
SHA='eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de'
def cat(x):
 t=' '.join(str(x.get(k,'')).lower() for k in ('underlyingType','underlyingSubType','category','conceptPlate','assetClass','displayNameEn','baseCoinName'))
 for c,ms in [('crypto',('crypto','digital asset','digital_asset','trade-zone-mainly','layer1','layer 1','layer2','layer 2','pow','proof of work','defi','meme','nft','web3','gaming','depin','infrastructure','0fees')),('equity',('equity','stock','share','etf')),('index',('index','indices')),('commodity',('commodity','commodities','energy','oil','gas')),('precious_metal',('precious metal','gold','silver','copper')),('fx',('forex','foreign exchange','fx'))]:
  if any(m in t for m in ms):return c
 return 'unclassified'
def main():
 p=argparse.ArgumentParser();p.add_argument('--zip',required=True);p.add_argument('--out',required=True);a=p.parse_args();b=open(a.zip,'rb').read();assert hashlib.sha256(b).hexdigest()==SHA
 z=zipfile.ZipFile(io.BytesIO(b));assert z.testzip() is None;m=json.loads(z.read('manifest.json'));assert str(m['run_id'])=='48133793141'
 c=json.loads(z.read('raw/contract_detail.json'))['data'];v=pd.read_csv(io.BytesIO(z.read('coverage.csv'))).set_index('symbol')
 elig=[x for x in c if int(x.get('futureType',0))==1 and int(x.get('positionOpenType',0)) in (2,3) and int(x.get('state',0))==0 and x.get('apiAllowed') is not False and x.get('symbol')];assert len(elig)==1167
 fs=[]
 for x in elig:
  s=x['symbol'];f=v.loc[s].get('candle_file')
  if not isinstance(f,str) or not f:continue
  d=pd.read_csv(io.BytesIO(gzip.decompress(z.read(f))))
  if d.empty:continue
  q=d[['open','high','low','close']].to_numpy(float);ok=np.isfinite(q).all(1)&(q>0).all(1)&(q[:,1]>=np.max(q[:,[0,2,3]],axis=1))&(q[:,2]<=np.min(q[:,[0,1,3]],axis=1));d=d.loc[ok].copy()
  d['date']=pd.to_datetime(d.time,unit='s',utc=True);d['prev']=d.time.shift();d['r']=np.log(d.close.astype(float)).diff();d.loc[(d.time-d.prev)!=86400,'r']=np.nan
  d['n']=(-d.r).clip(lower=0);d['p']=d.r.clip(lower=0);d['d5']=d.r.clip(upper=0).pow(2).rolling(5,min_periods=5).sum();d['v20']=d.r.pow(2).rolling(20,min_periods=20).sum()
  fwd=np.column_stack([d.r.shift(-k).to_numpy() for k in range(1,6)]);d['y']=np.where(np.isfinite(fwd).all(1),np.minimum(fwd,0).__pow__(2).sum(1),np.nan);d['symbol']=s;d['category']=cat(x);d['quote']=x.get('quoteCoin','');fs.append(d[['symbol','date','category','quote','n','p','d5','v20','y']])
 panel=pd.concat(fs).sort_values(['symbol','date']);rows=[];eps=1e-10
 for s,g in panel.groupby('symbol'):
  g=g.dropna(subset=['n','p','d5','v20','y']);tr=g[g.date<=pd.Timestamp('2023-12-31',tz='UTC')];te=g[g.date>=pd.Timestamp('2024-01-08',tz='UTC')]
  if len(tr)<100 or te.empty:continue
  xb=np.c_[np.ones(len(tr)),np.log(tr.d5+eps),np.log(tr.v20+eps)];xa=np.c_[xb[:,1:],tr.n*100,tr.p*100];xa=np.c_[np.ones(len(tr)),xa];y=np.log(tr.y+eps);cb=np.linalg.lstsq(xb,y,rcond=None)[0];ca=np.linalg.lstsq(xa,y,rcond=None)[0];sb=np.exp(y-xb@cb).mean();sa=np.exp(y-xa@ca).mean()
  xo=np.c_[np.ones(len(te)),np.log(te.d5+eps),np.log(te.v20+eps)];xao=np.c_[xo[:,1:],te.n*100,te.p*100];xao=np.c_[np.ones(len(te)),xao];yy=te.y.to_numpy();pb=np.maximum(np.exp(np.clip(xo@cb,-50,20))*sb,eps);pa=np.maximum(np.exp(np.clip(xao@ca,-50,20))*sa,eps)
  for date,b0,a0 in zip(te.date.dt.strftime('%Y-%m-%d'),np.log(pb)+yy/pb,np.log(pa)+yy/pa):rows.append((s,date,b0,a0))
 d=pd.DataFrame(rows,columns=['symbol','date','base','aug']);g=d.groupby('date')[['base','aug']].mean();delta=(g.aug-g.base).to_numpy();rng=np.random.default_rng(20261212);bs=[];n=len(delta)
 for _ in range(5000):
  ix=[]
  while len(ix)<n:
   st=rng.integers(n);ix.extend((st+np.arange(7))%n)
  bs.append(delta[np.asarray(ix[:n])].mean())
 out={'eligible':len(elig),'model_ready_symbols':d.symbol.nunique(),'oos_rows':len(d),'oos_dates':len(g),'baseline_qlike':float(g.base.mean()),'augmented_qlike':float(g.aug.mean()),'delta':float(delta.mean()),'ci95':np.quantile(bs,[.025,.975]).tolist()}
 open(a.out,'w').write(json.dumps(out,indent=2,sort_keys=True)+'\n');print(json.dumps(out,indent=2,sort_keys=True))
if __name__=='__main__':main()
