import unittest
from datetime import date

from research.dol_state_iur_source_preflight import (
    BROWSER_USER_AGENT,
    NEWSROOM_REFERRER,
    SAMPLES,
    STATE_NAMES,
    USER_AGENT,
    build_pdf_request,
    execution_exit_code,
    inspect_release_pages,
    inspect_archive_application_html,
    extract_archive_year_tokens,
    release_date_from_pdf_url,
    parse_year_selector_options,
    build_archive_inventory_summary,
    extract_release_metadata_from_first_page,
)


def valid_pages(sample):
    release = date.fromisoformat(sample["release_date"])
    initial_week = date.fromisoformat(sample["initial_claims_week_ending"])
    iur_week = date.fromisoformat(sample["state_iur_week_ending"])
    first = (
        "TRANSMISSION OF MATERIALS IN THIS RELEASE IS EMBARGOED UNTIL "
        f"8:30 A.M. (Eastern) {release.strftime('%A')}, "
        f"{release.strftime('%B')} {release.day}, {release.year}"
    )
    table = (
        f"INITIAL CLAIMS FILED DURING WEEK ENDED {initial_week.strftime('%B')} {initial_week.day} "
        f"INSURED UNEMPLOYMENT FOR WEEK ENDED {iur_week.strftime('%B')} {iur_week.day} "
        "STATE NAME STATE (%) " + " ".join(STATE_NAMES) +
        " Rate is not seasonally adjusted."
    )
    technical = (
        "The following week initial claims and continued claims are revised based on a second "
        "reporting by states that reflect the claimants by state of residence. "
        "These data come from the ETA 539 Weekly Claims and Extended Benefits Trigger Data Report. "
        "Figures appearing in columns showing over-the-week changes reflect all revisions."
    )
    return [first, "unrelated page", "another page", "another page", "another page", "another page", table, "another page", technical]


