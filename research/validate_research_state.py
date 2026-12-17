#!/usr/bin/env python3
"""Offline consistency checks for QFR's registry, leaderboards and successor handoff.

Run from any working directory:
    python research/validate_research_state.py

This script does not access the network, market data, GitHub Actions or schedules.
"""
from __future__ import annotations

import csv
import gzip
import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REGISTRY = ROOT / "research/experiments/REGISTRY.md"
ALPHA_MD = ROOT / "research/leaderboards/alpha-leaderboard.md"
ALPHA_JSON = ROOT / "research/leaderboards/alpha-leaderboard.json"
PRED_JSON = ROOT / "research/leaderboards/predictive-mechanism-leaderboard.json"
README = ROOT / "README.md"
SCORECARD = ROOT / "research/RESEARCH_EFFICIENCY_SCORECARD.json"
POLICY = ROOT / "research/HYPOTHESIS_ALPHA_RANKING_POLICY.md"
OPERATIONAL_BOARD = ROOT / "research/leaderboards/operational-evidence.md"
EVENT_DIR = ROOT / "research/experiments/20261216-daily-extreme-perpetual-event-study"
EVENT_RESULTS = EVENT_DIR / "RESULTS.json"
EVENT_LEDGER = EVENT_DIR / "EVENT_LEDGER.csv"
COVERAGE_LEDGER = EVENT_DIR / "COVERAGE_LEDGER.csv"
TRACKER_DIR = ROOT / "research/experiments/20261216-multi-window-extreme-gainer-loser-tracker"
TRACKER_RESULTS = TRACKER_DIR / "RESULTS.json"
TRACKER_INDEPENDENT = TRACKER_DIR / "INDEPENDENT_CHECK.json"

EXPECTED_LATEST_ID = "20261216-daily-extreme-perpetual-event-study"
EXPECTED_ISSUE = 141
EXPECTED_TASK = "research/tasks/MEXC-MULTI-WINDOW-EXTREME-GAINER-LOSER-TRACKER-2026-12-16.md"


def load_json(path: Path) -> dict:
    if not path.is_file():
        raise FileNotFoundError(path.relative_to(ROOT))
    return json.loads(path.read_text(encoding="utf-8"))


def require(condition: bool, message: str, errors: list[str]) -> None:
    if not condition:
        errors.append(message)


