import json
import pathlib
import tempfile
import unittest

from mexc_dispatch_guard import (
    DispatchRejected, consume_once, validate_trigger, verify_consumed_marker,
)


class DispatchGuardTests(unittest.TestCase):
    def event(self):
        return {
            "ref": "refs/heads/main", "event_name": "issue_comment",
            "issue": {"number": 123, "state": "open", "pull_request": None, "title": "MEXC dispatch"},
            "comment": {"author_association": "OWNER", "user": {"login": "owner"}, "body": "/run"},
        }

    def test_exact_owner_trigger_accepts_and_rejects_variants(self):
        validate_trigger(self.event(), issue_number=123, issue_title="MEXC dispatch",
                         owner_login="owner", command="/run")
        variants = []
        bad = self.event(); bad["comment"]["body"] += " "; variants.append(bad)
        bad = self.event(); bad["comment"]["user"]["login"] = "other"; variants.append(bad)
        bad = self.event(); bad["issue"]["pull_request"] = {"url": "pr"}; variants.append(bad)
        bad = self.event(); bad["issue"]["state"] = "closed"; variants.append(bad)
        bad = self.event(); bad["ref"] = "refs/heads/feature"; variants.append(bad)
        for event in variants:
            with self.subTest(event=event), self.assertRaises(DispatchRejected):
                validate_trigger(event, issue_number=123, issue_title="MEXC dispatch",
                                 owner_login="owner", command="/run")

    def setup_flow(self, root):
        marker_path = pathlib.Path(root) / "consumed.json"
        state = {"head": "trigger", "closed": False, "close_calls": 0}
        def latest(): return state["head"]
        def commit(path):
            state["head"] = "marker-commit"
            return "marker-commit", "trigger"
        def close():
            state["close_calls"] += 1
            state["closed"] = True
        def closed(): return state["closed"]
        marker = {"run_id": "77", "issue_number": 123, "start_utc": "2021-01-01T00:00:00Z",
                  "end_utc_exclusive": "2026-12-09T00:00:00Z"}
        return marker_path, marker, state, latest, commit, close, closed

    def test_stale_triggering_sha_stops_before_marker_or_close(self):
        with tempfile.TemporaryDirectory() as root:
            p,m,s,latest,commit,close,closed=self.setup_flow(root); s["head"]="newer"
            with self.assertRaises(DispatchRejected):
                consume_once(marker_path=p, marker=m, triggering_sha="trigger", latest_main=latest,
                             commit_marker=commit, close_issue=close, issue_is_closed=closed)
            self.assertFalse(p.exists()); self.assertEqual(s["close_calls"], 0)

    def test_marker_commit_failure_stops_before_issue_close(self):
        with tempfile.TemporaryDirectory() as root:
            p,m,s,latest,commit,close,closed=self.setup_flow(root)
            def fail(path): raise OSError("push rejected")
            with self.assertRaises(DispatchRejected):
                consume_once(marker_path=p, marker=m, triggering_sha="trigger", latest_main=latest,
                             commit_marker=fail, close_issue=close, issue_is_closed=closed)
            self.assertEqual(s["close_calls"], 0)

    def test_issue_close_failure_leaves_consumed_marker_and_never_retries(self):
        with tempfile.TemporaryDirectory() as root:
            p,m,s,latest,commit,close,closed=self.setup_flow(root)
            def fail(): raise OSError("close failed")
            with self.assertRaises(DispatchRejected):
                consume_once(marker_path=p, marker=m, triggering_sha="trigger", latest_main=latest,
                             commit_marker=commit, close_issue=fail, issue_is_closed=closed)
            self.assertTrue(p.exists())
            with self.assertRaises(DispatchRejected):
                consume_once(marker_path=p, marker=m, triggering_sha="trigger", latest_main=latest,
                             commit_marker=commit, close_issue=close, issue_is_closed=closed)
            self.assertEqual(s["close_calls"], 0)

    def test_duplicate_marker_rejects_rerun_before_side_effects(self):
        with tempfile.TemporaryDirectory() as root:
            p,m,s,latest,commit,close,closed=self.setup_flow(root); p.write_text("{}")
            with self.assertRaises(DispatchRejected):
                consume_once(marker_path=p, marker=m, triggering_sha="trigger", latest_main=latest,
                             commit_marker=commit, close_issue=close, issue_is_closed=closed)
            self.assertEqual(s["close_calls"], 0)

    def test_success_commits_direct_child_then_closes_issue(self):
        with tempfile.TemporaryDirectory() as root:
            p,m,s,latest,commit,close,closed=self.setup_flow(root)
            result=consume_once(marker_path=p, marker=m, triggering_sha="trigger", latest_main=latest,
                                commit_marker=commit, close_issue=close, issue_is_closed=closed)
            self.assertEqual(result,"marker-commit"); self.assertTrue(closed())
            self.assertEqual(s["close_calls"],1)

    def test_persistence_accepts_exact_marker_and_rejects_identity_mismatch(self):
        marker={"run_id":"77","issue_number":123,"start_utc":"2021-01-01T00:00:00Z",
                "end_utc_exclusive":"2026-12-09T00:00:00Z"}
        verify_consumed_marker(marker,run_id="77",issue_number=123,
                               start_utc="2021-01-01T00:00:00Z",end_utc="2026-12-09T00:00:00Z")
        with self.assertRaises(DispatchRejected):
            verify_consumed_marker(marker,run_id="78",issue_number=123,
                                   start_utc="2021-01-01T00:00:00Z",end_utc="2026-12-09T00:00:00Z")


    def test_marker_commit_must_be_direct_child_and_current_head(self):
        with tempfile.TemporaryDirectory() as root:
            p,m,s,latest,commit,close,closed=self.setup_flow(root)
            def wrong_parent(path):
                s["head"]="marker-commit"
                return "marker-commit","other-parent"
            with self.assertRaises(DispatchRejected):
                consume_once(marker_path=p, marker=m, triggering_sha="trigger", latest_main=latest,
                             commit_marker=wrong_parent, close_issue=close, issue_is_closed=closed)
            self.assertEqual(s["close_calls"],0)

    def test_issue_close_must_be_verified_not_merely_requested(self):
        with tempfile.TemporaryDirectory() as root:
            p,m,s,latest,commit,close,closed=self.setup_flow(root)
            def no_op_close():
                s["close_calls"] += 1
            with self.assertRaises(DispatchRejected):
                consume_once(marker_path=p, marker=m, triggering_sha="trigger", latest_main=latest,
                             commit_marker=commit, close_issue=no_op_close, issue_is_closed=closed)
            self.assertTrue(p.exists())
            self.assertEqual(s["close_calls"],1)


    def test_workflow_fails_closed_until_cycle_b_authorization_is_pinned(self):
        workflow = pathlib.Path(".github/workflows/mexc-historical-data-acquisition.yml").read_text(encoding="utf-8")
        self.assertIn("github.event.issue.number == 0", workflow)
        self.assertIn("github.ref == 'refs/heads/main'", workflow)
        self.assertIn("github.event.issue.state == 'open'", workflow)
        self.assertIn("github.event.issue.pull_request == null", workflow)
        self.assertIn("github.event.issue.title == 'MEXC historical data acquisition dispatch — 2026-12-09 window'", workflow)
        self.assertIn("github.event.comment.author_association == 'OWNER'", workflow)
        self.assertIn("github.event.comment.user.login == 'takenthatusernameis-collab'", workflow)
        self.assertIn("github.event.comment.body == '/mexc-historical-data-acquisition'", workflow)
        self.assertNotIn("workflow_dispatch:", workflow)
        self.assertIn("contents: write", workflow)
        self.assertIn("issues: write", workflow)
        consume = workflow.index("Consume authorization exactly once before any MEXC request")
        acquire = workflow.index("Acquire paginated candles and all funding history")
        self.assertLess(consume, acquire)
        self.assertIn("git push origin HEAD:main", workflow)
        self.assertIn("issue_is_closed", workflow)
        self.assertIn("verify_consumed_marker", workflow)
        self.assertIn("origin/main:{marker_path.as_posix()}", workflow)
        self.assertIn("GITHUB_EVENT_NAME", workflow)
        self.assertIn("GITHUB_REF", workflow)
        self.assertIn("2026-12-09T00:00:00Z", workflow)


if __name__ == "__main__":
    unittest.main()
