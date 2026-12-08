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


if __name__ == "__main__":
    unittest.main()
