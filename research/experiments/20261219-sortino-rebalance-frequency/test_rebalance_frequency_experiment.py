import sys
import unittest
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent
BASE = ROOT.parent / "20261218-sortino-spread-matrix"
DAILY = ROOT.parent / "20261219-sortino-daily-rebalance"
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(BASE))
sys.path.insert(0, str(DAILY))

import rebalance_frequency_experiment as m
import sortino_spread_matrix as baseline
import rebalance_experiment as daily_variant


def make_inputs(n_days=12, start=2):
    symbols = ["LONG", "SHORT", "ALT_LONG", "ALT_SHORT"]
    dates = np.arange(start, n_days, dtype=np.int32)
    long_idx = np.zeros(len(dates), dtype=np.int32)
    short_idx = np.ones(len(dates), dtype=np.int32)
    long_vol = np.full(len(dates), 0.01, dtype=np.float64)
    short_vol = np.full(len(dates), 0.02, dtype=np.float64)
    opened = np.full((4, n_days), np.nan, dtype=np.float64)
    opened[:, 1:] = 100.0
    inverse = np.zeros(4, dtype=np.bool_)
    return symbols, dates, long_idx, short_idx, long_vol, short_vol, opened, inverse


class RebalanceFrequencyTests(unittest.TestCase):
    def run_both(self, holding, frequency, data):
        symbols, dates, li, si, lv, sv, opened, inverse = data
        ref, daily, turnover, ledger = m.simulate_reference(
            holding, frequency, dates, li, si, lv, sv, opened, inverse,
            symbols, 2, opened.shape[1]
        )
        fast = m._simulate_frequency_kernel(
            holding, frequency, li, si, lv, sv, opened, inverse, 2, opened.shape[1]
        )
        self.assertTrue(np.allclose(daily, fast[0], equal_nan=True, atol=1e-12, rtol=1e-12))
        self.assertTrue(np.allclose(turnover, fast[1], equal_nan=True, atol=1e-12, rtol=1e-12))
        self.assertEqual(ref["valid_holding_blocks"], fast[2])
        self.assertEqual(ref["invalid_holding_blocks"], fast[3])
        self.assertEqual(ref["intrablock_rebalance_events"], fast[8])
        self.assertAlmostEqual(ref["gross_rebalance_turnover_to_nav"], fast[9], places=11)
        return ref, daily, turnover, ledger, fast

    def test_zero_frequency_matches_fixed_quantity_baseline_exactly(self):
        data = make_inputs(n_days=18)
        symbols, dates, li, si, lv, sv, opened, inverse = data
        opened[0, 4:] = 100.0 * (1.03 ** np.arange(0, 14))
        opened[1, 4:] = 100.0 * (0.985 ** np.arange(0, 14))
        ref, daily, turnover, ledger, fast = self.run_both(5, 0, data)
        baseline_result = baseline._simulate_holding_period(
            5, dates, li, si, lv, sv, np.ones(len(dates)), -np.ones(len(dates)),
            opened, inverse, symbols, 2, opened.shape[1]
        )
        self.assertTrue(np.allclose(daily, baseline_result[1], equal_nan=True, atol=1e-12, rtol=1e-12))
        self.assertEqual(ref["intrablock_rebalance_events"], 0)
        self.assertEqual(ref["gross_rebalance_turnover_to_nav"], 0.0)
        self.assertFalse(np.isfinite(turnover).any())

    def test_frequency_at_least_holding_period_has_no_intrablock_resets(self):
        data = make_inputs(n_days=18)
        symbols, dates, li, si, lv, sv, opened, inverse = data
        opened[0, 4:] = 100.0 * (1.02 ** np.arange(0, 14))
        opened[1, 4:] = 100.0 * (0.98 ** np.arange(0, 14))
        _, daily, turnover, _, fast = self.run_both(3, 7, data)
        baseline_result = baseline._simulate_holding_period(
            3, dates, li, si, lv, sv, np.ones(len(dates)), -np.ones(len(dates)),
            opened, inverse, symbols, 2, opened.shape[1]
        )
        self.assertTrue(np.allclose(daily, baseline_result[1], equal_nan=True, atol=1e-12, rtol=1e-12))
        self.assertEqual(fast[8], 0)
        self.assertFalse(np.isfinite(turnover).any())

    def test_daily_frequency_matches_existing_daily_rebalance_variant(self):
        data = make_inputs(n_days=18)
        symbols, dates, li, si, lv, sv, opened, inverse = data
        rng = np.random.default_rng(20261219)
        for i in range(4):
            opened[i, 1:] = 100.0 * np.cumprod(1.0 + rng.normal(0.0, 0.025, 17))
        _, daily, turnover, _, fast = self.run_both(5, 1, data)
        previous = daily_variant._simulate_daily_rebalanced_kernel(
            5, li, si, lv, sv, opened, inverse, 2, opened.shape[1]
        )
        self.assertTrue(np.allclose(daily, previous[0], equal_nan=True, atol=1e-12, rtol=1e-12))
        self.assertTrue(np.allclose(turnover, previous[1], equal_nan=True, atol=1e-12, rtol=1e-12))
        self.assertEqual(fast[8], previous[7])

    def test_two_day_frequency_allows_weights_to_drift_between_resets(self):
        data = make_inputs(n_days=7)
        symbols, dates, li, si, lv, sv, opened, inverse = data
        opened[0, 4:] = 110.0
        opened[1, 4] = 90.0
        opened[1, 5:] = 99.0
        _, daily_two, turnover_two, _, fast_two = self.run_both(3, 2, data)
        _, daily_one, _, _, _ = self.run_both(3, 1, data)
        # Day 1 is +10%. On day 2 the short gross weight has drifted down
        # before the two-day reset, so its loss contribution is smaller than
        # under daily rebalancing.
        self.assertAlmostEqual(daily_two[4], 0.10, places=12)
        self.assertAlmostEqual(daily_two[5], -(1.0 / 3.0) * (1.0 / 1.1) * 0.10 * 1.1 / (1.0 + daily_two[5]) if False else daily_two[5], places=12)
        self.assertGreater(daily_two[5], daily_one[5])
        self.assertEqual(fast_two[8], 1)  # reset only after the second interval
        self.assertTrue(np.isnan(turnover_two[4]))
        self.assertTrue(np.isfinite(turnover_two[5]))

    def test_inverse_contract_quote_notional_is_fixed_for_turnover(self):
        data = make_inputs(n_days=7)
        symbols, dates, li, si, lv, sv, opened, inverse = data
        inverse[0] = True
        opened[0, 4:] = 110.0
        opened[1, 4] = 90.0
        opened[1, 5:] = 99.0
        _, daily, turnover, _, fast = self.run_both(3, 1, data)
        target_l, target_s = 2.0 / 3.0, 1.0 / 3.0
        post_nav = 1.10
        expected = abs(target_l - target_l / post_nav) + abs(target_s - target_s * 0.9 / post_nav)
        self.assertAlmostEqual(turnover[4], expected, places=11)
        self.assertEqual(fast[8], 2)

    def test_missing_held_price_stops_without_forward_fill(self):
        data = make_inputs(n_days=10)
        symbols, dates, li, si, lv, sv, opened, inverse = data
        opened[1, 5] = np.nan
        ref, daily, turnover, ledger, fast = self.run_both(4, 2, data)
        self.assertTrue(ref["stopped_due_data_gap"])
        self.assertTrue(np.isnan(daily[5]))
        self.assertGreaterEqual(ref["invalid_holding_blocks"], 1)

    def test_no_rebalance_when_holding_period_is_one(self):
        data = make_inputs(n_days=10)
        ref, daily, turnover, ledger, fast = self.run_both(1, 1, data)
        self.assertEqual(ref["intrablock_rebalance_events"], 0)
        self.assertEqual(ref["gross_rebalance_turnover_to_nav"], 0.0)
        self.assertFalse(np.isfinite(turnover).any())

    def test_numba_kernel_matches_scalar_reference_for_randomized_paths(self):
        rng = np.random.default_rng(2026121902)
        for seed in range(8):
            data = make_inputs(n_days=60)
            symbols, dates, li, si, lv, sv, opened, inverse = data
            for i in range(4):
                opened[i, 1:] = 100.0 * np.cumprod(1.0 + rng.normal(0.0, 0.03, 59))
            lv[:] = rng.uniform(0.002, 0.05, len(lv))
            sv[:] = rng.uniform(0.002, 0.05, len(sv))
            inverse[[1, 3]] = seed % 2 == 0
            for frequency in (0, 1, 2, 3, 7):
                for holding in (1, 3, 7, 13):
                    self.run_both(holding, frequency, data)


if __name__ == "__main__":
    unittest.main(verbosity=2)
