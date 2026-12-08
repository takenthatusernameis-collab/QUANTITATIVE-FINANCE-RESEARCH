# Next-agent task — independent audit of MEXC 50-day momentum replication

**Task ID:** `MEXC-50D-CROSS-SECTIONAL-MOMENTUM-INDEPENDENT-AUDIT-2026-12-09`  
**Status:** READY FOR NEXT AGENT  
**Difficulty:** LOW  
**Timebox:** 2 substantive cycles; hard deadline 10 December 2026, 08:10 UTC  
**Data mode:** offline replay of pinned MEXC recovery artifact only  
**Live trading / capital:** prohibited

## Objective

Independently audit the completed 50-day cross-sectional momentum replication at `research/experiments/20261209-50d-cross-sectional-momentum/`. The prior implementation reports a negative validation result and rejects the frozen rule for the fixed 256-contract current-catalogue survivor cohort. Confirm or falsify the implementation and accounting without tuning the hypothesis.

This is an audit, not a second opportunity to search parameters or reverse the decision by exploring the previously excluded final segment.

## Pinned evidence

Use only recovery artifact `16097339015` from Actions run `47902763003`:

- ZIP SHA-256: `901008ea4d4e35297e21903bb3d958c39d0269be9aa21f72300cba685d152ef6`.
- Coverage SHA-256: `e797a7f7fc9771ead9ab5e5cb99683d51f6cfa4af153da2c25b6f3cffbe2664f`.
- Raw contract detail SHA-256: `53ad457038f46ef703fd1dbcb0f327ac342645cd59233d839ae688c29b257f51`.
- Catalogue snapshot SHA-256: `8b6aee4664dcf624119e179942233de3975dad40b55e62af5b0784a22c17ac50`.
- Exact sorted 256-symbol digest: `79cf56bd20e48e99a48d34aa091769205cc78d4f531b975edb1740bf6c0ae9f0`.
- Candle/funding rows: 347,594 / 679,301.
- Common calendar: 731 daily bars, 2024-12-07 through 2026-12-07 UTC.

No new MEXC requests, external venue data or replacement artifacts. Reconfirm the artifact, coverage, catalogue and raw-member hashes before audit calculations. Preserve `source_acceptance` and `historical_universe_acceptance` as `NOT_ESTABLISHED`.

## Independent audit requirements

1. Read the README, frozen task and result report. Reconcile exact `main` HEAD and all hashes.
2. Implement the signal/portfolio calculation independently; do not import `research/mexc_50d_momentum.py` for the core computation.
3. Verify `close[t] / close[t-50] - 1`, deterministic tie-breaks, long top 64 / short bottom 64, equal `1/64` weights, 2x gross / zero initial dollar net, signal at close, entry at `t+1` open and exit at `t+2` open.
4. Verify date ranges exactly: development `t=50..435` (386), fully funded development `t=191..435` (245), validation `t=438..581` (144). Do not access outcomes from indices 584–730.
5. Independently audit strict funding-event interval boundaries and sign, daily-open notional proxy, incomplete early funding exclusion, initial/rebalance/terminal turnover, 8 bp fee and 0/2.5/5/10 bp slippage costs.
6. Independently calculate long-only winner, short-only loser, 1x daily-rebalanced cohort and passive price-only HODL controls.
7. Recompute additive return, annualized arithmetic mean/volatility, daily Sharpe, additive drawdown, win rate, HAC/Newey–West lag 7 and circular block bootstrap (length 7, 5,000 replicates, seed `20261209`).
8. Reconcile leg-level price, funding, fee and slippage attribution and compare the daily validation series. Report tolerances and every discrepancy; do not force byte equality across independently formatted outputs.
9. Confirm the result is exploratory because of prior validation exposure, and that no full historical MEXC universe or execution-capacity claim is established.

## Frozen decision reference

Expected reference values at 8 bp fee + 5 bp slippage per traded side:

- Validation LS additive net return: `-0.35704161863853523` (144 intervals).
- Validation HAC lag-7 t-statistic: approximately `-2.3363`.
- Validation circular block-bootstrap 95% CI for daily mean: approximately `[-0.004576, -0.000379]`.
- Fully funded development LS additive net return: `-0.23614911475812833`.
- Validation 1x rebalanced cohort benchmark: `-0.05473480461827665`.
- Validation long-leg net contribution: approximately `-0.326228`.
- Validation short-leg net contribution: approximately `-0.030814`.

These are comparison targets, not acceptance thresholds. A real independent discrepancy must be investigated and corrected if warranted.

## Boundaries and deliverable

- Do not tune any signal, horizon, sort width, weighting, cost or sample split.
- Do not use the final 147 bars for outcomes or attempt to turn the exposed validation into pristine OOS.
- Do not revive the rejected one-day reversal, all-pairs or Amihud tasks.
- No new MEXC requests, workflow/dispatch bridge, scheduler, paper trading, live orders, capital deployment or future-data capture.
- Commit a concise independent audit report, independent audit script/tests only if they materially improve reproducibility, and a README handoff update.
- If no discrepancy is found, affirm the bounded cohort rejection and move the factory to fresh candidate discovery in a separate task. If a material defect is found, fix it in the same session, add regression coverage, regenerate results and document the corrected decision.
