#!/usr/bin/env python3
"""Deterministically compress validated multi-window tracker ledgers."""
from __future__ import annotations
import argparse, csv, gzip, hashlib, io, json
from pathlib import Path

FORMATION_WINDOWS=(1,3,5,7,14,30)
CSV_NAMES=[*(f"EVENT_LEDGER_L{L:02d}.csv" for L in FORMATION_WINDOWS),
           "COVERAGE_LEDGER.csv","DATE_WINDOW_COVERAGE.csv","SUMMARY_36_CELLS.csv"]

def sha(data: bytes)->str:
    return hashlib.sha256(data).hexdigest()

def compress_deterministically(data: bytes)->bytes:
    target=io.BytesIO()
    with gzip.GzipFile(filename="",mode="wb",fileobj=target,compresslevel=9,mtime=0) as stream:
        stream.write(data)
    packed=target.getvalue()
    if gzip.decompress(packed)!=data:
        raise RuntimeError("gzip round-trip mismatch")
    return packed

def count_rows(data: bytes)->int:
    return sum(1 for _ in csv.DictReader(io.StringIO(data.decode("utf-8"))))


def finalize_supertrend_overlay(root: Path)->dict:
    overlay=root/"supertrend_overlay"
    results_path=overlay/"RESULTS.json"
    independent_path=overlay/"INDEPENDENT_CHECK.json"
    if not results_path.is_file() or not independent_path.is_file():
        raise SystemExit("Supertrend results and independent check must exist before compression")
    independent=json.loads(independent_path.read_text())
    if (independent.get("status")!="PASS" or independent.get("summary_cells_reproduced")!=36
            or independent.get("event_rows_reproduced")!=12918):
        raise SystemExit("Supertrend independent reproduction is not a complete PASS")
    results=json.loads(results_path.read_text())
    if results.get("experiment_id")!="20261217-supertrend-extreme-gainer-continuation":
        raise SystemExit("unexpected Supertrend overlay identity")
    names=[*(f"EVENT_LEDGER_L{L:02d}.csv" for L in FORMATION_WINDOWS),"SUMMARY_36_CELLS.csv"]
    infos=[]
    for name in names:
        raw_path=overlay/name
        packed_path=overlay/(name+".gz")
        if raw_path.is_file():
            raw=raw_path.read_bytes()
            rows=count_rows(raw)
            packed=compress_deterministically(raw)
            packed_path.write_bytes(packed)
            if gzip.decompress(packed_path.read_bytes())!=raw:
                raise SystemExit(f"Supertrend compressed ledger round-trip failed: {name}")
            raw_path.unlink()
        elif packed_path.is_file():
            packed=packed_path.read_bytes()
            raw=gzip.decompress(packed)
            rows=count_rows(raw)
        else:
            raise SystemExit(f"missing Supertrend ledger: {name}")
        infos.append({
            "path":packed_path.name,"rows":rows,"uncompressed_bytes":len(raw),
            "uncompressed_sha256":sha(raw),"bytes":len(packed),"sha256":sha(packed),
        })
    by_name={item["path"].removesuffix(".gz"):item for item in infos}
    results["event_ledgers"]={str(L):by_name[f"EVENT_LEDGER_L{L:02d}.csv"] for L in FORMATION_WINDOWS}
    results["summary_36_cells"]=by_name["SUMMARY_36_CELLS.csv"]
    results["compressed_ledgers"]=infos
    results["durable_persistence"]={
        "status":"PASS","format":"deterministic gzip CSV",
        "all_uncompressed_csv_removed":True,"ledger_count":len(infos),
        "independent_trade_field_checks":independent["trade_field_checks"],
        "independent_summary_metric_checks":independent["summary_metric_checks"],
    }
    results_path.write_text(json.dumps(results,indent=2,sort_keys=True)+"\n",encoding="utf-8")
    lines=[
        "# Supertrend overlay compressed-ledger checksums","",
        f"Source archive SHA-256: {results['source']['archive_sha256']}","",
        "| File | Rows | Compressed bytes | SHA-256 |",
        "|---|---:|---:|---|",
    ]
    for item in infos:
        lines.append(f"| {item['path']} | {item['rows']:,} | {item['bytes']:,} | {item['sha256']} |")
    (overlay/"LEDGER_CHECKSUMS.md").write_text("\n".join(lines)+"\n",encoding="utf-8")
    report=overlay/"RESULTS.md"
    existing=report.read_text(encoding="utf-8")
    section=[
        "","## Durable compressed ledgers","",
        "Six formation-window event ledgers and the 36-cell summary are retained as deterministic gzip CSV files. The raw CSV intermediates were verified and removed after independent raw-archive reproduction.","",
        "| File | Rows | Compressed bytes | SHA-256 |",
        "|---|---:|---:|---|",
    ]
    for item in infos:
        section.append(f"| {item['path']} | {item['rows']:,} | {item['bytes']:,} | {item['sha256']} |")
    if "## Durable compressed ledgers" in existing:
        existing=existing[:existing.index("## Durable compressed ledgers")].rstrip()+"\n"
    report.write_text(existing.rstrip()+"\n"+"\n".join(section)+"\n",encoding="utf-8")
    print(f"PASS: compressed and verified {len(infos)} Supertrend overlay ledgers")
    print(f"Independent Supertrend reproduction: {independent['event_rows_reproduced']} event rows, {independent['trade_field_checks']} trade fields, {independent['summary_cells_reproduced']} summary cells")
    return {"status":"PASS","ledger_count":len(infos),"summary_cells":36,"event_rows":independent["event_rows_reproduced"]}


