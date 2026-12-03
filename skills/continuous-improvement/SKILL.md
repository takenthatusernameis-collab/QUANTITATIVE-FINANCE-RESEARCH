---
name: antifragile-incremental-improvement
description: Develop, evaluate, secure, maintain and safely reuse repository-local agent skills through evidence-driven iterative improvement. Use for recurring workflows, agent failures, tool side effects, safe recovery, skill authoring, context-window pressure, handoffs or process optimization.
---

# Antifragile Incremental Improvement

**Status:** PROVISIONAL  
**Created:** 2026-12-03  
**Scope:** Repository-local research, engineering, validation and operations procedures only  
**Validation note:** The structural policy tests validate this skill's contract. They do not, by themselves, establish that any particular operational procedure has been independently repeated successfully.

## Purpose

Convert repeatedly successful repository work into compact, auditable skills so the research factory becomes more reliable and easier to recover—not merely larger or more automated. Learn from both success and failure, while preserving scientific, security, authorization and reproducibility constraints.

This file defines the acquisition and maintenance method. It does not claim that a domain-specific workflow has already earned VERIFIED status.

## Promotion threshold and lifecycle

A successful execution means the intended operation completed **and** its stated postconditions were independently checked. A green process exit without checking the actual outcome is not sufficient.

| State | Entry condition | Required treatment |
|---|---|---|
| OBSERVED | One successful execution or one useful failure diagnosis | Keep the lesson in its timestamped session report. Do not create a reusable operational skill yet. |
| PROVISIONAL | At least **two independent successful executions** on separate tasks or independently triggered runs, with distinct traceable evidence | Create or update one candidate skill. State its scope, prerequisites, evidence and unresolved assumptions. |
| VERIFIED | The two independent successes are documented; deterministic regression coverage protects the important postconditions and invariants; validation passes for the declared scope | Reuse after checking current preconditions. Continue validating on each use. |
| REVIEW_REQUIRED | A replay fails, a key assumption changes, a dependency/API/workflow drifts, or a counterexample invalidates part of the procedure | Stop blind reuse. Record the counterexample, diagnose, patch minimally and revalidate before restoring VERIFIED. |
| DEPRECATED | Replaced, unsafe, obsolete or no longer useful | Retain a brief reason and replacement pointer where helpful. Do not silently leave obsolete instructions looking current. |

**Independence rule:** two retries, reruns or variants within one incident do not count as two independent successes. Prefer separate tasks, dates or independently triggered runs with materially distinct inputs or conditions. Cite commit SHAs, run IDs, test results and durable output paths where available.

**No premature promotion:** a single-use workaround, transient outage response, unverified hypothesis, one-off command or merely plausible technique is not a reusable skill. Preserve it as a lesson, not as institutional procedure. A PROVISIONAL candidate is guidance to validate carefully, never authority to bypass a gate.

## Required structure for every operational skill

When a procedure meets the promotion threshold, its `SKILL.md` must state:

1. **Purpose and scope:** the recurring problem it solves, intended environment and explicit non-goals.
2. **Triggers and non-triggers:** when to use it and when not to use it.
3. **Prerequisites and inputs:** permissions, repository state, dependencies, expected configuration and required evidence. Never include secret values.
4. **Procedure:** minimal ordered steps, decision points, checkpoints and idempotency expectations.
5. **Success criteria:** observable postconditions, not just commands or workflow exit codes.
6. **Validation:** deterministic tests, regression fixtures, exact commit/run provenance and any independent confirmation required.
7. **Failure modes:** known symptoms, diagnostic distinctions, bounded retries and conditions that must stop execution.
8. **Recovery and rollback:** safe recovery path, how to preserve evidence, and how to revert only the skill's own changes without overwriting concurrent work.
9. **Evidence and maintenance:** references to independent successful executions, last-validated context and a concise change log.

Keep skills small and self-contained. Link to authoritative repository files rather than copying long specifications. Update an existing matching skill when the knowledge is the same; create a new file only for a genuinely distinct, reusable capability.

## Antifragile improvement loop

Use the following loop for recurring work and whenever a workflow fails:

1. **Reconcile:** inspect the current branch/head, working state, related runs, open work, and the current source/API documentation. Check for concurrent owners and already-verified outputs.
2. **Preflight:** verify the skill's trigger and prerequisites. Identify assumptions that may have drifted. A matching skill is not permission to skip this step.
3. **Execute narrowly:** preserve the known-good baseline and make the smallest change that can test the diagnosis. Prefer idempotent operations, exact-SHA provenance and bounded retries with a changed condition.
4. **Observe honestly:** compare actual postconditions with expected postconditions. Separate success, transient failure, deterministic failure, incomplete execution and source/data rejection. Preserve useful negative evidence.
5. **Repair from cause:** when a step fails, stop repeating it unchanged. Find the failure class and root cause; change one material factor at a time where practical. Do not weaken scientific or security gates to make the workflow green.
6. **Regression-test:** add a deterministic test or fixture for the discovered failure and the previously working behavior. Run the relevant existing tests as well as the new test.
7. **Verify scope:** validate the exact commit and target run where external execution is involved. Review the diff, outputs and side effects; confirm unrelated work and protected state were not changed.
8. **Learn selectively:** update a skill only when new evidence materially changes its procedure, boundary, expected result or recovery. Add the new evidence and counterexample. Do not rewrite the skill after every routine success.
9. **Recover safely:** if the proposed change regresses behavior, stop promotion and revert only the change made by this work, using current-head checks. Preserve other agents' changes and all diagnostic evidence.

