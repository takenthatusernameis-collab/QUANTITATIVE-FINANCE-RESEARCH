"""All-category MEXC perpetual history readiness and row-level OHLCV quarantine."""
from __future__ import annotations
import csv, json
from pathlib import Path
from typing import Any

def classify_mexc_category(record: dict[str, Any]) -> str:
    tags=record.get("conceptPlate") or []
    if not isinstance(tags,list): tags=[tags]
    text=" ".join([str(record.get("typeLabel") or "").lower(),*(str(x).lower() for x in tags)])
    if any(x in text for x in ("mc-trade-zone-stock","usstocks","hkstocks","jpstocks","twstocks","etf")) or str(record.get("typeLabel"))=="2": return "equity_stock_etf"
    if any(x in text for x in ("oil","commodit","energy")) or str(record.get("typeLabel"))=="4": return "commodity_energy"
    if any(x in text for x in ("precious","gold","silver","copper","metals")): return "precious_metals"
    if any(x in text for x in ("forex","foreign-exchange","mc-trade-zone-fx")): return "fx"
    if any(x in text for x in ("index","indices","stockindex")) or str(record.get("typeLabel"))=="3": return "index"
    if any(x in text for x in ("mainly","meme","defi","web3","layer","pow","gaming","depin","ai","0fees","nft")): return "crypto_digital_asset"
    return "unclassified"

def build_readiness_rows(catalogue,coverage,*,latest_bar_utc:str,min_bars:int=35):
    by={str(r.get("symbol")):r for r in coverage}; symbols=[str(r.get("symbol")) for r in catalogue]
    if len(symbols)!=len(set(symbols)) or set(symbols)!=set(by): raise ValueError("coverage must reconcile exactly to unique catalogue symbols")
    out=[]
    for ins in catalogue:
        s=str(ins["symbol"]); c=by[s]; n=int(float(c.get("candle_rows") or 0)); source=str(c.get("candle_source_status") or "UNKNOWN"); last=str(c.get("candle_last_utc") or "")
        if source not in {"COMPLETED","REUSED_VALIDATED"}: tier="SOURCE_VALIDATION_FAILURE"
        elif n==0: tier="NO_CANDLE_HISTORY"
        elif n<min_bars: tier="WARMUP_INSUFFICIENT"
        elif last!=latest_bar_utc: tier="STALE_OR_MISSING_CURRENT_BAR"
        else: tier="READY_FOR_35_BAR_WARMUP"
        out.append({"symbol":s,"instrument_id":ins.get("contractId"),"product_type":ins.get("futureType"),"contract_state":ins.get("state"),"category":classify_mexc_category(ins),"type_label":ins.get("typeLabel"),"concept_plate":"|".join(map(str,ins.get("conceptPlate") or [])),"quote_asset":ins.get("quoteCoin"),"settlement_asset":ins.get("settleCoin"),"opening_time_ms":ins.get("openingTime"),"api_allowed":ins.get("apiAllowed"),"position_open_type":ins.get("positionOpenType"),"cross_margin_api_eligible":int(ins.get("futureType",0) or 0)==1 and int(ins.get("positionOpenType",0) or 0) in {2,3} and int(ins.get("state",0) or 0)==0 and ins.get("apiAllowed") is not False,"candle_coverage_status":c.get("candle_coverage_status"),"candle_source_status":source,"candle_rows":n,"candle_first_utc":c.get("candle_first_utc"),"candle_last_utc":last,"internal_calendar_gap_count":int(float(c.get("candle_missing_internal_days") or 0)),"funding_source_status":c.get("funding_source_status"),"funding_rows":c.get("funding_rows"),"funding_count_reconciliation":c.get("funding_count_reconciliation"),"readiness_tier":tier,"category_is_filter":False,"quote_is_filter":False})
    return sorted(out,key=lambda r:r["symbol"])

def salvage_valid_kline_rows(payload:dict[str,Any],symbol:str,*,start_epoch:int,end_epoch:int):
    if payload.get("success") is not True or payload.get("code") not in (0,"0",None): raise ValueError(f"{symbol}: unsuccessful API envelope")
    d=payload.get("data"); fields=("time","open","high","low","close","vol")
    if not isinstance(d,dict) or any(not isinstance(d.get(k),list) for k in fields): raise ValueError(f"{symbol}: malformed K-line arrays")
    lengths={len(d[k]) for k in fields}
    if len(lengths)!=1 or next(iter(lengths))>2000: raise ValueError(f"{symbol}: unequal arrays or 2,000-row cap exceeded")
    if d.get("amount") is not None and (not isinstance(d["amount"],list) or len(d["amount"])!=len(d["time"])): raise ValueError(f"{symbol}: amount array misaligned")
    valid=[]; rejected=[]; previous=None
    for i,raw_ts in enumerate(d["time"]):
        ts=int(raw_ts)
        if ts<start_epoch or ts>=end_epoch or ts%86400: raise ValueError(f"{symbol}: timestamp outside bounds or not UTC aligned")
        if previous is not None and ts<=previous: raise ValueError(f"{symbol}: timestamps not strictly increasing")
        previous=ts; row={k:float(d[k][i]) for k in ("open","high","low","close","vol")}; reason=None
        if min(row[k] for k in ("open","high","low","close"))<=0 or row["vol"]<0: reason="NON_POSITIVE_OHLC_OR_NEGATIVE_VOLUME"
        elif row["high"]<max(row["open"],row["close"],row["low"]): reason="HIGH_BELOW_OPEN_CLOSE_OR_LOW"
        elif row["low"]>min(row["open"],row["close"],row["high"]): reason="LOW_ABOVE_OPEN_CLOSE_OR_HIGH"
        rec={"time":ts,**row,"amount":float(d["amount"][i]) if isinstance(d.get("amount"),list) else None}
        if reason: rejected.append({"symbol":symbol,"time":ts,"reason":reason,**row})
        else: valid.append(rec)
    return valid,rejected

