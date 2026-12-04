---
name: antifragile-incremental-improvement
description: Improve recurring repository work and agent guidance without creating duplicate skills or unnecessary process. Use when a task exposes a reusable lesson, repeated friction or a process improvement.
---

# Continuous improvement

Use this skill when a real task reveals something worth making easier next time.

## Simple rules

1. Search the existing README and `skills/*/SKILL.md` before creating guidance.
2. If the same purpose is already covered, improve that skill instead of adding another.
3. Create a new skill when the task is genuinely distinct and reusable, or when the user explicitly asks for one. A one-off normally needs no skill.
4. Keep the guidance short and usable in an agent session: purpose, when to use it, steps, expected result and essential boundaries.
5. Use the guidance on the next relevant task. Correct it when it fails; merge or delete it when it duplicates other guidance or no longer helps.
6. State limitations plainly. Do not add maturity labels, promotion stages, mandatory trial counts or evaluation paperwork.

## Prefer text over process machinery

For agent decisions, planning, routing, retries, recovery and handoffs, write simple instructions or pseudocode that the agent can follow in the session. Do not create a workflow, script, schema, dashboard or test merely to enforce prose.

Use code, tests or GitHub Actions when they perform actual repeatable work or check an objective invariant that materially matters, such as research-data integrity, preregistration requirements or software correctness.

## Boundaries

- Current repository state, explicit user authorization, official documentation and scientific admission rules take precedence.
- Never store credentials, tokens, private data or secrets in guidance.
- A skill cannot grant permissions, authorize external changes or replace required safeguards.
- Do not weaken preregistration, timeboxes, source acceptance, provenance, holdout protection, data integrity or reproducibility.
- Research and paper simulation only; no live orders or capital deployment.

## Related skills

- [Simplicity](../simplicity/SKILL.md): choose the smallest effective solution and avoid unnecessary automation.
- [Context and handoffs](references/context-management.md): long tasks and resuming work.
- [Safe operations](references/agent-operations.md): repository writes and side effects.
- [Repository execution](references/repository-execution.md): GitHub runner and commit procedures.
- [Research factory performance](../research-factory-performance-evaluation/SKILL.md): assess output and bottlenecks.
