"""Regression tests for the exact GitHub Actions dispatch input contract."""
from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parents[1]
BRIDGE = ROOT / ".github" / "workflows" / "chatgpt-control-pr-dispatch.yml"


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

    def test_alfred_workflow_runs_as_module_for_package_imports(self):
        workflow = (ROOT / ".github" / "workflows" / "h41-alfred-initial-release-preflight.yml").read_text(encoding="utf-8")
        self.assertIn("python -m research.h41_alfred_initial_release_preflight", workflow)
        self.assertNotIn("python research/h41_alfred_initial_release_preflight.py", workflow)


if __name__ == "__main__":
    unittest.main()
