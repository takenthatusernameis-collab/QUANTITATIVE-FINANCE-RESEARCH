import json
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

from research.h41_reserve_source_preflight import (
    FetchResult,
    parse_release_page,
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


if __name__ == "__main__":
    unittest.main()
