import csv
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "analysis"))
import sortino_60_1_frequency_analysis as m


class Exact60x1ExtractionTests(unittest.TestCase):
    def write_grid(self, rows):
        tmp = tempfile.NamedTemporaryFile("w", encoding="utf-8", newline="", suffix=".csv", delete=False)
        with tmp:
            writer = csv.DictWriter(tmp, fieldnames=[
                "lookback_days", "holding_period_days", "frequency_days", "status",
                "sortino", "cagr", "cumulative_return", "annualized_volatility",
                "max_drawdown", "valid_daily_observations", "valid_holding_blocks",
                "intrablock_rebalance_events", "gross_rebalance_turnover_to_nav",
            ])
            writer.writeheader()
            writer.writerows(rows)
        return Path(tmp.name)

    def row(self, lookback, holding, cadence=0):
        return {
            "lookback_days": lookback, "holding_period_days": holding,
            "frequency_days": cadence, "status": "COMPUTED", "sortino": "1.25",
            "cagr": "0.12", "cumulative_return": "0.7",
            "annualized_volatility": "0.2", "max_drawdown": "-0.1",
            "valid_daily_observations": "500", "valid_holding_blocks": "20",
            "intrablock_rebalance_events": "0", "gross_rebalance_turnover_to_nav": "0",
        }

    def test_selects_exact_60_1_once_and_checks_independent_reader(self):
        path = self.write_grid([self.row(60, 1, 2), self.row(60, 2, 2)])
        try:
            selected, count = m.scan_grid(path, 2, expected_rows=2, require_complete_grid=False)
            self.assertEqual(count, 2)
            self.assertEqual(selected["lookback_days"], "60")
            self.assertEqual(selected["holding_period_days"], "1")
        finally:
            path.unlink()

    def test_duplicate_parameter_pair_is_rejected(self):
        path = self.write_grid([self.row(60, 1), self.row(60, 1)])
        try:
            with self.assertRaisesRegex(AssertionError, "duplicate parameter pair"):
                m.scan_grid(path, 0, expected_rows=2, require_complete_grid=False)
        finally:
            path.unlink()

    def test_missing_60_1_row_is_rejected(self):
        path = self.write_grid([self.row(60, 2), self.row(61, 1)])
        try:
            with self.assertRaisesRegex(AssertionError, "60/1 row missing"):
                m.scan_grid(path, 0, expected_rows=2, require_complete_grid=False)
        finally:
            path.unlink()

    def test_wrong_embedded_cadence_is_rejected(self):
        path = self.write_grid([self.row(60, 1, 3)])
        try:
            with self.assertRaisesRegex(AssertionError, "embedded cadence"):
                m.scan_grid(path, 2, expected_rows=1, require_complete_grid=False)
        finally:
            path.unlink()

    def test_nav_exhausted_is_not_evidence_eligible(self):
        row = {
            "status": "NAV_EXHAUSTED", "sortino": "",
            "valid_daily_observations": "1800", "valid_holding_blocks": "50",
        }
        self.assertFalse(m.is_eligible(row))

    def test_computed_row_requires_both_evidence_floors(self):
        row = {
            "status": "COMPUTED", "sortino": "1.25",
            "valid_daily_observations": "365", "valid_holding_blocks": "3",
        }
        self.assertTrue(m.is_eligible(row))
        row["valid_holding_blocks"] = "2"
        self.assertFalse(m.is_eligible(row))

    def test_percentage_change_is_undefined_for_zero_or_missing_baseline(self):
        self.assertIsNone(m.percentage_change(1.0, 0.0))
        self.assertIsNone(m.percentage_change(1.0, None))
        self.assertAlmostEqual(m.percentage_change(1.5, 1.0), 50.0)

    def test_one_day_holding_rejects_nonzero_intrablock_turnover(self):
        raw = self.row(60, 1, 14)
        raw["intrablock_rebalance_events"] = "1"
        with self.assertRaisesRegex(AssertionError, "unexpected intrablock_rebalance_events"):
            m.make_record(14, Path("synthetic.csv"), "0" * 64, 1, raw)

    def test_floating_point_noise_is_normalized_to_zero(self):
        self.assertEqual(m.absolute_delta(1.0, 1.0 + 1e-15), 0.0)
        self.assertEqual(m.percentage_change(1.0, 1.0 + 1e-15), 0.0)

    def test_boolean_diagnostics_are_compared_as_booleans(self):
        self.assertTrue(m.same_value("False", "false"))
        self.assertFalse(m.same_value("False", "True"))

    def test_insufficient_coverage_preserves_held_price_gap_diagnostics(self):
        raw = self.row(60, 1, 0)
        raw.update({
            "status": "INSUFFICIENT_HISTORY_OR_COVERAGE",
            "valid_daily_observations": "172",
            "valid_holding_blocks": "172",
            "calendar_daily_coverage": "0.09555555555555556",
            "invalid_holding_blocks": "1",
            "nav_exhausted": "False",
            "stop_index": "540",
        })
        result = m.make_record(0, Path("synthetic.csv"), "0" * 64, 1, raw)
        self.assertEqual(result["status"], "INSUFFICIENT_HISTORY_OR_COVERAGE")
        self.assertFalse(result["evidence_eligible"])
        self.assertEqual(result["invalid_holding_blocks"], "1")
        self.assertEqual(result["stop_index"], "540")
        self.assertEqual(result["nav_exhausted"], "False")


if __name__ == "__main__":
    unittest.main(verbosity=2)
