---
name: research-factory-performance-evaluation
description: Review the quantitative research factory's output, research quality, operating efficiency and bottlenecks over a defined period.
---

# Research factory performance evaluation

Use for periodic reviews of the research factory or to assess whether a change improved its operation. This evaluates the research process, not whether one strategy is investable.

## Review steps

1. State the exact UTC review period, current main commit and comparison period, if available. Mark an incomplete period clearly.
2. Inspect the active queue, hypothesis registry, session reports, empirical outputs and relevant workflow runs. Reconcile overlapping work and use current main as operational truth.
3. Separate:
   - **Research:** distinct hypotheses and completed real-data backtests, including negative or inconclusive results.
   - **Feasibility:** source coverage, provenance and data-quality findings.
   - **Validation:** robustness, leakage, reproducibility and out-of-sample checks.
   - **Operations:** workflow repair, infrastructure, documentation and skill maintenance.
4. Report a small scorecard with actual periods and denominators:
   - Distinct hypotheses admitted and real-data backtests completed, grouped by outcome.
   - Daily backtest target met / eligible UTC days.
   - Workstreams reaching a defensible conclusion / workstreams due.
   - Independently validated and robustness-complete studies.
   - Cycle time and research-versus-operations effort, only when supported by recorded data.
   - Evidence quality: preregistration, source provenance, reproducibility, holdout integrity and realistic costs.
   - Operational failures and recoveries, separately from research results.
5. Identify the main bottleneck from evidence: hypothesis discovery, source access, data quality, implementation, experiment execution, validation, analysis, handoff or infrastructure.
6. Recommend no more than three changes. For each, name the observed problem, smallest fix and how its effect will be checked.
7. Record the review, evidence, limitations and next action in the session report.

## Keep the assessment honest

- Do not count commits, documentation, tests, preflights or green workflows as completed hypothesis backtests.
- Do not infer hours or efficiency from commit counts. Say "unknown" when effort was not recorded.
- Do not claim a skill or workflow caused improvement without a fair comparison; a before/after observation is useful but not proof of causation.
- Do not confuse forecast backtests with executable trading PnL.
- Never improve throughput by weakening scientific standards, preregistration, timeboxes, source acceptance, data integrity, reproducibility or holdout protection.
- Do not change scheduled ChatGPT/app automations or external systems without explicit authorization. Research and paper simulation only; no live trading.

Use a concise written review. Do not build a dashboard, scoring framework or automated workflow unless repeated use demonstrates a genuine need.
