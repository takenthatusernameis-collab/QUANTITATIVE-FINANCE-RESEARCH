#!/usr/bin/env python3
"""Fail-closed, single-window MEXC dispatch guard.

This module contains the deterministic authorization/consumption protocol used by
mexc-historical-data-acquisition.yml. It never makes MEXC requests.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import pathlib
import subprocess
import sys
from typing import Callable

OWNER = "takenthatusernameis-collab"
START_UTC = "2021-01-01T00:00:00Z"
END_UTC = "2026-12-09T00:00:00Z"
MARKER_PATH = "data/mexc/acquisition_dispatches/2021-01-01_2026-12-09.json"


class DispatchGuardError(RuntimeError):
    pass


def validate_owner_event(event: dict, *, issue_number: int, issue_title: str,
                         command: str, owner: str = OWNER) -> None:
    issue = event.get("issue") or {}
    comment = event.get("comment") or {}
    user = comment.get("user") or {}
    if event.get("action") != "created":
        raise DispatchGuardError("only a newly created issue comment is accepted")
    if event.get("repository", {}).get("full_name") != "takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH":
        raise DispatchGuardError("unexpected repository")
    if issue.get("number") != issue_number or issue.get("title") != issue_title:
        raise DispatchGuardError("control issue number/title mismatch")
    if issue.get("state") != "open" or issue.get("pull_request") is not None:
        raise DispatchGuardError("control issue must be open and not a pull request")
    if comment.get("author_association") != "OWNER" or user.get("login") != owner:
        raise DispatchGuardError("comment must be newly created by the repository owner")
    if comment.get("body") != command:
        raise DispatchGuardError("comment body must exactly equal the fixed command")


def build_marker(*, issue_number: int, issue_title: str, command: str,
                 triggering_sha: str, run_id: str, created_at_utc: str) -> dict:
    return {
        "schema_version": 1,
        "state": "CONSUMED_BEFORE_MEXC_REQUESTS",
        "issue_number": issue_number,
        "issue_title": issue_title,
        "command": command,
        "owner": OWNER,
        "window": {"start_utc_inclusive": START_UTC, "end_utc_exclusive": END_UTC},
        "triggering_sha": triggering_sha,
        "run_id": str(run_id),
        "created_at_utc": created_at_utc,
    }


def validate_persisted_marker(marker: dict, *, issue_number: int, issue_title: str,
                              command: str, run_id: str) -> None:
    expected = {
        "schema_version": 1,
        "state": "CONSUMED_BEFORE_MEXC_REQUESTS",
        "issue_number": issue_number,
        "issue_title": issue_title,
        "command": command,
        "owner": OWNER,
        "window": {"start_utc_inclusive": START_UTC, "end_utc_exclusive": END_UTC},
        "run_id": str(run_id),
    }
    for key, value in expected.items():
        if marker.get(key) != value:
            raise DispatchGuardError(f"consumed marker identity mismatch: {key}")
    if not marker.get("triggering_sha"):
        raise DispatchGuardError("consumed marker has no triggering SHA")


def consume_once(*, event: dict, issue_number: int, issue_title: str, command: str,
                 triggering_sha: str, run_id: str, current_main_sha: str,
                 marker_exists: Callable[[], bool],
                 commit_marker: Callable[[dict], dict],
                 close_issue: Callable[[int], bool],
                 created_at_utc: str) -> dict:
    validate_owner_event(event, issue_number=issue_number, issue_title=issue_title,
                         command=command)
    if marker_exists():
        raise DispatchGuardError("fixed acquisition window already consumed")
    if current_main_sha != triggering_sha:
        raise DispatchGuardError("triggering SHA is no longer current main")
    marker = build_marker(issue_number=issue_number, issue_title=issue_title,
                          command=command, triggering_sha=triggering_sha,
                          run_id=run_id, created_at_utc=created_at_utc)
    commit = commit_marker(marker)
    if not commit or commit.get("parent_sha") != triggering_sha:
        raise DispatchGuardError("marker commit does not directly extend triggering SHA")
    if commit.get("remote_main_sha") != commit.get("commit_sha"):
        raise DispatchGuardError("main advanced after marker commit; stop before requests")
    if not close_issue(issue_number):
        raise DispatchGuardError("control issue closure was not verified; stop before requests")
    return marker


def _run(args: list[str], *, capture: bool = True) -> str:
    result = subprocess.run(args, check=True, text=True,
                            stdout=subprocess.PIPE if capture else None,
                            stderr=subprocess.PIPE if capture else None)
    return (result.stdout or "").strip() if capture else ""


def consume_from_environment() -> None:
    event_path = pathlib.Path(os.environ["GITHUB_EVENT_PATH"])
    event = json.loads(event_path.read_text(encoding="utf-8"))
    issue_number = int(os.environ["CONTROL_ISSUE_NUMBER"])
    issue_title = os.environ["CONTROL_ISSUE_TITLE"]
    command = os.environ["CONTROL_COMMAND"]
    trigger_sha = os.environ["GITHUB_SHA"]
    run_id = os.environ["GITHUB_RUN_ID"]
    marker_path = pathlib.Path(MARKER_PATH)

    def marker_exists() -> bool:
        _run(["git", "fetch", "origin", "main"])
        if marker_path.exists():
            return True
        result = subprocess.run(["git", "cat-file", "-e", f"origin/main:{MARKER_PATH}"],
                                check=False, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        return result.returncode == 0

    def commit_marker(marker: dict) -> dict:
        marker_path.parent.mkdir(parents=True, exist_ok=True)
        marker_path.write_text(json.dumps(marker, indent=2, sort_keys=True) + "\n",
                               encoding="utf-8")
        _run(["git", "add", MARKER_PATH], capture=False)
        _run(["git", "config", "user.name", "github-actions[bot]"], capture=False)
        _run(["git", "config", "user.email",
              "41898282+github-actions[bot]@users.noreply.github.com"], capture=False)
        _run(["git", "commit", "-m", f"data: consume MEXC acquisition window {START_UTC} to {END_UTC}"], capture=False)
        commit_sha = _run(["git", "rev-parse", "HEAD"])
        parent_sha = _run(["git", "rev-parse", "HEAD^"])
        _run(["git", "push", "origin", "HEAD:main"], capture=False)
        _run(["git", "fetch", "origin", "main"], capture=False)
        remote_sha = _run(["git", "rev-parse", "origin/main"])
        if remote_sha == commit_sha:
            remote_marker = json.loads(_run(["git", "show", f"origin/main:{MARKER_PATH}"]))
            if remote_marker != marker:
                raise DispatchGuardError("committed marker content differs from authorized identity")
        return {"commit_sha": commit_sha, "parent_sha": parent_sha,
                "remote_main_sha": remote_sha}

    def close_issue(number: int) -> bool:
        repository = "takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH"
        _run(["gh", "api", "--method", "PATCH",
              f"repos/{repository}/issues/{number}",
              "-f", "state=closed", "-f", "state_reason=completed"])
        state = _run(["gh", "api", f"repos/{repository}/issues/{number}",
                      "--jq", ".state"])
        return state == "closed"

    _run(["git", "fetch", "origin", "main"], capture=False)
    current_main_sha = _run(["git", "rev-parse", "origin/main"])
    marker = consume_once(
        event=event, issue_number=issue_number, issue_title=issue_title,
        command=command, triggering_sha=trigger_sha, run_id=run_id,
        current_main_sha=current_main_sha, marker_exists=marker_exists,
        commit_marker=commit_marker, close_issue=close_issue,
        created_at_utc=dt.datetime.now(dt.timezone.utc).isoformat().replace("+00:00", "Z"),
    )
    output = os.environ.get("GITHUB_OUTPUT")
    if output:
        with open(output, "a", encoding="utf-8") as stream:
            stream.write("marker_committed=true\n")
            stream.write("issue_closed=true\n")
            stream.write(f"marker_path={MARKER_PATH}\n")
    print(json.dumps({"dispatch": "CONSUMED", "marker": marker}, sort_keys=True))


def verify_persisted_marker_from_environment() -> None:
    marker = json.loads(pathlib.Path(MARKER_PATH).read_text(encoding="utf-8"))
    validate_persisted_marker(
        marker,
        issue_number=int(os.environ["CONTROL_ISSUE_NUMBER"]),
        issue_title=os.environ["CONTROL_ISSUE_TITLE"],
        command=os.environ["CONTROL_COMMAND"],
        run_id=os.environ["GITHUB_RUN_ID"],
    )
    print("PERSISTED_MARKER_IDENTITY=PASS")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("command", choices=("consume", "verify-persisted-marker"))
    args = parser.parse_args()
    try:
        if args.command == "consume":
            consume_from_environment()
        else:
            verify_persisted_marker_from_environment()
    except (DispatchGuardError, KeyError, ValueError, OSError, subprocess.CalledProcessError) as exc:
        print(f"DISPATCH_GUARD_FAIL_CLOSED: {exc}", file=sys.stderr)
        raise SystemExit(1)
