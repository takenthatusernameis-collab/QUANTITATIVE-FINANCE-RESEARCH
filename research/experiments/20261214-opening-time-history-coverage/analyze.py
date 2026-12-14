#!/usr/bin/env python3
"""Offline reproducible MEXC opening-time/history-coverage diagnostic."""
import argparse, csv, hashlib, io, json, random, statistics, zipfile
from collections import defaultdict

EXPECTED = "eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de"
SEED_PERM = 20261214
SEED_BOOT = 20261215
REPS = 10000

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--archive", required=True)
    args = ap.parse_args()
    raw = open(args.archive, "rb").read()
    assert hashlib.sha256(raw).hexdigest() == EXPECTED
    z = zipfile.ZipFile(io.BytesIO(raw))
    assert z.testzip() is None
    catalogue = json.loads(z.read("raw/contract_detail.json"))["data"]
    coverage = {r["symbol"]: r for r in csv.DictReader(io.StringIO(z.read("coverage.csv").decode()))}
    eligible = [m for m in catalogue if m.get("futureType") == 1
                and m.get("positionOpenType") in (2, 3) and m.get("state") == 0
                and m.get("apiAllowed") is not False and m.get("symbol")]
    assert len(catalogue) == 1180 and len(eligible) == 1167
    rows = []
    for m in eligible:
        c = coverage[m["symbol"]]
        rows.append({
            "symbol": m["symbol"],
            "known": str(c["opening_time_known"]).lower() == "true",
            "valid_rows": int(c["candle_rows"]) - int(c["candle_quarantined_rows"] or 0),
            "stratum": (str(m.get("typeLabel", "")), str(m.get("quoteCoin", ""))),
        })
    assert len(rows) == 1167
    groups = defaultdict(list)
    for r in rows:
        groups[r["stratum"]].append(r)
    mixed = {k: v for k, v in groups.items()
             if any(x["known"] for x in v) and any(not x["known"] for x in v)}
    def stat(g):
        num = den = 0.0
        for v in g.values():
            a = [x["valid_rows"] for x in v if x["known"]]
            b = [x["valid_rows"] for x in v if not x["known"]]
            w = len(v)
            num += w * (statistics.mean(a) - statistics.mean(b))
            den += w
        return num / den
    observed = stat(mixed)
    rng = random.Random(SEED_PERM)
    perm = []
    for _ in range(REPS):
        g = {}
        for k, v in mixed.items():
            flags = [x["known"] for x in v]
            rng.shuffle(flags)
            g[k] = [dict(x, known=f) for x, f in zip(v, flags)]
        perm.append(stat(g))
    p = (1 + sum(abs(x) >= abs(observed) for x in perm)) / (REPS + 1)
    rng = random.Random(SEED_BOOT)
    boot = []
    for _ in range(REPS):
        g = {}
        for k, v in mixed.items():
            a = [x for x in v if x["known"]]
            b = [x for x in v if not x["known"]]
            g[k] = [rng.choice(a) for _ in a] + [rng.choice(b) for _ in b]
        boot.append(stat(g))
    boot.sort()
    lo, hi = boot[int(.025 * REPS)], boot[int(.975 * REPS) - 1]
    known = [x["valid_rows"] for x in rows if x["known"]]
    unknown = [x["valid_rows"] for x in rows if not x["known"]]
    print(json.dumps({
        "archive_sha256": EXPECTED, "catalogue": len(catalogue), "eligible": len(rows),
        "known_n": len(known), "unknown_n": len(unknown),
        "known_mean": statistics.mean(known), "unknown_mean": statistics.mean(unknown),
        "known_median": statistics.median(known), "unknown_median": statistics.median(unknown),
        "mixed_strata": len(mixed), "mixed_n": sum(map(len, mixed.values())),
        "stratified_mean_difference_known_minus_unknown": observed,
        "permutation_repetitions": REPS, "permutation_p_two_sided": p,
        "bootstrap_repetitions": REPS, "bootstrap_ci95": [lo, hi],
        "disposition": "TEST_COMPLETED_ADVANCE",
        "claim_class": "operational_source_coverage_only_not_forecast_not_alpha"
    }, indent=2, sort_keys=True))

if __name__ == "__main__":
    main()
