#!/usr/bin/env python3
"""Structural admission checks for research modules and post-cutover preregistrations."""
from __future__ import annotations

import re
from datetime import datetime, timedelta, timezone
from pathlib import Path

CUTOVER = datetime(2026, 11, 26, 10, 12, 25, tzinfo=timezone.utc)
BUDGETS = {"LOW": (2, 2), "MEDIUM": (4, 5), "HIGH": (8, 10)}


def _field(text: str, label: str) -> str | None:
    pattern = rf"^\s*(?:\*\*)?{re.escape(label)}\s*:\s*(?:\*\*)?\s*(.*?)\s*$"
    match = re.search(pattern, text, flags=re.MULTILINE | re.IGNORECASE)
    return match.group(1).strip().strip(chr(96)) if match else None


def _utc(value: str) -> datetime | None:
    try:
        if not value.endswith("Z"):
            return None
        return datetime.fromisoformat(value[:-1] + "+00:00").astimezone(timezone.utc)
    except ValueError:
        return None


def _validate_bootstrap_directive(root: Path) -> list[str]:
    """Keep the original repository-commit instruction at the scheduled entry point."""
    path = root / "README.md"
    if not path.is_file():
        return ["README.md: required wake-up entry point is missing"]
    lines = path.read_text(encoding="utf-8").splitlines()
    expected = "COMMIT TO REPOSITORY THE PENDING TASK"
    if not lines or lines[0] != expected:
        return [f"README.md: first line must be exactly {expected!r}"]
    return []


def _validate_research_workflow_gates(root: Path) -> list[str]:
    """Require the exact admission prefix on push workflows triggered by research files."""
    workflow_dir = root / ".github" / "workflows"
    if not workflow_dir.exists():
        return []
    errors: list[str] = []
    required_gate = "startsWith(github.event.head_commit.message, '[QFR-ADMIT] research:')"
    for path in sorted([*workflow_dir.glob("*.yml"), *workflow_dir.glob("*.yaml")]):
        if path.name == "research-admission-guard.yml":
            continue
        text = path.read_text(encoding="utf-8")
        has_push_trigger = re.search(r"(?m)^\s{0,2}push\s*:", text) is not None
        has_research_path = re.search(r"(?m)^\s*-\s*['\"]?research/", text) is not None
        has_registry_path = re.search(
            r"(?m)^\s*-\s*['\"]?research/HYPOTHESIS-REGISTRY\.md['\"]?\s*$",
            text,
        ) is not None
        if has_push_trigger and has_registry_path:
            errors.append(
                f"{path}: registry-only changes must not trigger empirical workflows; "
                "remove research/HYPOTHESIS-REGISTRY.md from push paths"
            )
        if has_push_trigger and has_research_path and required_gate not in text:
            errors.append(
                f"{path}: research push workflow must require the exact "
                "[QFR-ADMIT] research: commit-subject prefix"
            )
    return errors


def _validate_registry_unique_ids(root: Path) -> list[str]:
    """Reject duplicate hypothesis IDs in the canonical registry table."""
    path = root / "research" / "HYPOTHESIS-REGISTRY.md"
    if not path.is_file():
        return []
    seen: dict[str, int] = {}
    duplicates: dict[str, list[int]] = {}
    for line_number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        match = re.match(r"^\|\s*(QFR-[A-Z0-9-]+)\s*\|", line)
        if not match:
            continue
        hypothesis_id = match.group(1)
        if hypothesis_id in seen:
            duplicates.setdefault(hypothesis_id, [seen[hypothesis_id]]).append(line_number)
        else:
            seen[hypothesis_id] = line_number
    return [
        f"{path}: duplicate hypothesis ID {hypothesis_id} appears on registry lines {line_numbers}"
        for hypothesis_id, line_numbers in sorted(duplicates.items())
    ]


