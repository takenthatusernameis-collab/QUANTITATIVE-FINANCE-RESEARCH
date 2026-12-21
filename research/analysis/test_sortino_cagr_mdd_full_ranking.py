import json
import math
import unittest
from pathlib import Path
from build_sortino_cagr_mdd_full_ranking import SOURCES, cagr_mdd_evidence_eligible, cagr_mdd_ratio, repository_sortino_eligible

class CagrMddRankingTests(unittest.TestCase):

    def test_baseline_grid_hash_matches_committed_results_manifest(self):
        repo_root = Path(__file__).resolve().parents[2]
        manifest_path = repo_root / "research/experiments/20261218-sortino-spread-matrix/RESULTS.json"
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        expected = manifest["output_inventory"]["GRID_RESULTS.csv.gz"]["sha256"]
        self.assertEqual(SOURCES[0][1], expected)

    def test_normal_ratio(self):
        ratio, reason = cagr_mdd_ratio(0.80, -0.25)
        self.assertAlmostEqual(ratio, 3.2)
        self.assertIsNone(reason)
    def test_zero_drawdown_positive_growth(self):
        ratio, reason = cagr_mdd_ratio(0.25, 0.0)
        self.assertTrue(math.isinf(ratio))
        self.assertGreater(ratio, 0)
        self.assertIsNone(reason)
    def test_zero_over_zero_unrankable(self):
        self.assertEqual(cagr_mdd_ratio(0.0, 0.0), (None, "zero_drawdown_with_nonpositive_cagr"))
    def test_negative_growth(self):
        ratio, reason = cagr_mdd_ratio(-0.5, -1.0)
        self.assertAlmostEqual(ratio, -0.5)
        self.assertIsNone(reason)
    def test_invalid_metrics(self):
        self.assertEqual(cagr_mdd_ratio(None, -0.2)[1], "missing_or_nonfinite_cagr")
        self.assertEqual(cagr_mdd_ratio(0.2, None)[1], "missing_or_nonfinite_max_drawdown")
        self.assertEqual(cagr_mdd_ratio(0.2, 0.1)[1], "positive_max_drawdown_invalid")
    def test_metric_specific_evidence_gate(self):
        self.assertTrue(cagr_mdd_evidence_eligible("COMPUTED", 1800, 7, True))
        self.assertTrue(cagr_mdd_evidence_eligible("COMPUTED_PARTIAL", 365, 3, True))
        self.assertFalse(cagr_mdd_evidence_eligible("NAV_EXHAUSTED", 1800, 7, True))
        self.assertFalse(cagr_mdd_evidence_eligible("COMPUTED", 364, 7, True))
        self.assertFalse(cagr_mdd_evidence_eligible("COMPUTED", 1800, 2, True))
        self.assertFalse(cagr_mdd_evidence_eligible("COMPUTED", 1800, 7, False))
    def test_repository_gate_also_needs_sortino(self):
        self.assertTrue(repository_sortino_eligible("COMPUTED", 1800, 7, 2.0))
        self.assertFalse(repository_sortino_eligible("COMPUTED", 1800, 7, None))
        self.assertFalse(repository_sortino_eligible("NAV_EXHAUSTED", 1800, 7, 2.0))

if __name__ == "__main__": unittest.main()
