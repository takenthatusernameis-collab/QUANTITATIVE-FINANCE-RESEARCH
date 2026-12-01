import subprocess
import sys
import unittest
from datetime import date

from research.dol_state_iur_source_preflight import STATE_NAMES
from research.dol_state_iur_full_history import (
    build_release_candidates,
    classify_release_gaps,
    extract_week_ending,
    extract_week_ending_with_layout_fallback,
    infer_week_ending,
    parse_numeric_token,
    parse_state_iur_rows,
    parse_state_iur_rows_with_layout_fallback,
    summarize_archive_year_coverage,
    has_full_scope_boundaries,
)


def synthetic_table(missing_state=None, missing_rate_state=None, short_row_state=None):
    rows = []
    for index, state in enumerate(STATE_NAMES):
        if state == missing_state:
            continue
        values = [
            "100", "1", "-2", "3", "4", "5000",
            "—" if state == missing_rate_state else f"{1.0 + index / 10:.1f}",
            "0", "0", "0", "0", "5100",
        ]
        if state == short_row_state:
            values = values[:-1]
        marker = "*" if state == "Alabama" else ""
        rows.append(f"{state}{marker} " + " ".join(values))
    return "STATE (%) 2 CHANGE FROM LAST WEEK YEAR AGO " + " ".join(rows) + " US Total 1 2 3"


