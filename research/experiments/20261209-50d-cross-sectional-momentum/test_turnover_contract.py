import unittest
import numpy as np
import pandas as pd
import research.mexc_50d_momentum as m


class FullRoundTripTurnoverTests(unittest.TestCase):
    def setUp(self):
        m.CAL = pd.date_range("2024-12-07", periods=4, freq="D", tz="UTC")
        m.FEE_BPS = 8.0
        self.opens = np.full((4, 128), 100.0)
        self.target = np.r_[np.full(64, 1/64), np.full(64, -1/64)]

    def test_long_short_charges_full_open_and_close(self):
        result = m.one_interval(
            self.target, None, None, 1, 2, self.opens, [], 5.0,
            use_funding=False
        )
        self.assertAlmostEqual(result["long_turnover"], 2.0, places=12)
        self.assertAlmostEqual(result["short_turnover"], 2.0, places=12)
        self.assertAlmostEqual(result["turnover"], 4.0, places=12)
        self.assertAlmostEqual(result["fee"], 4.0 * 8 / 10000, places=12)
        self.assertAlmostEqual(result["slippage"], 4.0 * 5 / 10000, places=12)

    def test_single_leg_control_charges_two_times_gross(self):
        long_only = self.target.copy()
        long_only[64:] = 0.0
        result = m.one_interval(
            long_only, None, None, 1, 2, self.opens, [], 5.0,
            use_funding=False
        )
        self.assertAlmostEqual(result["turnover"], 2.0, places=12)

    def test_equal_weight_cohort_charges_two_times_gross(self):
        cohort = np.full(128, 1/128)
        result = m.one_interval(
            cohort, None, None, 1, 2, self.opens, [], 5.0,
            use_funding=False
        )
        self.assertAlmostEqual(result["turnover"], 2.0, places=12)


if __name__ == "__main__":
    unittest.main()
