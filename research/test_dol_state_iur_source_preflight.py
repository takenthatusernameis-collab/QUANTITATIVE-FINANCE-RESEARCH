import unittest
from datetime import date

from research.dol_state_iur_source_preflight import (
    SAMPLES,
    STATE_NAMES,
    execution_exit_code,
    inspect_release_pages,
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


if __name__ == "__main__":
    unittest.main()
