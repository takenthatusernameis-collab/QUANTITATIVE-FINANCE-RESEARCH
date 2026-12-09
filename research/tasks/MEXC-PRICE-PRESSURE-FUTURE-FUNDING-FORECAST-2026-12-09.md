# Next-agent task — MEXC price pressure and subsequent realized funding forecast

**Task ID:** `MEXC-PRICE-PRESSURE-FUTURE-FUNDING-FORECAST-2026-12-09`  
**Status:** CLOSED — INCONCLUSIVE/INFEASIBLE at source gate; no outcomes calculated  
**Priority:** HIGH — distinct dependent variable and direct perpetual-market mechanism  
**Difficulty:** MEDIUM  
**Timebox:** maximum 4 substantive cycles or 5 calendar days from exact UTC start, whichever expires first  
**Mode:** offline historical prediction research only; not a trading strategy

## Objective

Test whether a contract's trailing seven-day signed close-to-close return predicts the signed sum of its MEXC funding payments over the following seven days.

The preregistered directional hypothesis is **higher trailing seven-day return predicts more positive subsequent cumulative funding**. The mechanism is that persistent directional price pressure may coincide with one-sided leveraged demand in perpetual contracts, followed by funding cash flows reflecting the prevailing premium/discount. This is a predictive association, not proof of trader positioning, causality or tradable alpha.

Funding is the future dependent variable only. **No funding observation may be used as a predictor**, because the pinned source supplies settlement event time but does not establish publication/availability time.

## 1. First actions and frozen timebox

Before calculating any outcome:

1. Reconcile exact current `main` HEAD, root README, this task, discovery decision, institutional long/short policy and relevant completed studies.
2. Record exact UTC implementation start, MEDIUM difficulty rationale, maximum four substantive cycles, implementation deadline and final conclusion deadline no later than five calendar days after start.
3. Verify the pinned source hashes and exact sorted cohort with the canonical `research.mexc_strategy_universe.load_panels` shared loader. Do not rely on prior status labels.
4. Freeze and hash the implementation/configuration before the first target/outcome calculation. Record the hash in the preregistration/results provenance.
5. Confirm the funding raw schema and rate semantics before any target construction. If the source gate fails, stop and close INCONCLUSIVE/INFEASIBLE; do not substitute a different target or predictor.

## 2. Frozen evidence boundary

Use only checked-in/pinned offline inputs under:

`data/mexc/strategy_inputs/20261207-data-eligible-crypto-usdt-perps/`

Expected identities:
- Recovery ZIP SHA-256: `901008ea4d4e35297e21903bb3d958c39d0269be9aa21f72300cba685d152ef6`
- Coverage SHA-256: `e797a7f7fc9771ead9ab5e5cb99683d51f6cfa4af153da2c25b6f3cffbe2664f`
- Candle panel SHA-256: `82e7b3f7599b90bcf178a72d66e098a03105c21ea1ffabfa5baff8adab0f9f24`
- Funding panel SHA-256: `f9c5319a769870b6f6efe150bf21a9d96f84733acd9c6ec682720b52bc6c62ed`
- Sorted 256-symbol cohort digest: `79cf56bd20e48e99a48d34aa091769205cc78d4f531b975edb1740bf6c0ae9f0`
- Expected candle panel: 347,594 rows, 731 daily bars from 2024-12-07 through 2026-12-07.
- Expected funding panel: 679,301 events; common funding history begins 2025-06-16T16:00:00Z.

Fixed cohort: all 256 symbols in the pinned manifest, with no named-symbol exclusions, top-N, volume, price, market-cap, familiarity or convenience filters. This is a **current-catalogue survivor cohort**, not a complete point-in-time historical MEXC universe. Source and historical-universe acceptance remain `NOT_ESTABLISHED`.

**Never access candle indices 584–730 for feature construction, fitting, model selection, target construction, diagnostic plots or outcomes.** The final 147 bars are excluded entirely. No new MEXC/other-venue requests, future capture, workflow, paper/mock trading, live orders, capital deployment, credentials or external automation changes.

## 3. Mandatory funding source gate — before outcomes

Inspect the exact raw per-symbol funding files and pinned metadata. Confirm and document:

