"""Deterministic tests for the CFTC TFF concentration / VIX source preflight."""
import json
import unittest
from datetime import date
from research.cftc_tff_concentration_vix_source_preflight import (
    CONSOLIDATED, DISRUPTIONS, EXCLUDED, REQUIRED, archive_years, clean_panel,
    count_targets, exclusion, mature_report_origins, parse_rows, parse_vix
)

class SourcePreflightTests(unittest.TestCase):
    def test_required_fields_cover_top_four_gross_long_and_short(self):
        self.assertIn("conc_gross_le_4_tdr_long", REQUIRED)
        self.assertIn("conc_gross_le_4_tdr_short", REQUIRED)
        self.assertIn("traders_tot_all", REQUIRED)

    def test_archive_links_only_accept_official_text_zip_pattern(self):
        html = '<a href="/files/dea/history/fut_fin_txt_2010.zip">Text</a><a href="/files/dea/history/fut_fin_xls_2010.zip">Excel</a>'
        self.assertEqual(archive_years(html), {2010: "/files/dea/history/fut_fin_txt_2010.zip"})

    def test_parse_rows_detects_duplicates_and_missing_concentration(self):
        row = {"report_date_as_yyyy_mm_dd":"2010-07-20T00:00:00.000","market_and_exchange_names":"Market A",
               "cftc_contract_market_code":"001","cftc_market_code":"01","cftc_commodity_code":"100","open_interest_all":"1000",
               "traders_tot_all":"12","conc_gross_le_4_tdr_long":"45.0","conc_gross_le_4_tdr_short":"40.0"}
        missing = dict(row, cftc_contract_market_code="002", conc_gross_le_4_tdr_long=None)
        rows, summary = parse_rows(json.dumps([row,row,missing]).encode())
        self.assertEqual(len(rows), 2)
        self.assertEqual(summary["duplicate_report_date_contract_keys"], 1)
        self.assertEqual(summary["rows_missing_top4_concentration"], 1)

    def test_consolidated_market_drops_constituent_rows(self):
        rows = [
            {"date":"2020-01-07","code":"13874+","name":"S&P 500 Consolidated","commodity_code":"100","long":45,"short":40},
            {"date":"2020-01-07","code":"138741","name":"S&P 500","commodity_code":"100","long":40,"short":35},
            {"date":"2020-01-07","code":"13874A","name":"E-Mini S&P 500","commodity_code":"100","long":42,"short":38},
        ]
        kept, audit = clean_panel(rows)
        self.assertEqual([x["code"] for x in kept], ["13874+"])
        self.assertEqual(audit["constituent_rows_dropped_when_consolidated_present"], 2)
        self.assertEqual(len(CONSOLIDATED), 3)

    def test_vix_contract_is_removed_from_predictor_panel(self):
        rows = [
            {"date":"2020-01-07","code":"1170E1","name":"CBOE VIX Futures","commodity_code":"117","long":60,"short":50},
            {"date":"2020-01-07","code":"099741","name":"CME Euro FX","commodity_code":"099","long":20,"short":22},
        ]
        kept, audit = clean_panel(rows)
        self.assertEqual([x["code"] for x in kept], ["099741"])
        self.assertEqual(audit["vix_target_linked_rows_excluded"], 1)

    def test_documented_disruptions_and_corrections_are_excluded(self):
        self.assertEqual(len(DISRUPTIONS), 3)
        self.assertIsNotNone(exclusion(date(2013,10,1)))
        self.assertIsNotNone(exclusion(date(2019,1,8)))
        self.assertIsNotNone(exclusion(date(2023,2,14)))
        self.assertIsNone(exclusion(date(2020,1,7)))
        for d in EXCLUDED:
            self.assertIsNotNone(exclusion(date.fromisoformat(d)))


    def test_shared_commodity_code_does_not_imply_duplicate_contracts(self):
        rows = [
            {"date":"2020-01-07","code":"020601","name":"LONG-TERM U.S. TREASURY BONDS","commodity_code":"020","long":40,"short":30},
            {"date":"2020-01-07","code":"020604","name":"U.S. TREASURY BONDS","commodity_code":"020","long":45,"short":35},
        ]
        kept, audit = clean_panel(rows)
        self.assertEqual({row["code"] for row in kept}, {"020601","020604"})
        self.assertEqual(audit["shared_commodity_code_group_count"], 1)


    def test_156_report_warmup_requires_prior_observations_not_current_week(self):
        rows = []
        dates = ["2020-01-07", "2020-01-14", "2020-01-21", "2020-01-28"]
        for day in dates:
            rows.append({"date":day,"code":"A","long":40,"short":30})
        matured, counts = mature_report_origins(rows, warmup_reports=2, min_markets=1)
        self.assertEqual(matured, ["2020-01-21", "2020-01-28"])
        self.assertEqual(counts["2020-01-21"], 1)

    def test_vix_parser_and_strict_lagged_target_alignment(self):
        body = b"DATE,OPEN,HIGH,LOW,CLOSE\n01/07/2020,20,21,19,20\n01/08/2020,20,21,19,20\n01/09/2020,20,21,19,20\n01/10/2020,20,21,19,20\n01/13/2020,20,21,19,20\n01/14/2020,20,21,19,20\n01/15/2020,20,21,19,20\n01/16/2020,20,21,19,20\n01/17/2020,20,21,19,20\n01/21/2020,20,21,19,20\n01/22/2020,20,21,19,20\n01/23/2020,20,21,19,20\n"
        vix, summary = parse_vix(body)
        self.assertEqual(summary["rows"], 12)
        aligned = count_targets(["2020-01-07"], vix)
        self.assertEqual(aligned["availability_lag_days"], 8)
        self.assertEqual(aligned["examples"][0]["first_target_price_date"], "2020-01-16")
        self.assertEqual(aligned["examples"][0]["fifth_target_return_end_date"], "2020-01-23")

    def test_target_alignment_excludes_disruption_dates(self):
        vix = [(f"2020-01-{d:02d}", 20.0) for d in range(1,24) if date(2020,1,d).weekday() < 5]
        result = count_targets(["2013-10-01","2020-01-07"], vix)
        self.assertEqual(result["excluded_origins"], 1)

if __name__ == "__main__":
    unittest.main()
