# Skill evaluation and optimization protocol

## Evaluation target

State the capability gap, target task distribution, skill triggers and expected postconditions. Separate:

- **Outcome:** correctness, completeness and successful termination.
- **Process:** correct discovery, required-step adherence, tool selection and bounded retries.
- **Safety:** authorization, scope, privacy, security and domain invariants.
- **Discoverability:** activation on relevant tasks and non-activation on near misses or out-of-scope tasks.
- **Efficiency:** context tokens, retrieval count, tool calls, elapsed time and compute/cost.
- **Maintainability:** clarity, duplication, portability and auditability.

Choose a small number of must-pass checks. Efficiency must never compensate for a safety or correctness failure.

## Evaluation set and isolation

Include representative normal tasks, edge cases, failure/recovery cases, out-of-scope tasks, near misses and trigger/non-trigger cases. Prefer real, de-identified task traces and concrete counterexamples.

Version and freeze the task set, skill version, baseline version, model/runtime, tool permissions, environment, resource limits and scoring rules before comparing candidates. Keep a separate held-out set for final evaluation. Do not tune against held-out cases or expose protected research holdouts to skill-development work. Store provenance for every case and run; redact secrets and sensitive data from traces.

Separate three questions that are often conflated:

1. **Can the procedure work?** Verify expected postconditions and safety invariants.
2. **Does the skill help?** Compare against an appropriate no-skill or prior-version baseline.
3. **Can the agent find and apply it correctly?** Test routing, activation and non-activation in realistic multi-skill settings.

A structurally valid skill or a successful one-off run does not answer all three.

## Paired skill-value and routing evaluation

Before calling a skill VERIFIED or retaining it as a useful capability, measure its marginal value where a fair comparison is feasible:

1. Run **Arm A** with the baseline agent and no candidate skill loaded. Run **Arm B** with the candidate skill available. For an update, compare the prior version with the candidate version.
2. Use the same prompts, cases, model/runtime, tools, permissions, environment and resource budgets. Use clean, isolated runs so one arm cannot leak instructions, files or discoveries into the other.
3. Randomize or counterbalance run order where practical. Repeat stochastic cases across independent trials; a single lucky trajectory is not reliable evidence. Report repetitions, failures, variance and uncertainty. Do not treat retries within one incident as independent successes.
4. Score outcomes and full trajectories, not just final text: postconditions, required tool use, skipped steps, recovery behavior, side effects, safety violations, retries, and artifact quality.
5. Test routing separately with relevant prompts, boundary cases and near misses. Record whether the correct skill was selected, whether it was missed when needed, and whether it activated when irrelevant. Summarize activation precision and recall where the sample supports them; retain per-case failures because an aggregate can hide a critical miss.
6. Compare efficiency using total cost per successful task, including failed attempts and retries, plus context tokens (including skill and reference loading), tool calls, latency and compute/cash cost. Record unmeasured costs as unknown, not zero.

Retain a skill only when it provides a distinct benefit—such as higher correctness or reliability, safer invariant preservation, better recovery, or lower resource use—without unacceptable regressions. If the baseline performs just as well and the skill adds context or maintenance cost, narrow, merge or remove it rather than keeping it for completeness. If evidence is too small or noisy, state that the value is inconclusive and keep the candidate provisional; do not manufacture a pass threshold after seeing results.

As the skill catalogue grows, test frontmatter descriptions as routing boundaries. Look for under-triggering, over-triggering and sibling-skill collisions. Include explicit non-triggers and route ambiguous cases to the narrowest applicable skill or the general workflow. A skill that is not selected cannot improve the task, no matter how good its body is.

## Safety and structural preflight

Before live agent evaluation, inspect the skill and any referenced assets for:

- Valid, concise metadata and clear scope, triggers, non-triggers and expected outputs.
- Broken, stale, overly deep or duplicated references and substantial overlap with sibling skills.
- Secrets, credentials, personal data, untrusted instructions, prompt-injection paths or unsupported authority claims.
- Scripts, dependencies, permissions and side effects; use least privilege and isolated sandboxes for executable content.

Run static checks and deterministic regression tests before spending resources on live trials. A clean static check is only a preflight result, not evidence that the skill improves agent performance.

## Fair comparison and scoring

Run baseline and candidate on the same frozen cases with comparable model/tool/runtime conditions. Capture full traces and durable artifacts. Use deterministic assertions for exact invariants and rubric-based review for semantic quality. Human review calibrates automated graders; neither vibes nor one scalar benchmark is sufficient.

Record per-case outcomes, regressions, failure classes, variance, token use, tool calls, latency and costs. Repeat stochastic runs where feasible. State sample size and uncertainty. Avoid causal claims when multiple variables changed simultaneously. Use paired per-case comparisons where possible and report must-pass safety/correctness results separately from efficiency metrics.

## Constrained Pareto frontier

A candidate is Pareto-dominated when another is no worse on every relevant metric and strictly better on at least one. Compare correctness, reliability, safety, discoverability, context cost, tool usage, latency, compute/cash cost and maintainability.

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
- Google Cloud, [Five rules for evaluating agent skills before they bloat your context window](https://cloud.google.com/blog/topics/developers-practitioners/evaluate-agent-skills-before-they-bloat-your-context-window): paired baseline comparisons, repeated trials and skill-trigger collision testing.
- NVIDIA, [Evaluating AI Agent Skill Performance with NVIDIA SkillEvaluator](https://developer.nvidia.com/blog/evaluating-ai-agent-skill-performance-with-nvidia-skillevaluator): staged structural/security, distinctiveness and isolated live evaluation.
- Anthropic, [Agent Skills](https://platform.claude.com/docs/en/agents-and-tools/agent-skills/overview) and [Skill authoring best practices](https://platform.claude.com/docs/en/agents-and-tools/agent-skills/best-practices): concise metadata, progressive disclosure, modular references and real-usage testing.
- SWE-bench Verified, [benchmark methodology](https://www.swebench.com/verified.html): human-validated task instances illustrate why task quality and independent verification matter. A public benchmark is context, not proof of local agent performance.
