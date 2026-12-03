# Evaluating reusable guidance

Use this note when creating or materially changing a reusable skill or repository procedure. Keep evaluation proportionate to the risk and the likely value of the change.

## Start with a real problem

State the recurring task or failure, who/what it affects, when the guidance should and should not apply, and the observable result that would count as success. Prefer real, de-identified examples and concrete failure cases. Do not invent a skill or benchmark because the topic seems interesting.

## Compare fairly

Where feasible, compare:
- **Baseline:** the same agent/task without the proposed guidance, or with the previous version.
- **Candidate:** the same task and conditions with the new guidance.

Use the same representative cases, model/runtime, tools, permissions and resource limits. Keep runs separate so one version cannot leak instructions or discoveries into the other. Repeat stochastic cases when practical; report the number of trials and important uncertainty rather than relying on one lucky result.

Include normal cases, boundary cases, previous failures, recovery cases and examples where the guidance should not activate. Check both whether the agent finds the guidance when needed and whether it avoids loading it for unrelated tasks.

## Protect hard boundaries

Check task correctness and completion, but separately check authorization, privacy, security, data integrity and any domain-specific invariants. A safety or scientific-gate failure blocks promotion; a high average score cannot offset it.

Keep final confirmation cases separate from the examples used to write and tune the guidance. Do not expose protected research holdouts to the authoring or tuning agent. Use human review for semantic results and calibrate any automated grader against reviewed examples.

## Measure only what matters

Record per-case outcomes, material regressions and recovery behavior. Compare context loaded, retries/tool calls and elapsed time or cost when those measures are available and useful. Count failed attempts in the cost of a successful task. Leave unavailable measures unknown; do not build a scoring system or claim an efficiency gain without a fair baseline.

## Keep, revise or remove

Keep guidance only when it provides a distinct, repeatable benefit without unacceptable regression. If the baseline works equally well and the guidance adds retrieval or maintenance overhead, shorten, merge or remove it. If evidence is limited or noisy, keep the guidance provisional and state what remains untested.

When an evaluation fails, first identify whether the cause was the guidance, agent, tool/runtime, fixture/grader or external environment. Fix the responsible layer, preserve the counterexample as a regression case and rerun the relevant checks. Update guidance only for a demonstrated lesson.

For higher-impact changes, use an isolated test environment, check untrusted-input and side-effect cases, and define a rollback condition before rollout. Written instructions alone cannot enforce permissions or prevent external side effects.

## A lightweight written evaluation note

For a material change, record in the session report:

- Problem and intended trigger/non-trigger.
- Baseline and candidate versions; task cases and environment.
- Verified results, important regressions and safety checks.
- Context/retries/tool/time costs when measured.
- Trial count, limitations and unresolved questions.
- Keep/revise/remove decision and evidence links.

A separate schema, dashboard or evaluation framework is unnecessary unless repeated work demonstrates that the written record is no longer sufficient.

## Method references

- OpenAI, [Testing Agent Skills Systematically with Evals](https://developers.openai.com/blog/eval-skills): measurable outcomes, traces, regression checks and efficiency comparisons.
- OpenAI, [Evaluation best practices](https://developers.openai.com/api/docs/guides/evaluation-best-practices): task-specific cases, continuous evaluation and human calibration.
- Anthropic, [Agent Skills](https://platform.claude.com/docs/en/agents-and-tools/agent-skills/overview): concise skill metadata and progressive disclosure.
- OWASP, [AI Agent Security Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/AI_Agent_Security_Cheat_Sheet.html): untrusted inputs, permissions and side-effect risks.
