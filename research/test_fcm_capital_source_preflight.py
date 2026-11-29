import io
import unittest
try:
    from openpyxl import Workbook
except ImportError:
    Workbook = None

from research.fcm_capital_source_preflight import (
    compare_panels, coverage_summary, execution_exit_code, expected_months,
    inspect_excel, parse_listing_html, parse_report_date,
)


class FCMSourcePreflightTests(unittest.TestCase):
    def test_parse_report_date_accepts_legacy_punctuation(self):
        self.assertEqual(parse_report_date("September 30. 2025"), "2025-09-30")
        self.assertEqual(parse_report_date("March 31, 2002"), "2002-03-31")

    def test_parse_listing_pairs_pdf_and_excel_anchors(self):
        html = """
        <table>
          <tr><td>September 30. 2025</td><td><a href="/report.pdf">PDF</a></td><td><a href="/report.xlsx">Excel</a></td></tr>
          <tr><td>October 31, 2025</td><td><a href="/next.pdf">PDF file</a></td><td><a href="/next.xlsx">Excel sheet</a></td></tr>
        </table>
        """
        parsed = parse_listing_html(html, "https://www.cftc.gov/current/index.htm")
        self.assertEqual(parsed["reports"]["2025-09-30"]["pdf"], "https://www.cftc.gov/report.pdf")
        self.assertEqual(parsed["reports"]["2025-09-30"]["excel"], "https://www.cftc.gov/report.xlsx")
        self.assertEqual(parsed["reports"]["2025-10-31"]["pdf"], "https://www.cftc.gov/next.pdf")
        self.assertEqual(parsed["reports"]["2025-10-31"]["excel"], "https://www.cftc.gov/next.xlsx")
        self.assertEqual(parsed["unresolved_links"], [])

    def test_expected_months_is_inclusive(self):
        self.assertEqual(expected_months("2002-03-01", "2002-05-31"), ["2002-03", "2002-04", "2002-05"])

    def test_coverage_summary_detects_missing_months_and_links(self):
        reports = {
            "2002-03-31": {"pdf": "a.pdf", "excel": "a.xlsx"},
            "2002-05-31": {"pdf": "b.pdf", "excel": None},
        }
        summary = coverage_summary(reports)
        self.assertEqual(summary["missing_months"], ["2002-04"])
        self.assertEqual(summary["incomplete_report_dates"], ["2002-05-31"])
        self.assertFalse(summary["all_month_slots_present"])
        self.assertFalse(summary["all_report_dates_have_pdf_and_excel"])

    @unittest.skipIf(Workbook is None, "openpyxl is installed by the task-specific source-preflight workflow")
    def test_inspect_excel_finds_header_and_firm_rows(self):
        wb = Workbook()
        ws = wb.active
        ws.title = "Financial Data"
        ws.append(["Selected FCM Financial Data"])
        ws.append(["As of date", "2026-09-30"])
        ws.append(["Firm Name", "Reg As", "DSRO", "Adjusted Net Capital",
                   "Net Capital Requirement", "Excess Net Capital", "Customers 4d(a)(2) Seg Required"])
        ws.append(["Alpha Futures LLC", "FCM", "NFA", 100, 10, 90, 50])
        ws.append(["Beta Clearing Inc", "FCM BD", "CME", 200, 20, 180, 75])
        data = io.BytesIO()
        wb.save(data)
        wb.close()
        result = inspect_excel(data.getvalue())
        self.assertEqual(result["firm_row_count"], 2)
        self.assertEqual(result["unique_firm_count"], 2)
        self.assertEqual(result["registration_counts"], {"FCM": 1, "FCM BD": 1})
        self.assertTrue(result["required_field_presence"]["adjusted_net_capital"])
        self.assertTrue(result["required_field_presence"]["customer_seg_required"])
        self.assertEqual(result["registration_counts"], {"FCM": 1, "FCM BD": 1})

    def test_inspect_legacy_xls_uses_xlrd_and_preserves_format(self):
        import sys
        import types
        from unittest.mock import patch

        class FakeSheet:
            name = "Financial Data"
            nrows = 5
            def row_values(self, index):
                rows = [
                    ["Selected FCM Financial Data"],
                    ["As of date", "2026-09-30"],
                    ["Firm Name", "Reg As", "DSRO", "Adjusted Net Capital", "Net Capital Requirement", "Excess Net Capital"],
                    ["Alpha Futures LLC", "FCM", "NFA", 100, 10, 90],
                    ["Beta Clearing Inc", "FCM BD", "CME", 200, 20, 180],
                ]
                return rows[index]

        class FakeBook:
            def sheets(self):
                return [FakeSheet()]

        fake_xlrd = types.SimpleNamespace(open_workbook=lambda **kwargs: FakeBook())
        with patch.dict(sys.modules, {"xlrd": fake_xlrd}):
            result = inspect_excel(bytes.fromhex("D0CF11E0A1B11AE1") + b"legacy-xls-fixture")
        self.assertEqual(result["workbook_format"], "xls")
        self.assertEqual(result["firm_row_count"], 2)

    def test_legacy_header_inference_uses_unlabelled_name_column_before_dsro(self):
        from research.fcm_capital_source_preflight import _summarize_excel_sheets
        rows = [
            ("", "", "B/D?", "DSRO", "A/O", "Adjusted", "Net Capital", "Risk Based", "Excess", "Customers'", "Customer"),
            ("", "", "", "", "", "Net Capital", "Requirement", "Requirement", "Net Capital", "Seg Required", "Part 30 Secured"),
            ("Alpha Futures LLC", "FCM", "BD", "NFA", "03/31/02", 100, 10, 5, 90, 50, 25),
            ("Beta Clearing Inc", "FCM", "", "CME", "03/31/02", 200, 20, 10, 180, 75, 30),
        ]
        result = _summarize_excel_sheets([("Legacy", rows)], {"format": "xls"})
        self.assertEqual(result["firm_row_count"], 2)
        self.assertEqual(result["sheets"][0]["header_height"], 2)
        self.assertEqual(result["sheets"][0]["name_column_mapping"], "legacy_inferred_pre_dsro_column")
        self.assertTrue(result["required_field_presence"]["net_capital_requirement"])
        self.assertTrue(result["required_field_presence"]["customer_seg_required"])

    def test_firm_panel_excludes_explanatory_rows_without_dsro_or_financial_values(self):
        from research.fcm_capital_source_preflight import _summarize_excel_sheets
        rows = [
            ("", "Futures Commission Merchant", "Registered As", "DSRO", "Adjusted Net Capital", "Net Capital Requirement"),
            ("", "", "", "", "", ""),
            ("", "Alpha Futures LLC", "FCM", "NFA", 100, 10),
            ("", "Beta Clearing Inc", "FCM", "CME", 200, 20),
            ("Risk Based Capital Requirement is the sum of...", "", "", "", "", ""),
            ("For securities brokers and dealers the amount...", "", "", "", "", ""),
        ]
        result = _summarize_excel_sheets([("Current", rows)], {"format": "xlsx"})
        self.assertEqual(result["firm_row_count"], 2)
        self.assertEqual(result["unique_firm_count"], 2)
        self.assertEqual(result["firm_names"], ["alpha futures llc", "beta clearing inc"])

    def test_panel_comparison_reports_additions_and_deletions_without_claiming_identity(self):
        samples = [
            {"report_date": "2020-03-31", "excel": {"firm_names": ["alpha futures", "beta clearing"]}},
            {"report_date": "2022-01-31", "excel": {"firm_names": ["alpha futures", "gamma clearing"]}},
        ]
        result = compare_panels(samples)
        self.assertEqual(result[0]["additions"], 1)
        self.assertEqual(result[0]["deletions"], 1)
        self.assertEqual(result[0]["entity_continuity_status"], "NOT_ESTABLISHED_WITHOUT_STABLE_IDENTIFIER")

    def test_bridge_and_workflow_have_fixed_provenance(self):
        from pathlib import Path
        bridge = Path(".github/workflows/chatgpt-control-pr-dispatch.yml").read_text(encoding="utf-8")
        workflow = Path(".github/workflows/fcm-capital-source-preflight.yml").read_text(encoding="utf-8")
        self.assertIn("/qfr-preflight-fcm-capital-source", bridge)
        self.assertIn('workflow_id="fcm-capital-source-preflight.yml"', bridge)
        self.assertIn('test "$SOURCE_SHA" = "$GITHUB_SHA"', workflow)
        self.assertIn("source_acceptance", workflow)

    def test_completed_nonacceptance_is_not_an_execution_error(self):
        self.assertEqual(execution_exit_code({"execution_status": "COMPLETED", "source_acceptance": "NOT_ACCEPTED"}), 0)
        self.assertEqual(execution_exit_code({"execution_status": "ERROR", "source_acceptance": "NOT_ACCEPTED"}), 1)


if __name__ == "__main__":
    unittest.main()
