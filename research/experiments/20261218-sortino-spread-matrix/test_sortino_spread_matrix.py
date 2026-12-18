import math
import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
import sortino_spread_matrix as m


class SortinoSpreadMatrixTests(unittest.TestCase):
    def test_sortino_zero_target_uses_downside_rms_with_zero_days(self):
        x = np.array([0.10, 0.0, -0.10, 0.0])
        expected = (0.0 / math.sqrt((0.10 ** 2) / 4)) * math.sqrt(365)
        self.assertAlmostEqual(m.arithmetic_sortino_ratio(x), expected)

    def test_geometric_sortino_cannot_be_positive_when_compounded_roi_is_negative(self):
        # A spectacular rebound after a near-total loss can make arithmetic
        # mean-based Sortino misleadingly positive despite negative terminal ROI.
        x = np.array([-0.9999, 8.0, -0.5, -0.2, 0.0, 0.0])
        self.assertLess(np.prod(1.0 + x) - 1.0, 0.0)
        self.assertLess(m.sortino_ratio(x), 0.0)
        self.assertGreater(m.arithmetic_sortino_ratio(x), 0.0)

    def test_geometric_sortino_matches_cagr_over_annualized_downside_deviation(self):
        x = np.array([0.01, -0.02, 0.015, 0.005, -0.01, 0.0])
        cagr = np.prod(1.0 + x) ** (365.0 / len(x)) - 1.0
        downside = np.sqrt(np.mean(np.minimum(x, 0.0) ** 2) * 365.0)
        self.assertAlmostEqual(m.sortino_ratio(x), cagr / downside)

    def test_positive_no_downside_is_positive_infinity(self):
        self.assertTrue(math.isinf(m.sortino_ratio(np.array([0.01, 0.02]))))
        self.assertGreater(m.sortino_ratio(np.array([0.01, 0.02])), 0)

    def test_inverse_vol_weights_are_gross_one_and_low_vol_gets_more(self):
        wl, ws = m.inverse_vol_weights(0.01, 0.02)
        self.assertAlmostEqual(wl + ws, 1.0)
        self.assertGreater(wl, ws)

    def test_inverse_vol_weights_are_unequal_and_sum_to_one_x_initial_gross(self):
        wl, ws = m.inverse_vol_weights(0.01, 0.02)
        self.assertAlmostEqual(wl, 2.0 / 3.0)
        self.assertAlmostEqual(ws, 1.0 / 3.0)
        self.assertNotAlmostEqual(wl, ws)
        self.assertAlmostEqual(wl + ws, 1.0)

    def test_invalid_volatility_is_rejected_without_fallback(self):
        with self.assertRaises(ValueError):
            m.inverse_vol_weights(0.0, 0.02)

    def test_linear_and_inverse_contract_returns(self):
        self.assertAlmostEqual(m.contract_return(100, 110, False), 0.10)
        self.assertAlmostEqual(m.contract_return(100, 110, True), 0.10)  # base-coin inverse PnL converted to USD quote at mark

    def test_short_is_lowest_raw_long_direction_sortino(self):
        # Two synthetic assets with a positive and negative score; the short must
        # be the lowest raw score, not a highest inverted-return score.
        returns = np.array([
            [0.0, 0.02, 0.01, -0.01, 0.02, 0.01, 0.03],
            [0.0, -0.03, -0.02, 0.01, -0.04, 0.00, -0.01],
            [0.0, 0.01, 0.01, 0.01, 0.01, 0.01, 0.01],
        ], dtype=float)
        symbols = ["A", "B", "C"]
        dates, li, si, lv, sv, ls, ss = m._signal_for_lookback(6, returns, symbols, 6)
        self.assertEqual(int(li[0]), 2)  # constant positive return has +infinity
        self.assertEqual(int(si[0]), 1)  # raw lowest Sortino
        self.assertGreater(ls[0], ss[0])

    def test_equal_sortino_ties_are_deterministic_and_sides_distinct(self):
        returns = np.array([
            [0.0, 0.01, 0.02, 0.01, 0.02],
            [0.0, 0.01, 0.02, 0.01, 0.02],
            [0.0, 0.01, 0.02, 0.01, 0.02],
        ], dtype=float)
        symbols = ["A", "B", "C"]
        _, li, si, *_ = m._signal_for_lookback(4, returns, symbols, 4)
        self.assertEqual(int(li[0]), 0)
        self.assertEqual(int(si[0]), 1)

    def test_fixed_quantities_create_drifting_weights_until_expiry(self):
        symbols = ["A", "B"]
        n_days = 12
        dates = np.arange(2, n_days)
        li = np.zeros(len(dates), dtype=np.int32)
        si = np.ones(len(dates), dtype=np.int32)
        lv = np.full(len(dates), 0.01)
        sv = np.full(len(dates), 0.02)
        ls = np.ones(len(dates))
        ss = -np.ones(len(dates))
        opened = np.full((2, n_days), np.nan)
        # Smooth, opposite paths make the correct fixed-unit daily returns vary.
        opened[0, 1:] = 100.0 * (1.01 ** np.arange(1, n_days))
        opened[1, 1:] = 100.0 * (0.99 ** np.arange(1, n_days))
        inverse_mask = np.array([False, False])
        result, daily = m._simulate_holding_period(
            3, dates, li, si, lv, sv, ls, ss, opened, inverse_mask, symbols, 2, n_days
        )
        self.assertEqual(result["valid_holding_blocks"], 3)
        self.assertAlmostEqual(result["calendar_daily_coverage"], 1.0)
        # First block: signal close at index 2, enter at open 3, then mark
        # fixed quantities at opens 4, 5 and 6. No daily target-weight reset.
        w_l, w_s = m.inverse_vol_weights(0.01, 0.02)
        previous_factor = 1.0
        expected_daily = []
        for k in (4, 5, 6):
            cumulative_l = opened[0, k] / opened[0, 3] - 1.0
            cumulative_s = opened[1, k] / opened[1, 3] - 1.0
            factor = 1.0 + w_l * cumulative_l - w_s * cumulative_s
            expected_daily.append(factor / previous_factor - 1.0)
            previous_factor = factor
        self.assertTrue(np.allclose(daily[4:7], expected_daily))
        self.assertFalse(np.allclose(daily[4:7], np.repeat(daily[4], 3)))

    def test_missing_selected_price_stops_path_without_replacement(self):
        symbols = ["A", "B", "C"]
        n_days = 10
        dates = np.arange(2, n_days)
        li = np.zeros(len(dates), dtype=np.int32)
        si = np.ones(len(dates), dtype=np.int32)
        lv = np.full(len(dates), 0.01)
        sv = np.full(len(dates), 0.02)
        ls = np.ones(len(dates))
        ss = -np.ones(len(dates))
        opened = np.full((3, n_days), 100.0)
        opened[:, 0] = np.nan
        opened[1, 4] = np.nan  # held short leg data gap, no C substitution
        inverse_mask = np.zeros(3, dtype=bool)
        result, daily = m._simulate_holding_period(
            3, dates, li, si, lv, sv, ls, ss, opened, inverse_mask, symbols, 2, n_days
        )
        self.assertGreaterEqual(result["invalid_holding_blocks"], 1)
        self.assertTrue(np.isnan(daily[4]))
        self.assertTrue(result["stopped_due_data_gap"])
        self.assertIn(result["status"], ("INSUFFICIENT_HISTORY_OR_COVERAGE", "INSUFFICIENT_HISTORY_OR_GAP"))

    def test_inverse_contract_holding_path_uses_inverse_settlement_return(self):
        prices = np.array([100.0, 110.0, 121.0])
        got = m.contract_return(prices[0], prices[-1], True)
        self.assertAlmostEqual(got, 0.21)  # quote-normalized inverse PnL: +21%

    def test_exposure_may_drift_above_one_x_without_early_exit_until_expiry(self):
        symbols = ["LONG", "SHORT"]
        n_days = 12
        dates = np.arange(2, n_days)
        li = np.zeros(len(dates), dtype=np.int32)
        si = np.ones(len(dates), dtype=np.int32)
        lv = np.full(len(dates), 0.01)
        sv = np.full(len(dates), 0.01)
        ls = np.ones(len(dates))
        ss = -np.ones(len(dates))
        opened = np.full((2, n_days), np.nan)
        opened[0, 1:] = 100.0
        opened[1, 1:] = 100.0
        # First mark: combined gross notional remains 1.00x entry NAV, while
        # portfolio NAV falls to 0.80x; gross/current-NAV is therefore 1.25x.
        # That drift must NOT trigger an early exit.
        opened[0, 4:] = 80.0
        opened[1, 4:] = 120.0
        inverse_mask = np.zeros(2, dtype=bool)
        result, daily = m._simulate_holding_period(
            3, dates, li, si, lv, sv, ls, ss, opened, inverse_mask, symbols, 2, n_days
        )
        self.assertEqual(result["valid_holding_blocks"], 3)
        self.assertEqual(result["exposure_guard_forced_flat_blocks"], 0)
        self.assertAlmostEqual(daily[4], -0.20)
        self.assertAlmostEqual(daily[5], 0.0)
        self.assertAlmostEqual(daily[6], 0.0)
        ledger = m._build_rebalance_ledger(
            3, dates, li, si, lv, sv, ls, ss, opened, inverse_mask, symbols, 2, n_days
        )
        self.assertEqual(ledger[0]["status"], "COMPLETE")
        self.assertEqual(ledger[0]["holding_days_observed"], 3)
        self.assertAlmostEqual(ledger[0]["entry_gross_exposure"], 1.0)
        self.assertAlmostEqual(ledger[0]["end_gross_exposure_to_current_equity"], 1.25)
        self.assertAlmostEqual(ledger[0]["max_gross_exposure_to_current_equity"], 1.25)

    def test_numba_kernel_matches_python_reference_across_edge_cases(self):
        rng = np.random.default_rng(20261218)
        symbols = ["A", "B", "C"]
        inverse_mask = np.array([False, True, False])
        start = 2
        for seed in range(12):
            n_days = 48
            dates = np.arange(start, n_days, dtype=np.int32)
            li = np.zeros(len(dates), dtype=np.int32)
            si = np.ones(len(dates), dtype=np.int32)
            lv = rng.uniform(0.002, 0.05, size=len(dates))
            sv = rng.uniform(0.002, 0.05, size=len(dates))
            ls = rng.normal(size=len(dates))
            ss = rng.normal(size=len(dates))
            opened = np.full((3, n_days), np.nan)
            for i in range(3):
                path = 100.0 * np.cumprod(1.0 + rng.normal(0.0, 0.04, n_days - 1))
                opened[i, 1:] = path
            # Deterministic mix of ordinary periods, a missing entry and held-price gaps.
            if seed % 3 == 0:
                opened[0, 9] = np.nan
            elif seed % 3 == 1:
                opened[1, 16] = np.nan
            else:
                li[2] = -1
            for holding in (1, 3, 7, 13):
                expected_row, expected_daily = m._simulate_holding_period_reference(
                    holding, dates, li, si, lv, sv, ls, ss, opened, inverse_mask,
                    symbols, start, n_days
                )
                actual_row, actual_daily = m._simulate_holding_period(
                    holding, dates, li, si, lv, sv, ls, ss, opened, inverse_mask,
                    symbols, start, n_days
                )
                self.assertEqual(expected_row["status"], actual_row["status"])
                for key in ("valid_holding_blocks", "invalid_holding_blocks", "no_signal_blocks",
                            "zero_or_invalid_volatility_blocks", "entry_missing_blocks",
                            "exposure_guard_forced_flat_blocks", "scheduled_rebalance_blocks",
                            "stopped_due_data_gap", "nav_exhausted", "stop_index"):
                    self.assertEqual(expected_row[key], actual_row[key], (seed, holding, key))
                self.assertTrue(np.allclose(expected_daily, actual_daily, equal_nan=True, atol=1e-12, rtol=1e-12), (seed, holding))
                self.assertAlmostEqual(expected_row["sortino"], actual_row["sortino"], delta=1e-10)

    def test_grid_size_is_full_cartesian_product(self):
        self.assertEqual(len(list(m.LOOKBACKS)) * len(list(m.HOLDING_PERIODS)), 133956)


if __name__ == "__main__":
    unittest.main(verbosity=2)
