from __future__ import annotations

import io
import json
import tempfile
import unittest
import zipfile
from datetime import date, datetime, timezone
from pathlib import Path
from urllib.parse import parse_qs

from research.h41_alfred_initial_release_preflight import (
    parse_download, parse_download_form, parse_initial_release_rows, parse_units, reconcile, run_preflight, summarize_download_form, summarize_download_response, latest_available_vintage_date, eligible_vintage_dates
)
from research.h41_reserve_source_preflight import FetchResult

FORM = b"""<html><body><form action="/series/downloaddata?seid=WRESBAL" method="post">
<input type="hidden" name="seid" value="WRESBAL">
<input type="text" name="observation_start" value=""><input type="text" name="observation_end" value="">
<select name="output_type"><option value="1">Observations by Real-Time Period</option><option value="4">Observations, Initial Release Only</option></select>
<select name="file_type"><option value="xlsx">Zipped Excel</option><option value="txt" selected>Zipped Tab Delimited Text</option></select>
<select name="vintage_dates"><option value="">None</option><option value="2026-11-27">2026-11-27</option></select>
<input type="submit" name="submit" value="Download data"></form></body></html>"""
SERIES = b"""<html><body>Billions of Dollars 2004-09-02 to 2019-08-20
Billions of U.S. Dollars 2019-08-21 to 2025-11-12
Millions of U.S. Dollars 2025-11-13 to 2026-11-27</body></html>"""

SERIES_TABLE = b"""<html><body><table>
<tr><th>Units</th><th></th><th></th></tr>
<tr><td>Billions of Dollars</td><td>2004-09-02</td><td>2019-08-20</td></tr>
<tr><td>Billions of U.S. Dollars</td><td>2019-08-21</td><td>2025-11-12</td></tr>
<tr><td>Millions of U.S. Dollars</td><td>2025-11-13</td><td>2026-11-27</td></tr>
</table></body></html>"""

FORM_DETACHED = b"""<html><body>
<form id="download" action="/series/downloaddata?seid=WRESBAL" method="post"></form>
<input form="download" type="hidden" name="seid" value="WRESBAL">
<input form="download" type="text" name="observation_start" value="">
<input form="download" type="text" name="observation_end" value="">
<select form="download" name="output_type"><option value="1">Observations by Real-Time Period</option><option value="4">Observations, Initial Release Only</option></select>
<select form="download" name="file_type"><option value="xlsx">Zipped Excel</option><option value="txt">Zipped Tab-Delimited Text</option></select>
</body></html>"""

FORM_CURRENT = b"""<html><body>
<form name="form" action="/series/downloaddata" method="post">
<select name="form[units]"><option value="lin" selected>Levels</option><option value="chg">Change</option></select>
<input type="text" name="form[obs_start_date]" value="">
<input type="text" name="form[obs_end_date]" value="">
<select name="form[selected_vintage_dates][]"><option value="2026-11-20">2026-11-20</option><option value="2026-11-27">2026-11-27</option></select>
<input type="text" name="form[entered_vintage_dates]" value="">
<select name="form[file_type]"><option value="rtp">Observations by Real-Time Period</option><option value="initial">Observations, Initial Release Only</option></select>
<select name="form[file_format]"><option value="xls">Excel</option><option value="csv">Zipped CSV</option></select>
<button type="submit" name="commit" value="Download data">Download data</button>
</form>
<form action="/series/downloaddata" method="post"><input type="text" name="email" value=""></form>
</body></html>"""


