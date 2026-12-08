import sys
import unittest
from pathlib import Path
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "research"))
import mexc_amihud_illiquidity as m


class AmihudTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        (cls.symbols, cls.opens, cls.closes, cls.amounts, cls.illiq,
         cls.events, cls.ratios, cls.outliers, cls.counts) = m.load_inputs()

    def test_exact_pinned_source_and_complete_cohort(self):
        self.assertEqual(len(self.symbols), 256)
        self.assertEqual(self.counts["total_symbol_bars"], 187136)
        self.assertEqual(self.counts["contract_sizes"], 11)
        self.assertEqual(len(self.ratios), 187136)
        self.assertEqual(len(self.outliers), 213)

    def test_all_amount_and_volume_values_positive_finite(self):
        self.assertTrue(np.isfinite(self.amounts).all())
        self.assertTrue(np.isfinite(self.illiq[1:]).all())
        self.assertTrue((self.amounts > 0).all())

    def test_signal_uses_only_trailing_30_completed_days(self):
        t = 100
        before = m.signal(self.illiq, t)
        changed = self.illiq.copy()
        changed[t + 1:] *= 1000
        np.testing.assert_array_equal(before, m.signal(changed, t))
        self.assertEqual(before.shape, (256,))

    def test_signal_is_finite_and_fixed_window(self):
        x = m.signal(self.illiq, 100)
        self.assertTrue(np.isfinite(x).all())
        with self.assertRaises(ValueError):
            m.signal(np.full_like(self.illiq, np.nan), 100)

    def test_direction_long_high_illiq_short_low_illiq(self):
        sig = np.arange(256, dtype=float)
        w = m.weights_from_signal(sig, self.symbols, "LS")
        self.assertEqual(int((w > 0).sum()), 64)
        self.assertEqual(int((w < 0).sum()), 64)
        self.assertTrue((w[192:] > 0).all())
        self.assertTrue((w[:64] < 0).all())
        self.assertAlmostEqual(float(w.sum()), 0.0)
        self.assertAlmostEqual(float(np.abs(w).sum()), 2.0)

    def test_ties_resolve_deterministically_by_symbol(self):
        w = m.weights_from_signal(np.zeros(256), self.symbols, "LS")
        low = sorted(self.symbols)[:64]
        high = sorted(self.symbols)[-64:]
        self.assertEqual(set(np.asarray(self.symbols)[w < 0]), set(low))
        self.assertEqual(set(np.asarray(self.symbols)[w > 0]), set(high))

    def test_weekly_schedule_and_boundaries(self):
        dev = [t for t in range(30, m.DEV) if t + 8 < m.DEV and (t - 30) % 7 == 0]
        val = [t for t in range(30, m.VAL) if t >= m.DEV and t + 8 < m.VAL and (t - 30) % 7 == 0]
        self.assertEqual((len(dev), len([t for t in dev if t >= 191]), len(val)), (58, 35, 19))
        self.assertLess(dev[-1] + 8, m.DEV)
        self.assertLess(val[-1] + 8, m.VAL)

    def test_funding_events_at_entry_and_exit_are_excluded(self):
        lo = int(m.CAL[100].value // 10**6)
        hi = int(m.CAL[107].value // 10**6)
        events = [(np.array([lo, lo + 1, hi - 1, hi], dtype="int64"),
                   np.array([.1, .01, .02, .1]))]
        w = np.zeros(256)
        w[0] = 1
        got = m.funding_pnl(w, self.opens, events, 100, 107)
        expected = -(.01 + .02 * self.opens[106, 0] / self.opens[100, 0])
        self.assertAlmostEqual(got, expected, 12)

    def test_incomplete_development_is_price_and_cost_only(self):
        rec = m.run_portfolio("LS", [30], self.symbols, self.opens, self.illiq,
                              self.events, 5, include_funding=False)
        self.assertIsNone(rec[0]["funding"])
        self.assertFalse(rec[0]["funding_included"])
        self.assertAlmostEqual(
            rec[0]["net"],
            rec[0]["price_gross"] - rec[0]["fee"] - rec[0]["slippage"]
            - rec[0]["close_fee"] - rec[0]["close_slippage"],
        )

    def test_costs_monotonically_reduce_net(self):
        idx = [30, 37]
        x = m.run_portfolio("LS", idx, self.symbols, self.opens, self.illiq, self.events, 0)
        y = m.run_portfolio("LS", idx, self.symbols, self.opens, self.illiq, self.events, 10)
        self.assertGreater(sum(r["net"] for r in x), sum(r["net"] for r in y))

    def test_metrics_and_bootstrap_are_deterministic(self):
        rows = [{"net": v, "gross_exposure": 2., "net_exposure": 0.,
                 "turnover": 2., "fee": .001, "slippage": .0005}
                for v in [.01, -.02, .03, -.01, .005, .002]]
        self.assertEqual(m.metrics(rows), m.metrics(rows))


if __name__ == "__main__":
    unittest.main()
