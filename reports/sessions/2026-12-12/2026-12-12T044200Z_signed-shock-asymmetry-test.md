# Session report — 2026-12-12 signed-shock asymmetry test

## Execution
Reconciled the current README and issue #100. Downloaded the exact retained GitHub Actions artifact 16212166674 from run 48133793141; verified the expected ZIP SHA-256 and ZIP CRC. No new MEXC request or workflow dispatch occurred.

Completed the signed-shock asymmetry test using the 1,167-member active cross-margin cohort. The experiment is exploratory because the archive and related literature have prior exposure. Main analysis and a separate standard-library CSV/NumPy reconstruction independently reproduced cohort counts, OOS counts, baseline/augmented QLIKE, loss delta, bootstrap interval and median shock coefficients to floating-point precision. The written freeze artifact was persisted after the calculation, so the freeze is not an independently timestamped preregistration; this procedural limitation reinforces the exploratory classification.

## Result
TEST_COMPLETED_INCONCLUSIVE. Baseline date-first OOS QLIKE -3.9830605615; augmented -3.9726838992; delta +0.0103766623 (worse). The 95% seven-date circular block interval [-0.0005522044,+0.0231535680] crosses zero. 160 symbols, 169,760 OOS predictions, 1,061 dates. No trading alpha or causal claim.

## Persistence
See the experiment plan, analysis implementation, independent audit, machine-readable results and report. Source and historical-universe acceptance remain NOT_ESTABLISHED. No external automation, schedules, credentials, trading or capital were changed.
