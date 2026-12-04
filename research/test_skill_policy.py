import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SKILLS = ROOT / "skills" / "continuous-improvement"
PERFORMANCE_SKILL = (
    ROOT / "skills" / "research-factory-performance-evaluation" / "SKILL.md"
).read_text(encoding="utf-8")
README = (ROOT / "README.md").read_text(encoding="utf-8")
SKILL = (SKILLS / "SKILL.md").read_text(encoding="utf-8")
OPERATIONS = (SKILLS / "references" / "agent-operations.md").read_text(encoding="utf-8")
EVALUATION = (SKILLS / "references" / "skill-evaluation.md").read_text(encoding="utf-8")
CONTEXT = (SKILLS / "references" / "context-management.md").read_text(encoding="utf-8")
EXECUTION = (SKILLS / "references" / "repository-execution.md").read_text(encoding="utf-8")
ARCHIVE = (ROOT / "reports" / "archive" / "README-research-history-2026-12-03.md").read_text(encoding="utf-8")
GUARD = (ROOT / ".github" / "workflows" / "research-admission-guard.yml").read_text(encoding="utf-8")


class SkillPolicyTests(unittest.TestCase):
    def test_readme_is_the_compact_bootstrap(self):
        self.assertLessEqual(len(README.splitlines()), 262)
        self.assertIn("skills/continuous-improvement/SKILL.md", README)
        self.assertIn("research-factory-performance-evaluation/SKILL.md", README)
        self.assertIn("references/repository-execution.md", README)
        self.assertIn("README-research-history-2026-12-03.md", README)
        self.assertNotRegex(README, r"(?m)^## 2026-")

    def test_skill_is_a_short_provisional_router(self):
        self.assertLessEqual(len(SKILL.splitlines()), 90)
        self.assertIn("Status:** PROVISIONAL", SKILL)
        self.assertIn("one credible task trace", SKILL)
        self.assertNotIn("two independent successful executions", SKILL)
        self.assertIn("REVIEW_REQUIRED", SKILL)
        self.assertIn("load references only when relevant", SKILL.lower())
        for ref in (
            "agent-operations.md",
            "skill-evaluation.md",
            "context-management.md",
            "repository-execution.md",
            "research-factory-performance-evaluation/SKILL.md",
        ):
            self.assertIn(ref, SKILL)

    def test_low_risk_skill_creation_and_use_are_expedited(self):
        self.assertIn("one well-documented failure", README.lower())
        self.assertIn("explicit user request", README)
        self.assertIn("may be applied immediately", README)
        self.assertIn("representative end-to-end replay", SKILL)
        self.assertIn("not prerequisites", SKILL)

    def test_evaluation_guidance_remains_proportionate_and_baseline_aware(self):
        self.assertIn("Baseline:", EVALUATION)
        self.assertIn("Candidate:", EVALUATION)
        self.assertIn("final confirmation cases", EVALUATION.lower())
        self.assertIn("safety or scientific-gate failure blocks promotion", EVALUATION)
        self.assertIn("without the proposed guidance", EVALUATION)
        self.assertIn("session report", EVALUATION)
        self.assertNotIn("evaluation-record.template.json", EVALUATION)

    def test_factory_performance_skill_measures_research_not_activity(self):
        self.assertIn("Status:** PROVISIONAL", PERFORMANCE_SKILL)
        self.assertIn("real-data hypothesis backtests", PERFORMANCE_SKILL)
        self.assertIn("Research versus operations effort", PERFORMANCE_SKILL)
        self.assertIn("never treat workflow reliability as evidence of predictive edge", PERFORMANCE_SKILL.lower())
        self.assertIn("do not change scheduled chatgpt/app automations", PERFORMANCE_SKILL.lower())
        self.assertIn("single well-documented recurring failure", PERFORMANCE_SKILL)

    def test_safe_operations_keep_authorization_and_replay_boundaries(self):
        for phrase in (
            "explicit authorization",
            "untrusted",
            "expected commit/blob shas",
            "inspect the destination state before retrying",
            "never overwrite newer work blindly",
            "revert only the change owned by this work",
        ):
            self.assertIn(phrase.lower(), OPERATIONS.lower())

    def test_context_guidance_preserves_resume_critical_state(self):
        for phrase in (
            "exact observed HEAD SHA",
            "unresolved side effects",
            "authorization",
            "one safest next action",
            "re-read current",
        ):
            self.assertIn(phrase.lower(), CONTEXT.lower())

    def test_repository_execution_remains_available_on_demand(self):
        for phrase in ("exact triggering commit", "least-privilege", "expected SHA", "fixed target"):
            self.assertIn(phrase.lower(), EXECUTION.lower())

    def test_archive_preserves_historical_evidence(self):
        self.assertIn("relative links were rebased", ARCHIVE)
        self.assertIn("46815313608/preflight.json", ARCHIVE)
        self.assertIn("46815553738/preflight.json", ARCHIVE)

    def test_admission_guard_tests_skill_changes_and_pins_current_actions(self):
        self.assertEqual(GUARD.count("      - 'skills/**'"), 2)
        self.assertIn("uses: actions/checkout@v7", GUARD)
        self.assertIn("uses: actions/setup-python@v7", GUARD)
        self.assertIn("ref: ${{ github.sha }}", GUARD)


if __name__ == "__main__":
    unittest.main()
