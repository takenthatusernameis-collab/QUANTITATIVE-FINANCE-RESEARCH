# Pre-outcome preregistration — MEXC funding interval normalization

**Experiment ID:** 20261213-funding-interval-normalization  
**Parent assignment:** issue #121  
**Planned start:** 2026-12-14T13:00:00Z (preserved from the handoff)  
**Actual start:** 2026-12-13T15:00:00Z (user-triggered early execution)  
**Hard deadline:** 2026-12-19T13:00:00Z  
**Source:** MEXC run 48133793141 / artifact 16212166674 / SHA-256 `eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de`  
**Claim class:** descriptive funding-event measurement only; not a point-in-time forecast, causal claim, carry strategy or trading alpha.

## Candidate screen (0–2 each)

| Candidate | Economic plausibility | Distinctness | Point-in-time validity | All-category breadth | Chronological feasibility | Materiality | Total / 12 | Decision |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| Actual inter-settlement duration → absolute per-event funding-rate magnitude | 2 | 2 | 2 | 2 | 2 | 1 | **11** | Selected; descriptive rate-normalization question |
| Lagged funding sign/persistence → next funding event | 1 | 0 | 1 | 2 | 2 | 1 | 7 | Excluded: cosmetic/near-direct overlap with prior funding sign-reversal and transition tests |
| Funding-event interval irregularity → next daily return shock | 1 | 1 | 0 | 2 | 1 | 1 | 6 | Not selected: event-time availability is unknown; overlaps prior stale-bar/gap and funding-event response mechanisms |

Scores express research priority, not success probability. The institutional long/short preference is not relevant to this descriptive measurement test.

## Hypothesis and mechanism

A longer interval between consecutive MEXC funding settlements should be associated with a larger absolute funding rate per settlement, because funding imbalance may accumulate over a longer payment interval. If the event rate is already standardized to a common time basis, the estimated interval elasticity should instead be near zero. The test determines whether raw per-event funding rates require elapsed-time normalization before cross-contract comparison.

This is deliberately **not** a predictive design: MEXC `settleTime` is an event timestamp, and the archive does not establish funding-rate publication/availability time. No signal may be described as available before settlement. No trading or carry simulation is permitted.

## Source, cohort and design feasibility (pre-outcome)

- Archive SHA-256 matches the pinned value; ZIP CRC test passed. The archive's exact current MEXC catalogue has 1,180 records. The Trend Quality cross-margin predicate reconstructs **1,167/1,180** members: `futureType == 1`, `positionOpenType in {2,3}`, `state == 0`, `apiAllowed is not false`, and non-empty symbol.
- All 1,167 cohort members remain in the audit. All categories remain represented (776 crypto, 162 equity, 22 commodity, 6 FX, 201 unclassified); quote denominations are USDT 1,095, USDC 41, USD1 21 and USD 10; 13 settlement denominations remain represented.
- SHA-256 checks passed for all **2,334** cohort candle and funding member files against `coverage.csv`. The funding study uses only funding event records; candle hashes are retained as a cohort-integrity check. Funding-rate fields are present on all 1,808,234 cohort event rows. No value or sign of `funding_rate` was inspected for candidate admission.
- Timestamp-only feasibility: 1,164 symbols have consecutive event pairs on the selected 1h/4h/8h interval grid; three members do not have a model-ready interval. The pre-outcome design contains **1,801,193** admitted intervals, 540 UTC dates (2025-06-17 through 2026-12-08), 12,940 date-hour clusters, 78 calendar weeks, and 362,960 symbol-date cells. **354** symbols have within-symbol interval variation; 810 have a single observed interval duration. No member is removed from the cohort.
- Admit only consecutive returned settlement rows whose elapsed interval is exactly 1, 4 or 8 hours within a 2-minute timestamp tolerance. Other gaps are classified as irregular/unresolved and excluded from the model; do not bridge, fill or interpolate them.
- Model-readiness is based only on timestamps and field presence, not the funding-rate values or outcomes.

## Frozen variables and model

- Event feature: (x = \log(\text{elapsed interval hours}/4)), derived from each event's immediately preceding event for the same symbol.
- Event outcome: (y = \log(1 + 10{,}000 \times |\text{fundingRate}|)), with fundingRate in decimal units. Preserve zeros; non-finite or malformed values are missing, never imputed.
- Aggregate event-level (x) and (y) to symbol × UTC-date means; use event count as the WLS weight.
- Baseline: weighted two-way fixed-effects model with symbol and UTC-date effects.
- Augmented: baseline plus (x). Report coefficient, 95% two-way cluster-robust interval (symbol and UTC date), within-model (R^2) increment, interval-bucket outcome summaries, influence/leverage, and leave-one-symbol-out sensitivity for influential symbols.
- Primary sample: all admitted dates. Chronological stability check: estimate the identical model separately before 2026-04-01 and from 2026-04-01 through 2026-12-08. This is a stability check, not a forecast.
- Dependence: repeated events within symbols, common settlement-date shocks and serial clustering. In addition to two-way clustering, use a seven-day whole-market moving-block bootstrap as a sensitivity. Do not treat 1.8 million event rows as independent.

The two-way fixed-effect design has one connected symbol-date incidence component. Pre-outcome FE rank is 1,703 (1,164 symbol effects + 540 date effects − 1); adding the interval regressor yields rank 1,704. The within-FE weighted variance of (x) is 0.07619, so the regressor is not absorbed. Approximate MDE cannot be estimated without inspecting the outcome variance; do not inspect it before this freeze.

## Decision rule

- **TEST_COMPLETED_ADVANCE (descriptive normalization only):** full-sample interval coefficient is positive and its two-way cluster 95% interval excludes zero; the seven-day block interval is also positive; the post-2026-04-01 estimate is positive.
- **TEST_COMPLETED_REJECT:** full-sample coefficient is negative and its two-way cluster 95% interval is wholly below zero.
- **TEST_COMPLETED_INCONCLUSIVE:** all other completed outcomes, including non-estimable inference or a holdout sign reversal.
- Any data/design failure is reported as infeasible for this candidate; do not weaken the frozen interval grid, sample or inference rule to obtain a result.

## Exclusions, limitations and safeguards

Do not reopen fee-tier/metadata calibration, minimum-order feasibility, priceCoefficientVariation, indexOrigin, margin/leverage, tick size, OHLC estimators/range, volatility forecasting, volume/turnover, momentum, reversal, pairs, BAB/low-beta, candle geometry, calendar effects, funding sign transitions, prior funding response tests or any other frozen mechanism. Preserve the 1,167-member cohort, every category and denomination, and all ragged-history/gap information. Do not access protected separate 256-panel indices 584–730. Keep source acceptance and historical-universe acceptance **NOT_ESTABLISHED**. No validated/promotable trading alpha is established.

No new market-data requests, workflows/dispatches, future capture, trading, capital, credentials, proxy/VPN/IP rotation, schedules/cron or external automation changes. After this freeze is committed, calculate outcomes and produce a materially separate standard-library/NumPy reproduction of cohort counts, used-member hashes, timestamp intervals, cell aggregation, fixed-effects coefficient, clustered interval, block interval and influence checks.
