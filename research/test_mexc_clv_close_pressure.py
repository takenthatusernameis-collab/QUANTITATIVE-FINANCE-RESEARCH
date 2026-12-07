import csv
import datetime as dt
import tempfile
from pathlib import Path
import math
import unittest

import mexc_clv_close_pressure as s


class CLVTests(unittest.TestCase):
    def test_close_at_high_is_plus_one(self):
        self.assertAlmostEqual(s.clv(12.0, 8.0, 12.0), 1.0)

    def test_close_at_low_is_minus_one(self):
        self.assertAlmostEqual(s.clv(12.0, 8.0, 8.0), -1.0)

    def test_midpoint_close_is_zero(self):
        self.assertAlmostEqual(s.clv(12.0, 8.0, 10.0), 0.0)

    def test_zero_range_candle_maps_to_zero(self):
        self.assertEqual(s.clv(10.0, 10.0, 10.0), 0.0)

    def test_invalid_ohlc_and_nonfinite_inputs_fail_closed(self):
        with self.assertRaises(ValueError):
            s.clv(8.0, 12.0, 10.0)
        with self.assertRaises(ValueError):
            s.clv(12.0, 8.0, float("nan"))


class CrossSectionTests(unittest.TestCase):
    def test_rankdata_uses_average_ranks_for_ties(self):
        self.assertEqual(s.rankdata([4.0, 2.0, 2.0, 9.0]), [3.0, 1.5, 1.5, 4.0])

    def test_spearman_perfect_positive_and_negative(self):
        self.assertAlmostEqual(s.spearman([1, 2, 3, 4], [10, 20, 30, 40]), 1.0)
        self.assertAlmostEqual(s.spearman([1, 2, 3, 4], [40, 30, 20, 10]), -1.0)

    def test_equal_values_return_zero_rank_correlation(self):
        self.assertEqual(s.spearman([1, 1, 1], [1, 2, 3]), 0.0)

    def test_buckets_are_exactly_51_each_for_256_symbols(self):
        values = {f"S{i:03d}": float(i) for i in range(256)}
        longs, shorts = s.choose_buckets(values)
        self.assertEqual(len(longs), 51)
        self.assertEqual(len(shorts), 51)
        self.assertFalse(set(longs) & set(shorts))
        self.assertEqual(longs[0], "S205")
        self.assertEqual(longs[-1], "S255")
        self.assertEqual(shorts[0], "S000")
        self.assertEqual(shorts[-1], "S050")

    def test_tied_clv_selection_uses_symbol_as_deterministic_tiebreak(self):
        values = {symbol: 0.0 for symbol in ["D", "C", "B", "A"]}
        longs, shorts = s.choose_buckets(values, bucket_count=1)
        self.assertEqual(shorts, ["A"])
        self.assertEqual(longs, ["D"])

    def test_portfolio_is_one_x_gross_and_net_neutral(self):
        weights = s.portfolio_weights(["A", "B"], ["C", "D"])
        self.assertAlmostEqual(sum(abs(x) for x in weights.values()), 1.0)
        self.assertAlmostEqual(sum(weights.values()), 0.0)
        self.assertAlmostEqual(weights["A"], 0.25)
        self.assertAlmostEqual(weights["C"], -0.25)

    def test_bucket_validation_rejects_overlap(self):
        with self.assertRaises(ValueError):
            s.portfolio_weights(["A", "B"], ["B", "C"])


class TimingAndAccountingTests(unittest.TestCase):
    def test_three_day_signals_are_non_overlapping(self):
        indices = s.non_overlapping_signal_indices(0, 10, hold_days=3, step_days=3)
        self.assertEqual(indices, [0, 3, 6])
        intervals = [(index + 1, index + 4) for index in indices]
        for left, right in zip(intervals, intervals[1:]):
            self.assertEqual(left[1], right[0])

    def test_overlapping_signal_frequency_is_rejected(self):
        with self.assertRaises(ValueError):
            s.non_overlapping_signal_indices(0, 10, hold_days=3, step_days=2)

    def test_three_day_window_ends_at_final_available_open(self):
        indices = s.non_overlapping_signal_indices(192, 730, hold_days=3, step_days=3)
        self.assertEqual(len(indices), 179)
        self.assertEqual(indices[0], 192)
        self.assertEqual(indices[-1] + 4, 730)

    def test_turnover_includes_closing_and_replacing_positions(self):
        previous = {"A": 0.5, "B": -0.5}
        current = {"C": 0.5, "D": -0.5}
        self.assertAlmostEqual(s.weight_turnover(previous, current, ["A", "B", "C", "D"]), 2.0)

    def test_turnover_is_zero_when_weights_are_unchanged(self):
        weights = {"A": 0.5, "B": -0.5}
        self.assertEqual(s.weight_turnover(weights, weights, ["A", "B"]), 0.0)

    def test_positive_funding_is_a_cost_to_longs_and_benefit_to_shorts(self):
        pnl = s.realized_funding_pnl(
            {"LONG": 0.5, "SHORT": -0.5},
            {"LONG": 0.0002, "SHORT": 0.0001},
        )
        self.assertAlmostEqual(pnl, -0.00005)

    def test_bootstrap_is_reproducible(self):
        values = [0.001 * ((index % 7) - 3) for index in range(54)]
        self.assertEqual(
            s.moving_block_bootstrap(values, "sum"),
            s.moving_block_bootstrap(values, "sum"),
        )
        self.assertEqual(
            s.moving_block_bootstrap(values, "mean")["replications"],
            2000,
        )


    def test_csv_writer_preserves_fields_added_only_by_later_events(self):
        rows = [
            {"event": 1, "net_pnl": 0.01},
            {"event": 2, "net_pnl": -0.02, "terminal_flatten_cost": 0.001},
        ]
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "events.csv"
            s.write_csv(path, rows)
            with path.open(newline="", encoding="utf-8") as handle:
                parsed = list(csv.DictReader(handle))
        self.assertEqual(len(parsed), 2)
        self.assertEqual(parsed[0]["terminal_flatten_cost"], "")
        self.assertEqual(parsed[1]["terminal_flatten_cost"], "0.001")

    def test_metrics_use_fixed_initial_capital_additive_pnl(self):
        result = s.performance_metrics([0.01, -0.005, 0.002])
        self.assertAlmostEqual(result["total_return_additive_initial_capital"], 0.007)
        self.assertAlmostEqual(result["ending_nav_additive_initial_capital"], 1.007)
        self.assertEqual(result["events"], 3)


if __name__ == "__main__":
    unittest.main(verbosity=2)
