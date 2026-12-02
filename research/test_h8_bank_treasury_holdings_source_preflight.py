import unittest

from research.h8_bank_treasury_holdings_source_preflight import (
    CANDIDATE_ID,
    execution_exit_code,
    parse_h8_release_page,
    parse_treasury_xml,
    run_preflight,
)


H8_FIXTURE = b"""
<html><body>
<p>Release Date: January 8, 2010</p>
<p>For use at 4:15 p.m. Eastern Time; January 8, 2010</p>
<table>
<tr><th>Account</th><th>Week ending</th><th>Dec 9</th><th>Dec 16</th><th>Dec 23</th><th>Dec 30</th></tr>
<tr><td>3</td><td>Treasury and agency securities</td><td>1,412.8</td><td>1,429.9</td><td>1,425.1</td><td>1,442.3</td></tr>
</table></body></html>
"""

TREASURY_XML_FIXTURE = b"""
<?xml version="1.0" encoding="utf-8"?>
<feed xmlns="http://www.w3.org/2005/Atom"
      xmlns:m="http://schemas.microsoft.com/ado/2007/08/dataservices/metadata"
      xmlns:d="http://schemas.microsoft.com/ado/2007/08/dataservices">
  <entry><content><m:properties>
    <d:record_date m:type="Edm.DateTime">2019-01-02T00:00:00</d:record_date>
    <d:par_yield_2yr>2.50</d:par_yield_2yr>
    <d:par_yield_5yr>2.60</d:par_yield_5yr>
    <d:par_yield_10yr>2.70</d:par_yield_10yr>
  </m:properties></content></entry>
  <entry><content><m:properties>
    <d:record_date m:type="Edm.DateTime">2019-01-03T00:00:00</d:record_date>
    <d:par_yield_2yr>2.51</d:par_yield_2yr>
    <d:par_yield_5yr>2.61</d:par_yield_5yr>
    <d:par_yield_10yr>2.71</d:par_yield_10yr>
  </m:properties></content></entry>
</feed>
"""


class H8BankTreasurySourcePreflightTests(unittest.TestCase):
    def test_h8_parser_recognizes_release_date_time_week_and_treasury_row(self):
        result = parse_h8_release_page(H8_FIXTURE, "2010-01-08")
        self.assertEqual(result["release_date"], "2010-01-08")
        self.assertTrue(result["release_date_matches"])
        self.assertTrue(result["explicit_415_release_time_present"])
        self.assertTrue(result["week_ending_header_present"])
        self.assertEqual(result["treasury_agency_row_count"], 1)
        self.assertEqual(result["max_treasury_agency_numeric_cells"], 5)
        self.assertTrue(result["schema_valid"])

    def test_h8_wrong_release_date_does_not_pass(self):
        result = parse_h8_release_page(H8_FIXTURE, "2010-01-15")
        self.assertFalse(result["release_date_matches"])

    def test_h8_missing_treasury_security_line_is_not_accepted(self):
        body = H8_FIXTURE.replace(b"Treasury and agency securities", b"Other securities")
        result = parse_h8_release_page(body, "2010-01-08")
        self.assertFalse(result["schema_valid"])
        self.assertEqual(result["treasury_agency_row_count"], 0)

    def test_treasury_xml_parser_validates_dates_and_required_maturities(self):
        result = parse_treasury_xml(TREASURY_XML_FIXTURE, 2019)
        self.assertEqual(result["entry_count"], 2)
        self.assertEqual(result["dated_rows"], 2)
        self.assertEqual(result["unique_dates"], 2)
        self.assertEqual(result["duplicate_dates"], 0)
        self.assertEqual(result["rows_with_all_required_tenors"], 2)
        self.assertEqual(result["first_date"], "2019-01-02")
        self.assertEqual(result["last_date"], "2019-01-03")
        self.assertTrue(result["schema_valid"])

    def test_treasury_xml_duplicate_dates_are_detected(self):
        duplicate = TREASURY_XML_FIXTURE.replace(
            b"2019-01-03T00:00:00", b"2019-01-02T00:00:00"
        )
        result = parse_treasury_xml(duplicate, 2019)
        self.assertEqual(result["duplicate_dates"], 1)

    def test_treasury_xml_missing_tenor_is_visible(self):
        body = TREASURY_XML_FIXTURE.replace(b"<d:par_yield_10yr>2.70</d:par_yield_10yr>", b"")
        result = parse_treasury_xml(body, 2019)
        self.assertEqual(result["required_tenor_valid_counts"]["par_yield_10yr"], 1)
        self.assertEqual(result["rows_with_all_required_tenors"], 1)

    def test_preflight_separates_successful_execution_from_source_acceptance(self):
        def fake_fetch(url):
            if "/releases/h8/" in url:
                return {
                    "status": 200, "body": H8_FIXTURE, "url": url,
                    "headers": {"Content-Type": "text/html"},
                }
            return {
                "status": 200, "body": TREASURY_XML_FIXTURE, "url": url,
                "headers": {"Content-Type": "application/atom+xml"},
            }

        result = run_preflight(
            "a" * 40, "123", "456", "15", "takenthatusernameis-collab",
            fetcher=fake_fetch,
            h8_dates=("2010-01-08",),
            treasury_years=(2019,),
        )
        self.assertEqual(result["candidate_id"], CANDIDATE_ID)
        self.assertEqual(result["execution_status"], "COMPLETED")
        self.assertEqual(result["source_acceptance"], "NOT_ACCEPTED")
        self.assertEqual(result["feature_source_acceptance"], "NOT_ACCEPTED")
        self.assertEqual(result["target_source_acceptance"], "NOT_ACCEPTED")
        self.assertEqual(result["hypothesis_status"], "IDEA_NOT_ADMITTED")
        self.assertEqual(result["model_status"], "NOT_RUN")
        self.assertEqual(result["backtest_status"], "NOT_RUN")
        self.assertFalse(result["raw_source_persisted"])

    def test_http_403_is_a_source_availability_failure_not_execution_error(self):
        def fake_fetch(url):
            return {"status": 403, "body": b"", "url": url, "headers": {}, "error": "HTTP 403"}

        result = run_preflight(
            "a" * 40, "123", "456", "15", "takenthatusernameis-collab",
            fetcher=fake_fetch,
            h8_dates=("2010-01-08",),
            treasury_years=(),
        )
        self.assertEqual(result["execution_status"], "COMPLETED")
        self.assertEqual(result["source_acceptance"], "NOT_ACCEPTED")
        self.assertFalse(result["technical_gates"]["h8_archived_release_pages_all_available"])

    def test_runtime_network_failure_is_execution_error(self):
        def fake_fetch(url):
            raise TimeoutError("fixture timeout")

        result = run_preflight(
            "a" * 40, "123", "456", "15", "takenthatusernameis-collab",
            fetcher=fake_fetch,
            h8_dates=("2010-01-08",),
            treasury_years=(),
        )
        self.assertEqual(result["execution_status"], "ERROR")
        self.assertEqual(execution_exit_code(result), 1)

    def test_completed_source_nonacceptance_is_successful_preflight_execution(self):
        self.assertEqual(execution_exit_code({
            "execution_status": "COMPLETED", "source_acceptance": "NOT_ACCEPTED"
        }), 0)
        self.assertEqual(execution_exit_code({
            "execution_status": "ERROR", "source_acceptance": "NOT_ACCEPTED"
        }), 1)


if __name__ == "__main__":
    unittest.main()
