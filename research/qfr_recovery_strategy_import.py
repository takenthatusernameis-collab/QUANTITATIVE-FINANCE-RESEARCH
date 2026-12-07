#!/usr/bin/env python3
"""Offline, hash-pinned import and deterministic 256-contract HODL panel build."""
from __future__ import annotations
import argparse, csv, gzip, hashlib, io, json, pathlib, zipfile, datetime
from statistics import mean, median

ARTIFACT_SHA256 = "901008ea4d4e35297e21903bb3d958c39d0269be9aa21f72300cba685d152ef6"
EXPECTED_MEMBERS = 2376
COMPACT_HASHES = {
 "manifest.json":"dd7a81d5c30b958365487774faf03f194a47aa3175448e00ed80a409278845af",
 "coverage.csv":"e797a7f7fc9771ead9ab5e5cb99683d51f6cfa4af153da2c25b6f3cffbe2664f",
 "coverage.json":"2aa675c06b6ab9ec93056cbe99e5f65792bd94b0ad4d87f1259db798089d2bb2",
 "source_requests.jsonl":"8c520f394a84461e77cfef78b255aaf637c7ed76493e493568277007d3a5b8fb",
 "catalogue_snapshot_manifest.json":"343faa6e4f5cc1f534f2bcf686ed3f4bbed4e380fa0c0c4a12aaa4b7ef26fae0",
}
RECOVERY_RUN = "47902763003"
def sha(b): return hashlib.sha256(b).hexdigest()
def safe_members(z):
    infos=z.infolist()
    names=[i.filename for i in infos]
    if len(infos)!=EXPECTED_MEMBERS or len(names)!=len(set(names)): raise ValueError("archive member count/uniqueness mismatch")
    for n in names:
        p=pathlib.PurePosixPath(n)
        if p.is_absolute() or ".." in p.parts or "\\\\" in n or not p.parts: raise ValueError(f"unsafe archive member: {n}")
    required=set(COMPACT_HASHES)|{"catalogue_snapshot.jsonl.gz","raw/contract_detail.json"}
    if not required.issubset(names): raise ValueError(f"missing required archive members: {required-set(names)}")
    return set(names)
def read_csv_gz(z, name):
    return list(csv.DictReader(io.StringIO(gzip.decompress(z.read(name)).decode("utf-8"))))
