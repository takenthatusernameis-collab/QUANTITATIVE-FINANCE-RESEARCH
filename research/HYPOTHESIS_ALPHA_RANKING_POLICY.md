# Hypothesis alpha ranking policy

**Status: mandatory research operating policy.** Apply this policy at every research session and whenever a result is added or materially reclassified. It ranks evidence; it does not manufacture alpha or convert a forecast diagnostic into a trading strategy.

## 1. Maintain two separate ranked boards

### A. Realized strategy-alpha leaderboard

This is the only board that may describe a hypothesis as investment/trading alpha. Rank completed strategy tests using chronological out-of-sample portfolio results, net of realistic costs and constraints.

Required fields for every row:
- hypothesis ID/name, mechanism, experiment link and frozen status;
- eligible universe/cohort, category coverage, sample dates, OOS dates and observation count;
- gross and net annualized return, net excess return versus a predeclared credible benchmark, net Sharpe, maximum drawdown, turnover and cost decomposition;
- long- and short-leg attribution, gross/net exposure, concentration and capacity/execution limitations where measurable;
- uncertainty interval and inference method (date/block-aware; HAC or equivalent where appropriate);
- chronological validation, regime/subsample stability, independent reproduction and known leakage/survivorship risks;
- disposition: ADVANCE, REJECT, INCONCLUSIVE, or NOT_YET_TESTED.

Ranking order is lexicographic, not an opaque weighted score:
1. **Evidence eligibility:** only completed, reproducible chronological OOS strategy tests with costs and a credible benchmark can enter the ranked alpha tier. Untested, in-sample-only, forecast-only, or materially compromised tests are unranked.
2. **Net alpha:** higher OOS net excess return versus the frozen benchmark ranks higher, provided the uncertainty interval and inference do not indicate that the result is indistinguishable from zero or materially negative.
3. **Risk-adjusted alpha:** higher OOS net Sharpe / information ratio, then lower drawdown and tail risk.
4. **Robustness:** broader regime and category support, less concentration, lower turnover/cost sensitivity, stable legs/exposures, and independent replication.
5. **Practicality:** greater executable capacity and fewer unresolved data/execution dependencies.

A positive point estimate alone is not evidence of alpha. If uncertainty spans zero, validation is short, or robustness gates fail, label the row INCONCLUSIVE and do not rank it above a qualifying alpha candidate. A negative net result or clear benchmark underperformance is REJECT and remains visible below qualifying candidates. Do not delete failed hypotheses.

### B. Predictive-mechanism leaderboard (not trading alpha)

Forecasting and explanatory diagnostics are ranked separately by their predeclared OOS predictive metric relative to a baseline (for example QLIKE or date-first MSE), uncertainty, chronological stability, coverage and independent reproduction. Clearly label every row FORECAST / NOT TRADING ALPHA.

A forecast improvement (including turnover-surprise → forward realized variance) must never be ranked on the strategy-alpha board, described as a profitable strategy, or used to imply tradable returns without a separate preregistered portfolio test with point-in-time signals, benchmark, turnover, funding/fees/slippage and net OOS returns.

## 2. Candidate-priority ranking before testing

Maintain a short next-hypothesis shortlist, ranked by expected research value, not claimed alpha. Score each candidate on a transparent 0–2 scale:
- economic mechanism plausibility;
- genuinely distinct from frozen prior tests;
- support from available point-in-time fields;
- breadth/readiness across the all-category MEXC panel;
- feasibility of credible chronological OOS testing;
- potential economic materiality after realistic costs (for strategy candidates).

Publish the six component scores, total (0–12), evidence and decisive uncertainty. Do not use the score as a probability of success or an alpha estimate. Prefer the highest-scoring feasible distinct mechanism; tie-break toward stronger point-in-time integrity and broader eligible coverage. A candidate that cannot be tested with available data is marked infeasible and bypassed, never used to cancel the mandatory test.

## 3. Current evidence must be classified honestly

- The turnover-surprise → five-day forward-RV result is TEST_COMPLETED_ADVANCE on a forecasting board only. It is not strategy alpha.
- The other previously tested forecast diagnostics remain on the forecasting board with their original dispositions; do not promote them by re-labeling.
- Rejected and inconclusive strategy tests remain visible with their published net OOS evidence.
- Until a strategy meets the eligibility rules above, state explicitly: **no validated/promotable trading alpha established**. Do not fill the top rank with a forecast diagnostic or a merely positive in-sample result.

## 4. Update and audit requirements

At every session:
1. Reconcile the experiment registry and all prior results before ranking.
2. Update the machine-readable leaderboard and a concise human-readable report/table; preserve experiment links and source-data caveats.
3. Recompute ranks deterministically from the published fields. Record the benchmark, cost assumptions, metric definitions and tie-break sequence.
4. Independently check calculations and verify that the displayed rank agrees with the underlying results.
5. Record any missing metric as NOT_REPORTED, never as zero; do not compare unlike samples or benchmarks without an explicit caveat.
6. Keep current-catalogue survivorship, historical-universe acceptance, category coverage and data availability limitations visible.
7. Do not modify the scheduled wake-up automation, workflow schedule, cron or external prompt as part of this policy.

A session's mandatory new hypothesis test remains required. Updating a leaderboard, ranking candidates, reviewing evidence or writing this policy never substitutes for executing that test.