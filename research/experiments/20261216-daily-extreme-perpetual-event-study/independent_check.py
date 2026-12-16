#!/usr/bin/env python3
"""Independent pure-Python raw-CSV verification of the retained event ledger."""
from __future__ import annotations
import argparse, bisect, csv, gzip, hashlib, io, json, zipfile
from pathlib import Path
from datetime import datetime, timezone

EXPECTED_SHA = "eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de"
HORIZONS = (1, 5, 30)

def sha(data):
    return hashlib.sha256(data).hexdigest()

def close(a, b, tol=1e-10):
    if a == "" or b == "":
        return a == b
    return abs(float(a) - float(b)) <= tol

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--archive", required=True)
    ap.add_argument("--event-ledger", required=True)
    ap.add_argument("--coverage-ledger", required=True)
    ap.add_argument("--output", required=True)
    args = ap.parse_args()
    archive = Path(args.archive).read_bytes()
    if sha(archive) != EXPECTED_SHA:
        raise SystemExit("independent archive SHA mismatch")
    with zipfile.ZipFile(io.BytesIO(archive)) as z:
        if z.testzip() is not None:
            raise SystemExit("independent ZIP CRC failure")
        manifest = json.loads(z.read("manifest.json"))
        catalogue = json.loads(z.read("raw/contract_detail.json"))["data"]
        coverage = {r["symbol"]: r for r in csv.DictReader(io.StringIO(z.read("coverage.csv").decode()))}
        eligible = sorted((r for r in catalogue
            if int(r.get("futureType", 0)) == 1
            and int(r.get("positionOpenType", 0)) in (2, 3)
            and int(r.get("state", 0)) == 0
            and r.get("apiAllowed") is not False
            and str(r.get("symbol", "")).strip()), key=lambda r: r["symbol"])
        if str(manifest.get("run_id")) != "48133793141" or len(catalogue) != 1180 or len(eligible) != 1167:
            raise SystemExit("independent catalogue/cohort mismatch")
        if len(coverage) != 1180:
            raise SystemExit("independent coverage count mismatch")
        # Independent parser: per-symbol timestamp-sorted Python tuples, not the
        # primary date-grid matrices or its ranking implementation.
        bars = {}
        member_hashes = 0
        for meta in eligible:
            symbol = meta["symbol"]
            cov = coverage[symbol]
            cb = z.read(cov["candle_file"])
            fb = z.read(cov["funding_file"])
            if sha(cb) != cov["candle_file_sha256"] or sha(fb) != cov["funding_file_sha256"]:
                raise SystemExit(symbol + ": independent member hash mismatch")
            member_hashes += 1
            with gzip.GzipFile(fileobj=io.BytesIO(cb)) as gz:
                parsed = []
                for row in csv.DictReader(io.TextIOWrapper(gz, encoding="utf-8")):
                    parsed.append((int(row["time"]), float(row["open"]), float(row["high"]),
                                   float(row["low"]), float(row["close"])))
            bars[symbol] = parsed
        if member_hashes != 1167:
            raise SystemExit("independent member hash count mismatch")

    with Path(args.event_ledger).open(newline="", encoding="utf-8") as handle:
        ledger = list(csv.DictReader(handle))
    with Path(args.coverage_ledger).open(newline="", encoding="utf-8") as handle:
        coverage_ledger = list(csv.DictReader(handle))
    if len(ledger) != 2162 or len(coverage_ledger) != 1180:
        raise SystemExit(f"retained ledger row-count mismatch: events={len(ledger)} coverage={len(coverage_ledger)}")

    times_by_symbol = {symbol: [row[0] for row in rows] for symbol, rows in bars.items()}
    checks = 0
    selected_horizon_checks = 0
    for event in ledger:
        signal_ts = int(event["signal_ts"])
        rankable = []
        for symbol, rows in bars.items():
            times = times_by_symbol[symbol]
            pos = bisect.bisect_left(times, signal_ts)
            if pos <= 0 or pos >= len(rows):
                continue
            current, previous = rows[pos], rows[pos - 1]
            if current[0] != signal_ts or current[0] - previous[0] != 86400:
                continue
            if previous[4] <= 0 or current[4] <= 0:
                continue
            rankable.append((current[4] / previous[4] - 1.0, symbol))
        rankable.sort(key=lambda x: (x[0], x[1]))
        if not rankable:
            raise SystemExit(f"{event['signal_date']}: independent rank set is empty")
        winner_ret = rankable[-1][0]
        loser_ret = rankable[0][0]
        winner_symbol = min(symbol for value, symbol in rankable if value == winner_ret)
        loser_symbol = min(symbol for value, symbol in rankable if value == loser_ret)
        if winner_symbol != event["winner_symbol"] or loser_symbol != event["loser_symbol"]:
            raise SystemExit(f"{event['signal_date']}: independent extreme identity mismatch")
        if len(rankable) != int(event["breadth"]):
            raise SystemExit(f"{event['signal_date']}: independent breadth mismatch")
        if not close(winner_ret, event["winner_signal_return"]) or not close(loser_ret, event["loser_signal_return"]):
            raise SystemExit(f"{event['signal_date']}: independent signal return mismatch")
        if sum(x[0] == winner_ret for x in rankable) != int(event["winner_ties"]):
            raise SystemExit(f"{event['signal_date']}: independent winner tie mismatch")
        if sum(x[0] == loser_ret for x in rankable) != int(event["loser_ties"]):
            raise SystemExit(f"{event['signal_date']}: independent loser tie mismatch")
        checks += 1
        for side, symbol in (("winner", winner_symbol), ("loser", loser_symbol)):
            rows = bars[symbol]
            times = times_by_symbol[symbol]
            entry_pos = bisect.bisect_right(times, signal_ts)
            for horizon in HORIZONS:
                exit_pos = entry_pos + horizon
                key = f"{side}_h{horizon}"
                expected = event.get(key + "_return", "")
                if entry_pos >= len(rows) or exit_pos >= len(rows):
                    if expected != "":
                        raise SystemExit(f"{event['signal_date']} {key}: ledger has outcome without raw path")
                    continue
                entry, exit_row = rows[entry_pos], rows[exit_pos]
                value = exit_row[1] / entry[1] - 1.0 if entry[1] > 0 else float("nan")
                if not close(value, expected):
                    raise SystemExit(f"{event['signal_date']} {key}: raw open-to-open mismatch")
                if int(event[key + "_entry_ts"]) != entry[0] or int(event[key + "_exit_ts"]) != exit_row[0]:
                    raise SystemExit(f"{event['signal_date']} {key}: timestamp mismatch")
                selected_horizon_checks += 1

    report = {
        "status": "PASS",
        "archive_sha256": EXPECTED_SHA,
        "eligible_members_rehashed": member_hashes,
        "event_ledger_rows": len(ledger),
        "coverage_ledger_rows": len(coverage_ledger),
        "event_dates_reproduced": checks,
        "winner_loser_identity_signal_breadth_tie_checks": checks,
        "selected_horizon_open_outcomes_reproduced": selected_horizon_checks,
        "independent_method": "pure-Python per-symbol timestamp lists, bisect-based adjacency/next-observed-open lookup, and independent tuple sorting"
    }
    Path(args.output).write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2, sort_keys=True))

if __name__ == "__main__":
    main()