class DOLStateIURSourcePreflightTests(unittest.TestCase):
    def test_default_pdf_request_keeps_qfr_user_agent(self):
        request = build_pdf_request("https://oui.doleta.gov/press/2026/112526.pdf")
        self.assertEqual(request.get_header("User-agent"), USER_AGENT)
        self.assertEqual(request.get_header("Accept"), "application/pdf")
        self.assertIsNone(request.get_header("Referer"))

    def test_dol_fallback_request_uses_browser_user_agent_and_newsroom_referer(self):
        request = build_pdf_request(
            "https://www.dol.gov/sites/dolgov/files/OPA/newsreleases/ui-claims/20191832.pdf",
            user_agent=BROWSER_USER_AGENT,
            referer=NEWSROOM_REFERRER,
        )
        self.assertEqual(request.get_header("User-agent"), BROWSER_USER_AGENT)
        self.assertEqual(request.get_header("Referer"), NEWSROOM_REFERRER)
        self.assertEqual(request.get_header("Accept"), "application/pdf")

    def test_four_cross_era_samples_are_fixed_and_distinct(self):
        self.assertEqual(len(SAMPLES), 4)
        self.assertEqual(
            [sample["release_date"] for sample in SAMPLES],
            ["2015-07-02", "2020-01-02", "2025-01-02", "2026-11-25"],
        )
        self.assertEqual(len({sample["url"] for sample in SAMPLES}), 4)

    def test_state_universe_contains_50_states_dc_and_two_territories(self):
        self.assertEqual(len(STATE_NAMES), 53)
        self.assertIn("District of Columbia", STATE_NAMES)
        self.assertIn("Puerto Rico", STATE_NAMES)
        self.assertIn("Virgin Islands", STATE_NAMES)

    def test_valid_release_extracts_eta539_iur_semantics_and_timing(self):
        sample = SAMPLES[0]
        result = inspect_release_pages(valid_pages(sample), sample)
        self.assertTrue(result["release_date_verified"])
        self.assertTrue(result["release_time_verified"])
        self.assertTrue(result["eta539_state_of_residence_semantics_verified"])
        self.assertTrue(result["initial_claims_week_ending_verified"])
        self.assertTrue(result["state_iur_week_ending_verified"])
        self.assertEqual(result["initial_claims_observation_age_days_at_release"], 12)
        self.assertEqual(result["state_iur_observation_age_days_at_release"], 19)
        self.assertEqual(result["state_jurisdictions_found"], 53)
        self.assertTrue(result["sample_schema_complete"])

    def test_holiday_shifted_wednesday_release_is_valid(self):
        sample = SAMPLES[3]
        result = inspect_release_pages(valid_pages(sample), sample)
        self.assertEqual(result["release_weekday"], "Wednesday")
        self.assertTrue(result["release_time_verified"])
        self.assertEqual(result["initial_claims_observation_age_days_at_release"], 11)
        self.assertEqual(result["state_iur_observation_age_days_at_release"], 18)

    def test_wrong_release_date_is_a_parse_error(self):
        sample = SAMPLES[0]
        pages = valid_pages(sample)
        pages[0] = pages[0].replace("July 2, 2015", "July 9, 2015")
        with self.assertRaisesRegex(ValueError, "Release date/day"):
            inspect_release_pages(pages, sample)

    def test_wrong_state_iur_week_is_a_parse_error(self):
        sample = SAMPLES[0]
        pages = valid_pages(sample)
        pages[6] = pages[6].replace("June 13", "June 20")
        with self.assertRaisesRegex(ValueError, "insured-unemployment week-ending"):
            inspect_release_pages(pages, sample)

    def test_missing_jurisdiction_is_reported_as_incomplete_sample(self):
        sample = SAMPLES[0]
        pages = valid_pages(sample)
        pages[6] = pages[6].replace("Wyoming", "")
        result = inspect_release_pages(pages, sample)
        self.assertIn("Wyoming", result["state_jurisdictions_missing"])
        self.assertFalse(result["sample_schema_complete"])

    def test_eta538_only_page_cannot_substitute_for_eta539(self):
        sample = SAMPLES[0]
        pages = valid_pages(sample)
        pages[6] = pages[6].replace("STATE (%)", "ADVANCE CLAIMS")
        with self.assertRaisesRegex(ValueError, "ETA-539 state-IUR table"):
            inspect_release_pages(pages, sample)

    def test_completed_nonacceptance_is_not_an_execution_error(self):
        self.assertEqual(
            execution_exit_code({"execution_status": "COMPLETED", "source_acceptance": "NOT_ACCEPTED"}),
            0,
        )
        self.assertEqual(
            execution_exit_code({"execution_status": "ERROR", "source_acceptance": "NOT_ACCEPTED"}),
            1,
        )

    def test_archive_application_parser_captures_report_and_year_selectors(self):
        html = """
        <html><body>
          <form action="/unemploy/archive.asp" method="post" id="archive">
            <input type="hidden" name="mode" value="weekly">
            <select name="report" id="report">
              <option value="NR">News Release</option>
              <option value="TR">Trigger Notice</option>
            </select>
            <select name="year" id="year">
              <option value="2015">2015</option>
              <option value="2026" selected>2026</option>
            </select>
            <input type="submit" name="submit" value="Submit">
          </form>
          <a href="/press/2015/070215.pdf">Weekly  Claims PDF</a>
          <script src="/scripts/archive.js"></script>
        </body></html>
        """
        result = inspect_archive_application_html(html)
        self.assertEqual(result["form_count"], 1)
        self.assertEqual(result["forms"][0]["attributes"]["method"], "post")
        selects = result["forms"][0]["selects"]
        self.assertEqual([item["attributes"]["name"] for item in selects], ["report", "year"])
        self.assertEqual(selects[0]["options"][0]["value"], "NR")
        self.assertEqual(selects[0]["options"][0]["label"], "News Release")
        self.assertEqual(selects[1]["options"][1]["value"], "2026")
        self.assertTrue(selects[1]["options"][1]["selected"])
        self.assertEqual(result["script_sources"], ["/scripts/archive.js"])
        self.assertEqual(result["pdf_links"][0]["text"], "Weekly Claims PDF")

    def test_year_selector_options_are_parsed_from_dynamic_fragment(self):
        html = """
        <option value="">Select</option>
        <option value="2026">2026</option>
        <option value="2025" selected>2025</option>
        """
        options = parse_year_selector_options(html)
        self.assertEqual([item["value"] for item in options], ["", "2026", "2025"])
        self.assertTrue(options[2]["selected"])

    def test_archive_inventory_summary_counts_missing_weeks_not_missing_pdfs(self):
        listings = [{
            "requested_year": 2015,
            "pdf_links": [
                {"url": "https://oui.doleta.gov/press/2015/070215.pdf", "release_date_from_url": "2015-07-02"},
                {"url": "https://oui.doleta.gov/press/2015/070915.pdf", "release_date_from_url": "2015-07-09"},
                {"url": "https://oui.doleta.gov/press/2015/072315.pdf", "release_date_from_url": "2015-07-23"},
            ],
        }]
        summary = build_archive_inventory_summary(
            listings, "2015-07-02", "2015-07-23"
        )
        self.assertEqual(summary["unique_release_dates_in_scope"], 3)
        self.assertEqual(summary["missing_week_count"], 1)
        self.assertEqual(summary["missing_week_starts"], ["2015-07-13"])
        self.assertEqual(summary["duplicate_url_count"], 0)

    def test_archive_year_tokens_are_sorted_and_deduplicated(self):
        self.assertEqual(
            extract_archive_year_tokens("var first = 2015; var last = 2026; var again = 2015;"),
            [2015, 2026],
        )

    def test_first_page_release_metadata_corrects_a_misnamed_archive_path(self):
        text = (
            "TRANSMISSION OF MATERIALS IN THIS RELEASE IS EMBARGOED UNTIL "
            "8:30 A.M. (Eastern) Thursday, January 3, 2019"
        )
        result = extract_release_metadata_from_first_page(text)
        self.assertEqual(result["release_date"], "2019-01-03")
        self.assertEqual(result["release_weekday"], "Thursday")
        self.assertTrue(result["release_time_verified"])
        self.assertTrue(result["weekday_matches_date"])

    def test_first_page_release_metadata_rejects_missing_timestamp(self):
        result = extract_release_metadata_from_first_page("Thursday, January 3, 2019")
        self.assertEqual(result["release_date"], "2019-01-03")
        self.assertFalse(result["release_time_verified"])

    def test_release_date_is_parsed_only_from_consistent_pdf_paths(self):
        self.assertEqual(
            release_date_from_pdf_url("https://oui.doleta.gov/press/2026/112526.pdf"),
            "2026-11-25",
        )
        self.assertIsNone(
            release_date_from_pdf_url("https://oui.doleta.gov/press/2025/010226.pdf")
        )
        self.assertIsNone(
            release_date_from_pdf_url("https://oui.doleta.gov/press/2026/not-a-date.pdf")
        )

    def test_archive_application_parser_handles_pages_without_forms(self):
        result = inspect_archive_application_html("<html><body>Archive unavailable</body></html>")
        self.assertEqual(result["form_count"], 0)
        self.assertEqual(result["forms"], [])
        self.assertFalse(result["visible_markers"]["choose_weekly_report"])

    def test_control_bridge_and_workflow_have_fixed_provenance(self):
        from pathlib import Path
        bridge = Path(".github/workflows/chatgpt-control-pr-dispatch.yml").read_text(encoding="utf-8")
        workflow = Path(".github/workflows/dol-state-iur-source-preflight.yml").read_text(encoding="utf-8")
        self.assertIn("/qfr-preflight-dol-state-iur-source", bridge)
        self.assertIn('workflow_id="dol-state-iur-source-preflight.yml"', bridge)
        self.assertIn('test "$SOURCE_CONTROL_PR" = "15"', workflow)
        self.assertIn('test "$SOURCE_ACTOR" = "takenthatusernameis-collab"', workflow)
        self.assertIn('test "$SOURCE_SHA" = "$GITHUB_SHA"', workflow)
        self.assertIn("source_acceptance", workflow)
        self.assertNotIn(r"\${{", workflow)
        self.assertIn("${{ inputs.source_comment_id }}", workflow)
        self.assertIn("${{ inputs.source_sha }}", workflow)
        self.assertIn("${{ github.run_id }}", workflow)
        self.assertNotIn(r"\${{", workflow)
        self.assertIn("${{ inputs.source_comment_id }}", workflow)
        self.assertIn("${{ inputs.source_sha }}", workflow)
        self.assertIn("${{ github.run_id }}", workflow)


if __name__ == "__main__":
    unittest.main()
