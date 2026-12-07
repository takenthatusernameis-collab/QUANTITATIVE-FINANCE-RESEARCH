import datetime as dt
import math
import unittest

import mexc_volatility_compression as study


def bars_from_closes(closes):
    return [
        {
            "time": index * 86400,
            "open": close,
            "high": close * 1.01,
            "low": close * 0.99,
            "close": close,
        }
        for index, close in enumerate(closes)
    ]


class FeatureAndTargetTests(unittest.TestCase):
    def test_normalized_ranges_use_previous_completed_close(self):
        bars = [
            {"time": 0, "open": 10, "high": 11, "low": 9, "close": 10},
            {"time": 86400, "open": 10, "high": 12, "low": 8, "close": 11},
            {"time": 172800, "open": 11, "high": 12, "low": 10, "close": 11},
        ]
        ranges = study.normalized_daily_ranges(bars)
        self.assertEqual(ranges[0], None)
        self.assertAlmostEqual(ranges[1], 0.4)
        self.assertAlmostEqual(ranges[2], 0.2 / 11)

    def test_compression_windows_are_disjoint_and_exact_length(self):
        ranges = [None] + [float(value) for value in range(1, 66)]
        observed = study.compression_ratio(ranges, 65)
        expected = 63.0 / 30.5
        self.assertAlmostEqual(observed, expected)
        with self.assertRaises(ValueError):
            study.compression_ratio(ranges, 64)

    def test_zero_or_invalid_baseline_fails_closed(self):
        ranges = [None] + [0.0] * 65
        with self.assertRaises(ValueError):
            study.compression_ratio(ranges, 65)
        ranges[1] = float("nan")
        with self.assertRaises(ValueError):
            study.compression_ratio(ranges, 65)

    def test_forward_rv3_uses_only_three_closes_after_signal_close(self):
        bars = bars_from_closes([100.0, 110.0, 100.0, 100.0, 200.0])
        expected = math.sqrt(math.log(1.1) ** 2 + math.log(100 / 110) ** 2)
        self.assertAlmostEqual(study.forward_rv3(bars, 0), expected)
        with self.assertRaises(ValueError):
            study.forward_rv3(bars, 2)

    def test_signal_schedule_is_non_overlapping_and_uses_full_forward_target(self):
        indices = study.signal_indices(731)
        self.assertEqual(len(indices), 221)
        self.assertEqual(indices[0], 65)
        self.assertEqual(indices[-1], 725)
        self.assertTrue(all(right - left == 3 for left, right in zip(indices, indices[1:])))
        self.assertTrue(all(index + 3 <= 728 for index in indices))

    def test_common_calendar_rejects_gaps_instead_of_imputing(self):
        first = bars_from_closes([10, 11, 12, 13])
        second = [row for row in bars_from_closes([20, 21, 22, 23]) if row["time"] != 86400]
        with self.assertRaisesRegex(ValueError, "missing timestamp"):
            study.align_common_calendar({"A": first, "B": second}, ["A", "B"], expected_symbols=2)


class CrossSectionalTests(unittest.TestCase):
    def test_spearman_positive_and_negative_directions(self):
        self.assertAlmostEqual(study.spearman([1, 2, 3], [4, 5, 6]), 1.0)
        self.assertAlmostEqual(study.spearman([1, 2, 3], [6, 5, 4]), -1.0)

    def test_exact_bottom_and_top_quintiles_and_symbol_tiebreak(self):
        symbols = [f"S{index:03d}" for index in range(256)]
        values = {symbol: 1.0 for symbol in reversed(symbols)}
        groups = study.split_deciles(values, symbols)
        self.assertEqual([len(group) for group in groups], [25, 26, 25, 26, 26, 25, 26, 25, 26, 26])
        ordered = sorted(symbols, key=lambda symbol: (values[symbol], symbol))
        self.assertEqual(ordered[:51], symbols[:51])
        self.assertEqual(ordered[-51:], symbols[-51:])

    def test_low_compression_maps_to_high_rv_yields_negative_ic(self):
        symbols = [f"S{index:03d}" for index in range(256)]
        compression = {symbol: float(index) for index, symbol in enumerate(symbols)}
        forward = {symbol: float(256 - index) for index, symbol in enumerate(symbols)}
        row = study.event_diagnostics(
            "2025-02-10T00:00:00Z", 1, compression, forward, symbols
        )
        self.assertAlmostEqual(row["spearman_ic"], -1.0)
        self.assertGreater(row["bottom_to_top_mean_rv3_ratio"], 1.0)
        self.assertTrue(row["bottom_quintile_exceeds_top_mean"])

    def test_missing_symbol_fails_full_cohort_guard(self):
        symbols = [f"S{index:03d}" for index in range(256)]
        compression = {symbol: float(index) for index, symbol in enumerate(symbols)}
        forward = dict(compression)
        del forward[symbols[-1]]
        with self.assertRaises(ValueError):
            study.event_diagnostics("2025-02-10T00:00:00Z", 1, compression, forward, symbols)


class UncertaintyTests(unittest.TestCase):
    def test_circular_bootstrap_is_reproducible_and_descriptive(self):
        left = [(-1) ** index * 0.01 for index in range(30)]
        right = [1.0 + index / 100 for index in range(30)]
        first = study.circular_block_bootstrap(left, right, replications=100)
        second = study.circular_block_bootstrap(left, right, replications=100)
        self.assertEqual(first, second)
        self.assertEqual(first["replications"], 100)
        self.assertEqual(first["block_length_events"], 5)
        self.assertEqual(len(first["mean_ic_95_percentile_interval"]), 2)


if __name__ == "__main__":
    unittest.main(verbosity=2)
