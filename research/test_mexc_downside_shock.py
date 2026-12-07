import math
import unittest

import mexc_downside_shock as study


class ReturnAndTimingTests(unittest.TestCase):
    def test_log_returns_are_close_to_close(self):
        bars = [
            {"time": i * 86400, "open": close, "high": close, "low": close, "close": close}
            for i, close in enumerate([100.0, 110.0, 99.0, 108.9, 100.0])
        ]
        returns = study.close_to_close_returns(bars)
        self.assertIsNone(returns[0])
        self.assertAlmostEqual(returns[1], math.log(1.1))
        self.assertAlmostEqual(returns[2], math.log(0.9))

    def test_prior_rv5_and_forward_rv3_timing(self):
        returns = [None] + [float(index) / 1000 for index in range(1, 20)]
        t = 10
        prior_indices = range(t - 4, t + 1)
        target_indices = range(t + 1, t + 4)
        self.assertFalse(set(prior_indices) & set(target_indices))
        self.assertAlmostEqual(study.prior_rv5(returns, t), math.sqrt(sum(returns[i] ** 2 for i in prior_indices)))
        self.assertAlmostEqual(study.forward_rv3(returns, t), math.sqrt(sum(returns[i] ** 2 for i in target_indices)))

    def test_signal_schedule_matches_previous_rv3_calendar(self):
        indices = study.signal_indices(731)
        self.assertEqual(len(indices), 221)
        self.assertEqual(indices[0], 65)
        self.assertEqual(indices[-1], 725)
        self.assertTrue(all(b - a == 3 for a, b in zip(indices, indices[1:])))

    def test_population_zscore_and_zero_variance_guard(self):
        values = [1.0, 2.0, 3.0, 4.0]
        z = study.zscore_population(values)
        self.assertAlmostEqual(sum(z) / len(z), 0.0)
        self.assertAlmostEqual(sum(v * v for v in z) / len(z), 1.0)
        with self.assertRaisesRegex(ValueError, "zero"):
            study.zscore_population([2.0, 2.0, 2.0])


class OlsTests(unittest.TestCase):
    def _synthetic(self):
        downside = [i % 2 for i in range(256)]
        absolute = [0.001 + ((i * 37) % 251) / 100000 for i in range(256)]
        prior = [0.01 + ((i * 73 + 11) % 241) / 20000 for i in range(256)]
        z_abs, z_prior = study.zscore_population(absolute), study.zscore_population(prior)
        expected = {"intercept": 0.12, "beta_down": 0.35, "beta_abs": 0.025, "beta_prior": -0.04}
        forward = [
            math.exp(expected["intercept"] + expected["beta_down"] * down
                     + expected["beta_abs"] * za + expected["beta_prior"] * zp) - 1.0
            for down, za, zp in zip(downside, z_abs, z_prior)
        ]
        return downside, absolute, prior, forward, expected

    def test_qr_ols_recovers_known_coefficients(self):
        downside, absolute, prior, forward, expected = self._synthetic()
        actual = study.fit_event_ols(downside, absolute, prior, forward)
        for key in expected:
            self.assertAlmostEqual(actual[key], expected[key], places=9)

    def test_positive_downside_coefficient_direction(self):
        downside, absolute, prior, forward, _ = self._synthetic()
        self.assertGreater(study.fit_event_ols(downside, absolute, prior, forward)["beta_down"], 0)

    def test_single_downside_class_fails_closed(self):
        downside = [0] * 256
        with self.assertRaisesRegex(ValueError, "only one class"):
            study.fit_event_ols(downside, [i + 1.0 for i in range(256)],
                                [i * i + 1.0 for i in range(256)],
                                [0.01 + i / 10000 for i in range(256)])

    def test_zero_variance_predictor_fails_closed(self):
        downside = [i % 2 for i in range(256)]
        with self.assertRaisesRegex(ValueError, "zero"):
            study.fit_event_ols(downside, [0.01] * 256,
                                [i + 1.0 for i in range(256)],
                                [0.02 + i / 10000 for i in range(256)])

    def test_rank_deficient_predictors_fail_closed(self):
        downside = [i % 2 for i in range(256)]
        absolute = [0.001 + i / 100000 for i in range(256)]
        with self.assertRaisesRegex(ValueError, "rank-deficient"):
            study.fit_event_ols(downside, absolute, list(absolute),
                                [0.02 + (i % 19) / 10000 for i in range(256)])


class ComparisonTests(unittest.TestCase):
    def test_quintiles_have_exact_sizes_and_symbol_tiebreak(self):
        symbols = [f"S{i:03d}" for i in range(256)]
        absolute = {symbol: 0.01 for symbol in symbols}
        forward = {symbol: 0.02 + i / 100000 for i, symbol in enumerate(symbols)}
        downside = {symbol: i % 2 for i, symbol in enumerate(symbols)}
        groups = study.absolute_move_quintiles(symbols, absolute, forward, downside)
        self.assertEqual([row["symbols"] for row in groups], [51, 51, 51, 51, 52])
        self.assertEqual((groups[0]["first_symbol"], groups[0]["last_symbol"]), ("S000", "S050"))
        self.assertEqual((groups[-1]["first_symbol"], groups[-1]["last_symbol"]), ("S204", "S255"))

    def test_empty_side_is_null_not_imputed(self):
        result = study.side_statistics([0.1, 0.2], [1, 1])
        self.assertEqual(result["downside"]["count"], 2)
        self.assertEqual(result["nonnegative"]["count"], 0)
        self.assertIsNone(result["nonnegative"]["mean"])
        self.assertIsNone(result["downside_minus_nonnegative_mean"])

    def test_moving_block_bootstrap_is_reproducible(self):
        values = [(-1) ** i * 0.01 + i / 10000 for i in range(31)]
        a = study.circular_block_bootstrap(values, replications=100)
        self.assertEqual(a, study.circular_block_bootstrap(values, replications=100))
        self.assertEqual(a["seed"], 20261209)
        self.assertEqual(a["block_length_events"], 5)
        self.assertEqual(len(a["mean_beta_down_95_percentile_interval"]), 2)


class CalendarTests(unittest.TestCase):
    def test_common_calendar_rejects_missing_daily_bar(self):
        def bars(closes):
            return [{"time": i * 86400, "open": v, "high": v * 1.01, "low": v * 0.99, "close": v}
                    for i, v in enumerate(closes)]
        symbols = [f"S{i:03d}" for i in range(256)]
        candles = {symbol: bars([10 + i, 11 + i, 12 + i, 13 + i])
                   for i, symbol in enumerate(symbols)}
        candles[symbols[0]] = [row for row in candles[symbols[0]] if row["time"] != 86400]
        with self.assertRaisesRegex(ValueError, "missing timestamp"):
            study.align_common_calendar(candles, symbols)

if __name__ == "__main__":
    unittest.main(verbosity=2)
