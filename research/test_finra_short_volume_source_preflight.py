import unittest

from research.finra_short_volume_source_preflight import CANDIDATE_ID, execution_exit_code, parse_file, run_preflight


HEADER = "Date|Symbol|ShortVolume|ShortExemptVolume|TotalVolume|Market"


def line(day="20261130", symbol="AAA", short="20.125000", exempt="2.000000", total="100.500000", market="B,Q,N"):
    return "|".join([day, symbol, short, exempt, total, market])


def fixture(day="20261130"):
    return ("\n".join([HEADER, line(day=day, symbol="AAA"),
                        line(day=day, symbol="BBB", short="40", exempt="0", total="80", market="D"),
                        "2"]) + "\n").encode()


class FinraShortVolumeSourcePreflightTests(unittest.TestCase):
    def test_pipe_schema_and_fractional_share_quantities_parse(self):
        result = parse_file(fixture(), "2026-11-30")
        self.assertTrue(result["schema_valid"])
        self.assertEqual(result["row_count"], 3)
        self.assertEqual(result["data_record_count"], 2)
        self.assertEqual(result["trailer_count"], 2)
        self.assertTrue(result["trailer_count_matches_data_rows"])
        self.assertEqual(result["distinct_symbols"], 2)
        self.assertEqual(result["invalid_rows"], 0)
        self.assertEqual(result["volume_hierarchy_violations"], 0)
        self.assertEqual(result["market_code_row_counts"], {"B": 1, "D": 1, "N": 1, "Q": 1})

    def test_missing_required_column_fails_schema(self):
        body = ("\n".join(["Date|Symbol|ShortVolume|ShortExemptVolume|Market", line()]) + "\n").encode()
        with self.assertRaisesRegex(ValueError, "missing required columns"):
            parse_file(body, "2026-11-30")

    def test_wrong_trade_date_is_counted_as_invalid(self):
        result = parse_file(fixture(day="20261128"), "2026-11-30")
        self.assertEqual(result["date_mismatch_rows"], 2)
        self.assertEqual(result["invalid_rows"], 2)

    def test_duplicate_date_symbol_key_is_detected(self):
        result = parse_file(("\n".join([HEADER, line(), line()]) + "\n").encode(), "2026-11-30")
        self.assertEqual(result["duplicate_date_symbol_keys"], 1)

    def test_record_count_trailer_is_validated_against_security_rows(self):
        body = "\n".join([HEADER, line(), line(symbol="BBB", short="40", exempt="0", total="80", market="D"), "2"]) + "\n"
        result = parse_file(body.encode(), "2026-11-30")
        self.assertEqual(result["data_record_count"], 2)
        self.assertEqual(result["trailer_rows"], 1)
        self.assertEqual(result["trailer_count"], 2)
        self.assertTrue(result["trailer_count_matches_data_rows"])
        self.assertEqual(result["invalid_rows"], 0)

    def test_mismatched_trailer_count_fails_the_quality_gate(self):
        body = "\n".join([HEADER, line(), line(symbol="BBB", short="40", exempt="0", total="80", market="D"), "1"]) + "\n"
        result = parse_file(body.encode(), "2026-11-30")
        self.assertEqual(result["trailer_count"], 1)
        self.assertFalse(result["trailer_count_matches_data_rows"])

    def test_symbol_missing_but_volume_fields_present_is_invalid(self):
        malformed = "20261130||10|0|100|N"
        result = parse_file(("\n".join([HEADER, line(), malformed]) + "\n").encode(), "2026-11-30")
        self.assertEqual(result["symbol_missing_with_data_rows"], 1)
        self.assertEqual(result["invalid_rows"], 1)

    def test_negative_or_malformed_volume_is_invalid(self):
        body = ("\n".join([HEADER, line(symbol="BADNEG", short="-1"),
                            line(symbol="BADTXT", short="not-a-number")]) + "\n").encode()
        result = parse_file(body, "2026-11-30")
        self.assertEqual(result["invalid_rows"], 2)

    def test_volume_hierarchy_violation_is_reported_not_hidden(self):
        result = parse_file(("\n".join([HEADER, line(short="10", exempt="12", total="9")]) + "\n").encode(),
                            "2026-11-30")
        self.assertEqual(result["volume_hierarchy_violations"], 1)

    def test_unknown_market_code_is_visible(self):
        result = parse_file(("\n".join([HEADER, line(market="Z")]) + "\n").encode(), "2026-11-30")
        self.assertEqual(result["unknown_market_codes"], ["Z"])

    def test_fixture_preflight_never_accepts_source_or_runs_a_model(self):
        def fake_fetch(url):
            day = url.rsplit("CNMSshvol", 1)[1].replace(".txt", "")
            return {"status": 200, "body": fixture(day), "url": url,
                    "headers": {"Content-Type": "text/plain"}}
        result = run_preflight("a" * 40, "123", "456", "15", "takenthatusernameis-collab",
                               fetcher=fake_fetch, sample_dates=("2026-11-30",))
        self.assertEqual(result["candidate_id"], CANDIDATE_ID)
        self.assertEqual(result["execution_status"], "COMPLETED")
        self.assertEqual(result["source_acceptance"], "NOT_ACCEPTED")
        self.assertEqual(result["hypothesis_status"], "IDEA_NOT_ADMITTED")
        self.assertEqual(result["model_status"], "NOT_RUN")
        self.assertEqual(result["backtest_status"], "NOT_RUN")
        self.assertFalse(result["raw_source_persisted"])

    def test_http_404_is_source_unavailability_not_a_parser_crash(self):
        def fake_fetch(url):
            return {"status": 404, "body": b"", "url": url, "headers": {}, "error": "HTTP 404"}
        result = run_preflight("a" * 40, "123", "456", "15", "takenthatusernameis-collab",
                               fetcher=fake_fetch, sample_dates=("2009-08-03",))
        self.assertEqual(result["execution_status"], "COMPLETED")
        self.assertEqual(result["source_acceptance"], "NOT_ACCEPTED")
        self.assertEqual(result["samples"][0]["http_status"], 404)
        self.assertFalse(result["technical_gates"]["all_representative_dates_available"])

    def test_runtime_network_failure_is_execution_error(self):
        def fake_fetch(url):
            raise TimeoutError("fixture timeout")
        result = run_preflight("a" * 40, "123", "456", "15", "takenthatusernameis-collab",
                               fetcher=fake_fetch, sample_dates=("2026-11-30",))
        self.assertEqual(result["execution_status"], "ERROR")
        self.assertEqual(result["source_acceptance"], "NOT_ACCEPTED")
        self.assertEqual(execution_exit_code(result), 1)

    def test_completed_source_nonacceptance_is_a_successful_preflight_execution(self):
        self.assertEqual(execution_exit_code({"execution_status": "COMPLETED", "source_acceptance": "NOT_ACCEPTED"}), 0)
        self.assertEqual(execution_exit_code({"execution_status": "ERROR", "source_acceptance": "NOT_ACCEPTED"}), 1)


if __name__ == "__main__":
    unittest.main()
