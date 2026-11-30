import json
import re
import tempfile
import unittest
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from research.h41_reserve_source_preflight import (
    FetchResult,
    parse_fred_calendar_page,
    parse_release_index,
    parse_release_page,
    run_full_history_preflight,
    run_preflight,
    validate_pdf_crosscheck,
    validate_provenance,
)

FIXTURE_HTML = b"""<!doctype html>
<html><body>
<p>Release Date: Thursday, January 6, 2022</p>
<h2>1. Factors Affecting Reserve Balances of Depository Institutions</h2>
<p>Millions of dollars</p>
<p>Averages of daily figures</p>
<p>Week ended Jan 5, 2022</p>
<p>Reserve Bank credit 8,720,173</p>
<p>Primary credit 494</p>
<p>Reverse repurchase agreements (12) 320,031</p>
<p>U.S. Treasury, General Account 900,000</p>
<p>Total factors supplying reserve funds 8,807,725</p>
<p>Reserve balances with Federal Reserve Banks 2,500,000</p>
<p>1A. Memorandum Items</p>
</body></html>
"""

FIXTURE_PDF_TEXT = """
1. Factors Affecting Reserve Balances of Depository Institutions
Millions of dollars Averages of daily figures Week ended Jan 5, 2022
Reserve Bank credit 8,720,173
Primary credit 494
Reverse repurchase agreements (12) 320,031
U.S. Treasury, General Account 900,000
Total factors supplying reserve funds 8,807,725
Reserve balances with Federal Reserve Banks 2,500,000
1A. Memorandum Items
"""


