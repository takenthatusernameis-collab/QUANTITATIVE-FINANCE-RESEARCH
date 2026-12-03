import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
README = (ROOT / "README.md").read_text(encoding="utf-8")
SKILL_PATH = ROOT / "skills" / "continuous-improvement" / "SKILL.md"
SKILL = SKILL_PATH.read_text(encoding="utf-8")
GUARD_WORKFLOW = (
    ROOT / ".github" / "workflows" / "research-admission-guard.yml"
).read_text(encoding="utf-8")


class SkillPolicyTests(unittest.TestCase):
    def test_wakeup_contract_links_the_canonical_skill(self):
        self.assertIn("skills/continuous-improvement/SKILL.md", README)
        self.assertIn("independent successful executions", README)

    def test_skill_requires_independent_evidence_before_promotion(self):
        self.assertIn("Status:** PROVISIONAL", SKILL)
        self.assertIn("two independent successful executions", SKILL)
        self.assertIn("within one incident do not count", SKILL.lower())
        self.assertIn("traceable evidence", SKILL)
        self.assertIn("VERIFIED", SKILL)

    def test_skill_requires_regression_coverage_and_postcondition_checks(self):
        self.assertIn("deterministic regression coverage", SKILL)
        self.assertIn("postconditions", SKILL)
        self.assertIn("exact commit and target run", SKILL)

    def test_failed_replay_requires_review_and_counterexample_capture(self):
        self.assertIn("REVIEW_REQUIRED", SKILL)
        self.assertIn("counterexample", SKILL)
        self.assertIn("stop blind reuse", SKILL.lower())
        self.assertIn("rollback", SKILL)

    def test_skill_preserves_authorization_and_research_invariants(self):
        for required in (
            "repository-local changes",
            "scheduled automations",
            "explicit user authorization",
            "holdout protection",
            "Never store credentials",
        ):
            self.assertIn(required, SKILL)

    def test_admission_guard_runs_when_skill_files_change(self):
        self.assertEqual(
            GUARD_WORKFLOW.count("      - 'skills/**'"),
            2,
            "The guard must run for skills/** changes on both push and pull_request.",
        )


if __name__ == "__main__":
    unittest.main()