- Exact fields for symbol, funding rate, settlement timestamp and any collection/settlement interval.
- Timestamp unit and UTC conversion.
- Whether the recorded rate is the actual per-settlement funding rate applied to position notional, rather than a forecast, capped display or annualized/8-hour-normalized quote.
- Whether each symbol's event sequence is ordered, unique and consistent with its documented/observed settlement schedule.
- Complete expected event coverage for every symbol and every frozen target window. A missing row must not be interpreted as a zero rate unless authoritative event-schedule evidence proves that no settlement occurred.
- All event timestamps fall within the source's verified coverage; no duplicate, malformed or non-finite rates.
- Funding events are independent of candle gaps; do not drop a valid symbol's funding target merely because its candle source has a separate issue.

If rate units or event completeness cannot be established from the pinned source and available primary metadata, fail closed. Do not infer units from the magnitude of the values. Do not normalize by `collectCycle` unless its meaning and units are explicitly verified.

## 4. Frozen signal, target and chronology

### Signal

At completed daily close (t), for each symbol (i):

[
X_{i,t}=\frac{C_{i,t}}{C_{i,t-7}}-1
]

This is the simple signed return over exactly seven completed daily close-to-close intervals ending at close (t). No volatility scaling, rank transform, winsorization, clipping, alternative lookback, trend filter or additional predictor.