## Incremental maintenance rules

- Prefer one small, reversible improvement over a broad rewrite. Keep the patch proportional to the demonstrated failure.
- Preserve the prior known-good path until the replacement passes the relevant tests and postcondition checks.
- Change a skill's status immediately when a replay falsifies it; do not keep applying a broken instruction while investigating.
- Distinguish confirmed root causes from hypotheses. Label unresolved diagnosis as PROVISIONAL or UNKNOWN.
- Keep unsuccessful attempts and boundary conditions searchable. Do not turn a single successful workaround into a universal fix.
- If claiming that a skill reduced time, errors or manual steps, record the measured baseline, denominator and comparable post-change result. Otherwise describe the benefit as expected, not proven.
- Recheck skills when their dependencies, endpoints, permissions, workflow contracts or repository architecture change. Retire obsolete steps rather than accumulating contradictory instructions.
- Reuse is conditional: current repository state, current official documentation, tests, explicit user authorization and this repository's operating contract outrank any skill.

## Hard boundaries

- This skill is limited to repository-local changes. It does not authorize changing ChatGPT app-level scheduled automations, prompts, schedules, credentials, permissions or connected services.
- Never store credentials, tokens, cookies, private user data or secrets in a skill, test fixture, report or example.
- Skills cannot authorize external access, merges, paid data, live trading, capital deployment, holdout inspection or any action requiring separate authorization.
- Do not weaken preregistration, difficulty-adjusted timeboxes, source acceptance, exact-SHA provenance, test gates, independent validation, data integrity or holdout protection.
- Do not count documentation, automation, commits or passing unit tests as new empirical research. The research KPI and hypothesis admission rules remain unchanged.

## Current maturity

This meta-skill is PROVISIONAL. The repository previously had no `SKILL.md` files, and this policy change does not invent a history of repeated successes. No operational procedure should be marked VERIFIED until its own independent execution evidence and regression checks satisfy the threshold above.

## Change log

- 2026-12-03: Initial evidence-gated acquisition and maintenance contract. Added structural regression coverage and made the admission guard run when repository-local skills change.

## Agent-operation controls and evaluation records

Load [agent operation controls](references/agent-operations.md) when a task involves writes, concurrent ownership, executable skills, tool side effects, long-running execution or external impact. Apply action-risk and agent-risk assessment, trust-boundary checks, single-writer/CAS discipline, idempotent recovery, bounded budgets, structured traces and proportionate rollout. These are policy requirements, not technical enforcement: fail closed when a required approval or permission boundary cannot actually be enforced.

Use the machine-readable [skill evaluation record template](templates/evaluation-record.template.json) for a material paired evaluation. Preserve the baseline/candidate versions, dataset partition hashes, risk assessment, environment, trial protocol, per-case results, hard gates, routing metrics, costs, trace references and final decision. Do not populate unknown values with assumptions or expose held-out cases to the authoring/tuning agent.

## Change log

- 2026-12-04: Added risk-tiered operating controls, replay-safe recovery and structured evaluation records; moved detailed repository execution mechanics to an on-demand reference.

## Context-budget management and progressive disclosure

Treat context as a constrained working set, not an archive. Use a layered loading strategy:

1. **Always-loaded contract:** keep only mission, non-negotiable boundaries, active task pointer and compact operating rules in the wake-up prompt.
2. **Skill discovery:** use concise skill metadata (name, trigger and scope) to select relevant skills; do not load every skill body at every wake-up.
3. **Task-specific instructions:** load the relevant `SKILL.md` only after a trigger match and prerequisite check.
4. **On-demand references:** move detailed protocols, long examples, provider specifics and troubleshooting trees into linked reference files. Load only the section required for the current decision.
5. **Evidence on demand:** keep raw logs, datasets and detailed reports in durable artifacts; store stable links, IDs, hashes and concise conclusions in the checkpoint.

Use progressive disclosure before context pressure becomes critical. Checkpoint after material milestones and whenever the remaining context threatens reliable execution, evidence tracking or constraint retention. Do not rely on a guessed fixed token percentage; use observed context indicators and task complexity. The checkpoint must preserve enough detail for a fresh agent to resume without reconstructing the conversation.

