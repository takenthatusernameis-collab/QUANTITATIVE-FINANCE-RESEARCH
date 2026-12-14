# Session report — cross-label lead-lag test and validator handoff

**Date:** 2026-12-14 UTC  
**Canonical prior task:** issue #130  
**New empirical disposition:** TEST_COMPLETED_REJECT (forecast-only)  
**Successor:** issue #133

## Reconciliation

The current README identified issue #130 as canonical. The task required a genuine Git checkout and exact offline validator run before canonical integration, plus a new empirical test. The latest validator source expects the weekend-calendar experiment and issue #130. Issues #126, #127 and #128 were still open; #129 was closed. Issue #130 remained open.

A genuine checkout was attempted with:
`git ls-remote https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH.git HEAD`
It failed with `Could not resolve host: github.com`. GitHub connector file reads are not a checkout. Therefore the exact current-main validator was not run and no pass is claimed. Issue #126 remains open. Issues #127/#128 also retain the genuine-checkout/validator blocker; #130 remains open pending canonical state/validator completion.

## Archive verification

Downloaded the exact already-pinned Actions artifact 16212166674. Its ZIP SHA-256 matched the task's expected value `eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de`; ZIP CRC passed. The exact active cross-margin predicate returned 1,167 contracts. All 1,167 candle and all 1,167 funding member hashes matched coverage.csv. Active-cohort totals reconcile to 619,271 candle rows and 1,808,234 funding rows.

## New hypothesis and outcome

Before calculating outcomes, committed preregistration `research/experiments/20261214-type-label-cross-market-lead-lag/PREREGISTRATION.md` (commit `9a99ec894cfefe6d3b3fe24d543adb77b7e8d568`).

The test asked whether the raw MEXC typeLabel-0 cross-sectional median adjacent-day return predicts the next-adjacent-day raw typeLabel-2 median return beyond typeLabel-2's own lag. The comparison used 1,093 USDT contracts (697 label 0, 396 label 2), 403 paired dates (241 training, 162 OOS), and strict adjacent UTC daily bars with at least 20 returns per label/date.

Baseline OOS MSE: 0.00011525420214721075. Augmented OOS MSE: 0.00011770640422236572 (+2.12765% worse). The 5,000-draw circular seven-date interval for augmented-minus-baseline loss was [+2.26575e-7,+4.96257e-6], wholly worse. HAC(7) cross-label coefficient +0.0227506, p=0.581831. Reverse direction was also worse (0.69577%). Disposition: TEST_COMPLETED_REJECT.

A separate standard-library zipfile/gzip/csv parser independently rebuilt the 403-date aggregate input, matching the primary input to maximum absolute difference 3.47e-18; it reproduced both OOS MSEs and the block interval. The local reproduction script executed successfully. The committed reproducibility script was strengthened to verify all 1,167 active-cohort candle and funding member hashes.

## Repository integration

Committed:
- preregistration, results, machine-readable results, independent reproduction report and script;
- registry row;
- human and machine predictive-board entries;
- scorecard counts and latest experiment;
- README canonical state and issue #133 successor;
- validator expected latest ID / issue / task path.

The validator source was updated but not executed because no genuine checkout was available. No deterministic repository test suite or CI pass is claimed. All changed files were fetched/read back after commits.

## Successor

Created issue #133 and task `research/tasks/MEXC-NEXT-HYPOTHESIS-AFTER-CROSS-LABEL-LEAD-LAG-REJECTION-2026-12-14.md`. The next agent must first obtain a genuine checkout, run the exact validator, reconcile #126–#130 without weakening conditions, then execute a distinct frozen empirical test using only the pinned archive.

## Boundaries

No new MEXC requests, workflow edits/dispatches, future capture, protected 256-panel indices 584–730, trading, paper simulation, capital deployment, credentials, proxy/VPN/IP rotation, schedules/cron or external automation changes. Source and historical-universe acceptance remain NOT_ESTABLISHED. No validated/promotable trading alpha is established.
