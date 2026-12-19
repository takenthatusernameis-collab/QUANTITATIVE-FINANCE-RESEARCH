import math
import sys
import unittest
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent
BASE = ROOT.parent / "20261218-sortino-spread-matrix"
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(BASE))

import rebalance_experiment as m
import sortino_spread_matrix as baseline


def make_inputs(n_days=12, start=2):
    symbols = ["LONG", "SHORT", "ALT_LONG", "ALT_SHORT"]
    dates = np.arange(start, n_days, dtype=np.int32)
    long_idx = np.zeros(len(dates), dtype=np.int32)
    short_idx = np.ones(len(dates), dtype=np.int32)
    long_vol = np.full(len(dates), 0.01, dtype=np.float64)
    short_vol = np.full(len(dates), 0.02, dtype=np.float64)
    opened = np.full((4, n_days), np.nan, dtype=np.float64)
    opened[0, 1:] = 100.0
    opened[1, 1:] = 100.0
    opened[2, 1:] = 100.0
    opened[3, 1:] = 100.0
    inverse = np.zeros(4, dtype=np.bool_)
    return symbols, dates, long_idx, short_idx, long_vol, short_vol, opened, inverse


class DailyRebalanceTests(unittest.TestCase):
    def run_both(self, holding, data):
        symbols, dates, li, si, lv, sv, opened, inverse = data
        ref, daily, turnover, ledger = m.simulate_reference(
            holding, dates, li, si, lv, sv, opened, inverse, symbols, 2, opened.shape[1]
        )
        fast = m._simulate_daily_rebalanced_kernel(
            holding, li, si, lv, sv, opened, inverse, 2, opened.shape[1]
        )
        self.assertTrue(np.allclose(daily, fast[0], equal_nan=True, atol=1e-12, rtol=1e-12))
        self.assertEqual(ref["valid_holding_blocks"], fast[1])
        self.assertEqual(ref["invalid_holding_blocks"], fast[2])
        self.assertEqual(ref["intrablock_rebalance_events"], fast[7])
        self.assertAlmostEqual(ref["gross_rebalance_turnover_to_nav"], fast[8], places=11)
        return ref, daily, turnover, ledger, fast

    def test_daily_target_weights_are_restored_after_price_drift(self):
        data = make_inputs(n_days=7)
        symbols, dates, li, si, lv, sv, opened, inverse = data
        # The first mark produces a 10% portfolio gain. The subsequent price
        # changes make the pre-rebalance long/short weights drift unequally.
        opened[0, 4:] = 110.0
        opened[1, 4] = 90.0
        opened[1, 5:] = 99.0
        ref, daily, turnover, ledger, fast = self.run_both(3, data)
        self.assertAlmostEqual(daily[4], 0.10, places=12)
        self.assertAlmostEqual(daily[5], (2.0 / 3.0) * 0.0 - (1.0 / 3.0) * 0.10, places=12)
        self.assertEqual(ref["intrablock_rebalance_events"], 2)
        self.assertGreater(ref["gross_rebalance_turnover_to_nav"], 0.0)
        self.assertTrue(math.isfinite(turnover[4]))
        self.assertTrue(math.isfinite(turnover[5]))
        self.assertEqual(ledger[0]["long_symbol"], "LONG")
        self.assertEqual(ledger[0]["short_symbol"], "SHORT")
        self.assertAlmostEqual(ledger[0]["long_weight_target"], 2.0 / 3.0)
        self.assertAlmostEqual(ledger[0]["short_weight_target"], 1.0 / 3.0)

    def test_variant_differs_from_fixed_quantity_drift_baseline(self):
        data = make_inputs(n_days=7)
        symbols, dates, li, si, lv, sv, opened, inverse = data
        opened[0, 4:] = 110.0
        opened[1, 4] = 90.0
        opened[1, 5:] = 99.0
        _, daily, _, _, _ = self.run_both(3, data)
        baseline_row, baseline_daily = baseline._simulate_holding_period(
            3, dates, li, si, lv, sv, np.ones(len(dates)), -np.ones(len(dates)),
            opened, inverse, symbols, 2, opened.shape[1]
        )
        self.assertNotAlmostEqual(daily[5], baseline_daily[5], places=9)

    def test_holding_period_one_has_no_intraperiod_rebalance_events(self):
        data = make_inputs(n_days=9)
        ref, daily, turnover, ledger, fast = self.run_both(1, data)
        self.assertEqual(ref["intrablock_rebalance_events"], 0)
        self.assertEqual(ref["gross_rebalance_turnover_to_nav"], 0.0)
        self.assertFalse(np.isfinite(turnover).any())

    def test_pair_is_not_reselected_inside_the_holding_block(self):
        data = make_inputs(n_days=7)
        symbols, dates, li, si, lv, sv, opened, inverse = data
        li[1:] = 2
        si[1:] = 3
        opened[0, 4:] = 110.0
        opened[1, 4:] = 100.0
        opened[2, 4:] = 200.0
        opened[3, 4:] = 100.0
        ref, daily, turnover, ledger, fast = self.run_both(3, data)
        self.assertEqual(ledger[0]["long_symbol"], "LONG")
        self.assertEqual(ledger[0]["short_symbol"], "SHORT")
        self.assertAlmostEqual(daily[4], (2.0 / 3.0) * 0.10)

    def test_inverse_contract_quote_notional_does_not_scale_with_price(self):
        data = make_inputs(n_days=7)
        symbols, dates, li, si, lv, sv, opened, inverse = data
        inverse[0] = True
        opened[0, 4:] = 110.0
        opened[1, 4] = 90.0
        opened[1, 5:] = 99.0
        ref, daily, turnover, ledger, fast = self.run_both(3, data)
        # With an inverse long, the pre-rebalance long quote notional remains
        # its face value; turnover differs from the linear mark-to-market rule.
        expected = abs((1.0 / 3.0) - (1.0 / 3.0) * 0.9 / 1.1)
        self.assertAlmostEqual(turnover[4], expected + abs((2.0 / 3.0) - (2.0 / 3.0) * 1.0 / 1.1), places=11)

    def test_missing_held_price_stops_without_forward_fill(self):
        data = make_inputs(n_days=10)
        symbols, dates, li, si, lv, sv, opened, inverse = data
        opened[1, 5] = np.nan
        ref, daily, turnover, ledger, fast = self.run_both(4, data)
        self.assertTrue(ref["stopped_due_data_gap"])
        self.assertTrue(np.isnan(daily[5]))
        self.assertGreaterEqual(ref["invalid_holding_blocks"], 1)

    def test_nonpositive_nav_is_recorded_as_exhausted(self):
        data = make_inputs(n_days=7)
        symbols, dates, li, si, lv, sv, opened, inverse = data
        opened[0, 4] = 1.0
        opened[1, 4] = 500.0
        opened[0, 5:] = 1.0
        opened[1, 5:] = 500.0
        ref, daily, turnover, ledger, fast = self.run_both(3, data)
        self.assertTrue(ref["nav_exhausted"])
        self.assertEqual(daily[4], -1.0)

    def test_numba_kernel_matches_reference_for_randomized_paths(self):
        rng = np.random.default_rng(20261219)
        for seed in range(6):
            data = make_inputs(n_days=48)
            symbols, dates, li, si, lv, sv, opened, inverse = data
            for i in range(4):
                opened[i, 1:] = 100.0 * np.cumprod(1.0 + rng.normal(0.0, 0.025, 47))
            lv[:] = rng.uniform(0.002, 0.05, len(lv))
            sv[:] = rng.uniform(0.002, 0.05, len(sv))
            inverse[[1, 3]] = seed % 2 == 0
            for holding in (1, 3, 7, 13):
                self.run_both(holding, data)


if __name__ == "__main__":
    unittest.main(verbosity=2)
