#!/usr/bin/env python3
"""Deterministic post-run QA and compact leaderboard export for the 366x366 study."""
from __future__ import annotations
import argparse, csv, gzip, hashlib, json, math
from pathlib import Path
import numpy as np

FIELDS=["sortino_rank_all_defined","sortino_rank_eligible","lookback_days","holding_period_days","status","sortino","cumulative_return","max_drawdown","annualized_volatility","valid_daily_observations","calendar_daily_coverage","valid_holding_blocks","exposure_guard_forced_flat_blocks","scheduled_rebalance_blocks","stopped_due_data_gap"]

def sha(path:Path)->str: return hashlib.sha256(path.read_bytes()).hexdigest()

def main():
    ap=argparse.ArgumentParser(); ap.add_argument('--results-dir',required=True,type=Path); args=ap.parse_args(); root=args.results_dir
    summary=json.loads((root/'RESULTS.json').read_text(encoding='utf-8'))
    # Frozen cross-artifact lineage contract: fail if any canonical summary drifts.
    expected = {
        "lookback_days": 2, "holding_period_days": 267,
        "geometric_sortino": 3.4049960971124182,
        "cagr": 0.5988510768270479,
        "cumulative_return": 9.117672458944579,
        "valid_daily_observations": 1800,
    }
    for key, value in expected.items():
        actual = summary["best"].get(key)
        assert actual == value, f"RESULTS.json best.{key}: {actual!r} != {value!r}"
    diag = summary["best_position_diagnostics"]
    for key, value in {
        "realized_position_days_known": 1800,
        "selected_position_blocks": 7,
        "exposure_guard_forced_flat_blocks": 0,
    }.items():
        assert diag.get(key) == value, f"RESULTS.json diagnostics.{key} mismatch"
    assert abs(diag["maximum_gross_exposure_to_current_equity_observed"] - 1.2399579584407139) < 1e-12
    qa = json.loads((root/"FINAL_QA.json").read_text(encoding="utf-8"))
    for key in ("lookback_days", "holding_period_days", "sortino", "cumulative_return", "valid_daily_observations", "exposure_guard_forced_flat_blocks"):
        source_key = "geometric_sortino" if key == "sortino" else key
        assert qa["best"][key] == summary["best"][source_key], f"FINAL_QA best.{key} disagrees with RESULTS.json"
    assert qa["best_curve"]["ending_equity_index"] == 10.117672458944579
    assert qa["best_position_diagnostics"]["realized_position_days_known"] == 1800
    assert qa["best_position_diagnostics"]["selected_position_blocks"] == 7
    assert qa["best_position_diagnostics"]["exposure_guard_forced_flat_blocks"] == 0
    independent_lineage = json.loads((root/"INDEPENDENT_REPRODUCTION.json").read_text(encoding="utf-8"))
    assert independent_lineage["independent_reproduction"] == "PASS"
    assert independent_lineage["checks"]["best"]["ledger_rows"] == 7
    assert independent_lineage["checks"]["best"]["observations"] == 1800
    assert independent_lineage["checks"]["best"]["max_relative_daily_return_difference"] < 1e-10
    human = (root/"RESULTS.md").read_text(encoding="utf-8")
    for fragment in (
        "lookback **2 days** / scheduled holding **267 days**",
        "Geometric Sortino: 3.405",
        "CAGR: 59.8851%",
        "Cumulative return: 911.7672%",
        "1800 position-days",
        "exposure-guard early exits: **0**",
    ):
        assert fragment in human, f"RESULTS.md missing canonical lineage fragment: {fragment}"
    with gzip.open(root/'GRID_RESULTS.csv.gz','rt',encoding='utf-8',newline='') as f: rows=list(csv.DictReader(f))
    assert len(rows)==366*366, len(rows)
    pairset={(int(r['lookback_days']),int(r['holding_period_days'])) for r in rows}
    assert len(pairset)==133956
    assert {x for x,y in pairset}==set(range(1,367)) and {y for x,y in pairset}==set(range(1,367))
    rank_all=sorted(int(r['sortino_rank_all_defined']) for r in rows if r.get('sortino_rank_all_defined'))
    assert rank_all==list(range(1,len(rank_all)+1))
    eligible=sorted([r for r in rows if r.get('sortino_rank_eligible')],key=lambda r:int(r['sortino_rank_eligible']))
    rank_eligible=[int(r['sortino_rank_eligible']) for r in eligible]
    assert rank_eligible==list(range(1,len(rank_eligible)+1))
    assert len(eligible)==summary['ranked_combinations_eligible']
    assert eligible[0]['lookback_days']==str(summary['best']['lookback_days'])
    assert eligible[0]['holding_period_days']==str(summary['best']['holding_period_days'])
    assert abs(float(eligible[0]['sortino'])-float(summary['best']['sortino']))<1e-12
    top_raw=rows[0]
    summary['top_all_defined_sortino']={k:(int(top_raw[k]) if k in ('sortino_rank_all_defined','lookback_days','holding_period_days','valid_daily_observations') else float(top_raw[k]) if k in ('sortino','calendar_daily_coverage') else top_raw[k])
                                        for k in ('sortino_rank_all_defined','lookback_days','holding_period_days','sortino','status','valid_daily_observations','calendar_daily_coverage')}
    assert summary['top_all_defined_sortino']['sortino_rank_all_defined']==1
    # Matrix shapes; first row and all daily ranks are already represented in grid rows.
    for name in ('SORTINO_MATRIX.csv','STATUS_MATRIX.csv'):
        with (root/name).open(newline='',encoding='utf-8') as f: m=list(csv.reader(f))
        assert len(m)==367 and all(len(r)==367 for r in m), name
    curve=list(csv.DictReader((root/'BEST_EQUITY_CURVE.csv').open(newline='',encoding='utf-8')))
    observed=[r for r in curve if r['daily_spread_return']!='']
    ret=np.array([float(r['daily_spread_return']) for r in observed],dtype=float)
    eq_file=np.array([float(r['equity_index']) for r in observed],dtype=float)
    assert len(ret)==summary['best']['valid_daily_observations']
    assert np.isfinite(ret).all() and (ret>=-1.0).all()
    eq=np.cumprod(1+ret)
    assert np.max(np.abs(eq-eq_file))<1e-9
    assert abs(float(eq[-1]-1)-summary['best']['cumulative_return'])<1e-8
    peak=np.maximum.accumulate(np.r_[1.0,eq])[1:]
    mdd=float(np.min(eq/peak-1.0))
    assert abs(mdd-summary['best']['max_drawdown'])<1e-8
    # The raw top-ranked setting is also persisted, even when it fails the
    # evidence floor. Its curve must reproduce the raw leaderboard parameters.
    raw_curve=list(csv.DictReader((root/'BEST_RAW_SORTINO_EQUITY_CURVE.csv').open(newline='',encoding='utf-8')))
    raw_observed=[r for r in raw_curve if r['daily_spread_return']!='']
    raw_returns=np.array([float(r['daily_spread_return']) for r in raw_observed],dtype=float)
    assert len(raw_returns)==summary['top_all_defined_sortino']['valid_daily_observations']
    assert np.isfinite(raw_returns).all() and (raw_returns>=-1.0).all()
    raw_equity=np.cumprod(1+raw_returns)
    raw_equity_file=np.array([float(r['equity_index']) for r in raw_observed],dtype=float)
    assert np.max(np.abs(raw_equity-raw_equity_file))<1e-9
    raw_ledger=list(csv.DictReader((root/'BEST_RAW_SORTINO_REBALANCE_LEDGER.csv').open(newline='',encoding='utf-8')))
    assert len(raw_ledger)>0
    assert summary['top_all_defined_sortino']['status'] in ('COMPUTED', 'COMPUTED_PARTIAL', 'NAV_EXHAUSTED', 'INSUFFICIENT_HISTORY_OR_COVERAGE', 'INSUFFICIENT_HISTORY_OR_GAP')
    ledger=list(csv.DictReader((root/'BEST_REBALANCE_LEDGER.csv').open(newline='',encoding='utf-8')))
    selected=[r for r in ledger if r.get('long_symbol') and r.get('short_symbol')]
    held_days=sum(int(r.get('holding_days_observed') or 0) for r in selected)
    forced=sum(r['status']=='FORCED_FLAT_NO_LEVERAGE' for r in ledger)
    assert all(abs(float(r['entry_gross_exposure'])-1.0)<1e-10 for r in selected)
    assert all(abs(float(r['long_weight_at_entry'])+float(r['short_weight_at_entry'])-1.0)<1e-10 for r in selected)
    assert forced==0
    assert summary['best_position_diagnostics']['exposure_guard_forced_flat_blocks']==0
    assert held_days==summary['best_position_diagnostics']['realized_position_days_known']
    assert len(selected)==summary['best_position_diagnostics']['selected_position_blocks']
    assert abs(float(summary['best_position_diagnostics']['initial_gross_exposure_to_starting_equity'])-1.0)<1e-12
    assert abs(float(summary['best_position_diagnostics']['maximum_gross_exposure_to_current_equity_observed'])-max(float(r['max_gross_exposure_to_current_equity']) for r in selected if r.get('max_gross_exposure_to_current_equity') not in ('',None)))<1e-10
    assert len(selected)==summary['best_position_diagnostics']['selected_position_blocks']
    # Independent replication is mandatory for material outputs.
    independent=json.loads((root/'INDEPENDENT_REPRODUCTION.json').read_text(encoding='utf-8'))
    assert independent['independent_reproduction']=='PASS'
    assert independent['verified_perpetuals']==1180
    assert independent['checks']['best']['max_relative_daily_return_difference']<1e-10
    assert independent['checks']['top_all_defined_sortino']['max_relative_daily_return_difference']<1e-10
    # Export top-100 tables retaining both raw and eligibility rank.
    for name, source in [('TOP_100_ALL_DEFINED.csv',rows[:100]),('TOP_100_ELIGIBLE.csv',eligible[:100])]:
        with (root/name).open('w',newline='',encoding='utf-8') as f:
            w=csv.DictWriter(f,fieldnames=FIELDS,extrasaction='ignore'); w.writeheader(); w.writerows(source)
    # Update output hashes, excluding RESULTS.json itself and FINAL_QA.json to avoid a self-hash cycle.
    inventory={}
    for p in sorted(root.iterdir()):
        if p.is_file() and p.name not in ('RESULTS.json','FINAL_QA.json'):
            inventory[p.name]={'bytes':p.stat().st_size,'sha256':sha(p)}
    summary['output_inventory']=inventory
    (root/'RESULTS.json').write_text(json.dumps(summary,indent=2,sort_keys=True,allow_nan=False)+'\n',encoding='utf-8')
    zero=int(np.sum(ret==0)); positive=int(np.sum(ret>0)); negative=int(np.sum(ret<0))
    qa={
      'validation':'PASS',
      'grid_rows':len(rows),'unique_parameter_pairs':len(pairset),'ranked_all_defined':len(rank_all),'ranked_evidence_eligible':len(rank_eligible),
      'sortino_matrix_dimensions':'366x366','status_matrix_dimensions':'366x366',
      'best':{k:summary['best'][k] for k in ('lookback_days','holding_period_days','sortino','cumulative_return','annualized_volatility','max_drawdown','valid_daily_observations','calendar_daily_coverage','exposure_guard_forced_flat_blocks')},
      'best_position_diagnostics':summary['best_position_diagnostics'],
      'best_curve':{'first_date':observed[0]['date_utc'],'last_date':observed[-1]['date_utc'],'observations':len(ret),'positive_days':positive,'negative_days':negative,'zero_days':zero,'ending_equity_index':float(eq[-1]),'recomputed_max_drawdown':mdd},
      'raw_top_curve':{'lookback_days':summary['top_all_defined_sortino']['lookback_days'],'holding_period_days':summary['top_all_defined_sortino']['holding_period_days'],'sortino':summary['top_all_defined_sortino']['sortino'],'evidence_status':summary['top_all_defined_sortino']['status'],'observations':len(raw_returns),'ending_equity_index':float(raw_equity[-1]) if len(raw_equity) else None,'eligibility':('EVIDENCE_ELIGIBLE' if summary['top_all_defined_sortino']['status'] in ('COMPUTED','COMPUTED_PARTIAL','NAV_EXHAUSTED') else 'INELIGIBLE_BY_MINIMUM_EVIDENCE_FLOOR')},
      'independent_reproduction':independent,
      'output_hashes':inventory,
    }
    (root/'FINAL_QA.json').write_text(json.dumps(qa,indent=2,sort_keys=True)+'\n',encoding='utf-8')
    print(json.dumps(qa,indent=2))
if __name__=='__main__': main()
