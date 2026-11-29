import unittest

from research.treasury_tga_source_preflight import (
    check_close_schema_transition,
    check_label_transition,
    collect_statement_dates,
    execution_exit_code,
    fingerprints_overlap,
    inspect_balance_rows,
    inspect_detail_rows,
    parse_money,
    parse_pdf_text,
    reconcile_table_i_ii,
    summarize_pdf_archive_inventory,
)


class TreasuryTgaSourcePreflightTests(unittest.TestCase):
    def test_parse_money_handles_currency_commas_and_nulls(self):
        self.assertEqual(parse_money("$ 1,234"), 1234.0)
        self.assertEqual(parse_money("0"), 0.0)
        self.assertIsNone(parse_money("null"))
        self.assertIsNone(parse_money(""))

    def test_legacy_balance_row_uses_close_and_open_columns(self):
        rows = [
            {"record_date": "2021-09-30", "account_type": "Federal Reserve Account",
             "open_today_bal": "1000", "close_today_bal": "1020"},
        ]
        result = inspect_balance_rows(rows)
        self.assertEqual(len(result["summaries"]), 1)
        self.assertEqual(result["summaries"][0]["opening_usd_millions"], 1000.0)
        self.assertEqual(result["summaries"][0]["closing_usd_millions"], 1020.0)
        self.assertEqual(result["summaries"][0]["closing_field_used"], "close_today_bal")

    def test_post_label_rename_legacy_balance_row_uses_tga_label(self):
        rows = [
            {"record_date": "2021-10-01", "account_type": "Treasury General Account (TGA)",
             "open_today_bal": "1000", "close_today_bal": "1020"},
        ]
        result = inspect_balance_rows(rows)
        self.assertEqual(len(result["summaries"]), 1)
        self.assertEqual(result["summaries"][0]["closing_usd_millions"], 1020.0)

    def test_post_2022_schema_uses_distinct_balance_and_flow_rows(self):
        rows = [
            {"record_date": "2022-04-18", "account_type": "Treasury General Account (TGA) Opening Balance",
             "open_today_bal": "1000", "close_today_bal": "null"},
            {"record_date": "2022-04-18", "account_type": "Total TGA Deposits (Table II)",
             "open_today_bal": "100", "close_today_bal": "null"},
            {"record_date": "2022-04-18", "account_type": "Total TGA Withdrawals (Table II) (-)",
             "open_today_bal": "80", "close_today_bal": "null"},
            {"record_date": "2022-04-18", "account_type": "Treasury General Account (TGA) Closing Balance",
             "open_today_bal": "1020", "close_today_bal": "null"},
        ]
        result = inspect_balance_rows(rows)
        self.assertEqual(result["summaries"][0]["closing_field_used"], "open_today_bal")
        self.assertEqual(result["summaries"][0]["table_i_deposits_usd_millions"], 100.0)
        self.assertEqual(result["summaries"][0]["table_i_withdrawals_usd_millions"], 80.0)

    def test_label_transition_requires_both_observed_label_families(self):
        rows = [
            {"record_date": "2021-09-30", "account_type": "Federal Reserve Account"},
            {"record_date": "2021-10-01", "account_type": "Treasury General Account (TGA)"},
        ]
        self.assertTrue(check_label_transition(rows)["passed"])
        self.assertFalse(check_label_transition(rows[:1])["passed"])

    def test_close_schema_transition_checks_both_sides_of_cutoff(self):
        rows = [
            {"record_date": "2022-04-15", "account_type": "Treasury General Account (TGA)",
             "close_today_bal": "1000", "open_today_bal": "990"},
            {"record_date": "2022-04-18", "account_type": "Treasury General Account (TGA) Closing Balance",
             "close_today_bal": "null", "open_today_bal": "1010"},
        ]
        self.assertTrue(check_close_schema_transition(rows)["passed"])

    def test_detail_net_flow_reconciles_with_balance_change(self):
        summary = [{
            "record_date": "2026-11-25",
            "opening_usd_millions": 1000.0,
            "closing_usd_millions": 1020.0,
            "table_i_deposits_usd_millions": 100.0,
            "table_i_withdrawals_usd_millions": 80.0,
        }]
        rows = [
            {"record_date": "2026-11-25", "account_type": "Treasury General Account (TGA)",
             "transaction_type": "Deposits", "transaction_catg": "A", "transaction_today_amt": "60"},
            {"record_date": "2026-11-25", "account_type": "Treasury General Account (TGA)",
             "transaction_type": "Deposits", "transaction_catg": "B", "transaction_today_amt": "40"},
            {"record_date": "2026-11-25", "account_type": "Treasury General Account (TGA)",
             "transaction_type": "Withdrawals", "transaction_catg": "C", "transaction_today_amt": "80"},
            {"record_date": "2026-11-25", "account_type": "Other Account",
             "transaction_type": "Deposits", "transaction_catg": "D", "transaction_today_amt": "999"},
        ]
        detail = inspect_detail_rows(rows)
        result = reconcile_table_i_ii(summary, detail)
        self.assertTrue(result[0]["reconciles"])
        self.assertTrue(result[0]["checks"]["table_i_vs_table_ii_deposits"]["reconciles"])

    def test_detail_reconciliation_rejects_material_mismatch(self):
        summary = [{
            "record_date": "2026-11-25",
            "opening_usd_millions": 1000.0,
            "closing_usd_millions": 1020.0,
            "table_i_deposits_usd_millions": 100.0,
            "table_i_withdrawals_usd_millions": 80.0,
        }]
        rows = [
            {"record_date": "2026-11-25", "account_type": "Treasury General Account (TGA)",
             "transaction_type": "Deposits", "transaction_catg": "A", "transaction_today_amt": "60"},
            {"record_date": "2026-11-25", "account_type": "Treasury General Account (TGA)",
             "transaction_type": "Withdrawals", "transaction_catg": "B", "transaction_today_amt": "80"},
        ]
        result = reconcile_table_i_ii(summary, inspect_detail_rows(rows))
        self.assertFalse(result[0]["reconciles"])

    def test_pdf_parser_extracts_statement_date_timing_and_balances(self):
        text = (
            "DAILY TREASURY STATEMENT Cash and debt operations of the United States Treasury "
            "Friday, October 1, 2021 TABLE I - Operating Cash Balance "
            "Federal Reserve Account $ 1,020 $ 1,000 "
            "TABLE II - Deposits and Withdrawals of Operating Cash "
            "DTS is available by 4:00 p.m. the following business day."
        )
        result = parse_pdf_text(text)
        self.assertEqual(result["statement_date"], "2021-10-01")
        self.assertTrue(result["following_business_day_4pm_footnote_present"])
        self.assertTrue(result["table_ii_present"])
        self.assertTrue(result["table_i_balance_values_complete"])
        self.assertEqual(result["table_i_values_usd_millions"]["closing_usd_millions"], 1020.0)
        self.assertEqual(result["table_i_values_usd_millions"]["opening_usd_millions"], 1000.0)

    def test_pagination_overlap_check_is_fail_closed(self):
        page1 = [{"record_date": "2026-11-24", "src_line_nbr": "1"}]
        page2 = [{"record_date": "2026-11-24", "src_line_nbr": "1"}]
        self.assertTrue(fingerprints_overlap(page1, page2))
        self.assertFalse(fingerprints_overlap(page1, [{"record_date": "2026-11-25", "src_line_nbr": "1"}]))

    def test_legacy_table_ii_published_totals_reconcile_to_category_rows(self):
        summary = [{
            "record_date": "2021-09-30",
            "opening_usd_millions": 1000.0,
            "closing_usd_millions": 1020.0,
            "table_i_deposits_usd_millions": None,
            "table_i_withdrawals_usd_millions": None,
        }]
        rows = [
            {"record_date": "2021-09-30", "account_type": "Federal Reserve Account",
             "transaction_type": "Deposits", "transaction_catg": "A", "transaction_today_amt": "60"},
            {"record_date": "2021-09-30", "account_type": "Federal Reserve Account",
             "transaction_type": "Deposits", "transaction_catg": "B", "transaction_today_amt": "40"},
            {"record_date": "2021-09-30", "account_type": "Federal Reserve Account",
             "transaction_type": "Deposits", "transaction_catg": "Total Federal Reserve Account", "transaction_today_amt": "100"},
            {"record_date": "2021-09-30", "account_type": "Federal Reserve Account",
             "transaction_type": "Withdrawals", "transaction_catg": "C", "transaction_today_amt": "80"},
            {"record_date": "2021-09-30", "account_type": "Federal Reserve Account",
             "transaction_type": "Withdrawals", "transaction_catg": "Total Federal Reserve Account", "transaction_today_amt": "80"},
        ]
        result = reconcile_table_i_ii(summary, inspect_detail_rows(rows))
        self.assertTrue(result[0]["reconciles"])
        self.assertTrue(result[0]["checks"]["published_table_ii_total_vs_category_sum_deposits"]["reconciles"])

    def test_detail_parser_captures_account_totals_not_subtotals(self):
        rows = [
            {"record_date": "2026-11-25", "account_type": "Treasury General Account (TGA)",
             "transaction_type": "Deposits", "transaction_catg": "Category A", "transaction_today_amt": "60"},
            {"record_date": "2026-11-25", "account_type": "Treasury General Account (TGA)",
             "transaction_type": "Deposits", "transaction_catg": "Category B", "transaction_today_amt": "40"},
            {"record_date": "2026-11-25", "account_type": "Treasury General Account (TGA)",
             "transaction_type": "Deposits", "transaction_catg": "Sub-Total Deposits", "transaction_today_amt": "90"},
            {"record_date": "2026-11-25", "account_type": "Treasury General Account Total Deposits",
             "transaction_type": "Deposits", "transaction_catg": "null", "transaction_today_amt": "100"},
            {"record_date": "2026-11-25", "account_type": "Treasury General Account (TGA)",
             "transaction_type": "Withdrawals", "transaction_catg": "Category C", "transaction_today_amt": "80"},
            {"record_date": "2026-11-25", "account_type": "Treasury General Account (TGA)",
             "transaction_type": "Withdrawals", "transaction_catg": "Sub-Total Withdrawals", "transaction_today_amt": "70"},
            {"record_date": "2026-11-25", "account_type": "Treasury General Account Total Withdrawals",
             "transaction_type": "Withdrawals", "transaction_catg": "null", "transaction_today_amt": "80"},
        ]
        detail = inspect_detail_rows(rows)
        self.assertEqual(detail["totals"]["2026-11-25"]["deposits"], 100.0)
        self.assertEqual(detail["totals"]["2026-11-25"]["withdrawals"], 80.0)
        self.assertEqual(detail["published_totals"]["2026-11-25"]["deposits"], 100.0)
        self.assertEqual(detail["published_totals"]["2026-11-25"]["withdrawals"], 80.0)

    def test_pdf_parser_handles_tga_legacy_balance_row_before_2022_schema_change(self):
        text = (
            "DAILY TREASURY STATEMENT Friday, December 17, 2021 "
            "TABLE I - Operating Cash Balance "
            "Treasury General Account (TGA) $ 47,877 $ 42,111 "
            "TABLE II - Deposits and Withdrawals of Operating Cash "
            "DTS is available by 4:00 p.m. the following business day."
        )
        result = parse_pdf_text(text)
        self.assertEqual(result["table_i_values_usd_millions"]["closing_usd_millions"], 47877.0)
        self.assertEqual(result["table_i_values_usd_millions"]["opening_usd_millions"], 42111.0)


    def test_pdf_parser_scopes_legacy_federal_reserve_row_to_table_i(self):
        # The 2005 PDF's legacy Table I row has adjacent currency columns, while
        # Table II and later tables repeat "Federal Reserve Account" with other values.
        text = (
            "DAILY TREASURY STATEMENT Monday, October 3, 2005 "
            "TABLE I — Operating Cash Balance "
            "Federal Reserve Account $ 5,448$ 4,381$ 4,381$ 4,381 "
            "Tax and Loan Note Accounts (Table V) 9,295 31,300 31,300 31,300 "
            "TABLE II— Deposits and Withdrawals of Operating Cash "
            "Federal Reserve Account: Public Debt Cash Issues (Table III-B) 243 243 243 "
            "Total Federal Reserve Account 42,679 42,679 42,679 "
            "DTS is available by 4:00 p.m. the following business day."
        )
        result = parse_pdf_text(text)
        values = result["table_i_values_usd_millions"]
        self.assertTrue(result["table_ii_present"])
        self.assertTrue(result["table_i_balance_values_complete"])
        self.assertEqual(values["closing_usd_millions"], 5448.0)
        self.assertEqual(values["opening_usd_millions"], 4381.0)

    def test_pdf_parser_scopes_post_2022_balances_and_flows_to_table_i(self):
        text = (
            "DAILY TREASURY STATEMENT Monday, April 18, 2022 "
            "TABLE I - Operating Cash Balance "
            "Treasury General Account (TGA) Opening Balance $ 578,473 $ 651,523 $ 215,160 "
            "Total TGA Deposits (Table II) 284,332 1,147,394 13,235,796 "
            "Total TGA Withdrawals (Table II) (-) 21,553 957,664 12,609,702 "
            "Treasury General Account (TGA) Closing Balance $ 841,253 $ 841,253 $ 841,253 "
            "TABLE II - Deposits and Withdrawals of Operating Cash "
            "Treasury General Account (TGA): 154,949 484,968 2,390,740 "
            "DTS is available by 4:00 p.m. the following business day."
        )
        values = parse_pdf_text(text)["table_i_values_usd_millions"]
        self.assertEqual(values["opening_usd_millions"], 578473.0)
        self.assertEqual(values["closing_usd_millions"], 841253.0)
        self.assertEqual(values["deposits_usd_millions"], 284332.0)
        self.assertEqual(values["withdrawals_usd_millions"], 21553.0)

    def test_pdf_parser_fails_closed_without_a_table_i_heading(self):
        text = (
            "DAILY TREASURY STATEMENT Monday, October 3, 2005 "
            "TABLE II - Deposits and Withdrawals of Operating Cash "
            "Federal Reserve Account $ 243 $ 243 "
            "DTS is available by 4:00 p.m. the following business day."
        )
        result = parse_pdf_text(text)
        self.assertTrue(result["table_ii_present"])
        self.assertFalse(result["table_i_balance_values_complete"])
        self.assertIsNone(result["table_i_values_usd_millions"]["opening_usd_millions"])
        self.assertIsNone(result["table_i_values_usd_millions"]["closing_usd_millions"])

    def test_full_history_date_collection_is_sorted_and_deduplicates_rows(self):
        rows = [
            {"record_date": "2021-10-04", "account_type": "TGA", "value": "2"},
            {"record_date": "2021-10-01", "account_type": "TGA", "value": "1"},
            {"record_date": "2021-10-04", "account_type": "TGA", "value": "2"},
        ]
        dates, duplicate_rows = collect_statement_dates(rows)
        self.assertEqual(dates, ["2021-10-01", "2021-10-04"])
        self.assertEqual(duplicate_rows, 1)

    def test_full_history_date_collection_rejects_missing_or_invalid_dates(self):
        with self.assertRaises(RuntimeError):
            collect_statement_dates([{"record_date": "not-a-date"}])

    def test_archive_inventory_separates_missing_and_transport_errors(self):
        dates = ["2021-10-01", "2021-10-04", "2021-10-05"]
        records = [
            {"statement_date": dates[0], "available": True, "status_code": 200},
            {"statement_date": dates[1], "available": False, "status_code": 404},
            {"statement_date": dates[2], "available": False, "status_code": None},
        ]
        summary = summarize_pdf_archive_inventory(dates, records, 3, 1, 0, 1.25, False)
        self.assertEqual(summary["available_pdf_count"], 1)
        self.assertEqual(summary["missing_pdf_count"], 1)
        self.assertEqual(summary["error_count"], 1)
        self.assertFalse(summary["all_api_statement_dates_have_archived_pdf"])
        self.assertEqual(summary["missing_dates_sample"], ["2021-10-04"])
        self.assertEqual(summary["error_dates_sample"], ["2021-10-05"])

    def test_archive_inventory_accepts_only_complete_all_available_date_set(self):
        dates = ["2021-10-01", "2021-10-04"]
        records = [
            {"statement_date": dates[0], "available": True, "status_code": 200},
            {"statement_date": dates[1], "available": True, "status_code": 206},
        ]
        summary = summarize_pdf_archive_inventory(dates, records, 2, 1, 0, 2.5, False)
        self.assertTrue(summary["inventory_complete"])
        self.assertTrue(summary["all_api_statement_dates_have_archived_pdf"])
        self.assertEqual(summary["checked_statement_dates"], 2)

    def test_completed_nonacceptance_is_a_valid_feasibility_result(self):
        self.assertEqual(execution_exit_code({"execution_status": "COMPLETED", "source_acceptance": "NOT_ACCEPTED"}), 0)
        self.assertEqual(execution_exit_code({"execution_status": "ERROR", "source_acceptance": "NOT_ACCEPTED"}), 1)


    def test_pdf_parser_prefers_legacy_total_operating_balance_row(self):
        text = """DAILY TREASURY STATEMENT Wednesday, March 12, 2008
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
        result = parse_pdf_text(text)
        values = result["table_i_values_usd_millions"]
        self.assertTrue(result["table_i_balance_values_complete"])
        self.assertEqual(values["closing_usd_millions"], 15967.0)
        self.assertEqual(values["opening_usd_millions"], 20788.0)


    def test_pdf_parser_skips_footnote_marker_before_tga_balance_amounts(self):
        text = """Wednesday, October 2, 2023
TABLE I - Operating Cash Balance
Treasury General Account (TGA) Opening Balance 1/ $ 656,889
Total TGA Deposits (Table II) 199,672
Total TGA Withdrawals (Table II) (-) 178,626
Treasury General Account (TGA) Closing Balance 1/ $ 677,935
TABLE II - Deposits and Withdrawals of Operating Cash
"""
        values = parse_pdf_text(text)["table_i_values_usd_millions"]
        self.assertEqual(values["opening_usd_millions"], 656889.0)
        self.assertEqual(values["closing_usd_millions"], 677935.0)


if __name__ == "__main__":
    unittest.main()
