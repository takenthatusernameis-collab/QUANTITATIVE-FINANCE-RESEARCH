import unittest,numpy as np
class ContractTests(unittest.TestCase):
 def test_leave_one_out_peer_index(self):
  x=np.array([[1.,2.,3.],[2.,4.,6.]])
  peer=(x.sum(axis=1,keepdims=True)-x)/(x.shape[1]-1)
  self.assertTrue(np.allclose(peer[:,0],[2.5,5.]))
 def test_long_short_gross_exposure(self):
  w={"L1":.5,"L2":.5,"S1":-.5,"S2":-.5}
  self.assertAlmostEqual(sum(v for v in w.values() if v>0),1.)
  self.assertAlmostEqual(-sum(v for v in w.values() if v<0),1.)
  self.assertAlmostEqual(sum(abs(v) for v in w.values()),2.)
 def test_circular_bootstrap_deterministic(self):
  x=np.arange(20,dtype=float); n=len(x)
  def run():
   rng=np.random.default_rng(20261213); out=[]
   for _ in range(50):
    starts=rng.integers(0,n,size=4); ix=np.concatenate([(s+np.arange(5))%n for s in starts])[:n]; out.append(x[ix].mean())
   return np.array(out)
  self.assertTrue(np.array_equal(run(),run()))
if __name__=="__main__": unittest.main()
