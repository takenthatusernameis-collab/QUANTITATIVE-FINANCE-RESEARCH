import json
import math
import unittest
from datetime import date, timedelta

from research.nyfed_sofr_volume_basis_source_preflight import (
    build_url,
    calendar_review,
    construct_forecast_origins,
    parse_rate_rows,
    run_preflight,
)


def business_dates(start: date, count: int) -> list[date]:
    out = []
    current = start
    while len(out) < count:
        if current.weekday() < 5:
            out.append(current)
        current += timedelta(days=1)
    return out


def payloads(count: int = 2200):
    dates = business_dates(date(2018, 4, 2), count)
    sofr = []
    effr = []
    for i, day in enumerate(dates):
        sofr.append({
            "type": "SOFR",
            "effectiveDate": day.isoformat(),
            "percentRate": 4.0 + 0.05 * math.sin(i / 11),
            "volumeInBillions": 1000.0 + (i % 23) * 13.0 + 4.0 * math.sin(i / 7),
            "revisionIndicator": "false",
        })
        effr.append({
            "type": "EFFR",
            "effectiveDate": day.isoformat(),
            "percentRate": 4.05 + 0.04 * math.cos(i / 13),
            "revisionIndicator": "false",
        })
    return {"refRates": sofr}, {"refRates": effr}