Signal cutoff is the UTC timestamp of the close of bar (t) (the next daily bar's UTC open boundary). All signal prices must be observed at or before that cutoff.

### Target

[
Y_{i,t}=\sum_{j:\;cutoff_t < settleTime_{i,j} \le cutoff_t+7d} fundingRate_{i,j}
]

This is the signed cumulative sum of actual per-settlement funding rates over the following seven calendar days. Include only settlement events strictly after the signal cutoff and at or before the seven-day horizon endpoint. Events exactly at the signal cutoff are excluded. Do not use any event from the past seven-day feature window. The target is a realized cash-flow outcome, not a predictor.

Do not convert missing event coverage into zero. Every symbol/date observation must have a verified complete event window; otherwise fail the fixed panel for that date and document the reason. Do not silently drop symbols or replace them. The primary panel uses only common complete windows across all 256 symbols.

### Frozen origins

- Development origins: indices 191, 198, 205, …, 429 (weekly, 35 origins). Each target window must end no later than the close at index 436/437 boundary; no target may cross into validation.
- Purge: indices 430–437 are not signal origins.
- Exploratory validation origins: indices 438, 445, 452, …, 571 (weekly, 20 origins). Every target window must end no later than index 578, safely before the prohibited index 584.
- No outcome or feature calculation may read indices 584–730.
- The validation is exploratory chronological validation on a dataset with prior repository exposure, not pristine OOS.
- If exact UTC boundary mapping or target-window coverage makes these origins invalid, stop and document; do not shift dates or invent a new split after seeing outcomes.

## 5. Frozen forecast comparison

Use one pooled cross-sectional panel specification with symbol fixed effects:

- **Baseline:** symbol fixed-effects-only mean model, fitted on development observations.
- **Augmented:** same symbol fixed effects plus the single continuous predictor (X_{i,t}), with one common slope, fitted on development observations only.
- No interactions, symbol-specific slopes, nonlinear transforms, regularization search, extra lags, subgroup models or alternate horizons.
- Standardize (X) using development-only statistics if needed for numerical conditioning; persist those statistics and apply unchanged in validation.
- Do not refit or recalibrate on validation.
- Predictions are forecasts of signed cumulative funding cash flow. No portfolio, position or strategy return is calculated.

Primary metrics on validation:
1. RMSE and MAE for signed cumulative funding.
2. Out-of-sample (R^2) relative to the development-fitted symbol-fixed-effect baseline.
3. Mean daily-origin cross-sectional Spearman correlation between forecast and realized funding.
4. Mean paired squared-error improvement (baseline minus augmented), with a circular block bootstrap over weekly origin dates (5,000 replicates, fixed seed recorded before outcomes).
5. Augmented common-slope sign and uncertainty, with inference clustered/blocked by weekly date rather than treating 256 contracts as independent time-series replications.

Report per-date and per-symbol contribution concentration. The 256 cross-sectional observations share common market shocks; do not claim an effective sample size of 256 independent markets. Do not select metrics after seeing results.

## 6. Decision standard

Report `ADVANCE_TO_NEW_RESEARCH`, `REJECT_FOR_THIS_COHORT` or `INCONCLUSIVE`.

Advance only if:
- The source gate passes completely.
- The augmented model improves validation RMSE and MAE over the fixed-effects baseline.
- Validation (R^2) versus that baseline is positive.
- The common-slope direction is positive as preregistered.
- The paired-error improvement is positive and its date-block interval excludes zero.
- Improvement is not dominated by one/few dates or contracts under a predeclared concentration audit.
- The effect is not merely an artifact of a few high-magnitude funding events; report leave-one-date and top-tail contribution diagnostics without changing the model.

A negative or inconclusive result is acceptable. The small number of weekly validation origins makes low power likely; do not lower gates or manufacture precision.

Even a passing result establishes only exploratory predictive association in this 256-contract survivor cohort. It does not establish exact real-time availability, complete historical MEXC universe coverage, causal trader positioning, execution feasibility or a profitable strategy.

## 7. Literature and interpretation

The discovery decision identifies adjacent literature:
- Kim (2026), *Perpetual futures as predictors of Bitcoin volatility*, Journal of Empirical Finance 89, DOI 10.1016/j.jempfin.2026.101779 — funding/volatility predictors in the opposite direction and at high frequency.
- Liu (2026), *What Funding Does to Crypto Factor Returns*, SSRN 7736138 — realized funding contribution and concentration in perpetual factor returns.
- He, Wang and Zhang (2026), *A Shared Template Without Shared Feedback*, SSRN 6185958 — funding mechanism and settlement feedback.
- Cao, Zhai and Luo (2024), *Anatomy of Cryptocurrency Perpetual Futures Returns*, Journal of Futures Markets — basis and price-volume factors.

Do not claim novelty or causal identification. Explicitly discuss why the present question differs from funding-sorted carry, price-return strategies, volatility forecasts and funding-as-predictor papers.

## 8. Required implementation and outputs

Use existing dependencies and the canonical shared loader. No new package, workflow, dispatch bridge or framework.

Suggested paths:
- `research/mexc_price_pressure_funding_forecast.py`
- `tests/test_mexc_price_pressure_funding_forecast.py`
- `research/experiments/20261209-price-pressure-future-funding/PREREGISTRATION.json`
- `research/experiments/20261209-price-pressure-future-funding/SOURCE_GATE.md`
- `research/experiments/20261209-price-pressure-future-funding/RESULTS.md`
- `research/experiments/20261209-price-pressure-future-funding/RESULTS.json`
- `research/experiments/20261209-price-pressure-future-funding/ORIGIN_RESULTS.csv`

Tests must cover:
1. Exact pinned hashes, shared-loader validation and 256-symbol cohort digest.
2. Seven-day return uses only completed closes through signal cutoff.
3. Strict signal cutoff exclusion and inclusive target endpoint.
4. Funding rate unit/interval semantics and complete event-window checks.
5. Missing event coverage fails closed; never treated as zero.
6. No funding event from the feature period enters the target.
7. No indices 584–730 are read.
8. Development-only fitting/scaling; validation never changes model parameters.
9. Symbol fixed-effects baseline and augmented model reproducibility.
10. Deterministic date-block bootstrap and byte-identical result regeneration.

## 9. Handoff and boundaries

Commit the frozen preregistration/source gate before outcomes, then implementation/tests and outputs. Record exact source hashes, implementation hash before outcomes, UTC boundaries, sample counts, all source limitations and final disposition. Update the hypothesis registry, active queue and README only as required. Prepare one subsequent task only if a distinct evidence-led question remains; do not automatically start another variation.

No new MEXC requests, alternate-venue data, future-data capture, new workflows, paper/mock trading, live orders, capital deployment, credential changes or external automation modifications. Do not alter the separate ChatGPT/app wake-up automation.



## Execution record and source-gate disposition — 2026-12-09

**Exact UTC start:** 2026-12-09T18:23:49Z  
**Difficulty:** MEDIUM  
**Maximum:** four substantive cycles or five calendar days  
**Implementation deadline:** 2026-12-12T18:23:49Z  
**Final conclusion deadline:** 2026-12-14T18:23:49Z  
**Disposition:** INCONCLUSIVE/INFEASIBLE at mandatory source gate; no outcomes calculated.

### Frozen input and source checks

- Downloaded the pinned recovery artifact 16097339015 once; its independently computed SHA-256 matched 901008ea4d4e35297e21903bb3d958c39d0269be9aa21f72300cba685d152ef6.
- The checked-in source manifest specifies 256 symbols, 679,301 funding rows, expected funding panel SHA-256 f9c5319a769870b6f6efe150bf21a9d96f84733acd9c6ec682720b52bc6c62ed, and cohort digest 79cf56bd20e48e99a48d34aa091769205cc78d4f531b975edb1740bf6c0ae9f0. This is a fixed current-catalogue survivor cohort, not a complete historical universe.
- The raw funding panel schema is exactly symbol, settle_time_ms, settle_time_utc, funding_rate. It does not retain collectCycle or another per-event interval field.
- Official MEXC API documentation for /api/v1/contract/funding_rate/history defines fundingRate, settleTime, and collectCycle (hours). MEXC's funding-fee explanation states fee = position value × funding rate and that positive funding is paid by longs to shorts. Thus the rate is a per-settlement funding rate; no normalization by cycle is needed for a sum of actual settlement cash flows. See https://www.mexc.com/zh-hans/api-docs/futures/market-endpoints/get-funding-rate-history and https://www.mexc.com/announcements/article/funding-rate-mechanism-13322295212313.
- The exact archived panel omits collectCycle. This omission is material because MEXC publishes pair-specific settlement-frequency changes (including one-hour and four-hour schedules); the API's default eight-hour pattern cannot be imposed on every symbol or every historical date. Examples: https://www.mexc.com/announcements/article/adjustment-to-order-funding-rate-settlement-frequency-mar-22-2026-08-17827791534398 and https://www.mexc.com/announcements/article/adjustment-to-soon-funding-rate-settlement-frequency-apr-21-2026-06-17827791534989.
- Offline timestamp diagnostics on the 256 pinned funding series found 679,301 finite, unique, ordered events. Observed adjacent-event gaps were 4h (480,325), 8h (170,150), 1h (28,039), 2h (510), and 3h (21). The dominant observed cadence was 4h for 156 symbols, 8h for 99, and 1h for one; 62 symbols had more than one observed gap duration, 15 had more than three. These are observed intervals, not a proven historical schedule.
- All 55 frozen weekly target windows across 256 symbols had at least one event (14,080 symbol-window checks, zero empty windows). This does not prove complete expected event counts: without the per-event collectCycle or dated schedule history, an 8h interval may be a valid frequency change or a missing 4h event. The task explicitly forbids treating unverified absence as zero.
- Pagination/count reconciliation is reported PASS for all 256 symbols in the source manifest, but it does not recover the omitted historical interval field or independently prove that every event expected under a changing per-symbol schedule is represented.

### Gate decision

The funding-rate meaning and sign are documented, and the event timestamps are parseable. However, the mandatory requirement to verify each symbol's historical settlement interval and complete expected event coverage cannot be met from the pinned extract. The required collectCycle field was not retained, and observed timestamp gaps cannot distinguish a legitimate schedule change from a missing event. Therefore the source gate FAILS CLOSED.

No cumulative funding target values, signal-target pairs, model fits, predictions, forecast metrics, target plots, or candidate outcomes were calculated. No outcome-based tuning occurred. Funding publication availability remains unknown, but that is not the reason for this source-gate closure because funding was specified only as the future dependent variable.

**Final disposition: INCONCLUSIVE/INFEASIBLE — source/event-schedule evidence insufficient.** See the [complete session report](../../reports/sessions/2026-12-09/2026-12-09T182600Z_mexc-acquisition-audit-and-funding-source-gate.md). Do not substitute zero rates, infer schedules from gap modes, normalize rates by guessed cycles, or rerun MEXC acquisition. Re-entry requires a new pinned source extract that preserves collectCycle per event (or equivalent dated primary schedule evidence) and supports complete target-window reconciliation. The original task remains closed; any revised experiment requires a new task identity.
