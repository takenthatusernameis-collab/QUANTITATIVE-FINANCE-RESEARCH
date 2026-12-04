---
name: research-factory-performance-evaluation
description: Evaluate the quantitative research factory's actual research output, evidence quality, bottlenecks and operating efficiency over a defined period. Use for periodic factory reviews or assessment of a material process/skill change.
---

# Research factory performance evaluation

**Status:** PROVISIONAL  
**Scope:** Evidence-based review of the research factory or a research workstream over a defined period. This evaluates the research process, not whether one strategy is investable.

## Use this skill when

- Reviewing factory performance across days, weeks or a defined research cycle.
- Determining whether research output is improving or operational work is displacing it.
- Evaluating whether a new skill, workflow or process change improves the factory.

For a single hypothesis or strategy's predictive results, use its research evaluation procedure. For an isolated recurring workflow fix, use the continuous-improvement skill.

## Evaluation procedure

1. **Freeze the review scope.** State exact UTC start/end dates, the current main commit SHA, the comparison period (if available), and whether the latest period is incomplete. Do not compare a partial period with a full period without labeling the difference.
2. **Reconcile the evidence.** Inspect the current README contract, task queues, hypothesis registry, timestamped session reports, research outputs, relevant workflow runs and exact commit SHAs. Check overlapping sessions and duplicate runs. Treat current main as operational truth; historical tasks are not standing assignments.
3. **Classify activity before counting it.**
   - **Empirical research:** completed, reproducible real-data hypothesis backtests and their evidence-backed dispositions.
   - **Feasibility evidence:** source, coverage, provenance or data-quality results, positive or negative.
   - **Research implementation and validation:** code, robustness checks, leakage audits and reproducibility work.
   - **Operations and meta-work:** workflow repair, infrastructure, documentation, skill changes and CI maintenance.
   
   A valid negative or inconclusive real-data backtest is research output. Source preflight, unit tests, synthetic tests, commits, documents and green workflow runs are not completed hypothesis backtests.
4. **Build a small, auditable scorecard.** Report values with exact periods, numerators, denominators and missing-data notes. Prefer:
   - New materially distinct hypotheses admitted and real-data backtests completed, separated by final disposition.
   - Daily backtest KPI days met / eligible UTC days.
   - Matured workstreams with a defensible disposition / matured workstreams; show still-open work separately.
   - Independent validations and robustness-complete studies, counted separately from exploratory backtests.
   - Time and substantive cycles from admission to disposition, only where timestamps and cycle definitions support them.
   - Research versus operations effort, only when recorded; do not infer precise hours from commit counts.
   - Evidence completeness: preregistration, source provenance, exact-SHA reproducibility, out-of-sample/holdout integrity and cost/robustness treatment, each reported separately.
   - Operational reliability: workflow attempts, failures, recovery and exact-SHA check results. Never treat workflow reliability as evidence of predictive edge.
   - Research diversity and duplication: materially distinct mechanisms, data representations and research domains; do not reward arbitrary breadth or cosmetic parameter changes.
5. **Locate the binding bottleneck.** Attribute delays or failures to the evidence: hypothesis quality/admission, source access/coverage, data engineering, implementation, experiment execution, validation/analysis, reporting/context handoff, skill retrieval or CI/infrastructure. Separate verified causes from plausible explanations.
6. **Prioritize a small number of interventions.** Recommend at most three, ranked by expected improvement to completed empirical research, confidence, recurrence and implementation cost. For each, state the observed bottleneck, smallest intervention, measurable success check, review point and rollback/stop condition. Prefer removing a demonstrated bottleneck over adding process or infrastructure.
7. **Evaluate skill changes proportionately.** A single well-documented recurring failure can justify a scoped provisional skill; an explicit user request can authorize immediate creation. Do not require two successful executions before drafting or applying low-risk provisional guidance. Use one representative replay for initial validation when available. Compare against a no-skill or prior-version baseline where feasible, but never claim causal uplift without a fair comparison. Preserve uncertainty and counterexamples.
8. **Write a concise, durable report.** Record the review window and commit, verified research outcomes, scorecard, research-versus-operations split, bottleneck diagnosis, recommended actions, evidence links, limitations and next review trigger. Do not create a dashboard or elaborate measurement system unless repeated reviews show the written scorecard is inadequate.

## Hard boundaries

- Do not lower scientific admission standards, preregistration, timeboxes, source-acceptance criteria, holdout protection, data integrity or reproducibility to improve throughput.
- Do not count activity as research or describe forecast backtests as executable trading PnL.
- Do not narrow or broaden an asset universe arbitrarily; evaluate the rationale and coverage against each hypothesis.
- Do not change scheduled ChatGPT/app automations or external systems without explicit authorization. Repository guidance does not grant that authorization.
- Research and paper simulation only. No live orders, capital deployment or production trading.
- Separate verified facts, interpretations and unknowns. Never fabricate missing effort, elapsed time, outcomes or baseline comparisons.

## Report checklist

- [ ] Review window, current SHA and comparison basis stated.
- [ ] Research outcomes separated from feasibility and operations.
- [ ] Counts have denominators and dispositions.
- [ ] Scientific quality and integrity checked independently of throughput.
- [ ] Bottleneck diagnosis is tied to evidence.
- [ ] Recommended changes have measurable checks and stop conditions.
- [ ] Limitations and unverified claims are explicit.
