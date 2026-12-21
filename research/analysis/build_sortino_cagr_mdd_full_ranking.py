#!/usr/bin/env python3
"""Exhaustively rerank all committed Sortino spread grids by CAGR / abs(max drawdown)."""
from __future__ import annotations
import argparse, csv, gzip, hashlib, io, json, math, sqlite3
from collections import Counter
from pathlib import Path

CADENCES = (0, 1, 2, 3, 5, 7, 14, 30, 60, 90, 180, 365)
N_PER_GRID = 366 * 366
MIN_OBS, MIN_BLOCKS = 365, 3
COMMON = {"COMPUTED", "COMPUTED_PARTIAL"}
BASELINE_STATUSES = COMMON | {"NAV_EXHAUSTED"}
SOURCES = {
  0: ("research/experiments/20261218-sortino-spread-matrix/GRID_RESULTS.csv.gz", "c0358202665e16342eae6c4660997dd97022bf7bc46f3e44c6193257fedfb9c6"),
  1: ("research/experiments/20261219-sortino-daily-rebalance/DAILY_REBALANCED_GRID_RESULTS.csv.gz", "b903f4670e84073c0c71d361385772f009a170283da9a2eb88df26039b68dcad"),
  2: ("research/experiments/20261219-sortino-rebalance-frequency/frequency-002d/GRID_RESULTS.csv.gz", "0a5dc1c040a588d1d2db9138cac5a3c6dbc6e2ec22391ebb3095019e50736016"),
  3: ("research/experiments/20261219-sortino-rebalance-frequency/frequency-003d/GRID_RESULTS.csv.gz", "8be05462cbfd535067c5ad7ea461fb02543d2a9ba30ebb4932acee9894853a67"),
  5: ("research/experiments/20261219-sortino-rebalance-frequency/frequency-005d/GRID_RESULTS.csv.gz", "f0d632e78008c3a73348470f341237ed276b2bf336856d3d6983d8e016a37a19"),
  7: ("research/experiments/20261219-sortino-rebalance-frequency/frequency-007d/GRID_RESULTS.csv.gz", "d00edb048b29b8985fde61d5348ba2f9547bc7345e0ed52de99da2b6d8148848"),
  14: ("research/experiments/20261219-sortino-rebalance-frequency/frequency-014d/GRID_RESULTS.csv.gz", "9c591bc56266499edf829baf718c38e4eededbd5b210d3384bf598ef44dbb789"),
  30: ("research/experiments/20261219-sortino-rebalance-frequency/frequency-030d/GRID_RESULTS.csv.gz", "efaf0757d02521a55210d349585ba198abb59f6e083114fbec6aa03421bc4d08"),
  60: ("research/experiments/20261219-sortino-rebalance-frequency/frequency-060d/GRID_RESULTS.csv.gz", "d9d2e32a1121cd7ff5f8b3e0b8d6a3933487a194c0a27da91bb15ca88467a710"),
  90: ("research/experiments/20261219-sortino-rebalance-frequency/frequency-090d/GRID_RESULTS.csv.gz", "88383e65a598e10f5b3e199eca9aee1ccca0baaf1cf2fdbb263300c4ff5c4e29"),
  180: ("research/experiments/20261219-sortino-rebalance-frequency/frequency-180d/GRID_RESULTS.csv.gz", "7383858cb7b2aeb27626498049f453b13ed24d82fdb8ea934507bf4042e36775"),
  365: ("research/experiments/20261219-sortino-rebalance-frequency/frequency-365d/GRID_RESULTS.csv.gz", "c462c0b18d9bce9521181967abf8dc817ea974a715e74779cf8c0d76d8ab858f"),
}
FIELDS = [
 "rank_all_defined","rank_cagr_mdd_evidence_eligible","rank_repository_sortino_eligible",
 "rank_baseline_original_eligible","rebalance_days","lookback_days","holding_period_days",
 "cagr_mdd_ratio","cagr","max_drawdown","status","valid_daily_observations",
 "valid_holding_blocks","calendar_daily_coverage","geometric_sortino",
 "gross_rebalance_turnover_to_nav","metric_undefined_reason","cagr_mdd_evidence_eligible",
 "repository_sortino_eligible","baseline_original_eligible","source_path","source_sha256"
]