def build(archive_path, repo_root):
    archive_path=pathlib.Path(archive_path); repo_root=pathlib.Path(repo_root)
    raw=archive_path.read_bytes()
    if sha(raw)!=ARTIFACT_SHA256: raise ValueError("artifact ZIP SHA-256 mismatch")
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        if z.testzip() is not None: raise ValueError("ZIP integrity failure")
        members=safe_members(z)
        for name,digest in COMPACT_HASHES.items():
            if sha(z.read(name))!=digest: raise ValueError(f"compact source hash mismatch: {name}")
        manifest=json.loads(z.read("manifest.json"))
        if str(manifest.get("run_id"))!=RECOVERY_RUN or manifest.get("source_acceptance")!="NOT_ESTABLISHED": raise ValueError("source manifest identity/status mismatch")
        coverage=list(csv.DictReader(io.StringIO(z.read("coverage.csv").decode("utf-8"))))
        if len(coverage)!=1184 or len({r["symbol"] for r in coverage})!=1184: raise ValueError("coverage catalogue mismatch")
        cat_lines=gzip.decompress(z.read("catalogue_snapshot.jsonl.gz")).decode("utf-8").splitlines()
        cat=[json.loads(line) for line in cat_lines]
        instruments={r["symbol"]:r for r in cat if r.get("record_type")=="instrument"}
        if len(instruments)!=1184: raise ValueError("catalogue instrument count mismatch")
        selected=[]
        for r in coverage:
            sym=r["symbol"]; ins=instruments.get(sym)
            if not ins or ins.get("future_type")!=1 or ins.get("quote_coin")!="USDT" or ins.get("settle_coin")!="USDT": continue
            if r.get("candle_source_status") not in {"COMPLETED","REUSED_VALIDATED"}: continue
            if r.get("funding_source_status") not in {"COMPLETED","REUSED_VALIDATED"} or r.get("funding_count_reconciliation")!="PASS": continue
            if int(r.get("candle_missing_internal_days") or -1)!=0: continue
            cpath=r.get("candle_file",""); fpath=r.get("funding_file","")
            if cpath not in members or fpath not in members: continue
            cb=z.read(cpath); fb=z.read(fpath)
            if sha(cb)!=r.get("candle_file_sha256") or sha(fb)!=r.get("funding_file_sha256"): continue
            candles=read_csv_gz(z,cpath); funding=read_csv_gz(z,fpath)
            if len(candles)<730 or len(funding)!=int(r.get("funding_rows") or 0): continue
            if int(r.get("funding_total_count_reported") or -1)!=len(funding): continue
            if int(r.get("funding_duplicate_rows") or -1)!=0: continue
            ts=[int(x["time"]) for x in candles]
            if any(b-a!=86400 for a,b in zip(ts,ts[1:])): continue
            ft=[int(x["settle_time_ms"]) for x in funding]
            if not ft or (max(ft)-min(ft))<365*86400*1000: continue
            if any(b<=a for a,b in zip(ft,ft[1:])): continue
            selected.append((sym,ins,r,candles,funding))
        selected.sort(key=lambda x:x[0])
        if len(selected)!=256: raise ValueError(f"expected exactly 256 eligible USDT perpetuals; found {len(selected)}")
        panel_dir=repo_root/"research/experiments/20261207-mexc-usdt-256-panel"
        rec_dir=repo_root/"data/mexc/acquisition_recoveries"/RECOVERY_RUN
        panel_dir.mkdir(parents=True,exist_ok=True); rec_dir.mkdir(parents=True,exist_ok=True)
        for name in COMPACT_HASHES: (rec_dir/name).write_bytes(z.read(name))
        panel=[]; returns=[]
        for sym,ins,r,candles,funding in selected:
            last=candles[-1]; start=candles[-51]
            end_time=int(last["time"]); start_time=int(start["time"])
            ret=float(last["close"])/float(start["close"])-1
            row={"symbol":sym,"future_type":1,"quote_coin":"USDT","settle_coin":"USDT",
                 "candle_rows":len(candles),"candle_start_utc":datetime.datetime.fromtimestamp(int(candles[0]["time"]),datetime.timezone.utc).isoformat().replace("+00:00","Z"),
                 "candle_end_utc":datetime.datetime.fromtimestamp(end_time,datetime.timezone.utc).isoformat().replace("+00:00","Z"),
                 "funding_rows":len(funding),"funding_first_settle_utc":funding[0]["settle_time_utc"],
                 "funding_last_settle_utc":funding[-1]["settle_time_utc"],
                 "funding_history_days":(int(funding[-1]["settle_time_ms"])-int(funding[0]["settle_time_ms"]))/86400000,
                 "hodl_start_utc":datetime.datetime.fromtimestamp(start_time,datetime.timezone.utc).isoformat().replace("+00:00","Z"),
                 "hodl_end_utc":datetime.datetime.fromtimestamp(end_time,datetime.timezone.utc).isoformat().replace("+00:00","Z"),
                 "hodl_50d_price_return":ret,"funding_included":False}
            panel.append(row); returns.append(ret)
        fields=list(panel[0])
        with (panel_dir/"panel.csv").open("w",newline="",encoding="utf-8") as f:
            w=csv.DictWriter(f,fieldnames=fields,lineterminator="\\n"); w.writeheader(); w.writerows(panel)
        (panel_dir/"panel.json").write_text(json.dumps({"schema_version":1,"source_recovery_run":RECOVERY_RUN,
            "artifact_sha256":ARTIFACT_SHA256,"selection_rule":"USDT perpetual; validated continuous daily candles >=730 rows; zero internal gaps; reconciled funding >=365 elapsed days; lexical symbol order; all 256 eligible contracts; no performance-based selection",
            "source_acceptance":"NOT_ESTABLISHED","historical_universe_acceptance":"NOT_ESTABLISHED","contracts":panel},sort_keys=True,indent=2)+"\\n")
        summary={"contracts":len(panel),"window_start_utc":panel[0]["hodl_start_utc"],"window_end_utc":panel[0]["hodl_end_utc"],
                 "intervals":50,"equal_weight_mean_price_return":mean(returns),"median_price_return":median(returns),
                 "positive_contract_fraction":sum(x>0 for x in returns)/len(returns),
                 "best_symbol":max(panel,key=lambda x:x["hodl_50d_price_return"])["symbol"],
                 "best_return":max(returns),"worst_symbol":min(panel,key=lambda x:x["hodl_50d_price_return"])["symbol"],
                 "worst_return":min(returns),"funding_included":False,"fees_slippage_leverage_excluded":True,
                 "interpretation":"Descriptive equal-weight 50-day price-only HODL comparison across the selected data-eligible current-catalogue cohort; not a strategy backtest or investable return."}
        (panel_dir/"hodl_summary.json").write_text(json.dumps(summary,sort_keys=True,indent=2)+"\\n")
        with (panel_dir/"all_symbol_hodl_50d.csv").open("w",newline="",encoding="utf-8") as f:
            w=csv.DictWriter(f,fieldnames=["symbol","start_utc","end_utc","price_return","funding_included"],lineterminator="\\n");w.writeheader()
            for x in panel:w.writerow({"symbol":x["symbol"],"start_utc":x["hodl_start_utc"],"end_utc":x["hodl_end_utc"],"price_return":format(x["hodl_50d_price_return"],".12g"),"funding_included":"false"})
        md=["# MEXC 256-contract USDT perpetual panel — 50-day HODL comparison","",
            f"- Contracts: {summary['contracts']}","- Window: "+summary["window_start_utc"]+" to "+summary["window_end_utc"]+" (50 daily intervals)",
            f"- Equal-weight mean price return: {summary['equal_weight_mean_price_return']:.4%}",
            f"- Median price return: {summary['median_price_return']:.4%}",
            f"- Positive contracts: {summary['positive_contract_fraction']:.1%}",
            f"- Best: {summary['best_symbol']} ({summary['best_return']:.4%})",
            f"- Worst: {summary['worst_symbol']} ({summary['worst_return']:.4%})","",
            "Price-only comparison: funding, fees, slippage, leverage and execution are excluded. This is not a strategy backtest.",
            "Selection uses current catalogue and observed historical coverage; survivorship and historical-universe acceptance remain unresolved. Source acceptance and historical-universe acceptance are NOT_ESTABLISHED.",""]
        (panel_dir/"HODL-50D.md").write_text("\\n".join(md))
        return {"recovery_dir":str(rec_dir),"panel_dir":str(panel_dir),"summary":summary}
def main():
    p=argparse.ArgumentParser();p.add_argument("--archive",required=True);p.add_argument("--repo-root",default=".");a=p.parse_args()
    print(json.dumps(build(a.archive,a.repo_root),sort_keys=True,indent=2))
if __name__=="__main__": main()
