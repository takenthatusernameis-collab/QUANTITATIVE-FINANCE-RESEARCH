import unittest

import numpy as np

from research.sofr_volume_basis_forecast import (
    BOOTSTRAP_REPS,
    CANDIDATE_ID if False else HYPOTHESIS_ID,
    SOURCE_MANIFEST_PATH,
    chronological_split,
    circular_block_bootstrap_ci,
    evaluate_origins,
    feature_matrix,
    fit_ols,
    synthetic_implementation_check,
    synthetic_origins,
    validate_source_manifest,
    validate_split_nonoverlap,
)


class SOFRVolumeBasisForecastTests(unittest.TestCase):
    def test_fixed_chronological_split_counts_and_purges(self):
        split = chronological_split(406)
        self.assertEqual(len(split["train"]), 243)
        self.assertEqual(len(split["validation"]), 80)
        self.assertEqual(len(split["test"]), 81)
        self.assertEqual(split["purged_indices"], [243, 324])

    def test_split_rejects_insufficient_sample(self):
        with self.assertRaisesRegex(ValueError, "insufficient origins"):
            chronological_split(250)

    def test_train_only_standardization_is_frozen_for_evaluation(self):
        train_x = np.asarray([[1.0, 2.0], [2.0, 4.0], [3.0, 6.0], [4.0, 8.0]])
        train_y = np.asarray([1.0, 2.0, 3.0, 4.0])
        eval_x = np.asarray([[1000.0, -1000.0]])
        fit = fit_ols(train_x, train_y, {"validation": eval_x})
        np.testing.assert_allclose(fit["means"], train_x.mean(axis=0))
        np.testing.assert_allclose(fit["scales"], train_x.std(axis=0, ddof=0))
        self.assertGreater(abs(fit["predictions"]["validation"][0]), 1.0)

    def test_ols_recovers_positive_standardized_volume_coefficient(self):
        rng = np.random.default_rng(20261202)
        x = rng.normal(size=(500, 4))
        y = 0.2 * x[:, 0] + 0.1 * x[:, 1] + 0.05 * x[:, 2] + 0.8 * x[:, 3] + rng.normal(0, 0.05, 500)
        fit = fit_ols(x[:350], y[:350], {"test": x[350:]})
        self.assertGreater(fit["coefficients"][-1], 0)
        self.assertEqual(fit["rank"], 5)

    def test_bootstrap_is_reproducible_and_returns_interval(self):
        values = np.linspace(-0.02, 0.03, 81)
        a = circular_block_bootstrap_ci(values)
        b = circular_block_bootstrap_ci(values)
        self.assertEqual(a, b)
        self.assertEqual(a["replications"], BOOTSTRAP_REPS)
        self.assertLessEqual(a["ci_95_lower"], a["ci_95_upper"])

    def test_source_manifest_requires_exact_raw_hashes(self):
        manifest = {
            "candidate_id": "QFR-2026-12-02-NYFED-SOFR-VOLUME-ANOMALY-EFFR-SOFR-BASIS-RV-01",
            "source_acceptance": "PROVISIONAL_ACCEPTED",
            "execution_status": "COMPLETED",
            "sources": {
                "sofr": {"sha256": "a" * 64},
                "effr": {"sha256": "b" * 64},
            },
        }
        result = validate_source_manifest(manifest, "a" * 64, "b" * 64)
        self.assertTrue(result["matched"])
        with self.assertRaisesRegex(ValueError, "SOFR raw response"):
            validate_source_manifest(manifest, "c" * 64, "b" * 64)
        with self.assertRaisesRegex(ValueError, "EFFR raw response"):
            validate_source_manifest(manifest, "a" * 64, "d" * 64)

    def test_target_intervals_are_disjoint_across_purged_partitions(self):
        origins = synthetic_origins()
        split = chronological_split(len(origins))
        overlap = validate_split_nonoverlap(origins, split)
        self.assertEqual(overlap, {
            "train_validation": 0,
            "train_test": 0,
            "validation_test": 0,
        })

    def test_feature_matrix_uses_frozen_log_transforms(self):
        origins = [{
            "baseline_rv1_bps2": 1.0,
            "baseline_rv5_bps2": 5.0,
            "baseline_rv22_bps2": 22.0,
            "volume_anomaly_abs_log": 0.25,
            "future_basis_rv5_bps2": 4.0,
        }]
        base, augmented_y = feature_matrix(origins)
        self.assertEqual(base.shape, (1, 3))
        self.assertEqual(augmented_y.shape, (1, 5))
        self.assertAlmostEqual(base[0, 0], np.log1p(1.0))
        self.assertAlmostEqual(base[0, 1], np.log1p(1.0))
        self.assertAlmostEqual(base[0, 2], np.log1p(1.0))
        self.assertAlmostEqual(augmented_y[0, 3], 0.25)
        self.assertAlmostEqual(augmented_y[0, 4], np.log1p(4.0))

    def test_synthetic_end_to_end_implementation_acceptance(self):
        result = synthetic_implementation_check()
        self.assertEqual(result["implementation_status"], "ACCEPTED")
        self.assertEqual(result["split_counts"], {
            "train": 243, "validation": 80, "test": 81
        })

    def test_empirical_evaluation_reports_no_cross_partition_target_overlap(self):
        result = evaluate_origins(synthetic_origins())
        self.assertEqual(result["sample"]["total_nonoverlapping_origins"], 406)
        self.assertEqual(result["sample"]["target_interval_overlap_counts"], {
            "train_validation": 0, "train_test": 0, "validation_test": 0
        })
        self.assertIn(result["empirical_disposition"], {
            "PROVISIONAL_FORECAST_PROMOTION", "INCONCLUSIVE", "NO_GO"
        })


if __name__ == "__main__":
    unittest.main()
