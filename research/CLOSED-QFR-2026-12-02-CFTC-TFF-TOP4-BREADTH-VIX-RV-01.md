# Closed hypothesis — CFTC TFF top-four concentration breadth -> VIX realized variance

- Hypothesis ID: QFR-2026-12-02-CFTC-TFF-TOP4-BREADTH-VIX-RV-01
- Status: CLOSED — REJECTED under frozen forecasting criteria
- Evidence tier: PROVISIONAL
- Source acceptance: PROVISIONAL_ACCEPTED
- Backtest run: [#46780148747](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46780148747)
- Result: [result.json](../reports/generated/cftc-tff-top4-breadth-vix-rv/46780148747/result.json)
- Independent audit: [independent_audit.json](../reports/generated/cftc-tff-top4-breadth-vix-rv/46780148747/independent_audit.json)
- Preregistration: [frozen specification and amendment A1](PREREGISTERED-QFR-2026-12-02-CFTC-TFF-TOP4-BREADTH-VIX-RV-01.md)

## Result

The augmented HAR-RV(1,5,22) model added the cross-market top-four concentration-breadth feature. The final non-overlapping sample contains 498 origins: 297 train, 99 validation, 100 test, with two purged observations. Seventy-three of 571 complete post-lag origins were excluded because their five-session target windows overlapped; three additional origins were incomplete.

- Validation RMSE improvement: +0.6946% (required >=1%).
- Test RMSE improvement: +0.01045% (required >=1%).
- Standardized breadth coefficient: -0.03166878 (required positive).
- Paired test-loss 95% moving-block bootstrap interval: [-0.00779669, +0.01309577] (required lower bound >0).
- Minimum sample sizes: passed.

Four of five support criteria failed. The hypothesis is rejected under its frozen specification. No retuning or test-sample reuse is authorized.

## Source and interpretation limitations

CFTC and Cboe snapshots passed the frozen hashes and source-quality gates, but the source evidence remains PROVISIONAL. CFTC historical first-release vintages and exhaustive release dates are unavailable; the eight-calendar-day lag is conservative but inferred. Cboe VIX history has no immutable revision log. The VIX target is variance of changes in the VIX index, a volatility-of-volatility proxy, not S&P 500 realized variance or a trading return.

The rejected result is not a source rejection, not a causal conclusion and not evidence of an executable trading edge. Preserve all artifacts for future literature synthesis, but do not reopen this exact hypothesis.
