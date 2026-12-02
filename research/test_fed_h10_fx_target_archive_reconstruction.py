import gzip
import tempfile
import unittest
from datetime import date
from pathlib import Path

from research.fed_h10_fx_target_archive_reconstruction import (
    classify_h10_notices,
    fetch_week,
    federal_holidays,
    iter_mondays,
    parse_announcement_entries,
    parse_last_update,
    run_full_archive_preflight,
)

FIXTURE = b"""<!doctype html>
<html><body>
<p>Release Date: March 11, 2019</p>
<p>Foreign Exchange Rates -- H.10 Weekly</p>
<table>
<tr><th>COUNTRY</th><th>CURRENCY</th><th>Mar. 4</th><th>Mar. 5</th><th>Mar. 6</th><th>Mar. 7</th><th>Mar. 8</th></tr>
<tr><td>*AUSTRALIA</td><td>DOLLAR</td><td>0.7084</td><td>0.7073</td><td>0.7023</td><td>0.7032</td><td>0.7048</td></tr>
<tr><td>CANADA</td><td>DOLLAR</td><td>1.3329</td><td>1.3352</td><td>1.3445</td><td>ND</td><td>1.3426</td></tr>
<tr><td>*EMU MEMBERS</td><td>EURO</td><td>1.1328</td><td>1.1300</td><td>1.1320</td><td>1.1214</td><td>1.1243</td></tr>
<tr><td>VENEZUELA</td><td>BOLIVAR</td><td>3292.82</td><td>3292.82</td><td>3292.82</td><td>3290.66</td><td>3290.66</td></tr>
</table>
<p>Last Update: March 11, 2019</p>
</body></html>"""


