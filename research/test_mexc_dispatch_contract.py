"""Regression tests for MEXC route retirement and future exchange fallback policy."""

from pathlib import Path
import json
import unittest

ROOT = Path(__file__).resolve().parents[1]
BRIDGE = ROOT / ".github" / "workflows" / "chatgpt-control-pr-dispatch.yml"
RETIRED_WORKFLOW = ROOT / ".github" / "workflows" / "mexc-perp-source-preflight.yml"
REFERENCE = ROOT / "skills" / "continuous-improvement" / "references" / "repository-execution.md"
README = ROOT / "README.md"
MODULE = ROOT / "research" / "mexc_perp_source_preflight.py"
TASK = ROOT / "tasks" / "MEXC-PERP-FUNDING-CROWDING-RESEARCH.md"
MANIFEST = ROOT / "reports" / "generated" / "mexc-perp-source-preflight" / "47396166947" / "preflight.json"


class MEXCRouteRetirementTests(unittest.TestCase):
    def setUp(self):
        self.bridge = BRIDGE.read_text(encoding="utf-8")
        self.reference = REFERENCE.read_text(encoding="utf-8")
        self.readme = README.read_text(encoding="utf-8")
        self.module = MODULE.read_text(encoding="utf-8")
        self.task = TASK.read_text(encoding="utf-8")

    def test_closed_mexc_dispatch_command_and_workflow_are_retired(self):
        command = "/qfr-preflight-mexc-perp-market-data-source"
        workflow_id = "mexc-perp-source-preflight.yml"
        self.assertNotIn(f"github.event.comment.body == '{command}'", self.bridge)
        self.assertNotIn(f"{command})", self.bridge)
        self.assertNotIn(f'workflow_id="{workflow_id}"', self.bridge)
        self.assertNotIn(f'workflow_id" = "{workflow_id}"', self.bridge)
        self.assertFalse(RETIRED_WORKFLOW.exists())
        self.assertNotIn(f"| `{command}` |", self.reference)
        self.assertIn("Its one-shot bridge command and manually dispatchable workflow have been retired", self.reference)

    def test_future_exchange_tasks_require_distinct_fixed_target_workflows(self):
        self.assertIn("fixed-target workflow", self.readme)
        self.assertIn("exact owner-only bridge command", self.readme)
        self.assertIn("never reuse the MEXC host or workflow for another venue", self.readme)
        self.assertIn("Creating an isolated runner route for another exchange", self.reference)
        self.assertIn("Do not copy the MEXC workflow", self.reference)
        self.assertIn("free-form URLs", self.reference)
        self.assertIn("task identity plus source SHA", self.reference)

    def test_mexc_probe_code_remains_read_only_and_non_authoritative(self):
        self.assertIn('BASE_URL = "https://api.mexc.com"', self.module)
        self.assertIn('method="GET"', self.module)
        self.assertIn('"source_acceptance": "NOT_ACCEPTED"', self.module)
        self.assertIn("access_denied_or_legal_restriction_do_not_bypass", self.module)
        self.assertNotIn("API_KEY", self.module)
        self.assertNotIn("POST", self.module)
        self.assertNotIn("/order/submit", self.module.lower())

    def test_runner_manifest_links_to_verified_artifact_and_keeps_source_unaccepted(self):
        manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
        self.assertEqual(manifest["execution_status"], "COMPLETED")
        self.assertEqual(manifest["source_acceptance"], "NOT_ACCEPTED")
        self.assertEqual(manifest["catalogue"]["row_count"], 696)
        self.assertEqual(manifest["sample_checks"]["kline_bar_count"], 168)
        self.assertEqual(manifest["raw_artifact"]["artifact_id"], 15872504712)
        self.assertEqual(
            manifest["raw_artifact"]["zip_sha256"],
            "202b32129732140c3f8b14aa8fdb6a6808bd1f4715717be6711c00bd38d1578e",
        )
        self.assertTrue(manifest["raw_artifact"]["response_hashes_independently_verified"])
        self.assertEqual(manifest["workflow_run_conclusion"], "failure")
        self.assertEqual(manifest["preflight_job_conclusion"], "success")

    def test_closed_task_records_repair_boundary_and_no_third_attempt(self):
        self.assertIn("CLOSED — INCONCLUSIVE", self.task)
        self.assertIn("corrected to", self.task)
        self.assertIn("not rerun", self.task)
        self.assertIn("Do not re-dispatch this source task", self.task)


if __name__ == "__main__":
    unittest.main()
