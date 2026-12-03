import unittest
from datetime import date
from io import BytesIO
from unittest.mock import patch
from urllib.error import HTTPError

from research.ecb_bls_eurostat_source_preflight import (
    SCREEN_ID, execution_exit_code, parse_ecb_bls_csv, parse_eurostat_daily_tsv,
    parse_release_index, run_preflight, validate_provenance, _build_ecb_url, fetch_bytes,
)

SHA = "a" * 40
OWNER = "takenthatusernameis-collab"
ECB_HEADER = (
    "KEY,FREQ,REF_AREA,BANK_SELECTION,BLS_ITEM,BLS_COUNT,BLS_COUNT_DETAIL,"
    "TIME_HORIZON,EFFECT_DOMAIN,MARKET_ROLE,BLS_AGG_METHOD,TIME_PERIOD,OBS_VALUE"
)


def ecb_body(aggregation="FNET"):
    rows = [
        ECB_HEADER,
        f"BLS.Q.DE.ALL.O.E.Z.B3.ST.S.{aggregation},Q,DE,ALL,O,E,Z,B3,ST,S,{aggregation},2020-Q1,0.2",
        f"BLS.Q.FR.ALL.O.E.Z.B3.ST.S.{aggregation},Q,FR,ALL,O,E,Z,B3,ST,S,{aggregation},2020-Q1,-0.1",
        "BLS.Q.U2.ALL.O.E.Z.B3.ST.S.WFNET,Q,U2,ALL,O,E,Z,B3,ST,S,WFNET,2020-Q1,0.3",
    ]
    return ("\n".join(rows) + "\n").encode()


def eurostat_body():
    separator = chr(92)
    return (
        "freq,unit,geo" + separator + "TIME_PERIOD\t2020-01-01\t2020-01-02\n"
        "D,PC_PA,DE\t0.5\t:\n"
        "D,PC_PA,FR\t0.2p\t0.3\n"
    ).encode()