class H41ReserveSourcePreflightTests(unittest.TestCase):
    def test_release_page_parses_dated_weekly_average_and_core_fields(self):
        record = parse_release_page(FIXTURE_HTML, "2022-01-06")
        self.assertEqual(record["release_date"], "2022-01-06")
        self.assertEqual(record["week_ended"], "2022-01-05")
        self.assertEqual(record["measurement_basis"], "weekly average of daily figures")
        self.assertEqual(record["units"], "millions of dollars")
        self.assertEqual(record["fields"]["reserve_balances"], 2_500_000)
        self.assertEqual(record["fields"]["primary_credit"], 494)
        self.assertEqual(record["fields"]["reverse_repurchase_agreements"], 320_031)
        self.assertEqual(record["fields"]["tga"], 900_000)

    def test_parenthesized_footnote_is_not_misread_as_a_data_value(self):
        record = parse_release_page(FIXTURE_HTML, "2022-01-06")
        self.assertEqual(record["fields"]["reverse_repurchase_agreements"], 320_031)

    def test_superscript_footnote_is_ignored_when_present(self):
        html = FIXTURE_HTML.replace(
            b"Reverse repurchase agreements (12)",
            b"Reverse repurchase agreements<sup>12</sup>",
        )
        record = parse_release_page(html, "2022-01-06")
        self.assertEqual(record["fields"]["reverse_repurchase_agreements"], 320_031)

    def test_superscript_footnote_is_not_misread_as_a_data_value(self):
        record = parse_release_page(FIXTURE_HTML, "2022-01-06")
        self.assertEqual(record["fields"]["reverse_repurchase_agreements"], 320_031)

    def test_release_date_mismatch_fails_closed(self):
        with self.assertRaisesRegex(ValueError, "release-date mismatch"):
            parse_release_page(FIXTURE_HTML, "2022-01-13")

    def test_pdf_table_one_values_must_match_historical_html(self):
        record = parse_release_page(FIXTURE_HTML, "2022-01-06")
        result = validate_pdf_crosscheck(FIXTURE_PDF_TEXT, record)
        self.assertEqual(result["matched_fields"], 6)
        bad_pdf = FIXTURE_PDF_TEXT.replace("2,500,000", "2,400,000")
        with self.assertRaisesRegex(ValueError, "HTML/PDF Table 1 values disagree"):
            validate_pdf_crosscheck(bad_pdf, record)

    def test_exact_owner_control_and_commit_provenance_is_required(self):
        validate_provenance("123456789", "15", "takenthatusernameis-collab", "a" * 40, "a" * 40)
        with self.assertRaisesRegex(ValueError, "authorized owner"):
            validate_provenance("123456789", "15", "someone-else", "a" * 40, "a" * 40)
        with self.assertRaisesRegex(ValueError, "does not match"):
            validate_provenance("123456789", "15", "takenthatusernameis-collab", "a" * 40, "b" * 40)

    def test_completed_sample_remains_not_accepted_and_persists_metadata_only(self):
        def fake_fetch(url, timeout):
            if url.endswith("/h41.pdf"):
                return FetchResult(b"%PDF-fixture", 200, {"content-type": "application/pdf"}, url)
            return FetchResult(FIXTURE_HTML, 200, {"content-type": "text/html"}, url)

        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "preflight.json"
            result = run_preflight(
                output_path=output,
                run_id="12345",
                source_sha="a" * 40,
                source_comment_id="123456789",
                source_control_pr="15",
                source_actor="takenthatusernameis-collab",
                github_sha="a" * 40,
                sample_dates=("2022-01-06",),
                fetcher=fake_fetch,
                pdf_text_extractor=lambda payload: FIXTURE_PDF_TEXT,
                now=datetime(2026, 11, 30, 1, 15, tzinfo=timezone.utc),
            )
            self.assertEqual(result["execution_status"], "COMPLETED")
            self.assertEqual(result["source_acceptance"], "NOT_ACCEPTED")
            self.assertEqual(result["sample_summary"]["parsed_releases"], 1)
            self.assertTrue(output.exists())
            saved = json.loads(output.read_text(encoding="utf-8"))
            self.assertEqual(saved["source_acceptance"], "NOT_ACCEPTED")
            self.assertNotIn("raw_html", saved)
            self.assertNotIn("raw_pdf", saved)

    def test_workflow_writes_a_real_github_output_line_delimiter(self):
        workflow_path = (
            Path(__file__).resolve().parents[1]
            / ".github"
            / "workflows"
            / "h41-reserve-source-preflight.yml"
        )
        workflow_text = workflow_path.read_text(encoding="utf-8")
        self.assertIn(r'handle.write(f"execution_status={status}\n")', workflow_text)
        self.assertNotIn(r'handle.write(f"execution_status={status}\\n")', workflow_text)

    def test_bad_provenance_is_execution_error_not_source_acceptance(self):
        with tempfile.TemporaryDirectory() as directory:
            result = run_preflight(
                output_path=Path(directory) / "preflight.json",
                run_id="12345",
                source_sha="a" * 40,
                source_comment_id="123456789",
                source_control_pr="15",
                source_actor="unauthorized",
                github_sha="a" * 40,
                sample_dates=("2022-01-06",),
                fetcher=lambda url, timeout: self.fail("network must not be called"),
                pdf_text_extractor=lambda payload: FIXTURE_PDF_TEXT,
            )
        self.assertEqual(result["execution_status"], "ERROR")
        self.assertEqual(result["source_acceptance"], "NOT_ACCEPTED")
        self.assertEqual(result["errors"][0]["stage"], "provenance")


    def test_release_index_enumerates_only_unique_official_dated_links_since_cutover(self):
        payload = b"""
        <html><body>
        <p>Last Update: November 27, 2026</p>
        <a href="/releases/h41/20171228/">old</a>
        <a href="/releases/h41/20180104/">2018</a>
        <a href="https://www.federalreserve.gov/releases/h41/20180104/">duplicate</a>
        <a href="/releases/h41/20261127/">latest</a>
        <a href="https://example.com/releases/h41/20261127/">external</a>
        </body></html>
        """
        result = parse_release_index(payload)
        self.assertEqual(result["release_dates"], ["2018-01-04", "2026-11-27"])
        self.assertEqual(result["link_count"], 3)
        self.assertEqual(result["duplicate_link_count"], 1)
        self.assertEqual(result["last_update"], "2026-11-27")

    def test_full_history_preflight_parses_every_indexed_page_and_crosschecks_bounded_pdfs(self):
        release_dates = ("2018-01-04", "2019-01-03", "2020-01-02", "2020-03-26")
        index_html = (
            '<html><body><p>Last Update: November 27, 2026</p>'
            + "".join(
                f'<a href="/releases/h41/{item.replace("-", "")}/">{item}</a>'
                for item in release_dates
            )
            + "</body></html>"
        ).encode()
        index_url = "https://www.federalreserve.gov/releases/h41/default.htm"
        pdf_payloads = {
            ("%PDF-" + item.replace("-", "")).encode(): item
            for item in release_dates
        }

        def fake_fetch(url, timeout):
            if url == index_url:
                return FetchResult(index_html, 200, {"content-type": "text/html"}, url)
            match = re.search(r"/h41/(\d{8})/", url)
            if not match:
                self.fail(f"unexpected H.4.1 URL: {url}")
            release_date = datetime.strptime(match.group(1), "%Y%m%d").date()
            if url.endswith("/h41.pdf"):
                payload = ("%PDF-" + match.group(1)).encode()
                return FetchResult(payload, 200, {"content-type": "application/pdf"}, url)
            week_ended = release_date - timedelta(days=1)
            html = FIXTURE_HTML.replace(
                b"Thursday, January 6, 2022",
                f"{release_date.strftime('%A, %B')} {release_date.day}, {release_date.year}".encode(),
            ).replace(
                b"Jan 5, 2022",
                f"{week_ended.strftime('%b')} {week_ended.day}, {week_ended.year}".encode(),
            )
            return FetchResult(html, 200, {"content-type": "text/html"}, url)

        def fake_pdf_text(payload):
            release_date = date.fromisoformat(pdf_payloads[payload])
            week_ended = release_date - timedelta(days=1)
            return FIXTURE_PDF_TEXT.replace(
                "Jan 5, 2022",
                f"{week_ended.strftime('%b')} {week_ended.day}, {week_ended.year}",
            )

        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "full-history.json"
            result = run_full_history_preflight(
                output_path=output,
                run_id="54321",
                source_sha="a" * 40,
                source_comment_id="123456789",
                source_control_pr="15",
                source_actor="takenthatusernameis-collab",
                github_sha="a" * 40,
                fetcher=fake_fetch,
                pdf_text_extractor=fake_pdf_text,
                now=datetime(2026, 11, 30, 1, 45, tzinfo=timezone.utc),
            )
            self.assertEqual(result["execution_status"], "COMPLETED")
            self.assertEqual(result["source_acceptance"], "NOT_ACCEPTED")
            self.assertEqual(result["release_summary"]["requested_releases"], 4)
            self.assertEqual(result["release_summary"]["parsed_releases"], 4)
            self.assertEqual(result["release_summary"]["pdf_crosscheck_count"], 4)
            self.assertEqual(
                result["release_summary"]["per_year_counts"],
                {"2018": 1, "2019": 1, "2020": 2},
            )
            self.assertEqual(result["release_summary"]["pdf_crosscheck_field_matches"], 24)
            self.assertTrue(output.exists())
            saved = json.loads(output.read_text(encoding="utf-8"))
            self.assertEqual(saved["source_acceptance"], "NOT_ACCEPTED")
            self.assertNotIn("raw_html", saved)
            self.assertNotIn("raw_pdf", saved)

    def test_full_history_preflight_fails_closed_when_an_indexed_page_is_missing(self):
        release_dates = ("2018-01-04", "2018-01-11")
        index_html = (
            '<html><body><p>Last Update: January 11, 2018</p>'
            + "".join(
                f'<a href="/releases/h41/{item.replace("-", "")}/">{item}</a>'
                for item in release_dates
            )
            + "</body></html>"
        ).encode()
        index_url = "https://www.federalreserve.gov/releases/h41/default.htm"

        def fake_fetch(url, timeout):
            if url == index_url:
                return FetchResult(index_html, 200, {}, url)
            if "/20180111/" in url and not url.endswith("/h41.pdf"):
                return FetchResult(b"", 404, {}, url)
            if url.endswith("/h41.pdf"):
                return FetchResult(b"%PDF-fixture", 200, {}, url)
            html = FIXTURE_HTML.replace(
                b"Thursday, January 6, 2022",
                b"Thursday, January 4, 2018",
            ).replace(b"Jan 5, 2022", b"Jan 3, 2018")
            return FetchResult(html, 200, {}, url)

        with tempfile.TemporaryDirectory() as directory:
            result = run_full_history_preflight(
                output_path=Path(directory) / "failed.json",
                run_id="54322",
                source_sha="a" * 40,
                source_comment_id="123456789",
                source_control_pr="15",
                source_actor="takenthatusernameis-collab",
                github_sha="a" * 40,
                fetcher=fake_fetch,
                pdf_text_extractor=lambda payload: FIXTURE_PDF_TEXT.replace(
                    "Jan 5, 2022", "Jan 3, 2018"
                ),
            )
        self.assertEqual(result["execution_status"], "ERROR")
        self.assertEqual(result["source_acceptance"], "NOT_ACCEPTED")
        self.assertTrue(any(error.get("stage") == "release_page" for error in result["errors"]))

    def test_full_history_preflight_rejects_bad_provenance_before_network(self):
        with tempfile.TemporaryDirectory() as directory:
            result = run_full_history_preflight(
                output_path=Path(directory) / "bad-provenance.json",
                run_id="54323",
                source_sha="a" * 40,
                source_comment_id="123456789",
                source_control_pr="15",
                source_actor="unauthorized",
                github_sha="a" * 40,
                fetcher=lambda url, timeout: self.fail("network must not be called"),
                pdf_text_extractor=lambda payload: FIXTURE_PDF_TEXT,
            )
        self.assertEqual(result["execution_status"], "ERROR")
        self.assertEqual(result["errors"][0]["stage"], "provenance")

    def test_full_history_workflow_and_bridge_require_exact_allowlisted_command(self):
        root = Path(__file__).resolve().parents[1]
        workflow_text = (root / ".github" / "workflows" / "h41-reserve-source-preflight.yml").read_text(encoding="utf-8")
        bridge_text = (root / ".github" / "workflows" / "chatgpt-control-pr-dispatch.yml").read_text(encoding="utf-8")
        self.assertIn("full_history:", workflow_text)
        self.assertIn("FULL_HISTORY: " + "$" + "{{ inputs.full_history }}", workflow_text)
        self.assertIn("--full-history", workflow_text)
        self.assertIn("github.event.comment.body == '/qfr-audit-h41-full-history'", bridge_text)
        self.assertIn("/qfr-audit-h41-full-history)", bridge_text)
        self.assertIn('full_history="true"', bridge_text)
        self.assertIn("full_history:$full_history", bridge_text)




    def test_fred_calendar_page_parses_h41_dates_and_exact_page_range(self):
        payload = b"""
        <html><body>
        <p>Sort By: Date | Name</p>
        <p>Thursday January 04, 2018 Updated 3:30 pm H.4.1 Factors Affecting Reserve Balances</p>
        <p>Thursday January 11, 2018 Updated 3:30 pm H.4.1 Factors Affecting Reserve Balances</p>
        <p>Releases 1 - 2 of 3</p>
        </body></html>
        """
        result = parse_fred_calendar_page(payload)
        self.assertEqual(result["page_start"], 1)
        self.assertEqual(result["page_end"], 2)
        self.assertEqual(result["total"], 3)
        self.assertEqual(result["release_dates"], ["2018-01-04", "2018-01-11"])

    def test_full_history_uses_paginated_fred_index_when_official_index_has_no_links(self):
        release_dates = ("2018-01-04", "2018-01-11", "2018-01-18")
        index_url = "https://www.federalreserve.gov/releases/h41/default.htm"
        fred_base = "https://fred.stlouisfed.org/releases/calendar"
        official_index = b"<html><body><p>Last Update: November 27, 2026</p></body></html>"

        def fred_page(items, page_start, page_end, total):
            rows = "".join(
                f"<p>Thursday {date.fromisoformat(item).strftime('%B %d, %Y')} "
                "Updated 3:30 pm H.4.1 Factors Affecting Reserve Balances</p>"
                for item in items
            )
            return (
                "<html><body><p>Sort By: Date | Name</p>"
                + rows
                + f"<p>Releases {page_start} - {page_end} of {total}</p>"
                + "</body></html>"
            ).encode()

        fred_pages = {
            1: fred_page(release_dates[:2], 1, 2, 3),
            2: fred_page(release_dates[2:], 3, 3, 3),
        }

        def fake_fetch(url, timeout):
            if url == index_url:
                return FetchResult(official_index, 200, {"content-type": "text/html"}, url)
            if url.startswith(fred_base):
                page_number = int(re.search(r"pageID=(\d+)", url).group(1))
                return FetchResult(fred_pages[page_number], 200, {"content-type": "text/html"}, url)
            match = re.search(r"/h41/(\d{8})/", url)
            if not match:
                self.fail(f"unexpected H.4.1 URL: {url}")
            release_date = datetime.strptime(match.group(1), "%Y%m%d").date()
            if url.endswith("/h41.pdf"):
                return FetchResult(
                    ("%PDF-" + match.group(1)).encode(),
                    200,
                    {"content-type": "application/pdf"},
                    url,
                )
            week_ended = release_date - timedelta(days=1)
            html = FIXTURE_HTML.replace(
                b"Thursday, January 6, 2022",
                f"{release_date.strftime('%A, %B')} {release_date.day}, {release_date.year}".encode(),
            ).replace(
                b"Jan 5, 2022",
                f"{week_ended.strftime('%b')} {week_ended.day}, {week_ended.year}".encode(),
            )
            return FetchResult(html, 200, {"content-type": "text/html"}, url)

        def fake_pdf_text(payload):
            release_date = datetime.strptime(payload.decode().split("-")[-1], "%Y%m%d").date()
            week_ended = release_date - timedelta(days=1)
            return FIXTURE_PDF_TEXT.replace(
                "Jan 5, 2022",
                f"{week_ended.strftime('%b')} {week_ended.day}, {week_ended.year}",
            )

        with tempfile.TemporaryDirectory() as directory:
            result = run_full_history_preflight(
                output_path=Path(directory) / "fred-fallback.json",
                run_id="54324",
                source_sha="a" * 40,
                source_comment_id="123456789",
                source_control_pr="15",
                source_actor="takenthatusernameis-collab",
                github_sha="a" * 40,
                fetcher=fake_fetch,
                pdf_text_extractor=fake_pdf_text,
                now=datetime(2026, 11, 30, 1, 55, tzinfo=timezone.utc),
            )
        self.assertEqual(result["execution_status"], "COMPLETED")
        self.assertEqual(result["source_acceptance"], "NOT_ACCEPTED")
        self.assertEqual(result["release_summary"]["index_method"], "FRED_RELEASE_CALENDAR_FALLBACK")
        self.assertEqual(result["release_summary"]["requested_releases"], 3)
        self.assertEqual(result["release_summary"]["parsed_releases"], 3)
        self.assertEqual(result["release_summary"]["pdf_crosscheck_count"], 2)
        self.assertEqual(result["release_index"]["fred_calendar"]["page_count"], 2)
        self.assertEqual(result["release_index"]["fred_calendar"]["parsed_events"], 3)
        self.assertEqual(result["release_index"]["official_release_index_last_update"], "2026-11-27")

    def test_release_index_parser_is_defined_once_after_fallback_repair(self):
        source = Path(__file__).with_name("h41_reserve_source_preflight.py").read_text(encoding="utf-8")
        self.assertEqual(source.count("class ReleaseIndexLinkParser"), 1)
        self.assertEqual(source.count("def parse_release_index("), 1)



if __name__ == "__main__":
    unittest.main()
