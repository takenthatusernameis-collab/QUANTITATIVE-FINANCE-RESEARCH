"""Regression tests for the exact GitHub Actions dispatch input contract."""
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]
BRIDGE = ROOT / ".github" / "workflows" / "chatgpt-control-pr-dispatch.yml"
EXECUTION_REFERENCE = ROOT / "skills" / "continuous-improvement" / "references" / "repository-execution.md"
HISTORY_ARCHIVE = ROOT / "reports" / "archive" / "README-research-history-2026-12-03.md"


def workflow_branch(text: str, workflow_id: str) -> str:
    lines = text.splitlines()
    marker = f'elif [ "$workflow_id" = "{workflow_id}" ]; then'
    start = next((index for index, line in enumerate(lines) if line.strip() == marker), None)
    if start is None:
        raise AssertionError(f"missing dedicated dispatch branch for {workflow_id}")
    end = len(lines)
    for index in range(start + 1, len(lines)):
        if re.match(r'^\s*(?:elif \[|else$)', lines[index]):
            end = index
            break
    return "\n".join(lines[start:end])


class ControlDispatchContractTests(unittest.TestCase):
    def setUp(self):
        self.text = BRIDGE.read_text(encoding="utf-8")

    def test_alfred_target_receives_only_declared_inputs(self):
        branch = workflow_branch(self.text, "h41-alfred-initial-release-preflight.yml")
        self.assertIn("source_comment_id:$comment_id", branch)
        self.assertIn("source_control_pr:$control_pr", branch)
        self.assertIn("source_actor:$actor", branch)
        self.assertIn("source_sha:$source_sha", branch)
        self.assertNotIn("full_history", branch)
        self.assertNotIn("--argjson", branch)

    def test_h41_archive_target_retains_its_full_history_input(self):
        branch = workflow_branch(self.text, "h41-reserve-source-preflight.yml")
        self.assertIn("full_history:$full_history", branch)
        self.assertIn("--argjson full_history", branch)

    def test_alfred_command_is_exactly_allowlisted_to_its_target(self):
        self.assertIn("github.event.comment.body == '/qfr-probe-h41-alfred-initial-release'", self.text)
        self.assertIn('/qfr-probe-h41-alfred-initial-release)', self.text)
        self.assertIn('workflow_id="h41-alfred-initial-release-preflight.yml"', self.text)

    def test_bridge_uses_pinned_runner_and_new_concurrency_generation(self):
        self.assertIn("group: qfr-control-pr-${{ github.event.issue.number }}-ubuntu2204-v2", self.text)
        self.assertIn("runs-on: ubuntu-22.04", self.text)

    def test_alfred_dispatch_is_cross_comment_idempotent_by_source_sha(self):
        self.assertIn("actions/workflows/$workflow_id/runs?event=workflow_dispatch&per_page=100", self.text)
        self.assertIn('((.display_title // "") + " " + (.name // ""))', self.text)
        self.assertNotIn('(.display_title // .name // "")', self.text)
        workflow = (ROOT / ".github" / "workflows" / "h41-alfred-initial-release-preflight.yml").read_text(encoding="utf-8")
        self.assertIn("run-name: H.4.1 ALFRED initial-release vintage preflight / ${{ inputs.source_sha }}", workflow)
        self.assertIn("runs-on: ubuntu-22.04", workflow)


    def test_alfred_target_checks_out_the_exact_dispatched_commit(self):
        workflow = (ROOT / ".github" / "workflows" / "h41-alfred-initial-release-preflight.yml").read_text(encoding="utf-8")
        self.assertEqual(workflow.count("ref: ${{ inputs.source_sha }}"), 2)
        self.assertIn('CHECKED_OUT_SHA="$(git rev-parse HEAD)"', workflow)
        self.assertIn('test "$CHECKED_OUT_SHA" = "$SOURCE_SHA"', workflow)
        self.assertIn('--github-sha "$CHECKED_OUT_SHA"', workflow)
        self.assertNotIn('--github-sha "$GITHUB_SHA"', workflow)
        self.assertIn('test "$SOURCE_SHA" = "$CHECKED_OUT_SHA"', workflow)


    def test_cftc_swaps_target_receives_only_declared_provenance_inputs(self):
        branch = workflow_branch(self.text, "cftc-weekly-swaps-source-preflight.yml")
        self.assertIn("source_comment_id:$comment_id", branch)
        self.assertIn("source_control_pr:$control_pr", branch)
        self.assertIn("source_actor:$actor", branch)
        self.assertIn("source_sha:$source_sha", branch)
        self.assertNotIn("full_history", branch)

    def test_cftc_swaps_command_is_exactly_allowlisted_to_its_target(self):
        self.assertIn("github.event.comment.body == '/qfr-preflight-cftc-weekly-swaps-source'", self.text)
        self.assertIn('/qfr-preflight-cftc-weekly-swaps-source)', self.text)
        self.assertIn('workflow_id="cftc-weekly-swaps-source-preflight.yml"', self.text)

    def test_cftc_swaps_dispatch_is_cross_comment_idempotent_by_source_sha(self):
        self.assertIn('Equivalent CFTC Weekly Swaps source preflight already exists', self.text)
        workflow = (ROOT / ".github" / "workflows" / "cftc-weekly-swaps-source-preflight.yml").read_text(encoding="utf-8")
        self.assertIn("run-name: CFTC Weekly Swaps post-2018 FX ticket-panel source preflight / ${{ inputs.source_sha }}", workflow)
        self.assertIn("actions/workflows/$workflow_id/runs?event=workflow_dispatch&per_page=100", self.text)

    def test_cftc_swaps_target_checks_out_the_exact_dispatched_commit(self):
        workflow = (ROOT / ".github" / "workflows" / "cftc-weekly-swaps-source-preflight.yml").read_text(encoding="utf-8")
        self.assertEqual(workflow.count("ref: ${{ inputs.source_sha }}"), 2)
        self.assertIn('CHECKED_OUT_SHA="$(git rev-parse HEAD)"', workflow)
        self.assertIn('test "$CHECKED_OUT_SHA" = "$SOURCE_SHA"', workflow)
        self.assertIn('--source-sha "$SOURCE_SHA"', workflow)
        self.assertNotIn("push:", workflow)
        self.assertNotIn("schedule:", workflow)


    def test_fed_h10_target_command_is_exactly_allowlisted_to_its_target(self):
        command = "/qfr-preflight-fed-h10-fx-target-panel-source"
        workflow_id = "fed-h10-fx-target-panel-source-preflight.yml"
        self.assertIn(f"github.event.comment.body == '{command}'", self.text)
        self.assertIn(f"{command})", self.text)
        self.assertIn(f'workflow_id="{workflow_id}"', self.text)
        self.assertIn("Equivalent Federal Reserve H.10 source preflight already exists", self.text)
        workflow = (ROOT / ".github" / "workflows" / workflow_id).read_text(encoding="utf-8")
        self.assertIn("run-name: Federal Reserve H.10 FX target-panel source preflight / ${{ inputs.source_sha }}", workflow)
        self.assertEqual(workflow.count("ref: ${{ inputs.source_sha }}"), 2)
        self.assertNotIn("\\" + "${{", workflow)
        self.assertIn('CHECKED_OUT_SHA="$(git rev-parse HEAD)"', workflow)
        self.assertIn('test "$CHECKED_OUT_SHA" = "$SOURCE_SHA"', workflow)
        self.assertIn('--source-sha "$SOURCE_SHA"', workflow)
        self.assertNotIn("push:", workflow)
        self.assertNotIn("schedule:", workflow)

    def test_fed_h10_full_archive_command_dispatches_exact_sha_archive_mode(self):
        command = "/qfr-reconstruct-fed-h10-fx-target-panel-archive"
        workflow_id = "fed-h10-fx-target-panel-source-preflight.yml"
        self.assertIn(f"github.event.comment.body == '{command}'", self.text)
        self.assertIn(f"{command})", self.text)
        self.assertIn(f'workflow_id="{workflow_id}"', self.text)
        self.assertIn('full_archive="true"', self.text)
        branch = workflow_branch(self.text, workflow_id)
        self.assertIn("full_archive:$full_archive", branch)
        self.assertIn("--argjson full_archive", branch)
        workflow = (ROOT / ".github" / "workflows" / workflow_id).read_text(encoding="utf-8")
        self.assertIn("full_archive:", workflow)
        self.assertIn("FULL_ARCHIVE: " + "$" + "{{ inputs.full_archive }}", workflow)
        self.assertIn("--full-archive", workflow)
        self.assertIn("--panel-output", workflow)
        self.assertIn("--corrections-output", workflow)
        self.assertEqual(workflow.count("ref: " + "$" + "{{ inputs.source_sha }}"), 2)
        self.assertIn('CHECKED_OUT_SHA="$(git rev-parse HEAD)"', workflow)
        self.assertIn('test "$CHECKED_OUT_SHA" = "$SOURCE_SHA"', workflow)
        execution_reference = EXECUTION_REFERENCE.read_text(encoding="utf-8")
        self.assertIn(command, execution_reference)

    def test_closed_cftc_tff_source_route_is_not_dispatchable(self):
        command = "/qfr-preflight-cftc-tff-concentration-vix-source"
        workflow_id = "cftc-tff-concentration-vix-source-preflight.yml"
        self.assertNotIn(f"github.event.comment.body == '{command}'", self.text)
        self.assertNotIn(f"{command})", self.text)
        self.assertNotIn(f'workflow_id="{workflow_id}"', self.text)
        self.assertFalse((ROOT / ".github" / "workflows" / workflow_id).exists())

    def test_admission_guard_uses_pinned_runner(self):
        workflow = (ROOT / ".github" / "workflows" / "research-admission-guard.yml").read_text(encoding="utf-8")
        self.assertIn("runs-on: ubuntu-22.04", workflow)

    def test_alfred_workflow_runs_as_module_for_package_imports(self):
        workflow = (ROOT / ".github" / "workflows" / "h41-alfred-initial-release-preflight.yml").read_text(encoding="utf-8")
        self.assertIn("python -m research.h41_alfred_initial_release_preflight", workflow)
        self.assertNotIn("python research/h41_alfred_initial_release_preflight.py", workflow)


    def test_every_allowlisted_command_is_documented_in_progressively_loaded_reference(self):
        execution_reference = EXECUTION_REFERENCE.read_text(encoding="utf-8")
        commands = re.findall(r"github[.]event[.]comment[.]body == '([^']+)'", self.text)
        self.assertTrue(commands)
        condition = self.text.split("    if: >-", 1)[1].split("    runs-on:", 1)[0]
        self.assertNotRegex(condition, r"\|\|\s*\)")
        self.assertEqual(len(commands), len(set(commands)))
        for command in commands:
            with self.subTest(command=command):
                self.assertIn(f"| `{command}` |", execution_reference)


    def test_closed_dol_source_route_is_not_dispatchable(self):
        command = "/qfr-preflight-dol-state-iur-source"
        workflow_id = "dol-state-iur-source-preflight.yml"
        self.assertNotIn(f"github.event.comment.body == '{command}'", self.text)
        self.assertNotIn(f"{command})", self.text)
        self.assertNotIn(f'workflow_id="{workflow_id}"', self.text)
        self.assertNotIn(f'if [ "$workflow_id" = "{workflow_id}" ]', self.text)
        self.assertFalse((ROOT / ".github" / "workflows" / workflow_id).exists())
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        self.assertNotIn(f"| `{command}` |", readme)
        self.assertNotIn(command, readme)


    def test_closed_cftc_cleared_margin_route_is_not_dispatchable(self):
        command = "/qfr-preflight-cftc-cleared-margin-source"
        workflow_id = "cftc-cleared-margin-source-preflight.yml"
        self.assertNotIn(f"github.event.comment.body == '{command}'", self.text)
        self.assertNotIn(f"{command})", self.text)
        self.assertNotIn(f'workflow_id="{workflow_id}"', self.text)
        self.assertNotIn(f'if [ "$workflow_id" = "{workflow_id}" ]', self.text)
        self.assertFalse((ROOT / ".github" / "workflows" / workflow_id).exists())
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        self.assertNotIn("| " + command + " |", readme)
        self.assertIn("CFTC cleared-margin source route closed", HISTORY_ARCHIVE.read_text(encoding="utf-8"))


    def test_ofr_ecb_usd_fx_source_route_is_not_dispatchable(self):
        command = "/qfr-preflight-ofr-ecb-usd-fx-source"
        workflow_id = "ofr-ecb-usd-fx-source-preflight.yml"
        self.assertNotIn(f"github.event.comment.body == '{command}'", self.text)
        self.assertNotIn(f"{command})", self.text)
        self.assertNotIn(f'workflow_id="{workflow_id}"', self.text)
        self.assertNotIn(f'if [ "$workflow_id" = "{workflow_id}" ]', self.text)
        self.assertFalse((ROOT / ".github" / "workflows" / workflow_id).exists())
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        self.assertNotIn(f"| `{command}` |", readme)
        self.assertIn("OFR collateral-wedge variation / ECB USD FX source screen closed", HISTORY_ARCHIVE.read_text(encoding="utf-8"))


    def test_closed_h8_boc_source_route_is_not_dispatchable(self):
        command = "/qfr-preflight-h8-credit-boc-fx-source"
        workflow_id = "h8-credit-boc-fx-source-preflight.yml"
        self.assertNotIn(f"github.event.comment.body == '{command}'", self.text)
        self.assertNotIn(f"{command})", self.text)
        self.assertNotIn(f'workflow_id="{workflow_id}"', self.text)
        self.assertNotIn(f'if [ "$workflow_id" = "{workflow_id}" ]', self.text)
        self.assertFalse((ROOT / ".github" / "workflows" / workflow_id).exists())
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        self.assertNotIn(f"| `{command}` |", readme)
        self.assertIn("H.8 / Bank of Canada FX source screen closed", HISTORY_ARCHIVE.read_text(encoding="utf-8"))




    def test_closed_cboe_implied_correlation_source_route_is_not_dispatchable(self):
        command = "/qfr-preflight-cboe-implied-correlation-term-structure"
        workflow_id = "cboe-implied-correlation-source-preflight.yml"
        self.assertNotIn(f"github.event.comment.body == '{command}'", self.text)
        self.assertNotIn(f"{command})", self.text)
        self.assertNotIn(f'workflow_id="{workflow_id}"', self.text)
        self.assertNotIn(f'if [ "$workflow_id" = "{workflow_id}" ]', self.text)
        self.assertFalse((ROOT / ".github" / "workflows" / workflow_id).exists())
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        self.assertNotIn(f"| `{command}` |", readme)
        self.assertNotIn(command, readme)
        self.assertIn("Cboe implied-correlation term-structure source screen closed", HISTORY_ARCHIVE.read_text(encoding="utf-8"))


    def test_finra_short_volume_command_is_exact_sha_allowlisted_and_idempotent(self):
        command = "/qfr-preflight-finra-short-volume-source"
        workflow_id = "finra-short-volume-source-preflight.yml"
        self.assertIn(f"github.event.comment.body == '{command}'", self.text)
        self.assertIn(f"{command})", self.text)
        self.assertIn(f'workflow_id="{workflow_id}"', self.text)
        self.assertIn("Equivalent FINRA short-volume source preflight already exists", self.text)
        branch = workflow_branch(self.text, workflow_id)
        self.assertIn("source_comment_id:$comment_id", branch)
        self.assertIn("source_control_pr:$control_pr", branch)
        self.assertIn("source_actor:$actor", branch)
        self.assertIn("source_sha:$source_sha", branch)
        workflow = (ROOT / ".github" / "workflows" / workflow_id).read_text(encoding="utf-8")
        self.assertIn("run-name: FINRA short-volume source preflight / " + "$" + "{{ inputs.source_sha }}", workflow)
        self.assertEqual(workflow.count("ref: " + "$" + "{{ inputs.source_sha }}"), 2)
        self.assertIn('test "$SOURCE_SHA" = "$GITHUB_SHA"', workflow)
        self.assertIn('test "$(git rev-parse HEAD)" = "$SOURCE_SHA"', workflow)
        self.assertIn("cancel-in-progress: false", workflow)
        self.assertIn("contents: read", workflow)
        self.assertNotIn("push:", workflow)
        self.assertNotIn("schedule:", workflow)


    def test_closed_h8_bank_treasury_holdings_source_route_is_not_dispatchable(self):
        command = "/qfr-preflight-h8-bank-treasury-holdings-source"
        workflow_id = "h8-bank-treasury-holdings-source-preflight.yml"
        self.assertNotIn(f"github.event.comment.body == '{command}'", self.text)
        self.assertNotIn(f"{command})", self.text)
        self.assertNotIn(f'workflow_id="{workflow_id}"', self.text)
        self.assertFalse((ROOT / ".github" / "workflows" / workflow_id).exists())
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        self.assertNotIn(f"| `{command}` |", readme)
        self.assertIn("H.8 bank Treasury holdings source screen closed", HISTORY_ARCHIVE.read_text(encoding="utf-8"))


    def test_ecb_bls_eurostat_retry_is_limited_to_one_completed_failure(self):
        self.assertIn('if [ "$run_count" -ge 2 ]', self.text)
        self.assertIn('if [ "$run_count" -eq 1 ]', self.text)
        self.assertIn('prior_status" != "completed"', self.text)
        self.assertIn('prior_conclusion" != "failure"', self.text)
        self.assertIn("The two-attempt ECB BLS / Eurostat Cycle 2 limit is exhausted", self.text)

    def test_ecb_bls_eurostat_command_is_one_shot_exact_sha_and_documented(self):
        command = "/qfr-preflight-ecb-bls-eurostat-source"
        workflow_id = "ecb-bls-eurostat-source-preflight.yml"
        self.assertIn(f"github.event.comment.body == '{command}'", self.text)
        self.assertIn(f"{command})", self.text)
        self.assertIn(f'workflow_id="{workflow_id}"', self.text)
        self.assertIn("Allowing the single corrective rerun after the prior completed execution failure.", self.text)
        branch = workflow_branch(self.text, workflow_id)
        self.assertIn("source_comment_id:$comment_id", branch)
        self.assertIn("source_control_pr:$control_pr", branch)
        self.assertIn("source_actor:$actor", branch)
        self.assertIn("source_sha:$source_sha", branch)
        workflow = (ROOT / ".github" / "workflows" / workflow_id).read_text(encoding="utf-8")
        self.assertIn("run-name: ECB BLS / Eurostat source preflight / " + "$" + "{{ inputs.source_sha }}", workflow)
        self.assertEqual(workflow.count("ref: " + "$" + "{{ inputs.source_sha }}"), 2)
        self.assertIn('test "$SOURCE_SHA" = "$GITHUB_SHA"', workflow)
        self.assertIn('test "$(git rev-parse HEAD)" = "$SOURCE_SHA"', workflow)
        self.assertIn("contents: read", workflow)
        self.assertNotIn("push:", workflow)
        self.assertNotIn("schedule:", workflow)
        execution_reference = EXECUTION_REFERENCE.read_text(encoding="utf-8")
        self.assertIn("| " + chr(96) + command + chr(96) + " |", execution_reference)


if __name__ == "__main__":
    unittest.main()