def fnum(v):
    try:
        x=float(v)
        return x if math.isfinite(x) else None
    except (TypeError,ValueError):
        return None

def pick(row,names):
    for name in names:
        if name in row:
            x=fnum(row.get(name))
            if x is not None: return x
    return None

def cagr_mdd_ratio(cagr,mdd):
    if cagr is None: return None,"missing_or_nonfinite_cagr"
    if mdd is None: return None,"missing_or_nonfinite_max_drawdown"
    if mdd>1e-12: return None,"positive_max_drawdown_invalid"
    if abs(mdd)<=1e-12:
        return (math.inf,None) if cagr>0 else (None,"zero_drawdown_with_nonpositive_cagr")
    return cagr/abs(mdd),None

def cagr_mdd_evidence_eligible(status,obs,blocks,ratio_defined):
    return status in COMMON and obs>=MIN_OBS and blocks>=MIN_BLOCKS and ratio_defined

def repository_sortino_eligible(status,obs,blocks,sortino):
    return status in COMMON and obs>=MIN_OBS and blocks>=MIN_BLOCKS and sortino is not None

def sha256_file(path):
    h=hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda:f.read(1024*1024),b""): h.update(chunk)
    return h.hexdigest()

def json_safe(x):
    if isinstance(x,float) and not math.isfinite(x):
        return "Infinity" if x>0 else "-Infinity" if x<0 else None
    if isinstance(x,dict): return {k:json_safe(v) for k,v in x.items()}
    if isinstance(x,(list,tuple)): return [json_safe(v) for v in x]
    return x

