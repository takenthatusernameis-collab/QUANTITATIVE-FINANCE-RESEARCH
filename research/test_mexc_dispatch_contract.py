"""Regression tests for the owner-authenticated MEXC runner fallback."""

from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
BRIDGE = ROOT / ".github" / "workflows" / "chatgpt-control-pr-dispatch.yml"
WORKFLOW = ROOT / ".github" / "workflows" / "mexc-perp-source-preflight.yml"
REFERENCE = ROOT / "skills" / "continuous-improvement" / "references" / "repository-execution.md"


class MEXCDispatchContractTests(unittest.TestCase):
    def setUp(self):
        self.bridge = BRIDGE.read_text(encoding="utf-8")
        self.workflow = WORKFLOW.read_text(encoding="utf-8")
        self.reference = REFERENCE.read_text(encoding="utf-8")

    def test_exact_owner_command_maps_to_one_fixed_workflow(self):
        command = "/qfr-preflight-mexc-perp-market-data-source"
        workflow_id = "mexc-perp-source-preflight.yml"
        self.assertIn(f"github.event.comment.body == '{command}'", self.bridge)
        self.assertIn(f"{command})", self.bridge)
        self.assertIn(f'workflow_id="{workflow_id}"', self.bridge)
        self.assertIn(f"| `{command}` | `{workflow_id}` |", self.reference)

    def test_dispatch_is_provenance_bound_and_cross_comment_deduplicated(self):
        block_start = self.bridge.index('if [ "$workflow_id" = "mexc-perp-source-preflight.yml" ]')
        block_end = self.bridge.index("\n          fi", block_start) + len("\n          fi")
        dedupe = self.bridge[block_start:block_end]
        self.assertIn("/actions/workflows/$workflow_id/runs?event=workflow_dispatch&per_page=100", dedupe)
        self.assertIn("display_title", dedupe)
        self.assertIn(".name", dedupe)
        self.assertIn("source_sha", dedupe)
        self.assertIn('source_comment_id:$comment_id', self.bridge)
        self.assertIn('source_control_pr:$control_pr', self.bridge)
        self.assertIn('source_actor:$actor', self.bridge)
        self.assertIn('source_sha:$source_sha', self.bridge)

    def test_runner_checks_out_exact_source_and_has_no_recurring_or_push_trigger(self):
        self.assertIn("run-name: MEXC perpetual source preflight / " + "$" + "{{ inputs.source_sha }}", self.workflow)
        self.assertIn('test "$SOURCE_SHA" = "$GITHUB_SHA"', self.workflow)
        self.assertEqual(self.workflow.count("ref: " + "$" + "{{ inputs.source_sha }}"), 2)
        self.assertIn('test "$(git rev-parse HEAD)" = "$SOURCE_SHA"', self.workflow)
        self.assertIn("contents: read", self.workflow)
        self.assertIn("timeout-minutes: 15", self.workflow)
        self.assertIn("cancel-in-progress: false", self.workflow)
        self.assertNotIn("schedule:", self.workflow)
        self.assertNotIn("push:", self.workflow)

    def test_probe_is_fixed_to_public_read_only_endpoint_and_never_accepts_source(self):
        module = module_text()
        self.assertIn('BASE_URL = "https://api.mexc.com"', module)
        self.assertIn('method="GET"', module)
        self.assertIn('"source_acceptance": "NOT_ACCEPTED"', module)
        self.assertIn("access_denied_or_legal_restriction_do_not_bypass", module)
        self.assertNotIn("API_KEY", module)
        self.assertNotIn("POST", module)
        self.assertNotIn("/order/submit", module.lower())
        self.assertIn("retention-days: 30", self.workflow)
        download_step = self.workflow.split("uses: actions/download-artifact@v4", 1)[1]
        self.assertIn("path: " + "$" + "{{ runner.temp }}", download_step)
        self.assertIn('cp "$RUNNER_TEMP/mexc-perp-preflight/preflight.json"', download_step)

    def test_readme_teaches_exchange_failure_classification(self):
        self.assertIn("Exchange access failure classification", self.reference)
        self.assertIn("401/403/451", self.reference)
        self.assertIn("Do not use proxies, VPNs, IP rotation", self.reference)
        self.assertIn("including another runner region", self.reference)
        self.assertIn("runner_network_or_transport_failure", module_text())


def module_text():
    return (ROOT / "research" / "mexc_perp_source_preflight.py").read_text(encoding="utf-8")


if __name__ == "__main__":
    unittest.main()
