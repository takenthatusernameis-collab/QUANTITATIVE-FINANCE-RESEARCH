import unittest

from mexc_public_source_preflight import (
    ProbeError,
    eligible_active_perpetuals,
    extract_contracts,
    resolve_target_perpetuals,
    validate_funding_payload,
    validate_effective_url,
    validate_kline_payload,
)


class MEXCPublicSourcePreflightTests(unittest.TestCase):
    def test_accepts_expected_official_api_host_without_redirect(self):
        validate_effective_url(
            "https://api.mexc.com/api/v1/contract/ping",
            "https://api.mexc.com/api/v1/contract/ping",
        )

    def test_rejects_unexpected_redirect_host(self):
        with self.assertRaises(ProbeError):
            validate_effective_url(
                "https://api.mexc.com/api/v1/contract/ping",
                "https://untrusted.example/api/v1/contract/ping",
            )

    def test_extracts_list_catalogue_and_preserves_shape(self):
        payload = {
            "success": True,
            "code": 0,
            "data": [
                {"symbol": "Z_USDT", "futureType": 1, "state": 0},
                {"symbol": "A_USDT", "futureType": 1, "state": 0},
            ],
        }
        rows, shape = extract_contracts(payload)
        self.assertEqual(shape, "list")
        self.assertEqual([row["symbol"] for row in rows], ["Z_USDT", "A_USDT"])

    def test_single_contract_object_is_not_mistaken_for_full_universe(self):
        payload = {"success": True, "code": 0, "data": {"symbol": "ONE_USDT"}}
        rows, shape = extract_contracts(payload)
        self.assertEqual(shape, "object")
        self.assertEqual(len(rows), 1)

    def test_rejects_duplicate_symbols(self):
        payload = {"success": True, "code": 0, "data": [{"symbol": "A"}, {"symbol": "A"}]}
        with self.assertRaises(ProbeError):
            extract_contracts(payload)

    def test_filters_only_enabled_perpetuals_without_top_n_or_volume_filter(self):
        rows = [
            {"symbol": "B", "futureType": 1, "state": 0, "apiAllowed": True, "vol24": 0},
            {"symbol": "A", "futureType": 1, "state": 0, "apiAllowed": True},
            {"symbol": "C", "futureType": 2, "state": 0, "apiAllowed": True},
            {"symbol": "D", "futureType": 1, "state": 3, "apiAllowed": True},
            {"symbol": "E", "futureType": 1, "state": 0, "apiAllowed": False},
        ]
        result = eligible_active_perpetuals(rows)
        self.assertEqual([row["symbol"] for row in result], ["A", "B"])

    def test_resolves_new_perpetuals_without_api_or_margin_exclusions(self):
        rows = [
            {"symbol": "VERONA_USDT", "futureType": 1, "state": 0, "apiAllowed": True,
             "positionOpenType": 3, "quoteCoin": "USDT", "settleCoin": "USDT",
             "openingTime": 1000, "createTime": 500},
            {"symbol": "STRN_USDT", "futureType": 1, "state": 0, "apiAllowed": True,
             "positionOpenType": 3, "quoteCoin": "USDT", "settleCoin": "USDT"},
            {"symbol": "CLAWDE_USDT", "futureType": 1, "state": 0, "apiAllowed": False,
             "positionOpenType": 3, "quoteCoin": "USDT", "settleCoin": "USDT"},
            {"symbol": "TWO_USDT", "futureType": 1, "state": 0, "apiAllowed": False,
             "positionOpenType": 3, "quoteCoin": "USDT", "settleCoin": "USDT"},
        ]
        result = resolve_target_perpetuals(rows)
        self.assertEqual(len(result), 4)
        self.assertTrue(all(item["is_perpetual"] and item["is_active"] for item in result.values()))
        self.assertFalse(result["CLAWDE_USDT"]["api_allowed"])
        self.assertFalse(result["TWO_USDT"]["api_allowed"])
        self.assertEqual(result["VERONA_USDT"]["position_open_type"], 3)
        self.assertEqual(result["VERONA_USDT"]["opening_time_ms"], 1000)

    def test_missing_or_non_perpetual_target_is_not_misclassified(self):
        result = resolve_target_perpetuals([
            {"symbol": "VERONA_USDT", "futureType": 2, "state": 0},
        ], symbols=("VERONA_USDT", "STRN_USDT"))
        self.assertFalse(result["VERONA_USDT"]["is_perpetual"])
        self.assertEqual(result["STRN_USDT"]["catalogue_status"], "NOT_RETURNED")

    def test_validates_aligned_increasing_ohlcv_arrays(self):
        payload = {
            "success": True,
            "code": 0,
            "data": {
                "time": [100, 200],
                "open": [1, 2],
                "high": [2, 3],
                "low": [0.5, 1.5],
                "close": [1.5, 2.5],
                "vol": [10, 20],
            },
        }
        result = validate_kline_payload(payload)
        self.assertEqual(result["rows"], 2)
        self.assertEqual(result["first_timestamp"], 100)

    def test_rejects_misaligned_ohlcv_arrays(self):
        payload = {
            "success": True,
            "code": 0,
            "data": {
                "time": [100, 200],
                "open": [1],
                "high": [2, 3],
                "low": [1, 1],
                "close": [1, 1],
                "vol": [1, 1],
            },
        }
        with self.assertRaises(ProbeError):
            validate_kline_payload(payload)

    def test_validates_funding_history_rows_and_pagination_metadata(self):
        payload = {
            "success": True,
            "code": 0,
            "data": {
                "totalCount": 3,
                "totalPage": 1,
                "currentPage": 1,
                "resultList": [
                    {
                        "symbol": "A_USDT",
                        "fundingRate": 0.0001,
                        "settleTime": 1000,
                        "collectCycle": 8,
                    }
                ],
            },
        }
        result = validate_funding_payload(payload, "A_USDT")
        self.assertEqual(result["rows_returned"], 1)
        self.assertEqual(result["total_count"], 3)

    def test_rejects_funding_history_for_wrong_symbol(self):
        payload = {
            "success": True,
            "code": 0,
            "data": {
                "resultList": [
                    {
                        "symbol": "B_USDT",
                        "fundingRate": 0,
                        "settleTime": 1000,
                        "collectCycle": 8,
                    }
                ]
            },
        }
        with self.assertRaises(ProbeError):
            validate_funding_payload(payload, "A_USDT")

    def test_rejects_unsuccessful_api_envelope(self):
        with self.assertRaises(ProbeError):
            extract_contracts({"success": False, "code": 1001, "data": []})


if __name__ == "__main__":
    unittest.main()