def build_db(root,dbpath):
    dbpath.unlink(missing_ok=True)
    con=sqlite3.connect(dbpath)
    con.execute("PRAGMA journal_mode=OFF")
    con.execute("PRAGMA synchronous=OFF")
    con.execute("PRAGMA temp_store=MEMORY")
    con.execute("PRAGMA cache_size=-200000")
    con.execute("""CREATE TABLE rows(
      cadence INTEGER,lb INTEGER,hp INTEGER,ratio REAL,cagr REAL,mdd REAL,status TEXT,
      obs INTEGER,blocks INTEGER,coverage REAL,sortino REAL,turnover REAL,reason TEXT,
      metric_defined INTEGER,evidence_eligible INTEGER,repo_eligible INTEGER,baseline_eligible INTEGER,
      source TEXT,sha TEXT,PRIMARY KEY(cadence,lb,hp))""")
    manifest,status_counts={},{}
    batch=[];total=0
    for cadence in CADENCES:
        rel,expected=SOURCES[cadence];path=root/rel
        if not path.is_file(): raise FileNotFoundError(path)
        actual=sha256_file(path)
        if actual!=expected: raise AssertionError(f"SHA256 mismatch cadence {cadence}: {actual} != {expected}")
        manifest[str(cadence)]={"path":rel,"sha256":actual,"bytes":path.stat().st_size,"expected_rows":N_PER_GRID}
        pairs=set();statuses=Counter();n=0
        with gzip.open(path,"rt",encoding="utf-8",newline="") as fh:
            rd=csv.DictReader(fh)
            required={"lookback_days","holding_period_days","status","cagr","max_drawdown","valid_daily_observations","valid_holding_blocks"}
            missing=required-set(rd.fieldnames or [])
            if missing: raise AssertionError(f"{cadence}d grid missing columns {sorted(missing)}")
            for r in rd:
                lb,hp=int(r["lookback_days"]),int(r["holding_period_days"])
                if not(1<=lb<=366 and 1<=hp<=366): raise AssertionError(f"out-of-range key {cadence}/{lb}/{hp}")
                if (lb,hp) in pairs: raise AssertionError(f"duplicate key {cadence}/{lb}/{hp}")
                pairs.add((lb,hp))
                status=(r.get("status") or "").strip()
                obs=int(fnum(r.get("valid_daily_observations")) or 0)
                blocks=int(fnum(r.get("valid_holding_blocks")) or 0)
                cagr,mdd=fnum(r.get("cagr")),fnum(r.get("max_drawdown"))
                sortino=pick(r,("geometric_sortino","sortino"))
                coverage=pick(r,("calendar_daily_coverage","calendar_coverage","coverage"))
                turnover=pick(r,("gross_rebalance_turnover_to_nav","gross_turnover_to_nav"))
                ratio,reason=cagr_mdd_ratio(cagr,mdd)
                defined=ratio is not None
                eligible=cagr_mdd_evidence_eligible(status,obs,blocks,defined)
                repo_eligible=defined and repository_sortino_eligible(status,obs,blocks,sortino)
                baseline_eligible=(cadence==0 and status in BASELINE_STATUSES and obs>=MIN_OBS and blocks>=MIN_BLOCKS and defined)
                batch.append((cadence,lb,hp,ratio,cagr,mdd,status,obs,blocks,coverage,sortino,turnover,reason,
                              int(defined),int(eligible),int(repo_eligible),int(baseline_eligible),rel,actual))
                statuses[status]+=1;n+=1;total+=1
                if len(batch)>=20000:
                    con.executemany("INSERT INTO rows VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",batch);con.commit();batch.clear()
        if n!=N_PER_GRID or len(pairs)!=N_PER_GRID:
            raise AssertionError(f"{cadence}d grid row/pair count {n}/{len(pairs)} != {N_PER_GRID}")
        if len(pairs)!=(366*366): raise AssertionError(f"{cadence}d grid incomplete")
        status_counts[cadence]=dict(statuses)
    if batch:
        con.executemany("INSERT INTO rows VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",batch);con.commit()
    expected_total=N_PER_GRID*len(CADENCES)
    actual_total=con.execute("SELECT COUNT(*) FROM rows").fetchone()[0]
    if total!=expected_total or actual_total!=expected_total:
        raise AssertionError(f"row count {total}/{actual_total}, expected {expected_total}")
    con.execute("CREATE INDEX ranking_idx ON rows(metric_defined DESC,ratio DESC,cadence ASC,lb ASC,hp ASC)")
    con.commit()
    return con,{"expected_rows_per_cadence":N_PER_GRID,"cadence_count":len(CADENCES),
                "expected_total_rows":expected_total,"actual_total_rows":actual_total,"input_manifest":manifest},status_counts

def ordered(where="1=1"):
    return f"WHERE {where} ORDER BY metric_defined DESC,ratio DESC,cadence ASC,lb ASC,hp ASC"

def write_full(con,path):
    counts={"metric_defined":0,"cagr_mdd_evidence_eligible":0,"repository_sortino_eligible":0,"baseline_original_eligible":0}
    ranks={"all":"","evidence":"","repo":"","baseline":""}
    with path.open("wb") as raw:
      with gzip.GzipFile(fileobj=raw,mode="wb",compresslevel=9,mtime=0) as gz:
       with io.TextIOWrapper(gz,encoding="utf-8",newline="") as txt:
        w=csv.writer(txt);w.writerow(FIELDS)
        sql="SELECT cadence,lb,hp,ratio,cagr,mdd,status,obs,blocks,coverage,sortino,turnover,reason,metric_defined,evidence_eligible,repo_eligible,baseline_eligible,source,sha FROM rows ORDER BY metric_defined DESC,ratio DESC,cadence ASC,lb ASC,hp ASC"
        for r in con.execute(sql):
            cd,lb,hp,ratio,cagr,mdd,status,obs,blocks,cov,sortino,turnover,reason,defined,evid,repo,base,source,sha=r
            if defined: counts["metric_defined"]+=1;ranks["all"]=counts["metric_defined"]
            else:ranks["all"]=""
            for flag,key in ((evid,"evidence"),(repo,"repo"),(base,"baseline")):
                if flag:
                    name={"evidence":"cagr_mdd_evidence_eligible","repo":"repository_sortino_eligible","baseline":"baseline_original_eligible"}[key]
                    counts[name]+=1;ranks[key]=counts[name]
                else:ranks[key]=""
            w.writerow([ranks["all"],ranks["evidence"],ranks["repo"],ranks["baseline"],cd,lb,hp,
                        ratio if defined else "",cagr if cagr is not None else "",mdd if mdd is not None else "",
                        status,obs,blocks,cov if cov is not None else "",sortino if sortino is not None else "",
                        turnover if turnover is not None else "",reason or "",evid,repo,base,source,sha])
    return counts

