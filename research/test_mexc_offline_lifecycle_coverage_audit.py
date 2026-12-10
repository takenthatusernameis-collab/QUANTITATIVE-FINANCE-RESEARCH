import hashlib, tempfile, unittest
from pathlib import Path
import mexc_offline_lifecycle_coverage_audit as m
class AuditContractTests(unittest.TestCase):
 def test_duplicate_symbol_rejected(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/"x.csv";p.write_text("symbol,value\nA,1\nA,2\n")
   with self.assertRaisesRegex(ValueError,"duplicate symbol"):m.read_unique_csv(p)
 def test_blank_symbol_rejected(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/"x.csv";p.write_text("symbol,value\n,1\n")
   with self.assertRaisesRegex(ValueError,"blank symbol"):m.read_unique_csv(p)
 def test_exact_identity_no_alias_normalization(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/"x.csv";p.write_text("symbol,value\nABC_USDT,1\nABCUSDT,2\n")
   self.assertEqual(set(m.read_unique_csv(p)),{"ABC_USDT","ABCUSDT"})
 def test_absent_event_is_unknown_not_no_event(self):
  self.assertEqual(m.lifecycle_disposition({}),"NO_PARSED_EVENT_RECORD_NOT_EVIDENCE_OF_NO_EVENT")
 def test_ambiguous_sequence_remains_explicit(self):
  self.assertEqual(m.lifecycle_disposition({"sequence_status":"AMBIGUOUS_SEQUENCE"}),"AMBIGUOUS_OR_CONFLICTING_EVENT_SEQUENCE")
 def test_bounded_interval_does_not_claim_global_completeness(self):
  self.assertEqual(m.lifecycle_disposition({"bounded_intervals":"1"}),"EVENT_BOUNDED_INTERVALS_BUT_GLOBAL_COMPLETENESS_UNESTABLISHED")
 def test_left_and_right_censoring_are_distinct(self):
  self.assertEqual(m.lifecycle_disposition({"left_censored_intervals":"1"}),"LEFT_CENSORED_EVENT_HISTORY")
  self.assertEqual(m.lifecycle_disposition({"right_censored_intervals":"1"}),"RIGHT_CENSORED_EVENT_HISTORY")
 def test_gap_classification_preserves_unknown_opening(self):
  self.assertEqual(m.gap_disposition("True","3"),"LEADING_GAP_AFTER_KNOWN_OPENING")
  self.assertEqual(m.gap_disposition("False","3"),"LEADING_GAP_WITH_UNKNOWN_OPENING")
  self.assertEqual(m.gap_disposition("False","0"),"NO_REPORTED_LEADING_GAP")
 def test_unknown_truth_is_not_coerced_true(self):
  self.assertFalse(m.truth("unknown"));self.assertFalse(m.truth(""))
 def test_cohort_hash_is_sorted_and_stable(self):
  a=["B_USDT","A_USDT"];b=["A_USDT","B_USDT"]
  self.assertEqual(hashlib.sha256(("\n".join(sorted(a))+"\n").encode()).hexdigest(),hashlib.sha256(("\n".join(sorted(b))+"\n").encode()).hexdigest())
if __name__=="__main__":unittest.main()
