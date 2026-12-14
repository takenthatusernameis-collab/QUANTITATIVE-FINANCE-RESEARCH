# Pre-outcome freeze — MEXC opening-time metadata and observed-history coverage

**Experiment ID:** `20261214-opening-time-history-coverage`  
**Claim class:** operational/source-coverage diagnostic only; not a market forecast, causal claim or trading alpha.  
**Source:** pinned MEXC run 48133793141 / artifact 16212166674.  
**Archive SHA-256:** `eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de`.

## Question and mechanism

Does a non-empty MEXC `openingTime` in the current contract snapshot identify contracts with shorter observed daily-candle histories in the pinned 2021-01-01 through 2026-12-08 acquisition?

Economic/data mechanism: opening-time metadata may be populated more consistently for newer listings, while older contracts may have missing opening-time metadata. If so, treating missing opening time as a reason to exclude a contract would create a history-coverage selection effect.

## Frozen cohort and variables

- Reconstruct the exact 1,167 active cross-margin perpetual cohort from the 1,180-record catalogue using `futureType == 1`, `positionOpenType in {2,3}`, `state == 0`, `apiAllowed is not false`, and non-empty symbol.
- Keep every eligible contract in membership accounting, across all raw `typeLabel`, categories, quote and settlement denominations.
- Exposure: `opening_time_known` from the pinned coverage record; no imputation.
- Outcome: validated daily candle row count, defined as `candle_rows - candle_quarantined_rows`; no interpolation or gap filling.
- Preserve two zero-candle symbols and six quarantined OHLCV rows in the accounting.
- Use only the pinned archive; do not make new MEXC requests or access protected separate 256-panel indices 584–730.

## Frozen prediction and baseline

Directional prediction: contracts with a known opening time have fewer validated daily candle rows than contracts with an unknown opening time.

Baseline: within each raw `typeLabel × quoteCoin` stratum, no difference in mean validated candle-row count between the two opening-time groups.

Primary statistic: stratum-weighted mean difference (known minus unknown), weighted by the number of eligible contracts in each mixed stratum. Negative values support the prediction. Report the unadjusted median and mean differences as descriptive context.

## Inference

- Permute opening-time-known labels within each mixed `typeLabel × quoteCoin` stratum, preserving each stratum's observed group counts.
- Use 10,000 deterministic permutations with a fixed, recorded seed.
- Report a two-sided permutation p-value and a 95% stratified contract-bootstrap interval for the primary statistic.
- Report group counts, stratum counts, missingness and the distribution of valid history lengths before interpreting the result.
- Do not interpret this as historical listing age, delisting history or market behavior. The acquisition's first candle is not a listing timestamp; the current opening-time field is a current snapshot only.

## Decision rule

- `TEST_COMPLETED_ADVANCE` only if the directional effect is negative and the 95% interval excludes zero.
- `TEST_COMPLETED_REJECT` if the 95% interval is wholly non-negative.
- Otherwise `TEST_COMPLETED_INCONCLUSIVE`.
- Regardless of disposition, the diagnostic cannot change the repository's `source_acceptance` or `historical_universe_acceptance` from `NOT_ESTABLISHED`.

## Process boundary

This diagnostic is intentionally on source coverage rather than strategy performance. It does not admit a predictive mechanism or strategy, and does not authorize portfolio simulation, paper trading, live trading, capital deployment, future capture, workflow edits/dispatches, credentials, proxy/VPN/IP rotation, schedules/cron or external automation changes.