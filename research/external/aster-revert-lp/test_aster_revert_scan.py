import unittest

from aster_revert_scan import (
    extract_yield_rows, intersect_pools, parse_aster_contracts, validate_mappings,
)


class ScannerTests(unittest.TestCase):
    def test_contract_catalogue_filters_nontrading_test_and_nonperpetual(self):
        rows = parse_aster_contracts({"symbols": [
            {"symbol": "BTCUSDT", "baseAsset": "BTC", "quoteAsset": "USDT", "status": "TRADING", "contractType": "PERPETUAL"},
            {"symbol": "TESTBTCUSDT", "baseAsset": "BTC", "quoteAsset": "USDT", "status": "TRADING", "contractType": "PERPETUAL"},
            {"symbol": "OLDUSDT", "baseAsset": "OLD", "quoteAsset": "USDT", "status": "BREAK", "contractType": "PERPETUAL"},
            {"symbol": "ETHUSDT_240628", "baseAsset": "ETH", "quoteAsset": "USDT", "status": "TRADING", "contractType": "CURRENT_QUARTER"},
        ]})
        self.assertEqual([row["symbol"] for row in rows], ["BTCUSDT"])

    def test_mappings_require_exact_address_chain_id_decimals_and_provenance(self):
        good = {"version": 1, "mappings": [{
            "base_asset": "BTC", "chain": "ethereum", "chain_id": 1,
            "token_address": "0x" + "a" * 40, "decimals": 18,
            "source_url": "https://example.com/token", "verified_at": "2027-01-02",
        }]}
        self.assertEqual(len(validate_mappings(good)), 1)
        bad = {"version": 1, "mappings": [{
            "base_asset": "BTC", "chain": "ethereum", "chain_id": 1,
            "token_address": "BTC", "decimals": 18,
            "source_url": "https://example.com", "verified_at": "2027-01-02",
        }]}
        with self.assertRaises(ValueError):
            validate_mappings(bad)

    def test_intersection_uses_address_not_symbol_and_does_not_claim_verified_yield(self):
        contracts = [{"symbol": "BTCUSDT", "base_asset": "BTC", "quote_asset": "USDT"}]
        mappings = [{
            "base_asset": "BTC", "chain": "ethereum", "chain_id": "1",
            "token_address": "0x" + "a" * 40, "decimals": "18",
            "source_url": "https://example.com/token", "verified_at": "2027-01-02",
        }]
        pools = [
            {"pool": "p1", "project": "uniswap-v3", "symbol": "BTC-USDC", "underlyingTokens": ["0x" + "a" * 40], "tvlUsd": 100000, "apyBase": 12.5, "apyReward": 1, "apy": 13.5},
            {"pool": "p2", "project": "uniswap-v3", "symbol": "BTC-USDC", "underlyingTokens": ["0x" + "b" * 40], "tvlUsd": 999999, "apyBase": 99},
            {"pool": "p3", "project": "lending", "symbol": "BTC", "underlyingTokens": ["0x" + "a" * 40], "tvlUsd": 999999, "apyBase": 99},
        ]
        matches = intersect_pools(contracts, pools, mappings, {"uniswap-v3"})
        self.assertEqual(len(matches), 1)
        self.assertEqual(matches[0]["pool_id"], "p1")
        self.assertEqual(matches[0]["fee_apr_verified_pct"], "")
        self.assertEqual(matches[0]["estimated_net_yield_pct"], "")
        self.assertEqual(matches[0]["yield_status"], "INDICATIVE_ONLY_NOT_INDEPENDENTLY_VERIFIED")

    def test_malformed_catalogues_fail_closed(self):
        with self.assertRaises(ValueError):
            parse_aster_contracts({"symbols": {}})
        with self.assertRaises(ValueError):
            extract_yield_rows({"data": {}})


if __name__ == "__main__":
    unittest.main()
