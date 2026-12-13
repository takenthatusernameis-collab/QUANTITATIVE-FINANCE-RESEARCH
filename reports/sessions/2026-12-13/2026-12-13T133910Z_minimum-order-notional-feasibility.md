# Session report — 2026-12-13: MEXC minimum-order notional feasibility

**Task start UTC:** `2026-12-13T13:29:10.087Z`  
**Pre-outcome freeze committed UTC:** `2026-12-13T13:33:51.425Z`  
**Pre-outcome freeze commit:** `be9e421bcdf1a763496288d407208732389df9df`  
**Parent assignment:** issue #119  
**Source:** run 48133793141 / artifact 16212166674 / SHA-256 `eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de`

## Work performed

1. Reconciled the current README, latest main history, issues, registry, candidate ranking policy, alpha board and predictive-mechanism board. Confirmed #119 as the active handoff and preserved its exclusions.
2. Downloaded the exact pinned artifact through the repository’s existing completed GitHub Actions run. Its SHA-256 and ZIP CRC passed; no new MEXC request or workflow dispatch occurred.
3. Screened three distinct operational/metadata mechanisms. The minimum-order notional feasibility mechanism scored 11/12 and was frozen in GitHub before calculating outcomes. The two unselected candidates and scores are recorded in `PREREGISTRATION.md`.
4. Rebuilt the full 1,167 active cross-margin cohort, retained all categories and quote/settlement denominations, verified all 1,167 compressed candle-member hashes and processed the 619,271 candle rows without interpolation or repair.
5. Executed the frozen primary analysis and an independent standard-library reproduction. Updated the experiment result, registry, human and machine leaderboards, README, and successor assignment.

## Result

The frozen illustrative order was 5 quote units per line (100 quote-unit NAV, 2.0x gross, 20 equal-weight names per side). 1,109/1,167 (95.03%) were feasible; 51 exceeded the line budget and 7 had no usable completed pre-snapshot daily close. Total not feasible was 58/1,167 (4.97%), below the 10% materiality threshold. At a 50-unit line, 1,156/1,167 (99.06%) were feasible. The frozen result is **TEST_COMPLETED_REJECT**. The category heterogeneity secondary test was significant by within-quote permutation (partial R² 0.04795; p=0.000200), but it does not change the primary decision or imply causality.

The independent runner reproduced all primary decision metrics, all 22 category×quote×settlement cells, all 1,167 hashes, the 619,271-row count, the category partial R² and p-value. Full detail is in `RESULTS.md` and `INDEPENDENT_REPRODUCTION.md`.

## Evidence boundaries and unchanged controls

This is a current-catalogue execution-feasibility diagnostic, not forecast, causal evidence, execution assurance or trading alpha. Quote units were not converted. Current-active survivorship and historical-universe completeness remain unresolved. `source_acceptance` and `historical_universe_acceptance` remain `NOT_ESTABLISHED`; no validated/promotable trading alpha is established. No protected separate 256-panel indices 584–730 were accessed. No new market-data requests, workflow edits/dispatches, future data capture, trading, capital, credentials, proxy/VPN/IP rotation, schedules/cron or external automation changes were made.

## Successor

The next bounded task is `research/tasks/MEXC-NEXT-HYPOTHESIS-AFTER-MINIMUM-ORDER-NOTIONAL-REJECTION-2026-12-13.md`, tracked by issue #120. It requires a fresh candidate screen, a pre-outcome committed freeze, one distinct empirical test and independent reproduction using only the same pinned offline artifact.