class FedH10ArchiveReconstructionTests(unittest.TestCase):
    def test_week_schedule_is_monday_bounded_and_inclusive(self):
        values = list(iter_mondays(date(2026, 11, 16), date(2026, 11, 30)))
        self.assertEqual(values, [date(2026, 11, 16), date(2026, 11, 23), date(2026, 11, 30)])
        with self.assertRaisesRegex(ValueError, "must be Mondays"):
            list(iter_mondays(date(2026, 11, 17), date(2026, 11, 30)))

    def test_federal_holiday_calendar_includes_mlk_and_juneteenth(self):
        self.assertIn(date(2026, 1, 19), federal_holidays(2026))
        self.assertIn(date(2026, 6, 19), federal_holidays(2026))
        self.assertNotIn(date(2020, 6, 19), federal_holidays(2020))

    def test_announcement_parser_and_scope_classification(self):
        raw = b"""<html><body>
        <h3>August 12, 2026</h3>
        <p>Foreign Exchange Rates - Correction to H.10</p>
        <p>The August 10, 2026 H.10 release included incorrect data for August 3 for all currencies. The issue has been corrected on August 12, 2026.</p>
        <hr>
        <h3>April 06, 2021</h3>
        <p>Foreign Exchange Rates - H.10</p>
        <p>Data for the Venezuela Bolivar March 29 to April 2 in the H.10 table were incorrect. The values have been corrected on April 6, 2021.</p>
        <hr>
        <h3>September 21, 2020</h3>
        <p>Foreign Exchange Rates - H.10 Data Download Program</p>
        <p>Data for August 28, 2020 for all currency series were missing in the Data Download Program. The issue has been corrected on September 21, 2020.</p>
        <hr>
        <h3>February 04, 2019</h3>
        <p>Publishing delay for H.10 release</p>
        <p>Due to technical issues, the February 4 H.10 release will be published on the next business day.</p>
        <hr>
        <h3>January 07, 2019</h3>
        <p>H.10 Foreign Exchange Rates in DDP</p>
        <p>Due to technical difficulties, the January 7, 2019 H.10 release is temporarily unavailable in the Data Download Program. The current release is still available.</p>
        <hr>
        <h3>February 06, 2019</h3>
        <p>G.5/H.10 Foreign Exchange Rates - Nominal/Real Indexes</p>
        <p>The updated posting corrects previous posted data for the G.5/H.10 monthly nominal and real indexes that were incorrectly posted due to a technical issue.</p>
        <hr>
        </body></html>"""
        entries = parse_announcement_entries(raw)
        self.assertEqual(len(entries), 6)
        notices = classify_h10_notices(entries)
        self.assertEqual(len(notices), 6)
        self.assertEqual(notices[0]["scope"], "ALL_CURRENCIES")
        self.assertEqual(notices[0]["correction_date"], "2026-08-12")
        self.assertEqual(notices[1]["scope"], "VEF_ONLY")
        self.assertEqual(notices[2]["scope"], "DDP_ONLY")
        self.assertEqual(notices[2]["target_panel_relevance"], "NOT_ARCHIVED_H10_PAGE")
        self.assertEqual(notices[3]["scope"], "PUBLISHING_DELAY")
        self.assertEqual(notices[3]["target_panel_relevance"], "SCHEDULE_ONLY")
        self.assertEqual(notices[4]["scope"], "DDP_ONLY")
        self.assertEqual(notices[5]["scope"], "DOLLAR_INDEX_ONLY")

    def test_last_update_is_parsed(self):
        self.assertEqual(parse_last_update(FIXTURE), "2019-03-11")
        self.assertIsNone(parse_last_update(b"<p>No update field</p>"))

    def test_fetch_week_uses_tuesday_after_monday_404(self):
        calls = []
        def fake_fetch(url):
            calls.append(url)
            if url.endswith("/20261130/"):
                return 404, b"", url
            if url.endswith("/20261201/"):
                raw = FIXTURE.replace(b"March 11, 2019", b"December 1, 2026").replace(
                    b"Mar. 4", b"Nov. 23"
                ).replace(b"Mar. 5", b"Nov. 24").replace(
                    b"Mar. 6", b"Nov. 25"
                ).replace(b"Mar. 7", b"Nov. 26").replace(
                    b"Mar. 8", b"Nov. 27"
                ).replace(b"Last Update: March 11, 2019", b"Last Update: December 1, 2026")
                return 200, raw, url
            return 404, b"", url
        result = fetch_week(date(2026, 11, 30), fake_fetch)
        self.assertEqual(result["release_date"], "2026-12-01")
        self.assertEqual(result["shift_days"], 1)
        self.assertEqual(len(calls), 2)

    def test_fetch_week_rejects_wrong_reporting_week_before_accepting_later_page(self):
        calls = []
        def fake_fetch(url):
            calls.append(url)
            if url.endswith("/20261130/"):
                wrong = FIXTURE.replace(b"Release Date: March 11, 2019", b"Release Date: November 30, 2026")
                wrong = wrong.replace(b"Mar. 4", b"Nov. 16").replace(b"Mar. 5", b"Nov. 17")
                wrong = wrong.replace(b"Mar. 6", b"Nov. 18").replace(b"Mar. 7", b"Nov. 19")
                wrong = wrong.replace(b"Mar. 8", b"Nov. 20").replace(
                    b"Last Update: March 11, 2019", b"Last Update: November 30, 2026"
                )
                return 200, wrong, url
            if url.endswith("/20261201/"):
                correct = FIXTURE.replace(b"Release Date: March 11, 2019", b"Release Date: December 1, 2026")
                correct = correct.replace(b"Mar. 4", b"Nov. 23").replace(b"Mar. 5", b"Nov. 24")
                correct = correct.replace(b"Mar. 6", b"Nov. 25").replace(b"Mar. 7", b"Nov. 26")
                correct = correct.replace(b"Mar. 8", b"Nov. 27").replace(
                    b"Last Update: March 11, 2019", b"Last Update: December 1, 2026"
                )
                return 200, correct, url
            return 404, b"", url
        result = fetch_week(date(2026, 11, 30), fake_fetch)
        self.assertEqual(result["release_date"], "2026-12-01")
        self.assertEqual(result["attempts"][0]["reason"], "REPORTING_WEEK_MISMATCH")
        self.assertEqual(len(calls), 2)

    def test_full_archive_preserves_first_values_and_separate_correction(self):
        correction = b"""<!doctype html><html><body>
        <p>Release Date: March 12, 2019</p>
        <table>
        <tr><th>COUNTRY</th><th>CURRENCY</th><th>Mar. 4</th><th>Mar. 5</th><th>Mar. 6</th><th>Mar. 7</th><th>Mar. 8</th></tr>
        <tr><td>*AUSTRALIA</td><td>DOLLAR</td><td>0.7000</td><td>0.7073</td><td>0.7023</td><td>0.7032</td><td>0.7048</td></tr>
        <tr><td>CANADA</td><td>DOLLAR</td><td>1.3329</td><td>1.3352</td><td>1.3445</td><td>ND</td><td>1.3426</td></tr>
        <tr><td>*EMU MEMBERS</td><td>EURO</td><td>1.1328</td><td>1.1300</td><td>1.1320</td><td>1.1214</td><td>1.1243</td></tr>
        <tr><td>VENEZUELA</td><td>BOLIVAR</td><td>3292.82</td><td>3292.82</td><td>3292.82</td><td>3290.66</td><td>3290.66</td></tr>
        </table><p>Last Update: March 12, 2019</p></body></html>"""
        feed = b"""<html><body><h3>March 12, 2019</h3><p>Foreign Exchange Rates - Correction to H.10</p><p>Data for all currencies on March 4 were corrected on March 12, 2019.</p><hr></body></html>"""
        def fake_fetch(url):
            if url.endswith("/feeds/H10.html"):
                return 200, feed, url
            if url.endswith("/20190311/"):
                return 200, FIXTURE, url
            if url.endswith("/20190318/"):
                return 200, FIXTURE.replace(
                    b"Release Date: March 11, 2019", b"Release Date: March 18, 2019"
                ).replace(
                    b"Mar. 4", b"Mar. 11"
                ).replace(b"Mar. 5", b"Mar. 12").replace(
                    b"Mar. 6", b"Mar. 13"
                ).replace(b"Mar. 7", b"Mar. 14").replace(
                    b"Mar. 8", b"Mar. 15"
                ).replace(
                    b"Last Update: March 11, 2019", b"Last Update: March 18, 2019"
                ), url
            if url.endswith("/20190312/"):
                return 200, correction, url
            return 404, b"", url
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            result = run_full_archive_preflight(
                provenance={"source_sha": "a" * 40},
                panel_output=root / "panel.csv.gz",
                corrections_output=root / "corrections.csv.gz",
                fetcher=fake_fetch,
                start_monday=date(2019, 3, 11),
                end_monday=date(2019, 3, 18),
                max_workers=1,
                base_preflight={
                    "execution_status": "COMPLETED",
                    "release_policy": {"checks": {"policy": True}},
                    "acceptance_checks": {"sample": True},
                    "sample_release_dates": ["2019-03-11"],
                    "sample_releases": [],
                    "correction_pair": {},
                },
            )
            self.assertEqual(result["execution_status"], "COMPLETED", msg=str(result["errors"]))
            self.assertEqual(result["found_week_count"], 2)
            self.assertTrue(result["panel_artifact"]["sha256"])
            self.assertTrue(result["corrections_artifact"]["sha256"])
            self.assertEqual(result["overlap_events"][0]["changed_currency_codes"], ["AUD"])
            self.assertEqual(result["source_acceptance"], "NOT_ACCEPTED")
            self.assertFalse(result["acceptance_checks"]["at_least_18_common_eligible_currencies"])
            with gzip.open(root / "panel.csv.gz", "rt", encoding="utf-8") as stream:
                panel = stream.read()
            self.assertIn("2019-03-04,2019-03-11,AUD,1.411631", panel)
            with gzip.open(root / "corrections.csv.gz", "rt", encoding="utf-8") as stream:
                corrections = stream.read()
            self.assertIn("2019-03-04,AUD,2019-03-11,2019-03-12", corrections)


if __name__ == "__main__":
    unittest.main()
