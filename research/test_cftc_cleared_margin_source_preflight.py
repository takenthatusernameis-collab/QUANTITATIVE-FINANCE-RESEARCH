"""Deterministic tests for the CFTC cleared-margin source preflight."""
import io
import unittest
from datetime import datetime

try:
    from openpyxl import Workbook
except ImportError:
    Workbook = None

from research.cftc_cleared_margin_source_preflight import (
    CFTC_HOST, CBOE_HOST, discover_reports, inspect_workbook, inspect_vix_csv,
    parse_date, report_month, safe_url, timing_assessment,
)


class CFTCClearedMarginPreflightTests(unittest.TestCase):
    def test_discovers_official_monthly_pair_from_index_links(self):
        html = """
        <a href="/sites/default/files/clearedmarginreports/CFTC%20ClearedMarginReport_Graph_OCT2026.pdf">PDF</a>
        <a href="/sites/default/files/clearedmarginreports/CFTC%20ClearedMarginReport%20Data_OCT2026.xlsx">Excel</a>
        """
        result = discover_reports(html)
        self.assertEqual(result["discovered_months"], ["2026-10"])
        self.assertEqual(result["complete_monthly_pairs"], 1)
        self.assertFalse(result["historical_snapshot_coverage_established"])

    def test_rejects_nonofficial_or_wrong_path_links(self):
        html = """
        <a href="https://example.com/clearedmarginreports/file_OCT2026.pdf">PDF</a>
        <a href="/sites/default/files/other/file_OCT2026.xlsx">Excel</a>
        """
        result = discover_reports(html)
        self.assertEqual(result["complete_monthly_pairs"], 0)
        self.assertEqual(len(result["rejected_links"]), 2)

    def test_parses_month_from_official_filename(self):
        self.assertEqual(
            report_month("https://www.cftc.gov/sites/default/files/clearedmarginreports/CFTC%20ClearedMarginReport%20Data_OCT2026.xlsx"),
            "2026-10",
        )
        self.assertIsNone(report_month("https://www.cftc.gov/file.xlsx"))

    def test_official_host_allowlists(self):
        self.assertTrue(safe_url(
            "https://www.cftc.gov/sites/default/files/clearedmarginreports/a_OCT2026.xlsx",
            CFTC_HOST, "/sites/default/files/clearedmarginreports/"
        ))
        self.assertFalse(safe_url(
            "https://evil.example/sites/default/files/clearedmarginreports/a_OCT2026.xlsx",
            CFTC_HOST, "/sites/default/files/clearedmarginreports/"
        ))
        self.assertTrue(safe_url(
            "https://cdn-api.cboe.com/api/global/us_indices/daily_prices/VIX_History.csv",
            CBOE_HOST, "/api/global/us_indices/daily_prices/"
        ))

    @unittest.skipIf(Workbook is None, "openpyxl is optional in the repository-wide unit-test environment")
    def test_inspects_workbook_date_columns(self):
        workbook = Workbook()
        sheet = workbook.active
        sheet.title = "Aggregate Initial Margin"
        sheet.append(["Report Date", "Total Initial Margin"])
        sheet.append([datetime(2025, 1, 31), 100.0])
        sheet.append([datetime(2025, 2, 28), 110.0])
        sheet.append([datetime(2025, 3, 31), 105.0])
        buffer = io.BytesIO()
        workbook.save(buffer)
        result = inspect_workbook(buffer.getvalue())
        self.assertEqual(result["sheet_count"], 1)
        self.assertEqual(result["unique_dates_across_sheets"], 3)
        self.assertEqual(result["first_date_across_sheets"], "2025-01-31")
        self.assertEqual(result["last_date_across_sheets"], "2025-03-31")

    def test_rejects_non_xlsx_signature(self):
        with self.assertRaises(ValueError):
            inspect_workbook(b"not-xlsx")

    @unittest.skipIf(Workbook is None, "openpyxl is optional in the repository-wide unit-test environment")
    def test_workbook_reports_month_coverage_and_non_attributable_composition_anchors(self):
        workbook = Workbook()
        sheet = workbook.active
        sheet.title = "CFTC ClearedMargin Data"
        sheet.append(["Business Date", "Total", "Futures", "CDS", "IRS"])
        rows = [
            ("2018-02-28", 100.0, 60.0, 20.0, 20.0),
            ("2018-03-30", 105.0, 61.0, 19.0, 25.0),
            ("2019-12-31", 120.0, 70.0, 25.0, 25.0),
            ("2020-01-31", 130.0, 72.0, 25.0, 33.0),
            ("2023-09-29", 150.0, 80.0, 30.0, 40.0),
            ("2023-10-31", 145.0, 79.0, 27.0, 39.0),
        ]
        for day, total, futures, cds, irs in rows:
            sheet.append([datetime.strptime(day, "%Y-%m-%d"), total, futures, cds, irs])
        buffer = io.BytesIO()
        workbook.save(buffer)
        result = inspect_workbook(buffer.getvalue())
        anchors = result["composition_transition_anchors"]
        self.assertEqual(len(anchors), 3)
        self.assertEqual(anchors[0]["before_report_date"], "2018-02-28")
        self.assertEqual(anchors[0]["after_report_date"], "2018-03-30")
        self.assertEqual(anchors[0]["dco_effect_attribution"], "NOT_IDENTIFIABLE_FROM_AGGREGATE_PANEL")
        cds_change = next(item for item in anchors[0]["component_changes"] if item["field"] == "CDS")
        self.assertEqual(cds_change["absolute_change"], -1.0)
        self.assertFalse(result["dco_level_breakdown_present"])
        self.assertFalse(result["unit_label_explicit_in_workbook"])

    def test_parses_vix_daily_closes_and_duplicate_dates(self):
        source = (
            "DATE,OPEN,HIGH,LOW,CLOSE\n"
            "01/02/1990,17.2,17.3,17.0,17.1\n"
            "01/03/1990,17.1,17.4,17.0,17.2\n"
            "01/03/1990,17.1,17.4,17.0,17.2\n"
        )
        result = inspect_vix_csv(source)
        self.assertEqual(result["valid_date_rows"], 3)
        self.assertEqual(result["unique_dates"], 2)
        self.assertEqual(result["duplicate_date_rows"], 1)
        self.assertEqual(result["first_date"], "1990-01-02")
        self.assertEqual(result["last_date"], "1990-01-03")

    def test_rejects_unknown_vix_csv_schema(self):
        with self.assertRaises(ValueError):
            inspect_vix_csv("timestamp,value\n1990-01-02,17.1\n")

    def test_parses_excel_and_csv_dates(self):
        self.assertEqual(parse_date(datetime(2026, 10, 30)).isoformat(), "2026-10-30")
        self.assertEqual(parse_date("10/30/2026").isoformat(), "2026-10-30")
        self.assertIsNone(parse_date("not a date"))

    def test_ten_business_day_language_is_not_a_hard_release_bound(self):
        source = (
            "The information will generally be updated within ten business days "
            "of the end of each month. Once posted, the CFTC does not revise this information. "
            "The posted report includes cumulative data from December 2013."
        )
        result = timing_assessment(source)
        self.assertTrue(result["general_ten_business_day_statement"])
        self.assertTrue(result["posted_report_no_revision_statement"])
        self.assertTrue(result["cumulative_history_from_december_2013_statement"])
        self.assertFalse(result["hard_historical_publication_bound_established"])


if __name__ == "__main__":
    unittest.main()
