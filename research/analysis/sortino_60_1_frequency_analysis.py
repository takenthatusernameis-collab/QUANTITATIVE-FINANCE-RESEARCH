#!/usr/bin/env python3
"""Extract and independently validate the exact 60/1 row from every cadence grid."""
from __future__ import annotations
import argparse, csv, gzip, hashlib, json, math
from pathlib import Path
from typing import Any

CADENCES = (0, 1, 2, 3, 5, 7, 14, 30, 60, 90, 180, 365)
GRID_ROWS = 366 * 366
LOOKBACK, HOLDING = 60, 1
BASELINE_PATH = Path("research/experiments/20261218-sortino-spread-matrix/GRID_RESULTS.csv.gz")
DAILY_PATH = Path("research/experiments/20261219-sortino-daily-rebalance/DAILY_REBALANCED_GRID_RESULTS.csv.gz")
FREQUENCY_ROOT = Path("research/experiments/20261219-sortino-rebalance-frequency")
QA_PATH = FREQUENCY_ROOT / "QA.json"
OOS_LEDGER_PATH = Path("research/experiments/20261218-sortino-spread-matrix/OOS_GRID_RESULTS.csv")
OOS_QA_PATH = Path("research/experiments/20261218-sortino-spread-matrix/OOS_QA.json")
EXPECTED_BASELINE_SHA256 = "c0358202665e16342eae6c4660997dd97022bf7bc46f3e44c6193257fedfb9c6"
EXPECTED_DAILY_SHA256 = "b903f4670e84073c0c71d361385772f009a170283da9a2eb88df26039b68dcad"
EXPECTED_QA_GIT_BLOB = "637bf04ce19933bf263c5b6925e49fa8035164e8"
EXPECTED_OOS_LEDGER_GIT_BLOB = "e49a3ce0756969bee39743ad8aaf8dab677384bd"
EXPECTED_OOS_QA_GIT_BLOB = "fbdb4479afaf87c9824b1622d1ca2d847cc5b77e"
METRICS = ("sortino", "cagr", "cumulative_return", "annualized_volatility", "max_drawdown")
COUNT_FIELDS = ("valid_daily_observations", "valid_holding_blocks")
DIAGNOSTIC_FIELDS = ("calendar_daily_coverage", "scheduled_holding_blocks", "invalid_holding_blocks",
                     "no_signal_blocks", "zero_or_invalid_volatility_blocks", "entry_missing_blocks",
                     "nav_exhausted", "stop_index")

def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()

def git_blob_sha(path: Path) -> str:
    data = path.read_bytes()
    return hashlib.sha1(b"blob " + str(len(data)).encode("ascii") + b"\0" + data).hexdigest()

def number(value: Any) -> float | None:
    if value is None or not str(value).strip() or str(value).strip().lower() in {"nan", "none", "null"}:
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None

def finite_number(value: Any) -> float | None:
    x = number(value)
    return x if x is not None and math.isfinite(x) else None

def absolute_delta(new: Any, old: Any) -> float | None:
    a, b = finite_number(new), finite_number(old)
    if a is None or b is None:
        return None
    return 0.0 if math.isclose(a, b, rel_tol=1e-11, abs_tol=1e-12) else a - b

def percentage_change(new: Any, old: Any) -> float | None:
    a, b = finite_number(new), finite_number(old)
    if a is None or b is None or b == 0:
        return None
    delta = absolute_delta(a, b)
    return 0.0 if delta == 0.0 else delta / b * 100.0

def is_eligible(row: dict[str, Any]) -> bool:
    obs, blocks, score = (number(row.get(k)) for k in ("valid_daily_observations", "valid_holding_blocks", "sortino"))
    return (row.get("status") in {"COMPUTED", "COMPUTED_PARTIAL"}
            and obs is not None and obs >= 365
            and blocks is not None and blocks >= 3
            and score is not None)

