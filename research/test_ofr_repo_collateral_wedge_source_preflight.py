import unittest
from datetime import date, datetime, timedelta, timezone
from urllib.parse import parse_qs, urlparse

from research.ofr_repo_collateral_wedge_source_preflight import (
    align_two_business_day_lag,
    execution_exit_code,
    metadata_summary,
    paired_repo_coverage,
    parse_ofr_pairs,
    parse_sofr_rows,
    run_preflight,
)


def business_dates(start: date, end: date):
    result = []
    day = start
    while day <= end:
        if day.weekday() < 5:
            result.append(day)
        day += timedelta(days=1)
    return result


def make_fixture_fetcher():
    dates = business_dates(date(2018, 4, 2), date(2026, 11, 27))
    agency = [[day.isoformat(), 4.10] for day in dates]
    treasury = [[day.isoformat(), 4.00] for day in dates]
    sofr_rows = [{
        "effectiveDate": day.isoformat(),
        "type": "SOFR",
        "percentPercentile1": 3.90,
        "percentPercentile99": 4.10,
        "percentRate": 4.00,
        "volumeInBillions": 3000,
        "revisionIndicator": "",
    } for day in dates]

    def response(payload, url):
        import json
        return {
            "status": 200,
            "body": json.dumps(payload).encode("utf-8"),
            "url": url,
            "headers": {"Content-Type": "application/json"},
        }

    def fake_fetcher(url):
        parsed = urlparse(url)
        query = parse_qs(parsed.query)
        if parsed.path.endswith("/metadata/query"):
            mnemonic = query["mnemonic"][0]
            is_agency = "_AG-" in mnemonic
            payload = {
                "mnemonic": mnemonic,
                "description": {
                    "name": (
                        "Tri-Party Average Rate, excluding Federal Reserve transactions: "
                        + ("Federal Agency and GSE Securities" if is_agency else "U.S. Treasury Securities")
                        + " (Preliminary)"
                    ),
                    "vintage": "Preliminary",
                    "vintage_approach": "Preliminary",
                    "description": "Volume-weighted mean interest rate of tri-party repo transactions",
                    "notes": "Missing values may reflect no trading or disclosure edits.",
                },
                "schedule": {
                    "release_frequency": "Daily",
                    "observation_frequency": "Daily",
                    "start_date": "2014-08-22",
                    "last_update": "2026-11-28 15:00:00 UTC",
                },
            }
            return response(payload, url)
        if parsed.path.endswith("/series/timeseries"):
            mnemonic = query["mnemonic"][0]
            if query.get("label") == ["disclosure_edits"]:
                return response([], url)
            return response(agency if "_AG-" in mnemonic else treasury, url)
        if parsed.path.endswith("/api/rates/secured/sofr/search.json"):
            return response({"refRates": sofr_rows}, url)
        raise AssertionError(f"unexpected URL {url}")

    return fake_fetcher, dates


