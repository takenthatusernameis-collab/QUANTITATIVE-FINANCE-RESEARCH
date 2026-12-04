# Session report — antifragile factory operating loop and MEXC research handoff

**Recorded (UTC):** 2026-12-04T02:54:30Z  
**Starting main:** `a1a7e1ba8463e79fcb544c969f031e3da1e2cc64`  
**Implementation commit:** `30180c2826fbcd04171c5ec096b3758017dd6704`  
**Admission-guard run:** [#510](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/47255053881)

## Objective and operating policy

Updated the canonical README wake-up contract to make safe removal of persistent research bottlenecks the default improvement target. The operating model has three feedback loops:

1. **Research loop:** produce and inspect the smallest valid empirical result for one falsifiable question.
2. **Bottleneck loop:** detect recurring friction across independent incidents, diagnose the cause, pilot one reversible repair, then repeat the failed case and test adjacent regressions.
3. **Factory-learning loop:** compare research throughput, data acceptance, validation quality and recurrence; retain, simplify or revert operating changes based on measured effect.

Deployment is staged: establish baseline → pilot on one bounded task → verify postconditions and regression surface → reuse only where the observed benefit transfers. Agent judgement remains text/pseudocode; skills are for distinct reusable capabilities; code/tests protect objective invariants; workflows perform repeatable data/computation work. Process activity is not a research result.

This is an adaptation of public harness/agent practices for this repository's research-only purpose, not autonomous production deployment.

## Objective project assessment

At the audited starting head, the repository contained:

- 21 hypothesis registry entries, none about crypto or MEXC perpetuals.
- 33 non-test research Python modules; a substantial portion support source preflight and data reconstruction rather than strategy-model tests.
- 19 GitHub workflows, many specific to source acquisition/preflight.
- 16 generated result manifests.
- An empty active queue, with the most recent source investigation closed after two unsuccessful requests.

The key weakness is therefore not lack of activity or tooling. The repository has accumulated substantial source-access and process infrastructure, while the current research pipeline has not yet produced a crypto-perpetual strategy/data path. Repeated official-statistics source screens show that source accessibility, complete point-in-time history and vintage integrity can consume the research budget before a model is tested. Historical session effort was not instrumented sufficiently to quantify a research-versus-operations time ratio; no ratio is claimed.

The next improvement chosen is a bounded change of empirical domain, not another skill, dashboard or general-purpose workflow.

## Changes committed

- `README.md`: added the antifragile software-factory loop, staged deployment policy, evidence criteria and explicit current MEXC handoff state.
- `tasks/ACTIVE-QUEUE.md`: replaced the stale empty-queue handoff with one unstarted next-session assignment.
- `research/HYPOTHESIS-REGISTRY.md`: registered the candidate as IDEA — NOT ADMITTED, without representing it as admitted research.
- `tasks/MEXC-PERP-FUNDING-CROWDING-RESEARCH.md`: added the research question, public endpoint plan, broad universe requirements, source acceptance, survivorship, data timing and friction gates, and a two-cycle source-feasibility timebox.

No new skill, deterministic agent-selection engine, workflow, dashboard, strategy code or model was added.

## MEXC candidate and explicit unknowns

The candidate asks whether an unusually positive, contract-specific **settled funding-rate shock** predicts weaker next-funding-interval relative returns beyond price momentum and volatility. The exploratory portfolio construction is dollar-neutral, comparing lower and higher funding-shock tails within comparable settlement groups. The next agent must challenge the economic direction, funding publication timing and settlement semantics before fixing a preregistration.

Official MEXC documentation describes public contract metadata, OHLCV, funding-history, ticker, depth and recent-trade routes. This session did **not** make live requests to those endpoints from the repository runner. Consequently:

- Actual runner acceptance and full-universe coverage remain unverified.
- The current contract catalogue does not establish historical listing/delisting membership; survivorship risk remains unresolved.
- Current ticker/depth/recent-trade snapshots do not establish historical spread or market impact.
- API fees and historical fee applicability still need verification.
- No MEXC model, backtest, holdout result or trading performance is claimed.

The next session must first obtain and hash the complete contract catalogue, test price/funding-history routes and pagination, align information availability without look-ahead, assess point-in-time membership and costs, and then either preregister before examining performance or close as INCONCLUSIVE/INFEASIBLE.

## Verification and protected boundaries

- Main updated to `30180c2826fbcd04171c5ec096b3758017dd6704`.
- Admission guard run [#47255053881](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/47255053881) passed on the exact commit: `RESEARCH_ADMISSION_GUARD=PASS`; 503 tests passed.
- Re-fetched README, active queue, registry and MEXC task from the commit; verified the three loops, default bottleneck objective, staged deployment, not-admitted candidate, source/survivorship/cost gates and research-only boundaries.
- PR #15 remains open, draft and unmerged.
- No scheduled ChatGPT/app automation, external integration, permissions, secrets, credentials or MEXC account settings were changed.
- No private MEXC API call, live order, capital deployment, performance backtest or holdout inspection was performed.

**Next agent-session objective:** begin the bounded source-feasibility and candidate research in `tasks/MEXC-PERP-FUNDING-CROWDING-RESEARCH.md`; start its LOW two-cycle/two-day clock by recording exact UTC start/deadline. Do not treat this handoff as admission or permission to backtest.
