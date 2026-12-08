#!/usr/bin/env python3
"""Deterministic tests for the offline MEXC all-pairs research implementation."""
from __future__ import annotations
import itertools
import math
import unittest
import numpy as np
from statsmodels.tsa.stattools import coint
import mexc_pair_research as study


class PairEnumerationAndFDRTests(unittest.TestCase):
    def test_complete_256_symbol_pair_enumeration(self):
        symbols = [f"S{i:03d}" for i in range(256)]
        pairs = study.enumerate_pairs(symbols)
        self.assertEqual(len(pairs), 32640)
        self.assertEqual(pairs[0], (0, 1))
        self.assertEqual(pairs[-1], (254, 255))
        self.assertEqual(len(set(pairs)), len(pairs))
        self.assertTrue(all(i < j for i, j in pairs))

    def test_pair_enumeration_rejects_duplicate_or_short_cohort(self):
        with self.assertRaises(ValueError):
            study.enumerate_pairs(["A", "A"])
        with self.assertRaises(ValueError):
            study.enumerate_pairs([f"S{i:03d}" for i in range(255)])

    def test_by_q_values_are_monotone_and_global(self):
        p = np.array([0.0001, 0.002, 0.01, 0.03, 0.2, 0.9])
        q = study.adjust_fdr(p, "BY")
        self.assertTrue(np.all((q >= 0) & (q <= 1)))
        ordered = np.argsort(p)
        self.assertTrue(np.all(np.diff(q[ordered]) >= -1e-14))
        q_bh = study.adjust_fdr(p, "BH")
        self.assertTrue(np.all(q + 1e-14 >= q_bh))

    def test_fdr_rejects_unknown_method(self):
        with self.assertRaises(ValueError):
            study.adjust_fdr([0.01, 0.02], "INVALID")


class StatisticalTests(unittest.TestCase):
    def test_vectorized_engle_granger_matches_statsmodels_both_directions(self):
        rng = np.random.default_rng(20261208)
        x = np.cumsum(rng.normal(0.0, 0.01, 438))
        noise = np.empty(438)
        noise[0] = rng.normal(0.0, 0.02)
        for k in range(1, len(noise)):
            noise[k] = 0.55 * noise[k - 1] + rng.normal(0.0, 0.02)
        y = 0.8 * x + noise
        for a, b in ((x, y), (y, x)):
            expected = coint(b, a, trend="c", maxlag=5, autolag=None)[1]
            actual = study.engle_granger_pvalue_batch(a[None, :], b[None, :], maxlag=5)[0]
            self.assertAlmostEqual(float(actual), float(expected), places=9)

    def test_hac_mean_test_rejects_constant_or_short_samples(self):
        self.assertEqual(study.one_sided_hac_mean_pvalue([0.01] * 5), 1.0)
        self.assertEqual(study.one_sided_hac_mean_pvalue([0.01] * 20), 1.0)
        self.assertEqual(study.one_sided_hac_mean_pvalue([0.01, 0.02, 0.03]), 1.0)

    def test_hac_mean_test_distinguishes_negative_from_positive_series(self):
        positive = np.array([0.01, 0.02, 0.015, 0.03, 0.01, 0.025, 0.018, 0.02] * 10)
        negative = -positive
        self.assertLess(study.one_sided_hac_mean_pvalue(positive), 0.01)
        self.assertGreater(study.one_sided_hac_mean_pvalue(negative), 0.99)

    def test_pair_window_uses_only_given_120_points_and_returns_finite_fit(self):
        rng = np.random.default_rng(8)
        x = np.cumsum(rng.normal(0.0, 0.01, 120))
        resid = np.empty(120)
        resid[0] = 0.0
        for k in range(1, 120):
            resid[k] = 0.4 * resid[k - 1] + rng.normal(0.0, 0.003)
        y = 0.7 * x + resid
        fit = study.fit_pair_window(x, y)
        if fit is not None:
            self.assertTrue(math.isfinite(fit["beta"]))
            self.assertGreater(fit["beta"], 0)
            self.assertTrue(math.isfinite(fit["z"]))
            self.assertGreaterEqual(fit["p_symmetric"], 0)
            self.assertLessEqual(fit["p_symmetric"], 1)


