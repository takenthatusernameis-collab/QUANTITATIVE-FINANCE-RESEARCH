from __future__ import annotations
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "research/experiments/20261216-daily-extreme-perpetual-event-study"))
sys.path.insert(0, str(ROOT / "research/experiments/20261214-idiosyncratic-volatility-premium"))

from core import directional_excursions, holm_adjust, next_observed_open_outcome, rank_extremes, stable_json_bytes, valid_daily_return
from portfolio_core import funding_pnl_fraction, rank_long_short, round_trip_cost_per_nav, sha256_parity, valid_forward_open_path
from portfolio_independent_reproduce import compute_peer_residuals

class EventStudyCoreTests(unittest.TestCase):
    def test_daily_return_requires_exact_adjacent_utc_day(self):
        self.assertAlmostEqual(valid_daily_return(0, 86400, 100, 110), 0.10)
        self.assertIsNone(valid_daily_return(0, 172800, 100, 110))
        self.assertIsNone(valid_daily_return(0, 86400, 0, 110))
        self.assertIsNone(valid_daily_return(0, 86400, 100, float("nan")))

    def test_extreme_ties_choose_lexically_first_symbol(self):
        result = rank_extremes([("Z", 0.2), ("B", 0.2), ("C", -0.3), ("A", -0.3)])
        self.assertEqual(result["winner_symbol"], "B")
        self.assertEqual(result["loser_symbol"], "A")
        self.assertEqual(result["winner_ties"], 2)
        self.assertEqual(result["loser_ties"], 2)

    def test_next_observed_open_entry_and_horizon_endpoint(self):
        result = next_observed_open_outcome([0, 86400, 259200, 345600], [90, 100, 110, 120], 0, 1)
        self.assertEqual(result["entry_ts"], 86400)
        self.assertEqual(result["exit_ts"], 259200)
        self.assertEqual(result["elapsed_hours"], 48)
        self.assertAlmostEqual(result["return"], 0.10)

    def test_next_open_rejects_missing_or_nonpositive_prices(self):
        self.assertIsNone(next_observed_open_outcome([0, 1, 2], [100, float("nan"), 110], 0, 1))
        self.assertIsNone(next_observed_open_outcome([0, 1, 2], [100, 0, 110], 0, 1))
        self.assertIsNone(next_observed_open_outcome([0, 1], [100, 110], 0, 1))

    def test_directional_excursions(self):
        long = directional_excursions(100, [101, 110], [95, 98], 1)
        short = directional_excursions(100, [101, 110], [95, 98], -1)
        self.assertAlmostEqual(long["mfe"], 0.10)
        self.assertAlmostEqual(long["mae"], -0.05)
        self.assertAlmostEqual(short["mfe"], 100 / 95 - 1)
        self.assertAlmostEqual(short["mae"], 100 / 110 - 1)

    def test_holm_adjustment(self):
        self.assertEqual(holm_adjust([0.04, 0.01, 0.03]), [0.06, 0.03, 0.06])

    def test_event_ledger_serialization_is_byte_deterministic(self):
        rows = [{"date": "2026-01-01", "winner": "AAA"}, {"date": "2026-01-02", "winner": "BBB"}]
        self.assertEqual(stable_json_bytes(rows), stable_json_bytes(rows))

class IndependentSignalReproductionTests(unittest.TestCase):
    def test_missing_asset_return_never_becomes_peer_only_residual(self):
        returns = __import__("numpy").array([
            [0.01, 0.02, 0.03, 0.04, 0.05, 0.06, 0.07, 0.08, 0.09, 0.10, 0.11],
            [float("nan"), 0.02, 0.03, 0.04, 0.05, 0.06, 0.07, 0.08, 0.09, 0.10, 0.11],
        ])
        result = compute_peer_residuals(returns, {"peer-group": list(range(11))}, minimum_peers=9)
        self.assertTrue(__import__("numpy").isfinite(result[0, 0]))
        self.assertTrue(__import__("numpy").isnan(result[1, 0]))
        self.assertTrue(__import__("numpy").isfinite(result[1, 1]))

    def test_peer_minimum_is_enforced(self):
        np = __import__("numpy")
        returns = np.array([[0.01, 0.02, 0.03, 0.04, 0.05, 0.06, 0.07, 0.08, 0.09]])
        result = compute_peer_residuals(returns, {"small": list(range(9))}, minimum_peers=9)
        self.assertTrue(np.isnan(result).all())


class PortfolioCoreTests(unittest.TestCase):
    def test_long_short_rank_and_stable_ties(self):
        rows = [(f"S{i:02d}", float(i)) for i in range(20)]
        longs, shorts = rank_long_short(rows)
        self.assertEqual(longs, ["S00", "S01", "S02", "S03"])
        self.assertEqual(shorts, ["S16", "S17", "S18", "S19"])
        tied = [(f"T{i}", 0.0) for i in range(20)]
        longs2, shorts2 = rank_long_short(tied)
        self.assertEqual(longs2, ["T0", "T1", "T10", "T11"])
        self.assertEqual(shorts2, ["T6", "T7", "T8", "T9"])

    def test_minimum_cohort_and_round_trip_cost(self):
        self.assertEqual(rank_long_short([("A", 1.0)] * 19), ([], []))
        self.assertAlmostEqual(round_trip_cost_per_nav(13), 0.0052)
        self.assertAlmostEqual(round_trip_cost_per_nav(13, 0.5, 1.0), 0.0039)

    def test_funding_sign_and_position_weight(self):
        self.assertAlmostEqual(funding_pnl_fraction(0.001, 1, 0.25), -0.00025)
        self.assertAlmostEqual(funding_pnl_fraction(0.001, -1, 0.25), 0.00025)

    def test_hash_split_and_forward_path_fail_closed(self):
        self.assertEqual(sha256_parity("BTC_USDT"), sha256_parity("BTC_USDT"))
        self.assertIn(sha256_parity("BTC_USDT"), (0, 1))
        self.assertTrue(valid_forward_open_path([1, 2, 3]))
        self.assertFalse(valid_forward_open_path([1, 0, 3]))
        self.assertFalse(valid_forward_open_path([1, float("nan"), 3]))

if __name__ == "__main__":
    unittest.main()