class NYFedSOFRVolumeBasisTests(unittest.TestCase):
    def test_build_url_encodes_dates(self):
        url = build_url("https://example.test/search", "2018-04-02", "2026-12-01")
        self.assertIn("startDate=2018-04-02", url)
        self.assertIn("endDate=2026-12-01", url)

    def test_parse_sofr_volume_and_revision_flags(self):
        payload = {"refRates": [
            {"type": "SOFR", "effectiveDate": "2026-11-30", "percentRate": "3.95",
             "volumeInBillions": "3120", "revisionIndicator": "true"},
            {"type": "SOFR", "effectiveDate": "2026-12-01", "percentRate": "3.94",
             "volumeInBillions": "3110", "revisionIndicator": "false"},
        ]}
        rows, summary = parse_rate_rows(payload, "SOFR", need_volume=True)
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[date(2026, 11, 30)]["volume_in_billions"], 3120.0)
        self.assertEqual(summary["revision_flagged_rows"], 1)
        self.assertEqual(summary["volume_coverage"], 1.0)

    def test_missing_volume_is_reported_not_imputed(self):
        payload = {"refRates": [
            {"type": "SOFR", "effectiveDate": "2026-11-30", "percentRate": "3.95",
             "volumeInBillions": None},
        ]}
        rows, summary = parse_rate_rows(payload, "SOFR", need_volume=True)
        self.assertIsNone(rows[date(2026, 11, 30)]["volume_in_billions"])
        self.assertEqual(summary["volume_missing_rows"], 1)
        self.assertEqual(summary["volume_coverage"], 0.0)

    def test_duplicate_effective_date_rejected(self):
        row = {"type": "EFFR", "effectiveDate": "2026-11-30", "percentRate": "3.90"}
        with self.assertRaisesRegex(ValueError, "duplicate EFFR"):
            parse_rate_rows({"refRates": [row, row]}, "EFFR", need_volume=False)

    def test_invalid_nonfinite_rate_rejected(self):
        payload = {"refRates": [
            {"type": "EFFR", "effectiveDate": "2026-11-30", "percentRate": "NaN"},
        ]}
        with self.assertRaisesRegex(ValueError, "non-finite"):
            parse_rate_rows(payload, "EFFR", need_volume=False)

    def test_calendar_review_reports_effr_only_dates(self):
        dates = business_dates(date(2026, 1, 5), 10)
        effr_dates = dates
        sofr_dates = [day for day in dates if day != dates[4]]
        review = calendar_review(sofr_dates, effr_dates)
        self.assertEqual(review["effr_only_dates"], [dates[4].isoformat()])
        self.assertEqual(review["sofr_only_dates"], [])
        self.assertTrue(review["no_gap_over_four_calendar_days"])

    def test_calendar_review_detects_unexplained_long_gap(self):
        dates = business_dates(date(2026, 1, 5), 20)
        keep = [day for i, day in enumerate(dates) if not 5 <= i <= 10]
        review = calendar_review(keep, keep)
        self.assertFalse(review["no_gap_over_four_calendar_days"])
        self.assertGreater(review["sofr_max_gap_calendar_days"], 4)

    def test_constructs_at_least_300_nonoverlapping_origins(self):
        sofr_payload, effr_payload = payloads()
        sofr, _ = parse_rate_rows(sofr_payload, "SOFR", need_volume=True)
        effr, _ = parse_rate_rows(effr_payload, "EFFR", need_volume=False)
        origins, summary = construct_forecast_origins(sofr, effr)
        self.assertGreaterEqual(len(origins), 300)
        self.assertEqual(summary["nonoverlapping_origins"], len(origins))
        self.assertTrue(all(len(row["target_dates"]) == 6 for row in origins))

    def test_target_is_strictly_after_feature_availability(self):
        sofr_payload, effr_payload = payloads(600)
        sofr, _ = parse_rate_rows(sofr_payload, "SOFR", need_volume=True)
        effr, _ = parse_rate_rows(effr_payload, "EFFR", need_volume=False)
        origins, _ = construct_forecast_origins(sofr, effr)
        self.assertTrue(origins)
        for row in origins:
            self.assertGreater(row["target_first_effective_date"], row["feature_available_date"])
            self.assertGreater(row["feature_available_date"], row["publication_date"])
            self.assertGreater(row["publication_date"], row["feature_date"])

    def test_target_intervals_do_not_overlap(self):
        sofr_payload, effr_payload = payloads(900)
        sofr, _ = parse_rate_rows(sofr_payload, "SOFR", need_volume=True)
        effr, _ = parse_rate_rows(effr_payload, "EFFR", need_volume=False)
        origins, _ = construct_forecast_origins(sofr, effr)
        previous_end = None
        for row in origins:
            first = date.fromisoformat(row["target_first_effective_date"])
            last = date.fromisoformat(row["target_last_effective_date"])
            if previous_end is not None:
                self.assertGreaterEqual(first, previous_end)
            previous_end = last

    def test_missing_effr_date_cannot_be_bridged_as_a_target_change(self):
        sofr_payload, effr_payload = payloads(700)
        missing = date.fromisoformat(effr_payload["refRates"][400]["effectiveDate"])
        effr_payload["refRates"] = [
            row for row in effr_payload["refRates"]
            if row["effectiveDate"] != missing.isoformat()
        ]
        sofr, _ = parse_rate_rows(sofr_payload, "SOFR", need_volume=True)
        effr, _ = parse_rate_rows(effr_payload, "EFFR", need_volume=False)
        origins, summary = construct_forecast_origins(sofr, effr)
        self.assertGreater(summary["exclusions"]["target_calendar_gap"], 0)
        self.assertTrue(all(missing.isoformat() not in row["target_dates"] for row in origins))

    def test_run_preflight_marks_snapshot_provisional(self):
        sofr_payload, effr_payload = payloads()
        def fake_fetcher(url):
            payload = sofr_payload if "/sofr/" in url else effr_payload
            body = json.dumps(payload).encode("utf-8")
            return {
                "status": 200,
                "body": body,
                "url": url,
                "headers": {"Content-Type": "application/json", "ETag": "test"},
            }
        result = run_preflight(
            "a" * 40, "12345", "67890", "15", "takenthatusernameis-collab",
            fetcher=fake_fetcher,
        )
        self.assertEqual(result["execution_status"], "COMPLETED")
        self.assertEqual(result["source_acceptance"], "PROVISIONAL_ACCEPTED")
        self.assertEqual(result["evidence_tier"], "PROVISIONAL")
        self.assertGreaterEqual(result["alignment"]["nonoverlapping_origins"], 300)
        self.assertTrue(result["technical_gates"]["strict_future_target_alignment"])

    def test_official_api_types_are_separated(self):
        sofr_payload, effr_payload = payloads(10)
        sofr, _ = parse_rate_rows(sofr_payload, "SOFR", need_volume=True)
        effr, _ = parse_rate_rows(effr_payload, "EFFR", need_volume=False)
        self.assertEqual(len(sofr), 10)
        self.assertEqual(len(effr), 10)
        self.assertTrue(all(row["volume_in_billions"] is not None for row in sofr.values()))
        self.assertTrue(all(row["volume_in_billions"] is None for row in effr.values()))


if __name__ == "__main__":
    unittest.main()
