import unittest
from datetime import date, timedelta

import numpy as np

from research.ofr_collateral_wedge_sofr_dispersion import (
    build_forecast_rows,
    build_forecast_rows_with_exclusions,
    evaluate_support,
    fit_ols,
    git_blob_sha,
    moving_block_bootstrap_ci,
    predict_ols,
    split_indices,
)


def business_dates(start: date, count: int) -> list[date]:
    result = []
    current = start
    while len(result) < count:
        if current.weekday() < 5:
            result.append(current)
        current += timedelta(days=1)
    return result


class OFRCollateralWedgeForecastTests(unittest.TestCase):
    def make_panel(self, count=120):
        calendar = business_dates(date(2018, 4, 2), count)
        agency = {day: 4.20 + 0.02 * np.sin(i / 8) for i, day in enumerate(calendar)}
        treasury = {day: 4.00 + 0.01 * np.cos(i / 9) for i, day in enumerate(calendar)}
        sofr = {
            day: {"tail_dispersion": 0.20 + 0.03 * np.sin(i / 6)}
            for i, day in enumerate(calendar)
        }
        return calendar, agency, treasury, sofr

    def test_exact_two_business_day_availability_and_forward_target_alignment(self):
        calendar, agency, treasury, sofr = self.make_panel()
        rows = build_forecast_rows(agency, treasury, sofr)
        row = next(item for item in rows if item["repo_observation_date"] == calendar[30].isoformat())
        self.assertEqual(row["feature_available_date"], calendar[32].isoformat())
        self.assertEqual(row["baseline_latest_effective_date"], calendar[31].isoformat())
        self.assertEqual(row["target_first_effective_date"], calendar[33].isoformat())
        self.assertEqual(row["target_last_effective_date"], calendar[37].isoformat())
        self.assertAlmostEqual(row["collateral_rate_wedge_pp"], agency[calendar[30]] - treasury[calendar[30]])

    def test_missing_baseline_and_target_values_are_excluded_with_reasons(self):
        calendar, agency, treasury, sofr = self.make_panel()
        sofr[calendar[40]]["tail_dispersion"] = None
        rows, exclusions = build_forecast_rows_with_exclusions(agency, treasury, sofr)
        included = {r["repo_observation_date"] for r in rows}
        excluded = {item["repo_observation_date"]: item["reason"] for item in exclusions}
        self.assertNotIn(calendar[39].isoformat(), included)
        self.assertNotIn(calendar[37].isoformat(), included)
        self.assertEqual(excluded[calendar[39].isoformat()], "missing_baseline_sofr_percentile")
        self.assertEqual(excluded[calendar[37].isoformat()], "missing_future_sofr_percentile_target")

    def test_rows_are_strictly_chronological(self):
        calendar, agency, treasury, sofr = self.make_panel()
        rows = build_forecast_rows(agency, treasury, sofr)
        dates = [row["feature_available_date"] for row in rows]
        self.assertEqual(dates, sorted(dates))
        self.assertEqual(len(dates), len(set(dates)))

    def test_chronological_splits_purge_five_rows_before_validation_and_test(self):
        splits = split_indices(100)
        self.assertEqual((splits["train"][0], splits["train"][-1], len(splits["train"])), (0, 54, 55))
        self.assertEqual((splits["validation"][0], splits["validation"][-1], len(splits["validation"])), (60, 74, 15))
        self.assertEqual((splits["test"][0], splits["test"][-1], len(splits["test"])), (80, 99, 20))
        self.assertEqual(set(splits["train"]) & set(splits["validation"]), set())
        self.assertEqual(set(splits["validation"]) & set(splits["test"]), set())

    def test_ols_uses_training_only_standardization_and_predicts(self):
        rng = np.random.default_rng(42)
        x = rng.normal(size=(500, 4))
        y = 1.0 + 0.4*x[:, 0] - 0.2*x[:, 1] + 0.3*x[:, 2] + 0.2*x[:, 3] + rng.normal(0, 0.1, 500)
        model = fit_ols(x[:350], y[:350])
        np.testing.assert_allclose(model["means"], x[:350].mean(axis=0))
        np.testing.assert_allclose(model["scales"], x[:350].std(axis=0, ddof=0))
        self.assertEqual(predict_ols(model, x[350:]).shape, (150,))

    def test_ols_fails_closed_on_constant_predictor(self):
        x = np.column_stack([np.ones(100), np.arange(100)])
        with self.assertRaisesRegex(ValueError, "constant predictor"):
            fit_ols(x, np.arange(100))

    def test_moving_block_bootstrap_is_deterministic(self):
        values = np.linspace(-0.02, 0.03, 200)
        first = moving_block_bootstrap_ci(values)
        second = moving_block_bootstrap_ci(values)
        self.assertEqual(first, second)
        self.assertLess(first[0], first[1])

    def test_support_requires_all_frozen_criteria(self):
        passed = evaluate_support(0.02, 0.03, 0.001, 0.10)
        self.assertTrue(all(passed.values()))
        failed = evaluate_support(0.02, 0.03, -0.001, 0.10)
        self.assertFalse(all(failed.values()))
        failed_sign = evaluate_support(0.02, 0.03, 0.001, -0.01)
        self.assertFalse(all(failed_sign.values()))

    def test_git_blob_sha_matches_known_empty_blob(self):
        self.assertEqual(git_blob_sha(b""), "e69de29bb2d1d6434b8b29ae775ad8c2e48c5391")


if __name__ == "__main__":
    unittest.main()
