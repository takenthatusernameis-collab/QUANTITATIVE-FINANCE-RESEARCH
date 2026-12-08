import unittest
from mexc_data_completion import build_readiness_rows, funding_reconciliation_audit, salvage_valid_kline_rows

class Tests(unittest.TestCase):
    def test_all_categories_and_quotes_retained(self):
        cat=[{"symbol":"BTC_USDT","futureType":1,"state":0,"quoteCoin":"USDT","typeLabel":0,"conceptPlate":["mc-trade-zone-mainly"]},{"symbol":"TESLA_USDT","futureType":1,"state":0,"quoteCoin":"USDT","typeLabel":2,"apiAllowed":False,"positionOpenType":3,"conceptPlate":["mc-trade-zone-Stock"]},{"symbol":"XAU_USDC","futureType":1,"state":0,"quoteCoin":"USDC","typeLabel":0,"apiAllowed":True,"positionOpenType":1,"conceptPlate":["mc-trade-zone-metals","mc-trade-zone-Commodities"]}]
        cov=[{"symbol":x["symbol"],"candle_source_status":"COMPLETED","candle_rows":"35","candle_last_utc":"2026-12-07T00:00:00Z"} for x in cat]
        rows=build_readiness_rows(cat,cov,latest_bar_utc="2026-12-07T00:00:00Z")
        self.assertEqual(len(rows),3); self.assertEqual({r["category"] for r in rows},{"crypto_digital_asset","equity_stock_etf","commodity_energy"})
        self.assertTrue(all(not r["category_is_filter"] and not r["quote_is_filter"] for r in rows))
        by={r["symbol"]:r for r in rows}
        self.assertFalse(by["TESLA_USDT"]["cross_margin_api_eligible"])
        self.assertFalse(by["XAU_USDC"]["cross_margin_api_eligible"])
        self.assertIn("TESLA_USDT",by); self.assertIn("XAU_USDC",by)
    def test_short_history_is_a_tier_not_exclusion(self):
        cat=[{"symbol":"NEW_USDT","futureType":1,"state":0,"quoteCoin":"USDT","typeLabel":0,"conceptPlate":[]}]
        cov=[{"symbol":"NEW_USDT","candle_source_status":"COMPLETED","candle_rows":"12","candle_last_utc":"2026-12-07T00:00:00Z"}]
        rows=build_readiness_rows(cat,cov,latest_bar_utc="2026-12-07T00:00:00Z")
        self.assertEqual(len(rows),1); self.assertEqual(rows[0]["readiness_tier"],"WARMUP_INSUFFICIENT")
    def test_funding_aggregate_recomputed_from_per_symbol_evidence(self):
        rows=[{"symbol":"A","funding_file":"funding/A.csv.gz","funding_source_status":"COMPLETED","funding_count_reconciliation":"PASS","funding_rows":"4","funding_total_count_reported":"4","funding_duplicate_rows":"0"}]
        audit=funding_reconciliation_audit(rows,{"funding/A.csv.gz"},False)
        self.assertTrue(audit["recomputed_all_pages_reconciled"])
        self.assertTrue(audit["aggregate_disagreement"])
        self.assertEqual(audit["per_symbol_fully_reconciled"],1)

    def test_funding_missing_file_fails_recomputed_aggregate(self):
        rows=[{"symbol":"A","funding_file":"funding/A.csv.gz","funding_source_status":"COMPLETED","funding_count_reconciliation":"PASS","funding_rows":"4","funding_total_count_reported":"4","funding_duplicate_rows":"0"}]
        audit=funding_reconciliation_audit(rows,set(),True)
        self.assertFalse(audit["recomputed_all_pages_reconciled"])
        self.assertEqual(audit["missing_funding_files"],["A"])

    def test_bad_ohlc_row_quarantined_without_repair(self):
        p={"success":True,"code":0,"data":{"time":[86400,172800],"open":[10,10],"high":[11,9],"low":[9,8],"close":[10.5,10],"vol":[1,1],"amount":[2,2]}}
        valid,bad=salvage_valid_kline_rows(p,"TEST_USDT",start_epoch=86400,end_epoch=259200)
        self.assertEqual((len(valid),len(bad)),(1,1)); self.assertEqual(bad[0]["reason"],"HIGH_BELOW_OPEN_CLOSE_OR_LOW"); self.assertEqual(valid[0]["close"],10.5)

if __name__=="__main__": unittest.main()
