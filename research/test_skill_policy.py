import json
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
README = (ROOT / "README.md").read_text(encoding="utf-8")
SKILL_PATH = ROOT / "skills" / "continuous-improvement" / "SKILL.md"
SKILL = SKILL_PATH.read_text(encoding="utf-8")
EVALUATION = (
    ROOT / "skills" / "continuous-improvement" / "references" / "skill-evaluation.md"
).read_text(encoding="utf-8")
OPERATIONS = (
    ROOT / "skills" / "continuous-improvement" / "references" / "agent-operations.md"
).read_text(encoding="utf-8")
CONTEXT = (
    ROOT / "skills" / "continuous-improvement" / "references" / "context-management.md"
).read_text(encoding="utf-8")
REPOSITORY_EXECUTION = (
    ROOT / "skills" / "continuous-improvement" / "references" / "repository-execution.md"
).read_text(encoding="utf-8")
EVALUATION_TEMPLATE = json.loads(
    (ROOT / "skills" / "continuous-improvement" / "templates" / "evaluation-record.template.json")
    .read_text(encoding="utf-8")
)
HISTORY_ARCHIVE = ROOT / "reports" / "archive" / "README-research-history-2026-12-03.md"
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

    def test_context_exhaustion_uses_durable_progressive_disclosure(self):
        for phrase in (
            "gradual disclosure",
            "durable, timestamped session checkpoint",
            "verified facts",
            "re-read the latest mainline state",
            "single safest next action",
        ):
            self.assertIn(phrase, README.lower())

    def test_skill_uses_evaluation_driven_improvement(self):
        for phrase in (
            "evaluation-first",
            "representative evaluation set",
            "holdout cases",
            "real deployment",
            "Pareto frontier",
            "task success",
            "safety",
            "token",
        ):
            self.assertIn(phrase.lower(), SKILL.lower())

    def test_skill_uses_progressive_disclosure_references(self):
        self.assertIn("references/context-management.md", SKILL)
        self.assertIn("references/skill-evaluation.md", SKILL)
        self.assertIn("name: antifragile-incremental-improvement", SKILL)

    def test_skill_promotion_requires_incremental_value_not_only_success(self):
        for phrase in (
            "no-skill",
            "marginal value",
            "two successful runs alone",
            "PROVISIONAL",
        ):
            self.assertIn(phrase.lower(), SKILL.lower())

    def test_skill_evaluation_covers_paired_ablation_and_routing(self):
        for phrase in (
            "Arm A",
            "Arm B",
            "clean, isolated runs",
            "independent trials",
            "activation precision and recall",
            "near misses",
            "total cost per successful task",
            "prompt-injection",
            "distinctiveness",
            "held-out",
        ):
            self.assertIn(phrase.lower(), EVALUATION.lower())

    def test_wakeup_contract_keeps_conditional_procedures_and_history_out_of_context(self):
        self.assertLessEqual(len(README.splitlines()), 260)
        self.assertIn("references/repository-execution.md", README)
        self.assertIn("README-research-history-2026-12-03.md", README)
        self.assertNotRegex(README, r"(?m)^## 2026-")
        self.assertTrue(HISTORY_ARCHIVE.is_file())
        self.assertIn("relative links were rebased", HISTORY_ARCHIVE.read_text(encoding="utf-8"))

    def test_repository_execution_reference_preserves_exact_sha_and_least_privilege(self):
        for phrase in ("exact triggering commit", "least-privilege", "expected SHA", "fixed target", "verify"):
            self.assertIn(phrase.lower(), REPOSITORY_EXECUTION.lower())

    def test_agent_operations_covers_risk_authorization_and_replay_safety(self):
        for phrase in (
            "reach",
            "error criticality",
            "autonomy and blast radius",
            "regulatory exposure",
            "data sensitivity",
            "fail closed",
            "untrusted inputs",
            "compare-and-swap",
            "reconcile the destination state before retrying",
            "idempotency",
            "append-only record",
            "rollback triggers",
        ):
            self.assertIn(phrase.lower(), OPERATIONS.lower())

    def test_evaluation_reference_has_risk_tiers_and_failure_triage(self):
        for phrase in (
            "Risk-tiered readiness",
            "hard gates",
            "held-out confirmation",
            "evaluation setup",
            "human judgments",
            "end-to-end trajectories",
            "end-to-end trajectories",
            "saturation",
        ):
            self.assertIn(phrase.lower(), EVALUATION.lower())

    def test_evaluation_record_template_has_auditable_required_sections(self):
        for key in (
            "schema_version",
            "capability_gap",
            "risk_assessment",
            "environment",
            "datasets",
            "protocol",
            "metrics",
            "results",
            "routing",
            "rollout",
            "review",
            "decision",
        ):
            self.assertIn(key, EVALUATION_TEMPLATE)
        self.assertTrue(EVALUATION_TEMPLATE["metrics"]["no_aggregate_override_of_hard_gates"])
        self.assertFalse(EVALUATION_TEMPLATE["datasets"]["holdout"]["accessed_by_authoring_or_tuning_agent"])

    def test_context_management_preserves_state_and_safe_resume(self):
        for phrase in (
            "checkpoint schema version",
            "pending/ambiguous side effects",
            "single next action",
            "do not append session transcripts",
            "validate the checkpoint's referenced paths and SHAs",
        ):
            self.assertIn(phrase.lower(), CONTEXT.lower())

    def test_admission_guard_uses_current_node24_action_releases(self):
        self.assertIn("uses: actions/checkout@v7", GUARD_WORKFLOW)
        self.assertIn("uses: actions/setup-python@v7", GUARD_WORKFLOW)
        self.assertNotIn("actions/checkout@v4", GUARD_WORKFLOW)
        self.assertNotIn("actions/setup-python@v5", GUARD_WORKFLOW)
        self.assertIn("ref: ${{ github.sha }}", GUARD_WORKFLOW)

    def test_admission_guard_runs_when_skill_files_change(self):
        self.assertEqual(
            GUARD_WORKFLOW.count("      - 'skills/**'"),
            2,
            "The guard must run for skills/** changes on both push and pull_request.",
        )


if __name__ == "__main__":
    unittest.main()
