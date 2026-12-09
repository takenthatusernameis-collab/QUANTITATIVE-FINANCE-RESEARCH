import unittest
import pandas as pd
from mexc_daily_max_ls import (
    max_signal, select_legs, interval_indices, signed_leg_returns,
    funding_cashflows, turnover_and_costs, assert_evaluation_index
)

class DailyMaxCoreTests(unittest.TestCase):
    def test_max_uses_30_completed_returns(self):
        close = pd.DataFrame({f"S{i:03d}": [100+i, 101+i, 103+i, 102+i, 104+i, 106+i, 105+i,
                 107+i, 109+i, 108+i, 110+i, 112+i, 111+i, 113+i, 115+i, 114+i,
                 116+i, 118+i, 117+i, 119+i, 121+i, 120+i, 122+i, 124+i, 123+i,
                 125+i, 127+i, 126+i, 128+i, 130+i, 129+i, 131+i] for i in range(256)})
        sig = max_signal(close)
        self.assertTrue(pd.isna(sig.iloc[29]).all())
        self.assertFalse(sig.iloc[30].isna().any())

    def test_ties_are_symbol_deterministic(self):
        symbols = [f"S{i:03d}" for i in range(256)]
        signal = pd.Series(0.0, index=symbols)
        longs, shorts = select_legs(signal, symbols)
        self.assertEqual(longs, symbols[-51:])
        self.assertEqual(shorts, symbols[:51])

    def test_invalid_cohort_fails_closed(self):
        symbols = [f"S{i:03d}" for i in range(256)]
        signal = pd.Series(0.0, index=symbols); signal.iloc[0] = float("nan")
        with self.assertRaises(ValueError): select_legs(signal, symbols)

    def test_entry_exit_timing(self):
        self.assertEqual(interval_indices(30), (31, 38))
        self.assertEqual(assert_evaluation_index(571, "validation"), (572, 579))
        with self.assertRaises(ValueError): assert_evaluation_index(576, "validation")

    def test_signed_long_short_price_pnl(self):
        symbols = [f"S{i:03d}" for i in range(102)]
        longs, shorts = symbols[:51], symbols[51:]
        entry = pd.Series(100.0, index=symbols)
        exit_ = pd.Series(110.0, index=symbols)
        lp, sp = signed_leg_returns(entry, exit_, longs, shorts)
        self.assertAlmostEqual(lp, 0.10)
        self.assertAlmostEqual(sp, -0.10)

    def test_funding_strict_boundaries_and_sign(self):
        t0 = pd.Timestamp("2026-01-01T00:00:00Z")
        t1 = pd.Timestamp("2026-01-02T00:00:00Z")
        syms = [f"S{i:03d}" for i in range(102)]
        longs, shorts = syms[:51], syms[51:]
        events = pd.DataFrame([
            {"symbol": longs[0], "settle_time": t0, "funding_rate": .01},
            {"symbol": longs[0], "settle_time": t0 + pd.Timedelta(hours=8), "funding_rate": .01},
            {"symbol": shorts[0], "settle_time": t1, "funding_rate": .01},
        ])
        opens = pd.DataFrame(100.0, index=[t0], columns=syms)
        entry = pd.Series(100.0, index=syms)
        lf, sf = funding_cashflows(events, t0, t1, entry, opens, longs, shorts)
        self.assertAlmostEqual(lf, -.01/51)
        self.assertAlmostEqual(sf, 0.0)

    def test_turnover_costs(self):
        turnover, fee, slip = turnover_and_costs(5.0)
        self.assertEqual(turnover, 4.0)
        self.assertAlmostEqual(fee, .0032)
        self.assertAlmostEqual(slip, .002)

if __name__ == "__main__":
    unittest.main()
