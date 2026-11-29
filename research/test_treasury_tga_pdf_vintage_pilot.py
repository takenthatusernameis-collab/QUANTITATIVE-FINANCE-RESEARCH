import hashlib
import unittest

from treasury_tga_pdf_vintage_pilot import (
    compare_pdf_to_api,
    etag_matches_md5,
    evaluate_pilot_records,
    normalize_pdf_metadata,
    select_sample_dates,
    summarize_sampled_detail_windows,
)


class TreasuryTgaPdfVintagePilotTests(unittest.TestCase):
    def test_selects_one_lower_median_date_per_month(self):
        dates = [
            "2024-01-02", "2024-01-03", "2024-01-04",
            "2024-02-01", "2024-02-05",
        ]
        result = select_sample_dates(dates, anchor_dates=())
        monthly = [item for item in result if "monthly_lower_median" in item["selection_reasons"]]
        self.assertEqual([item["statement_date"] for item in monthly], ["2024-01-03", "2024-02-01"])

    def test_adds_anchors_without_duplicate_dates(self):
        dates = [
            "2024-01-02", "2024-01-03", "2024-01-04",
            "2024-02-01", "2024-02-02", "2024-02-03",
        ]
        result = select_sample_dates(dates, anchor_dates=("2024-01-02", "2024-02-03"))
        by_date = {item["statement_date"]: item["selection_reasons"] for item in result}
        self.assertEqual(len(result), 4)
        self.assertEqual(by_date["2024-01-02"], ["historical_anchor"])
        self.assertEqual(by_date["2024-02-03"], ["historical_anchor"])
        self.assertIn("monthly_lower_median", by_date["2024-01-03"])
        self.assertIn("monthly_lower_median", by_date["2024-02-02"])

    def test_missing_anchor_fails_closed(self):
        with self.assertRaisesRegex(ValueError, "anchors absent"):
            select_sample_dates(["2024-01-02"], anchor_dates=("2023-12-29",))

    def test_empty_duplicate_and_invalid_date_inventories_are_rejected(self):
        with self.assertRaisesRegex(ValueError, "empty"):
            select_sample_dates([], anchor_dates=())
        with self.assertRaisesRegex(ValueError, "duplicate"):
            select_sample_dates(["2024-01-02", "2024-01-02"], anchor_dates=())
        with self.assertRaises(ValueError):
            select_sample_dates(["not-a-date"], anchor_dates=())

    def test_pdf_metadata_is_normalized_without_inventing_missing_fields(self):
        metadata = {
            "/CreationDate": "D:20261127102516-05'00'",
            "/ModDate": None,
            "/Creator": "Apache FOP",
            "/Producer": "Apache FOP 2.11",
        }
        result = normalize_pdf_metadata(metadata)
        self.assertEqual(result["creation_date"], "D:20261127102516-05'00'")
        self.assertIsNone(result["modification_date"])
        self.assertEqual(result["creator"], "Apache FOP")
        self.assertEqual(result["producer"], "Apache FOP 2.11")
        self.assertIsNone(normalize_pdf_metadata(None)["creation_date"])

    def test_etag_md5_only_accepts_plain_md5_etags(self):
        body = b"official-pdf-bytes"
        digest = hashlib.md5(body).hexdigest()
        self.assertTrue(etag_matches_md5(f'"{digest}"', body))
        self.assertFalse(etag_matches_md5('"' + ("0" * 32) + '"', body))
        self.assertIsNone(etag_matches_md5('W/"' + digest + '"', body))
        self.assertIsNone(etag_matches_md5("opaque-multipart-etag", body))
        self.assertIsNone(etag_matches_md5(None, body))

    def test_pdf_api_comparison_checks_balances_and_available_flows(self):
        pdf = {
            "table_i_balance_values_complete": True,
            "table_i_values_usd_millions": {
                "opening_usd_millions": 100.0,
                "closing_usd_millions": 120.0,
                "deposits_usd_millions": 50.0,
                "withdrawals_usd_millions": 30.0,
            },
        }
        api = {
            "opening_usd_millions": 100.0,
            "closing_usd_millions": 120.5,
            "table_i_deposits_usd_millions": 50.0,
            "table_i_withdrawals_usd_millions": 30.0,
        }
        result = compare_pdf_to_api(pdf, api)
        self.assertTrue(result["all_values_within_1m"])
        api["closing_usd_millions"] = 122.0
        self.assertFalse(compare_pdf_to_api(pdf, api)["all_values_within_1m"])

    def test_pilot_gate_requires_pdf_api_footnote_and_table_ii_checks(self):
        record = {
            "requested_statement_date": "2024-01-03",
            "available": True,
            "content_type_is_pdf": True,
            "content_length_matches_body": True,
            "statement_date_matches_requested_filename": True,
            "table_i_balance_values_complete": True,
            "table_i_flow_values_complete": True,
            "table_ii_present": True,
            "following_business_day_4pm_footnote_present": True,
            "pdf_api_comparison": {"comparable": True, "all_values_within_1m": True},
            "api_table_i_table_ii_reconciliation": {"reconciles": True},
        }
        self.assertTrue(evaluate_pilot_records([record])["passed"])
        record["api_table_i_table_ii_reconciliation"] = {"reconciles": False}
        self.assertFalse(evaluate_pilot_records([record])["passed"])

    def test_post_2022_gate_requires_table_i_flows(self):
        record = {
            "requested_statement_date": "2022-04-18",
            "available": True,
            "content_type_is_pdf": True,
            "content_length_matches_body": True,
            "statement_date_matches_requested_filename": True,
            "table_i_balance_values_complete": True,
            "table_i_flow_values_complete": False,
            "table_ii_present": True,
            "following_business_day_4pm_footnote_present": True,
            "pdf_api_comparison": {"comparable": True, "all_values_within_1m": True},
            "api_table_i_table_ii_reconciliation": {"reconciles": True},
        }
        result = evaluate_pilot_records([record])
        self.assertFalse(result["passed"])
        self.assertIn("2022-04-18:post_2022_table_i_flow_values_incomplete", result["failures"])

    def test_missing_pdf_is_a_gate_failure_not_a_success(self):
        record = {"requested_statement_date": "2020-01-02", "available": False}
        result = evaluate_pilot_records([record])
        self.assertFalse(result["passed"])
        self.assertIn("2020-01-02:pdf_unavailable", result["failures"])


    def test_sampled_detail_window_summary_preserves_coverage_and_hash_inputs(self):
        windows = {
            "2024-01-03": {"row_count": 3, "total_pages": 1, "sha256": "abc"},
            "2024-02-02": {"row_count": 0, "total_pages": 1, "sha256": "def"},
        }
        rows = [
            {"record_date": "2024-01-03", "src_line_nbr": "1"},
            {"record_date": "2024-01-03", "src_line_nbr": "2"},
            {"record_date": "2024-01-03", "src_line_nbr": "3"},
        ]
        result = summarize_sampled_detail_windows(windows, rows)
        self.assertEqual(result["requested_dates"], 2)
        self.assertEqual(result["dates_with_rows"], 1)
        self.assertEqual(result["dates_without_rows"], ["2024-02-02"])
        self.assertEqual(result["row_count"], 3)
        self.assertEqual(result["page_count"], 2)
        self.assertEqual(result["duplicate_rows"], 0)
        self.assertEqual(len(result["sha256"]), 64)

    def test_sampled_detail_window_summary_detects_duplicate_rows(self):
        row = {"record_date": "2024-01-03", "src_line_nbr": "1"}
        windows = {"2024-01-03": {"row_count": 2, "total_pages": 1, "sha256": "abc"}}
        result = summarize_sampled_detail_windows(windows, [row, row])
        self.assertEqual(result["duplicate_rows"], 1)


if __name__ == "__main__":
    unittest.main()
