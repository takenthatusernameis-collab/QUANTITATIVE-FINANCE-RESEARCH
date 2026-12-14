#!/usr/bin/env python3
"""Offline consistency checks for QFR's registry, leaderboards and successor handoff.

Run from any working directory:
    python research/validate_research_state.py

This script does not access the network, market data, GitHub Actions or schedules.
"""
from __future__ import annotations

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

EXPECTED_LATEST_ID = "20261214-lower-tail-peer-beta-forward-downside-semi"
EXPECTED_ISSUE = 130
EXPECTED_TASK = "research/tasks/MEXC-NEXT-HYPOTHESIS-AFTER-LOWER-TAIL-PEER-BETA-REJECTION-2026-12-14.md"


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
    print("No network, market-data or workflow actions were performed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
