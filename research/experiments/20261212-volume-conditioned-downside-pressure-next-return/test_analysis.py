import json, unittest
from pathlib import Path
class ResultTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.r=json.loads(Path(__file__).with_name('results.json').read_text())
  cls.i=json.loads(Path(__file__).with_name('independent_reproduction.json').read_text())
 def test_archive_and_universe(self):
  self.assertEqual(self.r['source']['archive_sha256'],'eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de')
  self.assertEqual(self.r['source']['eligible_symbols'],1167)
  self.assertEqual(sum(self.r['universe']['category_membership'].values()),1167)
 def test_all_categories_preserved(self):
  self.assertEqual(self.r['universe']['category_membership'],{'commodity':22,'crypto':776,'equity':162,'fx':6,'unclassified':201})
  self.assertEqual(sum(self.r['universe']['quote_membership'].values()),1167)
 def test_sample_reconciles(self):
  for k in ('training_rows','training_symbols','oos_rows','oos_symbols','oos_dates'):
   self.assertEqual(self.r['sample'][k],self.i[k])
 def test_primary_independent_metrics(self):
  self.assertAlmostEqual(self.r['model']['baseline_date_first_mse'],self.i['baseline_mse'],places=12)
  self.assertAlmostEqual(self.r['model']['augmented_date_first_mse'],self.i['augmented_mse'],places=12)
  self.assertAlmostEqual(self.r['model']['augmented_minus_baseline_mse'],self.i['delta'],places=12)
  for a,b in zip(self.r['model']['block_bootstrap_95_ci'],self.i['ci95']): self.assertAlmostEqual(a,b,places=12)
 def test_disposition_and_scope(self):
  self.assertEqual(self.r['disposition'],'TEST_COMPLETED_INCONCLUSIVE')
  self.assertEqual(self.r['claim_class'],'forecast_only_not_trading_alpha')
if __name__=='__main__': unittest.main()
