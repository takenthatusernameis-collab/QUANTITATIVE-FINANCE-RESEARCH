"""Fail-closed, at-most-once guard for owner-authorized MEXC acquisitions."""
from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Callable


class DispatchRejected(RuntimeError):
    pass


def validate_trigger(event: dict, *, issue_number: int, issue_title: str,
                     owner_login: str, command: str, branch: str = "main") -> None:
    if event.get("ref") != f"refs/heads/{branch}" or event.get("event_name") != "issue_comment":
        raise DispatchRejected("wrong event or branch")
    issue = event.get("issue") or {}
    comment = event.get("comment") or {}
    user = comment.get("user") or {}
    if (issue.get("number") != issue_number or issue.get("state") != "open"
            or issue.get("pull_request") is not None
            or issue.get("title") != issue_title
            or comment.get("author_association") != "OWNER"
            or user.get("login") != owner_login
            or comment.get("body") != command):
        raise DispatchRejected("owner command does not exactly match the fixed allowlist")


def consume_once(*, marker_path: Path, marker: dict, triggering_sha: str,
                 latest_main: Callable[[], str],
                 commit_marker: Callable[[Path], tuple[str, str]],
                 close_issue: Callable[[], None],
                 issue_is_closed: Callable[[], bool]) -> str:
    """Commit a durable marker, prove it is current, then close authorization."""
    if marker_path.exists():
        raise DispatchRejected("fixed-window consumed marker already exists")
    if latest_main() != triggering_sha:
        raise DispatchRejected("triggering SHA is stale before marker creation")
    marker_path.parent.mkdir(parents=True, exist_ok=True)
    temporary = marker_path.with_suffix(marker_path.suffix + ".tmp")
    temporary.write_text(json.dumps(marker, sort_keys=True, indent=2) + "\n", encoding="utf-8")
    os.replace(temporary, marker_path)
    try:
        commit_sha, parent_sha = commit_marker(marker_path)
    except Exception as exc:
        raise DispatchRejected("consumed marker commit failed; no MEXC request permitted") from exc
    if parent_sha != triggering_sha or latest_main() != commit_sha:
        raise DispatchRejected("marker commit is not the current direct child of triggering SHA")
    try:
        close_issue()
    except Exception as exc:
        raise DispatchRejected("control issue closure failed; no MEXC request permitted") from exc
    if not issue_is_closed():
        raise DispatchRejected("control issue is not verified closed; no MEXC request permitted")
    return commit_sha


def verify_consumed_marker(marker: dict, *, run_id: str, issue_number: int,
                           start_utc: str, end_utc: str) -> None:
    expected = {
        "run_id": str(run_id), "issue_number": int(issue_number),
        "start_utc": start_utc, "end_utc_exclusive": end_utc,
    }
    for key, value in expected.items():
        if marker.get(key) != value:
            raise DispatchRejected(f"consumed marker identity mismatch: {key}")