class ECBEurostatSourcePreflightTests(unittest.TestCase):
    def test_http_400_error_body_is_retained_as_bounded_diagnostic(self):
        error = HTTPError(
            "https://data-api.ecb.europa.eu/example", 400, "Bad Request", {},
            BytesIO(b"Invalid dataflow reference"),
        )
        with patch(
            "research.ecb_bls_eurostat_source_preflight.urlopen",
            side_effect=error,
        ):
            with self.assertRaisesRegex(RuntimeError, "Invalid dataflow reference"):
                fetch_bytes("https://data-api.ecb.europa.eu/example")

    def test_ecb_rest_series_key_uses_empty_dimension_for_wildcard(self):
        fnet_url = _build_ecb_url("FNET", "2026-Q4")
        bfnet_url = _build_ecb_url("BFNET", "2026-Q4")
        self.assertIn("/BLS/BLS.Q..ALL.O.E.Z.B3.ST.S.FNET?", fnet_url)
        self.assertIn("/BLS/BLS.Q..ALL.O.E.Z.B3.ST.S.BFNET?", bfnet_url)
        self.assertNotIn("BLS.Q.*.", fnet_url)
        self.assertIn("startPeriod=2003-Q1", fnet_url)
        self.assertIn("endPeriod=2026-Q4", fnet_url)

    def test_provenance_is_fail_closed(self):
        validate_provenance(SHA, "123", "456", "15", OWNER)
        with self.assertRaisesRegex(ValueError, "control PR"):
            validate_provenance(SHA, "123", "456", "16", OWNER)
        with self.assertRaisesRegex(ValueError, "commit SHA"):
            validate_provenance("not-a-sha", "123", "456", "15", OWNER)

    def test_ecb_csv_counts_country_observations_without_returning_values(self):
        result = parse_ecb_bls_csv(ecb_body(), "FNET")
        self.assertTrue(result["schema_valid"])
        self.assertEqual(result["rows"], 3)
        self.assertEqual(result["country_count"], 2)
        self.assertEqual(result["country_codes"], ["DE", "FR"])
        self.assertEqual(result["numeric_observations"], 3)
        self.assertEqual(result["quarter_country_counts"], {"2020-Q1": 2})
        self.assertNotIn("0.2", str(result))

    def test_ecb_csv_duplicate_country_period_fails(self):
        duplicate = (
            ECB_HEADER + "\n"
            + "k,Q,DE,ALL,O,E,Z,B3,ST,S,FNET,2020-Q1,0.2\n"
            + "k2,Q,DE,ALL,O,E,Z,B3,ST,S,FNET,2020-Q1,0.3\n"
        ).encode()
        with self.assertRaisesRegex(ValueError, "duplicate ECB BLS"):
            parse_ecb_bls_csv(duplicate, "FNET")

    def test_eurostat_tsv_parses_daily_country_panel_and_flags(self):
        result = parse_eurostat_daily_tsv(eurostat_body())
        self.assertTrue(result["schema_valid"])
        self.assertEqual(result["country_codes"], ["DE", "FR"])
        self.assertEqual(result["country_count"], 2)
        self.assertEqual(result["numeric_observations"], 3)
        self.assertEqual(result["missing_observations"], 1)
        self.assertEqual(result["flagged_observations"], 1)
        self.assertEqual(result["first_period"], "2020-01-01")
        self.assertEqual(result["last_period"], "2020-01-02")

    def test_eurostat_tsv_duplicate_series_key_fails(self):
        separator = chr(92)
        body = (
            "freq,unit,geo" + separator + "TIME_PERIOD\t2020-01-01\n"
            "D,PC_PA,DE\t0.5\nD,PC_PA,DE\t0.6\n"
        ).encode()
        with self.assertRaisesRegex(ValueError, "duplicate series key"):
            parse_eurostat_daily_tsv(body)

    def test_eurostat_tsv_requires_geo_dimension(self):
        separator = chr(92)
        body = ("freq,unit" + separator + "TIME_PERIOD\t2020-01-01\nD,PC_PA\t0.5\n").encode()
        with self.assertRaisesRegex(ValueError, "no geo dimension"):
            parse_eurostat_daily_tsv(body)

    def test_release_index_extracts_dated_pages_only(self):
        body = (
            '<a href="/stats/ecb_surveys/bank_lending_survey/html/ecb.blssurvey2020q1.en.html">'
            "29 April 2020 BLS release</a>"
            '<a href="/stats/ecb_surveys/bank_lending_survey/html/all-releases.en.html">all releases</a>'
        ).encode()
        links = parse_release_index(body)
        self.assertEqual(len(links), 1)
        self.assertEqual(links[0]["release_date"], "2020-04-29")
        self.assertIn("ecb.blssurvey2020q1", links[0]["url"])

    def test_completed_but_unaccepted_screen_is_not_an_execution_failure(self):
        def fake_fetch(url):
            if "BLS.Q..ALL.O.E.Z.B3.ST.S.FNET" in url:
                body = ecb_body("FNET")
            elif "BLS.Q..ALL.O.E.Z.B3.ST.S.BFNET" in url:
                body = ecb_body("BFNET")
            elif "irt_lt_mcby_d" in url:
                body = eurostat_body()
            elif "all-releases" in url:
                body = (
                    '<a href="/stats/ecb_surveys/bank_lending_survey/html/ecb.blssurvey2020q1.en.html">'
                    "29 April 2020 BLS release</a>"
                ).encode()
            else:
                body = b"<html><body>Release date 29 April 2020</body></html>"
            return {"status": 200, "body": body, "url": url, "headers": {"Content-Type": "text/plain"}}

        result = run_preflight(
            SHA, "123", "456", "15", OWNER, fetcher=fake_fetch,
            as_of_date=date(2026, 12, 3),
        )
        self.assertEqual(result["screen_id"], SCREEN_ID)
        self.assertEqual(result["execution_status"], "COMPLETED")
        self.assertEqual(result["source_acceptance"], "NOT_ACCEPTED")
        self.assertEqual(result["hypothesis_status"], "IDEA_NOT_ADMITTED")
        self.assertEqual(result["model_status"], "NOT_RUN")
        self.assertEqual(result["backtest_status"], "NOT_RUN")
        self.assertFalse(result["raw_source_bodies_persisted"])
        self.assertFalse(result["observation_values_persisted"])
        self.assertEqual(result["country_panel_comparison"]["ecb_fnet_country_count"], 2)
        self.assertEqual(execution_exit_code(result), 0)

    def test_http_404_is_completed_source_unavailability(self):
        def fake_fetch(url):
            return {"status": 404, "body": b"", "url": url, "headers": {}}
        result = run_preflight(
            SHA, "123", "456", "15", OWNER, fetcher=fake_fetch,
            as_of_date=date(2026, 12, 3),
        )
        self.assertEqual(result["execution_status"], "COMPLETED")
        self.assertEqual(result["source_acceptance"], "NOT_ACCEPTED")
        self.assertFalse(any(result["source_gates"].values()))
        self.assertEqual(execution_exit_code(result), 0)

    def test_invalid_source_schema_is_an_execution_error(self):
        def fake_fetch(url):
            if "all-releases" in url:
                return {"status": 404, "body": b"", "url": url, "headers": {}}
            if "irt_lt_mcby_d" in url:
                return {"status": 200, "body": b"not-a-tsv", "url": url, "headers": {}}
            return {"status": 404, "body": b"", "url": url, "headers": {}}
        with self.assertRaisesRegex(ValueError, "header"):
            run_preflight(
                SHA, "123", "456", "15", OWNER, fetcher=fake_fetch,
                as_of_date=date(2026, 12, 3),
            )


if __name__ == "__main__":
    unittest.main()