class OFRRepoCollateralWedgePreflightTests(unittest.TestCase):
    def test_ofr_parser_preserves_nulls_and_counts_missingness(self):
        values, stats = parse_ofr_pairs([
            ["2026-11-25", 4.1],
            ["2026-11-26", None],
        ])
        self.assertIsNone(values[date(2026, 11, 26)])
        self.assertEqual(stats["rows"], 2)
        self.assertEqual(stats["null_rows"], 1)
        self.assertEqual(stats["missing_fraction"], 0.5)

    def test_ofr_parser_rejects_duplicate_dates(self):
        with self.assertRaisesRegex(ValueError, "duplicate OFR observation"):
            parse_ofr_pairs([["2026-11-25", 4.1], ["2026-11-25", 4.2]])

    def test_sofr_parser_does_not_require_nonessential_volume_field(self):
        rows, stats = parse_sofr_rows({"refRates": [{
            "effectiveDate": "2026-11-27",
            "type": "SOFR",
            "percentPercentile1": 3.8,
            "percentPercentile99": 4.1,
            "percentRate": 3.9,
            "revisionIndicator": "",
        }]})
        self.assertAlmostEqual(rows[date(2026, 11, 27)]["tail_dispersion"], 0.3)
        self.assertIsNone(rows[date(2026, 11, 27)]["volume_in_billions"])

    def test_sofr_parser_reports_live_schema_keys_for_invalid_numeric_values(self):
        with self.assertRaisesRegex(ValueError, "invalid NY Fed SOFR row.*keys"):
            parse_sofr_rows({"refRates": [{
                "effectiveDate": "2026-11-27",
                "type": "SOFR",
                "percentPercentile1": "not-a-number",
                "percentPercentile99": 4.1,
                "percentRate": 3.9,
            }]})

    def test_sofr_parser_preserves_na_percentiles_as_missing_without_dropping_business_date(self):
        rows, stats = parse_sofr_rows({"refRates": [{
            "effectiveDate": "2021-08-05",
            "type": "SOFR",
            "percentPercentile1": "NA",
            "percentPercentile99": "NA",
            "percentRate": 0.05,
            "revisionIndicator": "",
        }]})
        self.assertIn(date(2021, 8, 5), rows)
        self.assertIsNone(rows[date(2021, 8, 5)]["tail_dispersion"])
        self.assertEqual(stats["rows"], 1)
        self.assertEqual(stats["percentile_missing_rows"], 1)

    def test_alignment_skips_missing_future_percentile_window_without_shifting_calendar(self):
        calendar = business_dates(date(2026, 11, 2), date(2026, 11, 27))
        agency = {day: 4.1 for day in calendar}
        treasury = {day: 4.0 for day in calendar}
        sofr = {day: {"tail_dispersion": 0.2} for day in calendar}
        sofr[calendar[8]]["tail_dispersion"] = None
        result = align_two_business_day_lag(agency, treasury, sofr)
        self.assertLess(result["complete_forecast_windows"], len(calendar) - 7)
        self.assertTrue(result["target_starts_after_signal_availability"])

    def test_sofr_parser_builds_percentile_dispersion_and_keeps_revision_flag(self):
        rows, stats = parse_sofr_rows({"refRates": [{
            "effectiveDate": "2026-11-27",
            "type": "SOFR",
            "percentPercentile1": 3.8,
            "percentPercentile99": 4.1,
            "percentRate": 3.9,
            "volumeInBillions": 3000,
            "revisionIndicator": "revised",
        }]})
        self.assertAlmostEqual(rows[date(2026, 11, 27)]["tail_dispersion"], 0.3)
        self.assertEqual(stats["revision_flagged_rows"], 1)

    def test_metadata_requires_expected_preliminary_series_semantics(self):
        metadata = {
            "mnemonic": "REPO-TRIV1_AR_AG-P",
            "description": {
                "name": "Tri-Party Average Rate: Federal Agency and GSE Securities (Preliminary)",
                "vintage": "Preliminary",
                "vintage_approach": "Preliminary",
            },
            "schedule": {"release_frequency": "Daily"},
        }
        summary = metadata_summary(
            metadata,
            "REPO-TRIV1_AR_AG-P",
            ("tri-party", "agency", "preliminary"),
        )
        self.assertEqual(summary["vintage"], "Preliminary")
        self.assertEqual(summary["schedule"]["release_frequency"], "Daily")

    def test_paired_repo_coverage_uses_union_denominator_for_missing_dates(self):
        agency = {
            date(2026, 11, 24): 4.1,
            date(2026, 11, 25): None,
            date(2026, 11, 26): 4.2,
        }
        treasury = {
            date(2026, 11, 24): 4.0,
            date(2026, 11, 26): 4.1,
            date(2026, 11, 27): 4.0,
        }
        result = paired_repo_coverage(agency, treasury)
        self.assertEqual(result["date_union_count"], 4)
        self.assertEqual(result["date_intersection_count"], 2)
        self.assertEqual(result["paired_nonnull_count"], 2)
        self.assertEqual(result["paired_nonnull_fraction"], 0.5)

    def test_alignment_uses_two_business_day_lag_and_only_future_targets(self):
        calendar = business_dates(date(2026, 11, 2), date(2026, 11, 27))
        agency = {day: 4.1 for day in calendar}
        treasury = {day: 4.0 for day in calendar}
        sofr = {day: {"tail_dispersion": 0.2} for day in calendar}
        result = align_two_business_day_lag(agency, treasury, sofr)
        self.assertGreater(result["complete_forecast_windows"], 0)
        self.assertTrue(result["target_starts_after_signal_availability"])
        self.assertEqual(result["repo_publication_lag_business_days"], 2)
        self.assertEqual(result["target_window_business_days"], 5)

    def test_complete_source_preflight_accepts_only_with_full_history_and_alignment(self):
        fake_fetcher, _ = make_fixture_fetcher()
        result = run_preflight(
            "a" * 40,
            "123",
            "456",
            "15",
            "takenthatusernameis-collab",
            fetcher=fake_fetcher,
            now=datetime(2026, 11, 29, 23, 55, tzinfo=timezone.utc),
        )
        self.assertEqual(result["execution_status"], "COMPLETED")
        self.assertEqual(result["source_acceptance"], "ACCEPTED")
        self.assertEqual(result["hypothesis_status"], "NOT_ADMITTED")
        self.assertEqual(result["backtest_status"], "NOT_RUN")
        self.assertTrue(result["coverage"]["aligned_forecast_windows"]["target_starts_after_signal_availability"])
        self.assertFalse(result["raw_data_persisted"])

    def test_completed_but_unaccepted_is_not_an_execution_error(self):
        self.assertEqual(execution_exit_code({
            "execution_status": "COMPLETED",
            "source_acceptance": "NOT_ACCEPTED",
        }), 0)
        self.assertEqual(execution_exit_code({
            "execution_status": "ERROR",
            "source_acceptance": "NOT_ACCEPTED",
        }), 1)

    def test_dispatch_bridge_and_workflow_are_fixed_and_least_privilege(self):
        from pathlib import Path
        bridge = Path(".github/workflows/chatgpt-control-pr-dispatch.yml").read_text(encoding="utf-8")
        workflow = Path(".github/workflows/ofr-repo-collateral-wedge-source-preflight.yml").read_text(encoding="utf-8")
        self.assertIn("/qfr-preflight-ofr-repo-collateral-wedge-source", bridge)
        self.assertIn('workflow_id="ofr-repo-collateral-wedge-source-preflight.yml"', bridge)
        self.assertIn('test "$SOURCE_SHA" = "$GITHUB_SHA"', workflow)
        self.assertIn("contents: read", workflow)
        self.assertIn("contents: write", workflow)
        self.assertIn("source_acceptance", workflow)
        self.assertNotIn("\\${{", workflow)
        self.assertIn("${{ inputs.source_comment_id }}", workflow)


if __name__ == "__main__":
    unittest.main()
