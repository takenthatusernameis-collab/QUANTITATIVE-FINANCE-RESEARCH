#!/usr/bin/env python3
"""Deterministically join committed MEXC lifecycle and acquisition evidence."""
from __future__ import annotations
import argparse, csv, hashlib, json
from datetime import datetime
from pathlib import Path
EXPECTED={"baseline_coverage":"e797a7f7fc9771ead9ab5e5cb99683d51f6cfa4af153da2c25b6f3cffbe2664f","latest_coverage":"83002bda103a3c796006f5b8e149fb7ac8baadb30e11efee5e3ba23fb45a8193","event_coverage":"665c21f96a6a36cdfaff6d23456b38caf4d47e902554a02896c24b6957afa5b9","cohort":"79cf56bd20e48e99a48d34aa091769205cc78d4f531b975edb1740bf6c0ae9f0"}
def sha(p):
 h=hashlib.sha256()
 with p.open("rb") as f:
  for c in iter(lambda:f.read(1048576),b""):h.update(c)
 return h.hexdigest()
def git_blob_sha1(data):return hashlib.sha1(b"blob "+str(len(data)).encode()+b"\0"+data).hexdigest()
def read_unique_csv(p,key="symbol"):
 with p.open(newline="",encoding="utf-8-sig") as f:
  r=csv.DictReader(f)
  if not r.fieldnames or key not in r.fieldnames:raise ValueError(f"{p}: missing {key}")
  out={}
  for row in r:
   s=(row.get(key) or "").strip()
   if not s:raise ValueError(f"{p}: blank {key}")
   if s in out:raise ValueError(f"{p}: duplicate {key} {s}")
   out[s]=row
 return out
def truth(v):return str(v).strip().lower() in {"true","1","yes"}
def number(v):
 try:return int(float(v or 0))
 except (ValueError,TypeError):return 0
def gap_disposition(known,days):
 if number(days)<=0:return "NO_REPORTED_LEADING_GAP"
 return "LEADING_GAP_AFTER_KNOWN_OPENING" if truth(known) else "LEADING_GAP_WITH_UNKNOWN_OPENING"
def lifecycle_disposition(e):
 if not e:return "NO_PARSED_EVENT_RECORD_NOT_EVIDENCE_OF_NO_EVENT"
 s=(e.get("sequence_status") or "").upper()
 if "AMBIGUOUS" in s or "CONFLICT" in s:return "AMBIGUOUS_OR_CONFLICTING_EVENT_SEQUENCE"
 if number(e.get("bounded_intervals"))>0:return "EVENT_BOUNDED_INTERVALS_BUT_GLOBAL_COMPLETENESS_UNESTABLISHED"
 if number(e.get("left_censored_intervals"))>0:return "LEFT_CENSORED_EVENT_HISTORY"
 if number(e.get("right_censored_intervals"))>0:return "RIGHT_CENSORED_EVENT_HISTORY"
 return "EVENT_ROW_WITHOUT_DEFENSIBLE_INTERVAL"
def state_label(r):
 v=r.get("state_label_at_catalogue_snapshot") or r.get("state_at_catalogue_snapshot") or ""
 return "ENABLED" if v=="0" else str(v)
