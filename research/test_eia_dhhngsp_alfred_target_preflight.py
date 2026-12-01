import io
import json
import tempfile
import unittest
import zipfile
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path
from urllib.parse import parse_qs

from unittest.mock import patch

from research import eia_dhhngsp_alfred_target_preflight as target
from research import eia_ngs_source_preflight as eia
from research import h41_alfred_initial_release_preflight as alfred


def csv_payload(headers, rows):
    return (",".join(headers) + "\n" + "\n".join(",".join(row) for row in rows) + "\n").encode()


def price_rows(vintages=None, omit=None):
    dates = ["2026-03-12", "2026-03-13", "2026-03-16", "2026-03-17", "2026-03-18", "2026-03-19"]
    default_vintages = ["2026-03-13", "2026-03-16", "2026-03-17", "2026-03-18", "2026-03-19", "2026-03-20"]
    vintages = vintages or default_vintages
    result = []
    for index, day in enumerate(dates):
        if omit == day:
            continue
        result.append({
            "observation_date": day,
            "realtime_start_date": vintages[index],
            "value": Decimal(f"{2.0 + index * 0.1:.1f}"),
        })
    return result


def weekly_record(week_ending="2026-03-06"):
    return {
        "date": week_ending,
        "values": {field: 100.0 for field in eia.REGIONAL_FEATURE_FIELDS},
    }


