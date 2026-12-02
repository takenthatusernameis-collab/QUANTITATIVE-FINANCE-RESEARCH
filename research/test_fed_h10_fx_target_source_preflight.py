import unittest

from research.fed_h10_fx_target_source_preflight import (
    SAMPLE_RELEASE_DATES,
    compare_correction_pair,
    execution_exit_code,
    has_august_2026_correction_notice,
    parse_h10_release,
)


FIXTURE = b"""<!doctype html>
<html><body>
<p>Release Date: March 11, 2019</p>
<table>
<tr><th>COUNTRY</th><th>CURRENCY</th><th>Mar. 4</th><th>Mar. 5</th><th>Mar. 6</th><th>Mar. 7</th><th>Mar. 8</th></tr>
<tr><td>*AUSTRALIA</td><td>DOLLAR</td><td>0.7084</td><td>0.7073</td><td>0.7023</td><td>0.7032</td><td>0.7048</td></tr>
<tr><td>CANADA</td><td>DOLLAR</td><td>1.3329</td><td>1.3352</td><td>1.3445</td><td>ND</td><td>1.3426</td></tr>
<tr><td>*EMU MEMBERS</td><td>EURO</td><td>1.1328</td><td>1.1300</td><td>1.1320</td><td>1.1214</td><td>1.1243</td></tr>
<tr><td>VENEZUELA</td><td>BOLIVAR</td><td>3292.82</td><td>3292.82</td><td>3292.82</td><td>3290.66</td><td>3290.66</td></tr>
</table>
</body></html>"""


class FedH10FXTargetSourcePreflightTests(unittest.TestCase):
    def test_parser_normalizes_starred_quotes_and_preserves_nd(self):
        result = parse_h10_release(FIXTURE, "2019-03-11")
        self.assertEqual(result["release_date"], "2019-03-11")
        self.assertEqual(result["currency_count"], 4)
        self.assertEqual(result["reporting_dates"], [
            "2019-03-04", "2019-03-05", "2019-03-06", "2019-03-07", "2019-03-08"
        ])
        self.assertAlmostEqual(result["currencies"]["AUD"]["currency_units_per_usd"][0], 1 / 0.7084)
        self.assertAlmostEqual(result["currencies"]["EUR"]["currency_units_per_usd"][1], 1 / 1.1300)
        self.assertIsNone(result["currencies"]["CAD"]["currency_units_per_usd"][3])
        self.assertIn("VEF", result["currencies"])
        self.assertNotIn("VEF", result["eligible_currency_codes"])

    def test_numbered_dollar_index_rows_are_not_unknown_countries(self):
        index_rows = (
            b'<tr><td>1) BROAD</td><td>INDEX</td><td>100</td><td>101</td><td>102</td><td>103</td><td>104</td></tr>'
            b'<tr><td>2) MAJOR CURRENCY</td><td>INDEX</td><td>100</td><td>101</td><td>102</td><td>103</td><td>104</td></tr>'
            b'<tr><td>3) OITP</td><td>INDEX</td><td>100</td><td>101</td><td>102</td><td>103</td><td>104</td></tr>'
        )
        raw = FIXTURE.replace(b"</table>", index_rows + b"</table>")
        result = parse_h10_release(raw, "2019-03-11")
        self.assertEqual(result["unknown_country_rows"], [])
        self.assertEqual(result["non_currency_rows"], [
            "1) BROAD", "2) MAJOR CURRENCY", "3) OITP"
        ])

    def test_unmapped_country_rows_remain_visible(self):
        unknown = b'<tr><td>ATLANTIS</td><td>UNIT</td><td>1</td><td>1</td><td>1</td><td>1</td><td>1</td></tr>'
        raw = FIXTURE.replace(b"</table>", unknown + b"</table>")
        result = parse_h10_release(raw, "2019-03-11")
        self.assertEqual(result["unknown_country_rows"], ["ATLANTIS"])

    def test_parser_rejects_mismatched_release_date(self):
        with self.assertRaisesRegex(ValueError, "release date mismatch"):
            parse_h10_release(FIXTURE, "2019-03-12")

    def test_parser_rejects_missing_weekly_table(self):
        with self.assertRaisesRegex(ValueError, "table header not found"):
            parse_h10_release(b"<p>Release Date: March 11, 2019</p><p>No table</p>", "2019-03-11")

    def test_correction_comparison_identifies_changed_currency_rows(self):
        original = {
            "reporting_dates": ["2026-08-03", "2026-08-04"],
            "currencies": {
                "AUD": {"currency_units_per_usd": [1.0, 1.1]},
                "CAD": {"currency_units_per_usd": [2.0, 2.1]},
            },
            "page_sha256": "a",
        }
        corrected = {
            "reporting_dates": ["2026-08-03", "2026-08-04"],
            "currencies": {
                "AUD": {"currency_units_per_usd": [1.01, 1.1]},
                "CAD": {"currency_units_per_usd": [2.02, 2.1]},
            },
            "page_sha256": "b",
        }
        result = compare_correction_pair(original, corrected)
        self.assertEqual(result["changed_currency_count_by_date"], {
            "2026-08-03": 2, "2026-08-04": 0
        })
        self.assertNotEqual(result["original_page_sha256"], result["corrected_page_sha256"])

    def test_august_2026_correction_notice_matches_official_wording(self):
        notice = (
            "The August 10, 2026 H.10 release included incorrect data for August 3 "
            "for all currencies and the dollar indexes. The issue has been corrected "
            "on August 12, 2026."
        )
        self.assertTrue(has_august_2026_correction_notice(notice))

    def test_sample_dates_span_the_cftc_feature_history(self):
        self.assertEqual(SAMPLE_RELEASE_DATES[0], "2018-12-17")
        self.assertEqual(SAMPLE_RELEASE_DATES[-1], "2026-11-30")
        self.assertEqual(len(SAMPLE_RELEASE_DATES), 7)

    def test_execution_exit_code_distinguishes_execution_from_source_acceptance(self):
        self.assertEqual(execution_exit_code({
            "execution_status": "COMPLETED", "source_acceptance": "NOT_ACCEPTED"
        }), 0)
        self.assertEqual(execution_exit_code({
            "execution_status": "ERROR", "source_acceptance": "NOT_ACCEPTED"
        }), 1)


if __name__ == "__main__":
    unittest.main()