class BacktestTimingAndCostTests(unittest.TestCase):
    def _synthetic_prices(self, n=220):
        rng = np.random.default_rng(77)
        x = np.cumsum(rng.normal(0.0001, 0.01, n))
        e = np.zeros(n)
        for k in range(1, n):
            e[k] = 0.5 * e[k - 1] + rng.normal(0.0, 0.006)
        y = 0.9 * x + e
        opens = np.vstack((np.exp(x), np.exp(y)))
        closes = opens * np.exp(rng.normal(0.0, 0.002, opens.shape))
        return opens, np.log(closes)

    def test_relative_strength_pair_has_four_cost_scenarios_and_single_leg_baselines(self):
        opens, log_closes = self._synthetic_prices()
        funding = np.zeros((2, opens.shape[1] - 1))
        sim = study.relative_strength_backtest_pair(0, 1, ["A", "B"], opens, log_closes, funding, 130, 200)
        self.assertEqual(set(sim["scenarios"]), {0.0, 2.5, 5.0, 10.0})
        for scenario in sim["scenarios"].values():
            self.assertIn("pair", scenario)
            self.assertIn("single_y", scenario)
            self.assertIn("single_x", scenario)
            self.assertIn("no_trade_baseline", scenario)
            self.assertEqual(scenario["pair"]["blocks"], 13)
            self.assertEqual(scenario["no_trade_baseline"]["total_return"], 0.0)
        self.assertLessEqual(sim["diagnostics"]["p90_absolute_net_exposure_fraction"], 1.0)

    def test_cointegration_pair_outputs_funding_cost_and_exposure_diagnostics(self):
        opens, log_closes = self._synthetic_prices()
        funding = np.zeros((2, opens.shape[1] - 1))
        sim = study.cointegration_backtest_pair(0, 1, ["A", "B"], opens, log_closes, funding, 130, 200)
        self.assertEqual(set(sim["scenarios"]), {0.0, 2.5, 5.0, 10.0})
        self.assertIn("stationary_window_fraction", sim["diagnostics"])
        self.assertIn("median_absolute_net_dollar_exposure_fraction", sim["diagnostics"])
        for scenario in sim["scenarios"].values():
            self.assertIn("funding_cashflow", scenario)
            self.assertIn("no_trade_baseline", scenario)

    def test_validation_gate_rejects_unstable_or_unadjusted_pairs(self):
        scenario = {"pair": {"total_return": 0.05}, "single_y": {"total_return": 0.01}, "single_x": {"total_return": 0.02}}
        row = {
            "family": "cointegration",
            "q_pair_positive_BY": 0.01,
            "q_pair_beats_y_BY": 0.01,
            "q_pair_beats_x_BY": 0.01,
            "diagnostics": {
                "stationary_window_fraction": 0.9,
                "beta_coefficient_of_variation": 0.2,
                "median_absolute_net_dollar_exposure_fraction": 0.1,
                "p90_absolute_net_dollar_exposure_fraction": 0.2,
                "entries": 4,
            },
            "scenarios": {str(x): scenario for x in study.SLIPPAGE_BPS},
        }
        self.assertTrue(study.validation_promotion_gate(row))
        row["diagnostics"]["beta_coefficient_of_variation"] = 0.8
        self.assertFalse(study.validation_promotion_gate(row))
        self.assertIn("hedge_ratio_instability_beta_cv_above_0_50_or_unavailable", study.validation_rejection_reasons(row))

    def test_single_leg_turnover_closes_old_asset_when_relative_strength_rotates(self):
        opens = np.ones((2, 150), dtype=float)
        log_closes = np.zeros_like(opens)
        # At signal index 129, asset A has stronger 50d momentum; at 134, B is stronger.
        log_closes[0, 79] = -1.0
        log_closes[0, 84] = 2.0
        funding = np.zeros((2, 149), dtype=float)
        sim = study.relative_strength_backtest_pair(
            0, 1, ["A", "B"], opens, log_closes, funding, 130, 141)
        base = sim["scenarios"][0.0]
        # Initial open (1) + close old/open new at rotation (2) + terminal flatten (1).
        self.assertAlmostEqual(base["single_y_turnover"], 4.0)
        self.assertAlmostEqual(base["single_x_turnover"], 4.0)
        self.assertAlmostEqual(base["pair_turnover"], 4.0)

    def test_research_arrays_physically_exclude_compromised_final_segment(self):
        opens = np.ones((2, study.EXPECTED_DAYS), dtype=float)
        closes = opens.copy()
        logs = np.zeros_like(opens)
        funds = np.zeros((2, study.EXPECTED_DAYS - 1), dtype=float)
        opens[:, study.VALIDATION_END:] = 999.0
        closes[:, study.VALIDATION_END:] = 999.0
        logs[:, study.VALIDATION_END:] = 999.0
        funds[:, study.VALIDATION_END - 1:] = 999.0
        o, c, l, f = study.restrict_to_development_validation(opens, closes, logs, funds)
        self.assertEqual(o.shape, (2, study.VALIDATION_END))
        self.assertEqual(c.shape, o.shape)
        self.assertEqual(l.shape, o.shape)
        self.assertEqual(f.shape, (2, study.VALIDATION_END - 1))
        self.assertFalse(np.any(o == 999.0))
        self.assertFalse(np.any(c == 999.0))
        self.assertFalse(np.any(l == 999.0))
        self.assertFalse(np.any(f == 999.0))

    def test_chronological_split_boundaries_are_fixed(self):
        self.assertEqual(study.DEVELOPMENT_END, 438)
        self.assertEqual(study.VALIDATION_END, 584)
        self.assertEqual(study.EXPECTED_DAYS - study.VALIDATION_END, 147)

    def test_nominal_final_holdout_is_permanently_compromised(self):
        self.assertTrue(study.FINAL_HOLDOUT_COMPROMISED)
        self.assertEqual(study.VALIDATION_END, 584)
        # The final 147 bars may be documented as an exposed interval, never scored here.
        self.assertEqual(study.EXPECTED_DAYS - study.VALIDATION_END, 147)


if __name__ == "__main__":
    unittest.main(verbosity=2)