A checkpoint should be concise and structured: objective, success criteria, active task ID/timebox, branch and exact HEAD SHA, current PR/runner state and owner, completed work and verified postconditions with evidence, failed attempts/counterexamples, decisions/rationale, unknowns, protected constraints/authorization/stop conditions, and one safest next action with expected postcondition.

On handoff, validate every critical pointer against current repository state. Never treat stale checkpoints, copied summaries or memory as stronger than the current mainline, explicit user instruction or primary evidence. Full context-management protocol: [`references/context-management.md`](references/context-management.md).

## Evidence-driven skill-development meta-loop

Use an evaluation-first, real-task feedback loop—not intuition, verbosity or the number of edits—as the optimization signal:

1. **Find a demonstrated capability gap.** Use real task traces, user corrections, failed runs, repeated manual explanations and regressions. State the task distribution and failure mode; do not invent a skill because a topic sounds useful.
2. **Define success before editing.** Create a small representative evaluation set with outcome, process, safety and efficiency checks. Include normal cases, boundary cases, negative cases and adversarial/ambiguous inputs where relevant. Freeze the baseline and record its version.
3. **Diagnose before adding instructions.** Determine whether the gap is missing knowledge, poor retrieval/triggering, ambiguous instructions, missing tools, bad state management, nondeterminism, a faulty implementation or an invalid task assumption. Fix the correct layer; a longer prompt is not the default solution.
4. **Make the smallest testable change.** Prefer precise trigger descriptions, concise decision rules, deterministic scripts/tests and linked references over broad prose. Preserve the baseline and isolate the changed factor.
5. **Evaluate against the same cases.** Compare baseline and candidate on task success, required-step adherence, safety/invariant violations, regressions, retries, tool calls, latency and token/cost use. Combine deterministic checks with rubric-based human review for semantic quality. Do not rely on a single aggregate score.
6. **Red-team and test transfer.** Check correct activation and non-activation, unfamiliar in-scope inputs, unsafe/out-of-scope requests and overfitting. Keep holdout cases separate from authoring and tuning.
7. **Promote only supported gains.** Retain the two-independent-successes threshold, traceable evidence and regression coverage. Before marking a skill VERIFIED or retaining it as useful, compare it against a fair no-skill or prior-version baseline where feasible; verify relevant-task activation, non-activation on near misses and distinct task-level benefit. Mark candidates PROVISIONAL until the stated scope and marginal value are justified; mark VERIFIED only for the scope actually tested. A passing text/structure test or two successful runs alone is not proof of incremental value.
8. **Observe real deployment.** Record whether agents discover and follow the skill, where they deviate, unnecessary context loaded, repeated file reads, omitted steps and new failure modes. Add representative failures to regression tests without contaminating holdouts.
9. **Iterate and prune.** Change one material factor at a time where practical. Keep a change only when it improves a constrained objective without unacceptable regression. Remove duplicated, unused, stale or net-negative instructions; version and retain a short change rationale.
10. **Revalidate after drift.** Re-run relevant evaluations when model, tool, repository, API, permission or workflow assumptions change. Move the skill to REVIEW_REQUIRED on a material counterexample.

### Efficiency frontier, not speed at any cost

Treat skill development as a constrained multi-objective optimization problem. Compare candidate versions on a Pareto frontier across task success/correctness, reliability/repeatability, safety/invariant preservation, context tokens/retrieval overhead, tool calls, latency/compute cost and maintainability/auditability.

A candidate is dominated if another is at least as good on all relevant dimensions and strictly better on one. Prefer non-dominated candidates that meet all hard quality and safety thresholds. Do not trade away correctness, research integrity, privacy or authorization for lower latency, fewer tokens or a higher benchmark score. Report trade-offs rather than hiding them in an arbitrary weighted average. Use comparable baselines and uncertainty where sample sizes permit; do not claim statistical improvement from tiny samples.

Use established practices where they fit: evaluation-driven development, representative and held-out cases, deterministic regression tests, trace inspection, staged rollout, independent review, reproducible experiments, change isolation and post-deployment monitoring. Adapt them to the repository; do not cargo-cult a benchmark or assume a leaderboard proves local reliability. Detailed evaluation protocol: [`references/skill-evaluation.md`](references/skill-evaluation.md).

## Progressive disclosure maintenance rules

- Keep this `SKILL.md` as the concise router and core policy. Put long or conditional procedures in `references/` and link them directly from the relevant section.
- Keep each reference focused; avoid nested link chains and duplicated copies of the same rule.
- Keep frontmatter descriptions accurate and discriminative so the right skill is discoverable without loading every skill body.
- Review context cost as part of skill quality: remove repeated instructions, stale examples and irrelevant detail while preserving critical safeguards.
- Do not truncate a skill or checkpoint merely to fit a context window. Split it, link it and preserve decision-critical information.
