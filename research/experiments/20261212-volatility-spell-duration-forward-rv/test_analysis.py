import sys, unittest
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).parent))
import analyze

class SpellAgeTests(unittest.TestCase):
    def test_threshold_uses_exactly_prior_126_values(self):
        rv = np.r_[np.ones(126), [2.0, 2.0, 2.0]]
        threshold, age = analyze.spell_age_from_rv5(rv)
        self.assertAlmostEqual(threshold[126], 1.0, places=14)
        self.assertEqual(age[126], 1.0)
        self.assertAlmostEqual(threshold[127], np.quantile(rv[1:127], 0.75), places=14)
        self.assertEqual(age[127], 2.0)

    def test_strictly_greater_threshold_and_low_day_reset(self):
        rv = np.r_[np.ones(126), [1.0, 2.0, 0.5, 2.0]]
        _, age = analyze.spell_age_from_rv5(rv)
        self.assertEqual(age[126], 0.0)
        self.assertEqual(age[127], 1.0)
        self.assertEqual(age[128], 0.0)
        self.assertEqual(age[129], 1.0)

    def test_gap_resets_and_requires_fresh_threshold_warmup(self):
        rv = np.ones(400, dtype=float)
        rv[126:128] = [2.0, 2.0]
        rv[128] = 0.5
        rv[130] = np.nan
        rv[256:] = 2.0
        rv[256:258] = [3.0, 3.0]
        _, age = analyze.spell_age_from_rv5(rv)
        self.assertTrue(np.isnan(age[130]))
        self.assertTrue(np.isnan(age[256]))
        self.assertEqual(age[257], 1.0)
        self.assertEqual(age[258], 2.0)

    def test_target_is_next_five_bars_and_features_are_past_only(self):
        n = 190
        times = np.arange(n, dtype=np.int64) * 86400
        closes = np.exp(np.arange(n, dtype=float) * 0.001)
        rows = [{'time': str(t), 'open': str(c), 'high': str(c*1.001), 'low': str(c*0.999),
                 'close': str(c), 'vol': '10', 'amount': '10'} for t,c in zip(times,closes)]
        f1 = analyze.make_symbol_frame(rows, 'SYNTH', 'crypto')
        self.assertAlmostEqual(float(f1.loc[140, 'target5']), 5*0.001**2, places=12)
        changed = [dict(x) for x in rows]
        for i in range(150, n):
            c = float(changed[i]['close']) * 1.10
            changed[i]['open'] = str(c); changed[i]['high'] = str(c*1.001)
            changed[i]['low'] = str(c*0.999); changed[i]['close'] = str(c)
        f2 = analyze.make_symbol_frame(changed, 'SYNTH', 'crypto')
        for col in ('rv1','rv5','rv22','spell_age'):
            self.assertAlmostEqual(float(f1.loc[140,col]), float(f2.loc[140,col]), places=14)
        self.assertNotAlmostEqual(float(f1.loc[145,'target5']), float(f2.loc[145,'target5']), places=12)

    def test_nonconsecutive_timestamp_breaks_returns_and_rolls(self):
        n=300
        times=np.arange(n,dtype=np.int64)*86400
        times[101:] += 86400
        closes=np.exp(np.arange(n,dtype=float)*0.001)
        rows=[{'time':str(t),'open':str(c),'high':str(c*1.001),'low':str(c*.999),'close':str(c),'vol':'1','amount':'1'} for t,c in zip(times,closes)]
        f=analyze.make_symbol_frame(rows,'GAPPED','unclassified')
        self.assertTrue(np.isnan(f.loc[101,'rv1']))
        self.assertTrue(np.isnan(f.loc[104,'rv5']))
        self.assertTrue(np.isnan(f.loc[231,'spell_age']))
        self.assertTrue(np.isfinite(f.loc[232,'spell_age']))

if __name__ == '__main__': unittest.main(verbosity=2)
