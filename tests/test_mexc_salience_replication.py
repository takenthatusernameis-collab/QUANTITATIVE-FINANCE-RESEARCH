import sys, unittest
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'research'))
import mexc_salience_replication as m

class SalienceTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.syms,cls.opens,cls.closes,cls.events,cls.counts=m.load()
 def test_exact_pinned_source_and_cohort(self):
  self.assertEqual(len(self.syms),256); self.assertEqual(self.counts['candle_rows'],347594)
  self.assertEqual(self.counts['funding_rows'],679301); self.assertEqual(self.counts['raw_member_files_verified'],512)
 def test_signal_uses_only_trailing_30_returns(self):
  t=100; a=self.closes.copy(); x=m.signal(a,t); a[t+1:]=a[t+1:]*np.linspace(1.1,2.0,len(a[t+1:]))[:,None]
  np.testing.assert_array_equal(x,m.signal(a,t))
 def test_signal_finite_and_fixed_parameter(self):
  x=m.signal(self.closes,100); self.assertEqual(x.shape,(256,)); self.assertTrue(np.isfinite(x).all())
 def test_ties_resolve_by_symbol_and_quartiles_are_exact(self):
  w=m.weights_from_signal(np.zeros(256),self.syms,'LS')
  self.assertEqual(int((w>0).sum()),64); self.assertEqual(int((w<0).sum()),64)
  self.assertEqual(w.sum(),0.0); self.assertAlmostEqual(np.abs(w).sum(),2.0)
  self.assertEqual(self.syms[np.flatnonzero(w>0)[0]],self.syms[0])
 def test_signal_to_next_open_schedule_and_boundaries(self):
  dev=[t for t in range(30,m.DEV) if t+8<m.DEV and (t-30)%7==0]
  val=[t for t in range(30,m.VAL) if t>=m.DEV and t+8<m.VAL and (t-30)%7==0]
  self.assertEqual((len(dev),len(val)),(58,19)); self.assertEqual((dev[0],val[0]),(30,443))
  self.assertLess(dev[-1]+8,m.DEV); self.assertLess(val[-1]+8,m.VAL)
 def test_funding_events_at_entry_and_exit_are_excluded(self):
  lo=int(m.CAL[100].value//10**6); hi=int(m.CAL[107].value//10**6)
  events=[(np.array([lo,lo+1,hi-1,hi],dtype='int64'),np.array([.1,.01,.02,.1]))]
  w=np.zeros(256); w[0]=1; got=m.funding_pnl(w,self.opens,events,100,107)
  expected=-(.01+.02*self.opens[106,0]/self.opens[100,0]); self.assertAlmostEqual(got,expected,12)
 def test_validation_does_not_read_final_147_bars(self):
  idx=[t for t in range(30,m.VAL) if t>=m.DEV and t+8<m.VAL and (t-30)%7==0]
  a=self.closes.copy(); b=self.opens.copy(); a[m.VAL:]=np.nan; b[m.VAL:]=np.nan
  x=m.run_portfolio('LS',idx,self.syms,self.opens,self.closes,self.events,5)
  y=m.run_portfolio('LS',idx,self.syms,b,a,self.events,5)
  self.assertEqual([r['net'] for r in x],[r['net'] for r in y])
 def test_costs_monotonically_reduce_net(self):
  idx=[30,37]; x=m.run_portfolio('LS',idx,self.syms,self.opens,self.closes,self.events,0)
  y=m.run_portfolio('LS',idx,self.syms,self.opens,self.closes,self.events,10)
  self.assertGreater(sum(r['net'] for r in x),sum(r['net'] for r in y))
 def test_reproducible_bootstrap_metrics(self):
  rows=[{'net':v,'gross_exposure':2.,'net_exposure':0.,'turnover':2.,'fee':.001,'slippage':.0005} for v in [.01,-.02,.03,-.01,.005,.002]]
  self.assertEqual(m.metrics(rows),m.metrics(rows))

if __name__=='__main__': unittest.main()