def zip_data(date_header="period_start_date"):
    b = io.BytesIO()
    with zipfile.ZipFile(b, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("README.txt", "WRESBAL initial release only")
        z.writestr("WRESBAL.csv", f"{date_header},WRESBAL,realtime_start_date\n2018-01-03,2500.0,2018-01-04\n2018-01-10,2510.0,2018-01-11\n")
    return b.getvalue()


class H41AlfredTests(unittest.TestCase):
    def test_download_response_diagnostic_summarizes_html_without_hidden_values(self):
        body = b"""<html><body><p>Invalid download request</p>
        <form><input type="hidden" name="token" value="private-token"></form>
        </body></html>"""
        response = FetchResult(body, 200, {"Content-Type": "text/html"}, "https://alfred.stlouisfed.org/error")
        result = summarize_download_response(response)
        self.assertFalse(result["is_zip"])
        self.assertEqual(result["http_status"], 200)
        self.assertIn("Invalid download request", result["html_diagnostic"]["visible_text_excerpt"])
        self.assertNotIn("private-token", json.dumps(result))

    def test_form_selects_initial_release_and_zipped_text(self):
        f = parse_download_form(FORM)
        self.assertEqual(f["method"], "POST")
        self.assertEqual(f["params"]["output_type"], "4")
        self.assertEqual(f["params"]["file_type"], "txt")
        self.assertEqual(f["params"]["observation_start"], "2018-01-03")
        self.assertEqual(f["params"]["observation_end"], "2026-11-25")
        self.assertNotIn("vintage_dates", f["params"])


    def test_form_parser_normalizes_punctuation_in_option_labels(self):
        payload = FORM.replace(b"Zipped Tab Delimited Text", b"Zipped Tab-Delimited Text")
        parsed = parse_download_form(payload)
        self.assertEqual(parsed["params"]["file_type"], "txt")

    def test_form_parser_uses_controls_associated_by_form_attribute(self):
        parsed = parse_download_form(FORM_DETACHED)
        self.assertEqual(parsed["method"], "POST")
        self.assertEqual(parsed["params"]["seid"], "WRESBAL")
        self.assertEqual(parsed["params"]["output_type"], "4")
        self.assertEqual(parsed["params"]["file_type"], "txt")

    def test_form_diagnostics_do_not_expose_hidden_input_values(self):
        payload = FORM.replace(b'value="WRESBAL"', b'value="private-hidden-value"')
        summary = summarize_download_form(payload)
        serialized = json.dumps(summary)
        self.assertIn("output_type", serialized)
        self.assertNotIn("private-hidden-value", serialized)


    def test_latest_available_vintage_date_ignores_future_options(self):
        selected = latest_available_vintage_date(
            ["2026-11-20", "2026-11-27", "2026-12-04"],
            datetime(2026, 11, 30, tzinfo=timezone.utc).date(),
        )
        self.assertEqual(selected, "2026-11-27")

    def test_eligible_vintage_dates_selects_all_valid_dates_and_excludes_future(self):
        selected = eligible_vintage_dates(
            ["2026-11-20", "2026-11-27", "2026-12-04", "invalid"],
            date(2026, 11, 30),
        )
        self.assertEqual(selected, ["2026-11-20", "2026-11-27"])

    def test_latest_available_vintage_date_fails_when_no_option_is_eligible(self):
        with self.assertRaisesRegex(ValueError, "no valid vintage date"):
            latest_available_vintage_date(
                ["2026-12-04"],
                datetime(2026, 11, 30, tzinfo=timezone.utc).date(),
            )

    def test_current_alfred_form_selects_initial_release_zipped_csv_and_dates(self):
        parsed = parse_download_form(FORM_CURRENT)
        self.assertEqual(parsed["method"], "POST")
        self.assertEqual(parsed["action"], "https://alfred.stlouisfed.org/series/downloaddata?seid=WRESBAL")
        self.assertEqual(parsed["params"]["form[units]"], "lin")
        self.assertEqual(parsed["params"]["form[file_type]"], "initial")
        self.assertEqual(parsed["params"]["form[file_format]"], "csv")
        self.assertEqual(parsed["params"]["commit"], "Download data")
        self.assertEqual(parsed["params"]["form[obs_start_date]"], "2018-01-03")
        self.assertEqual(parsed["params"]["form[obs_end_date]"], "2026-11-25")
        self.assertEqual(parsed["available_vintage_dates"], ["2026-11-20", "2026-11-27"])
        self.assertNotIn("form[selected_vintage_dates][]", parsed["params"])
        self.assertIn("form[entered_vintage_dates]", parsed["params"])
        self.assertEqual(parsed["params"]["form[entered_vintage_dates]"], "")

    def test_form_diagnostics_report_option_counts_and_labels(self):
        summary = summarize_download_form(FORM_CURRENT)
        data_form = next(form for form in summary["forms"] if form["name"] == "form")
        vintage = next(control for control in data_form["controls"] if control["name"] == "form[selected_vintage_dates][]")
        self.assertEqual(vintage["option_count"], 2)
        self.assertEqual(len(vintage["option_labels"]), 2)
        self.assertFalse(vintage["option_labels_truncated"])

    def test_zipped_csv_archive_is_supported(self):
        archive = io.BytesIO()
        with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as z:
            z.writestr("README.txt", "WRESBAL initial release only")
            z.writestr("WRESBAL.csv", "observation_date,WRESBAL,realtime_start_date\n2018-01-03,2500.0,2018-01-04\n")
        data, readme, members = parse_download(archive.getvalue())
        rows, headers = parse_initial_release_rows(data)
        self.assertEqual(rows[0]["observation_date"], "2018-01-03")
        self.assertEqual(rows[0]["realtime_start_date"], "2018-01-04")
        self.assertIn("WRESBAL.csv", members)

    def test_initial_release_parser_requires_three_fields(self):
        rows, headers = parse_initial_release_rows(b"observation_date\tWRESBAL\trealtime_start_date\n2018-01-03\t2500\t2018-01-04\n")
        self.assertEqual(rows[0]["value"], 2500.0)
        self.assertEqual(rows[0]["realtime_start_date"], "2018-01-04")
        with self.assertRaisesRegex(ValueError, "lacks date"):
            parse_initial_release_rows(b"date,value\n2018-01-03,2500\n")

    def test_initial_release_parser_accepts_period_start_date_as_observation_period(self):
        payload = (
            "period_start_date,WRESBAL,realtime_start_date\n"
            "2018-01-03,2500.0,2018-01-04\n"
        ).encode()
        rows, headers = parse_initial_release_rows(payload)
        self.assertIn("period_start_date", headers)
        self.assertEqual(rows[0]["observation_date"], "2018-01-03")
        self.assertEqual(rows[0]["realtime_start_date"], "2018-01-04")
        self.assertEqual(rows[0]["value"], 2500.0)

    def test_initial_release_parser_rejects_non_finite_values(self):
        for value in ("NaN", "nan", "Inf", "Infinity", "-Inf", "-Infinity"):
            with self.subTest(value=value):
                payload = (
                    "observation_date,WRESBAL,realtime_start_date\n"
                    f"2018-01-03,{value},2018-01-04\n"
                ).encode()
                with self.assertRaisesRegex(ValueError, "non-finite WRESBAL value"):
                    parse_initial_release_rows(payload)

    def test_current_alfred_units_table_parses_adjacent_date_columns(self):
        periods = parse_units(SERIES_TABLE)
        self.assertEqual(
            [(p["unit"], p["start"], p["end"], p["scale_to_millions"]) for p in periods],
            [
                ("billions", "2004-09-02", "2019-08-20", 1000),
                ("billions", "2019-08-21", "2025-11-12", 1000),
                ("millions", "2025-11-13", "2026-11-27", 1),
            ],
        )

    def test_units_reject_overlapping_history_ranges(self):
        payload = b"<html><body>Billions of Dollars 2004-09-02 2019-08-20 Millions of Dollars 2019-08-20 2026-11-27</body></html>"
        with self.assertRaisesRegex(ValueError, "overlapping"):
            parse_units(payload)

    def test_units_and_full_date_reconciliation(self):
        periods = parse_units(SERIES)
        self.assertEqual(periods[0]["scale_to_millions"], 1000)
        manifest = {"release_pages": [
            {"week_ended": "2018-01-03", "release_date": "2018-01-04", "fields": {"reserve_balances": 2500000}},
            {"week_ended": "2018-01-10", "release_date": "2018-01-11", "fields": {"reserve_balances": 2510000}},
        ]}
        rows = [
            {"observation_date": "2018-01-03", "realtime_start_date": "2018-01-04", "value": 2500.0},
            {"observation_date": "2018-01-10", "realtime_start_date": "2018-01-11", "value": 2510.0},
        ]
        result = reconcile(rows, manifest, periods)
        self.assertTrue(result["full_observation_and_conservative_availability_coverage"])
        self.assertEqual(result["first_release_date_matches"], 2)
        self.assertEqual(result["current_archive_exact_value_matches"], 2)

    def test_unit_scale_uses_release_date_from_alfred_units_history(self):
        periods = [
            {"unit": "billions", "start": "2004-09-02", "end": "2019-08-20", "scale_to_millions": 1000},
            {"unit": "billions", "start": "2019-08-21", "end": "2025-11-12", "scale_to_millions": 1000},
            {"unit": "millions", "start": "2025-11-13", "end": "2026-11-27", "scale_to_millions": 1},
        ]
        manifest = {"release_pages": [
            {"week_ended": "2025-11-12", "release_date": "2025-11-13", "fields": {"reserve_balances": 2855030}},
        ]}
        rows = [
            {"observation_date": "2025-11-12", "realtime_start_date": "2025-11-13", "value": 2855030.0},
        ]
        result = reconcile(rows, manifest, periods)
        self.assertEqual(result["current_archive_exact_value_matches"], 1)
        self.assertEqual(result["current_archive_value_mismatch_count"], 0)

    def test_reconcile_uses_later_of_official_and_alfred_release_dates(self):
        periods = parse_units(SERIES)
        manifest = {"release_pages": [
            {"week_ended": "2018-01-03", "release_date": "2018-01-04", "fields": {"reserve_balances": 2500000}},
            {"week_ended": "2018-01-10", "release_date": "2018-01-11", "fields": {"reserve_balances": 2510000}},
        ]}
        rows = [
            {"observation_date": "2018-01-03", "realtime_start_date": "2018-01-11", "value": 2500.0},
            {"observation_date": "2018-01-10", "realtime_start_date": "2018-01-10", "value": 2510.0},
        ]
        result = reconcile(rows, manifest, periods)
        self.assertTrue(result["full_observation_and_conservative_availability_coverage"])
        self.assertEqual(result["first_release_date_matches"], 0)
        self.assertEqual(result["conservative_availability_date_alfred_later_count"], 1)
        self.assertEqual(result["conservative_availability_date_official_later_count"], 1)
        self.assertEqual(
            [x["effective_availability_date"] for x in result["conservative_availability_date_mismatches"]],
            ["2018-01-11", "2018-01-11"],
        )

    def test_reconcile_rejects_non_finite_values_even_if_parser_is_bypassed(self):
        periods = parse_units(SERIES)
        manifest = {"release_pages": [
            {"week_ended": "2018-01-03", "release_date": "2018-01-04", "fields": {"reserve_balances": 2500000}},
            {"week_ended": "2018-01-10", "release_date": "2018-01-11", "fields": {"reserve_balances": 2510000}},
        ]}
        rows = [
            {"observation_date": "2018-01-03", "realtime_start_date": "2018-01-04", "value": 2500.0},
            {"observation_date": "2018-01-10", "realtime_start_date": "2018-01-11", "value": float("nan")},
        ]
        result = reconcile(rows, manifest, periods)
        self.assertFalse(result["full_observation_and_conservative_availability_coverage"])
        self.assertEqual(result["non_finite_values"], ["2018-01-10"])
        self.assertEqual(result["current_archive_value_mismatch_count"], 0)

    def test_duplicate_missing_and_wrong_vintage_fail_closed(self):
        periods = parse_units(SERIES)
        manifest = {"release_pages": [
            {"week_ended": "2018-01-03", "release_date": "2018-01-04", "fields": {"reserve_balances": 2500000}},
            {"week_ended": "2018-01-10", "release_date": "2018-01-11", "fields": {"reserve_balances": 2510000}},
        ]}
        rows = [
            {"observation_date": "2018-01-03", "realtime_start_date": "2018-01-05", "value": 2500.0},
            {"observation_date": "2018-01-03", "realtime_start_date": "2018-01-05", "value": 2500.0},
        ]
        result = reconcile(rows, manifest, periods)
        self.assertFalse(result["full_observation_and_conservative_availability_coverage"])
        self.assertEqual(result["duplicate_observation_dates"], ["2018-01-03"])
        self.assertEqual(result["missing_observation_dates"], ["2018-01-10"])

    def test_verified_download_archive_is_preserved_when_csv_schema_fails(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            manifest = root / "manifest.json"
            manifest.write_text(json.dumps({
                "execution_status": "COMPLETED",
                "source_commit_sha": "b" * 40,
                "release_summary": {"failed_release_pages": 0, "parsed_releases": 2, "pdf_crosscheck_count": 2},
                "release_pages": [
                    {"week_ended": "2018-01-03", "release_date": "2018-01-04", "fields": {"reserve_balances": 2500000}},
                    {"week_ended": "2018-01-10", "release_date": "2018-01-11", "fields": {"reserve_balances": 2510000}},
                ],
            }))
            invalid_archive = zip_data("unrecognized_period")
            def fake(url, timeout, data=None, headers=None):
                if data is not None:
                    return FetchResult(invalid_archive, 200, {"Content-Type": "application/zip"}, url)
                if url.startswith("https://alfred.stlouisfed.org/series/downloaddata"):
                    return FetchResult(FORM_CURRENT, 200, {"Content-Type": "text/html"}, url)
                if url == "https://alfred.stlouisfed.org/series?seid=WRESBAL":
                    return FetchResult(SERIES, 200, {"Content-Type": "text/html"}, url)
                raise AssertionError(url)
            download_path = root / "source.zip"
            result = run_preflight(
                output_path=root / "result.json", download_output_path=download_path,
                run_id="456", source_sha="a" * 40, source_comment_id="123456789",
                source_control_pr="15", source_actor="takenthatusernameis-collab",
                github_sha="a" * 40, manifest_path=manifest, fetcher=fake,
                now=datetime(2026, 11, 30, 4, 0, tzinfo=timezone.utc),
            )
            self.assertEqual(result["execution_status"], "ERROR")
            self.assertIn("lacks date", result["errors"][0]["error"])
            self.assertTrue(download_path.exists())
            self.assertEqual(download_path.read_bytes(), invalid_archive)

    def test_end_to_end_preflight(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            manifest = root / "manifest.json"
            manifest.write_text(json.dumps({
                "execution_status": "COMPLETED",
                "source_commit_sha": "b" * 40,
                "release_summary": {"failed_release_pages": 0, "parsed_releases": 2, "pdf_crosscheck_count": 2},
                "release_pages": [
                    {"week_ended": "2018-01-03", "release_date": "2018-01-04", "fields": {"reserve_balances": 2500000}},
                    {"week_ended": "2018-01-10", "release_date": "2018-01-11", "fields": {"reserve_balances": 2510000}},
                ],
            }))
            payload = zip_data()
            posted_params = {}
            def fake(url, timeout, data=None, headers=None):
                if data is not None:
                    posted_params.update(parse_qs(data.decode(), keep_blank_values=True))
                    return FetchResult(payload, 200, {"Content-Type": "application/zip"}, url)
                if url.startswith("https://alfred.stlouisfed.org/series/downloaddata"):
                    return FetchResult(FORM_CURRENT, 200, {"Content-Type": "text/html"}, url)
                if url == "https://alfred.stlouisfed.org/series?seid=WRESBAL":
                    return FetchResult(SERIES, 200, {"Content-Type": "text/html"}, url)
                raise AssertionError(url)
            result = run_preflight(
                output_path=root / "result.json", download_output_path=root / "source.zip",
                run_id="123", source_sha="a" * 40, source_comment_id="123456789",
                source_control_pr="15", source_actor="takenthatusernameis-collab",
                github_sha="a" * 40, manifest_path=manifest, fetcher=fake,
                now=datetime(2026, 11, 30, 4, 0, tzinfo=timezone.utc),
            )
            self.assertEqual(result["execution_status"], "COMPLETED")
            self.assertEqual(result["feature_source_acceptance"], "PROVISIONAL_ACCEPTED")
            self.assertEqual(result["download_form_probe"]["http_status"], 200)
            self.assertEqual(result["download_form_probe"]["structure"]["form_count"], 2)
            self.assertEqual(result["download_request_probe"]["method"], "POST")
            self.assertIn("form[file_type]", result["download_request_probe"]["parameter_names"])
            self.assertEqual(result["download_request_probe"]["action_query"], {"seid": "WRESBAL"})
            self.assertEqual(result["download_request_probe"]["observation_start"], "2018-01-03")
            self.assertEqual(result["download_request_probe"]["observation_end"], "2026-11-25")
            self.assertEqual(result["download_request_probe"]["selected_vintage_date"], "2026-11-27")
            self.assertEqual(result["download_request_probe"]["selected_vintage_date_count"], 2)
            self.assertEqual(result["download_request_probe"]["available_vintage_date_count"], 2)
            self.assertIn("form[selected_vintage_dates][]", result["download_request_probe"]["parameter_names"])
            self.assertIn("form[entered_vintage_dates]", result["download_request_probe"]["parameter_names"])
            self.assertEqual(posted_params["form[selected_vintage_dates][]"], ["2026-11-20", "2026-11-27"])
            self.assertEqual(posted_params["form[entered_vintage_dates]"], [""])
            self.assertIn("commit", result["download_request_probe"]["parameter_names"])
            self.assertEqual(result["download_response_probe"]["http_status"], 200)
            self.assertTrue(result["download_response_probe"]["is_zip"])
            self.assertEqual(result["checked_out_commit_sha"], "a" * 40)
            self.assertTrue((root / "source.zip").exists())


if __name__ == "__main__":
    unittest.main()
