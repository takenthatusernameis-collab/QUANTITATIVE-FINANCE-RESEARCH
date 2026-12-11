import json
import unittest
from pathlib import Path

class ResultContract(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.result = json.loads(Path("results.json").read_text())

    def test_pinned_source_and_eligibility(self):
        self.assertEqual(self.result["source"]["zip_sha256"], "eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de")
        self.assertEqual(self.result["source"]["eligible_contracts"], 1167)
        self.assertEqual(self.result["source"]["source_acceptance"], "NOT_ESTABLISHED")

    def test_frozen_disposition_and_uncertainty(self):
        self.assertEqual(self.result["disposition"], "TEST_COMPLETED_INCONCLUSIVE")
        lo, hi = self.result["results"]["bootstrap_95_ci"]
        self.assertLess(lo, 0)
        self.assertGreater(hi, 0)
        self.assertGreater(self.result["results"]["augmented_minus_baseline"], 0)

    def test_all_categories_and_quotes_retained(self):
        self.assertEqual(set(self.result["universe"]["categories"]), {"crypto", "equity", "commodity", "fx", "unclassified"})
        self.assertEqual(set(self.result["universe"]["quote_denominations"]), {"USDT", "USDC", "USD1", "USD"})

if __name__ == "__main__":
    unittest.main()
