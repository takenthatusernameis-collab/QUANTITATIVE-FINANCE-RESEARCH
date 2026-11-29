import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from treasury_tga_pdf_vintage_pilot import (
    compare_pdf_to_api,
    etag_matches_md5,
    fetch_all_api_rows,
    evaluate_pilot_records,
    normalize_pdf_metadata,
    parse_pdf_text_best_effort,
    has_publication_footnote,
    reconcile_sampled_table_i_ii,
    select_sample_dates,
    select_full_history_dates,
    summarize_sampled_detail_windows,
    build_compact_summary,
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

    def test_full_history_plan_includes_every_unique_date_once_in_order(self):
        result = select_full_history_dates(
            ["2024-02-01", "2024-01-03", "2024-01-02"]
        )
        self.assertEqual(
            [item["statement_date"] for item in result],
            ["2024-01-02", "2024-01-03", "2024-02-01"],
        )
        self.assertTrue(
            all(item["selection_reasons"] == ["full_history"] for item in result)
        )

    def test_full_history_plan_rejects_empty_duplicate_and_invalid_dates(self):
        with self.assertRaisesRegex(ValueError, "empty"):
            select_full_history_dates([])
        with self.assertRaisesRegex(ValueError, "duplicate"):
            select_full_history_dates(["2024-01-02", "2024-01-02"])
        with self.assertRaises(ValueError):
            select_full_history_dates(["not-a-date"])

    def test_full_history_api_fetch_accepts_observed_492_page_scale_under_explicit_bound(self):
        total_pages = 492

        def fake_request(endpoint, params, timeout_seconds=30):
            page = int(params["page[number]"])
            payload = {
                "data": [{"record_date": "2024-01-01", "src_line_nbr": str(page)}],
                "meta": {"total-count": str(total_pages), "total-pages": str(total_pages)},
            }
            return 200, json.dumps(payload).encode("utf-8"), f"https://example.test?page={page}", "application/json"

        with tempfile.TemporaryDirectory() as directory:
            with patch("treasury_tga_pdf_vintage_pilot.base.request_bytes", side_effect=fake_request) as request:
                result = fetch_all_api_rows(
                    "https://example.test",
                    "dw",
                    Path(directory),
                    max_pages=600,
                    max_total_bytes=10_000_000,
                )

        self.assertEqual(request.call_count, total_pages)
        self.assertEqual(result["row_count"], total_pages)
        self.assertEqual(result["total_pages"], total_pages)
        self.assertGreater(result["response_bytes"], 0)
        self.assertEqual(result["duplicate_rows"], 0)

    def test_default_api_page_bound_remains_100_and_fails_closed(self):
        payload = {
            "data": [],
            "meta": {"total-count": "101000", "total-pages": "101"},
        }
        raw = json.dumps(payload).encode("utf-8")
        with tempfile.TemporaryDirectory() as directory:
            with patch(
                "treasury_tga_pdf_vintage_pilot.base.request_bytes",
                return_value=(200, raw, "https://example.test", "application/json"),
            ) as request:
                with self.assertRaisesRegex(RuntimeError, "101 pages \(limit 100\)"):
                    fetch_all_api_rows("https://example.test", "ordinary", Path(directory))
        self.assertEqual(request.call_count, 1)

    def test_api_cumulative_response_byte_bound_fails_before_writing_first_page(self):
        payload = {
            "data": [],
            "meta": {"total-count": "0", "total-pages": "1"},
        }
        raw = json.dumps(payload).encode("utf-8")
        with tempfile.TemporaryDirectory() as directory:
            with patch(
                "treasury_tga_pdf_vintage_pilot.base.request_bytes",
                return_value=(200, raw, "https://example.test", "application/json"),
            ):
                with self.assertRaisesRegex(RuntimeError, "response bytes exceed bound"):
                    fetch_all_api_rows(
                        "https://example.test",
                        "dw",
                        Path(directory),
                        max_pages=600,
                        max_total_bytes=len(raw) - 1,
                    )
            self.assertFalse((Path(directory) / "api" / "dw_page_1.json").exists())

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


    def test_plain_text_fallback_recovers_modern_pdf_with_collapsed_layout_tokens(self):
        layout = "Wednesday,April15,2026\nTABLEI-OperatingCashBalance\nTreasuryGeneralAccount(TGA)OpeningBalance$779,506"
        plain = """Wednesday, April 15, 2026
TABLE I - Operating Cash Balance
Treasury General Account (TGA) Opening Balance $ 779,506
Total TGA Deposits (Table II) 313,370
Total TGA Withdrawals (Table II) (-) 168,441
Treasury General Account (TGA) Closing Balance $ 924,435
TABLE II - Deposits and Withdrawals of Operating Cash
"""
        parsed, mode = parse_pdf_text_best_effort(layout, plain)
        self.assertEqual(mode, "plain")
        self.assertEqual(parsed["statement_date"], "2026-04-15")
        self.assertTrue(parsed["table_i_balance_values_complete"])
        self.assertTrue(parsed["table_i_flow_values_complete"])
        self.assertTrue(parsed["table_ii_present"])

    def test_compact_fallback_recovers_modern_tga_rows_from_concatenated_pdf_text(self):
        compact = (
            "DAILYTREASURYSTATEMENTCashanddebtoperationsoftheUnitedStatesTreasury"
            "Wednesday,April15,2026(Detail,roundedinmillions,maynotaddtototals)"
            "TABLEI-OperatingCashBalanceCashBalanceDetailsTodayThismonthThisfiscalyear"
            "TreasuryGeneralAccount(TGA)OpeningBalance$779,506$893,000$890,825"
            "TotalTGADeposits(TableII)313,3701,666,54221,295,450"
            "TotalTGAWithdrawals(TableII)(-)168,4411,635,10821,261,841"
            "TreasuryGeneralAccount(TGA)ClosingBalance$924,435$924,435$924,435"
            "TABLEII-DepositsandWithdrawalsofOperatingCash"
        )
        parsed, mode = parse_pdf_text_best_effort(compact, compact)
        self.assertTrue(mode.endswith("_compact"))
        self.assertEqual(parsed["statement_date"], "2026-04-15")
        self.assertEqual(
            parsed["table_i_values_usd_millions"],
            {
                "opening_usd_millions": 779506.0,
                "closing_usd_millions": 924435.0,
                "deposits_usd_millions": 313370.0,
                "withdrawals_usd_millions": 168441.0,
            },
        )
        self.assertTrue(parsed["table_i_balance_values_complete"])
        self.assertTrue(parsed["table_i_flow_values_complete"])
        self.assertTrue(parsed["table_ii_present"])

    def test_compact_fallback_does_not_guess_unseparated_small_amounts(self):
        compact = (
            "Wednesday,April15,2026TABLEI-OperatingCashBalance"
            "TreasuryGeneralAccount(TGA)OpeningBalance$500$600$700"
            "TotalTGADeposits(TableII)100200300"
            "TotalTGAWithdrawals(TableII)(-)50100200"
            "TreasuryGeneralAccount(TGA)ClosingBalance$650$650$650"
            "TABLEII-DepositsandWithdrawalsofOperatingCash"
        )
        parsed, _ = parse_pdf_text_best_effort(compact, compact)
        self.assertFalse(parsed["table_i_balance_values_complete"])
        self.assertFalse(parsed["table_i_flow_values_complete"])

    def test_publication_footnote_match_ignores_pdf_extraction_word_splits(self):
        self.assertTrue(
            has_publication_footnote(
                "Note: available by 4:00 p.m. the following b usiness day."
            )
        )
        self.assertFalse(has_publication_footnote("No publication timing statement"))

    def test_legacy_reconciliation_uses_total_operating_balance_and_all_account_flows(self):
        day = "2008-12-15"
        ocb_rows = [
            {"record_date": day, "account_type": "Federal Reserve Account", "open_today_bal": "46964", "close_today_bal": "122021"},
            {"record_date": day, "account_type": "Financial Institution Account", "open_today_bal": "2000", "close_today_bal": "1515"},
            {"record_date": day, "account_type": "Supplementary Financing Program Account", "open_today_bal": "364177", "close_today_bal": "364177"},
            {"record_date": day, "account_type": "Tax and Loan Note Accounts (Table V)", "open_today_bal": "1971", "close_today_bal": "1671"},
        ]
        detail_rows = [
            {"record_date": day, "account_type": "Federal Reserve Account", "transaction_type": "Deposits", "transaction_catg": "Deposits", "transaction_today_amt": "106688"},
            {"record_date": day, "account_type": "Federal Reserve Account", "transaction_type": "Withdrawals", "transaction_catg": "Withdrawals", "transaction_today_amt": "32116"},
            {"record_date": day, "account_type": "Tax and Loan Note Accounts", "transaction_type": "Deposits", "transaction_catg": "FTD's Received", "transaction_today_amt": "45638"},
            {"record_date": day, "account_type": "Tax and Loan Note Accounts", "transaction_type": "Withdrawals", "transaction_catg": "Transfers to Federal Reserve Account", "transaction_today_amt": "45938"},
        ]
        summary = {
            "record_date": day,
            "opening_usd_millions": 46964.0,
            "closing_usd_millions": 122021.0,
        }
        result = reconcile_sampled_table_i_ii([summary], ocb_rows, detail_rows)[0]
        self.assertEqual(
            result["basis"],
            "legacy_total_operating_balance_vs_all_account_table_ii_net_flow",
        )
        self.assertEqual(result["federal_reserve_account_change_usd_millions"], 75057.0)
        self.assertEqual(result["total_operating_balance_change_usd_millions"], 74272.0)
        self.assertEqual(result["table_ii_all_account_net_flow_usd_millions"], 74272.0)
        self.assertTrue(result["reconciles"])

    def test_legacy_reconciliation_does_not_compare_federal_reserve_only_to_aggregate_flow(self):
        day = "2008-12-15"
        ocb_rows = [
            {"record_date": day, "account_type": "Federal Reserve Account", "open_today_bal": "46964", "close_today_bal": "122021"},
            {"record_date": day, "account_type": "Financial Institution Account", "open_today_bal": "2000", "close_today_bal": "1515"},
            {"record_date": day, "account_type": "Supplementary Financing Program Account", "open_today_bal": "364177", "close_today_bal": "364177"},
            {"record_date": day, "account_type": "Tax and Loan Note Accounts (Table V)", "open_today_bal": "1971", "close_today_bal": "1671"},
        ]
        detail_rows = [
            {"record_date": day, "account_type": "Federal Reserve Account", "transaction_type": "Deposits", "transaction_catg": "Deposits", "transaction_today_amt": "106688"},
            {"record_date": day, "account_type": "Federal Reserve Account", "transaction_type": "Withdrawals", "transaction_catg": "Withdrawals", "transaction_today_amt": "32116"},
        ]
        summary = {"record_date": day, "opening_usd_millions": 46964.0, "closing_usd_millions": 122021.0}
        result = reconcile_sampled_table_i_ii([summary], ocb_rows, detail_rows)[0]
        self.assertFalse(result["reconciles"])


    def test_compact_summary_exposes_gate_failures_and_bounds_output(self):
        result = {
            "execution_status": "COMPLETED",
            "technical_pilot_status": "FAILED",
            "source_acceptance": "NOT_ACCEPTED",
            "api": {
                "operating_cash_balance": {"row_count": 16810, "total_pages": 17},
                "deposits_withdrawals_scope": {
                    "row_count": 491649,
                    "total_pages": 492,
                    "unique_record_dates": 5312,
                    "missing_statement_date_count": 0,
                    "duplicate_rows": 0,
                },
                "unique_statement_dates": 5312,
            },
            "sample_design": {"scope": "full_history", "sample_count": 5312},
            "summary": {
                "pdf_available_count": 5312,
                "technical_gate": {
                    "passed": False,
                    "failed_sample_count": 2,
                    "failures": [
                        "2024-01-03:publication_footnote_missing",
                        "2024-02-02:api_table_i_table_ii_reconciliation_failed",
                    ],
                },
                "fatal_errors": [],
            },
            "records": [
                {
                    "table_i_flow_values_complete": True,
                    "table_ii_present": True,
                    "following_business_day_4pm_footnote_present": False,
                },
                {
                    "table_i_flow_values_complete": False,
                    "table_ii_present": True,
                    "following_business_day_4pm_footnote_present": True,
                },
            ],
        }
        compact = build_compact_summary(result, full_manifest_sha256="abc123", max_failures=1)
        self.assertEqual(compact["full_manifest_sha256"], "abc123")
        self.assertEqual(compact["api"]["deposits_withdrawals_scope"]["total_pages"], 492)
        self.assertEqual(compact["summary"]["table_i_flow_values_complete_count"], 1)
        self.assertEqual(compact["summary"]["table_ii_present_count"], 2)
        self.assertEqual(compact["summary"]["publication_footnote_present_count"], 1)
        gate = compact["summary"]["technical_gate"]
        self.assertFalse(gate["passed"])
        self.assertEqual(gate["failure_type_counts"], {
            "api_table_i_table_ii_reconciliation_failed": 1,
            "publication_footnote_missing": 1,
        })
        self.assertEqual(gate["failures"], ["2024-01-03:publication_footnote_missing"])
        self.assertEqual(gate["truncated_failure_count"], 1)
        self.assertNotIn("records", compact)

    def test_compact_summary_preserves_execution_errors_without_assuming_gate_results(self):
        compact = build_compact_summary({
            "execution_status": "ERROR",
            "technical_pilot_status": "FAILED",
            "source_acceptance": "NOT_ACCEPTED",
            "errors": ["RuntimeError: bounded request failed"],
        })
        self.assertEqual(compact["summary"]["fatal_errors"], ["RuntimeError: bounded request failed"])
        self.assertIsNone(compact["summary"]["technical_gate"]["passed"])
        self.assertEqual(compact["summary"]["technical_gate"]["failures"], [])


    def test_pdf_parser_best_effort_recovers_legacy_multiline_total_operating_balance(self):
        text = """Wednesday, March 12, 2008
TABLE I — Operating Cash Balance
Federal Reserve Account
Tax and Loan Note Accounts (Table V)
$ 5,249
10,718
$ 5,349
15,439
Total Operating Balance
$ 15,967 $ 20,788 $ 11,027 $ 75,237
TABLE II — Deposits and Withdrawals of Operating Cash
"""
        parsed, _ = parse_pdf_text_best_effort(text, text)
        self.assertTrue(parsed["table_i_balance_values_complete"])
        self.assertEqual(parsed["table_i_values_usd_millions"]["closing_usd_millions"], 15967.0)
        self.assertEqual(parsed["table_i_values_usd_millions"]["opening_usd_millions"], 20788.0)


    def test_pdf_parser_strips_whitespace_separated_footnote_markers(self):
        text = """Monday, October 2, 2023
TABLE I - Operating Cash Balance
Treasury General Account (TGA) Opening Balance           1/           $       656,889
Total TGA Deposits (Table II)                                       199,672
Total TGA Withdrawals (Table II) (-)                                178,626
Treasury General Account (TGA) Closing Balance           1/           $       677,935
TABLE II - Deposits and Withdrawals of Operating Cash
"""
        parsed, _ = parse_pdf_text_best_effort(text, text)
        values = parsed["table_i_values_usd_millions"]
        self.assertTrue(parsed["table_i_balance_values_complete"])
        self.assertEqual(values["opening_usd_millions"], 656889.0)
        self.assertEqual(values["closing_usd_millions"], 677935.0)


    def test_missing_historical_publication_footnote_remains_fail_closed(self):
        record = {
            "requested_statement_date": "2011-12-23",
            "available": True,
            "content_type_is_pdf": True,
            "content_length_matches_body": True,
            "statement_date_matches_requested_filename": True,
            "table_i_balance_values_complete": True,
            "table_ii_present": True,
            "following_business_day_4pm_footnote_present": False,
            "pdf_api_comparison": {"comparable": True, "all_values_within_1m": True},
            "api_table_i_table_ii_reconciliation": {"reconciles": True},
        }
        result = evaluate_pilot_records([record])
        self.assertFalse(result["passed"])
        self.assertEqual(
            result["failures"],
            ["2011-12-23:publication_footnote_missing"],
        )


    def test_observed_legacy_api_pdf_reconciliation_mismatches_remain_fail_closed(self):
        cases = [
            ("2015-02-17", 132081, 93494, 100769, 138215, 26, 36, -1141.0),
            ("2016-02-08", 322146, 329165, 20015, 13217, 27, 35, 221.0),
        ]
        summaries = []
        ocb_rows = []
        detail_rows = []
        for day, opening, closing, deposits, withdrawals, deposit_count, withdrawal_count, _ in cases:
            summaries.append({
                "record_date": day,
                "opening_usd_millions": float(opening),
                "closing_usd_millions": float(closing),
            })
            ocb_rows.extend([
                {"record_date": day, "account_type": "Federal Reserve Account",
                 "open_today_bal": str(opening), "close_today_bal": str(closing)},
                {"record_date": day, "account_type": "Supplementary Financing Program Account",
                 "open_today_bal": "0", "close_today_bal": "0"},
                {"record_date": day, "account_type": "Short-Term Cash Investments (Table V)",
                 "open_today_bal": "0", "close_today_bal": "0"},
            ])
            detail_rows.extend(
                {"record_date": day, "account_type": "Federal Reserve Account",
                 "transaction_type": "Deposits", "transaction_catg": f"Deposit {i}",
                 "transaction_today_amt": str(deposits if i == 0 else 0)}
                for i in range(deposit_count)
            )
            detail_rows.extend(
                {"record_date": day, "account_type": "Federal Reserve Account",
                 "transaction_type": "Withdrawals", "transaction_catg": f"Withdrawal {i}",
                 "transaction_today_amt": str(withdrawals if i == 0 else 0)}
                for i in range(withdrawal_count)
            )

        results = reconcile_sampled_table_i_ii(summaries, ocb_rows, detail_rows)
        for result, case in zip(results, cases):
            self.assertFalse(result["reconciles"])
            self.assertEqual(result["residual_usd_millions"], case[-1])
            self.assertEqual(result["rounding_tolerance_usd_millions"], 32.0)


    def test_pdf_parser_ignores_footnote_markers_after_tga_balance_labels(self):
        text = (
            "DAILY TREASURY STATEMENT Monday, October 2, 2023 "
            "TABLE I - Operating Cash Balance "
            "Treasury General Account (TGA) Opening Balance1/ $ 656,889 "
            "Total TGA Deposits (Table II) 199,672 "
            "Total TGA Withdrawals (Table II) (-) 178,626 "
            "Treasury General Account (TGA) Closing Balance1/ $ 677,935 "
            "TABLE II - Deposits and Withdrawals of Operating Cash "
        )
        parsed, _ = parse_pdf_text_best_effort(text, text)
        self.assertTrue(parsed["table_i_balance_values_complete"])
        self.assertEqual(
            parsed["table_i_values_usd_millions"]["opening_usd_millions"],
            656889.0,
        )
        self.assertEqual(
            parsed["table_i_values_usd_millions"]["closing_usd_millions"],
            677935.0,
        )


if __name__ == "__main__":
    unittest.main()