def write_top(con,path,where,rank_field):
    sql=("SELECT cadence,lb,hp,ratio,cagr,mdd,status,obs,blocks,coverage,sortino,turnover,reason,metric_defined,evidence_eligible,repo_eligible,baseline_eligible,source,sha "
         f"FROM rows {ordered(where)} LIMIT 1000")
    count=0
    with path.open("w",encoding="utf-8",newline="") as fh:
      w=csv.writer(fh);w.writerow(FIELDS)
      for r in con.execute(sql):
        count+=1
        cd,lb,hp,ratio,cagr,mdd,status,obs,blocks,cov,sortino,turnover,reason,defined,evid,repo,base,source,sha=r
        ranks={"all":"","evidence":"","repo":"","baseline":""}
        ranks[rank_field]=count
        w.writerow([ranks["all"],ranks["evidence"],ranks["repo"],ranks["baseline"],cd,lb,hp,
                    ratio if defined else "",cagr if cagr is not None else "",mdd if mdd is not None else "",status,
                    obs,blocks,cov if cov is not None else "",sortino if sortino is not None else "",
                    turnover if turnover is not None else "",reason or "",evid,repo,base,source,sha])
    return count

def make_leaders(con,path):
    out=[]
    cols=["rebalance_days","lookback_days","holding_period_days","cagr_mdd_ratio","cagr","max_drawdown","status",
          "valid_daily_observations","valid_holding_blocks","geometric_sortino","gross_rebalance_turnover_to_nav","leader_type"]
    with path.open("w",encoding="utf-8",newline="") as fh:
      w=csv.DictWriter(fh,fieldnames=cols);w.writeheader()
      for cadence in CADENCES:
        for flag,label in (("metric_defined","best_metric_defined"),("evidence_eligible","best_cagr_mdd_evidence_eligible")):
          r=con.execute(f"SELECT lb,hp,ratio,cagr,mdd,status,obs,blocks,sortino,turnover FROM rows WHERE cadence=? AND {flag}=1 ORDER BY ratio DESC,lb ASC,hp ASC LIMIT 1",(cadence,)).fetchone()
          if not r: continue
          rec=dict(zip(("lookback_days","holding_period_days","cagr_mdd_ratio","cagr","max_drawdown","status",
                        "valid_daily_observations","valid_holding_blocks","geometric_sortino","gross_rebalance_turnover_to_nav"),r))
          rec.update(rebalance_days=cadence,leader_type=label);w.writerow(rec);out.append(rec)
    return out

def safe(x):
    if isinstance(x,float) and not math.isfinite(x): return "Infinity" if x>0 else "-Infinity" if x<0 else None
    if isinstance(x,dict): return {k:safe(v) for k,v in x.items()}
    if isinstance(x,(list,tuple)): return [safe(v) for v in x]
    return x