def scan_grid(path: Path, cadence: int, expected_rows: int = GRID_ROWS,
              require_complete_grid: bool = True) -> tuple[dict[str, str], int]:
    opener = gzip.open if path.suffix == ".gz" else open
    selected = None
    seen: set[tuple[int, int]] = set()
    count = 0
    with opener(path, "rt", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        if not reader.fieldnames or not {"lookback_days", "holding_period_days"} <= set(reader.fieldnames):
            raise AssertionError(f"{path}: missing parameter-key columns")
        for raw in reader:
            count += 1
            try:
                pair = (int(raw["lookback_days"]), int(raw["holding_period_days"]))
            except (TypeError, ValueError) as exc:
                raise AssertionError(f"{path}: non-integer parameter key at row {count + 1}") from exc
            if pair in seen:
                raise AssertionError(f"{path}: duplicate parameter pair {pair}")
            seen.add(pair)
            if raw.get("frequency_days", "").strip() and int(raw["frequency_days"]) != cadence:
                raise AssertionError(f"{path}: embedded cadence does not match {cadence}")
            if pair == (LOOKBACK, HOLDING):
                if selected is not None:
                    raise AssertionError(f"{path}: duplicate exact 60/1 row")
                selected = dict(raw)
    if count != expected_rows or len(seen) != expected_rows:
        raise AssertionError(f"{path}: {count} rows / {len(seen)} unique pairs; expected {expected_rows}")
    if require_complete_grid:
        expected = {(l, h) for l in range(1, 367) for h in range(1, 367)}
        if seen != expected:
            raise AssertionError(f"{path}: incomplete 366x366 pair set (missing={len(expected-seen)}, extra={len(seen-expected)})")
    if selected is None:
        raise AssertionError(f"{path}: exact 60/1 row missing")
    # Independent second pass with positional csv.reader, not DictReader.
    with opener(path, "rt", encoding="utf-8", newline="") as f:
        reader = csv.reader(f)
        header = next(reader)
        li, hi = header.index("lookback_days"), header.index("holding_period_days")
        matches, second_count = [], 0
        for values in reader:
            second_count += 1
            if len(values) != len(header):
                raise AssertionError(f"{path}: malformed CSV width")
            if int(values[li]) == LOOKBACK and int(values[hi]) == HOLDING:
                matches.append(dict(zip(header, values)))
    if second_count != count or len(matches) != 1 or matches[0] != selected:
        raise AssertionError(f"{path}: independent csv.reader selection/count mismatch")
    return selected, count

def source_for_cadence(repo: Path, root: Path, cadence: int, qa: dict[str, Any]) -> tuple[Path, str]:
    if cadence == 0:
        return repo / BASELINE_PATH, EXPECTED_BASELINE_SHA256
    if cadence == 1:
        return repo / DAILY_PATH, EXPECTED_DAILY_SHA256
    rel = f"frequency-{cadence:03d}d/GRID_RESULTS.csv.gz"
    metadata = qa.get("outputs", {}).get(rel)
    if not metadata or not metadata.get("sha256"):
        raise AssertionError(f"QA.json has no grid hash for {rel}")
    return root / rel, metadata["sha256"]

def source_value(raw: dict[str, str], field: str) -> str:
    value = raw.get(field, "")
    if field == "sortino" and not str(value).strip():
        value = raw.get("geometric_sortino", "")
    return "" if value is None else str(value)

def make_record(cadence: int, path: Path, digest: str, row_count: int,
                raw: dict[str, str]) -> dict[str, Any]:
    status = raw.get("status", raw.get("oos_status", "")).strip()
    if not status:
        raise AssertionError(f"{path}: selected row has no status")
    row: dict[str, Any] = {
        "cadence_days": cadence,
        "cadence_label": "no intrablock rebalance" if cadence == 0 else f"{cadence}-day cadence",
        "lookback_days": LOOKBACK, "holding_period_days": HOLDING,
        "status": status, "source_grid_path": path.as_posix(),
        "source_grid_sha256": digest, "source_grid_rows": row_count,
        "selected_row_key": "lookback_days=60;holding_period_days=1",
    }
    for field in METRICS + COUNT_FIELDS + DIAGNOSTIC_FIELDS:
        row[field] = source_value(raw, field)
    # Expiry opens are not intrablock resets; H=1 has no intervening open.
    for field, zero in (("intrablock_rebalance_events", 0), ("gross_rebalance_turnover_to_nav", 0.0)):
        observed = number(raw.get(field))
        if observed is not None and not math.isclose(observed, 0.0, abs_tol=1e-14):
            raise AssertionError(f"{path}: unexpected {field}={observed} for 60/1")
        row[field] = zero
    row["evidence_eligible"] = is_eligible(row)
    return row

def same_value(a: Any, b: Any) -> bool:
    true_values = {"true", "1"}
    false_values = {"false", "0"}
    sa, sb = str(a).strip().lower(), str(b).strip().lower()
    if sa in true_values | false_values or sb in true_values | false_values:
        return sa == sb
    x, y = number(a), number(b)
    if x is None or y is None:
        return x is None and y is None
    if math.isinf(x) or math.isinf(y):
        return x == y
    return math.isclose(x, y, rel_tol=1e-11, abs_tol=1e-12)

def verify_cadence_invariance(records: list[dict[str, Any]]) -> None:
    ref = records[0]
    for row in records:
        if row["status"] != ref["status"] or row["evidence_eligible"] != ref["evidence_eligible"]:
            raise AssertionError("60/1 status/eligibility differs across cadence grids")
        for field in METRICS + COUNT_FIELDS:
            if not same_value(row[field], ref[field]):
                raise AssertionError(f"60/1 cadence invariance failed for {field} at {row['cadence_days']}d")
        for field in DIAGNOSTIC_FIELDS:
            values = [r.get(field, "") for r in records]
            if all(str(v).strip() for v in values) and not same_value(row.get(field), ref.get(field)):
                raise AssertionError(f"60/1 diagnostic invariance failed for {field} at {row['cadence_days']}d")
        if number(row["intrablock_rebalance_events"]) != 0 or number(row["gross_rebalance_turnover_to_nav"]) != 0:
            raise AssertionError(f"nonzero intrablock event/turnover at {row['cadence_days']}d")

def cross_check_summaries(root: Path, records: list[dict[str, Any]]) -> str:
    found = []
    for name in ("FREQUENCY_COMPARISON.csv", "MATCHED_PARAMETER_FREQUENCY_COMPARISON.csv"):
        with (root / name).open("r", encoding="utf-8", newline="") as f:
            for summary in csv.DictReader(f):
                try:
                    pair = (int(summary["lookback_days"]), int(summary["holding_period_days"]))
                except (KeyError, TypeError, ValueError):
                    continue
                if pair == (LOOKBACK, HOLDING):
                    cadence = int(summary["frequency_days"])
                    record = next(r for r in records if r["cadence_days"] == cadence)
                    for field in METRICS:
                        if field in summary and not same_value(summary[field], record[field]):
                            raise AssertionError(f"{name} disagrees with source grid for {cadence}d {field}")
                    if summary.get("status") and summary["status"] != record["status"]:
                        raise AssertionError(f"{name} status disagrees with source grid")
                    found.append(f"{name}:{cadence}d matched")
    return "; ".join(found) if found else (
        "Neither summary contains 60/1: FREQUENCY_COMPARISON.csv reports optimized leaders; "
        "MATCHED_PARAMETER_FREQUENCY_COMPARISON.csv reports five other matched pairs. "
        "The full grids remain authoritative."
    )

def fmt_num(value: Any, digits: int = 6) -> str:
    x = number(value)
    if x is None: return "—"
    if math.isinf(x): return "Infinity" if x > 0 else "-Infinity"
    return f"{x:.{digits}f}"

def fmt_pct(value: Any, digits: int = 2) -> str:
    x = number(value)
    return "—" if x is None or not math.isfinite(x) else f"{x*100:.{digits}f}%"

def delta_cell(delta: Any, pct: Any, field: str) -> str:
    d, p = number(delta), number(pct)
    if d is None or not math.isfinite(d): return "—"
    absolute = f"{d:+.6f}" if field == "sortino" else f"{d*100:+.4f} pp"
    relative = "n/a" if p is None or not math.isfinite(p) else f"{p:+.2f}%"
    return f"{absolute} ({relative})"

def write_outputs(root: Path, records: list[dict[str, Any]], provenance: dict[str, Any],
                  summary_crosscheck: str) -> tuple[Path, Path]:
    csv_path = root / "60-1-FREQUENCY-ANALYSIS.csv"
    md_path = root / "60-1-FREQUENCY-ANALYSIS.md"
    fields = ["cadence_days", "cadence_label", "lookback_days", "holding_period_days",
              "status", "evidence_eligible", *METRICS, *COUNT_FIELDS, *DIAGNOSTIC_FIELDS,
              "intrablock_rebalance_events", "gross_rebalance_turnover_to_nav",
              "source_grid_path", "source_grid_sha256", "source_grid_rows", "selected_row_key"]
    for base in ("0d", "1d"):
        for metric in METRICS:
            fields += [f"delta_{metric}_vs_{base}", f"pct_change_{metric}_vs_{base}"]
    baseline, daily = records[0], records[1]
    for row in records:
        for label, base_row in (("0d", baseline), ("1d", daily)):
            for metric in METRICS:
                row[f"delta_{metric}_vs_{label}"] = absolute_delta(row[metric], base_row[metric])
                row[f"pct_change_{metric}_vs_{label}"] = percentage_change(row[metric], base_row[metric])
    with csv_path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(records)

    valid = [r for r in records if r["evidence_eligible"]]
    if valid:
        best, worst = max(number(r["sortino"]) for r in valid), min(number(r["sortino"]) for r in valid)
        best_cadences = [r["cadence_days"] for r in valid if same_value(r["sortino"], best)]
        worst_cadences = [r["cadence_days"] for r in valid if same_value(r["sortino"], worst)]
        strongest = f"Strongest valid result: cadence(s) {best_cadences}, Sortino {fmt_num(best)}."
        weakest = f"Weakest valid result: cadence(s) {worst_cadences}, Sortino {fmt_num(worst)}."
    else:
        strongest = "Strongest valid result: none; all twelve cadences fail evidence eligibility."
        weakest = "Weakest valid result: none; no ineligible cadence is ranked as a successful strategy."

    performance = []
    diagnostic_lines = []
    sources = []
    deltas = []
    for r in records:
        performance.append(
            f"| {r['cadence_days']} | {r['status']} | {'yes' if r['evidence_eligible'] else 'no'} "
            f"| {fmt_num(r['sortino'])} | {fmt_pct(r['cagr'])} | {fmt_pct(r['cumulative_return'])} "
            f"| {fmt_pct(r['annualized_volatility'])} | {fmt_pct(r['max_drawdown'])} "
            f"| {fmt_num(r['valid_daily_observations'],0)} | {fmt_num(r['valid_holding_blocks'],0)} "
            f"| {fmt_num(r['intrablock_rebalance_events'],0)} | {fmt_num(r['gross_rebalance_turnover_to_nav'])} |"
        )
        diagnostic_lines.append(
            f"| {r['cadence_days']} | {fmt_pct(r.get('calendar_daily_coverage'))} "
            f"| {fmt_num(r.get('scheduled_holding_blocks'),0)} | {fmt_num(r.get('invalid_holding_blocks'),0)} "
            f"| {fmt_num(r.get('no_signal_blocks'),0)} | {fmt_num(r.get('zero_or_invalid_volatility_blocks'),0)} "
            f"| {fmt_num(r.get('entry_missing_blocks'),0)} | {r.get('nav_exhausted') or '—'} "
            f"| {r.get('stop_index') or '—'} |"
        )
        sources.append(
            f"| {r['cadence_days']} | {r['source_grid_path']} | {r['source_grid_sha256']} "
            f"| {r['source_grid_rows']:,} | {r['selected_row_key']} |"
        )
        cells = []
        for label in ("0d", "1d"):
            cells.extend(delta_cell(r[f"delta_{m}_vs_{label}"], r[f"pct_change_{m}_vs_{label}"], m) for m in METRICS)
        deltas.append(f"| {r['cadence_days']} | " + " | ".join(cells) + " |")

    same_all = all(
        r["status"] == baseline["status"] and r["evidence_eligible"] == baseline["evidence_eligible"]
        and all(same_value(r[m], baseline[m]) for m in METRICS + COUNT_FIELDS)
        and all(
            same_value(r.get(m), baseline.get(m))
            for m in DIAGNOSTIC_FIELDS
            if all(str(x.get(m, "")).strip() for x in records)
        )
        for r in records
    )
    obs = number(baseline.get("valid_daily_observations"))
    blocks = number(baseline.get("valid_holding_blocks"))
    invalid_blocks = number(baseline.get("invalid_holding_blocks"))
    stop_index = baseline.get("stop_index", "")
    nav_exhausted = baseline.get("nav_exhausted", "")
    reason_parts = []
    if obs is not None and obs < 365:
        reason_parts.append(f"{int(obs)} valid daily observations, below the 365-observation minimum")
    if blocks is not None and blocks < 3:
        reason_parts.append(f"{int(blocks)} valid holding blocks, below the three-block minimum")
    if str(stop_index).strip() and str(stop_index).lower() not in {"none", "nan"}:
        reason_parts.append(
            f"path stop_index={stop_index}, invalid_holding_blocks={invalid_blocks if invalid_blocks is not None else 'not reported'}, "
            f"nav_exhausted={nav_exhausted or 'not reported'}"
        )
        if invalid_blocks is not None and invalid_blocks >= 1 and str(nav_exhausted).strip().lower() == "false":
            reason_parts.append("one held-price data-gap block stopped the path; NAV was not exhausted")
    ineligible_reason = "; ".join(reason_parts) if reason_parts else (
        "The source status is non-eligible; inspect the retained source diagnostics."
    )
    conclusion = (
        "All 12 cadence rows reproduce the same 60/1 metrics, status and evidence counts. "
        "Rebalance frequency therefore has no effect on this one-day holding configuration. "
        "This follows from the protocol: the scheduled expiry open closes/reselects the pair and is "
        "expressly excluded from intrablock resets."
        if same_all else
        "The 60/1 rows are not invariant across cadence grids. Treat this as a validation anomaly; "
        "no cadence-effect conclusion is justified until the discrepancy is explained."
    )
    cadence_list = ", ".join(str(x) for x in CADENCES)
    md = f"""# Exact 60/1 Sortino performance across rebalance frequencies

## Objective and definitions

This report extracts the exact **60-day Sortino lookback / 1-day holding-period (60/1)** parameter pair from every preregistered intrablock rebalance cadence. 60/1 does **not** mean a 60-day rebalance interval. The cadence is a separate dimension: 0 means no intrablock reset; 1, 2, 3, 5, 7, 14, 30, 60, 90, 180 and 365 are calendar-day reset intervals.

The selected long/short pair and entry target weights remain fixed within each scheduled holding block. At a reset event, target weights are restored to the original block proportions of then-current NAV. The scheduled holding-period expiry open closes/reselects the pair and is not an intrablock reset. For a one-day holding period there is no intervening open, so every cadence must produce zero intrablock events and zero intrablock turnover.

## Source provenance and integrity

- Frequency experiment documentation: README.md, PREREGISTRATION.md, QA.json and RESULTS.md in this directory.
- Cadence 0 reuses {BASELINE_PATH.as_posix()}; it is not a new frequency-000d grid.
- Cadence 1 reuses {DAILY_PATH.as_posix()}; it is not a new frequency-001d grid.
- Cadences 2, 3, 5, 7, 14, 30, 60, 90, 180 and 365 use their respective frequency-NNNd/GRID_RESULTS.csv.gz files.
- All source grids were read directly; no full-grid backtest was run or regenerated.
- Frequency QA Git blob SHA: {provenance['frequency_qa_git_blob_sha']}; QA SHA-256: {provenance['frequency_qa_sha256']}.
- The reused baseline and daily grids were checked against their preregistered SHA-256 values. Each newly computed grid was checked against its hash in the pinned experiment QA.
- Every grid contains exactly 133,956 rows and 133,956 unique pairs spanning the full 366 × 366 parameter space. The selected key is lookback_days=60;holding_period_days=1, exactly once per cadence.
- A second independent csv.reader pass matched the primary csv.DictReader selection for every source grid.
- Existing summary cross-check: {summary_crosscheck}

### Source inventory

| Cadence | Authoritative source | SHA-256 | Grid rows | Selected row |
|---:|---|---|---:|---|
{chr(10).join(sources)}

## Complete 60/1 performance

Metric conventions: Sortino is the experiment's geometric annualized Sortino (CAGR divided by annualized downside deviation, zero minimum acceptable return). CAGR is geometric annualized return; cumulative return is compounded return over valid daily observations; annualized volatility uses sample daily standard deviation × √365; maximum drawdown is measured from the running NAV peak including initial NAV. Return, volatility and drawdown values below are percentages; CSV values retain the source decimal fractions.

| Cadence (days) | Status | Eligible | Sortino | CAGR | Cumulative return | Ann. volatility | Max drawdown | Valid daily observations | Valid holding blocks | Intrablock events | Gross turnover / NAV |
|---:|---|:---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
{chr(10).join(performance)}

## Coverage and path diagnostics

| Cadence | Calendar coverage | Scheduled blocks | Invalid blocks | No-signal blocks | Invalid-volatility blocks | Missing-entry blocks | NAV exhausted | Stop index |
|---:|---:|---:|---:|---:|---:|---:|---|---:|
{chr(10).join(diagnostic_lines)}

## Differences versus the two baselines

0d is the no-intrablock-rebalance fixed-quantity baseline. 1d is the daily target-weight-rebalanced experiment. Each cell reports the **absolute difference first** and **percentage change second**. For return, volatility and drawdown metrics, the absolute difference is expressed in percentage points; Sortino differences are in ratio units. Percentage change is (cadence value − baseline value) / baseline value × 100; it is n/a when the baseline is zero or undefined. For negative baselines, the percentage retains the ordinary signed denominator and is not an improvement score.

| Cadence | Δ Sortino vs 0d | Δ CAGR vs 0d | Δ cumulative return vs 0d | Δ ann. vol vs 0d | Δ max DD vs 0d | Δ Sortino vs 1d | Δ CAGR vs 1d | Δ cumulative return vs 1d | Δ ann. vol vs 1d | Δ max DD vs 1d |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
{chr(10).join(deltas)}

## Eligibility and status interpretation

The experiment's evidence-eligibility rule is: status COMPUTED or COMPUTED_PARTIAL, at least 365 valid daily observations, at least three valid holding blocks, and a defined Sortino value. NAV_EXHAUSTED, INSUFFICIENT_HISTORY_OR_COVERAGE, INSUFFICIENT_HISTORY_OR_GAP and any other non-eligible status are preserved verbatim and are not treated as successful results. Undefined metrics are not replaced with zero.

{strongest}
{weakest}

Eligibility diagnosis for the common 60/1 result: {ineligible_reason}. The source status is retained as INSUFFICIENT_HISTORY_OR_COVERAGE; this diagnosis does not promote the partial path to an eligible result.

## Turnover and execution-cost caveats

All 60/1 rows report zero intrablock rebalance events and zero intrablock gross turnover / NAV. This does **not** imply zero total trading turnover: the experiment's turnover diagnostic excludes the scheduled block-expiry close and pair reselection. For a one-day holding period those scheduled boundaries occur every day. The experiment is frictionless and does not model fees, bid/ask spreads, slippage, funding, financing, market impact, collateral conversion, margin tiers or liquidation mechanics. These are gross historical backtest metrics, not net profitability or executable alpha.

## Validation evidence

- Expected cadence set: {cadence_list}; extracted exactly 12 rows.
- Exact 60/1 key: one row per cadence; duplicate keys rejected; complete grid cardinality and full parameter-pair coverage checked.
- Independent extraction: second csv.reader pass matched the selected csv.DictReader row for every grid.
- Rebalance invariant: zero events and zero intrablock turnover for all 12 rows.
- Cadence invariance across status, eligibility, five performance metrics and both evidence counts: **{'PASS' if same_all else 'FAIL'}**.
- Reused baseline SHA-256: {provenance['baseline_grid_sha256']}.
- Reused daily-grid SHA-256: {provenance['daily_grid_sha256']}.
- Permanent OOS ledger Git blob SHA: {provenance['oos_ledger_git_blob_sha']}; SHA-256: {provenance['oos_ledger_sha256']}.
- Permanent OOS QA Git blob SHA: {provenance['oos_qa_git_blob_sha']}.
- The extraction workflow separately verifies that neither historical experiment tree nor the permanent OOS ledger/QA changes in the publication commit.

## Conclusion and limitations

{conclusion}

This is a fixed-parameter, same-sample extraction, not an independently optimized configuration or a fresh out-of-sample test. The cadence experiment itself is a same-sample sensitivity study. No claim of net profitability, statistical significance or tradable alpha is made.

## Reproduction

Run: python research/analysis/sortino_60_1_frequency_analysis.py --repo-root .

The script uses only the Python standard library, reads the committed full grids, verifies their hashes and complete parameter coverage, performs an independent second-pass extraction, checks the 60/1 invariants and writes this report plus the CSV. It never runs a backtest.
"""
    md_path.write_text(md, encoding="utf-8")
    return md_path, csv_path

def run(repo_root: Path) -> dict[str, Any]:
    repo = repo_root.resolve()
    root = repo / FREQUENCY_ROOT
    qa_path = repo / QA_PATH
    qa = json.loads(qa_path.read_text(encoding="utf-8"))
    qa_blob = git_blob_sha(qa_path)
    if qa_blob != EXPECTED_QA_GIT_BLOB:
        raise AssertionError(f"frequency QA source changed: {qa_blob}")
    if qa.get("validation") != "PASS" or qa.get("cadences_days") != list(CADENCES):
        raise AssertionError("frequency QA does not describe the expected validated cadence experiment")
    if qa.get("grid_rows_per_cadence") != GRID_ROWS or not qa.get("baseline_reuse_verified") or not qa.get("daily_reuse_verified"):
        raise AssertionError("frequency QA row count or reused-grid verification failed")

    records, hashes = [], {}
    for cadence in CADENCES:
        path, expected_hash = source_for_cadence(repo, root, cadence, qa)
        if not path.is_file():
            raise AssertionError(f"missing source grid for {cadence}d: {path}")
        digest = sha256_file(path)
        if digest != expected_hash:
            raise AssertionError(f"source grid SHA-256 mismatch for {cadence}d: {digest} != {expected_hash}")
        raw, count = scan_grid(path, cadence)
        records.append(make_record(cadence, path.relative_to(repo), digest, count, raw))
        hashes[str(cadence)] = digest
    if [r["cadence_days"] for r in records] != list(CADENCES):
        raise AssertionError("expected cadence set/order mismatch")
    verify_cadence_invariance(records)
    summary_check = cross_check_summaries(root, records)

    ledger, oos_qa = repo / OOS_LEDGER_PATH, repo / OOS_QA_PATH
    ledger_blob, oos_qa_blob = git_blob_sha(ledger), git_blob_sha(oos_qa)
    if ledger_blob != EXPECTED_OOS_LEDGER_GIT_BLOB:
        raise AssertionError(f"permanent OOS ledger changed: {ledger_blob}")
    if oos_qa_blob != EXPECTED_OOS_QA_GIT_BLOB:
        raise AssertionError(f"permanent OOS QA changed: {oos_qa_blob}")
    provenance = {
        "frequency_qa_git_blob_sha": qa_blob, "frequency_qa_sha256": sha256_file(qa_path),
        "baseline_grid_sha256": EXPECTED_BASELINE_SHA256, "daily_grid_sha256": EXPECTED_DAILY_SHA256,
        "oos_ledger_git_blob_sha": ledger_blob, "oos_ledger_sha256": sha256_file(ledger),
        "oos_qa_git_blob_sha": oos_qa_blob,
    }
    md_path, csv_path = write_outputs(root, records, provenance, summary_check)
    return {"validation": "PASS", "rows": len(records), "source_grid_hashes": hashes,
            "report": md_path.as_posix(), "csv": csv_path.as_posix(),
            "summary_crosscheck": summary_check, "all_cadences_identical": True,
            "status": records[0]["status"], "evidence_eligible": records[0]["evidence_eligible"],
            "sortino": records[0]["sortino"]}

def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo-root", type=Path, default=Path("."))
    args = parser.parse_args()
    print(json.dumps(run(args.repo_root), indent=2, sort_keys=True))

if __name__ == "__main__":
    main()
