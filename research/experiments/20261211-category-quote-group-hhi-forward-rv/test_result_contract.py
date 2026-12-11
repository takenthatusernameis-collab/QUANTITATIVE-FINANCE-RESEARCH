import json, unittest
from pathlib import Path
class ResultContract(unittest.TestCase):
    def test_pinned_source_and_disposition(self):
        r=json.loads(Path("results.json").read_text())
        self.assertEqual(r["source"]["zip_sha256"],"eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de")
        self.assertEqual(r["source"]["eligible_contracts"],1167)
        self.assertEqual(r["disposition"],"TEST_COMPLETED_INCONCLUSIVE")
    def test_oos_claim_is_not_alpha(self):
        r=json.loads(Path("results.json").read_text())
        self.assertLess(r["results"]["augmented_mean_date_group_qlike"],1)
        lo,hi=r["results"]["bootstrap_95_ci"]
        self.assertLess(lo,0); self.assertGreater(hi,0)
    def test_all_categories_retained(self):
        r=json.loads(Path("results.json").read_text())
        self.assertEqual(set(r["universe"]["categories"]),{"crypto","equity","commodity","fx","unclassified"})
if __name__=="__main__": unittest.main()
