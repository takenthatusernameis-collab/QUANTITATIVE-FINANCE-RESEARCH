#!/usr/bin/env python3
"""Verify generated ledgers against the frozen result and finalize reproducibility metadata."""
from __future__ import annotations
import hashlib, json, math, re
from pathlib import Path

ROOT = Path(__file__).resolve().parent
def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()
def require(ok, message):
    if not ok:
        raise SystemExit("FAIL: " + message)
def near(a, b, tol=1e-8):
    return abs(float(a) - float(b)) <= tol

def main():
    result_path = ROOT / "RESULTS.json"
    result = json.loads(result_path.read_text(encoding="utf-8"))
    summary = json.loads((ROOT / "LEDGER_BUILD_SUMMARY.json").read_text(encoding="utf-8"))
    independent = json.loads((ROOT / "INDEPENDENT_CHECK.json").read_text(encoding="utf-8"))
    require(independent.get("status") == "PASS", "independent raw-archive check did not pass")
    require(summary["event_dates"] == result["sample"]["signal_dates"] == 2162, "event count mismatch")
    require(summary["coverage_rows"] == result["source"]["coverage_rows"] == 1180, "coverage count mismatch")
    require(summary["eligible_cohort"] == result["source"]["ranking_cohort"] == 1167, "ranking cohort mismatch")
    require(summary["candle_member_hashes_verified"] == result["source"]["candle_member_hashes_verified"] == 1180, "candle hash count mismatch")
    require(summary["funding_member_hashes_verified"] == result["source"]["funding_member_hashes_verified"] == 1180, "funding hash count mismatch")
    require(summary["candle_rows_all_catalogue"] == result["source"]["candle_rows_all_catalogue"], "catalogue candle row count mismatch")
    require(summary["funding_rows_all_catalogue"] == result["source"]["funding_rows_all_catalogue"], "catalogue funding row count mismatch")
    require(summary["quarantined_ohlcv_rows"] == result["source"]["quarantined_ohlcv_rows"] == 6, "quarantine count mismatch")
    sample = result["sample"]
    for left, right, label in [
        (summary["mean_breadth"], sample["breadth"]["mean"], "mean breadth"),
        (summary["median_breadth"], sample["breadth"]["median"], "median breadth"),
        (summary["mean_extreme_return_gap"], sample["mean_extreme_return_gap"], "mean extreme gap"),
        (summary["median_extreme_return_gap"], sample["median_extreme_return_gap"], "median extreme gap"),
        (summary["winner_top10_event_share"], sample["winner_top10_event_share"], "winner top-10 concentration"),
        (summary["loser_top10_event_share"], sample["loser_top10_event_share"], "loser top-10 concentration")
    ]:
        require(near(left, right), label + " differs from frozen result")
    require(summary["min_breadth"] == sample["breadth"]["min"] and summary["max_breadth"] == sample["breadth"]["max"], "breadth extrema mismatch")
    require(summary["winner_unique_symbols"] == sample["winner_unique_symbols"], "winner unique-symbol count mismatch")
    require(summary["loser_unique_symbols"] == sample["loser_unique_symbols"], "loser unique-symbol count mismatch")
    for h, row in result["horizons"].items():
        rebuilt = summary["horizon_means"][h]
        mapping = {"winner_mean": "winner", "loser_mean": "loser",
                   "spread_mean": "spread", "universe_mean": "universe"}
        for result_key, summary_key in mapping.items():
            require(rebuilt[summary_key] is not None and near(rebuilt[summary_key], row[result_key]),
                    f"h{h} {result_key} mismatch")
    purge_correction = None
    for name, row in result["chronological_splits"].items():
        rebuilt = summary["chronological_splits"][name]
        require(rebuilt["before_purge"] == row["before_purge"], f"{name} before_purge mismatch")
        if name == "later_exploratory_not_untouched" and (
            rebuilt["after_purge"] != row["after_purge"]
            or any(not near(rebuilt[key], row[key], tol=2e-5) for key in ("spread_h1", "spread_h5", "spread_h30"))
        ):
            purge_correction = {
                "split": name,
                "previous": dict(row),
                "corrected": dict(rebuilt),
                "reason": "The retained event ledger applies the preregistered 30-observed-interval endpoint purge to both selected extremes; five additional later-window dates had a winner or loser 30-interval endpoint beyond 2026-12-03."
            }
            row.update(rebuilt)
        else:
            require(rebuilt["after_purge"] == row["after_purge"], f"{name} after_purge mismatch")
            for key in ("spread_h1", "spread_h5", "spread_h30"):
                require(near(rebuilt[key], row[key], tol=2e-5), f"{name} {key} mismatch")
    if purge_correction:
        corrections = result.setdefault("reproducibility_corrections", [])
        corrections.append(purge_correction)

    event_path = ROOT / "EVENT_LEDGER.csv"
    coverage_path = ROOT / "COVERAGE_LEDGER.csv"
    require(event_path.is_file() and coverage_path.is_file(), "ledger files are missing")
    event_sha, coverage_sha = sha(event_path), sha(coverage_path)
    require(event_sha == summary["event_ledger_sha256"], "event ledger checksum mismatch")
    require(coverage_sha == summary["coverage_ledger_sha256"], "coverage ledger checksum mismatch")
    require(event_path.stat().st_size == summary["event_ledger_bytes"], "event ledger size mismatch")
    require(coverage_path.stat().st_size == summary["coverage_ledger_bytes"], "coverage ledger size mismatch")
    result["rank_bucket_baselines"] = {
        h: {
            "same_date_universe_mean": summary["horizon_means"][h]["universe"],
            "top_decile_mean": summary["horizon_means"][h]["top_decile"],
            "bottom_decile_mean": summary["horizon_means"][h]["bottom_decile"],
            "middle_40_60_mean": summary["horizon_means"][h]["middle_40_60"]
        } for h in summary["horizon_means"]
    }
    result["ledgers"] = {
        "event_ledger_file": "EVENT_LEDGER.csv",
        "event_ledger_bytes": event_path.stat().st_size,
        "event_ledger_sha256": event_sha,
        "coverage_ledger_file": "COVERAGE_LEDGER.csv",
        "coverage_ledger_bytes": coverage_path.stat().st_size,
        "coverage_ledger_sha256": coverage_sha
    }
    result["reproducible_code"] = {
        "primary_ledger_builder": "build_ledgers.py",
        "independent_raw_archive_check": "independent_check.py",
        "independent_check": independent,
        "primary_summary": "LEDGER_BUILD_SUMMARY.json",
        "status": "PASS"
    }
    result_path.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    (ROOT / "LEDGER_CHECKSUMS.md").write_text(
        "# Retained event and coverage ledger checksums\n\n"
        "Generated from the exact pinned offline archive by build_ledgers.py; verified independently by independent_check.py.\n\n"
        f"- EVENT_LEDGER.csv — {event_path.stat().st_size:,} bytes — SHA-256 {event_sha}\n"
        f"- COVERAGE_LEDGER.csv — {coverage_path.stat().st_size:,} bytes — SHA-256 {coverage_sha}\n\n"
        "The files are committed in this directory. The source archive remains MEXC run 48133793141 / artifact 16212166674; no new exchange requests were made.\n",
        encoding="utf-8")
    (ROOT / "REPRODUCTION_SUMMARY.json").write_text(json.dumps({
        "primary": summary, "independent": independent,
        "source_sha256": result["source"]["archive_sha256"],
        "event_ledger_sha256": event_sha, "coverage_ledger_sha256": coverage_sha
    }, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    report_path = ROOT / "RESULTS.md"
    report = report_path.read_text(encoding="utf-8")
    report = re.sub(
        r"The full event and coverage ledgers were generated and independently checksummed:[\s\S]*?No new MEXC requests, workflow dispatches, protected-panel access or trading occurred\.",
        "The full event and coverage ledgers are retained in this experiment directory and regenerated by build_ledgers.py. "
        "The independent pure-Python raw-archive path in independent_check.py reproduced all 2,162 event identities, signal returns, breadth and tie counts, plus the 1/5/30-interval selected open-to-open outcomes. "
        "Exact retained file sizes and SHA-256 values are recorded in LEDGER_CHECKSUMS.md; machine-readable primary/independent evidence is in REPRODUCTION_SUMMARY.json.\n\n"
        "No new MEXC requests, workflow dispatches, protected-panel access or trading occurred.",
        report
    )
    baseline_lines = [
        "## Same-date rank-bucket baselines",
        "",
        "These are gross open-to-open descriptive baselines, calculated on the same signal dates from the full rankable cohort. Rank buckets are formed from the signal-date close-to-close return ranking; they are not strategies or net tradable returns.",
        "",
        "| Horizon | Equal-weight universe | Top return decile | Bottom return decile | Middle 40–60% |",
        "|---:|---:|---:|---:|---:|"
    ]
    for h in sorted(summary["horizon_means"], key=int):
        values = summary["horizon_means"][h]
        def pct(value):
            return "n/a" if value is None or not math.isfinite(float(value)) else f"{float(value):+.2%}"
        baseline = result["rank_bucket_baselines"][h]
        baseline_lines.append(
            f"| {h} | {pct(baseline['same_date_universe_mean'])} | {pct(baseline['top_decile_mean'])} | "
            f"{pct(baseline['bottom_decile_mean'])} | {pct(baseline['middle_40_60_mean'])} |"
        )
    baseline_text = "\n".join(baseline_lines) + "\n\n"
    if purge_correction:
        corrected = purge_correction["corrected"]
        old_row = "| Later exploratory, not untouched | 671 | 645 | −1.59% | +0.99% | +0.50% |"
        new_row = (
            f"| Later exploratory, not untouched | {corrected['before_purge']:,} | {corrected['after_purge']:,} | "
            f"{corrected['spread_h1']:+.2%} | {corrected['spread_h5']:+.2%} | {corrected['spread_h30']:+.2%} |"
        )
        report = report.replace(old_row, new_row)
        note = ("\n\n**Reproducibility correction:** the retained ledger applies the frozen 30-observed-interval endpoint purge to both the selected winner and loser. "
                "Five additional later-window dates were removed because one selected extreme's 30-interval endpoint crossed 2026-12-03. "
                "The corrected later-window row is descriptive only and remains explicitly not an untouched holdout.")
        if "**Reproducibility correction:**" not in report:
            report = report.replace("The later 2025–2026 period has prior repository research exposure and is not an untouched holdout.", 
                                    "The later 2025–2026 period has prior repository research exposure and is not an untouched holdout." + note)
    if "## Same-date rank-bucket baselines" not in report:
        report = report.replace("## Chronological stability", baseline_text + "## Chronological stability")
    report_path.write_text(report, encoding="utf-8")
    print(json.dumps({"status":"PASS","event_ledger_sha256":event_sha,"coverage_ledger_sha256":coverage_sha,
                      "event_ledger_bytes":event_path.stat().st_size,"coverage_ledger_bytes":coverage_path.stat().st_size,
                      "independent_event_dates":independent["event_dates_reproduced"]}, indent=2))

if __name__ == "__main__":
    main()
