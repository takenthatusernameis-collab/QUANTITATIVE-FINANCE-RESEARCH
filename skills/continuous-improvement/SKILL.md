---
name: antifragile-incremental-improvement
description: Improve recurring repository workflows and agent skills from verified successes and failures. Use for repeatable procedures, agent mistakes, context pressure, handoffs or process improvement.
---

# Continuous improvement

**Status:** PROVISIONAL  
**Scope:** Written guidance and repository-local improvements. This skill does not grant permission to change external systems or app-level automations.

Keep the research wake-up contract in the README. Keep this file as the short guide to improving recurring work. Put conditional details in the references below and load them only when needed.

## When to create or change guidance

Create guidance only for a recurring problem or a demonstrated failure—not for a one-off command, speculative idea or cosmetic preference. First check whether existing guidance already covers it.

For a proposed improvement:

1. Identify the real problem from a task trace, failed run, repeated correction or reproducible counterexample.
2. Check whether the cause is missing guidance, unclear instructions, retrieval, tooling, implementation or environment. Fix the correct layer; a longer prompt is not the default.
3. Make the smallest useful change in the most relevant existing file. Avoid duplicating instructions or creating another skill when a paragraph or reference update is enough.
4. Verify the result against the actual task and check that important existing behavior and boundaries still hold.
5. Record the change, evidence, uncertainty and next action in the timestamped session report.

## When a procedure may become reusable

- Keep a one-off lesson in the session report.
- Create a reusable candidate only after at least **two independent successful executions** on separate tasks or independently triggered runs. Verify the intended postconditions; repeated retries in one incident do not count.
- Keep guidance **PROVISIONAL** until its important safety and correctness requirements have regression coverage and its value is supported by evidence.
- Where feasible, compare the procedure with a no-skill or previous-version baseline on the same representative cases. Retain it only when it provides a distinct benefit without unacceptable regressions. Otherwise simplify, merge or remove it.
- When a replay fails or an assumption changes, mark the affected guidance **REVIEW_REQUIRED**, record the counterexample and stop blind reuse.

## Minimum content for reusable guidance

State only what another agent needs to apply the procedure safely:

- Purpose, scope and when not to use it.
- Preconditions and required authorization.
- Short ordered steps and observable success checks.
- Known failure modes, safe recovery and rollback.
- Evidence, limitations and last-validated context.

Prefer a clear checklist over a framework, scoring system or template unless repeated real use proves the extra structure is necessary.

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

The meta-skill remains **PROVISIONAL**. Passing document tests is not proof that an operational procedure is independently reliable.
