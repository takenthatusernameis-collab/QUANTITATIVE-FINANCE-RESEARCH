import unittest

from treasury_tga_parser_revalidation import (
    parse_pdf_table_ii_totals,
    summarize_api_category_rows,
    pdf_discloses_detail_nonadditivity,
)


class TreasuryTgaParserRevalidationTests(unittest.TestCase):
    def test_extracts_today_table_ii_totals_from_layout_text(self):
        text = """
        Total Deposits (excluding transfers) $ 100,767 $ 555,570 $ 4,115,370
        Total Withdrawals (excluding transfers) $ 139,353 $ 618,890 $ 4,180,178
        """
        self.assertEqual(
            parse_pdf_table_ii_totals(text),
            {"deposits": 100767.0, "withdrawals": 139353.0},
        )

    def test_returns_none_when_published_total_is_absent(self):
        self.assertEqual(
            parse_pdf_table_ii_totals("Total Deposits $ 100"),
            {"deposits": None, "withdrawals": None},
        )

    def test_detects_treasury_detail_nonadditivity_disclosure(self):
        self.assertTrue(
            pdf_discloses_detail_nonadditivity(
                "(Detail, rounded in millions, may not add to totals)"
            )
        )
        self.assertFalse(pdf_discloses_detail_nonadditivity("Detail is rounded in millions."))

    def test_api_category_summary_preserves_negative_and_duplicate_category_rows(self):
        rows = [
            {"account_type": "Federal Reserve Account", "transaction_type": "Withdrawals",
             "transaction_catg": "Fed. Highway Administration programs", "transaction_today_amt": "-939",
             "src_line_nbr": "35"},
            {"account_type": "Federal Reserve Account", "transaction_type": "Withdrawals",
             "transaction_catg": "Fed. Highway Administration programs", "transaction_today_amt": "0",
             "src_line_nbr": "36"},
            {"account_type": "Federal Reserve Account", "transaction_type": "Withdrawals",
             "transaction_catg": "Total Withdrawals", "transaction_today_amt": "139353",
             "src_line_nbr": "80"},
        ]
        result = summarize_api_category_rows(rows)
        self.assertEqual(result["totals_usd_millions"]["withdrawals"], -939.0)
        self.assertEqual(result["detail_row_counts"]["withdrawals"], 2)
        self.assertEqual(len(result["categories"]), 1)
        self.assertEqual(result["categories"][0]["row_count"], 2)

    def test_api_category_summary_keeps_accounts_and_deposits_separate(self):
        rows = [
            {"account_type": "Federal Reserve Account", "transaction_type": "Deposits",
             "transaction_catg": "Other Deposits", "transaction_today_amt": "100"},
            {"account_type": "Short-Term Cash Investments", "transaction_type": "Deposits",
             "transaction_catg": "Transfers from Federal Reserve Account (Table V)", "transaction_today_amt": "0"},
            {"account_type": "Federal Reserve Account", "transaction_type": "Withdrawals",
             "transaction_catg": "Other Withdrawals", "transaction_today_amt": "25"},
        ]
        result = summarize_api_category_rows(rows)
        self.assertEqual(result["totals_usd_millions"], {"deposits": 100.0, "withdrawals": 25.0})
        self.assertEqual(result["detail_row_counts"], {"deposits": 2, "withdrawals": 1})


if __name__ == "__main__":
    unittest.main()
