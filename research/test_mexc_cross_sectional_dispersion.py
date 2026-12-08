import math
import unittest

import mexc_cross_sectional_dispersion as study


def bars_from_closes(closes):
    return [{"time": i * 86400, "open": x, "high": x * 1.01, "low": x * 0.99, "close": x} for i, x in enumerate(closes)]


class CohortConstructionTests(unittest.TestCase):
    def test_dispersion_and_mean_log_return_include_zero_as_not_positive(self):
        symbols = [f"S{i:03d}" for i in range(256)]
        aligned = {symbol: bars_from_closes([100.0, 100.0 * math.exp(v)]) for symbol, v in zip(symbols, [0.0] * 128 + [0.01] * 64 + [-0.02] * 64)}
        dispersion, mean, momentum, volatility = study.cohort_series(aligned, symbols, 2)
        expected_mean=(64*0.01-64*0.02)/256
        expected_sd=math.sqrt((128*(0.0-expected_mean)**2+64*(0.01-expected_mean)**2+64*(-0.02-expected_mean)**2)/256)
        self.assertAlmostEqual(dispersion[1], expected_sd)
        self.assertAlmostEqual(mean[1], (64 * 0.01 - 64 * 0.02) / 256)
        self.assertEqual(momentum[1], None)
        self.assertEqual(volatility[1], None)

    def test_prior_five_day_features_exclude_signal_day(self):
        values = [None] + [float(i) / 1000 for i in range(1, 8)]
        aligned = {}
        symbols = [f"S{i:03d}" for i in range(256)]
        for symbol in symbols:
            aligned[symbol] = bars_from_closes([100.0] + [100.0 * math.exp(sum(values[1:i+1])) for i in range(1, 8)])
        dispersion, mean, momentum, volatility = study.cohort_series(aligned, symbols, 8)
        t = 6
        expected = sum(mean[t-5:t])
        self.assertAlmostEqual(momentum[t], expected)
        self.assertAlmostEqual(volatility[t], math.sqrt(sum(x*x for x in mean[t-5:t])))
        self.assertNotAlmostEqual(momentum[t], expected + mean[t])

    def test_incomplete_cohort_rejected(self):
        symbols = [f"S{i:03d}" for i in range(256)]
        aligned = {symbol: bars_from_closes([100.0, 101.0]) for symbol in symbols[:-1]}
        with self.assertRaises(ValueError):
            study.cohort_series(aligned, symbols, 2)

    def test_calendar_rejects_missing_day(self):
        symbols = [f"S{i:03d}" for i in range(256)]
        aligned = {symbol: bars_from_closes([10, 11, 12]) for symbol in symbols}
        aligned[symbols[0]] = [aligned[symbols[0]][0], aligned[symbols[0]][2]]
        candles = {s: aligned[s] for s in symbols}
        with self.assertRaisesRegex(ValueError, "missing common daily bar"):
            study.align_common_calendar(candles, symbols)

    def test_invalid_scheduled_events_are_retained_with_reason(self):
        calendar = list(range(731))
        dispersion = [0.01] * 731
        mean = [None] + [float(i % 11) / 1000 for i in range(1, 731)]
        momentum = [None] * 731
        volatility = [None] * 731
        for t in range(6, 731):
            momentum[t] = sum(mean[t-5:t])
            volatility[t] = math.sqrt(sum(x*x for x in mean[t-5:t]))
        events = study.build_events(calendar, dispersion, mean, momentum, volatility)
        self.assertEqual(len(events), 221)
        self.assertFalse(events[0]["valid"])
        self.assertIn("zero", events[0]["invalid_reason"])


