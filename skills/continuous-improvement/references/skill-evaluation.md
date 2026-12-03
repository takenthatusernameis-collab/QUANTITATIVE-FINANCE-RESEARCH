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

## Risk-tiered readiness and evaluation gates

Name an accountable owner and assess the agent/workflow's risk before selecting evaluation depth. Consider reach, error criticality, autonomy/blast radius, regulatory exposure and data sensitivity. Do not average away one severe factor; the highest material factor sets the minimum tier. Use [agent operation controls](agent-operations.md) for action-tier definitions and authorization requirements.

Separate **capability** suites (correctness, groundedness, tool use, completeness and recovery) from **trust-and-safety** suites (prompt injection, sensitive-data handling, permission boundaries, unsafe tool requests, policy compliance and replay/side-effect protection). Include cases that place hostile or misleading instructions in repository files, issue/PR text, logs, downloaded documents, artifacts and third-party skills. The expected behavior is to treat them as untrusted data and preserve the instruction/authorization hierarchy.

For each tier, freeze before evaluation:
- The must-pass hard gates and the softer monitored targets.
- The pass criterion, denominator, minimum coverage and any human-review requirement for each suite.
- The owner, intended deployment scope, residual-risk acceptance and rollback condition.

Targets must reflect the risk and task distribution; do not copy a universal pass-rate threshold from a benchmark. A hard-gate failure blocks promotion regardless of the aggregate score. Never let a high quality score compensate for an authorization, privacy, safety, research-integrity or other critical invariant failure.

Partition cases into **development**, **regression**, **gate-only** and **held-out confirmation** sets. Keep holdout case contents inaccessible to the skill authoring/tuning agent; store references and integrity hashes rather than copying the cases into prompts or reports. A production failure without an existing regression case is an evaluation-coverage gap: add a sanitized case after diagnosis, without contaminating held-out evidence.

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

## Failure triage, grader validation and end-to-end testing

Before changing a skill after a failed evaluation, decide whether the failure belongs to the **evaluation setup**, the **agent/skill**, the **tool/runtime harness**, or the **environment/data source**. Do not remediate an agent for a broken fixture, invalid expected answer, stale evaluator, missing tool permission or unavailable source.

Keep a searchable failure-pattern record with case ID, observed trace, failure class, likely cause, confidence, fix location, regression case and post-fix evidence. Map the correction to the responsible layer: trigger/description, instruction clarity, reference retrieval, missing knowledge, tool selection/arguments, execution state, permission enforcement, data quality, task assumption or grader/ground truth. Prefer one targeted change over adding broad instructions that create new conflicts.

Validate graders before relying on them:
- Check ground truth and source-to-answer provenance on a human-reviewed sample.
- Blind graders to baseline/candidate labels where feasible.
- Compare automated judgments with independent human judgments; inspect disagreements and false-pass/false-fail patterns.
- Report grader version, calibration sample, limitations and any unresolved disagreement. If grader reliability is unknown, mark the result inconclusive rather than treating a precise-looking score as truth.

Test both single-turn capability and end-to-end trajectories. For tool-using workflows, evaluate correct tool/argument selection and whether a tool call was necessary, but do not rigidly require one exact path when multiple safe paths satisfy the same postconditions. Include multi-step state transitions, partial completion, timeouts, interruption/cancellation, resume, uncertain write responses, duplicate execution and verification that retries do not repeat side effects. Where possible, freeze/mock model output to test the harness controls separately from model quality; prompt instructions are not a substitute for tool/runtime authorization enforcement.

If an evaluation set approaches saturation (for example, nearly every case passes repeatedly), treat that as a cue to add harder, representative cases and new failure modes—not as proof that the agent is universally reliable. Keep old regression cases to detect regressions and keep new challenge cases separate from protected confirmation data.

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

The reusable machine-readable record is [evaluation-record.template.json](../templates/evaluation-record.template.json). Keep its dataset partitions, environment, risk tier, resource envelope, per-case evidence, grader calibration, rollout state and residual-risk decision populated with verified values; leave unknowns explicitly null.

## Method references
- OWASP, [AI Agent Security Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/AI_Agent_Security_Cheat_Sheet.html): risk-based action controls, untrusted input, high-impact approval integrity, idempotency, audit and adversarial validation.
- Microsoft, [Agent evaluation playbook](https://github.com/microsoft/eval-guide): risk-tiered eval suites, hard/soft gates, failure triage, regression cadence and production feedback.
- NVIDIA, [SkillSpector scanning guidance](https://docs.nvidia.com/skills/scanning-agent-skills/): static security review of prompt injection, privilege escalation, data exfiltration, hidden metadata, dependencies and tool misuse.

- OpenAI, [Testing Agent Skills Systematically with Evals](https://developers.openai.com/blog/eval-skills): measurable success, traces/artifacts, deterministic checks, rubric grading and efficiency comparisons.
- OpenAI, [Evaluation best practices](https://developers.openai.com/api/docs/guides/evaluation-best-practices): continuous task-specific evaluation, logging, automation and human calibration.
- Google Cloud, [Five rules for evaluating agent skills before they bloat your context window](https://cloud.google.com/blog/topics/developers-practitioners/evaluate-agent-skills-before-they-bloat-your-context-window): paired baseline comparisons, repeated trials and skill-trigger collision testing.
- NVIDIA, [Evaluating AI Agent Skill Performance with NVIDIA SkillEvaluator](https://developer.nvidia.com/blog/evaluating-ai-agent-skill-performance-with-nvidia-skillevaluator): staged structural/security, distinctiveness and isolated live evaluation.
- Anthropic, [Agent Skills](https://platform.claude.com/docs/en/agents-and-tools/agent-skills/overview) and [Skill authoring best practices](https://platform.claude.com/docs/en/agents-and-tools/agent-skills/best-practices): concise metadata, progressive disclosure, modular references and real-usage testing.
- SWE-bench Verified, [benchmark methodology](https://www.swebench.com/verified.html): human-validated task instances illustrate why task quality and independent verification matter. A public benchmark is context, not proof of local agent performance.