def main()->int:
    ap=argparse.ArgumentParser()
    ap.add_argument("--output-dir",required=True,type=Path)
    args=ap.parse_args()
    root=args.output_dir
    results_path=root/"RESULTS.json"
    build_path=root/"BUILD_SUMMARY.json"
    if not results_path.is_file() or not (root/"INDEPENDENT_CHECK.json").is_file():
        raise SystemExit("primary results and independent check must exist before compression")
    independent=json.loads((root/"INDEPENDENT_CHECK.json").read_text())
    if independent.get("status")!="PASS" or independent.get("full_36_cell_summary_matches")!=36:
        raise SystemExit("independent reproduction is not a complete PASS")
    results=json.loads(results_path.read_text())
    if results.get("disposition")!="TEST_COMPLETED_INCONCLUSIVE_DESCRIPTIVE":
        raise SystemExit("unexpected tracker disposition")
    infos=[]
    for name in CSV_NAMES:
        raw_path=root/name
        packed_path=root/(name+".gz")
        if raw_path.is_file():
            raw=raw_path.read_bytes()
            rows=count_rows(raw)
            packed=compress_deterministically(raw)
            packed_path.write_bytes(packed)
            if gzip.decompress(packed_path.read_bytes())!=raw:
                raise SystemExit(f"compressed ledger round-trip failed: {name}")
            raw_path.unlink()
        elif packed_path.is_file():
            packed=packed_path.read_bytes()
            raw=gzip.decompress(packed)
            rows=count_rows(raw)
        else:
            raise SystemExit(f"missing ledger: {name}")
        infos.append({"path":packed_path.name,"rows":rows,"uncompressed_bytes":len(raw),
                      "uncompressed_sha256":sha(raw),"bytes":len(packed),"sha256":sha(packed)})
    by_name={x["path"].removesuffix(".gz"):x for x in infos}
    results["event_ledgers"]={str(L):by_name[f"EVENT_LEDGER_L{L:02d}.csv"] for L in FORMATION_WINDOWS}
    results["coverage"]["member_ledger"]=by_name["COVERAGE_LEDGER.csv"]
    results["coverage"]["date_window_ledger"]=by_name["DATE_WINDOW_COVERAGE.csv"]
    results["summary_36_cells_ledger"]=by_name["SUMMARY_36_CELLS.csv"]
    results["compressed_ledgers"]=infos
    results["durable_persistence"]={"status":"PASS","format":"deterministic gzip CSV",
        "all_uncompressed_csv_removed":True,"ledger_count":len(infos)}
    results_path.write_text(json.dumps(results,indent=2,sort_keys=True)+"\n")
    if build_path.is_file():
        build=json.loads(build_path.read_text())
        build["event_ledgers"]=results["event_ledgers"]
        build["coverage_ledger"]=results["coverage"]["member_ledger"]
        build["date_window_coverage"]=results["coverage"]["date_window_ledger"]
        build["summary_36_cells_ledger"]=results["summary_36_cells_ledger"]
        build["compressed_ledgers"]=infos
        build_path.write_text(json.dumps(build,indent=2,sort_keys=True)+"\n")
    lines=["# Multi-window tracker compressed-ledger checksums","","",
           f"Source archive SHA-256: `{results['source']['zip_sha256']}`","",
           "| File | Rows | Compressed bytes | SHA-256 |","|---|---:|---:|---|"]
    for x in infos:
        lines.append(f"| `{x['path']}` | {x['rows']:,} | {x['bytes']:,} | `{x['sha256']}` |")
    (root/"LEDGER_CHECKSUMS.md").write_text("\n".join(lines)+"\n")
    report=root/"RESULTS.md"
    existing=report.read_text() if report.is_file() else "# Multi-window tracker results\n"
    section="\n## Durable compressed ledgers\n\nFull event, source-coverage, date/window-coverage and 36-cell summary ledgers are retained as deterministic gzip CSV files. The uncompressed build intermediates were verified and removed after independent reproduction.\n\n| File | Rows | Compressed bytes | SHA-256 |\n|---|---:|---:|---|\n"
    section+="".join(f"| `{x['path']}` | {x['rows']:,} | {x['bytes']:,} | `{x['sha256']}` |\n" for x in infos)
    if "## Durable compressed ledgers" in existing:
        existing=existing[:existing.index("## Durable compressed ledgers")].rstrip()+"\n"
    report.write_text(existing.rstrip()+"\n"+section,encoding="utf-8")
    overlay_persistence = finalize_supertrend_overlay(root)
    print(f"PASS: compressed and verified {len(infos)} tracker ledgers")
    print(f"Independent reproduction: {independent['event_selections_reproduced']} selections; {independent['full_36_cell_summary_matches']} cells; legacy rows {independent['legacy_one_day_compatibility_rows']}")
    if build_path.is_file():
        build = json.loads(build_path.read_text())
        build["supertrend_overlay_persistence"] = overlay_persistence
        build_path.write_text(json.dumps(build,indent=2,sort_keys=True)+"\n")
    return 0

if __name__=="__main__":
    raise SystemExit(main())