def build(root):
 bd=root/"data/mexc/acquisition_recoveries/47902763003"; nd=root/"data/mexc/acquisition_manifests/48133793141"; ed=root/"data/mexc/announcement_event_audits/20261207T171253Z"
 cp=root/"data/mexc/strategy_inputs/20261207-data-eligible-crypto-usdt-perps/source_manifest.json"
 bp=bd/"coverage.csv"; np=nd/"coverage.csv"; ep=ed/"symbol_coverage.csv"
 hashes={"baseline_coverage":sha(bp),"latest_coverage":sha(np),"event_coverage":sha(ep),"source_manifest_sha256":sha(cp)}
 for k in ("baseline_coverage","latest_coverage","event_coverage"):
  if hashes[k]!=EXPECTED[k]:raise ValueError(f"{k} SHA-256 mismatch: {hashes[k]}")
 base=read_unique_csv(bp); latest=read_unique_csv(np); events=read_unique_csv(ep)
 src=json.loads(cp.read_text()); syms=[x["symbol"] for x in src["symbols"]]
 if len(syms)!=256 or len(set(syms))!=256:raise ValueError("pinned cohort is not 256 unique symbols")
 cohort_hash=hashlib.sha256(("\n".join(sorted(syms))+"\n").encode()).hexdigest()
 if cohort_hash!=EXPECTED["cohort"]:raise ValueError("pinned cohort digest mismatch")
 cohort=set(syms)
 if not cohort.issubset(base) or not cohort.issubset(latest):raise ValueError("pinned cohort missing from acquisition coverage")
 fields=["symbol","pinned_256_cohort","baseline_1184_coverage_present","baseline_opening_time_known","baseline_opening_time_utc","baseline_leading_gap_disposition","baseline_state","baseline_candle_rows","baseline_candle_first_utc","baseline_candle_last_utc","baseline_leading_gap_days","baseline_internal_gap_days","baseline_candle_source_status","baseline_candle_validation_status","baseline_funding_rows","baseline_funding_count_reconciliation","baseline_funding_availability_time","later_1180_coverage_present","later_opening_time_known","later_opening_time_utc","later_leading_gap_disposition","later_state","later_candle_rows","later_candle_first_utc","later_candle_last_utc","later_leading_gap_days","later_internal_gap_days","later_candle_quarantined_rows","later_candle_source_status","later_candle_validation_status","later_funding_rows","later_funding_count_reconciliation","later_funding_availability_time","parsed_announcement_symbol_row_present","announcement_distinct_events","announcement_listing_events","announcement_delisting_events","announcement_intervals_derived","announcement_bounded_intervals","announcement_left_censored_intervals","announcement_right_censored_intervals","announcement_historical_completeness","announcement_sequence_status","announcement_latest_snapshot_reconciliation","announcement_snapshot_observation_count","lifecycle_evidence_disposition"]
 rows=[]
 for s in sorted(set(base)|set(latest)):
  b=base.get(s,{});n=latest.get(s,{});e=events.get(s,{})
  rows.append({"symbol":s,"pinned_256_cohort":s in cohort,"baseline_1184_coverage_present":bool(b),"baseline_opening_time_known":b.get("opening_time_known",""),"baseline_opening_time_utc":b.get("opening_time_utc",""),"baseline_leading_gap_disposition":gap_disposition(b.get("opening_time_known"),b.get("candle_missing_leading_days_before_first_bar")),"baseline_state":state_label(b),"baseline_candle_rows":b.get("candle_rows",""),"baseline_candle_first_utc":b.get("candle_first_utc",""),"baseline_candle_last_utc":b.get("candle_last_utc",""),"baseline_leading_gap_days":b.get("candle_missing_leading_days_before_first_bar",""),"baseline_internal_gap_days":b.get("candle_missing_internal_days",""),"baseline_candle_source_status":b.get("candle_source_status",""),"baseline_candle_validation_status":b.get("candle_validation_status",""),"baseline_funding_rows":b.get("funding_rows",""),"baseline_funding_count_reconciliation":b.get("funding_count_reconciliation",""),"baseline_funding_availability_time":b.get("funding_availability_time",""),"later_1180_coverage_present":bool(n),"later_opening_time_known":n.get("opening_time_known",""),"later_opening_time_utc":n.get("opening_time_utc",""),"later_leading_gap_disposition":gap_disposition(n.get("opening_time_known"),n.get("candle_missing_leading_days_before_first_bar")),"later_state":state_label(n),"later_candle_rows":n.get("candle_rows",""),"later_candle_first_utc":n.get("candle_first_utc",""),"later_candle_last_utc":n.get("candle_last_utc",""),"later_leading_gap_days":n.get("candle_missing_leading_days_before_first_bar",""),"later_internal_gap_days":n.get("candle_missing_internal_days",""),"later_candle_quarantined_rows":n.get("candle_quarantined_rows",""),"later_candle_source_status":n.get("candle_source_status",""),"later_candle_validation_status":n.get("candle_validation_status",""),"later_funding_rows":n.get("funding_rows",""),"later_funding_count_reconciliation":n.get("funding_count_reconciliation",""),"later_funding_availability_time":n.get("funding_availability_time",""),"parsed_announcement_symbol_row_present":bool(e),"announcement_distinct_events":e.get("distinct_events",""),"announcement_listing_events":e.get("listing_events",""),"announcement_delisting_events":e.get("delisting_events",""),"announcement_intervals_derived":e.get("eligibility_intervals_derived",""),"announcement_bounded_intervals":e.get("bounded_intervals",""),"announcement_left_censored_intervals":e.get("left_censored_intervals",""),"announcement_right_censored_intervals":e.get("right_censored_intervals",""),"announcement_historical_completeness":e.get("historical_completeness",""),"announcement_sequence_status":e.get("sequence_status",""),"announcement_latest_snapshot_reconciliation":e.get("latest_snapshot_reconciliation",""),"announcement_snapshot_observation_count":e.get("snapshot_observation_count",""),"lifecycle_evidence_disposition":lifecycle_disposition(e)})
 em=json.loads((ed/"reconciliation_manifest.json").read_text()); bm=json.loads((bd/"manifest.json").read_text()); bcm=json.loads((bd/"catalogue_snapshot_manifest.json").read_text()); nm=json.loads((nd/"manifest.json").read_text()); im=json.loads((root/"data/mexc/announcement_indexes/20261207T160834Z/manifest.json").read_text())
 times=[x["observed_at_utc"] for x in em["snapshot_inputs"]]; span=int((datetime.fromisoformat(times[-1].replace("Z","+00:00"))-datetime.fromisoformat(times[0].replace("Z","+00:00"))).total_seconds())
 later_stats={"opening_time_missing":sum(not truth(x.get("opening_time_known")) for x in latest.values()),"leading_gap_after_known_opening":sum(truth(x.get("opening_time_known")) and number(x.get("candle_missing_leading_days_before_first_bar"))>0 for x in latest.values()),"leading_gap_with_unknown_opening":sum((not truth(x.get("opening_time_known"))) and number(x.get("candle_missing_leading_days_before_first_bar"))>0 for x in latest.values()),"internal_gap_symbols":sum(number(x.get("candle_missing_internal_days"))>0 for x in latest.values()),"quarantined_symbols":sum(number(x.get("candle_quarantined_rows"))>0 for x in latest.values()),"quarantined_rows":sum(number(x.get("candle_quarantined_rows")) for x in latest.values()),"no_candle_rows_symbols":sum(number(x.get("candle_rows"))==0 for x in latest.values()),"funding_reconciliation_failures":sum(x.get("funding_count_reconciliation")!="PASS" for x in latest.values())}
 cohort_stats={"count":len(cohort),"in_baseline_coverage":len(cohort&set(base)),"in_later_coverage":len(cohort&set(latest)),"with_parsed_event_row":len(cohort&set(events)),"opening_time_missing_later":sum(not truth(latest[s].get("opening_time_known")) for s in cohort),"leading_gap_after_known_opening_later":sum(truth(latest[s].get("opening_time_known")) and number(latest[s].get("candle_missing_leading_days_before_first_bar"))>0 for s in cohort),"leading_gap_with_unknown_opening_later":sum((not truth(latest[s].get("opening_time_known"))) and number(latest[s].get("candle_missing_leading_days_before_first_bar"))>0 for s in cohort),"internal_gap_symbols_later":sum(number(latest[s].get("candle_missing_internal_days"))>0 for s in cohort)}
 summary={"schema_version":1,"baseline_recovery_run_id":"47902763003","baseline_catalogue_snapshot_id":bcm["snapshot_id"],"baseline_observed_at_utc":bcm["observed_at_utc"],"baseline_coverage_symbols":len(base),"later_acquisition_run_id":"48133793141","later_catalogue_snapshot_id":nm["catalogue_snapshot_id"],"later_retrieved_at_utc":nm["retrieved_at_utc"],"later_acquisition_coverage_symbols":len(latest),"symbol_union_rows":len(rows),"baseline_only_symbols":sorted(set(base)-set(latest)),"later_only_symbols":sorted(set(latest)-set(base)),"announcement_event_coverage_symbols":len(events),"baseline_symbols_with_parsed_event_rows":len(set(base)&set(events)),"baseline_symbols_without_parsed_event_rows":len(set(base)-set(events)),"event_symbols_outside_baseline_coverage":len(set(events)-set(base)),"pinned_cohort":cohort_stats,"later_acquisition_coverage":later_stats,"announcement_event_summary":{k:em.get(k) for k in ["confirmed_pair_events_input","deduplicated_pair_events","distinct_symbols","eligibility_intervals_derived","left_censored_symbols","right_censored_symbols","symbols_with_bounded_intervals","symbols_with_observed_relisting_events","unresolved_or_review_articles","event_sequence_ambiguous_symbols","event_sequence_conflict_symbols","snapshot_reconciliation","interval_status_counts","opening_time_comparison"]},"announcement_index_summary":{k:im.get(k) for k in ["pages_retrieved","records_unique_by_url","oldest_announcement_posted_at_utc","newest_announcement_posted_at_utc","futures_related_title_candidates","candidate_type_counts"]},"committed_universe_snapshot_ledger":{"snapshot_file_count":len(times),"instrument_records_each":em["snapshot_inputs"][0]["instrument_records"],"first_observed_at_utc":times[0],"last_observed_at_utc":times[-1],"span_seconds":span,"note":"Four same-day observations are a narrow cluster, not a daily historical eligibility ledger."},"snapshot_per_symbol_crosswalk":"NOT_PERFORMED; compressed universe snapshot rows were not independently decoded and joined to the acquisition coverage tables in this run","raw_catalogue_persistence":{"baseline_recovery_catalogue_snapshot_file_committed":(bd/"catalogue_snapshot.jsonl.gz").exists(),"later_acquisition_raw_contract_detail_committed":(nd/"raw/contract_detail.json").exists(),"later_acquisition_catalogue_snapshot_file_committed":(nd/"catalogue_snapshot.jsonl.gz").exists()},"source_acceptance":nm.get("source_acceptance"),"historical_universe_acceptance":nm.get("historical_universe_acceptance"),"input_sha256":hashes,"cohort_sha256":cohort_hash,"interpretation":"Announcement-row absence is not evidence that no listing/delisting occurred. Acquisition coverage is not a raw catalogue archive. Funding settlement time is not publication availability. No eligibility interval is promoted to complete historical membership."}
 return fields,rows,summary
def main():
 p=argparse.ArgumentParser();p.add_argument("--root",type=Path,default=Path("."));p.add_argument("--out",type=Path,required=True);a=p.parse_args()
 fields,rows,summary=build(a.root.resolve());a.out.mkdir(parents=True,exist_ok=True);target=a.out/"SYMBOL_LIFECYCLE_COVERAGE.csv"
 with target.open("w",newline="",encoding="utf-8") as f:
  w=csv.DictWriter(f,fieldnames=fields,lineterminator="\n");w.writeheader();w.writerows(rows)
 summary["output_rows"]=len(rows);summary["output_git_blob_sha1"]=git_blob_sha1(target.read_bytes())
 (a.out/"SUMMARY.json").write_text(json.dumps(summary,indent=2,sort_keys=True,ensure_ascii=False)+"\n",encoding="utf-8")
 print(json.dumps({"rows":len(rows),"output_git_blob_sha1":summary["output_git_blob_sha1"]},sort_keys=True))
if __name__=="__main__":main()