class DOLStateIURFullHistoryTests(unittest.TestCase):
    def test_direct_script_entrypoint_resolves_repository_module_import(self):
        completed = subprocess.run(
            [sys.executable, "research/dol_state_iur_full_history.py", "--help"],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(completed.returncode, 0, completed.stderr)
        self.assertIn("--source-sha", completed.stdout)

    def test_extracts_all_53_current_state_rates_and_estimate_markers(self):
        result = parse_state_iur_rows(synthetic_table())
        self.assertEqual(result["state_jurisdictions_found"], 53)
        self.assertEqual(result["missing_states"], [])
        self.assertEqual(result["missing_rate_states"], [])
        self.assertEqual(result["estimated_row_count"], 1)
        self.assertIn("District of Columbia", result["state_iur_values"])
        self.assertEqual(result["row_width_counts"], {"12": 53})
        self.assertTrue(result["row_schema_complete"])

    def test_missing_state_is_explicit_not_filled(self):
        result = parse_state_iur_rows(synthetic_table(missing_state="Wyoming"))
        self.assertEqual(result["missing_states"], ["Wyoming"])
        self.assertFalse(result["row_schema_complete"])

    def test_lowercase_na_is_a_missing_token_not_a_numeric_error(self):
        self.assertIsNone(parse_numeric_token("na"))
        self.assertIsNone(parse_numeric_token("Na"))
        self.assertIsNone(parse_numeric_token("N/A"))

    def test_non_target_short_row_keeps_valid_state_iur_rate(self):
        result = parse_state_iur_rows(synthetic_table(short_row_state="Wyoming"))
        self.assertTrue(result["row_schema_complete"])
        self.assertEqual(result["short_non_target_rows"], ["Wyoming"])
        self.assertIsNotNone(result["state_iur_values"]["Wyoming"])

    def test_week_ending_header_retries_layout_extraction(self):
        layout_text = (
            "INITIAL CLAIMS FILED DURING WEEK ENDED July 11 "
            "INSURED UNEMPLOYMENT FOR WEEK ENDED July 4 STATE (%)"
        )
        result, mode = extract_week_ending_with_layout_fallback(
            "STATE (%) header without an insured unemployment date",
            lambda: layout_text,
            r"insured unemployment for week ended",
            date(2020, 7, 16),
        )
        self.assertEqual(result, date(2020, 7, 4))
        self.assertEqual(mode, "pypdf_layout")

    def test_state_rows_retry_layout_extraction_when_default_loses_alignment(self):
        empty_rows = "STATE (%) " + " ".join(STATE_NAMES)
        result, mode = parse_state_iur_rows_with_layout_fallback(
            empty_rows,
            lambda: synthetic_table(),
        )
        self.assertTrue(result["row_schema_complete"])
        self.assertEqual(mode, "pypdf_layout")

    def test_missing_iur_rate_is_explicit_not_zero(self):
        result = parse_state_iur_rows(synthetic_table(missing_rate_state="Alaska"))
        self.assertEqual(result["missing_rate_states"], ["Alaska"])
        self.assertIsNone(result["state_iur_values"]["Alaska"])
        self.assertFalse(result["row_schema_complete"])

    def test_year_is_inferred_backwards_across_january_release(self):
        self.assertEqual(
            infer_week_ending("December 14", date(2020, 1, 2)),
            date(2019, 12, 14),
        )

    def test_week_ending_headers_are_extracted_from_eta539_page(self):
        table = (
            "INITIAL CLAIMS FILED DURING WEEK ENDED October 5 "
            "INSURED UNEMPLOYMENT FOR WEEK ENDED September 28 STATE (%)"
        )
        self.assertEqual(
            extract_week_ending(
                table,
                r"initial claims filed during week ended",
                date(2019, 10, 17),
            ),
            date(2019, 10, 5),
        )
        self.assertEqual(
            extract_week_ending(
                table,
                r"insured unemployment for week ended",
                date(2019, 10, 17),
            ),
            date(2019, 9, 28),
        )

    def test_official_newsroom_fallback_fills_archive_omission_without_duplicate(self):
        archive = {
            "year_listing_inventory": [
                {
                    "pdf_links": [
                        {
                            "url": "https://oui.doleta.gov/press/2019/101019.pdf",
                            "release_date_from_url": "2019-10-10",
                        },
                        {
                            "url": "https://oui.doleta.gov/press/2019/102419.pdf",
                            "release_date_from_url": "2019-10-24",
                        },
                    ]
                }
            ]
        }
        result = build_release_candidates(archive)
        dates = [item["release_date"] for item in result["candidates"]]
        self.assertIn("2019-10-17", dates)
        self.assertEqual(len(result["fallbacks_added"]), 1)
        fallback = next(item for item in result["candidates"] if item["release_date"] == "2019-10-17")
        self.assertEqual(
            fallback["url"],
            "https://www.dol.gov/sites/dolgov/files/OPA/newsreleases/ui-claims/20191832.pdf",
        )
        self.assertEqual(fallback["source_kind"], "official_dol_newsroom_fallback")
        self.assertEqual(result["duplicate_release_dates"], {})

    def test_archive_year_coverage_requires_every_year_in_frozen_scope(self):
        archive = {
            "year_listing_inventory": [
                {"requested_year": year, "http_status": 200, "pdf_links": []}
                for year in range(2015, 2027)
            ]
        }
        result = summarize_archive_year_coverage(archive)
        self.assertEqual(result["missing_years"], [])
        self.assertEqual(result["errors"], [])

    def test_archive_year_selector_omission_is_not_treated_as_success(self):
        inventory = [
            {"requested_year": year, "http_status": 200, "pdf_links": []}
            for year in range(2015, 2027)
        ]
        inventory[0] = {"requested_year": 2015, "probe_status": "YEAR_NOT_IN_SELECTOR"}
        result = summarize_archive_year_coverage({"year_listing_inventory": inventory})
        self.assertEqual(result["missing_years"], [2015])

    def test_archive_year_listing_error_is_explicit(self):
        inventory = [
            {"requested_year": year, "http_status": 200, "pdf_links": []}
            for year in range(2015, 2027)
        ]
        inventory[3] = {
            "requested_year": 2018,
            "probe_status": "ERROR",
            "error": "HTTP timeout",
        }
        result = summarize_archive_year_coverage({"year_listing_inventory": inventory})
        self.assertIn(2018, result["missing_years"])
        self.assertEqual(result["errors"], [
            {"requested_year": 2018, "error": "HTTP timeout"}
        ])

    def test_full_scope_requires_both_frozen_release_date_endpoints(self):
        self.assertTrue(has_full_scope_boundaries(["2015-07-02", "2026-11-25"]))
        self.assertFalse(has_full_scope_boundaries(["2015-07-09", "2026-11-25"]))
        self.assertFalse(has_full_scope_boundaries(["2015-07-02", "2026-11-20"]))
        self.assertFalse(has_full_scope_boundaries([]))

    def test_shutdown_weeks_are_documented_separately_from_missing_documents(self):
        result = classify_release_gaps([
            "2025-09-25",
            "2025-11-20",
            "2025-11-26",
        ])
        self.assertEqual(result["missing_week_count"], 7)
        self.assertEqual(len(result["documented_shutdown_nonpublication_week_starts"]), 7)
        self.assertEqual(result["unexplained_missing_week_starts"], [])


if __name__ == "__main__":
    unittest.main()
