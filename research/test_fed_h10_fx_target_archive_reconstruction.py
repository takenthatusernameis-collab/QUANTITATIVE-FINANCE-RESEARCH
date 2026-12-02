import csv
import gzip
import io
import tempfile
import unittest
from datetime import date
from pathlib import Path

from research.fed_h10_fx_target_archive_reconstruction import (
    ANNOUNCEMENTS_URL,
    classify_h10_notices,
    fetch_week_release_window,
    fetch_release_page,
    expected_h10_publication_date,
    has_h10_delay_notice_for_scheduled_monday,
    required_correction_page_dates,
    classify_board_closure_notices,
    BOARD_CLOSURE_FEED_URL,
    federal_holidays,
    iter_mondays,
    is_federal_holiday,
    _last_update_has_only_excluded_scope_notices,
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
        self.assertIn(date(2021, 12, 31), federal_holidays(2022))
        self.assertTrue(is_federal_holiday(date(2021, 12, 31)))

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


    def test_last_update_scope_requires_every_same_day_notice_to_be_non_panel(self):
        excluded = {"correction_date": "2019-03-25", "scope": "DDP_ONLY"}
        primary = {"correction_date": "2019-03-25", "scope": "ALL_CURRENCIES"}
        self.assertTrue(_last_update_has_only_excluded_scope_notices("2019-03-25", [excluded]))
        self.assertFalse(_last_update_has_only_excluded_scope_notices("2019-03-25", [excluded, primary]))
        self.assertFalse(_last_update_has_only_excluded_scope_notices("2019-03-25", []))

    def test_week_probe_falls_forward_to_tuesday_on_federal_holiday(self):
        tuesday_page = FIXTURE.replace(
            b"Release Date: March 11, 2019", b"Release Date: November 12, 2019"
        ).replace(
            b"Mar. 4", b"Nov. 4"
        ).replace(b"Mar. 5", b"Nov. 5").replace(
            b"Mar. 6", b"Nov. 6"
        ).replace(b"Mar. 7", b"Nov. 7").replace(
            b"Mar. 8", b"Nov. 8"
        ).replace(
            b"Last Update: March 11, 2019", b"Last Update: November 12, 2019"
        )

        def fake_fetch(url):
            if url.endswith("/20191111/"):
                return 404, b"", url
            if url.endswith("/20191112/"):
                return 200, tuesday_page, url
            return 404, b"", url

        primary, nonmatching, attempts = fetch_week_release_window(
            date(2019, 11, 11), fetcher=fake_fetch
        )
        self.assertIsNotNone(primary)
        self.assertEqual(primary["release_date"], "2019-11-12")
        self.assertEqual(primary["shift_days"], 1)
        self.assertEqual(primary["shift_reason"], "FEDERAL_HOLIDAY")
        self.assertEqual(len(attempts), 2)
        self.assertEqual(nonmatching, [])

    def test_scheduled_monday_url_can_resolve_wednesday_release_date(self):
        wednesday_page = FIXTURE.replace(
            b"Release Date: March 11, 2019", b"Release Date: February 27, 2019"
        ).replace(
            b"Mar. 4", b"Feb. 18"
        ).replace(b"Mar. 5", b"Feb. 19").replace(
            b"Mar. 6", b"Feb. 20"
        ).replace(b"Mar. 7", b"Feb. 21").replace(
            b"Mar. 8", b"Feb. 22"
        ).replace(
            b"Last Update: March 11, 2019", b"Last Update: February 27, 2019"
        )
        def fake_fetch(url):
            if url.endswith("/20190225/"):
                return 200, wednesday_page, url
            return 404, b"", url

        page = fetch_release_page(date(2019, 2, 25), fake_fetch)
        self.assertEqual(page["requested_url_date"], "2019-02-25")
        self.assertEqual(page["release_date"], "2019-02-27")

    def test_board_closure_notice_explains_delayed_weekly_release(self):
        entries = [{
            "announcement_date": "2019-02-20",
            "title": "Federal Reserve Board offices in Washington, D.C. are closed due to inclement weather",
            "body": "The daily and weekly releases will be published on the first business day that Federal Reserve Board offices in the Washington, D.C. area reopen.",
        }]
        notices = classify_board_closure_notices(entries)
        self.assertEqual(len(notices), 1)
        self.assertEqual(notices[0]["scope"], "PUBLISHING_DELAY")
        self.assertEqual(notices[0]["target_panel_relevance"], "SCHEDULE_ONLY")
        self.assertEqual(notices[0]["announcement_date"], "2019-02-20")

    def test_week_probe_uses_board_closure_notice_for_wednesday_release(self):
        wednesday_page = FIXTURE.replace(
            b"Release Date: March 11, 2019", b"Release Date: February 27, 2019"
        ).replace(
            b"Mar. 4", b"Feb. 18"
        ).replace(b"Mar. 5", b"Feb. 19").replace(
            b"Mar. 6", b"Feb. 20"
        ).replace(b"Mar. 7", b"Feb. 21").replace(
            b"Mar. 8", b"Feb. 22"
        ).replace(
            b"Last Update: March 11, 2019", b"Last Update: February 27, 2019"
        )
        def fake_fetch(url):
            if url.endswith("/20190225/"):
                return 200, wednesday_page, url
            return 404, b"", url

        notices = classify_board_closure_notices([{
            "announcement_date": "2019-02-25",
            "title": "Federal Reserve Board offices are closed due to inclement weather",
            "body": "The daily and weekly releases will be published on the first business day that Board offices reopen.",
        }])
        primary, nonmatching, attempts = fetch_week_release_window(
            date(2019, 2, 25), fetcher=fake_fetch, in_scope_notices=notices
        )
        self.assertEqual(primary["release_date"], "2019-02-27")
        self.assertEqual(primary["shift_days"], 2)
        self.assertEqual(primary["shift_reason"], "ANNOUNCED_DELAY")
        self.assertEqual(len(attempts), 1)
        self.assertEqual(nonmatching, [])

    def test_prior_week_board_closure_does_not_explain_following_monday_release(self):
        wednesday_page = FIXTURE.replace(
            b"Release Date: March 11, 2019", b"Release Date: February 27, 2019"
        ).replace(
            b"Mar. 4", b"Feb. 18"
        ).replace(b"Mar. 5", b"Feb. 19").replace(
            b"Mar. 6", b"Feb. 20"
        ).replace(b"Mar. 7", b"Feb. 21").replace(
            b"Mar. 8", b"Feb. 22"
        ).replace(
            b"Last Update: March 11, 2019", b"Last Update: February 27, 2019"
        )

        def fake_fetch(url):
            if url.endswith("/20190225/"):
                return 200, wednesday_page, url
            return 404, b"", url

        notices = classify_board_closure_notices([{
            "announcement_date": "2019-02-20",
            "title": "Federal Reserve Board offices are closed due to inclement weather",
            "body": "The daily and weekly releases will be published on the first business day that Board offices reopen.",
        }])
        primary, nonmatching, attempts = fetch_week_release_window(
            date(2019, 2, 25), fetcher=fake_fetch, in_scope_notices=notices
        )
        self.assertIsNotNone(primary)
        self.assertEqual(primary["release_date"], "2019-02-27")
        self.assertEqual(primary["shift_days"], 2)
        self.assertEqual(primary["shift_reason"], "UNEXPLAINED_SHIFT")
        self.assertEqual(nonmatching, [])

    def test_index_only_header_overwrites_retain_official_scheduled_publication_dates(self):
        feed = b"""<html><body>
        <h3>February 27, 2019</h3>
        <p>Foreign Exchange Rates - H.10</p>
        <p>Data in the H.10 release, the daily files, and the Data Download Program (DDP) for the Broad- goods only index, the Major-goods only index, and the OITP- goods only index for February 20 &amp; 21, 2019 were corrected on February 27, 2019.</p>
        <hr>
        <h3>January 30, 2020</h3>
        <p>Foreign Exchange Rates - H.10</p>
        <p>Data in the H.10 release and Data Download Program (DDP) for the Broad index and the EME index for January 2, 3, 6-10, and 13-17 were corrected on January 30, 2020.</p>
        <hr></body></html>"""
        notices = classify_h10_notices(parse_announcement_entries(feed))
        self.assertEqual([item["scope"] for item in notices], [
            "DOLLAR_INDEX_ONLY", "DOLLAR_INDEX_ONLY",
        ])

        cases = [
            (
                date(2019, 2, 25), "February 27, 2019", "2019-02-27",
                ("Feb. 18", "Feb. 19", "Feb. 20", "Feb. 21", "Feb. 22"),
                "2019-02-25", 0, "ON_SCHEDULE",
            ),
            (
                date(2020, 1, 6), "January 30, 2020", "2020-01-30",
                ("Dec. 30", "Dec. 31", "Jan. 1", "Jan. 2", "Jan. 3"),
                "2020-01-06", 0, "ON_SCHEDULE",
            ),
            (
                date(2020, 1, 13), "January 30, 2020", "2020-01-30",
                ("Jan. 6", "Jan. 7", "Jan. 8", "Jan. 9", "Jan. 10"),
                "2020-01-13", 0, "ON_SCHEDULE",
            ),
            (
                date(2020, 1, 20), "January 30, 2020", "2020-01-30",
                ("Jan. 13", "Jan. 14", "Jan. 15", "Jan. 16", "Jan. 17"),
                "2020-01-21", 1, "FEDERAL_HOLIDAY",
            ),
        ]
        for scheduled_monday, header_date, header_iso, labels, expected_release, expected_shift, expected_reason in cases:
            page = FIXTURE.replace(
                b"Release Date: March 11, 2019",
                f"Release Date: {header_date}".encode(),
            )
            for old, new in zip(
                (b"Mar. 4", b"Mar. 5", b"Mar. 6", b"Mar. 7", b"Mar. 8"),
                tuple(label.encode() for label in labels),
            ):
                page = page.replace(old, new)
            page = page.replace(
                b"Last Update: March 11, 2019",
                f"Last Update: {header_date}".encode(),
            )

            requested_url = scheduled_monday.strftime("%Y%m%d")
            def fake_fetch(url, requested_url=requested_url, page=page):
                if url.endswith(f"/{requested_url}/"):
                    return 200, page, url
                return 404, b"", url

            primary, nonmatching, attempts = fetch_week_release_window(
                scheduled_monday,
                fetcher=fake_fetch,
                in_scope_notices=notices,
            )
            self.assertIsNotNone(primary, msg=scheduled_monday.isoformat())
            self.assertEqual(primary["release_date"], expected_release)
            self.assertEqual(primary["page_header_release_date"], header_iso)
            self.assertEqual(
                primary["release_date_header_mismatch_resolution"],
                "SCHEDULED_RELEASE_DATE_RETAINED_AFTER_NON_PANEL_HEADER_OVERWRITE",
            )
            self.assertEqual(primary["shift_days"], expected_shift)
            self.assertEqual(primary["shift_reason"], expected_reason)
            self.assertEqual(attempts[0]["requested_url_date"], scheduled_monday.isoformat())
            self.assertEqual(attempts[0]["page_header_release_date"], header_iso)
            self.assertEqual(nonmatching, [])

    def test_delay_notice_must_match_scheduled_monday_or_preceding_day(self):
        prior_week_notice = {
            "scope": "PUBLISHING_DELAY",
            "announcement_date": "2019-02-20",
            "affected_series": ["H.10"],
        }
        scheduled_day_notice = {
            "scope": "PUBLISHING_DELAY",
            "announcement_date": "2019-02-25",
            "affected_series": ["H.10"],
        }
        scheduled_monday = date(2019, 2, 25)
        self.assertFalse(
            has_h10_delay_notice_for_scheduled_monday(
                scheduled_monday, [prior_week_notice]
            )
        )
        self.assertTrue(
            has_h10_delay_notice_for_scheduled_monday(
                scheduled_monday, [scheduled_day_notice]
            )
        )

    def test_non_panel_corrections_do_not_require_separate_bilateral_pages(self):
        notices = [
            {"correction_date": "2019-02-27", "scope": "DOLLAR_INDEX_ONLY"},
            {"correction_date": "2021-04-06", "scope": "VEF_ONLY"},
            {"correction_date": "2026-08-12", "scope": "ALL_CURRENCIES"},
            {"correction_date": "2019-03-25", "scope": "H10_SCOPE_UNSPECIFIED"},
        ]
        self.assertEqual(
            required_correction_page_dates(notices),
            ["2019-03-25", "2026-08-12"],
        )
        self.assertEqual(
            expected_h10_publication_date(date(2020, 1, 20), []),
            date(2020, 1, 21),
        )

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
        correction2 = correction.replace(b"0.7000", b"0.6900").replace(b"Release Date: March 12, 2019", b"Release Date: March 19, 2019").replace(b"Last Update: March 12, 2019", b"Last Update: March 19, 2019")
        feed = b"""<html><body><h3>March 12, 2019</h3><p>Foreign Exchange Rates - Correction to H.10</p><p>Data in the H.10 release for all currencies on March 4 were corrected on March 12, 2019.</p><hr><h3>March 19, 2019</h3><p>Foreign Exchange Rates - Correction to H.10</p><p>Data in the H.10 release for all currencies on March 4 were corrected on March 19, 2019.</p><hr></body></html>"""
        def fake_fetch(url):
            if url == ANNOUNCEMENTS_URL:
                return 200, feed, url
            if url == BOARD_CLOSURE_FEED_URL:
                return 200, b"<html><body></body></html>", url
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
            if url.endswith("/20190319/"):
                return 200, correction2, url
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
                as_of_date=date(2019, 3, 20),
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
            self.assertTrue(result["panel_output"]["sha256"])
            self.assertTrue(result["corrections_output"]["sha256"])
            self.assertEqual(result["overlap_events"][0]["changed_currency_codes"], ["AUD"])
            self.assertEqual(result["source_acceptance"], "NOT_ACCEPTED")
            self.assertFalse(result["acceptance_checks"]["at_least_18_common_eligible_currencies"])
            with gzip.open(root / "panel.csv.gz", "rt", encoding="utf-8") as stream:
                panel = stream.read()
            self.assertIn("2019-03-04,2019-03-11,AUD,1.411631", panel)
            with gzip.open(root / "corrections.csv.gz", "rt", encoding="utf-8") as stream:
                corrections = stream.read()
            self.assertIn("2019-03-04,AUD,2019-03-11,2019-03-12", corrections)
            correction_rows = list(csv.DictReader(io.StringIO(corrections)))
            self.assertEqual(len(correction_rows), 2)
            self.assertEqual(correction_rows[0]["currency_code"], "AUD")
            self.assertAlmostEqual(float(correction_rows[0]["first_release_value"]), 1 / 0.7084, places=12)
            self.assertAlmostEqual(float(correction_rows[0]["corrected_value"]), 1 / 0.7000, places=12)
            self.assertEqual(correction_rows[1]["correction_release_date"], "2019-03-19")
            self.assertAlmostEqual(float(correction_rows[1]["corrected_value"]), 1 / 0.6900, places=12)
            self.assertEqual(result["correction_reconciliation"]["correction_page_count"], 2)
            self.assertEqual(result["correction_reconciliation"]["changed_observation_count"], 2)
            self.assertEqual(
                [
                    item["changed_observation_dates"]
                    for item in result["correction_reconciliation"]["preserved_primary_corrections"]
                ],
                [["2019-03-04"], ["2019-03-04"]],
            )
            self.assertEqual(result["correction_reconciliation"]["changed_currency_value_count"], 2)
            self.assertIn("2019-03-19", [item["release_date"] for item in result["special_correction_pages"]])


if __name__ == "__main__":
    unittest.main()
