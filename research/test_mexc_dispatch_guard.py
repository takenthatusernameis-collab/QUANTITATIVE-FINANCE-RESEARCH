import pathlib
import tempfile
import unittest

from mexc_dispatch_guard import (
    DispatchGuardError, consume_once, validate_owner_event,
    validate_persisted_marker, START_UTC, END_UTC, MARKER_PATH,
)

OWNER = "takenthatusernameis-collab"
ISSUE_NUMBER = 59  # one-time control issue, consumed by the fixed acquisition window
ISSUE_TITLE = "MEXC historical data acquisition dispatch — 2021-01-01 to 2026-12-09"
COMMAND = "/mexc-historical-data-acquisition-2021-01-01-2026-12-09"
SHA = "a" * 40


def event():
    return {
        "action": "created",
        "repository": {"full_name": "takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH"},
        "issue": {"number": ISSUE_NUMBER, "title": ISSUE_TITLE, "state": "open"},
        "comment": {
            "author_association": "OWNER", "body": COMMAND,
            "user": {"login": OWNER},
        },
    }


class MEXCDispatchGuardTests(unittest.TestCase):
    def invoke(self, **overrides):
        args = dict(
            event=event(), issue_number=ISSUE_NUMBER, issue_title=ISSUE_TITLE,
            command=COMMAND, triggering_sha=SHA, run_id="12345",
            current_main_sha=SHA, marker_exists=lambda: False,
            commit_marker=lambda marker: {
                "commit_sha": "b" * 40, "parent_sha": SHA, "remote_main_sha": "b" * 40,
            },
            close_issue=lambda number: True, created_at_utc="2026-12-08T00:00:00Z",
        )
        args.update(overrides)
        return consume_once(**args)

    def test_exact_owner_issue_command_and_created_event_are_required(self):
        validate_owner_event(event(), issue_number=ISSUE_NUMBER,
                             issue_title=ISSUE_TITLE, command=COMMAND)
        mutations = [
            lambda e: e.update(action="edited"),
            lambda e: e["repository"].update(full_name="other/repo"),
            lambda e: e["issue"].update(number=999),
            lambda e: e["issue"].update(title="near match"),
            lambda e: e["issue"].update(state="closed"),
            lambda e: e["issue"].update(pull_request={"url": "x"}),
            lambda e: e["comment"].update(author_association="MEMBER"),
            lambda e: e["comment"]["user"].update(login="impostor"),
            lambda e: e["comment"].update(body=COMMAND + " "),
        ]
        for mutate in mutations:
            candidate = event()
            mutate(candidate)
            with self.subTest(candidate=candidate), self.assertRaises(DispatchGuardError):
                validate_owner_event(candidate, issue_number=ISSUE_NUMBER,
                                     issue_title=ISSUE_TITLE, command=COMMAND)

    def test_duplicate_marker_rejects_before_commit_or_close(self):
        called = []
        with self.assertRaisesRegex(DispatchGuardError, "already consumed"):
            self.invoke(marker_exists=lambda: True,
                        commit_marker=lambda marker: called.append("commit"),
                        close_issue=lambda number: called.append("close"))
        self.assertEqual(called, [])

    def test_marker_commit_failure_stops_before_issue_close(self):
        called = []
        def fail_commit(marker):
            called.append("commit")
            raise RuntimeError("push failed")
        with self.assertRaises(RuntimeError):
            self.invoke(commit_marker=fail_commit,
                        close_issue=lambda number: called.append("close"))
        self.assertEqual(called, ["commit"])

    def test_stale_triggering_sha_stops_before_marker(self):
        called = []
        with self.assertRaisesRegex(DispatchGuardError, "no longer current"):
            self.invoke(current_main_sha="c" * 40,
                        commit_marker=lambda marker: called.append("commit"))
        self.assertEqual(called, [])

    def test_main_advance_after_marker_commit_stops_before_issue_close(self):
        called = []
        with self.assertRaisesRegex(DispatchGuardError, "main advanced"):
            self.invoke(
                commit_marker=lambda marker: {
                    "commit_sha": "b" * 40, "parent_sha": SHA,
                    "remote_main_sha": "c" * 40,
                },
                close_issue=lambda number: called.append("close"),
            )
        self.assertEqual(called, [])

    def test_issue_close_failure_stops_before_requests(self):
        with self.assertRaisesRegex(DispatchGuardError, "closure was not verified"):
            self.invoke(close_issue=lambda number: False)

    def test_success_commits_marker_then_closes_issue(self):
        order = []
        def commit(marker):
            order.append(("marker", marker["run_id"], marker["window"]))
            return {"commit_sha": "b" * 40, "parent_sha": SHA,
                    "remote_main_sha": "b" * 40}
        def close(number):
            order.append(("close", number))
            return True
        marker = self.invoke(commit_marker=commit, close_issue=close)
        self.assertEqual([x[0] for x in order], ["marker", "close"])
        self.assertEqual(marker["state"], "CONSUMED_BEFORE_MEXC_REQUESTS")
        self.assertEqual(marker["window"]["start_utc_inclusive"], START_UTC)
        self.assertEqual(marker["window"]["end_utc_exclusive"], END_UTC)

    def test_rerun_with_consumed_marker_is_rejected(self):
        consumed = self.invoke()
        with self.assertRaises(DispatchGuardError):
            self.invoke(marker_exists=lambda: True)
        self.assertEqual(consumed["run_id"], "12345")

    def test_persistence_accepts_only_matching_consumed_marker_identity(self):
        marker = self.invoke()
        validate_persisted_marker(marker, issue_number=ISSUE_NUMBER,
                                  issue_title=ISSUE_TITLE, command=COMMAND, run_id="12345")
        validate_persisted_marker(marker, issue_number=ISSUE_NUMBER,
                                  issue_title=ISSUE_TITLE, command=COMMAND, run_id="12345")  # idempotent revalidation
        for field, value in [("issue_number", 9), ("issue_title", "wrong"),
                             ("command", "/wrong"), ("run_id", "other"),
                             ("state", "NOT_CONSUMED")]:
            changed = dict(marker)
            changed[field] = value
            with self.subTest(field=field), self.assertRaises(DispatchGuardError):
                validate_persisted_marker(changed, issue_number=ISSUE_NUMBER,
                                          issue_title=ISSUE_TITLE, command=COMMAND, run_id="12345")

    def test_fixed_window_and_unique_marker_identity_are_pinned(self):
        self.assertEqual(START_UTC, "2021-01-01T00:00:00Z")
        self.assertEqual(END_UTC, "2026-12-09T00:00:00Z")
        self.assertEqual(MARKER_PATH, "data/mexc/acquisition_dispatches/2021-01-01_2026-12-09.json")

    def test_workflow_is_fail_closed_and_orders_marker_and_close_before_acquisition(self):
        root = pathlib.Path(__file__).resolve().parents[1]
        workflow = (root / ".github/workflows/mexc-historical-data-acquisition.yml").read_text()
        self.assertNotIn("workflow_dispatch:", workflow)
        self.assertIn("github.event.comment.author_association == 'OWNER'", workflow)
        self.assertIn("github.event.comment.user.login == 'takenthatusernameis-collab'", workflow)
        self.assertIn("github.event.comment.body == '/mexc-historical-data-acquisition-2021-01-01-2026-12-09'", workflow)
        self.assertEqual(workflow.count("CONTROL_ISSUE_NUMBER: '59'"), 2)
        self.assertIn("2021-01-01T00:00:00Z", workflow)
        self.assertIn("2026-12-09T00:00:00Z", workflow)
        self.assertLess(workflow.index("consume"), workflow.index("Acquire paginated candles"))
        self.assertLess(workflow.index("close the exact control issue"), workflow.index("Acquire paginated candles"))
        self.assertIn("steps.acquire.outputs.started == 'true'", workflow)
        self.assertIn("verify-persisted-marker", workflow)


if __name__ == "__main__":
    unittest.main()