def validate_repo(root: str | Path) -> list[str]:
    root = Path(root)
    research = root / "research"
    errors: list[str] = _validate_bootstrap_directive(root) + _validate_research_workflow_gates(root) + _validate_registry_unique_ids(root)
    if not research.exists():
        return errors

    prereg_by_id: dict[str, list[Path]] = {}
    for path in research.rglob("PREREGISTERED-*.md"):
        text = path.read_text(encoding="utf-8")
        hypothesis_id = _field(text, "Hypothesis ID")
        if hypothesis_id:
            prereg_by_id.setdefault(hypothesis_id, []).append(path)

    module_ids: list[tuple[str, Path]] = []
    for path in research.rglob("*.py"):
        if path.name.startswith("test_") or path.name == "admission_guard.py":
            continue
        text = path.read_text(encoding="utf-8")
        for match in re.finditer(r"^\s*HYPOTHESIS_ID\s*=\s*['\"]([^'\"]+)['\"]", text, re.MULTILINE):
            module_ids.append((match.group(1), path))

    for hypothesis_id, module_path in module_ids:
        matches = prereg_by_id.get(hypothesis_id, [])
        closure = research / f"CLOSED-{hypothesis_id}.md"
        if len(matches) != 1 and not (len(matches) == 0 and closure.exists()):
            errors.append(
                f"{module_path}: {hypothesis_id} requires exactly one matching preregistration or an explicit closure record; found {len(matches)} preregistrations"
            )

    for hypothesis_id, paths in prereg_by_id.items():
        if len(paths) != 1:
            errors.append(f"{hypothesis_id}: duplicate preregistrations: {[str(path) for path in paths]}")

    for hypothesis_id, paths in prereg_by_id.items():
        path = paths[0]
        text = path.read_text(encoding="utf-8")
        frozen_raw = _field(text, "Preregistration frozen (UTC)")
        start_raw = _field(text, "Timebox start (UTC)")
        frozen = _utc(frozen_raw or "")
        start = _utc(start_raw or "")
        if frozen is None:
            errors.append(f"{path}: missing exact Preregistration frozen (UTC) timestamp")
            continue
        if frozen < CUTOVER:
            continue
        if start is None:
            errors.append(f"{path}: missing exact Timebox start (UTC) timestamp")
            continue
        difficulty = (_field(text, "Difficulty") or "").upper()
        rationale = _field(text, "Difficulty rationale")
        cycles_raw = _field(text, "Maximum substantive cycles")
        implementation_raw = _field(text, "Implementation deadline (UTC)")
        conclusion_raw = _field(text, "Final research conclusion deadline (UTC)")
        expiry = _field(text, "Expiry rule")
        missing = [
            label for label, value in (
                ("Difficulty", difficulty),
                ("Difficulty rationale", rationale),
                ("Maximum substantive cycles", cycles_raw),
                ("Implementation deadline (UTC)", implementation_raw),
                ("Final research conclusion deadline (UTC)", conclusion_raw),
                ("Expiry rule", expiry),
            ) if not value
        ]
        if missing:
            errors.append(f"{path}: missing required timebox fields: {missing}")
            continue
        if difficulty not in BUDGETS:
            errors.append(f"{path}: invalid difficulty tier {difficulty!r}")
            continue
        try:
            cycles = int(cycles_raw or "")
        except ValueError:
            errors.append(f"{path}: maximum substantive cycles must be an integer")
            continue
        implementation = _utc(implementation_raw or "")
        conclusion = _utc(conclusion_raw or "")
        max_cycles, max_days = BUDGETS[difficulty]
        if cycles < 1 or cycles > max_cycles:
            errors.append(f"{path}: {difficulty} permits at most {max_cycles} substantive cycles; declared {cycles}")
        if implementation is None or conclusion is None:
            errors.append(f"{path}: deadlines must be exact UTC ISO-8601 timestamps ending in Z")
            continue
        if implementation > conclusion:
            errors.append(f"{path}: implementation deadline must not follow final conclusion deadline")
        if implementation > start + timedelta(days=max_days) or conclusion > start + timedelta(days=max_days):
            errors.append(f"{path}: declared deadlines exceed the {difficulty} maximum of {max_days} calendar days")
        if "INCONCLUSIVE/INFEASIBLE" not in (expiry or "").upper():
            errors.append(f"{path}: expiry rule must explicitly close unresolved work as INCONCLUSIVE/INFEASIBLE")
    return errors


def main() -> int:
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", default=".")
    args = parser.parse_args()
    errors = validate_repo(args.root)
    if errors:
        for error in errors:
            print(f"ERROR: {error}")
        return 1
    print("RESEARCH_ADMISSION_GUARD=PASS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
