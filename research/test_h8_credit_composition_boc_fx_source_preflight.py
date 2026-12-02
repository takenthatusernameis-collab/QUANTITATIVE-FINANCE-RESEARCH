from __future__ import annotations

import json
import unittest
from datetime import date, timedelta
from decimal import Decimal

from research.h8_credit_composition_boc_fx_source_preflight import (
    assess_boc_revision_policy, build_aligned_windows, build_usd_crosses,
    parse_alfred_observation_bounds, parse_boc_group, parse_boc_observations,
    parse_h8_release_dates, parse_h8_release_index, parse_initial_release_rows,
    parse_series_metadata,
    reconcile_feature_series,
)


class H8BocSourcePreflightTests(unittest.TestCase):
    def test_h8_release_index_parses_official_json_calendar_and_last_update(self):
        html = b"""
        <html><body>
          <div id="releaseData"></div>
          <script>$.getJSON("releaseDates.json", function (data) {});</script>
          <p>Last Update: November 27, 2026</p>
        </body></html>
        """
        calendar = json.dumps([
            {"yearValue": "2026", "Months": [
                {"MonthName": "November", "Dates": ["20261120", "20261127", "20261127"]}
            ]},
            {"yearValue": 2025, "Months": [
                {"MonthName": "December", "Dates": ["20251205", "20251212"]}
            ]},
        ]).encode()
        result = parse_h8_release_index(html, calendar)
        self.assertEqual(
            result["release_dates"],
            ["2025-12-05", "2025-12-12", "2026-11-20", "2026-11-27"],
        )
        self.assertEqual(result["duplicate_release_date_count"], 1)
        self.assertTrue(result["latest_link_matches_last_update"])
        self.assertEqual(result["release_dates_json_url"], "https://www.federalreserve.gov/releases/h8/releaseDates.json")

    def test_h8_release_dates_reject_invalid_calendar_date_and_wrong_month(self):
        invalid_date = json.dumps([
            {"yearValue": "2026", "Months": [{"MonthName": "November", "Dates": ["20261131"]}]}
        ]).encode()
        wrong_month = json.dumps([
            {"yearValue": "2026", "Months": [{"MonthName": "November", "Dates": ["20261030"]}]}
        ]).encode()
        with self.assertRaises(ValueError):
            parse_h8_release_dates(invalid_date)
        with self.assertRaises(ValueError):
            parse_h8_release_dates(wrong_month)

    def test_h8_release_index_rejects_missing_last_update(self):
        calendar = json.dumps([
            {"yearValue": "2026", "Months": [{"MonthName": "November", "Dates": ["20261127"]}]}
        ]).encode()
        with self.assertRaises(ValueError):
            parse_h8_release_index(b"<html><body>No last update</body></html>", calendar)

    def test_alfred_observation_bounds_use_series_specific_form_defaults(self):
        html = b"""
        <form method="post">
          <input type="text" name="form[obs_start_date]" value="1973-01-03">
          <input type="text" name="form[obs_end_date]" value="2026-11-18">
        </form>
        """
        self.assertEqual(
            parse_alfred_observation_bounds(html),
            {"start_date": "1973-01-03", "end_date": "2026-11-18"},
        )

    def test_alfred_observation_bounds_reject_missing_or_reversed_dates(self):
        with self.assertRaises(ValueError):
            parse_alfred_observation_bounds(b'<input name="form[obs_end_date]" value="2026-11-18">')
        reversed_bounds = b"""
        <input name="form[obs_start_date]" value="2026-12-01">
        <input name="form[obs_end_date]" value="2026-11-18">
        """
        with self.assertRaises(ValueError):
            parse_alfred_observation_bounds(reversed_bounds)

    def test_series_metadata_preserves_totll_title_intervals_and_stable_units(self):
        html = b"""
        <table>
          <tr><td><strong>Title</strong></td><td><strong>Release Dates</strong></td></tr>
          <tr><td>Loans and Leases in Bank Credit, All Commercial Banks</td><td>1996-12-06</td><td>2019-08-08</td></tr>
          <tr><td>Loans and Leases In Bank Credit, All Commercial Banks</td><td>2019-08-09</td><td>2019-10-24</td></tr>
          <tr><td>Loans and Leases in Bank Credit, All Commercial Banks</td><td>2019-10-25</td><td>2026-11-27</td></tr>
          <tr><td><strong>Units</strong></td><td>&nbsp;</td><td>&nbsp;</td></tr>
          <tr><td>Billions of U.S. Dollars</td><td>1996-12-06</td><td>2026-11-27</td></tr>
          <tr><td><strong>Frequency</strong></td><td>&nbsp;</td><td>&nbsp;</td></tr>
          <tr><td>Weekly, Ending Wednesday</td><td>1996-12-06</td><td>2026-11-27</td></tr>
          <tr><td><strong>Seasonal Adjustment</strong></td><td>&nbsp;</td><td>&nbsp;</td></tr>
          <tr><td>Seasonally Adjusted</td><td>1996-12-06</td><td>2026-11-27</td></tr>
        </table>
        """
        result = parse_series_metadata(html)
        self.assertEqual(len(result["title_intervals"]), 3)
        self.assertEqual(result["title_intervals"][1]["start"], "2019-08-09")
        self.assertEqual(result["title_intervals"][2]["start"], "2019-10-25")
        self.assertTrue(result["unit_labels_consistent"])
        self.assertTrue(result["frequency_labels_consistent"])
        self.assertTrue(result["seasonal_adjustment_labels_consistent"])
        self.assertTrue(result["metadata_intervals_contiguous"])

    def test_series_metadata_rejects_missing_unit_history(self):
        html = b"""
        <table>
          <tr><th>Title</th><th>Release Dates</th></tr>
          <tr><td>Test</td><td>1996-12-06</td><td>2026-11-27</td></tr>
          <tr><th>Frequency</th><th>Release Dates</th></tr>
          <tr><td>Weekly, Ending Wednesday</td><td>1996-12-06</td><td>2026-11-27</td></tr>
          <tr><th>Seasonal Adjustment</th><th>Release Dates</th></tr>
          <tr><td>Seasonally Adjusted</td><td>1996-12-06</td><td>2026-11-27</td></tr>
        </table>
        """
        with self.assertRaises(ValueError):
            parse_series_metadata(html)

    def test_initial_release_rows_parse_series_value_and_realtime_date(self):
        payload = (
            "observation_date\tTOTCI\trealtime_start_date\n"
            "2026-11-11\t3018.2743\t2026-11-20\n"
            "2026-11-18\t3007.4514\t2026-11-27\n"
        ).encode()
        rows, headers = parse_initial_release_rows(payload, "TOTCI")
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[1]["value"], Decimal("3007.4514"))
        self.assertEqual(rows[1]["realtime_start_date"], "2026-11-27")
        self.assertEqual(len(headers), 3)

    def test_reconciliation_detects_duplicate_missing_invalid_and_unmatched_dates(self):
        rows = [
            {"observation_date": "2026-11-04", "realtime_start_date": "2026-11-06", "value": Decimal("10")},
            {"observation_date": "2026-11-11", "realtime_start_date": "2026-11-13", "value": Decimal("11")},
            {"observation_date": "2026-11-11", "realtime_start_date": "2026-11-13", "value": Decimal("11")},
            {"observation_date": "2026-11-18", "realtime_start_date": "2026-11-28", "value": Decimal("NaN")},
        ]
        result = reconcile_feature_series(
            rows, {"2026-11-04": Decimal("10"), "2026-11-11": Decimal("11")},
            {"2026-11-06", "2026-11-13"},
        )
        self.assertEqual(result["duplicate_observation_dates"], ["2026-11-11"])
        self.assertEqual(result["unmatched_alfred_release_date_count"], 1)
        self.assertEqual(result["invalid_observations"][0]["reason"], "non_finite_or_non_positive")
        self.assertEqual(result["weekly_frequency_gap_count"], 0)

    def test_boc_group_excludes_usd_identity_and_selects_currency_codes(self):
        group = {"groupDetail": {"name": "FX_RATES_DAILY", "groupSeries": {
            "FXUSDCAD": {"label": "USD/CAD"},
            **{f"FX{code}CAD": {"label": f"{code}/CAD"} for code in (
                "AUD", "BRL", "CNY", "EUR", "HKD", "INR", "IDR", "JPY", "MYR",
                "MXN", "NZD", "NOK", "PEN", "PLN", "SGD", "ZAR", "KRW", "SEK",
                "CHF", "TWD", "THB", "TRY", "GBP",
            )},
            "NOT_A_RATE": {"label": "other"},
        }}}
        result = parse_boc_group(json.dumps(group).encode())
        self.assertNotIn("USD", [x[2:5] for x in result["eligible_foreign_series_codes"]])
        self.assertEqual(result["eligible_foreign_series_count"], 23)
        self.assertEqual(result["usd_denominator_series"], "FXUSDCAD")

    def test_boc_observation_parser_counts_invalid_and_missing_values(self):
        codes = ["FXAUDCAD", "FXUSDCAD"]
        payload = json.dumps({"observations": [
            {"d": "2026-12-01", "FXAUDCAD": [{"v": "0.95"}], "FXUSDCAD": [{"v": "1.42"}]},
            {"d": "2026-12-02", "FXAUDCAD": [{"v": "-1"}], "FXUSDCAD": [{"v": "1.43"}]},
        ]}).encode()
        rows, summary = parse_boc_observations(payload, codes)
        self.assertEqual(rows["2026-12-01"]["AUD"], Decimal("0.95"))
        self.assertEqual(summary["invalid_value_count"], 1)
        self.assertEqual(summary["missing_currency_value_count"], 0)

    def test_usd_crosses_use_cad_per_currency_divided_by_cad_per_usd(self):
        rows = {"2026-12-01": {"USD": Decimal("1.4"), "EUR": Decimal("1.5")}}
        result = build_usd_crosses(rows)
        self.assertEqual(result["2026-12-01"]["EUR"], Decimal("1.5") / Decimal("1.4"))
        self.assertEqual(result["2026-12-01"]["CAD"], Decimal(1) / Decimal("1.4"))
        self.assertNotIn("USD", result["2026-12-01"])

    def test_aligned_windows_exclude_same_day_and_require_five_post_signal_intervals(self):
        dates, current = [], date(2026, 1, 5)
        while len(dates) < 70:
            if current.weekday() < 5:
                dates.append(current.isoformat())
            current += timedelta(days=1)
        rates = {}
        for i, d in enumerate(dates):
            rates[d] = {"USD": Decimal("1.4")}
            for j in range(20):
                rates[d][f"C{j:02d}"] = Decimal("1.0") + Decimal(i + j + 1) / Decimal("10000")
        release = dates[30]
        result = build_aligned_windows([release], rates, start_date=date(2026, 1, 5))
        self.assertEqual(result["non_overlapping_complete_windows"], 1)
        self.assertEqual(result["first_window"]["baseline_date"], dates[29])
        self.assertEqual(result["first_window"]["target_start_date"], dates[31])
        self.assertEqual(result["first_window"]["target_end_date"], dates[36])
        self.assertEqual(result["minimum_currencies_per_interval"], 21)

    def test_aligned_windows_require_twenty_common_currencies_per_interval(self):
        dates, current = [], date(2026, 1, 5)
        while len(dates) < 70:
            if current.weekday() < 5:
                dates.append(current.isoformat())
            current += timedelta(days=1)
        rates = {d: {"USD": Decimal("1.4"), **{f"C{i:02d}": Decimal("1.0") for i in range(18)}} for d in dates}
        result = build_aligned_windows([dates[30]], rates, start_date=date(2026, 1, 5))
        self.assertEqual(result["non_overlapping_complete_windows"], 0)
        self.assertEqual(result["incomplete_windows"], 1)

    def test_revision_policy_fails_closed_without_versioned_api_or_observation_fields(self):
        spec = b"paths:\n  /groups/{groupName}/{format}:\n  /observations/group/{groupName}/{format}:\n"
        background = b"<html><body>Methodology changes are announced on this page.</body></html>"
        result = assess_boc_revision_policy(spec, background, ["d", "FXAUDCAD"])
        self.assertFalse(result["authoritative_per_observation_first_release_or_revision_history"])
        self.assertEqual(result["decision"], "NOT_ESTABLISHED")


if __name__ == "__main__":
    unittest.main()
