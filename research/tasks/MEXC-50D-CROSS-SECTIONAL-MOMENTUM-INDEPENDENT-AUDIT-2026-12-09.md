# Next-agent task — independent audit of MEXC 50-day momentum replication

**Task ID:** `MEXC-50D-CROSS-SECTIONAL-MOMENTUM-INDEPENDENT-AUDIT-2026-12-09`  
**Status:** CYCLE 1 COMPLETED — MATERIAL TURNOVER DEFECT FOUND; CORRECTED PUBLICATION TASK READY  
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

## Known reconciliation flags to resolve first

1. **Turnover specification mismatch.** The frozen parent task states that a 2.0x-gross one-day book incurs 4.0x initial-NAV turnover per interval (2.0x open plus 2.0x close). The implementation instead computes drift-aware long/short turnover as the absolute change from prior drifted weights to new target weights; the published validation mean turnover is 0.545x, including terminal close. Determine whether the intended daily roll is a full flatten/re-open or a netted rebalance. Reconcile this against the exact frozen specification, quantify fees and slippage under the correct interpretation, and update the decision evidence if the cost model changes. Do not select the cheaper interpretation simply because it preserves a more attractive result.
2. **Validation-series checksum.** The committed source manifest records validation_series_sha256 as 777cdba1b8f5be59a165c2515a8c94210369562b189899d3517a89179f1e8a3a. An independent 13-column, six-decimal serialization generated during the preceding audit had the same byte length as the committed CSV (18,176 bytes) but SHA-256 b489b69a6a8c077fc90cf65e8c1fb871d71ab4c8992c418308ecab984df877f4. Reconstruct the committed series exactly, compare every row, and explain whether this is only a serialization/version issue or a data/calculation discrepancy. Do not assert the manifest hash matches until verified.
3. **Funding timestamp units.** Raw archive funding settlement fields are Unix milliseconds, while the replay calendar timestamps are nanoseconds. Confirm conversion is applied consistently before event-boundary comparisons and preserve strict entry < settlement < exit semantics.

These flags are audit questions, not evidence that the final economic decision is necessarily different. Preserve the final segment exclusion and the cohort/validation limitations.

## Boundaries and deliverable

- Do not tune any signal, horizon, sort width, weighting, cost or sample split.
- Do not use the final 147 bars for outcomes or attempt to turn the exposed validation into pristine OOS.
- Do not revive the rejected one-day reversal, all-pairs or Amihud tasks.
- No new MEXC requests, workflow/dispatch bridge, scheduler, paper trading, live orders, capital deployment or future-data capture.
- Commit a concise independent audit report, independent audit script/tests only if they materially improve reproducibility, and a README handoff update.
- If no discrepancy is found, affirm the bounded cohort rejection and move the factory to fresh candidate discovery in a separate task. If a material defect is found, fix it in the same session, add regression coverage, regenerate results and document the corrected decision.


## Audit-cycle handoff — 2026-12-08

The independent audit verified the pinned ZIP, coverage, raw contract, catalogue, exact 256-symbol cohort digest, all 512 selected candle/funding member hashes and 256 raw perpetual identities. It independently reproduced the prior drift-netted validation result and identified the frozen-specification mismatch: the parent task requires 4.0x full close/re-open turnover per 2.0x-gross LS interval, while the original implementation charged drift-netted changes.

The source implementation and deterministic turnover tests have been corrected. The prior low-cost results are superseded. Corrected independent validation net at 8 bp fee + 5 bp slippage is -1.0038059514485729; mean turnover is 4.0x. See [the audit report](../../reports/sessions/2026-12-08/2026-12-08T094500Z_session-momentum-independent-audit-turnover-correction.md).

Continue with [corrected audit publication](MEXC-50D-MOMENTUM-CORRECTED-AUDIT-PUBLICATION-2026-12-08.md): regenerate full metrics and the daily CSV, perform row-level reconciliation, run the full suite and close the audit. Do not tune the strategy or access final-segment outcomes.
