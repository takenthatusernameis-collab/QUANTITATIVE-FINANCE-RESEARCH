import sys, numpy as np
sys.path.insert(0,'research')
import mexc_50d_momentum as e
S=[f'S{i:03}_USDT' for i in range(256)]

def test_50d_signal_and_tie_break():
 c=np.ones((731,256)); c[0,:]=2; c[50,:]=2
 w,score=e.weights(c,S,50,'LS')
 assert np.allclose(score,0)
 assert set(np.array(S)[w>0])==set(sorted(S)[:64])
 assert set(np.array(S)[w<0])==set(sorted(S)[-64:])
 assert np.isclose(np.abs(w).sum(),2) and np.isclose(w.sum(),0)

def test_signal_uses_only_t_and_t_minus_50():
 c=np.ones((731,256)); c[10,:]=0.5; c[60,:]=1.0
 w,s=e.weights(c,S,60,'LS')
 c2=c.copy(); c2[61:]=np.nan
 w2,s2=e.weights(c2,S,60,'LS')
 assert np.array_equal(w,w2) and np.array_equal(s,s2)

def test_funding_strict_interval_and_sign():
 opens=np.ones((731,2))*100
 entry=10; exit_=11
 ts=np.array([e.CAL[entry].value,e.CAL[entry].value+8*3600*10**9,e.CAL[exit_].value],dtype=np.int64)
 f=[(ts,np.array([.01,.001,.02])),(ts,np.array([.01,.001,.02]))]
 pnl,by=e.funding_pnl(np.array([1.,-1.]),opens,f,entry,exit_)
 assert np.isclose(by[0],-.001) and np.isclose(by[1],.001) and np.isclose(pnl,0)

def test_turnover_initial_rebalance_and_costs():
 opens=np.ones((731,256))*100
 funding=[(np.array([],dtype=np.int64),np.array([])) for _ in range(256)]
 w=np.zeros(256); w[:64]=1/64; w[-64:]=-1/64
 a=e.one_interval(w,None,None,51,52,opens,funding,5,False)
 assert np.isclose(a['turnover'],2) and np.isclose(a['fee'],.0016) and np.isclose(a['slippage'],.001)
 b=e.one_interval(w,w,51,52,53,opens,funding,5,False)
 assert np.isclose(b['turnover'],0)

def test_bootstrap_deterministic():
 x=np.arange(144,dtype=float)
 assert e.bootstrap_ci(x)==e.bootstrap_ci(x)

def test_fixed_sample_boundaries():
 dev=list(range(50,436)); funded=list(range(191,436)); val=list(range(438,582))
 assert (len(dev),dev[0],dev[-1])==(386,50,435)
 assert (len(funded),funded[0],funded[-1])==(245,191,435)
 assert (len(val),val[0],val[-1])==(144,438,581)
 assert max(t+2 for t in val)==583

def test_outcome_engine_never_reads_final_147_bars():
 rng=np.random.default_rng(42)
 opens=100*np.exp(np.cumsum(rng.normal(0,.001,(731,256)),axis=0))
 closes=opens*(1+rng.normal(0,.001,(731,256)))
 funding=[(np.array([],dtype=np.int64),np.array([])) for _ in range(256)]
 idx=list(range(438,582))
 a=e.run_series('LS',idx,S,opens,closes,funding,5,False)
 opens[584:]=np.nan; closes[584:]=np.nan
 b=e.run_series('LS',idx,S,opens,closes,funding,5,False)
 assert np.allclose([x['net'] for x in a],[x['net'] for x in b])
