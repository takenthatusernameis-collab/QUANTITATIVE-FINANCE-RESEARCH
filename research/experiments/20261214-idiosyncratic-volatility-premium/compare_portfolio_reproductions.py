#!/usr/bin/env python3
"""Compare primary pandas and independent NumPy portfolio reconstructions."""
from __future__ import annotations
import argparse, csv, json
from pathlib import Path
import math

FLOAT_FIELDS = (
    "long_gross", "short_pnl_gross", "gross_spread", "cost13", "net_no_funding",
    "funding_partial", "net_observed_funding_partial", "long_only_net13",
    "hash_mn_net13", "funding_coverage_fraction", "turnover",
    "valid_long_fraction", "valid_short_fraction"
)
INTEGER_FIELDS = ("n", "k", "funding_covered_slots", "funding_events")

def read_csv(path):
    with Path(path).open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--primary-summary", required=True)
    ap.add_argument("--independent-summary", required=True)
    ap.add_argument("--primary-daily", required=True)
    ap.add_argument("--independent-daily", required=True)
    ap.add_argument("--reference", required=True)
    args = ap.parse_args()
    p = json.loads(Path(args.primary_summary).read_text())
    i = json.loads(Path(args.independent_summary).read_text())
    ref = json.loads(Path(args.reference).read_text())
    pr, ir = read_csv(args.primary_daily), read_csv(args.independent_daily)
    if len(pr) != 317 or len(ir) != 317 or len(pr) != len(ir):
        raise SystemExit(f"unexpected sleeve-date row count: primary={len(pr)} independent={len(ir)}")
    max_diff = 0.0
    for row_no, (a, b) in enumerate(zip(pr, ir), 1):
        for key in ("date", "sleeve"):
            if a[key] != b[key]:
                raise SystemExit(f"row {row_no}: {key} mismatch")
        for key in INTEGER_FIELDS:
            if int(a[key]) != int(b[key]):
                raise SystemExit(f"row {row_no}: {key} mismatch")
        for key in FLOAT_FIELDS:
            diff = abs(float(a[key]) - float(b[key]))
            max_diff = max(max_diff, diff)
            if diff > 1e-10:
                raise SystemExit(f"row {row_no}: {key} differs by {diff}")
    compare_keys = (
        "gross_mean_per_5d", "cost_mean_per_5d", "net_no_funding_mean_per_5d",
        "partial_funding_adjustment_mean_per_5d", "net_observed_funding_partial_mean_per_5d",
        "long_only_benchmark_mean_per_5d", "hash_market_neutral_benchmark_mean_per_5d"
    )
    for key in compare_keys:
        diff = abs(float(p[key]) - float(i[key]))
        max_diff = max(max_diff, diff)
        if diff > 1e-10:
            raise SystemExit(f"summary {key} differs by {diff}")
    expected = ref["composite"]
    reference_map = {
        "gross_mean_per_5d": "gross_mean_per_5d",
        "cost_mean_per_5d": "mean_cost_per_5d",
        "net_no_funding_mean_per_5d": "net_no_funding_mean_per_5d",
        "partial_funding_adjustment_mean_per_5d": "observed_partial_funding_adjustment_mean_per_5d",
        "net_observed_funding_partial_mean_per_5d": "net_with_observed_funding_only_mean_per_5d",
        "long_only_benchmark_mean_per_5d": "long_only_benchmark_net_mean_per_5d",
        "hash_market_neutral_benchmark_mean_per_5d": "hash_market_neutral_benchmark_net_mean_per_5d"
    }
    for key, ref_key in reference_map.items():
        diff = abs(float(p[key]) - float(expected[ref_key]))
        max_diff = max(max_diff, diff)
        if diff > 1e-10:
            raise SystemExit(f"committed reference {ref_key} differs by {diff}")
    print(json.dumps({"status": "PASS", "sleeve_date_rows": len(pr), "max_abs_row_difference": max_diff,
                      "summary_keys_compared": len(compare_keys), "reference_keys_compared": len(reference_map)}, indent=2))

if __name__ == "__main__":
    main()
