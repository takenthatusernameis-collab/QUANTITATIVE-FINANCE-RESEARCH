---
name: antifragile-incremental-improvement
description: Improve recurring repository workflows and agent skills from verified successes and failures. Use for repeatable procedures, agent mistakes, context pressure, handoffs or process improvement.
---

# Continuous improvement

**Status:** PROVISIONAL  
**Scope:** Written guidance and repository-local improvements. This skill does not grant permission to change external systems or app-level automations.

Keep the research wake-up contract in the README. Keep this file as the short guide to improving recurring work. Put conditional details in the references below and load them only when needed.

## Fast-path creation

- Create or update guidance after one credible task trace exposes a reusable failure pattern, repeated correction, or recurring bottleneck. Do not wait for two successful executions.
- Create a scoped `PROVISIONAL` skill immediately when explicitly requested, even when comparative performance evidence is not yet available.
- First check whether existing guidance already covers the problem. Fix the responsible layer—guidance, retrieval, tooling, implementation or environment—instead of defaulting to a longer prompt or another skill.
- A provisional skill may be used immediately for matching, reversible repository work after its trigger, prerequisites, expected postconditions and hard boundaries are stated.
- For high-impact or externally consequential procedures, keep provisional guidance non-authoritative: require explicit authorization, suitable isolation and stronger validation before action.

## Lightweight verification and status

- Verify a new or materially changed candidate with one representative end-to-end replay when available, plus deterministic checks for critical correctness and safety invariants.
- Use paired baseline comparisons and further independent cases when they are practical and decision-relevant; they are not prerequisites for creating, using or initially validating ordinary low-risk guidance.
- Mark guidance `VERIFIED` only for the exact scope supported by the replay, regression checks and evidence. Otherwise leave it `PROVISIONAL` and state what remains untested.
- On a failed replay or changed assumption, mark the affected guidance `REVIEW_REQUIRED`, preserve the counterexample, diagnose the responsible layer and make the smallest tested correction. Do not erase negative evidence.

## Minimum content

State only what another agent needs to apply the procedure safely:

- Purpose, scope, trigger and when not to use it.
- Preconditions, authorization and hard boundaries.
- Short ordered steps and observable success checks.
- Known failure modes, safe recovery and rollback.
- Evidence, limitations and last-validated context.

Prefer a clear checklist over a framework, scoring system or template unless repeated real use proves the extra structure necessary.

## Non-negotiable boundaries

- Current repository state, explicit user authorization, official documentation and scientific admission rules outrank this skill.
- Never store credentials, tokens, private data or secrets in guidance, fixtures or reports.
- Written instructions cannot enforce permissions, isolate execution, approve high-impact actions or prevent replay by themselves. Do not claim that they do.
- Do not weaken research preregistration, timeboxes, source acceptance, exact-SHA provenance, holdout protection, data integrity or validation gates.
- Documentation, automation, commits and passing policy tests are not empirical research.

## Load references only when relevant

- [Context and handoffs](references/context-management.md): long tasks, context pressure and resuming work.
- [Skill evaluation](references/skill-evaluation.md): testing whether guidance improves actual task outcomes.
- [Safe operations](references/agent-operations.md): repository writes, untrusted inputs, retries and side effects.
- [Repository execution](references/repository-execution.md): GitHub dispatch, runner and commit procedures.
- [Research factory performance evaluation](../research-factory-performance-evaluation/SKILL.md): periodic review of research output, quality, operating efficiency and bottlenecks.

This meta-skill remains **PROVISIONAL**. Passing document tests is not proof that an operational procedure is independently reliable.
