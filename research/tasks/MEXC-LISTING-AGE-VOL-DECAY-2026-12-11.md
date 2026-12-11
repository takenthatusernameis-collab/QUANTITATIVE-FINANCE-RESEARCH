# MEXC contract-age volatility-decay event study

**Task ID:** MEXC-LISTING-AGE-VOL-DECAY-2026-12-11  
**Status:** FROZEN BEFORE OUTCOME CALCULATION  
**Data:** run 48133793141, artifact 16212166674, SHA-256 eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de  
**Scope:** pinned MEXC data only; no new requests.

## Candidate screen

Compared three materially distinct mechanisms supported by the pinned fields:
1. Contract-age volatility decay following first full post-opening daily candle (selected).
2. Post-opening cumulative return drift (rejected for this session: overlaps prior momentum/reversal and listing-return literature).
3. Funding-rate change around opening (infeasible as a predictor: settlement timestamps do not establish publication availability).

The selected mechanism is not in the prior experiment exclusion list. Prior exchange-listing event studies document price reactions, but do not establish the proposed MEXC perpetual volatility-decay result. See Ante (2019), *Market Reaction to Exchange Listings of Cryptocurrencies*, https://doi.org/10.13140/RG.2.2.19924.76161 and Ante & Meyer (2021), https://doi.org/10.1007/s10203-021-00323-0.

## Frozen hypothesis and definitions

**Hypothesis:** among currently active MEXC cross-margin perpetual contracts with an official nonzero openingTime and sufficient contiguous post-opening candles, close-to-close variance is higher in the first seven complete post-listing daily returns than in the immediately following seven returns, consistent with a transient price-discovery/attention phase.

**Exact cohort predicate:** raw contract record `state == 0 AND apiAllowed == true AND positionOpenType == 3`; expected pinned cohort count 1,167. Retain every category and quote/settlement denomination. Do not remove any catalogue member from the cohort record; report model/event eligibility separately.

**Event alignment:** convert official openingTime from milliseconds to UTC. Exclude the partial UTC calendar day containing openingTime. Let bar 0 be the first UTC daily candle whose open timestamp is strictly after the opening-time UTC day. Use its close as the initial price. Define 14 close-to-close log returns from the next 14 consecutive UTC daily candles. No gap filling, forward filling, interpolation or repaired rows. Require all 15 consecutive daily candle records (bar 0 through bar 14), valid OHLC, and positive closes.

**Primary outcome:** per-contract log variance ratio
`L_i = log(sum(r_i,1..7^2) / sum(r_i,8..14^2))`.
Prediction: cross-sectional mean L_i > 0. A zero denominator or invalid return makes that event ineligible with an explicit reason.

**Primary test:** two-sided paired contract-level bootstrap of mean L_i, resampling contracts with replacement, 10,000 replicates, fixed seed 20261211; report percentile 95% CI and one-sided p-value for mean L_i <= 0. Also report median L_i, sign proportion, and a paired sign test. No category subgroup hypothesis tests; category/quote counts are descriptive only.

**Interpretation:** this is a survivor-conditioned event-time volatility comparison, not a trading strategy, causal effect, or accepted historical-universe result. Current active status creates survivorship/selection bias. Current catalogue openingTime is treated as MEXC-provided event metadata, not proof of complete historical listing/delisting history. No returns before openingTime may enter.

## Frozen data-quality checks

- Verify archive SHA-256 before extraction.
- Verify 1,167 exact active cross-margin contract records from raw contract detail.
- Reconcile symbol-to-candle files; retain all 1,167 in coverage table.
- Record openingTime zero/missing, missing file, partial opening day, gaps, quarantine and insufficient 15-bar window separately.
- Never access protected separate 256-panel candle indices 584–730.
- Preserve all categories and quote denominations; no FX conversion is required because the outcome is within-contract percentage-return variance.
- Re-run the calculation independently from raw archive bytes and require byte-identical machine-readable summary.

## Decision rule

- **TEST_COMPLETED_ADVANCE:** mean L_i positive and its 95% bootstrap CI entirely above zero, median positive, and sign test p<0.05; still only exploratory event-study evidence.
- **TEST_COMPLETED_REJECT:** mean L_i <= 0 and the 95% CI entirely at or below zero.
- **TEST_COMPLETED_INCONCLUSIVE:** all other valid results or insufficient usable events to estimate the distribution responsibly.

No parameter tuning, alternate windows, category cherry-picking or post-result redefinition. Preserve source acceptance and historical-universe acceptance as NOT_ESTABLISHED. No market-data requests, workflows/dispatches, future capture, paper/mock trading, live trading, credentials, schedule/cron or external automation changes.