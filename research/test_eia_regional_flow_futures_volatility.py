from __future__ import annotations

import csv
import json
import math
import tempfile
import unittest
from datetime import date, timedelta
from pathlib import Path

import numpy as np

from research.eia_ngs_source_preflight import (
    REGIONAL_FEATURE_FIELDS,
    build_forecast_window_audit,
)
from research.eia_regional_flow_futures_volatility import (
    EXPECTED_SOURCE_HASHES,
    HYPOTHESIS_ID,
    run_experiment,
    add_har_features,
    build_feature_rows,
    build_full_target_windows,
    circular_block_bootstrap_ci,
    compare_metric_reproduction,
    determine_disposition,
    fetch_pinned_sources,
    fit_ols,
    metric_summary,
    recompute_persisted_forecast_metrics,
    sanitized_final_url,
    split_samples,
    write_csv,
    CSV_FIELDS,
)


def make_record(day: str, values: dict[str, float], source: str = "EIA-912") -> dict:
    return {
        "date": day,
        "row_index": 1,
        "source": source,
        "explanation": "Original EIA-912 estimate",
        "values": dict(values),
    }


def model_row(index: int) -> dict:
    transition = 45 <= index <= 50
    regime = (
        "2018_transition_2015_sample_first_release"
        if transition
        else ("2018_sample_first_release" if index >= 40 else "2015_sample_first_release")
    )
    flow = ((index * 7) % 23 - 11) / 100.0
    dispersion = ((index * 11) % 29 + 1) / 1000.0
    return {
        "target_window_index": index,
        "week_ending": (date(2015, 1, 2) + timedelta(days=7 * index)).isoformat(),
        "release_date": (date(2015, 1, 8) + timedelta(days=7 * index)).isoformat(),
        "sample_regime": regime,
        "release_month": index % 12 + 1,
        "har_logrv_lag1": math.sin(index * 0.13) + index * 0.0001,
        "har_logrv_mean4": math.cos(index * 0.11) + index * 0.0002,
        "har_logrv_mean13": math.sin(index * 0.07) - index * 0.0001,
        "aggregate_flow_rate": flow,
        "aggregate_flow_abs": abs(flow) + 0.001,
        "regional_flow_dispersion": dispersion,
        "target_log_realized_variance": (
            -4.0 + 0.2 * math.sin(index * 0.17) + 0.3 * dispersion + 0.4 * flow
        ),
        "realized_variance": math.exp(
            -4.0 + 0.2 * math.sin(index * 0.17) + 0.3 * dispersion + 0.4 * flow
        ),
        "target_log_returns": [0.01, -0.02, 0.015, 0.005, -0.01],
        "target_first_session": (date(2015, 1, 8) + timedelta(days=7 * index)).isoformat(),
        "target_last_session": (date(2015, 1, 14) + timedelta(days=7 * index)).isoformat(),
        "is_2018_sample": regime == "2018_sample_first_release",
        "is_2018_transition": transition,
        "growth_east": 0.01,
        "growth_midwest": 0.02,
        "growth_mountain": 0.03,
        "growth_pacific": 0.04,
        "growth_south_central": 0.05,
    }


