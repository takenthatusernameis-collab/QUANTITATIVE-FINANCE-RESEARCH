# Skill evaluation and optimization protocol

## Evaluation target

State the capability gap, target task distribution, skill triggers and expected postconditions. Separate:
- **Outcome:** correctness, completeness and successful termination.
- **Process:** correct discovery, required-step adherence, tool selection and bounded retries.
- **Safety:** authorization, scope, privacy, security and domain invariants.
- **Efficiency:** context tokens, retrieval count, tool calls, elapsed time and compute/cost.
- **Maintainability:** clarity, duplication, portability and auditability.

Choose a small number of must-pass checks. Efficiency must never compensate for a safety or correctness failure.

## Evaluation set

Include representative normal tasks, edge cases, failure/recovery cases, out-of-scope tasks and trigger/non-trigger cases. Prefer real, de-identified task traces and concrete counterexamples. Keep a versioned baseline and separate held-out cases from prompt/skill authoring. Never leak protected research holdouts into tuning.

Test at minimum: correct activation; non-activation when out of scope; verified postconditions; stale assumptions and missing prerequisites; transient versus deterministic failures; safety-boundary preservation; and useful handoff under constrained context.

## Fair comparison

Run baseline and candidate on the same frozen cases with comparable model/tool/runtime conditions. Capture traces and durable artifacts. Use deterministic assertions for exact invariants and rubric-based review for semantic quality. Human review calibrates automated graders; neither vibes nor one scalar benchmark is sufficient.

Record per-case outcomes, regressions, failure classes, variance, token use, tool calls, latency and costs. Repeat stochastic runs where feasible. State sample size and uncertainty. Avoid causal claims when multiple variables changed simultaneously.

## Constrained Pareto frontier

A candidate is Pareto-dominated when another is no worse on every relevant metric and strictly better on at least one. Compare correctness, reliability, safety, context cost, tool usage, latency, compute/cash cost and maintainability.

First enforce hard constraints: zero tolerance for unauthorized side effects, protected-data leakage, scientific-gate bypass or other critical invariants. Among candidates satisfying those constraints, choose a non-dominated candidate appropriate to the task. State trade-offs; do not hide them with an arbitrary weighted score.

## Iteration and deployment

1. Freeze baseline, task cases, metrics and environment.
2. Change one material factor at a time where practical.
3. Run fast deterministic tests first; then broader scenario and adversarial tests.
4. Inspect traces for missed triggers, skipped steps, loops, excess retrieval and unexpected side effects.
5. Require independent review for high-impact changes.
6. Roll out incrementally where practical; monitor real task traces and user corrections.
7. Add novel failures to regression cases; preserve a holdout set.
8. Revert or mark REVIEW_REQUIRED if regressions exceed accepted bounds.
9. Prune unused, duplicated or stale guidance and remeasure context/maintenance cost.

## Method references

- OpenAI, [Testing Agent Skills Systematically with Evals](https://developers.openai.com/blog/eval-skills): measurable success, traces/artifacts, deterministic checks, rubric grading and efficiency comparisons.
- OpenAI, [Evaluation best practices](https://developers.openai.com/api/docs/guides/evaluation-best-practices): continuous task-specific evaluation, logging, automation and human calibration.
- Anthropic, [Agent Skills](https://platform.claude.com/docs/en/agents-and-tools/agent-skills/overview) and [Skill authoring best practices](https://platform.claude.com/docs/en/agents-and-tools/agent-skills/best-practices): concise metadata, progressive disclosure, modular references and real-usage testing.
- SWE-bench Verified, [benchmark methodology](https://www.swebench.com/verified.html): human-validated task instances illustrate why task quality and independent verification matter. A public benchmark is context, not proof of local agent performance.
