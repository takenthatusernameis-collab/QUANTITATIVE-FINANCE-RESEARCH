import sys
sys.path.insert(0,'research')
import numpy as np
import mexc_cross_sectional_long_short as engine

SYMS=[f'S{i:03d}_USDT' for i in range(256)]

def test_momentum_126_21_timing_and_future_invariance():
    c=np.ones((731,256)); c[126,:]=2.0
    w,score=engine.momentum_weights(c,SYMS,147)
    assert np.allclose(score,np.log(2.0))
    c2=c.copy(); c2[148:,:]=999999.0
    w2,score2=engine.momentum_weights(c2,SYMS,147)
    assert np.array_equal(w,w2) and np.array_equal(score,score2)

def test_deterministic_quintile_ties():
    c=np.ones((731,256)); w,_=engine.momentum_weights(c,SYMS,147)
    order=sorted(SYMS)
    assert set(np.array(SYMS)[w>0])==set(order[:51])
    assert set(np.array(SYMS)[w<0])==set(order[-51:])
    assert np.isclose(np.abs(w).sum(),2.0) and np.isclose(w.sum(),0.0)

def test_bab_beta_neutral_and_gross_cap():
    rng=np.random.default_rng(7); factor=rng.normal(0,0.01,126)
    beta=np.linspace(0.25,2.2,256)
    x=factor[:,None]*beta[None,:]+rng.normal(0,0.001,(126,256))
    w,b=engine.bab_weights(x,SYMS,126)
    assert w is not None and np.abs(w).sum()<=2.0+1e-12
    assert abs(np.dot(w,b))<1e-10
    assert np.sum(w>0)==51 and np.sum(w<0)==51

def test_bab_fails_closed_when_low_beta_leg_nonpositive():
    rng=np.random.default_rng(8); f=rng.normal(0,0.01,126)
    x=np.empty((126,256))
    x[:,:100]=f[:,None]+rng.normal(0,1e-5,(126,100))
    x[:,100:]=-f[:,None]+rng.normal(0,1e-5,(126,156))
    w,b=engine.bab_weights(x,SYMS,126)
    assert w is None

def test_signed_funding_direction():
    opens=np.ones((731,2))*100; rates=np.zeros((731,2)); rates[148,:]=0.001
    long=engine.funding_pnl(np.array([1.0,0.0]),opens,rates,147,150)
    short=engine.funding_pnl(np.array([-1.0,0.0]),opens,rates,147,150)
    assert long<0 and short>0 and np.isclose(long,-0.001) and np.isclose(short,0.001)

def test_next_open_execution_and_terminal_costs():
    opens=np.ones((731,256))*100; closes=np.ones_like(opens)*100; rates=np.zeros_like(opens)
    w,_=engine.momentum_weights(closes,SYMS,147)
    opens[155,w>0]=110; opens[155,w<0]=90
    rec=engine.run_strategy('MOM',[147,154],SYMS,opens,closes,rates,5.0)
    assert np.isclose(rec[0]['pnl_gross'],0.2)
    assert np.isclose(rec[0]['turnover'],2.0) and np.isclose(rec[1]['turnover'],0.2)
    assert np.isclose(rec[-1]['close_turnover'],2.0202020202020203)
    assert rec[-1]['close_fee']>0 and rec[-1]['close_slippage']>0

def test_block_bootstrap_is_reproducible():
    rec=[{'available':True,'net':float(v),'pnl_gross':float(v),'funding':0.0,'turnover':1.0} for v in np.linspace(-0.02,0.03,20)]
    assert engine.metrics(rec)['circular_block_bootstrap_ci95_weekly_mean']==engine.metrics(rec)['circular_block_bootstrap_ci95_weekly_mean']

def test_final_147_bars_are_not_read_for_outcomes():
    rng=np.random.default_rng(9)
    opens=100*np.exp(np.cumsum(rng.normal(0,0.001,(731,256)),axis=0))
    closes=opens*(1+rng.normal(0,0.001,(731,256))); rates=np.zeros((731,256))
    a=engine.run_strategy('MOM',[441],SYMS,opens,closes,rates,5.0)
    opens[584:]=np.nan; closes[584:]=np.nan; rates[584:]=np.nan
    b=engine.run_strategy('MOM',[441],SYMS,opens,closes,rates,5.0)
    assert np.isclose(a[0]['net'],b[0]['net'])

def test_pinned_source_cohort_and_raw_member_hashes():
    import os,hashlib
    if not os.path.exists(engine.ARTIFACT_PATH): return
    assert hashlib.sha256(open(engine.ARTIFACT_PATH,'rb').read()).hexdigest()==engine.EXPECTED_ARTIFACT_SHA256
    symbols,opens,closes,funding,counts=engine.load_panel()
    assert len(symbols)==256 and counts=={'candle_rows':347594,'funding_rows':679301,'raw_files_verified':512}
    assert opens.shape==(731,256) and closes.shape==(731,256) and funding.shape==(731,256)