def zip_payload(csv_text):
    output = io.BytesIO()
    with zipfile.ZipFile(output, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("README.txt", "DHHNGSP initial release only")
        archive.writestr("DHHNGSP.csv", csv_text)
    return output.getvalue()


FORM = b"""
<html><body>
<form id="download" name="form" action="/series/downloaddata?seid=DHHNGSP" method="POST">
<select name="form[units]"><option value="lin" selected>Levels</option></select>
<input type="text" name="form[obs_start_date]" value="">
<input type="text" name="form[obs_end_date]" value="">
<select name="form[selected_vintage_dates][]" multiple>
<option value="2026-03-13">2026-03-13</option>
<option value="2026-03-16">2026-03-16</option>
<option value="2026-03-17">2026-03-17</option>
<option value="2026-03-18">2026-03-18</option>
<option value="2026-03-19">2026-03-19</option>
<option value="2026-03-20">2026-03-20</option>
</select>
<input type="hidden" name="form[entered_vintage_dates]" value="">
<select name="form[file_type]"><option value="initial">Observations, Initial Release Only</option></select>
<select name="form[file_format]"><option value="csv">Zipped CSV</option></select>
<input type="submit" name="commit" value="Download data">
</form></body></html>
"""

SERIES = b"""<html><body>Henry Hub Natural Gas Spot Price DHHNGSP
U.S. Energy Information Administration Dollars per Million BTU
2014-12-10 2026-11-25 Daily</body></html>"""
RELEASE = b"""<html><body>Natural Gas Spot and Futures Prices (NYMEX)
Dollars per Million BTU 2014-12-17 to 2026-11-25
1997-01-07 to 2026-11-24</body></html>"""


class DHHNGSPInitialReleaseTests(unittest.TestCase):
    def test_parser_accepts_observation_date_and_dhhngsp(self):
        rows, headers = target.parse_initial_release_rows(csv_payload(
            ["observation_date", "DHHNGSP", "realtime_start_date"],
            [["2026-03-12", "2.50", "2026-03-13"]],
        ))
        self.assertEqual(headers[0], "observation_date")
        self.assertEqual(rows[0]["value"], Decimal("2.50"))

    def test_parser_accepts_period_start_date_and_value(self):
        rows, _ = target.parse_initial_release_rows(csv_payload(
            ["period_start_date", "value", "realtime_start_date"],
            [["2026-03-12", "2.50", "2026-03-13"]],
        ))
        self.assertEqual(rows[0]["observation_date"], "2026-03-12")

    def test_parser_rejects_missing_or_ambiguous_columns(self):
        for headers in (
            ["date", "DHHNGSP", "realtime_start_date"],
            ["observation_date", "period_start_date", "DHHNGSP", "realtime_start_date"],
            ["observation_date", "DHHNGSP", "value", "realtime_start_date"],
            ["observation_date", "DHHNGSP"],
        ):
            with self.subTest(headers=headers):
                with self.assertRaises(ValueError):
                    target.parse_initial_release_rows(csv_payload(headers, [["2026-03-12"] * len(headers)]))

    def test_parser_rejects_invalid_dates_duplicate_dates_and_invalid_values(self):
        cases = [
            (["observation_date", "DHHNGSP", "realtime_start_date"], [["not-a-date", "2.5", "2026-03-13"]]),
            (["observation_date", "DHHNGSP", "realtime_start_date"], [["2026-03-12", "2.5", "not-a-date"]]),
            (["observation_date", "DHHNGSP", "realtime_start_date"], [["2026-03-12", "2.5", "2026-03-13"], ["2026-03-12", "2.6", "2026-03-14"]]),
            (["observation_date", "DHHNGSP", "realtime_start_date"], [["2026-03-12", "not-numeric", "2026-03-13"]]),
        ]
        for headers, rows in cases:
            with self.subTest(rows=rows):
                with self.assertRaises(ValueError):
                    target.parse_initial_release_rows(csv_payload(headers, rows))

    def test_parser_rejects_non_finite_and_non_positive_values(self):
        for value in ("NaN", "Inf", "-Inf", "Infinity", "0", "-1"):
            with self.subTest(value=value):
                payload = csv_payload(
                    ["observation_date", "DHHNGSP", "realtime_start_date"],
                    [["2026-03-12", value, "2026-03-13"]],
                )
                with self.assertRaises(ValueError):
                    target.parse_initial_release_rows(payload)

    def test_missing_value_is_preserved_as_missing_not_filled(self):
        rows, _ = target.parse_initial_release_rows(csv_payload(
            ["observation_date", "DHHNGSP", "realtime_start_date"],
            [["2026-03-12", ".", "2026-03-13"]],
        ))
        self.assertIsNone(rows[0]["value"])

    def test_selects_all_vintage_dates_through_as_of_and_excludes_future(self):
        selected, future = target.select_all_vintage_dates(
            ["2026-03-13", "2026-03-16", "2026-03-20"], date(2026, 3, 19)
        )
        self.assertEqual(selected, ["2026-03-13", "2026-03-16"])
        self.assertEqual(future, 1)

    def test_select_vintages_rejects_invalid_options(self):
        with self.assertRaisesRegex(ValueError, "invalid ALFRED vintage"):
            target.select_all_vintage_dates(["not-a-date"], date(2026, 3, 19))

    def test_reconciliation_reports_matches_differences_missing_values_and_lags(self):
        rows = [
            {"observation_date": "2026-03-12", "realtime_start_date": "2026-03-13", "value": Decimal("2.5")},
            {"observation_date": "2026-03-13", "realtime_start_date": "2026-03-16", "value": Decimal("2.7")},
            {"observation_date": "2026-03-16", "realtime_start_date": "2026-03-17", "value": None},
        ]
        current = [
            {"date": "2026-03-12", "value": 2.5},
            {"date": "2026-03-13", "value": 2.6},
            {"date": "2026-03-16", "value": 2.8},
            {"date": "2026-03-17", "value": 2.9},
        ]
        result = target.reconcile_initial_release(rows, current)
        self.assertEqual(result["exact_value_matches"], 1)
        self.assertEqual(result["revised_value_differences"], 1)
        self.assertEqual(result["missing_from_initial_release_date_count"], 1)
        self.assertEqual(result["missing_initial_release_value_count"], 1)
        self.assertFalse(result["date_and_value_panel_complete"])
        self.assertEqual(result["release_lag_days"]["count"], 3)
        self.assertEqual(result["initial_ingestion_or_backfill_rows_on_or_before_boundary"], 0)

    def test_tracking_boundary_counts_initial_ingestion_rows(self):
        rows = [
            {"observation_date": "1997-01-07", "realtime_start_date": "2014-12-17", "value": Decimal("3.0")},
            {"observation_date": "2015-11-20", "realtime_start_date": "2015-11-23", "value": Decimal("2.0")},
        ]
        result = target.reconcile_initial_release(rows, [
            {"date": "1997-01-07", "value": 3.0},
            {"date": "2015-11-20", "value": 2.0},
        ])
        self.assertEqual(result["initial_ingestion_or_backfill_rows_on_or_before_boundary"], 1)
        self.assertEqual(result["contemporaneous_candidate_rows_after_boundary"], 1)

    def test_strict_post_event_gate_builds_exactly_five_returns(self):
        result = target.build_initial_release_target_audit([weekly_record()], price_rows())
        self.assertEqual(result["complete_forecast_window_count"], 1)
        self.assertEqual(result["target_return_count_per_window"], 5)
        self.assertEqual(result["target_first_release_date"], "2026-03-12")
        self.assertEqual(result["target_last_release_date"], "2026-03-12")
        self.assertTrue(result["target_observation_integrity_pass"])

    def test_same_day_vintage_is_excluded(self):
        vintages = ["2026-03-12", "2026-03-16", "2026-03-17", "2026-03-18", "2026-03-19", "2026-03-20"]
        result = target.build_initial_release_target_audit([weekly_record()], price_rows(vintages=vintages))
        self.assertEqual(result["complete_forecast_window_count"], 0)
        self.assertEqual(result["same_day_vintage_exclusion_windows"], 1)

    def test_pre_event_vintage_is_excluded(self):
        vintages = ["2026-03-11", "2026-03-16", "2026-03-17", "2026-03-18", "2026-03-19", "2026-03-20"]
        result = target.build_initial_release_target_audit([weekly_record()], price_rows(vintages=vintages))
        self.assertEqual(result["complete_forecast_window_count"], 0)
        self.assertEqual(result["pre_event_vintage_exclusion_windows"], 1)

    def test_missing_daily_observation_fails_window_without_forward_fill(self):
        result = target.build_initial_release_target_audit([weekly_record()], price_rows(omit="2026-03-17"))
        self.assertEqual(result["complete_forecast_window_count"], 0)
        self.assertEqual(result["missing_target_observations"], 1)
        self.assertFalse(result["target_observation_integrity_pass"])

    def test_backfill_vintage_on_or_before_boundary_is_excluded(self):
        week = weekly_record("2016-03-04")
        dates = ["2016-03-10", "2016-03-11", "2016-03-14", "2016-03-15", "2016-03-16", "2016-03-17"]
        rows = [
            {"observation_date": day, "realtime_start_date": "2014-12-17", "value": Decimal("2.5")}
            for day in dates
        ]
        result = target.build_initial_release_target_audit([week], rows)
        self.assertEqual(result["complete_forecast_window_count"], 0)
        self.assertEqual(result["backfill_vintage_exclusion_windows"], 1)

    def test_2018_and_2024_transition_windows_are_reported_separately(self):
        windows = [
            ("2018-07-20", ["2018-07-26", "2018-07-27", "2018-07-30", "2018-07-31", "2018-08-01", "2018-08-02"]),
            ("2024-09-20", ["2024-09-26", "2024-09-27", "2024-09-30", "2024-10-01", "2024-10-02", "2024-10-03"]),
        ]
        records, rows = [], []
        for week_end, days in windows:
            records.append(weekly_record(week_end))
            for index, day in enumerate(days):
                rows.append({
                    "observation_date": day,
                    "realtime_start_date": (date.fromisoformat(day) + timedelta(days=1)).isoformat(),
                    "value": Decimal(f"{2.0 + index * 0.1:.1f}"),
                })
        result = target.build_initial_release_target_audit(records, rows)
        self.assertEqual(result["transition_windows"]["2018_transition_2015_sample"]["accepted_count"], 1)
        self.assertEqual(result["transition_windows"]["2024_transition_2018_sample"]["accepted_count"], 1)

    def test_end_to_end_preflight_preserves_zip_and_metadata_only_manifest(self):
        current = [
            {"date": day, "value": 2.0 + index * 0.1}
            for index, day in enumerate(["2026-03-12", "2026-03-13", "2026-03-16", "2026-03-17", "2026-03-18", "2026-03-19"])
        ]
        weekly = [weekly_record()]
        raw_revision, raw_spot = b"revision-workbook", b"spot-html"
        source_zip = zip_payload(
            "observation_date,DHHNGSP,realtime_start_date\n"
            "2026-03-12,2.0,2026-03-13\n"
            "2026-03-13,2.1,2026-03-16\n"
            "2026-03-16,2.2,2026-03-17\n"
            "2026-03-17,2.3,2026-03-18\n"
            "2026-03-18,2.4,2026-03-19\n"
            "2026-03-19,2.5,2026-03-20\n"
        )
        posted = {}
        def fake_eia(url):
            body = raw_revision if url == eia.URLS["revision_history_xls"] else raw_spot
            return 200, body, url, {"content-type": "application/octet-stream"}

        def fake_alfred(url, timeout, data=None, headers=None):
            if data is not None:
                posted.update(parse_qs(data.decode("utf-8"), keep_blank_values=True))
                return alfred.FetchResult(source_zip, 200, {"Content-Type": "application/zip"}, url)
            if url == target.DOWNLOAD_PAGE:
                return alfred.FetchResult(FORM, 200, {"Content-Type": "text/html"}, url)
            if url == target.SERIES_PAGE:
                return alfred.FetchResult(SERIES, 200, {"Content-Type": "text/html"}, url)
            if url == target.RELEASE_PAGE:
                return alfred.FetchResult(RELEASE, 200, {"Content-Type": "text/html"}, url)
            raise AssertionError(url)

        provenance = {
            "source_sha": "a" * 40,
            "source_comment_id": "123456789",
            "source_control_pr": "15",
            "source_actor": "takenthatusernameis-collab",
        }
        parent = {
            "execution_status": "COMPLETED",
            "provenance": provenance,
            "http": {
                "revision_history_xls": {"sha256": __import__("hashlib").sha256(raw_revision).hexdigest()},
                "spot_prices_html": {"sha256": __import__("hashlib").sha256(raw_spot).hexdigest()},
            },
            "first_release_panel": {"sha256": "panel-sha"},
            "source_acceptance": "NOT_ACCEPTED",
            "source_acceptance_reasons": [],
            "spot_target": {},
        }

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            manifest_path = root / "preflight.json"
            download_path = root / "dhhngsp.zip"
            manifest_path.write_text(json.dumps(parent), encoding="utf-8")
            with patch.object(eia, "extract_weekly_records", return_value=weekly), \
                 patch.object(eia, "build_first_release_panel", return_value={"records": weekly, "summary": {"sha256": "panel-sha"}}), \
                 patch.object(eia, "parse_daily_price_html", return_value={
                     "observations": current,
                     "observation_count": len(current),
                     "first_date": current[0]["date"],
                     "last_date": current[-1]["date"],
                 }):
                result = target.run_preflight(
                    manifest_path=manifest_path,
                    download_output_path=download_path,
                    run_id="999",
                    source_sha="a" * 40,
                    source_comment_id="123456789",
                    source_control_pr="15",
                    source_actor="takenthatusernameis-collab",
                    github_sha="a" * 40,
                    eia_fetcher=fake_eia,
                    alfred_fetcher=fake_alfred,
                    now=datetime(2026, 3, 30, tzinfo=timezone.utc),
                )

            self.assertEqual(result["execution_status"], "COMPLETED")
            self.assertEqual(result["target_vintage_status"], "NOT_ACCEPTED")
            self.assertEqual(result["reconciliation"]["exact_value_matches"], 6)
            self.assertEqual(result["target_window_audit"]["complete_forecast_window_count"], 1)
            self.assertTrue(download_path.exists())
            self.assertEqual(download_path.read_bytes(), source_zip)
            self.assertEqual(len(posted["form[selected_vintage_dates][]"]), 6)
            self.assertEqual(posted["form[obs_start_date]"], ["2026-03-12"])
            self.assertEqual(posted["form[obs_end_date]"], ["2026-03-19"])
            saved = json.loads(manifest_path.read_text(encoding="utf-8"))
            self.assertEqual(saved["source_acceptance"], "NOT_ACCEPTED")
            self.assertEqual(saved["backtest_status"], "NOT_RUN")
            self.assertNotIn("observation_date", json.dumps(saved))


if __name__ == "__main__":
    unittest.main()
