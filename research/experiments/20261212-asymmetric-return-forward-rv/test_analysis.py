#!/usr/bin/env python3
"""Deterministic acceptance checks for the published result artifact."""
import json, pathlib, subprocess, sys, tempfile
def main():
 archive=sys.argv[1]
 with tempfile.TemporaryDirectory() as d:
  out=pathlib.Path(d)/"results.json"
  subprocess.run([sys.executable,str(pathlib.Path(__file__).with_name("analyze.py")),archive,"--out",str(out)],check=True)
  x=json.loads(out.read_text())
  assert x["eligible_cross_margin_perpetuals"]==1167
  assert x["model_ready_symbols"]==160
  assert x["training_observations"]==105491
  assert x["oos_observations"]==170196
  assert x["oos_dates"]==1068
  assert x["disposition"]=="TEST_COMPLETED_ADVANCE"
  assert x["augmented_minus_baseline_qlike"]<0
  assert x["block_bootstrap"]["ci95"][1]<0
  print("PASS: archive, cohort, sample, chronology, QLIKE direction and interval")
if __name__=="__main__": main()
