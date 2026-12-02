import io
import unittest
from datetime import datetime, timedelta

try:
    from openpyxl import Workbook
except ImportError:  # Installed by the task-specific source-preflight workflow.
    Workbook = None

from research.cftc_weekly_swaps_source_preflight import (
    EXPECTED_TERMS,
    SAMPLE_TARGETS,
    TRANSITION_SAMPLE_TARGETS,
    execution_exit_code,
    expected_reporting_period_end,
    extract_fx_ticket_panel,
    parse_archive_links,
    select_sample_reports,
    summarize_workbook,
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

    def test_sample_selection_is_confined_to_post_2018_fx_coverage(self):
        dates = [
            "2012-12-05", "2013-12-18", "2014-12-01", "2016-01-04",
            "2018-10-17", "2019-02-06", "2020-12-14", "2022-12-12",
            "2024-01-08", "2025-09-29", "2025-11-17", "2026-11-30",
        ]
        links = {day: f"https://www.cftc.gov/{day}.xlsx" for day in dates}
        samples = select_sample_reports(links)
        transition = select_sample_reports(
            links,
            targets=TRANSITION_SAMPLE_TARGETS,
            include_latest=False,
            include_earliest_post_2018=False,
        )
        selected = {item["publication_date"] for item in samples}
        selected.update(item["publication_date"] for item in transition)
        self.assertTrue(set(dates[4:]).issubset(selected))
        self.assertFalse(any(value < "2018-10-17" for value in selected))

    def test_sample_selector_can_exclude_transition_boundary_from_acceptance_samples(self):
        links = {
            "2018-10-17": "https://www.cftc.gov/2018-10-17.xlsx",
            "2018-10-24": "https://www.cftc.gov/2018-10-24.xlsx",
            "2018-11-07": "https://www.cftc.gov/2018-11-07.xlsx",
            "2026-11-30": "https://www.cftc.gov/2026-11-30.xlsx",
        }
        samples = select_sample_reports(
            links,
            targets=("2018-11-07",),
            include_latest=False,
            include_earliest_post_2018=False,
        )
        self.assertEqual([item["publication_date"] for item in samples], ["2018-11-07"])
        transition = select_sample_reports(
            links,
            targets=TRANSITION_SAMPLE_TARGETS[:2],
            include_latest=False,
            include_earliest_post_2018=False,
        )
        self.assertEqual([item["publication_date"] for item in transition], ["2018-10-17", "2018-10-24"])
        self.assertIn("2018-12-19", SAMPLE_TARGETS)
        self.assertIn("2019-02-06", TRANSITION_SAMPLE_TARGETS)
        self.assertIn("2026-01-05", SAMPLE_TARGETS)
        self.assertIn("2025-12-01", TRANSITION_SAMPLE_TARGETS)
        self.assertIn("2025-11-17", TRANSITION_SAMPLE_TARGETS)
        self.assertIn("2025-11-24", TRANSITION_SAMPLE_TARGETS)
        self.assertNotIn("2025-11-17", SAMPLE_TARGETS)
        self.assertNotIn("2025-11-24", SAMPLE_TARGETS)
        self.assertNotIn("2025-12-01", SAMPLE_TARGETS)

    def test_2025_catchup_publications_are_diagnostic_not_acceptance_samples(self):
        links = {
            "2025-11-17": "https://www.cftc.gov/2025-11-17.xlsx",
            "2025-11-24": "https://www.cftc.gov/2025-11-24.xlsx",
            "2025-12-01": "https://www.cftc.gov/2025-12-01.xlsx",
            "2025-12-29": "https://www.cftc.gov/2025-12-29.xlsx",
            "2026-01-05": "https://www.cftc.gov/2026-01-05.xlsx",
        }
        standard = select_sample_reports(
            links,
            targets=("2026-01-05",),
            include_latest=False,
            include_earliest_post_2018=False,
        )
        transition = select_sample_reports(
            links,
            targets=("2025-11-17", "2025-11-24", "2025-12-01", "2025-12-29"),
            include_latest=False,
            include_earliest_post_2018=False,
        )
        self.assertEqual([item["publication_date"] for item in standard], ["2026-01-05"])
        self.assertEqual(
            [item["publication_date"] for item in transition],
            ["2025-11-17", "2025-11-24", "2025-12-01", "2025-12-29"],
        )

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

    @unittest.skipIf(Workbook is None, "openpyxl is installed by the task-specific source-preflight workflow")
    def test_fx_ticket_panel_parses_five_fridays_and_reconciles_clearing_counts(self):
        workbook = Workbook()
        sheet = workbook.active
        sheet.title = "3"
        sheet.append(["Transaction Ticket Volume - All Tables (Transactions)"])
        dates = [datetime(2026, 10, 16) + timedelta(days=7 * index) for index in range(5)]
        sheet.append(["", *dates])
        sheet.append(["Total FX", 100, 110, 120, 130, 140])
        sheet.append(["Cleared", 20, 22, 24, 26, 28])
        sheet.append(["Uncleared", 80, 88, 96, 104, 112])
        panel = extract_fx_ticket_panel(sheet, "2026-11-13")
        self.assertTrue(panel["valid"], panel["errors"])
        self.assertEqual(panel["dates"], [value.date().isoformat() for value in dates])
        self.assertEqual(panel["total_fx_ticket_count"], [100, 110, 120, 130, 140])
        self.assertEqual(panel["uncleared_share"], [0.8] * 5)
        self.assertEqual(panel["max_cleared_plus_uncleared_error"], 0)

    @unittest.skipIf(Workbook is None, "openpyxl is installed by the task-specific source-preflight workflow")
    def test_missing_total_fx_row_returns_stable_fail_closed_schema(self):
        workbook = Workbook()
        sheet = workbook.active
        sheet.title = "3"
        sheet.append(["Transaction Ticket Volume"])
        dates = [datetime(2018, 9, 7) + timedelta(days=7 * index) for index in range(5)]
        sheet.append(["", *dates])
        sheet.append(["Total Interest Rate", 10, 11, 12, 13, 14])
        sheet.append(["Total Credit", 1, 2, 3, 4, 5])
        panel = extract_fx_ticket_panel(sheet, "2018-10-05")
        self.assertFalse(panel["valid"])
        self.assertIn("Total FX row is missing", panel["errors"][0])
        self.assertIn("latest_period_matches_reporting_period", panel)
        self.assertTrue(panel["latest_period_matches_reporting_period"])
        self.assertIn("max_cleared_plus_uncleared_error", panel)
        self.assertIsNone(panel["max_cleared_plus_uncleared_error"])

    @unittest.skipIf(Workbook is None, "openpyxl is installed by the task-specific source-preflight workflow")
    def test_fx_ticket_panel_rejects_nonweekly_dates_and_clearing_identity_breaks(self):
        workbook = Workbook()
        sheet = workbook.active
        sheet.title = "3"
        sheet.append(["Transaction Ticket Volume"])
        sheet.append(["", datetime(2026, 10, 16), datetime(2026, 10, 23), datetime(2026, 10, 30), datetime(2026, 11, 6), datetime(2026, 11, 12)])
        sheet.append(["Total FX", 100, 100, 100, 100, 100])
        sheet.append(["Cleared", 60, 60, 60, 60, 60])
        sheet.append(["Uncleared", 40, 40, 40, 40, 38])
        panel = extract_fx_ticket_panel(sheet, "2026-11-12")
        self.assertFalse(panel["valid"])
        self.assertTrue(any("Friday" in error for error in panel["errors"]))
        self.assertTrue(any("reconcile" in error for error in panel["errors"]))

    @unittest.skipIf(Workbook is None, "openpyxl is installed by the task-specific source-preflight workflow")
    def test_workbook_summary_records_hash_dates_and_fx_panel(self):
        workbook = Workbook()
        all_swaps = workbook.active
        all_swaps.title = "All Swaps"
        all_swaps.append(["Gross Notional Outstanding", "Transaction Dollar Volume", "Transaction Ticket Volume", "Cleared", "Uncleared", "Interest Rate", "Credit", "FX"])
        toc = workbook.create_sheet("Table of Contents")
        toc.append(["CFTC Swaps Report"])
        toc.append(["Release Date:", "11/30/2026"])
        toc.append(["Reporting Period As Of:", "11/13/2026"])
        toc.append(["3. Transaction Ticket Volume by Cleared Status"])
        panel = workbook.create_sheet("3")
        panel.append(["Transaction Ticket Volume - All Tables (Transactions)"])
        dates = [datetime(2026, 10, 16) + timedelta(days=7 * index) for index in range(5)]
        panel.append(["", *dates])
        panel.append(["Total FX", 100, 110, 120, 130, 140])
        panel.append(["Cleared", 20, 22, 24, 26, 28])
        panel.append(["Uncleared", 80, 88, 96, 104, 112])
        buffer = io.BytesIO()
        workbook.save(buffer)
        summary = summarize_workbook(buffer.getvalue(), "2026-11-30", "https://example.com/report.xlsx")
        self.assertEqual(summary["publication_date"], "2026-11-30")
        self.assertEqual(summary["expected_reporting_period_week_ending_under_documented_rule"], "2026-11-13")
        self.assertEqual(summary["release_date_in_workbook"], "2026-11-30")
        self.assertEqual(summary["reporting_period_as_of_in_workbook"], "2026-11-13")
        self.assertTrue(summary["release_date_matches_archive_label"])
        self.assertTrue(summary["reporting_period_matches_expected"])
        self.assertEqual(summary["table_of_contents_title_count"], 1)
        self.assertEqual(summary["sheet_count"], 3)
        self.assertEqual(len(summary["sha256"]), 64)
        self.assertEqual(set(summary["expected_terms_found"]), set(EXPECTED_TERMS))
        self.assertTrue(summary["fx_ticket_panel"]["valid"])
        self.assertEqual(summary["fx_ticket_panel"]["uncleared_share"], [0.8] * 5)

    def test_workbook_summary_rejects_non_xlsx_payload(self):
        with self.assertRaisesRegex(ValueError, "not an XLSX"):
            summarize_workbook(b"not-a-workbook", "2026-11-30", "https://example.com/report.xlsx")

    def test_completed_nonacceptance_is_a_valid_source_screen_result(self):
        self.assertEqual(execution_exit_code({"execution_status": "COMPLETED", "source_acceptance": "NOT_ACCEPTED"}), 0)
        self.assertEqual(execution_exit_code({"execution_status": "ERROR", "source_acceptance": "NOT_ACCEPTED"}), 1)


if __name__ == "__main__":
    unittest.main()
