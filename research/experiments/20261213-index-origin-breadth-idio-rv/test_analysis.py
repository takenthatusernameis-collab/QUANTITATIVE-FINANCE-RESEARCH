#!/usr/bin/env python3
"""Deterministic contract checks for the 2026-12-13 indexOrigin study."""
import json, hashlib, zipfile, csv, io, unittest
ARCHIVE="mexc-48133793141.zip"
SHA="eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de"
class TestIndexOriginStudy(unittest.TestCase):
 def test_archive_hash_and_crc(self):
  with open(ARCHIVE,"rb") as f: self.assertEqual(hashlib.sha256(f.read()).hexdigest(),SHA)
  with zipfile.ZipFile(ARCHIVE) as z: self.assertIsNone(z.testzip())
 def test_membership_and_type_labels(self):
  with zipfile.ZipFile(ARCHIVE) as z:
   rows=json.loads(z.read("raw/contract_detail.json"))["data"]
  eligible=[r for r in rows if int(r.get("futureType") or 0)==1 and int(r.get("positionOpenType") or 0) in (2,3) and int(r.get("state") or 0)==0 and r.get("apiAllowed") is not False and r.get("symbol")]
  self.assertEqual(len(eligible),1167)
  self.assertEqual(sum(str(r.get("typeLabel"))=="0" for r in eligible),758)
  self.assertEqual(sum(str(r.get("typeLabel"))=="2" for r in eligible),404)
 def test_result_is_inconclusive(self):
  with open("results.json") as f: r=json.load(f)
  self.assertEqual(r["disposition"],"TEST_COMPLETED_INCONCLUSIVE")
  self.assertEqual(r["model_ready_symbols"],1100)
  self.assertLess(r["coefficient"],0)
  self.assertGreater(r["full_sample_stratified_permutation_p"],0.05)
  self.assertEqual(r["source_acceptance"],"NOT_ESTABLISHED")
  self.assertEqual(r["historical_universe_acceptance"],"NOT_ESTABLISHED")
if __name__=="__main__": unittest.main()
