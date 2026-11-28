import json
import unittest
from unittest.mock import patch

from research.treasury_auction_demand_source_preflight import (
    choose_schema,
    execution_exit_code,
    fetch_auctions,
    fetch_fred,
    get_bytes,
    normalize,
    FRED_CSV,
    FRED_TIMEOUT_SECONDS,
    START,
    END,
    parse_maturity_years,
)


class TreasurySourcePreflightTests(unittest.TestCase):
    def test_get_bytes_honors_explicit_timeout(self):
        from unittest.mock import MagicMock

        response = MagicMock()
        response.__enter__.return_value.status = 200
        response.__enter__.return_value.read.return_value = b"ok"
        with patch(
            "research.treasury_auction_demand_source_preflight.urlopen",
            return_value=response,
        ) as opener:
            status, body, _ = get_bytes("https://example.invalid/data", timeout_seconds=60)
        self.assertEqual(status, 200)
        self.assertEqual(body, b"ok")
        self.assertEqual(opener.call_args.kwargs["timeout"], 60)

    def test_fred_fetch_uses_60_second_timeout_and_preserves_valid_rows(self):
        raw = (
            b"observation_date,DGS2\\n"
            b"2000-01-03,6.38\\n"
            b"2000-01-04,\\n"
            b"2000-01-05,6.37\\n"
        )
        with patch(
            "research.treasury_auction_demand_source_preflight.get_bytes",
            return_value=(200, raw, "fred-url"),
        ) as getter:
            values, digest, url = fetch_fred("DGS2")
        getter.assert_called_once_with(
            FRED_CSV,
            {"id": "DGS2", "cosd": START, "coed": END},
            timeout_seconds=FRED_TIMEOUT_SECONDS,
        )
        self.assertEqual(FRED_TIMEOUT_SECONDS, 60)
        self.assertEqual(values, {"2000-01-03": 6.38, "2000-01-05": 6.37})
        self.assertEqual(len(digest), 64)
        self.assertEqual(url, "fred-url")

    def test_fred_fetch_rejects_mismatched_series_header(self):
        raw = b"observation_date,DGS10\\n2000-01-03,6.38\\n"
        with patch(
            "research.treasury_auction_demand_source_preflight.get_bytes",
            return_value=(200, raw, "fred-url"),
        ):
            with self.assertRaisesRegex(RuntimeError, "invalid CSV header"):
                fetch_fred("DGS2")

    def test_standard_original_maturities_map_to_daily_series(self):
        for value, expected in (
            ("2-Year", 2), ("3-Year Note", 3), ("5-Year", 5),
            ("7-Year", 7), ("10-Year", 10), ("20-Year Bond", 20),
            ("30-Year", 30),
        ):
            with self.subTest(value=value):
                self.assertEqual(parse_maturity_years(value), expected)

    def test_non_comparable_terms_are_excluded(self):
        for value in (
            "13-Week Bill", "1-Year 11-Month FRN", "10-Year TIPS",
            "9-Year 10-Month", "2-Year Inflation Protected",
        ):
            with self.subTest(value=value):
                self.assertIsNone(parse_maturity_years(value))

    def test_schema_resolves_legacy_auction_fields_and_both_security_flags(self):
        schema = choose_schema({
            "auction_date", "security_type", "security_term",
            "original_security_term", "bid_to_cover_ratio", "cusip",
            "security_desc", "inflation_index_security", "floating_rate",
        })
        self.assertEqual(schema["date"], "auction_date")
        self.assertEqual(schema["term"], "original_security_term")
        self.assertEqual(schema["inflation_flag"], "inflation_index_security")
        self.assertEqual(schema["floating_flag"], "floating_rate")

    def test_schema_fails_closed_without_inflation_flag(self):
        with self.assertRaises(ValueError):
            choose_schema({
                "auction_date", "security_type", "security_term",
                "original_security_term", "bid_to_cover_ratio", "cusip",
                "security_desc", "floating_rate",
            })

    def test_schema_fails_closed_without_floating_rate_flag(self):
        with self.assertRaises(ValueError):
            choose_schema({
                "auction_date", "security_type", "security_term",
                "original_security_term", "bid_to_cover_ratio", "cusip",
                "security_desc", "inflation_index_security",
            })

    def test_normalization_excludes_tips_and_frns_and_maps_reopenings(self):
        schema = {
            "date": "auction_date", "type": "security_type",
            "term": "original_security_term", "auction_term": "security_term",
            "bid_to_cover": "bid_to_cover_ratio", "cusip": "cusip",
            "description": "security_desc",
            "inflation_flag": "inflation_index_security",
            "floating_flag": "floating_rate",
        }
        rows = [
            {
                "auction_date": "2025-01-15", "security_type": "Note",
                "security_term": "9-Year 10-Month", "original_security_term": "10-Year",
                "bid_to_cover_ratio": "2.50", "cusip": "A", "security_desc": "10-Year Note",
                "inflation_index_security": "No", "floating_rate": "No",
            },
            {
                "auction_date": "2025-01-16", "security_type": "Bond",
                "security_term": "10-Year", "original_security_term": "10-Year",
                "bid_to_cover_ratio": "2.40", "cusip": "B", "security_desc": "10-Year TIPS",
                "inflation_index_security": "Yes", "floating_rate": "No",
            },
            {
                "auction_date": "2025-01-17", "security_type": "Note",
                "security_term": "2-Year", "original_security_term": "2-Year",
                "bid_to_cover_ratio": "2.30", "cusip": "C", "security_desc": "2-Year FRN",
                "inflation_index_security": "No", "floating_rate": "Yes",
            },
            {
                "auction_date": "2025-01-18", "security_type": "Note",
                "security_term": "2-Year", "original_security_term": "2-Year",
                "bid_to_cover_ratio": "2.10", "cusip": "D", "security_desc": "2-Year Note",
                "inflation_index_security": "null", "floating_rate": "No",
            },
            {
                "auction_date": "2025-01-19", "security_type": "Bill",
                "security_term": "52-Week", "original_security_term": "52-Week",
                "bid_to_cover_ratio": "2.00", "cusip": "E", "security_desc": "52-Week Bill",
                "inflation_index_security": "No", "floating_rate": "No",
            },
        ]
        events, stats = normalize(rows, schema)
        self.assertEqual(len(events), 1)
        self.assertEqual(events[0]["term"], 10)
        self.assertEqual(events[0]["cusip"], "A")
        self.assertEqual(stats["nominal_candidates"], 1)
        self.assertEqual(stats["positive_bid_to_cover_rows"], 1)
        self.assertEqual(stats["excluded_non_nominal_rows"], 2)
        self.assertEqual(stats["unclassified_security_rows"], 1)

    def test_exact_duplicate_events_are_deduplicated(self):
        schema = {
            "date": "auction_date", "type": "security_type",
            "term": "original_security_term", "bid_to_cover": "bid_to_cover_ratio",
            "cusip": "cusip", "description": None,
            "inflation_flag": "inflation_index_security", "floating_flag": "floating_rate",
        }
        row = {
            "auction_date": "2025-01-15", "security_type": "Note",
            "original_security_term": "2-Year", "bid_to_cover_ratio": "2.50",
            "cusip": "A", "inflation_index_security": "No", "floating_rate": "No",
        }
        events, stats = normalize([row, dict(row)], schema)
        self.assertEqual(len(events), 1)
        self.assertEqual(stats["duplicate_rows"], 1)
        self.assertEqual(stats["conflicting_duplicate_keys"], 0)

    def test_conflicting_duplicate_events_are_excluded_and_reported(self):
        schema = {
            "date": "auction_date", "type": "security_type",
            "term": "original_security_term", "bid_to_cover": "bid_to_cover_ratio",
            "cusip": "cusip", "description": None,
            "inflation_flag": "inflation_index_security", "floating_flag": "floating_rate",
        }
        base = {
            "auction_date": "2025-01-15", "security_type": "Note",
            "original_security_term": "2-Year", "cusip": "A",
            "inflation_index_security": "No", "floating_rate": "No",
        }
        rows = [dict(base, bid_to_cover_ratio="2.50"), dict(base, bid_to_cover_ratio="2.60")]
        events, stats = normalize(rows, schema)
        self.assertEqual(events, [])
        self.assertEqual(stats["conflicting_duplicate_keys"], 1)

    def test_fetch_auctions_verifies_complete_pagination_metadata(self):
        sample = {
            "auction_date": "2025-01-15", "security_type": "Note",
            "security_term": "9-Year 10-Month", "original_security_term": "10-Year",
            "bid_to_cover_ratio": "2.50", "cusip": "A",
            "inflation_index_security": "No", "floating_rate": "No",
        }
        probe = (200, json.dumps({"data": [sample]}).encode(), "probe-url")
        page1 = (200, json.dumps({
            "meta": {"total-pages": "2", "total-count": "1001"},
            "data": [sample] * 1000,
        }).encode(), "page-1-url")
        page2 = (200, json.dumps({
            "meta": {"total-pages": "2", "total-count": "1001"},
            "data": [sample],
        }).encode(), "page-2-url")
        with patch(
            "research.treasury_auction_demand_source_preflight.get_bytes",
            side_effect=[probe, page1, page2],
        ):
            rows, schema, digest, urls, pagination = fetch_auctions()
        self.assertEqual(len(rows), 1001)
        self.assertEqual(pagination["total_pages"], 2)
        self.assertEqual(pagination["retrieved_row_count"], 1001)
        self.assertTrue(pagination["complete"])
        self.assertEqual(len(digest), 64)
        self.assertEqual(len(urls), 3)

    def test_fetch_auctions_rejects_incomplete_pagination(self):
        sample = {
            "auction_date": "2025-01-15", "security_type": "Note",
            "security_term": "2-Year", "original_security_term": "2-Year",
            "bid_to_cover_ratio": "2.50", "cusip": "A",
            "inflation_index_security": "No", "floating_rate": "No",
        }
        probe = (200, json.dumps({"data": [sample]}).encode(), "probe-url")
        page1 = (200, json.dumps({
            "meta": {"total-pages": "1", "total-count": "2"},
            "data": [sample],
        }).encode(), "page-1-url")
        with patch(
            "research.treasury_auction_demand_source_preflight.get_bytes",
            side_effect=[probe, page1],
        ):
            with self.assertRaisesRegex(RuntimeError, "pagination incomplete"):
                fetch_auctions()

    def test_runtime_error_fails_but_completed_nonacceptance_is_a_valid_result(self):
        self.assertEqual(execution_exit_code({"execution_status": "ERROR"}), 1)
        self.assertEqual(execution_exit_code({"execution_status": "COMPLETED", "source_acceptance": "NOT_ACCEPTED"}), 0)
        self.assertEqual(execution_exit_code({"execution_status": "COMPLETED", "source_acceptance": "ACCEPTED"}), 0)


if __name__ == "__main__":
    unittest.main()
