import json
import re
import tempfile
import unittest
from datetime import date, datetime, timedelta, timezone
from urllib.parse import parse_qs, urlparse
from urllib.error import HTTPError
from pathlib import Path

from research.h41_reserve_source_preflight import (
    FetchResult,
    parse_alfred_calendar_page,
    parse_release_index,
    parse_release_page,
    fetch_alfred_release_dates,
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

    def test_release_page_uses_for_release_at_date_and_records_later_revision_header(self):
        html = (
            FIXTURE_HTML
            .replace(
                b"Release Date: Thursday, January 6, 2022",
                b"Release Date: Friday, May 15, 2020",
            )
            .replace(
                b"Week ended Jan 5, 2022",
                b"Week ended May 13, 2020",
            )
            .replace(
                b"<h2>1. Factors Affecting Reserve Balances",
                b"<p>For Release at 4:30 P.M. Eastern time May 14, 2020</p>"
                b"<p>Note: The cover note was revised on May 15, 2020, to provide clarification.</p>"
                b"<h2>1. Factors Affecting Reserve Balances",
            )
        )
        record = parse_release_page(html, "2020-05-14")
        self.assertEqual(record["release_date"], "2020-05-14")
        self.assertEqual(record["release_date_source"], "FOR_RELEASE_AT")
        self.assertEqual(record["page_header_release_date"], "2020-05-15")
        self.assertEqual(record["page_revision_date"], "2020-05-15")
        self.assertTrue(record["header_date_differs_from_for_release_at"])
        self.assertEqual(record["explicit_release_date"], "2020-05-14")
        self.assertEqual(record["explicit_release_time"], "4:30 P.M.")
        self.assertEqual(record["explicit_release_timezone"], "Eastern time")
        self.assertEqual(record["time_precision"], "EXPLICIT_ON_RELEASE_PAGE")

    def test_release_page_rejects_unexplained_header_and_for_release_at_date_disagreement(self):
        html = (
            FIXTURE_HTML
            .replace(
                b"Release Date: Thursday, January 6, 2022",
                b"Release Date: Friday, May 15, 2020",
            )
            .replace(
                b"Week ended Jan 5, 2022",
                b"Week ended May 13, 2020",
            )
            .replace(
                b"<h2>1. Factors Affecting Reserve Balances",
                b"<p>For Release at 4:30 P.M. Eastern time May 14, 2020</p>"
                b"<h2>1. Factors Affecting Reserve Balances",
            )
        )
        with self.assertRaisesRegex(ValueError, "without a matching revision note"):
            parse_release_page(html, "2020-05-14")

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




    def test_alfred_calendar_page_parses_h41_dates_and_exact_page_range(self):
        payload = b"""
        <html><body>
        <p>Sort By: Date | Name</p>
        <p>Thursday January 04, 2018 Updated 3:30 pm H.4.1 Factors Affecting Reserve Balances</p>
        <p>Thursday January 11, 2018 Updated 3:30 pm H.4.1 Factors Affecting Reserve Balances</p>
        <p>Releases 1 - 2 of 3</p>
        </body></html>
        """
        result = parse_alfred_calendar_page(payload)
        self.assertEqual(result["page_start"], 1)
        self.assertEqual(result["page_end"], 2)
        self.assertEqual(result["total"], 3)
        self.assertEqual(result["release_dates"], ["2018-01-04", "2018-01-11"])

    def test_full_history_uses_paginated_alfred_index_when_official_index_has_no_links(self):
        release_dates = ("2018-01-04", "2018-01-11", "2018-01-18")
        index_url = "https://www.federalreserve.gov/releases/h41/default.htm"
        alfred_base = "https://alfred.stlouisfed.org/releases/calendar"
        official_index = b"<html><body><p>Last Update: November 27, 2026</p></body></html>"

        def alfred_page(items, page_start, page_end, total):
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

        alfred_pages = {
            1: alfred_page(release_dates[:2], 1, 2, 3),
            2: alfred_page(release_dates[2:], 3, 3, 3),
        }

        def fake_fetch(url, timeout):
            if url == index_url:
                return FetchResult(official_index, 200, {"content-type": "text/html"}, url)
            if url.startswith(alfred_base):
                query = parse_qs(urlparse(url).query)
                self.assertEqual(query.get("y"), ["2018"])
                self.assertEqual(query.get("ob"), ["rd"])
                self.assertEqual(query.get("od"), ["asc"])
                page_number = int(query["pageID"][0])
                return FetchResult(alfred_pages[page_number], 200, {"content-type": "text/html"}, url)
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
                output_path=Path(directory) / "alfred-fallback.json",
                run_id="54324",
                source_sha="a" * 40,
                source_comment_id="123456789",
                source_control_pr="15",
                source_actor="takenthatusernameis-collab",
                github_sha="a" * 40,
                fetcher=fake_fetch,
                pdf_text_extractor=fake_pdf_text,
                now=datetime(2018, 1, 18, 1, 55, tzinfo=timezone.utc),
            )
        self.assertEqual(result["execution_status"], "COMPLETED")
        self.assertEqual(result["source_acceptance"], "NOT_ACCEPTED")
        self.assertEqual(result["release_summary"]["index_method"], "ALFRED_YEAR_PARTITIONED_OFFICIAL_PAGE_RECONCILIATION")
        self.assertEqual(result["release_summary"]["requested_releases"], 3)
        self.assertEqual(result["release_summary"]["parsed_releases"], 3)
        self.assertEqual(result["release_summary"]["pdf_crosscheck_count"], 2)
        self.assertEqual(result["release_index"]["alfred_calendar"]["page_count"], 2)
        self.assertEqual(result["release_index"]["alfred_calendar"]["parsed_events"], 3)
        self.assertEqual(result["release_index"]["alfred_calendar"]["year_window_count"], 1)
        self.assertEqual(result["release_index"]["alfred_calendar"]["year_windows"][0]["year"], 2018)
        self.assertEqual(result["release_index"]["official_release_index_last_update"], "2026-11-27")

    def test_alfred_calendar_is_partitioned_by_calendar_year(self):
        requested_years = []

        def alfred_page(items, page_start, page_end, total):
            rows = "".join(
                f"<p>{date.fromisoformat(item).strftime('%A %B %d, %Y')} "
                "Updated 3:30 pm H.4.1 Factors Affecting Reserve Balances</p>"
                for item in items
            )
            return (
                "<html><body><p>Sort By: Date | Name</p>"
                + rows
                + f"<p>Releases {page_start} - {page_end} of {total}</p>"
                + "</body></html>"
            ).encode()

        def fake_fetch(url, timeout):
            query = parse_qs(urlparse(url).query)
            self.assertEqual(query.get("ob"), ["rd"])
            self.assertEqual(query.get("od"), ["asc"])
            self.assertEqual(query.get("rid"), ["20"])
            self.assertEqual(query.get("pageID"), ["1"])
            year = int(query["y"][0])
            requested_years.append(year)
            if year == 2018:
                # The year endpoint returns the full year, not just the requested tail.
                items = ("2018-01-04", "2018-12-20", "2018-12-27")
            elif year == 2019:
                # The final January event is beyond the requested end date.
                items = ("2019-01-03", "2019-01-10", "2019-01-17")
            else:
                self.fail(f"unexpected ALFRED calendar year: {year}")
            payload = alfred_page(items, 1, len(items), len(items))
            return FetchResult(payload, 200, {"content-type": "text/html"}, url)

        result = fetch_alfred_release_dates(
            start_date="2018-12-20",
            end_date="2019-01-10",
            fetcher=fake_fetch,
        )
        self.assertEqual(requested_years, [2018, 2019])
        self.assertEqual(result["year_window_count"], 2)
        self.assertEqual(result["total_events"], 4)
        self.assertEqual(result["release_dates"], [
            "2018-12-20", "2018-12-27", "2019-01-03", "2019-01-10"
        ])
        self.assertEqual(result["year_windows"][0]["parsed_events"], 3)
        self.assertEqual(result["year_windows"][0]["included_events"], 2)
        self.assertEqual(result["year_windows"][1]["parsed_events"], 3)
        self.assertEqual(result["year_windows"][1]["included_events"], 2)

    def test_alfred_calendar_rejects_wrong_year_even_if_page_count_is_complete(self):
        payload = (
            "<html><body><p>Sort By: Date | Name</p>"
            "<p>Thursday January 02, 2025 Updated 3:30 pm "
            "H.4.1 Factors Affecting Reserve Balances</p>"
            "<p>Releases 1 - 1 of 1</p></body></html>"
        ).encode()
        with self.assertRaisesRegex(ValueError, "ignored the 2018 year selector"):
            fetch_alfred_release_dates(
                start_date="2018-01-01",
                end_date="2018-12-31",
                fetcher=lambda url, timeout: FetchResult(
                    payload, 200, {"content-type": "text/html"}, url
                ),
            )


    def test_alfred_calendar_event_resolves_previous_archive_slug_without_mapping_to_next_release(self):
        calendar_date = "2019-11-29"
        next_release_date = "2019-12-05"
        index_url = "https://www.federalreserve.gov/releases/h41/default.htm"
        alfred_base = "https://alfred.stlouisfed.org/releases/calendar"
        alfred_payload = (
            "<html><body><p>Sort By: Date | Name</p>"
            "<p>Friday November 29, 2019 Updated 3:30 pm H.4.1 Factors Affecting Reserve Balances</p>"
            "<p>Thursday December 05, 2019 Updated 3:30 pm H.4.1 Factors Affecting Reserve Balances</p>"
            "<p>Releases 1 - 2 of 2</p></body></html>"
        ).encode()
        official_index = b"<html><body><p>Last Update: November 27, 2026</p></body></html>"

        def fake_fetch(url, timeout):
            if url == index_url:
                return FetchResult(official_index, 200, {"content-type": "text/html"}, url)
            if url.startswith(alfred_base):
                return FetchResult(alfred_payload, 200, {"content-type": "text/html"}, url)
            match = re.search(r"/h41/(\d{8})/", url)
            if not match:
                self.fail(f"unexpected H.4.1 URL: {url}")
            slug = match.group(1)
            if slug == "20191129":
                raise HTTPError(url, 404, "Not Found", None, None)
            if slug == "20191128":
                if url.endswith("/h41.pdf"):
                    return FetchResult(b"%PDF-20191128", 200, {"content-type": "application/pdf"}, url)
                html = FIXTURE_HTML.replace(
                    b"Thursday, January 6, 2022",
                    b"Friday, November 29, 2019",
                ).replace(b"Jan 5, 2022", b"Nov 27, 2019")
                return FetchResult(html, 200, {"content-type": "text/html"}, url)
            if slug == "20191205":
                if url.endswith("/h41.pdf"):
                    return FetchResult(b"%PDF-20191205", 200, {"content-type": "application/pdf"}, url)
                html = FIXTURE_HTML.replace(
                    b"Thursday, January 6, 2022",
                    b"Thursday, December 5, 2019",
                ).replace(b"Jan 5, 2022", b"Dec 4, 2019")
                return FetchResult(html, 200, {"content-type": "text/html"}, url)
            self.fail(f"unexpected archive URL date: {slug}")

        def fake_pdf_text(payload):
            if payload == b"%PDF-20191128":
                week_ended = "Nov 27, 2019"
            elif payload == b"%PDF-20191205":
                week_ended = "Dec 4, 2019"
            else:
                self.fail(f"unexpected PDF payload: {payload!r}")
            return FIXTURE_PDF_TEXT.replace("Jan 5, 2022", week_ended)

        with tempfile.TemporaryDirectory() as directory:
            result = run_full_history_preflight(
                output_path=Path(directory) / "previous-url-date.json",
                run_id="54326",
                source_sha="c" * 40,
                source_comment_id="123456791",
                source_control_pr="15",
                source_actor="takenthatusernameis-collab",
                github_sha="c" * 40,
                start_date=calendar_date,
                fetcher=fake_fetch,
                pdf_text_extractor=fake_pdf_text,
                now=datetime(2019, 12, 5, 18, 0, tzinfo=timezone.utc),
            )

        self.assertEqual(result["execution_status"], "COMPLETED")
        self.assertEqual(result["source_acceptance"], "NOT_ACCEPTED")
        self.assertEqual(result["release_summary"]["requested_releases"], 2)
        self.assertEqual(result["release_summary"]["parsed_releases"], 2)
        self.assertEqual(result["release_summary"]["pdf_crosscheck_count"], 2)
        self.assertEqual(result["release_summary"]["calendar_mapping_count"], 2)
        self.assertEqual(result["release_summary"]["calendar_shifted_release_count"], 0)
        self.assertEqual(result["release_summary"]["calendar_archive_url_offset_count"], 1)
        self.assertEqual(result["release_pages"][0]["release_date"], calendar_date)
        self.assertEqual(result["release_pages"][0]["archive_url_date"], "2019-11-28")
        self.assertEqual(result["release_pages"][0]["archive_url_to_release_date_offset_days"], -1)
        self.assertEqual(
            result["release_pages"][0]["calendar_resolution_method"],
            "PREVIOUS_ARCHIVE_URL_DATE_MATCHES_CALENDAR_EVENT",
        )
        self.assertEqual(result["release_pages"][1]["release_date"], next_release_date)
        self.assertEqual(result["release_summary"]["calendar_date_mappings"][0]["release_shift_days"], 0)
        self.assertEqual(result["release_summary"]["calendar_date_mappings"][0]["archive_url_date"], "2019-11-28")
        self.assertEqual(
            result["pdf_crosschecks"][0]["archive_pdf_url"],
            "https://www.federalreserve.gov/releases/h41/20191128/h41.pdf",
        )


    def test_full_history_pdf_crosschecks_archive_slug_and_revised_release_pages(self):
        index_url = "https://www.federalreserve.gov/releases/h41/default.htm"
        alfred_base = "https://alfred.stlouisfed.org/releases/calendar"
        alfred_payloads = {
            "2019": (
                "<html><body><p>Sort By: Date | Name</p>"
                "<p>Thursday November 21, 2019 Updated 3:30 pm H.4.1 Factors Affecting Reserve Balances</p>"
                "<p>Friday November 29, 2019 Updated 3:30 pm H.4.1 Factors Affecting Reserve Balances</p>"
                "<p>Thursday December 05, 2019 Updated 3:30 pm H.4.1 Factors Affecting Reserve Balances</p>"
                "<p>Releases 1 - 3 of 3</p></body></html>"
            ).encode(),
            "2020": (
                "<html><body><p>Sort By: Date | Name</p>"
                "<p>Thursday May 07, 2020 Updated 3:30 pm H.4.1 Factors Affecting Reserve Balances</p>"
                "<p>Thursday May 14, 2020 Updated 3:30 pm H.4.1 Factors Affecting Reserve Balances</p>"
                "<p>Thursday May 21, 2020 Updated 3:30 pm H.4.1 Factors Affecting Reserve Balances</p>"
                "<p>Releases 1 - 3 of 3</p></body></html>"
            ).encode(),
        }
        official_index = b"<html><body><p>Last Update: November 27, 2026</p></body></html>"

        def make_html(release_label, week_ended, for_release=None, revision_note=None):
            html = FIXTURE_HTML.replace(
                b"Thursday, January 6, 2022",
                release_label.encode(),
            ).replace(b"Jan 5, 2022", week_ended.encode())
            if for_release:
                extra = f"<p>For Release at 4:30 P.M. Eastern time {for_release}</p>"
                if revision_note:
                    extra += f"<p>Note: The cover note was revised on {revision_note}, to provide clarification.</p>"
                html = html.replace(
                    b"<h2>1. Factors Affecting Reserve Balances",
                    extra.encode() + b"<h2>1. Factors Affecting Reserve Balances",
                )
            return html

        pages = {
            "20191121": (
                make_html("Thursday, November 21, 2019", "Nov 20, 2019"),
                b"%PDF-20191121",
                "Nov 20, 2019",
            ),
            "20191128": (
                make_html("Friday, November 29, 2019", "Nov 27, 2019"),
                b"%PDF-20191128",
                "Nov 27, 2019",
            ),
            "20191205": (
                make_html("Thursday, December 5, 2019", "Dec 4, 2019"),
                b"%PDF-20191205",
                "Dec 4, 2019",
            ),
            "20200507": (
                make_html("Thursday, May 7, 2020", "May 6, 2020"),
                b"%PDF-20200507",
                "May 6, 2020",
            ),
            "20200514": (
                make_html(
                    "Friday, May 15, 2020",
                    "May 13, 2020",
                    for_release="May 14, 2020",
                    revision_note="May 15, 2020",
                ),
                b"%PDF-20200514",
                "May 13, 2020",
            ),
            "20200521": (
                make_html("Thursday, May 21, 2020", "May 20, 2020"),
                b"%PDF-20200521",
                "May 20, 2020",
            ),
        }

        def fake_fetch(url, timeout):
            if url == index_url:
                return FetchResult(official_index, 200, {"content-type": "text/html"}, url)
            if url.startswith(alfred_base):
                year = parse_qs(urlparse(url).query).get("y", [None])[0]
                self.assertIn(year, alfred_payloads)
                return FetchResult(alfred_payloads[year], 200, {"content-type": "text/html"}, url)
            match = re.search(r"/h41/(\d{8})/", url)
            if not match:
                self.fail(f"unexpected H.4.1 URL: {url}")
            slug = match.group(1)
            if slug == "20191129":
                raise HTTPError(url, 404, "Not Found", None, None)
            if slug not in pages:
                self.fail(f"unexpected archive URL date: {slug}")
            html, pdf, _ = pages[slug]
            if url.endswith("/h41.pdf"):
                return FetchResult(pdf, 200, {"content-type": "application/pdf"}, url)
            return FetchResult(html, 200, {"content-type": "text/html"}, url)

        def fake_pdf_text(payload):
            for _, pdf, week_ended in pages.values():
                if payload == pdf:
                    return FIXTURE_PDF_TEXT.replace("Jan 5, 2022", week_ended)
            self.fail(f"unexpected PDF payload: {payload!r}")

        with tempfile.TemporaryDirectory() as directory:
            result = run_full_history_preflight(
                output_path=Path(directory) / "anomalous-pdf-crosschecks.json",
                run_id="54327",
                source_sha="d" * 40,
                source_comment_id="123456792",
                source_control_pr="15",
                source_actor="takenthatusernameis-collab",
                github_sha="d" * 40,
                start_date="2019-11-21",
                fetcher=fake_fetch,
                pdf_text_extractor=fake_pdf_text,
                now=datetime(2020, 5, 21, 18, 0, tzinfo=timezone.utc),
            )

        self.assertEqual(result["execution_status"], "COMPLETED")
        self.assertEqual(result["source_acceptance"], "NOT_ACCEPTED")
        self.assertEqual(result["release_summary"]["requested_releases"], 6)
        self.assertEqual(result["release_summary"]["parsed_releases"], 6)
        self.assertEqual(result["release_summary"]["pdf_crosscheck_count"], 6)
        self.assertEqual(result["release_summary"]["calendar_archive_url_offset_count"], 1)
        self.assertEqual(result["release_summary"]["calendar_shifted_release_count"], 0)
        pdf_by_date = {item["release_date"]: item for item in result["pdf_crosschecks"]}
        self.assertEqual(
            pdf_by_date["2019-11-29"]["archive_pdf_url"],
            "https://www.federalreserve.gov/releases/h41/20191128/h41.pdf",
        )
        self.assertEqual(
            pdf_by_date["2020-05-14"]["archive_pdf_url"],
            "https://www.federalreserve.gov/releases/h41/20200514/h41.pdf",
        )
        self.assertEqual(pdf_by_date["2020-05-14"]["pdf_crosscheck"]["matched_fields"], 6)
        self.assertTrue(
            next(item for item in result["release_pages"] if item["release_date"] == "2020-05-14")[
                "header_date_differs_from_for_release_at"
            ]
        )


    def test_alfred_calendar_event_reconciles_forward_to_official_release_page_after_404(self):
        calendar_date = "2025-12-26"
        official_date = "2025-12-29"
        index_url = "https://www.federalreserve.gov/releases/h41/default.htm"
        alfred_base = "https://alfred.stlouisfed.org/releases/calendar"

        alfred_payload = (
            "<html><body><p>Sort By: Date | Name</p>"
            "<p>Friday December 26, 2025 Updated 3:30 pm "
            "H.4.1 Factors Affecting Reserve Balances</p>"
            "<p>Releases 1 - 1 of 1</p></body></html>"
        ).encode()
        official_index = b"<html><body><p>Last Update: November 27, 2026</p></body></html>"

        def fake_fetch(url, timeout):
            if url == index_url:
                return FetchResult(official_index, 200, {"content-type": "text/html"}, url)
            if url.startswith(alfred_base):
                return FetchResult(alfred_payload, 200, {"content-type": "text/html"}, url)
            match = re.search(r"/h41/(\d{8})/", url)
            if not match:
                self.fail(f"unexpected H.4.1 URL: {url}")
            slug = match.group(1)
            if slug in {"20251226", "20251225"}:
                raise HTTPError(url, 404, "Not Found", None, None)
            self.assertEqual(slug, "20251229")
            if url.endswith("/h41.pdf"):
                return FetchResult(
                    b"%PDF-20251229",
                    200,
                    {"content-type": "application/pdf"},
                    url,
                )
            html = FIXTURE_HTML.replace(
                b"Thursday, January 6, 2022",
                b"Monday, December 29, 2025",
            ).replace(
                b"Jan 5, 2022",
                b"Dec 24, 2025",
            )
            return FetchResult(html, 200, {"content-type": "text/html"}, url)

        def fake_pdf_text(payload):
            self.assertEqual(payload, b"%PDF-20251229")
            return FIXTURE_PDF_TEXT.replace(
                "Jan 5, 2022",
                "Dec 24, 2025",
            )

        with tempfile.TemporaryDirectory() as directory:
            result = run_full_history_preflight(
                output_path=Path(directory) / "holiday-reconciliation.json",
                run_id="54325",
                source_sha="b" * 40,
                source_comment_id="123456790",
                source_control_pr="15",
                source_actor="takenthatusernameis-collab",
                github_sha="b" * 40,
                start_date=calendar_date,
                fetcher=fake_fetch,
                pdf_text_extractor=fake_pdf_text,
                now=datetime(2025, 12, 26, 18, 0, tzinfo=timezone.utc),
            )

        self.assertEqual(result["execution_status"], "COMPLETED")
        self.assertEqual(result["source_acceptance"], "NOT_ACCEPTED")
        self.assertEqual(result["release_pages"][0]["release_date"], official_date)
        self.assertEqual(result["release_pages"][0]["calendar_event_date"], calendar_date)
        self.assertEqual(result["release_pages"][0]["calendar_to_release_shift_days"], 3)
        self.assertEqual(result["release_pages"][0]["archive_url_date"], "2025-12-29")
        self.assertEqual(result["release_pages"][0]["archive_url_date_offset_days"], 3)
        self.assertEqual(result["release_pages"][0]["archive_url_to_release_date_offset_days"], 0)
        self.assertEqual(
            result["release_pages"][0]["calendar_resolution_method"],
            "FORWARD_OFFICIAL_PAGE_AFTER_CALENDAR_DATE_404",
        )
        self.assertEqual(result["release_summary"]["calendar_mapping_count"], 1)
        self.assertEqual(result["release_summary"]["calendar_shifted_release_count"], 1)
        self.assertEqual(result["release_summary"]["max_calendar_to_release_shift_days"], 3)
        self.assertEqual(result["release_summary"]["calendar_archive_url_offset_count"], 1)
        self.assertEqual(result["release_summary"]["max_abs_calendar_to_archive_url_offset_days"], 3)
        self.assertEqual(
            result["release_summary"]["calendar_date_mappings"][0]["official_release_date"],
            official_date,
        )
        self.assertEqual(
            result["release_summary"]["calendar_date_mappings"][0]["archive_url_date"],
            "2025-12-29",
        )
        self.assertEqual(
            result["pdf_crosschecks"][0]["archive_url_date"],
            "2025-12-29",
        )

    def test_release_index_parser_is_defined_once_after_fallback_repair(self):
        source = Path(__file__).with_name("h41_reserve_source_preflight.py").read_text(encoding="utf-8")
        self.assertEqual(source.count("class ReleaseIndexLinkParser"), 1)
        self.assertEqual(source.count("def parse_release_index("), 1)



if __name__ == "__main__":
    unittest.main()
