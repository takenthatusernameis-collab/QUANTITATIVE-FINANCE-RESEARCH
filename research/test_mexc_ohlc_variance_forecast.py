import unittest
import numpy as np
from mexc_ohlc_variance_forecast import qlike, make_rows, DEV, VAL

class TestOHLCVarianceForecast(unittest.TestCase):
    def test_frozen_origins_and_target_boundaries(self):
        self.assertEqual((DEV[0],DEV[-1],len(DEV)),(28,430,403))
        self.assertEqual((VAL[0],VAL[-1],len(VAL)),(438,576,139))
        self.assertLessEqual(DEV[-1]+7,437)
        self.assertLessEqual(VAL[-1]+7,583)
        self.assertTrue(np.all(VAL+7<584))
    def test_exact_garman_klass_and_feature_timing(self):
        n=584;c=np.ones((n,1))*101;o=np.ones((n,1))*100
        h=np.ones((n,1))*102;l=np.ones((n,1))*98
        t,a,b,g,y=make_rows(o,h,l,c,np.array([28]))[0]
        expected=.5*np.log(102/98)**2-(2*np.log(2)-1)*np.log(101/100)**2
        self.assertAlmostEqual(g[0],expected,14)
        self.assertEqual(y[0],0.0)
    def test_features_end_at_t_and_target_starts_after_t(self):
        n=584;c=np.arange(n,dtype=float).reshape(-1,1)*.1+100;o=np.ones((n,1))*100
        h=np.maximum(o,c)*1.01;l=np.minimum(o,c)*.99
        t,a,b,g,y=make_rows(o,h,l,c,np.array([28]))[0]
        r=(c[1:]/c[:-1]-1)**2
        self.assertAlmostEqual(a[0],r[t-7:t].mean())
        self.assertAlmostEqual(b[0],r[t-28:t].mean())
        self.assertAlmostEqual(y[0],r[t:t+7].sum())
    def test_qlike_fails_closed(self):
        self.assertTrue(np.isfinite(qlike(np.array([.01]),np.array([.02]))).all())
        for f in (0.0,np.nan):
            with self.assertRaises(ValueError): qlike(np.array([.01]),np.array([f]))
if __name__=="__main__": unittest.main()