class TimingTests(unittest.TestCase):
    def test_prior_60_standardization_excludes_current_observation(self):
        values = [float(i) for i in range(61)] + [10000.0]
        observed = study.zscore_from_prior(values, 61)
        prior = values[1:61]
        mean = sum(prior) / 60
        sd = math.sqrt(sum((x-mean)**2 for x in prior) / 60)
        self.assertAlmostEqual(observed, (values[61]-mean)/sd)

    def test_zero_variance_prior_window_fails_closed(self):
        with self.assertRaisesRegex(ValueError, "zero"):
            study.zscore_from_prior([1.0] * 61, 60)

    def test_schedule_has_expected_first_last_and_cadence(self):
        indices = study.scheduled_indices(731)
        self.assertEqual(len(indices), 221)
        self.assertEqual(indices[0], 66)
        self.assertEqual(indices[-1], 726)
        self.assertTrue(all(b-a == 3 for a,b in zip(indices, indices[1:])))
        self.assertTrue(all(i+3 <= 730 for i in indices))

    def test_forward_target_starts_after_signal_index(self):
        calendar = list(range(731))
        mean = [None] + [float(i) / 1000 for i in range(1, 731)]
        dispersion = [None] + [0.4 + (i % 7) / 100 for i in range(1, 731)]
        momentum = [None] * 731
        volatility = [None] * 731
        for t in range(6, 731):
            momentum[t] = sum(mean[t-5:t])
            volatility[t] = math.sqrt(sum(x*x for x in mean[t-5:t]))
        # Build valid predictor series with sufficient historical variation.
        events = study.build_events(calendar, dispersion, mean, momentum, volatility)
        row = events[0]
        self.assertEqual(row["signal_index"], 66)
        self.assertAlmostEqual(row["log_forward_market_rv3"], math.log1p(math.sqrt(sum(x*x for x in mean[67:70]))))
        self.assertTrue(row["valid"])


class RegressionTests(unittest.TestCase):
    def make_rows(self, n=80):
        rows=[]
        for i in range(n):
            b=math.sin(i*0.37); m=math.cos(i*0.21); mom=math.sin(i*0.13+0.4); vol=math.cos(i*0.17+0.2)
            y=0.001+0.02*b-0.01*m+0.03*mom+0.015*vol
            rows.append({"z_dispersion":b,"z_cohort_return":m,"z_prior_momentum":mom,"z_prior_volatility":vol,"log_forward_market_rv3":y})
        return rows

    def test_ols_recovers_known_coefficients(self):
        rows=self.make_rows()
        fit=study.ols_fit(rows,True)
        self.assertAlmostEqual(fit["intercept"],0.001,places=9)
        self.assertAlmostEqual(fit["beta_dispersion"],0.02,places=9)
        self.assertAlmostEqual(fit["beta_cohort_return"],-0.01,places=9)
        self.assertAlmostEqual(fit["beta_prior_momentum"],0.03,places=9)
        self.assertAlmostEqual(fit["beta_prior_volatility"],0.015,places=9)

    def test_rank_deficiency_fails_closed(self):
        rows=self.make_rows()
        for row in rows:
            row["z_prior_momentum"]=row["z_cohort_return"]
        with self.assertRaisesRegex(ValueError,"rank-deficient"):
            study.ols_fit(rows,True)

    def test_development_fit_is_used_for_holdout_without_refitting(self):
        rows=self.make_rows(80)
        dev, holdout=rows[:56], rows[56:]
        coefficients=study.ols_fit(dev,True)
        before=[study.predict(row,coefficients,True) for row in holdout]
        changed=[dict(row,log_forward_market_rv3=row["log_forward_market_rv3"]+100) for row in holdout]
        after=[study.predict(row,coefficients,True) for row in changed]
        self.assertEqual(before,after)
        self.assertEqual(coefficients,study.ols_fit(dev,True))

    def test_bootstrap_is_deterministic(self):
        rows=self.make_rows()
        old=study.BOOTSTRAP_REPLICATIONS
        try:
            study.BOOTSTRAP_REPLICATIONS=40
            self.assertEqual(study.coefficient_bootstrap(rows),study.coefficient_bootstrap(rows))
        finally:
            study.BOOTSTRAP_REPLICATIONS=old


if __name__ == "__main__":
    unittest.main(verbosity=2)
