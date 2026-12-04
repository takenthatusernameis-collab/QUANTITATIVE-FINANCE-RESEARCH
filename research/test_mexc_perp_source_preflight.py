"""Deterministic tests for the MEXC read-only source-preflight helpers."""

import unittest

from research.mexc_perp_source_preflight import (
    _retry_delay,
    choose_sample_contract,
    classify_endpoint,
    contract_rows,
    funding_schema_ok,
    kline_schema_ok,
)


class MEXCPerpSourcePreflightTests(unittest.TestCase):
    def test_contract_catalogue_list_is_preserved_without_asset_filtering(self):
        rows = [
            {"symbol": "ALT_USDC", "futureType": 1, "state": 0, "quoteCoin": "USDC", "settleCoin": "USDC"},
            {"symbol": "ALT_USDT", "futureType": 1, "state": 0, "quoteCoin": "USDT", "settleCoin": "USDT"},
        ]
        parsed, shape = contract_rows(rows)
        self.assertEqual(shape, "list")
        self.assertEqual(parsed, rows)
        self.assertEqual(len(parsed), 2)

    def test_single_contract_object_is_not_mislabeled_as_full_catalogue(self):
        parsed, shape = contract_rows({"symbol": "X_USDT", "futureType": 1, "state": 0})
        self.assertEqual(shape, "single_object")
        self.assertEqual(len(parsed), 1)

    def test_sample_selection_requires_active_perpetual_and_is_deterministic(self):
        rows = [
            {"symbol": "DELIVERY_USDT", "futureType": 2, "state": 0, "quoteCoin": "USDT", "settleCoin": "USDT"},
            {"symbol": "OFFLINE_USDT", "futureType": 1, "state": 3, "quoteCoin": "USDT", "settleCoin": "USDT"},
            {"symbol": "Z_USDC", "futureType": 1, "state": 0, "quoteCoin": "USDC", "settleCoin": "USDC"},
            {"symbol": "A_USDT", "futureType": 1, "state": 0, "quoteCoin": "USDT", "settleCoin": "USDT"},
        ]
        self.assertEqual(choose_sample_contract(rows)["symbol"], "A_USDT")
        self.assertIsNone(choose_sample_contract(rows[:2]))

    def test_funding_history_schema_checks_symbol_and_all_required_fields(self):
        good = {
            "success": True,
            "code": 0,
            "data": {
                "totalCount": 3,
                "currentPage": 1,
                "resultList": [{
                    "symbol": "A_USDT",
                    "fundingRate": 0.0001,
                    "settleTime": 1761868800000,
                    "collectCycle": 8,
                }],
            },
        }
        self.assertTrue(funding_schema_ok(good, "A_USDT"))
        self.assertFalse(funding_schema_ok(good, "B_USDT"))
        bad = {**good, "data": {**good["data"], "resultList": [{"symbol": "A_USDT"}]}}
        self.assertFalse(funding_schema_ok(bad, "A_USDT"))

    def test_http_access_controls_are_not_classified_as_network_failures(self):
        self.assertEqual(
            classify_endpoint({"status_code": 403, "error_category": "exchange_http_error"}),
            "access_denied_or_legal_restriction_do_not_bypass",
        )
        self.assertEqual(
            classify_endpoint({"status_code": None, "error_category": "network_or_transport_error"}),
            "runner_network_or_transport_failure",
        )
        self.assertEqual(
            classify_endpoint({"status_code": 429, "error_category": "exchange_http_error"}),
            "rate_limited_stop_after_bounded_retry",
        )

    def test_retry_after_is_respected_only_within_the_bounded_wait_budget(self):
        class Headers(dict):
            pass
        self.assertEqual(_retry_delay(Headers({"Retry-After": "12"}), 1), 12.0)
        self.assertIsNone(_retry_delay(Headers({"Retry-After": "120"}), 1))
        self.assertEqual(_retry_delay(Headers(), 2), 2.0)

    def test_kline_schema_requires_aligned_sorted_finite_arrays(self):
        good = {"success": True, "code": 0, "data": {
            "time": [100, 200],
            "open": [1.0, 2.0],
            "close": [2.0, 3.0],
            "high": [2.5, 3.5],
            "low": [0.5, 1.5],
            "vol": [10.0, 11.0],
        }}
        self.assertTrue(kline_schema_ok(good))
        unsorted = {**good, "data": {**good["data"], "time": [200, 100]}}
        self.assertFalse(kline_schema_ok(unsorted))
        mismatched = {**good, "data": {**good["data"], "vol": [10.0]}}
        self.assertFalse(kline_schema_ok(mismatched))


if __name__ == "__main__":
    unittest.main()
