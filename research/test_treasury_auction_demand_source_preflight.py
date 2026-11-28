import unittest

from research.treasury_auction_demand_source_preflight import choose_schema, normalize, parse_maturity_years


class TreasurySourcePreflightTests(unittest.TestCase):
    def test_standard_nominal_maturities_map_to_daily_series(self):
        for value, expected in (("2-Year", 2), ("3-Year Note", 3), ("7-Year", 7), ("30-Year Bond", 30)):
            with self.subTest(value=value):
                self.assertEqual(parse_maturity_years(value), expected)

    def test_non_comparable_security_types_are_excluded(self):
        for value in ("13-Week Bill", "1-Year 11-Month FRN", "10-Year TIPS", "2-Year Inflation Protected"):
            with self.subTest(value=value):
                self.assertIsNone(parse_maturity_years(value))

    def test_schema_resolves_legacy_and_current_date_fields(self):
        schema = choose_schema({"comp_auction_close_date", "security_type", "security_term", "bid_to_cover_ratio", "cusip", "security_desc"})
        self.assertEqual(schema["date"], "comp_auction_close_date")
        self.assertEqual(schema["bid_to_cover"], "bid_to_cover_ratio")
        self.assertEqual(schema["cusip"], "cusip")

    def test_schema_fails_closed_when_tips_cannot_be_identified(self):
        with self.assertRaises(ValueError):
            choose_schema({"auction_date", "security_type", "security_term", "bid_to_cover_ratio", "cusip"})

    def test_normalization_keeps_nominal_events_and_deduplicates_cusip_date(self):
        schema = {
            "date": "auction_date", "type": "security_type", "term": "security_term",
            "bid_to_cover": "bid_to_cover_ratio", "cusip": "cusip",
            "description": "security_desc", "inflation_flag": None,
        }
        rows = [
            {"auction_date": "2025-01-15", "security_type": "Note", "security_term": "2-Year", "bid_to_cover_ratio": "2.50", "cusip": "A", "security_desc": "2-Year Note"},
            {"auction_date": "2025-01-15", "security_type": "Note", "security_term": "2-Year", "bid_to_cover_ratio": "2.50", "cusip": "A", "security_desc": "2-Year Note"},
            {"auction_date": "2025-01-16", "security_type": "Note", "security_term": "10-Year", "bid_to_cover_ratio": "2.30", "cusip": "B", "security_desc": "10-Year TIPS"},
            {"auction_date": "2025-01-17", "security_type": "Bill", "security_term": "52-Week Bill", "bid_to_cover_ratio": "2.00", "cusip": "C", "security_desc": "52-Week Bill"},
        ]
        events, nominal, valid = normalize(rows, schema)
        self.assertEqual(len(events), 1)
        self.assertEqual(events[0]["term"], 2)
        self.assertEqual(nominal, 1)
        self.assertEqual(valid, 1)

    def test_schema_fails_closed_when_bid_to_cover_is_absent(self):
        with self.assertRaises(ValueError):
            choose_schema({"auction_date", "security_type", "security_term", "cusip", "security_desc"})


if __name__ == "__main__":
    unittest.main()
