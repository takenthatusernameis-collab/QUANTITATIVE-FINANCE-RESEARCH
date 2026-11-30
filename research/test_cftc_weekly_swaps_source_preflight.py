import io
import unittest
try:
    from openpyxl import Workbook
except ImportError:  # Installed by the task-specific source-preflight workflow.
    Workbook = None
from research.cftc_weekly_swaps_source_preflight import (
    EXPECTED_TERMS, execution_exit_code, expected_reporting_period_end, parse_archive_links, select_sample_reports, summarize_workbook,
)


class CFTCWeeklySwapsSourcePreflightTests(unittest.TestCase):
    def test_archive_parser_accepts_only_cftc_xlsx_links_and_normalizes_dates(self):
        html = """
        <a href="/sites/default/files/2026-11/CFTC_Swaps_Report_11_23_2026.xlsx">latest</a>
        <a href="https://www.cftc.gov/sites/default/files/2024-01/CFTC_Swaps_Report_01_08_2024.xlsx">old</a>
        <a href="https://example.com/CFTC_Swaps_Report_01_08_2024.xlsx">external</a>
        <a href="/sites/default/files/2026-11/CFTC_Swaps_Report_13_40_2026.xlsx">invalid</a>
        """
        links, stats = parse_archive_links(html)
        self.assertEqual(list(links), ["2024-01-08", "2026-11-23"])
        self.assertEqual(stats["rejected_non_cftc_hosts"], 1)
        self.assertEqual(stats["invalid_filename_dates"], 1)
        self.assertEqual(stats["unique_report_dates"], 2)

    def test_archive_parser_records_conflicting_duplicate_publication_dates(self):
        html = """
        <a href="/sites/default/files/2026-11/CFTC_Swaps_Report_11_23_2026.xlsx">one</a>
        <a href="/sites/default/files/2026-12/CFTC_Swaps_Report_11_23_2026.xlsx">two</a>
        """
        links, stats = parse_archive_links(html)
        self.assertEqual(len(links), 1)
        self.assertEqual(stats["duplicate_date_conflicts"], ["2026-11-23"])

    def test_sample_selection_covers_anchors_and_latest_report(self):
        dates = ["2012-12-05", "2013-12-18", "2014-12-01", "2016-01-04", "2018-07-02", "2018-10-15", "2020-12-02", "2020-12-14", "2022-01-03", "2024-01-01", "2026-11-23"]
        links = {day: f"https://www.cftc.gov/{day}.xlsx" for day in dates}
        samples = select_sample_reports(links)
        selected = {item["publication_date"] for item in samples}
        self.assertTrue(set(dates).issubset(selected))
        self.assertIn("latest_available", {item["requested_anchor"] for item in samples})

    @unittest.skipIf(Workbook is None, "openpyxl is installed by the task-specific source-preflight workflow")
    def test_workbook_summary_records_hash_sheets_and_expected_labels(self):
        workbook = Workbook()
        ws = workbook.active
        ws.title = "All Swaps"
        ws.append(["Gross Notional Outstanding", "Transaction Dollar Volume", "Transaction Ticket Volume"])
        ws.append(["Cleared", "Uncleared", "Interest Rate", "Credit", "FX"])
        toc = workbook.create_sheet("Table of Contents")
        toc.append(["CFTC Swaps Report"])
        toc.append(["Release Date:", "11/23/2026"])
        toc.append(["Reporting Period As Of:", "11/06/2026"])
        toc.append(["1. Gross Notional Outstanding by Cleared Status"])
        extra = workbook.create_sheet("Interest Rate Swaps")
        extra.append(["USD", "Cleared", "Uncleared", "Notional"])
        buffer = io.BytesIO()
        workbook.save(buffer)
        summary = summarize_workbook(buffer.getvalue(), "2026-11-23", "https://example.com/report.xlsx")
        self.assertEqual(summary["publication_date"], "2026-11-23")
        self.assertEqual(summary["expected_reporting_period_week_ending_under_documented_rule"], "2026-11-06")
        self.assertEqual(summary["release_date_in_workbook"], "2026-11-23")
        self.assertEqual(summary["reporting_period_as_of_in_workbook"], "2026-11-06")
        self.assertTrue(summary["release_date_matches_archive_label"])
        self.assertTrue(summary["reporting_period_matches_expected"])
        self.assertEqual(summary["table_of_contents_title_count"], 1)
        self.assertEqual(summary["sheet_count"], 3)
        self.assertEqual(len(summary["sha256"]), 64)
        self.assertEqual(set(summary["expected_terms_found"]), set(EXPECTED_TERMS))
        self.assertEqual(summary["sheets"][0]["name"], "All Swaps")

    def test_documented_reporting_period_covers_historical_and_current_schedules(self):
        self.assertEqual(expected_reporting_period_end("2012-12-05").isoformat(), "2012-11-23")
        self.assertEqual(expected_reporting_period_end("2013-12-18").isoformat(), "2013-12-06")
        self.assertEqual(expected_reporting_period_end("2014-12-03").isoformat(), "2014-11-21")
        self.assertEqual(expected_reporting_period_end("2016-01-06").isoformat(), "2015-12-25")
        self.assertEqual(expected_reporting_period_end("2018-07-05").isoformat(), "2018-06-22")
        self.assertEqual(expected_reporting_period_end("2020-12-02").isoformat(), "2020-11-20")
        self.assertEqual(expected_reporting_period_end("2020-12-14").isoformat(), "2020-11-27")
        self.assertEqual(expected_reporting_period_end("2026-11-30").isoformat(), "2026-11-13")
        self.assertEqual(expected_reporting_period_end("2026-12-01").isoformat(), "2026-11-13")
        self.assertIsNone(expected_reporting_period_end("2026-12-04"))

    def test_workbook_summary_rejects_non_xlsx_payload(self):
        with self.assertRaisesRegex(ValueError, "not an XLSX"):
            summarize_workbook(b"not-a-workbook", "2026-11-23", "https://example.com/report.xlsx")

    def test_completed_nonacceptance_is_a_valid_source_screen_result(self):
        self.assertEqual(execution_exit_code({"execution_status": "COMPLETED", "source_acceptance": "NOT_ACCEPTED"}), 0)
        self.assertEqual(execution_exit_code({"execution_status": "ERROR", "source_acceptance": "NOT_ACCEPTED"}), 1)


if __name__ == "__main__":
    unittest.main()