def digest(path):
    return sha256_file(path)

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--repo-root",type=Path,default=Path("."));p.add_argument("--output-dir",type=Path,required=True);a=p.parse_args()
    root,out=a.repo_root.resolve(),a.output_dir.resolve();out.mkdir(parents=True,exist_ok=True)
    db=out/".ranking.sqlite3"
    con,inputs,statuses=build_db(root,db)
    counts=write_full(con,out/"FULL_CAGR_MDD_RANKING.csv.gz")
    n_all=write_top(con,out/"TOP_1000_ALL_DEFINED.csv","metric_defined=1","all")
    n_evid=write_top(con,out/"TOP_1000_CAGR_MDD_EVIDENCE_ELIGIBLE.csv","evidence_eligible=1","evidence")
    n_repo=write_top(con,out/"TOP_1000_REPOSITORY_SORTINO_ELIGIBLE.csv","repo_eligible=1","repo")
    leaders=make_leaders(con,out/"CADENCE_LEADERS_CAGR_MDD.csv")
    baseline_results_path=root/"research/experiments/20261218-sortino-spread-matrix/RESULTS.json"
    baseline_results=json.loads(baseline_results_path.read_text(encoding="utf-8"))
    current_baseline_hash=baseline_results["output_inventory"]["GRID_RESULTS.csv.gz"]["sha256"]
    if current_baseline_hash != SOURCES[0][1]:
        raise AssertionError(f"baseline RESULTS.json/grid hash mismatch: {current_baseline_hash} != {SOURCES[0][1]}")
    lineage_warnings=[]
    downstream_results=(
      "research/experiments/20261219-sortino-daily-rebalance/RESULTS.json",
      "research/experiments/20261219-sortino-rebalance-frequency/RESULTS.json",
    )
    for rel in downstream_results:
      candidate=root/rel
      if candidate.is_file():
        downstream=json.loads(candidate.read_text(encoding="utf-8"))
        recorded=downstream.get("baseline_grid_sha256")
        if recorded and recorded != current_baseline_hash:
          lineage_warnings.append({
            "path":rel,
            "recorded_baseline_grid_sha256":recorded,
            "current_baseline_grid_sha256":current_baseline_hash,
            "status":"STALE_BASELINE_REFERENCE",
          })
    per=[]
    for cd in CADENCES:
      sums=con.execute("SELECT COUNT(*),SUM(metric_defined),SUM(evidence_eligible),SUM(repo_eligible),SUM(baseline_eligible) FROM rows WHERE cadence=?",(cd,)).fetchone()
      def best(flag):
        r=con.execute(f"SELECT lb,hp,ratio,cagr,mdd,status,obs,blocks FROM rows WHERE cadence=? AND {flag}=1 ORDER BY ratio DESC,lb ASC,hp ASC LIMIT 1",(cd,)).fetchone()
        return (dict(zip(("lookback_days","holding_period_days","cagr_mdd_ratio","cagr","max_drawdown","status","valid_daily_observations","valid_holding_blocks"),r)) if r else None)
      per.append({"rebalance_days":cd,"rows":sums[0],"metric_defined_rows":sums[1] or 0,
        "cagr_mdd_evidence_eligible_rows":sums[2] or 0,"repository_sortino_eligible_rows":sums[3] or 0,
        "baseline_original_eligible_rows":sums[4] or 0,"status_counts":statuses[cd],
        "best_metric_defined":best("metric_defined"),"best_cagr_mdd_evidence_eligible":best("evidence_eligible")})
    top25=[]
    for r in con.execute("SELECT cadence,lb,hp,ratio,cagr,mdd,status,obs,blocks,sortino,turnover FROM rows WHERE evidence_eligible=1 ORDER BY ratio DESC,cadence ASC,lb ASC,hp ASC LIMIT 25"):
      top25.append(dict(zip(("rebalance_days","lookback_days","holding_period_days","cagr_mdd_ratio","cagr","max_drawdown","status",
        "valid_daily_observations","valid_holding_blocks","geometric_sortino","gross_rebalance_turnover_to_nav"),r)))
    summary={
      "experiment_id":"sortino-full-cagr-mdd-ranking","metric":"CAGR / abs(max_drawdown)",
      "cadences_days":list(CADENCES),"lookback_day_range":[1,366],"holding_period_day_range":[1,366],
      "source_lineage_warnings":lineage_warnings,
      "expected_combinations":inputs["expected_total_rows"],"input_validation":inputs,
      "ranking_tie_break":["higher unrounded CAGR / abs(max_drawdown)","shorter rebalance cadence","shorter lookback","shorter holding period"],
      "counts":counts,"top_file_rows":{"all_defined":n_all,"cagr_mdd_evidence_eligible":n_evid,"repository_sortino_eligible":n_repo},
      "per_cadence":per,"top_25_cagr_mdd_evidence_eligible":top25,
      "limitations":["Read-only reranking of existing committed full grids; no backtest was recalculated.",
        "All 12 variants share the same historical sample; the maximum is subject to same-sample selection and multiple-testing bias.",
        "Backtests are gross and omit fees, spreads, slippage, funding, financing, market impact, collateral conversion, margin tiers and liquidation mechanics.",
        "The experiment universe is a current-catalogue survivor cohort; historical listing/delisting completeness is not established.",
        "Common CAGR/MDD evidence gate: COMPUTED or COMPUTED_PARTIAL, at least 365 measured observations and at least 3 valid blocks; no Sortino gate.",
        "A separate repository-sortino-eligible ranking reproduces the rebalance-frequency implementation's extra requirement that Sortino be defined.",
        "The cadence-0 original preregistration also permitted NAV_EXHAUSTED; that baseline-only flag is kept separate."]}
    (out/"RESULTS.json").write_text(json.dumps(safe(summary),indent=2,sort_keys=True,allow_nan=False)+"\n",encoding="utf-8")
    (out/"README.md").write_text(
      "# Exhaustive CAGR / maximum-drawdown ranking\n\n"
      "Metric: CAGR / abs(max_drawdown). Full file: all 12 grids × 366 lookbacks × 366 holding periods = "
      f"{inputs['expected_total_rows']:,} combinations.\n\n"
      "FULL_CAGR_MDD_RANKING.csv.gz retains every row, including undefined metrics and evidence status. "
      "The TOP_1000 files provide raw, metric-evidence-eligible and repository-Sortino-eligible views. "
      "CADENCE_LEADERS_CAGR_MDD.csv gives each cadence's best raw and common evidence-eligible configuration.\n\n"
      "Common CAGR/MDD evidence eligibility requires COMPUTED or COMPUTED_PARTIAL, at least 365 measured "
      "daily observations, at least 3 valid blocks and a defined ratio. It is not gated on Sortino because "
      "Sortino is not the ranking metric. A companion view reproduces the source code's additional finite-Sortino "
      "gate. Cadence 0's original preregistration separately allowed NAV_EXHAUSTED; the original-only flag is retained.\n\n"
      "All source gzip hashes and 366×366 unique parameter coverage are checked. The analysis is a read-only "
      "reranking, not a new backtest. The results are same-sample, gross historical sensitivities, not OOS or "
      "net-of-cost performance.\n",encoding="utf-8")
    inventory={}
    for f in sorted(out.iterdir()):
      if f.is_file() and f.name not in {"QA.json",".ranking.sqlite3"}:
        inventory[f.name]={"bytes":f.stat().st_size,"sha256":digest(f)}
    qa={"validation":"PASS","expected_rows":inputs["expected_total_rows"],"database_rows":inputs["actual_total_rows"],
        "cadences":list(CADENCES),"inputs":inputs["input_manifest"],"counts":counts,"outputs":inventory,"source_lineage_warnings":lineage_warnings}
    (out/"QA.json").write_text(json.dumps(safe(qa),indent=2,sort_keys=True,allow_nan=False)+"\n",encoding="utf-8")
    con.close();db.unlink(missing_ok=True)
    print(json.dumps(safe({"summary":summary,"qa":qa}),indent=2,sort_keys=True,allow_nan=False))

if __name__=="__main__": main()