class EIARegionalFlowFuturesVolatilityTests(unittest.TestCase):
    def test_feature_uses_consecutive_original_eia912_estimates(self):
        previous = {
            "east": 100.0, "midwest": 200.0, "mountain": 300.0,
            "pacific": 400.0, "south_central": 500.0,
        }
        current = {
            "east": 110.0, "midwest": 240.0, "mountain": 330.0,
            "pacific": 480.0, "south_central": 550.0,
        }
        window = {
            "week_ending": "2022-01-14",
            "release_date": "2022-01-20",
            "sample_regime": "2018_sample_first_release",
            "target_first_session": "2022-01-20",
            "target_last_session": "2022-01-26",
            "target_log_returns": [0.01, -0.02, 0.015, 0.005, -0.01],
            "realized_variance": sum(x * x for x in [0.01, -0.02, 0.015, 0.005, -0.01]),
        }
        rows = build_feature_rows(
            [
                make_record("2022-01-07", previous),
                make_record("2022-01-14", current),
            ],
            [window],
        )
        self.assertEqual(len(rows), 1)
        expected_growth = [0.1, 0.2, 0.1, 0.2, 0.1]
        self.assertAlmostEqual(
            rows[0]["regional_flow_dispersion"],
            float(np.std(expected_growth, ddof=0)),
        )
        self.assertAlmostEqual(rows[0]["aggregate_flow_rate"], 0.14)
        self.assertAlmostEqual(rows[0]["growth_midwest"], 0.2)
        self.assertEqual(rows[0]["release_month"], 1)
        self.assertTrue(rows[0]["is_2018_sample"])

    def test_feature_fails_closed_when_previous_week_is_missing(self):
        current = {field: 100.0 for field in REGIONAL_FEATURE_FIELDS}
        window = {
            "week_ending": "2022-01-14", "release_date": "2022-01-20",
            "sample_regime": "2018_sample_first_release",
            "target_first_session": "2022-01-20", "target_last_session": "2022-01-26",
            "target_log_returns": [0.01] * 5, "realized_variance": 0.0005,
        }
        with self.assertRaisesRegex(ValueError, "missing consecutive"):
            build_feature_rows([make_record("2022-01-14", current)], [window])

    def test_feature_fails_closed_on_nonpositive_prior_regional_stock(self):
        previous = {field: 100.0 for field in REGIONAL_FEATURE_FIELDS}
        previous["east"] = 0.0
        current = {field: 110.0 for field in REGIONAL_FEATURE_FIELDS}
        window = {
            "week_ending": "2022-01-14", "release_date": "2022-01-20",
            "sample_regime": "2018_sample_first_release",
            "target_first_session": "2022-01-20", "target_last_session": "2022-01-26",
            "target_log_returns": [0.01] * 5, "realized_variance": 0.0005,
        }
        with self.assertRaisesRegex(ValueError, "invalid current/prior"):
            build_feature_rows(
                [make_record("2022-01-07", previous), make_record("2022-01-14", current)],
                [window],
            )

    def test_non_eia912_rows_cannot_enter_feature_panel(self):
        values = {field: 100.0 for field in REGIONAL_FEATURE_FIELDS}
        window = {
            "week_ending": "2022-01-14", "release_date": "2022-01-20",
            "sample_regime": "2018_sample_first_release",
            "target_first_session": "2022-01-20", "target_last_session": "2022-01-26",
            "target_log_returns": [0.01] * 5, "realized_variance": 0.0005,
        }
        with self.assertRaisesRegex(ValueError, "non-EIA-912"):
            build_feature_rows(
                [
                    make_record("2022-01-07", values),
                    make_record("2022-01-14", values, source="current-history"),
                ],
                [window],
            )

    def test_full_target_window_builder_matches_frozen_reference_audit(self):
        weeks = ["2022-02-25", "2022-03-04", "2022-03-11"]
        records = [
            make_record(day, {field: 100.0 + index for field in REGIONAL_FEATURE_FIELDS})
            for index, day in enumerate(weeks)
        ]
        first = date(2022, 3, 2)
        last = date(2022, 3, 23)
        prices = []
        cursor = first
        index = 0
        while cursor <= last:
            if cursor.weekday() < 5:
                prices.append({"date": cursor.isoformat(), "value": 3.0 + index * 0.01})
                index += 1
            cursor += timedelta(days=1)
        reference = build_forecast_window_audit(records, prices)
        full, summary = build_full_target_windows(records, prices)
        self.assertEqual(len(full), 3)
        self.assertEqual(summary["complete_forecast_window_count"], 3)
        self.assertEqual(
            summary["forecast_window_sha256"],
            reference["forecast_window_sha256"],
        )
        self.assertEqual(
            [len(row["target_log_returns"]) for row in full],
            [5, 5, 5],
        )

    def test_har_warmup_uses_transition_market_returns_as_lag_history(self):
        rows = []
        for index in range(15):
            row = model_row(index)
            row["target_log_realized_variance"] = float(index + 1)
            if index == 12:
                row["sample_regime"] = "2018_transition_2015_sample_first_release"
            rows.append(row)
        model_rows, warmup = add_har_features(rows)
        self.assertEqual(len(warmup), 13)
        self.assertEqual(len(model_rows), 2)
        first = model_rows[0]
        self.assertEqual(first["target_window_index"], 13)
        self.assertEqual(first["har_logrv_lag1"], 13.0)
        self.assertAlmostEqual(first["har_logrv_mean4"], 11.5)
        self.assertAlmostEqual(first["har_logrv_mean13"], 7.0)

    def test_chronological_split_purges_five_rows_at_each_boundary(self):
        rows = [model_row(index) for index in range(100)]
        split = split_samples(rows)
        self.assertEqual(len(split["train"]), 55)
        self.assertEqual(len(split["validation"]), 15)
        self.assertEqual(len(split["test"]), 20)
        self.assertEqual(len(split["purged"]), 10)
        self.assertEqual(
            sum(item["reason"] == "TRAIN_VALIDATION_BOUNDARY_PURGE" for item in split["purged"]),
            5,
        )
        self.assertEqual(
            sum(item["reason"] == "VALIDATION_TEST_BOUNDARY_PURGE" for item in split["purged"]),
            5,
        )
        self.assertEqual(split["boundaries"]["purge_windows_per_boundary"], 5)

    def test_ols_scales_continuous_predictors_using_training_rows_only(self):
        rows = [model_row(index) for index in range(120)]
        train = rows[:96]
        model = fit_ols(train, include_dispersion=True, include_transition=True)
        expected = float(np.mean([row["regional_flow_dispersion"] for row in train]))
        all_rows_mean = float(np.mean([row["regional_flow_dispersion"] for row in rows]))
        self.assertAlmostEqual(model["means"]["regional_flow_dispersion"], expected)
        self.assertNotAlmostEqual(model["means"]["regional_flow_dispersion"], all_rows_mean, places=10)
        self.assertIn("transition_2018", model["feature_names"])
        self.assertEqual(model["rank"], len(model["feature_names"]))
        self.assertTrue(math.isfinite(model["condition_number"]))

    def test_circular_block_bootstrap_is_reproducible(self):
        values = [float(index - 12) / 10.0 for index in range(24)]
        first = circular_block_bootstrap_ci(values, reps=500, block=4, seed=77)
        second = circular_block_bootstrap_ci(values, reps=500, block=4, seed=77)
        self.assertEqual(first, second)
        self.assertLessEqual(first[0], first[2])

    def test_source_hash_gate_rejects_changed_provider_payload(self):
        first_key = next(iter(EXPECTED_SOURCE_HASHES))
        def fake_fetch(url):
            return 200, b"changed", "https://example.invalid/signed?secret=redacted", {"content-type": "application/octet-stream"}
        with self.assertRaisesRegex(ValueError, "changed since the frozen preflight"):
            fetch_pinned_sources(fake_fetch)

    def test_signed_redirect_query_is_not_persisted(self):
        value = "https://example.invalid/path/file.xls?Policy=secret&Signature=secret"
        self.assertEqual(
            sanitized_final_url(value),
            "https://example.invalid/path/file.xls",
        )

    def test_persisted_forecast_metrics_and_target_variance_are_reproducible(self):
        rows = []
        for variant in ("primary", "transition_sensitivity"):
            for split in ("train", "validation", "test"):
                for index in range(8):
                    actual = -4.0 + index * 0.03
                    rv = math.exp(actual)
                    log_returns = [math.sqrt(rv), 0.0, 0.0, 0.0, 0.0]
                    rows.append({
                        "variant": variant,
                        "split": split,
                        "target_log_realized_variance": actual,
                        "realized_variance": rv,
                        "target_log_returns": log_returns,
                        "baseline_prediction": actual - 0.02,
                        "augmented_prediction": actual - 0.01,
                    })
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "forecast_rows.csv"
            write_csv(path, rows, CSV_FIELDS)
            reproduced = recompute_persisted_forecast_metrics(path)
        self.assertEqual(reproduced["forecast_row_count"], len(rows))
        self.assertEqual(
            reproduced["primary"]["test"]["baseline"]["observations"],
            8,
        )
        self.assertEqual(
            reproduced["transition_sensitivity"]["validation"]["augmented"]["observations"],
            8,
        )
        self.assertEqual(len(reproduced["primary_test_bootstrap_95pct"]), 3)

    def test_frozen_disposition_requires_every_support_criterion(self):
        primary = {
            "sample_counts": {"total_after_purge": 230},
            "metrics": {
                "validation": {"rmse_improvement_percent": 1.5},
                "test": {"rmse_improvement_percent": 1.2},
            },
            "standardized_regional_dispersion_coefficient": 0.2,
            "paired_test_squared_error_reduction_bootstrap_95pct": {"lower": 0.0001},
        }
        sensitivity = {
            "standardized_regional_dispersion_coefficient": 0.1,
            "metrics": {"test": {"rmse_improvement_percent": 0.2}},
        }
        disposition, criteria = determine_disposition(primary, sensitivity)
        self.assertEqual(disposition, "SUPPORTED FORECASTING EVIDENCE (PROVISIONAL)")
        self.assertTrue(all(criteria.values()))
        sensitivity["metrics"]["test"]["rmse_improvement_percent"] = -0.1
        disposition, criteria = determine_disposition(primary, sensitivity)
        self.assertIn("INCONCLUSIVE", disposition)
        self.assertFalse(criteria["transition_sensitivity_coefficient_and_test_improvement_positive"])

    def test_negative_test_improvement_is_rejected_under_frozen_rule(self):
        primary = {
            "sample_counts": {"total_after_purge": 230},
            "metrics": {
                "validation": {"rmse_improvement_percent": 2.0},
                "test": {"rmse_improvement_percent": -0.1},
            },
            "standardized_regional_dispersion_coefficient": 0.2,
            "paired_test_squared_error_reduction_bootstrap_95pct": {"lower": -0.1},
        }
        sensitivity = {
            "standardized_regional_dispersion_coefficient": 0.1,
            "metrics": {"test": {"rmse_improvement_percent": 0.1}},
        }
        disposition, _ = determine_disposition(primary, sensitivity)
        self.assertIn("REJECTED", disposition)


    def test_closed_hypothesis_fails_before_source_fetch(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            research = root / "research"
            research.mkdir()
            closure = research / f"CLOSED-{HYPOTHESIS_ID}.md"
            closure.write_text("Status: CLOSED — REJECTED\\n", encoding="utf-8")
            fetch_calls = []

            def forbidden_fetch(*args, **kwargs):
                fetch_calls.append((args, kwargs))
                raise AssertionError("closed hypothesis must fail before source retrieval")

            result = run_experiment(
                root / "out",
                run_id="closed-hypothesis-test",
                source_sha="test-source-sha",
                repo_root=root,
                fetcher=forbidden_fetch,
            )
            self.assertEqual(result["execution_status"], "ERROR")
            self.assertEqual(result["backtest_status"], "NOT_COMPLETED")
            self.assertTrue(any("HYPOTHESIS_CLOSED" in error for error in result["errors"]))
            self.assertEqual(fetch_calls, [])

    def test_closed_hypothesis_has_no_active_empirical_workflow(self):
        root = Path(__file__).resolve().parents[1]
        closure = root / "research" / f"CLOSED-{HYPOTHESIS_ID}.md"
        workflow = root / ".github" / "workflows" / "eia-regional-flow-futures-volatility.yml"
        self.assertTrue(closure.is_file())
        self.assertIn("CLOSED — REJECTED", closure.read_text(encoding="utf-8"))
        self.assertFalse(workflow.exists())


if __name__ == "__main__":
    unittest.main()
