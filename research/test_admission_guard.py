import tempfile
import unittest
from pathlib import Path

from research.admission_guard import validate_repo


VALID_PREREG = """Hypothesis ID: QFR-TEST-01
Preregistration frozen (UTC): 2026-11-28T13:11:46Z
Difficulty: LOW
Difficulty rationale: One public source, one simple feature, deterministic validation.
Timebox start (UTC): 2026-11-28T13:11:46Z
Maximum substantive cycles: 2
Implementation deadline (UTC): 2026-11-29T13:11:46Z
Final research conclusion deadline (UTC): 2026-11-30T13:11:46Z
Expiry rule: At expiry close unresolved work as INCONCLUSIVE/INFEASIBLE.
"""


class AdmissionGuardTests(unittest.TestCase):
    def make_repo(self, prereg: str = VALID_PREREG, include_module: bool = True) -> Path:
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        root = Path(temp.name)
        (root / "README.md").write_text(
            "COMMIT TO REPOSITORY THE PENDING TASK\n\n# Test repository\n",
            encoding="utf-8",
        )
        research = root / "research"
        research.mkdir()
        (research / "PREREGISTERED-test.md").write_text(prereg, encoding="utf-8")
        if include_module:
            (research / "model.py").write_text('HYPOTHESIS_ID = "QFR-TEST-01"\n', encoding="utf-8")
        return root

    def test_registry_duplicate_hypothesis_ids_fail(self):
        root = self.make_repo(include_module=False)
        registry = root / "research" / "HYPOTHESIS-REGISTRY.md"
        registry.write_text(
            "| ID | Hypothesis |\n|---|---|\n"
            "| QFR-TEST-01 | first row |\n"
            "| QFR-TEST-01 | duplicate row |\n",
            encoding="utf-8",
        )
        errors = validate_repo(root)
        self.assertTrue(any("duplicate hypothesis ID QFR-TEST-01" in error for error in errors))

    def test_registry_unique_hypothesis_ids_pass(self):
        root = self.make_repo(include_module=False)
        registry = root / "research" / "HYPOTHESIS-REGISTRY.md"
        registry.write_text(
            "| ID | Hypothesis |\n|---|---|\n"
            "| QFR-TEST-01 | first row |\n"
            "| QFR-TEST-02 | second row |\n",
            encoding="utf-8",
        )
        self.assertEqual(validate_repo(root), [])

    def test_valid_timebox_and_exact_module_match_pass(self):
        self.assertEqual(validate_repo(self.make_repo()), [])

    def test_readme_requires_original_commit_directive_as_exact_first_line(self):
        root = self.make_repo()
        readme = root / "README.md"
        readme.write_text("# Heading\n\nCOMMIT TO REPOSITORY THE PENDING TASK\n", encoding="utf-8")
        errors = validate_repo(root)
        self.assertTrue(any("README.md: first line must be exactly" in error for error in errors))

    def test_over_budget_cycle_count_fails(self):
        prereg = VALID_PREREG.replace("Maximum substantive cycles: 2", "Maximum substantive cycles: 3")
        errors = validate_repo(self.make_repo(prereg))
        self.assertTrue(any("permits at most 2" in error for error in errors))

    def test_missing_preregistration_for_module_fails(self):
        root = self.make_repo(include_module=False)
        (root / "research" / "model.py").write_text('HYPOTHESIS_ID = "QFR-MISSING-02"\n', encoding="utf-8")
        errors = validate_repo(root)
        self.assertTrue(any("QFR-MISSING-02 requires exactly one" in error for error in errors))

    def test_missing_timebox_start_fails(self):
        prereg = VALID_PREREG.replace("Timebox start (UTC): 2026-11-28T13:11:46Z\n", "")
        errors = validate_repo(self.make_repo(prereg))
        self.assertTrue(any("missing exact Timebox start" in error for error in errors))


    def test_bold_markdown_preregistration_labels_are_supported(self):
        prereg = VALID_PREREG
        for label in (
            "Hypothesis ID",
            "Preregistration frozen (UTC)",
            "Difficulty",
            "Difficulty rationale",
            "Timebox start (UTC)",
            "Maximum substantive cycles",
            "Implementation deadline (UTC)",
            "Final research conclusion deadline (UTC)",
            "Expiry rule",
        ):
            prereg = prereg.replace(f"{label}:", f"**{label}:**")
        self.assertEqual(validate_repo(self.make_repo(prereg)), [])

    def test_research_push_workflow_requires_exact_admission_prefix(self):
        root = self.make_repo(include_module=False)
        workflows = root / ".github" / "workflows"
        workflows.mkdir(parents=True)
        (workflows / "research-preflight.yml").write_text(
            "on:\n  push:\n    paths:\n      - 'research/**'\njobs:\n  run:\n    runs-on: ubuntu-latest\n",
            encoding="utf-8",
        )
        errors = validate_repo(root)
        self.assertTrue(any("research push workflow must require" in error for error in errors))

    def test_research_push_workflow_with_exact_admission_prefix_passes(self):
        root = self.make_repo(include_module=False)
        workflows = root / ".github" / "workflows"
        workflows.mkdir(parents=True)
        (workflows / "research-preflight.yml").write_text(
            "on:\n  push:\n    paths:\n      - 'research/**'\njobs:\n  run:\n"
            "    if: startsWith(github.event.head_commit.message, '[QFR-ADMIT] research:')\n",
            encoding="utf-8",
        )
        self.assertEqual(validate_repo(root), [])

    def test_research_push_workflow_cannot_trigger_on_global_registry_updates(self):
        root = self.make_repo(include_module=False)
        workflows = root / ".github" / "workflows"
        workflows.mkdir(parents=True)
        (workflows / "research-preflight.yml").write_text(
            "on:\n  push:\n    paths:\n"
            "      - 'research/HYPOTHESIS-REGISTRY.md'\n"
            "      - 'research/PREREGISTERED-test.md'\n"
            "jobs:\n  run:\n"
            "    if: startsWith(github.event.head_commit.message, '[QFR-ADMIT] research:')\n",
            encoding="utf-8",
        )
        errors = validate_repo(root)
        self.assertTrue(any("registry-only changes must not trigger" in error for error in errors))

    def test_non_utc_deadline_fails(self):
        prereg = VALID_PREREG.replace("2026-11-29T13:11:46Z", "2026-11-29T15:11:46+02:00")
        errors = validate_repo(self.make_repo(prereg))
        self.assertTrue(any("deadlines must be exact UTC" in error for error in errors))


    def test_admission_guard_runs_for_any_workflow_file_change(self):
        root = Path(__file__).resolve().parents[1]
        workflow_path = root / ".github" / "workflows" / "research-admission-guard.yml"
        workflow = workflow_path.read_text(encoding="utf-8")
        self.assertEqual(
            workflow.count("      - '.github/workflows/**'"),
            2,
            "The admission guard must run for workflow changes on both push and pull_request.",
        )
        self.assertEqual(
            workflow.count("      - 'README.md'"),
            2,
            "The admission guard must run when the scheduled README entry point changes.",
        )


if __name__ == "__main__":
    unittest.main()
