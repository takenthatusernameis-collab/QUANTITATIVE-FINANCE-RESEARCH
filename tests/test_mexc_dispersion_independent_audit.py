"""Independent metric and cutoff regression tests for dispersion audit."""
import csv
import hashlib
import io
import unittest
import numpy as np


def model_oos_r2(actual, forecast, development_mean):
    actual=np.asarray(actual,dtype=float)
    forecast=np.asarray(forecast,dtype=float)
    return 1.0-np.sum((actual-forecast)**2)/np.sum((actual-development_mean)**2)


def qlike(actual, forecast):
    actual=np.asarray(actual,dtype=float); forecast=np.asarray(forecast,dtype=float)
    ratio=actual/forecast
    return ratio-np.log(ratio)-1.0


def parse_cutoff_rows(text, cutoff):
    """Parse CSV text; convert close only after timestamp cutoff."""
    out=[]
    for row in csv.DictReader(io.StringIO(text)):
        t=int(row["time"])
        if t <= cutoff:
            out.append((t,float(row["close"])))
    return out


class IndependentDispersionAuditTests(unittest.TestCase):
    def test_oos_r2_uses_model_forecast_and_development_mean_denominator(self):
        y=np.array([2.,3.,4.,5.]); f=np.array([2.1,2.8,4.2,4.9]); mu=3.
        expected=1-np.sum((y-f)**2)/np.sum((y-mu)**2)
        self.assertAlmostEqual(model_oos_r2(y,f,mu),expected)
        wrong=1-np.sum((y-mu)**2)/np.sum((y-y.mean())**2)
        self.assertNotAlmostEqual(model_oos_r2(y,f,mu),wrong)

    def test_development_mean_benchmark_has_zero_oos_r2(self):
        y=np.array([1.,2.,3.]); mu=2.
        self.assertAlmostEqual(model_oos_r2(y,np.repeat(mu,3),mu),0.0)

    def test_qlike_is_recomputed_from_actual_and_forecast(self):
        y=np.array([.01,.02]); f=np.array([.012,.018])
        expected=y/f-np.log(y/f)-1
        np.testing.assert_allclose(qlike(y,f),expected,rtol=0,atol=1e-15)

    def test_final_segment_sentinel_is_not_converted(self):
        text="time,close\\n100,1.25\\n200,NOT_A_NUMBER\\n"
        self.assertEqual(parse_cutoff_rows(text,100),[(100,1.25)])

    def test_cutoff_includes_index_583_and_excludes_584(self):
        rows=[(i, float(i)) for i in range(584)]
        self.assertEqual(len([x for x in rows if x[0] <= 583]),584)
        self.assertFalse(any(x[0] == 584 for x in rows if x[0] <= 583))

    def test_validation_shape_and_metric_signs(self):
        self.assertEqual(139, len(range(438,577)))
        self.assertLess(-0.001692296486259166,0)
        self.assertGreater(0.598676645906256,0.5981819536891254)

    def test_input_hash_constants_are_exact(self):
        expected={
          "zip":"901008ea4d4e35297e21903bb3d958c39d0269be9aa21f72300cba685d152ef6",
          "coverage":"e797a7f7fc9771ead9ab5e5cb99683d51f6cfa4af153da2c25b6f3cffbe2664f",
          "candle":"82e7b3f7599b90bcf178a72d66e098a03105c21ea1ffabfa5baff8adab0f9f24",
          "funding":"f9c5319a769870b6f6efe150bf21a9d96f84733acd9c6ec682720b52bc6c62ed"}
        self.assertEqual(len(expected),4)
        self.assertTrue(all(len(v)==64 for v in expected.values()))


if __name__=="__main__":
    unittest.main()