def funding_reconciliation_audit(coverage, archive_members, manifest_flag):
    """Recompute the aggregate from final per-symbol evidence, not a stale flag."""
    ok=[]; missing=[]; count_mismatch=[]; duplicates=[]
    for row in coverage:
        filename=str(row.get("funding_file") or "")
        try: count_ok=int(row.get("funding_rows") or 0)==int(row.get("funding_total_count_reported") or 0)
        except (TypeError,ValueError): count_ok=False
        file_ok=bool(filename) and filename in archive_members
        duplicate_count=int(row.get("funding_duplicate_rows") or 0)
        passed=(row.get("funding_source_status") in {"COMPLETED","REUSED_VALIDATED"}
                and row.get("funding_count_reconciliation")=="PASS"
                and file_ok and count_ok and duplicate_count==0)
        if passed: ok.append(row.get("symbol"))
        if not file_ok: missing.append(row.get("symbol"))
        if not count_ok: count_mismatch.append(row.get("symbol"))
        if duplicate_count: duplicates.append(row.get("symbol"))
    recomputed=bool(coverage) and len(ok)==len(coverage)
    return {"coverage_rows":len(coverage),"per_symbol_fully_reconciled":len(ok),
            "missing_funding_files":missing,"reported_count_mismatches":count_mismatch,
            "duplicate_rows_symbols":duplicates,"recomputed_all_pages_reconciled":recomputed,
            "original_manifest_flag":manifest_flag,
            "aggregate_disagreement":recomputed and manifest_flag is not True}


def main():
    import argparse,zipfile,hashlib
    from collections import Counter
    p=argparse.ArgumentParser(); p.add_argument("artifact_zip",type=Path); p.add_argument("--output-dir",type=Path,default=Path("mexc-readiness-output")); a=p.parse_args()
    with zipfile.ZipFile(a.artifact_zip) as z:
        cat=json.loads(z.read("raw/contract_detail.json"))["data"]; cov=list(csv.DictReader(z.read("coverage.csv").decode().splitlines())); manifest=json.loads(z.read("manifest.json"))
        targets={"ANTHROPIC_USDT":"raw/validation_failures/ANTHROPIC_USDT.daily_kline.1776211200.bin","SNDKSTOCK_USDT":"raw/validation_failures/SNDKSTOCK_USDT.daily_kline.1774051200.bin"}
        archive_members=set(z.namelist())
        a.output_dir.mkdir(parents=True,exist_ok=True); salvage={}; quarantine=[]
        for symbol,member in targets.items():
            payload=json.loads(z.read(member)); valid,bad=salvage_valid_kline_rows(payload,symbol,start_epoch=1767225600,end_epoch=1796688000); quarantine+=bad
            with (a.output_dir/f"salvaged_{symbol}.csv").open("w",newline="") as f:
                w=csv.DictWriter(f,fieldnames=["time","open","high","low","close","vol","amount"]); w.writeheader(); w.writerows(valid)
            salvage[symbol]={"raw_rows":len(payload["data"]["time"]),"valid_rows":len(valid),"quarantined_rows":len(bad),"last_bar_epoch_seconds":valid[-1]["time"]}
        with (a.output_dir/"quarantined_ohlc_rows.csv").open("w",newline="") as f:
            w=csv.DictWriter(f,fieldnames=["symbol","time","reason","open","high","low","close","vol"]); w.writeheader(); w.writerows(quarantine)
    rows=build_readiness_rows(cat,cov,latest_bar_utc="2026-12-07T00:00:00Z")
    for r in rows:
        if r["symbol"] in salvage:
            d=salvage[r["symbol"]]; r["candle_source_status"]="RAW_RESPONSE_ROW_QUARANTINE"; r["candle_rows"]=d["valid_rows"]; r["candle_last_utc"]="2026-12-07T00:00:00Z" if d["last_bar_epoch_seconds"]==1796601600 else ""; r["readiness_tier"]="READY_FOR_35_BAR_WARMUP" if d["valid_rows"]>=35 and r["candle_last_utc"] else "WARMUP_INSUFFICIENT"
    with (a.output_dir/"all_category_readiness.csv").open("w",newline="") as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
    funding_audit=funding_reconciliation_audit(cov,archive_members,manifest.get("funding_history_all_pages_reconciled"))
    report={"artifact_sha256":hashlib.sha256(a.artifact_zip.read_bytes()).hexdigest(),"run_id":manifest.get("run_id"),"catalogue_count":len(cat),"quote_counts":dict(sorted(Counter(str(x.get("quoteCoin")) for x in cat).items())),"category_counts":dict(sorted(Counter(r["category"] for r in rows).items())),"readiness_counts":dict(sorted(Counter(r["readiness_tier"] for r in rows).items())),"internal_gap_instruments":sum(r["internal_calendar_gap_count"]>0 for r in rows),"funding_reconciliation_audit":funding_audit,"funding_aggregate_manifest_disagreement":funding_audit["aggregate_disagreement"],"salvage":salvage,"quarantined_invalid_bars":len(quarantine),"category_and_quote_filters_applied":False,"source_acceptance":manifest.get("source_acceptance"),"historical_universe_acceptance":manifest.get("historical_universe_acceptance")}
    (a.output_dir/"all_category_readiness.json").write_text(json.dumps(report,indent=2,sort_keys=True)+"\n"); print(json.dumps(report,indent=2,sort_keys=True))

if __name__=="__main__": main()
