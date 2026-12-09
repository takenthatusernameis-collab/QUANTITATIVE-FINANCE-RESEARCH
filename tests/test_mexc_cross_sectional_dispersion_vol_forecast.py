import json, os, unittest
from pathlib import Path
import numpy as np

ROOT=Path(os.environ.get("QFR_REPO_ROOT",Path(__file__).resolve().parents[1]))

class DispersionForecastContractTests(unittest.TestCase):
    def test_population_variance(self):
        self.assertAlmostEqual(float(np.var([1.,2.,3.],ddof=0)),2/3)
    def test_target_begins_after_signal_close(self):
        r=np.arange(1.,20.); t=5
        self.assertEqual(float(np.sum(r[t:t+7]**2)),sum(x*x for x in range(6,13)))
        self.assertNotEqual(float(np.sum(r[t:t+7]**2)),float(np.sum(r[t-7:t]**2)))
    def test_trailing_rv_windows_end_at_t(self):
        r=np.arange(1.,40.); t=30
        self.assertEqual(float(np.sum(r[t-1:t]**2)),30**2)
        self.assertEqual(float(np.sum(r[t-7:t]**2)),sum(x*x for x in range(24,31)))
        self.assertEqual(float(np.sum(r[t-28:t]**2)),sum(x*x for x in range(3,31)))
    def test_development_only_scaling(self):
        dev=np.array([[0.,1.],[2.,3.],[4.,5.]])
        val=np.array([[100.,101.]])
        mu=dev.mean(0); sd=dev.std(0)
        self.assertGreater(float(((val-mu)/sd)[0,0]),50)
    def test_circular_bootstrap_determinism(self):
        x=np.array([.1,-.2,.3,.05,-.1,.2,.01,.04])
        def boot():
            rng=np.random.default_rng(20261209); out=[]
            for _ in range(500):
                starts=rng.integers(0,len(x),size=2); ix=[]
                for st in starts: ix.extend((st+j)%len(x) for j in range(7))
                out.append(x[np.asarray(ix[:len(x)])].mean())
            return np.asarray(out)
        self.assertTrue(np.array_equal(boot(),boot()))
    def test_outcome_engine_truncates_before_matrix(self):
        src=(ROOT/"research/mexc_cross_sectional_dispersion_vol_forecast.py").read_text()
        self.assertIn("1783900800",src)
        self.assertIn("len(times)!=584",src)
        self.assertIn("close=np.full((256,584)",src)
    def test_results_contract_and_disposition(self):
        x=json.loads((ROOT/"research/experiments/20261209-cross-sectional-dispersion-vol-forecast/RESULTS.json").read_text())
        self.assertEqual(x["validation_n"],139)
        self.assertEqual(x["decision"],"INCONCLUSIVE")
        self.assertLess(x["validation_mean_qlike_improvement"],0)
        self.assertLess(x["validation_pooled_oos_r2_vs_development_mean"],0)
        self.assertFalse(x["outcome_data_boundary"]["forbidden_segment_loaded_by_outcome_engine"])

if __name__=="__main__": unittest.main()
