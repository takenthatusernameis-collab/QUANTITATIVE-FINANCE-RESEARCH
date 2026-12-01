import unittest
from datetime import date, timedelta

import numpy as np

from research.h41_reserve_treasury_curve_volatility import (
    block_bootstrap_ci,
    build_samples,
    fit_ols,
    parse_treasury_xml,
    predict,
    split_samples,
    validate_alfred_readme,
)


class H41ReserveTreasuryCurveVolatilityTests(unittest.TestCase):
    def test_parse_treasury_xml_extracts_all_four_maturities(self):
        raw = b"""<?xml version="1.0"?>
        <feed xmlns="http://www.w3.org/2005/Atom"
              xmlns:m="http://schemas.microsoft.com/ado/2007/08/dataservices/metadata"
              xmlns:d="http://schemas.microsoft.com/ado/2007/08/dataservices">
          <entry><content><m:properties>
            <d:NEW_DATE>2018-01-02T00:00:00</d:NEW_DATE>
            <d:BC_2YEAR>1.92</d:BC_2YEAR>
            <d:BC_5YEAR>2.25</d:BC_5YEAR>
            <d:BC_10YEAR>2.46</d:BC_10YEAR>
            <d:BC_30YEAR>2.70</d:BC_30YEAR>
          </m:properties></content></entry>
        </feed>"""
        parsed = parse_treasury_xml(raw)
        self.assertEqual(
            parsed[date(2018, 1, 2)],
            {"2Y": 1.92, "5Y": 2.25, "10Y": 2.46, "30Y": 2.70},
        )

    def test_parse_treasury_xml_rejects_duplicate_dates(self):
        row = """
        <entry><content><m:properties>
          <d:NEW_DATE>2018-01-02T00:00:00</d:NEW_DATE>
          <d:BC_2YEAR>1.92</d:BC_2YEAR><d:BC_5YEAR>2.25</d:BC_5YEAR>
          <d:BC_10YEAR>2.46</d:BC_10YEAR><d:BC_30YEAR>2.70</d:BC_30YEAR>
        </m:properties></content></entry>
        """
        raw = (
            b'<feed xmlns="http://www.w3.org/2005/Atom" '
            b'xmlns:m="http://schemas.microsoft.com/ado/2007/08/dataservices/metadata" '
            b'xmlns:d="http://schemas.microsoft.com/ado/2007/08/dataservices">'
            + row.encode() + row.encode() + b"</feed>"
        )
        with self.assertRaisesRegex(ValueError, "duplicate Treasury observation date"):
            parse_treasury_xml(raw)

    def test_build_samples_uses_max_release_date_and_one_full_session_delay(self):
        start = date(2019, 12, 1)
        yield_rows = {}
        for i in range(100):
            day = start + timedelta(days=i)
            base = 1.0 + i * 0.001
            yield_rows[day] = {
                "2Y": base,
                "5Y": base + 0.2,
                "10Y": base + 0.4,
                "30Y": base + 0.6,
            }
        h41_rows = [
            {
                "observation_date": date(2020, 1, 1),
                "official_release_date": date(2020, 1, 2),
                "alfred_realtime_start_date": date(2020, 1, 3),
                "effective_release_date": date(2020, 1, 3),
                "reserve_value_millions": 1000.0,
            },
            {
                "observation_date": date(2020, 1, 8),
                "official_release_date": date(2020, 1, 9),
                "alfred_realtime_start_date": date(2020, 1, 10),
                "effective_release_date": date(2020, 1, 10),
                "reserve_value_millions": 990.0,
            },
        ]
        samples, panel, _, excluded = build_samples(h41_rows, yield_rows)
        self.assertEqual(len(samples), 1)
        sample = samples[0]
        self.assertEqual(sample["effective_release_date"], date(2020, 1, 10))
        self.assertEqual(sample["signal_session"], date(2020, 1, 11))
        self.assertEqual(sample["baseline_cutoff_date"], date(2020, 1, 10))
        self.assertEqual(sample["target_start_date"], date(2020, 1, 12))
        self.assertEqual(sample["target_end_date"], date(2020, 1, 16))
        self.assertAlmostEqual(sample["reserve_contraction_pct"], 1.0, places=8)
        self.assertEqual(panel[-1]["eligibility_status"], "ELIGIBLE")
        self.assertEqual(excluded[0]["reason"], "NO_PRIOR_WEEKLY_RESERVE_OBSERVATION")

    def test_build_samples_excludes_overlapping_target_windows(self):
        start = date(2020, 1, 1)
        yield_rows = {}
        for i in range(120):
            day = start + timedelta(days=i)
            base = 1.0 + i * 0.002
            yield_rows[day] = {
                "2Y": base,
                "5Y": base + 0.1,
                "10Y": base + 0.2,
                "30Y": base + 0.3,
            }
        h41_rows = []
        for i, release in enumerate((date(2020, 2, 1), date(2020, 2, 1), date(2020, 2, 4))):
            h41_rows.append({
                "observation_date": date(2020, 1, 1) + timedelta(days=i * 7),
                "official_release_date": release,
                "alfred_realtime_start_date": release,
                "effective_release_date": release,
                "reserve_value_millions": 1000.0 - i * 10,
            })
        samples, panel, _, excluded = build_samples(h41_rows, yield_rows)
        self.assertGreaterEqual(len(samples), 1)
        self.assertTrue(any(x["reason"] == "OVERLAPPING_TARGET_WINDOW" for x in excluded))
        for left, right in zip(samples, samples[1:]):
            self.assertFalse(set(left["target_dates"]) & set(right["target_dates"]))

    def test_split_purges_one_weekly_observation_at_each_boundary(self):
        samples = [{"signal_session": date(2020, 1, 1) + timedelta(days=7 * i)} for i in range(400)]
        splits = split_samples(samples)
        self.assertEqual(len(splits["purged"]), 2)
        self.assertEqual(len(splits["train"]), 239)
        self.assertEqual(len(splits["validation"]), 79)
        self.assertEqual(len(splits["test"]), 80)

    def test_ols_recovers_known_linear_relationship(self):
        rows = []
        for i in range(300):
            x1 = float(i) / 17.0
            x2 = float((i * 7) % 31) / 13.0
            x3 = float((i * 11) % 37) / 19.0
            y = 0.4 + 0.7 * x1 - 0.3 * x2 + 1.2 * x3
            rows.append({"x_augmented": [x1, x2, x3], "y": y})
        model = fit_ols(rows, "x_augmented")
        prediction = predict(model, rows, "x_augmented")
        self.assertLess(float(np.max(np.abs(prediction - np.asarray([r["y"] for r in rows])))), 1e-8)
        self.assertGreater(float(model["beta"][-1]), 0.0)

    def test_alfred_readme_semantics_ignore_dynamic_file_created_timestamp(self):
        readme = """Series ID: WRESBAL
Output Format: Observations, Initial Release Only
File Created: 2026-11-30 6:23 PM CST
Board of Governors of the Federal Reserve System (US)
H.4.1 Factors Affecting Reserve Balances
Reserve Balances with Federal Reserve Banks
Reserve Balances With Federal Reserve Banks: Week Average
Billions of Dollars 2020-01-01 2020-01-08
Frequency
Weekly, Ending Wednesday
Seasonal Adjustment
Not Seasonally Adjusted
Jan 1991 to date: Federal Reserve Board, H.4.1.
Vintage Dates Specified:
----------
2020-01-02
2020-01-09
----------
"""
        periods = [
            {"unit": "billions", "start": "2020-01-01", "end": "2020-01-08", "scale_to_millions": 1000}
        ]
        result = validate_alfred_readme(
            readme, ["2020-01-02", "2020-01-09"], periods
        )
        self.assertTrue(result["accepted"])
        self.assertEqual(result["vintage_date_count"], 2)
        self.assertEqual(result["file_created_timestamp"], "2026-11-30 6:23 PM CST")

    def test_alfred_readme_accepts_only_the_known_first_series_inception_omission(self):
        readme = """Series ID: WRESBAL
Output Format: Observations, Initial Release Only
File Created: 2026-11-30 6:23 PM CST
Board of Governors of the Federal Reserve System (US)
H.4.1 Factors Affecting Reserve Balances
Reserve Balances with Federal Reserve Banks
Reserve Balances With Federal Reserve Banks: Week Average
Billions of Dollars 2004-09-02 2019-08-20
Frequency
Weekly, Ending Wednesday
Seasonal Adjustment
Not Seasonally Adjusted
Jan 1991 to date: Federal Reserve Board, H.4.1.
Vintage Dates Specified:
----------
2004-09-09
2004-09-16
----------
"""
        periods = [
            {"unit": "billions", "start": "2004-09-02", "end": "2019-08-20", "scale_to_millions": 1000}
        ]
        result = validate_alfred_readme(
            readme,
            ["2004-09-02", "2004-09-09", "2004-09-16"],
            periods,
        )
        self.assertTrue(result["accepted"])
        self.assertEqual(result["vintage_match_mode"], "OMITS_FIRST_SERIES_INCEPTION_DATE")
        self.assertEqual(result["missing_from_readme"], ["2004-09-02"])
        self.assertEqual(result["extra_in_readme"], [])

    def test_alfred_readme_semantics_reject_changed_vintage_list_or_output_format(self):
        readme = """Series ID: WRESBAL
Output Format: Observations, Current Values
File Created: 2026-11-30 6:23 PM CST
Board of Governors of the Federal Reserve System (US)
H.4.1 Factors Affecting Reserve Balances
Reserve Balances with Federal Reserve Banks
Reserve Balances With Federal Reserve Banks: Week Average
Billions of Dollars 2020-01-01 2020-01-08
Frequency
Weekly, Ending Wednesday
Seasonal Adjustment
Not Seasonally Adjusted
Jan 1991 to date: Federal Reserve Board, H.4.1.
Vintage Dates Specified:
----------
2020-01-02
2020-01-16
----------
"""
        periods = [
            {"unit": "billions", "start": "2020-01-01", "end": "2020-01-08", "scale_to_millions": 1000}
        ]
        result = validate_alfred_readme(
            readme, ["2020-01-02", "2020-01-09"], periods
        )
        self.assertFalse(result["accepted"])
        self.assertFalse(result["checks"]["required_series_release_frequency_and_notes"])
        self.assertFalse(result["checks"]["vintage_list_matches_exactly_or_known_inception_omission"])

    def test_block_bootstrap_is_deterministic(self):
        values = [float((i % 9) - 4) for i in range(120)]
        first = block_bootstrap_ci(values, reps=300, block=4, seed=20261201)
        second = block_bootstrap_ci(values, reps=300, block=4, seed=20261201)
        self.assertEqual(first, second)
        self.assertLess(first[0], first[2])

    def test_bootstrap_rejects_short_sample(self):
        with self.assertRaisesRegex(ValueError, "insufficient values"):
            block_bootstrap_ci([1.0, 2.0], reps=10, block=4, seed=1)


if __name__ == "__main__":
    unittest.main()
