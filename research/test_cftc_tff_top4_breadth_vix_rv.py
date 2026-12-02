import unittest
from datetime import date, timedelta

import numpy as np

from research.cftc_tff_top4_breadth_vix_rv import (
    block_bootstrap_ci,
    build_breadth_features,
    build_samples,
    fit_ols,
    git_blob_sha,
    predict,
    split_samples,
)


def panel_row(day, code, long_value, short_value):
    return {
        "date": day.isoformat(),
        "code": code,
        "name": f"Market {code}",
        "market_code": code[:2],
        "commodity_code": code[:3],
        "oi": 1000.0,
        "traders_total": 10.0,
        "long": float(long_value),
        "short": float(short_value),
    }


class CFTCTFFTop4BreadthVIXTests(unittest.TestCase):
    def test_git_blob_sha_matches_git_object_convention(self):
        self.assertEqual(len(git_blob_sha(b"research")), 40)

    def test_breadth_uses_only_the_previous_156_valid_reports(self):
        rows = []
        start = date(2019, 6, 4)
        for market in range(10):
            code = f"{market:03d}01"
            for index in range(158):
                day = start + timedelta(days=7 * index)
                if index < 156:
                    long_value, short_value = 50.0, 40.0
                elif index == 156:
                    long_value, short_value = 60.0, 40.0
                else:
                    long_value, short_value = 50.0, 40.0
                rows.append(panel_row(day, code, long_value, short_value))
        features, market_rows, summary = build_breadth_features(rows)
        first = (start + timedelta(days=7 * 156)).isoformat()
        second = (start + timedelta(days=7 * 157)).isoformat()
        self.assertEqual(features[first]["mature_market_count"], 10)
        self.assertEqual(features[first]["extreme_market_count"], 10)
        self.assertEqual(features[first]["breadth_fraction"], 1.0)
        self.assertEqual(features[second]["extreme_market_count"], 0)
        self.assertEqual(features[second]["breadth_fraction"], 0.0)
        self.assertEqual(summary["mature_report_dates"], 2)
        self.assertEqual(len(market_rows), 20)

    def test_nine_mature_markets_do_not_form_a_feature(self):
        rows = []
        start = date(2019, 6, 4)
        for market in range(9):
            code = f"{market:03d}01"
            for index in range(157):
                rows.append(panel_row(start + timedelta(days=7 * index), code, 50.0, 40.0))
        features, _, _ = build_breadth_features(rows)
        self.assertEqual(features, {})

    def test_build_samples_applies_eight_day_lag_and_five_forward_returns(self):
        start = date(2019, 12, 1)
        vix = []
        for index in range(80):
            day = start + timedelta(days=index)
            close = 20.0 + 0.05 * index + (0.2 if index % 3 == 0 else 0.0)
            vix.append((day.isoformat(), close))
        features = {
            "2020-01-01": {
                "mature_market_count": 30,
                "extreme_market_count": 6,
                "breadth_fraction": 0.2,
            }
        }
        samples, feature_rows, excluded = build_samples(features, vix)
        self.assertEqual(len(samples), 1)
        sample = samples[0]
        self.assertEqual(sample["assumed_available_after"], "2020-01-09")
        self.assertEqual(sample["baseline_cutoff_date"], "2020-01-09")
        self.assertEqual(sample["target_start_date"], "2020-01-10")
        self.assertEqual(sample["target_end_date"], "2020-01-14")
        self.assertEqual(len(sample["target_dates"]), 5)
        self.assertEqual(len(sample["x_baseline"]), 3)
        self.assertEqual(len(sample["x_augmented"]), 4)
        self.assertEqual(len(feature_rows), 1)
        self.assertEqual(excluded, [])

    def test_overlapping_target_window_is_excluded(self):
        start = date(2019, 12, 1)
        vix = []
        for index in range(100):
            day = start + timedelta(days=index)
            close = 20.0 + 0.02 * index + (0.1 if index % 4 == 0 else 0.0)
            vix.append((day.isoformat(), close))
        features = {
            "2020-01-01": {"mature_market_count": 30, "extreme_market_count": 5, "breadth_fraction": 5 / 30},
            "2020-01-02": {"mature_market_count": 30, "extreme_market_count": 7, "breadth_fraction": 7 / 30},
        }
        samples, _, excluded = build_samples(features, vix)
        self.assertEqual(len(samples), 1)
        self.assertEqual(excluded[0]["reason"], "OVERLAPPING_TARGET_WINDOW")

    def test_chronological_split_purges_one_observation_at_each_boundary(self):
        samples = [{"report_date": (date(2019, 6, 4) + timedelta(days=7 * i)).isoformat()} for i in range(400)]
        split = split_samples(samples)
        self.assertEqual(len(split["purged"]), 2)
        self.assertEqual(len(split["train"]), 239)
        self.assertEqual(len(split["validation"]), 79)
        self.assertEqual(len(split["test"]), 80)

    def test_498_origin_split_matches_preregistered_counts(self):
        samples = [{"report_date": (date(2018, 1, 2) + timedelta(days=7 * i)).isoformat()} for i in range(498)]
        split = split_samples(samples)
        self.assertEqual(len(split["train"]), 297)
        self.assertEqual(len(split["validation"]), 99)
        self.assertEqual(len(split["test"]), 100)
        self.assertEqual(len(split["purged"]), 2)

    def test_ols_recovers_known_augmented_linear_relationship(self):
        rows = []
        for index in range(300):
            x1 = float(index) / 17.0
            x2 = float((index * 7) % 31) / 13.0
            x3 = float((index * 11) % 37) / 19.0
            x4 = float((index * 5) % 23) / 11.0
            y = 0.4 + 0.7 * x1 - 0.3 * x2 + 0.2 * x3 + 1.2 * x4
            rows.append({"x_augmented": [x1, x2, x3, x4], "y": y})
        model = fit_ols(rows, "x_augmented")
        prediction = predict(model, rows, "x_augmented")
        actual = np.asarray([row["y"] for row in rows])
        self.assertLess(float(np.max(np.abs(prediction - actual))), 1e-8)
        self.assertGreater(float(model["beta"][-1]), 0.0)

    def test_ols_rejects_constant_predictor(self):
        rows = [{"x": [1.0, 2.0], "y": float(i)} for i in range(20)]
        with self.assertRaisesRegex(ValueError, "constant"):
            fit_ols(rows, "x")

    def test_block_bootstrap_is_deterministic(self):
        values = [float((index % 9) - 4) for index in range(120)]
        first = block_bootstrap_ci(values, reps=300, block=4, seed=20261202)
        second = block_bootstrap_ci(values, reps=300, block=4, seed=20261202)
        self.assertEqual(first, second)
        self.assertLess(first[0], first[2])

    def test_block_bootstrap_rejects_short_sample(self):
        with self.assertRaisesRegex(ValueError, "insufficient values"):
            block_bootstrap_ci([1.0, 2.0], reps=10, block=4, seed=1)


if __name__ == "__main__":
    unittest.main()