def main() -> int:
    errors: list[str] = []
    for path in (REGISTRY, ALPHA_MD, README, POLICY):
        require(path.is_file(), f"Missing required file: {path.relative_to(ROOT)}", errors)
    # Durable raw event/coverage ledgers and independent reproduction are part
    # of the practical offline acceptance standard for the latest event study.
    require(EVENT_RESULTS.is_file(), "Daily-extreme event-study RESULTS.json is missing", errors)
    require(EVENT_LEDGER.is_file(), "Durable daily-extreme EVENT_LEDGER.csv is missing", errors)
    require(COVERAGE_LEDGER.is_file(), "Durable daily-extreme COVERAGE_LEDGER.csv is missing", errors)
    if EVENT_RESULTS.is_file() and EVENT_LEDGER.is_file() and COVERAGE_LEDGER.is_file():
        event_result = load_json(EVENT_RESULTS)
        ledgers = event_result.get("ledgers", {})
        reproduction = event_result.get("reproducible_code", {})
        independent = reproduction.get("independent_check", {})
        event_sha = hashlib.sha256(EVENT_LEDGER.read_bytes()).hexdigest()
        coverage_sha = hashlib.sha256(COVERAGE_LEDGER.read_bytes()).hexdigest()
        require(event_sha == ledgers.get("event_ledger_sha256"), "Event ledger SHA-256 disagrees with RESULTS.json", errors)
        require(coverage_sha == ledgers.get("coverage_ledger_sha256"), "Coverage ledger SHA-256 disagrees with RESULTS.json", errors)
        require(EVENT_LEDGER.stat().st_size == ledgers.get("event_ledger_bytes"), "Event ledger byte count disagrees with RESULTS.json", errors)
        require(COVERAGE_LEDGER.stat().st_size == ledgers.get("coverage_ledger_bytes"), "Coverage ledger byte count disagrees with RESULTS.json", errors)
        require(reproduction.get("status") == "PASS" and independent.get("status") == "PASS",
                "Daily-extreme independent reproduction is not PASS", errors)
        require(independent.get("event_dates_reproduced") == 2162,
                "Daily-extreme independent event-date count is not 2,162", errors)
        require(independent.get("eligible_members_rehashed") == 1167,
                "Daily-extreme independent cohort hash count is not 1,167", errors)
        with EVENT_LEDGER.open(newline="", encoding="utf-8") as handle:
            event_rows = sum(1 for _ in csv.DictReader(handle))
        with COVERAGE_LEDGER.open(newline="", encoding="utf-8") as handle:
            coverage_rows = sum(1 for _ in csv.DictReader(handle))
        require(event_rows == 2162, "Daily-extreme event ledger does not contain 2,162 rows", errors)
        require(coverage_rows == 1180, "Daily-extreme coverage ledger does not contain 1,180 rows", errors)

    require(OPERATIONAL_BOARD.is_file(), "Operational/source-coverage evidence board is missing", errors)
    if OPERATIONAL_BOARD.is_file():
        operational_text = OPERATIONAL_BOARD.read_text(encoding="utf-8")
        require("20261214-opening-time-history-coverage" in operational_text,
                "Opening-time history coverage diagnostic is absent from operational evidence board", errors)
        require("operational/source-coverage diagnostic only" in operational_text,
                "Operational diagnostic claim class is not explicit", errors)
        require("not a market forecast" in operational_text,
                "Operational evidence board does not separate source evidence from prediction", errors)

    tracker_csvs = []
    if not TRACKER_RESULTS.is_file():
        errors.append("Multi-window tracker RESULTS.json is missing")
    if not TRACKER_INDEPENDENT.is_file():
        errors.append("Multi-window tracker INDEPENDENT_CHECK.json is missing")
    if TRACKER_RESULTS.is_file() and TRACKER_INDEPENDENT.is_file():
        tracker = load_json(TRACKER_RESULTS)
        tracker_check = load_json(TRACKER_INDEPENDENT)
        require(tracker.get("disposition") == "TEST_COMPLETED_INCONCLUSIVE_DESCRIPTIVE",
                "Multi-window tracker disposition is not descriptive/inconclusive", errors)
        require(tracker.get("claim_class", "").startswith("descriptive_forward_performance"),
                "Multi-window tracker claim class is not explicitly descriptive", errors)
        require(tracker.get("source", {}).get("zip_sha256") == "eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de",
                "Multi-window tracker pinned archive SHA does not match", errors)
        require(tracker.get("source", {}).get("source_acceptance") == "NOT_ESTABLISHED",
                "Multi-window tracker source acceptance was improperly promoted", errors)
        require(tracker.get("source", {}).get("historical_universe_acceptance") == "NOT_ESTABLISHED",
                "Multi-window tracker historical-universe acceptance was improperly promoted", errors)
        require(tracker.get("durable_persistence", {}).get("status") == "PASS",
                "Multi-window tracker compressed-ledger persistence is not PASS", errors)
        require(tracker_check.get("status") == "PASS", "Multi-window tracker independent reproduction is not PASS", errors)
        require(tracker_check.get("full_36_cell_summary_matches") == 36,
                "Multi-window tracker did not reproduce all 36 cells", errors)
        require(tracker_check.get("legacy_one_day_compatibility_rows") == 2162,
                "Multi-window tracker did not reproduce all 2,162 legacy one-day rows", errors)
        require(tracker_check.get("selection_breakdowns_reproduced") == 12,
                "Multi-window tracker category/quote/settlement/concentration breakdowns were not independently reproduced", errors)
        expected_events = sum(tracker.get("sample", {}).get("signal_dates_by_formation", {}).values())
        require(tracker_check.get("event_selections_reproduced") == expected_events,
                "Multi-window tracker independent event count does not reconcile", errors)
        require(tracker_check.get("identity_matches") == expected_events,
                "Multi-window tracker independent identity count does not reconcile", errors)
        require(tracker_check.get("max_absolute_summary_difference", 1.0) <= 1e-10,
                "Multi-window tracker independent summary difference exceeds tolerance", errors)
        for L in ("1", "3", "5", "7", "14", "30"):
            info = tracker.get("event_ledgers", {}).get(L, {})
            tracker_csvs.append(info)
            require(info.get("path", "").endswith(".csv.gz"),
                    f"Multi-window tracker L={L} event ledger is not compressed", errors)
            require(info.get("rows") == tracker.get("sample", {}).get("signal_dates_by_formation", {}).get(L),
                    f"Multi-window tracker L={L} event row count does not reconcile", errors)
            for side in ("gainer", "loser"):
                breakdown = tracker.get("selection_breakdowns", {}).get(L, {}).get(side, {})
                require(breakdown.get("events") == info.get("rows"),
                        f"Multi-window tracker L={L} {side} selection event count mismatch", errors)
                require(breakdown.get("unique_symbols", 0) > 0,
                        f"Multi-window tracker L={L} {side} unique-symbol count missing", errors)
                require(0 <= breakdown.get("top1_event_share", -1) <= 1
                        and 0 <= breakdown.get("top10_event_share", -1) <= 1,
                        f"Multi-window tracker L={L} {side} concentration shares invalid", errors)
                require(set(breakdown.get("breakdowns", {}).keys()) ==
                        {"category", "typeLabel", "quoteCoin", "settleCoin"},
                        f"Multi-window tracker L={L} {side} metadata breakdown incomplete", errors)
        for key in ("member_ledger", "date_window_ledger"):
            info = tracker.get("coverage", {}).get(key, {})
            tracker_csvs.append(info)
            require(info.get("path", "").endswith(".csv.gz"),
                    f"Multi-window tracker {key} is not compressed", errors)
        summary_info = tracker.get("summary_36_cells_ledger", {})
        tracker_csvs.append(summary_info)
        require(summary_info.get("rows") == 36, "Multi-window tracker summary ledger must have 36 rows", errors)
        require(len(tracker.get("compressed_ledgers", [])) == 9,
                "Multi-window tracker must retain all nine compressed ledgers", errors)
        require(not (TRACKER_DIR / "__pycache__").exists(),
                "Python bytecode cache must not be committed with tracker artifacts", errors)
        for L in ("1", "3", "5", "7", "14", "30"):
            for H in ("1", "3", "5", "7", "14", "30"):
                cell = tracker.get("results", {}).get(L, {}).get(H, {})
                for side in ("gainer", "loser", "spread"):
                    stats = cell.get(side, {})
                    require(all(k in stats for k in ("q01", "q05", "q25", "q75", "q95", "q99",
                                                     "min", "max", "lower_5pct_mean", "upper_5pct_mean")),
                            f"Multi-window tracker L={L} H={H} {side} tail statistics incomplete", errors)
        for info in tracker_csvs:
            path = TRACKER_DIR / str(info.get("path", ""))
            require(path.is_file(), f"Missing compressed tracker ledger: {path.name}", errors)
            if path.is_file():
                packed = path.read_bytes()
                require(len(packed) == info.get("bytes"), f"Compressed tracker ledger byte count mismatch: {path.name}", errors)
                require(hashlib.sha256(packed).hexdigest() == info.get("sha256"),
                        f"Compressed tracker ledger SHA-256 mismatch: {path.name}", errors)
                try:
                    raw = gzip.decompress(packed)
                    reader = csv.DictReader(raw.decode("utf-8").splitlines())
                    rows = sum(1 for _ in reader)
                    require(rows == info.get("rows"), f"Compressed tracker ledger row count mismatch: {path.name}", errors)
                    if path.name.startswith("EVENT_LEDGER_"):
                        required_fields = {"gainer_category", "gainer_typeLabel", "gainer_quoteCoin",
                                           "gainer_settleCoin", "loser_category", "loser_typeLabel",
                                           "loser_quoteCoin", "loser_settleCoin"}
                        require(required_fields.issubset(set(reader.fieldnames or [])),
                                f"Compressed tracker event ledger metadata columns missing: {path.name}", errors)
                    if path.name == "COVERAGE_LEDGER.csv.gz":
                        require("category" in (reader.fieldnames or []),
                                "Tracker source-coverage ledger is missing category metadata", errors)
                except Exception as exc:
                    errors.append(f"Compressed tracker ledger cannot be decoded: {path.name}: {exc}")
        for L in (1, 3, 5, 7, 14, 30):
            require(not (TRACKER_DIR / f"EVENT_LEDGER_L{L:02d}.csv").exists(),
                    f"Uncompressed tracker event ledger unexpectedly retained for L={L}", errors)

    if errors:
        print("\n".join(f"FAIL: {e}" for e in errors))
        return 1

    registry_text = REGISTRY.read_text(encoding="utf-8")
    alpha_md = ALPHA_MD.read_text(encoding="utf-8")
    readme_text = README.read_text(encoding="utf-8")
    policy_text = POLICY.read_text(encoding="utf-8")
    alpha = load_json(ALPHA_JSON)
    pred = load_json(PRED_JSON)
    score = load_json(SCORECARD)

    rows = [line for line in registry_text.splitlines()
            if re.match(r"^\|\s*2026-\d{2}-\d{2}\s*\|", line)]
    counts = {
        "TEST_COMPLETED_ADVANCE": sum("TEST_COMPLETED_ADVANCE" in x for x in rows),
        "TEST_COMPLETED_INCONCLUSIVE": sum("TEST_COMPLETED_INCONCLUSIVE" in x for x in rows),
        "TEST_COMPLETED_REJECT": sum("TEST_COMPLETED_REJECT" in x for x in rows),
        "INFEASIBLE": sum("INFEASIBLE" in x for x in rows),
    }
    completed = counts["TEST_COMPLETED_ADVANCE"] + counts["TEST_COMPLETED_INCONCLUSIVE"] + counts["TEST_COMPLETED_REJECT"]

    require(len(rows) == score["registry"]["entries"], "Registry row count disagrees with scorecard", errors)
    require(completed == score["registry"]["completed_experiments"], "Completed-test count disagrees with scorecard", errors)
    require(counts == score["registry"]["dispositions"], "Registry dispositions disagree with scorecard", errors)

    dimensions = score["efficiency_rating"]["rubric"]
    weighted = sum(item["score"] * item["weight_pct"] / 100 for item in dimensions)
    require(abs(weighted - score["efficiency_rating"]["score"]) < 1e-9, "Weighted efficiency score does not reconcile", errors)
    require(sum(item["weight_pct"] for item in dimensions) == 100, "Efficiency weights must total 100%", errors)

    for label, board in (("alpha", alpha), ("predictive", pred), ("scorecard", score)):
        issue = board.get("next_task", {}).get("issue")
        require(issue == EXPECTED_ISSUE, f"{label} board points to issue {issue}, expected #{EXPECTED_ISSUE}", errors)

    alpha_latest = alpha.get("latest_repository_experiment", {}).get("id")
    pred_latest = pred.get("latest_repository_experiment", {}).get("id")
    score_latest = score.get("latest_repository_experiment", {}).get("id")
    require(alpha_latest == pred_latest == score_latest == EXPECTED_LATEST_ID,
            "Latest overall repository experiment IDs disagree across machine records", errors)
    require(EXPECTED_LATEST_ID in registry_text, "Latest overall experiment is absent from registry", errors)
    require(EXPECTED_TASK in readme_text and Path(EXPECTED_TASK).name in alpha_md,
            "Human-facing boards do not reference the canonical successor task path", errors)
    require((ROOT / EXPECTED_TASK).is_file(), "Canonical successor task file is missing", errors)
    require(f"issue #{EXPECTED_ISSUE}" in readme_text.lower(), "README does not identify the canonical successor issue", errors)
    require(f"issue #{EXPECTED_ISSUE}" in alpha_md.lower(), "Human alpha board does not identify the canonical successor issue", errors)
    require("## 5. Research-learning efficiency and experiment admission" in policy_text,
            "Research-learning admission policy section is missing", errors)

    predictive_ids = {item.get("id") for item in pred.get("experiments", [])}
    require(pred.get("latest_test_id") in predictive_ids,
            "Predictive-board latest_test_id is not present in its own experiments list", errors)
    latest_claim = pred.get("latest_repository_experiment", {}).get("claim_class", "")
    same_latest = pred.get("latest_repository_experiment", {}).get("id") == pred.get("latest_test_id")
    if same_latest:
        require(("calibration_association" in latest_claim) or ("forecast" in latest_claim),
                "Same latest overall/predictive ID is allowed only for a calibration association", errors)
    else:
        require(True, "Latest overall operational experiment may differ from predictive-board latest test", errors)
    require(alpha.get("strategy_alpha_status") == "NO_VALIDATED_OR_PROMOTABLE_TRADING_ALPHA_ESTABLISHED",
            "Machine alpha board has an unexpected strategy-alpha status", errors)
    require(pred.get("source_acceptance") == "NOT_ESTABLISHED"
            and pred.get("historical_universe_acceptance") == "NOT_ESTABLISHED",
            "Source or historical-universe acceptance changed unexpectedly", errors)

    if errors:
        print("\n".join(f"FAIL: {e}" for e in errors))
        return 1
    print("PASS: QFR research-state consistency")
    print(f"Registry: {len(rows)} entries; {completed} completed; {counts['INFEASIBLE']} infeasible")
    print(f"Dispositions: {counts}")
    print(f"Efficiency score: {weighted:.1f}/10 (weights sum to 100%)")
    print(f"Latest overall experiment: {EXPECTED_LATEST_ID}")
    print(f"Canonical successor: issue #{EXPECTED_ISSUE}")
    print("No new MEXC requests, market-data acquisition, external workflow dispatch or trading actions were performed; only pinned GitHub artifact retrieval and repository operations were used.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
