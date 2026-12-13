# Results — volatility state and funding sign reversal after extreme settlements

**Disposition: TEST_COMPLETED_INCONCLUSIVE — NOT ADVANCED.** This is an exploratory event-transition diagnostic, not trading alpha, causal evidence or a real-time forecast.

## Source and universe

- Run 48133793141; artifact 16212166674.
- ZIP SHA-256 verified exactly: `eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de`.
- Manifest schema 2; 1,180 catalogue records; 620,033 candle rows; 1,812,557 funding rows; all 1,180 candle and funding sources marked complete. Six malformed candle rows remain in quarantine; none was repaired.
- Exact active cross-margin predicate reproduced: 1,167/1,180.
- Eligible categories: crypto 776, equity 162, commodity 22, FX 6, unclassified 201.
- Quote denominations: USDT 1,095, USDC 41, USD1 21, USD 10.
- Settlement denominations: USDT 1,095, USDC 41, USD1 21, plus BTC, SOL, ETH, XRP, ADA, AVAX, LTC, DOGE, SUI and LINK (one contract each).
- Coverage CSV SHA and every eligible instrument's candle/funding member SHA matched the archive coverage manifest: 1,167/1,167 pairs; no missing files or hash mismatches.
- Source acceptance and historical-universe acceptance remain NOT_ESTABLISHED. The 1,167 cohort is a current-active survivor cohort, not a complete historical universe.

## Frozen event design

The pre-outcome freeze is [PREREGISTRATION.md](PREREGISTRATION.md), committed before sign-reversal outcomes were calculated. A related absolute-magnitude reversion feasibility preview was inspected during data feasibility; it is disclosed in the freeze. This reduces the strength of the selection claim and the result remains exploratory.

An event is the start of an episode where nonzero absolute funding is at or above the symbol's prior 90-calendar-day 90th percentile (at least 30 prior events, current event excluded), after the immediately preceding event was below its own threshold. Zero thresholds are excluded.

The predictor is high-volatility state: RV7 from the seven most recent complete daily close-to-close returns, compared with the median of prior RV7 values in the preceding 180 calendar days (at least 30 observations). Candle close availability is respected by requiring candle open timestamp + 24 hours <= funding event time.

The outcome is whether at least one subsequent observed funding settlement in the next 24 hours has a **strictly opposite nonzero sign** (zero funding is not counted as a sign reversal). Follow-up must extend to at least 20 hours and contain no interval exceeding 1.5 times the symbol's median prior 90-event settlement interval. No rates are interpolated or forward-filled.

The settlement timestamp is an event timestamp, not publication time. This study makes no executable or real-time signal claim.

## Sample

| Stage | Observations |
|---|---:|
| Exact eligible current-active cross-margin universe | 1,167 |
| Symbols with qualifying event observations | 1,041 |
| Extreme episode starts with valid features and complete follow-up | 91,985 |
| Training events (before 2026-04-01) | 35,269 |
| Raw OOS events (2026-04-01 onward) | 56,716 |
| OOS events in training-supported metadata groups | 54,921 |
| OOS events excluded for four unsupported new groups | 1,795 |
| OOS symbols retained | 1,018 |
| OOS dates | 252 |

Training contained 18 metadata category × quote × settlement groups. OOS contained 22; four groups had no training support and were excluded rather than mapped to another group.

Retained OOS event counts: crypto 37,996; unclassified 13,588; commodity 1,815; FX 869; equity 653. The event sample is dominated by crypto and unclassified instruments; all five categories are represented, but it is not balanced.

## Model and primary result

Baseline logistic regression: metadata-group fixed effects, log extreme-rate / trailing-threshold ratio, and funding sign. Augmented model adds the high-volatility indicator. L2 penalty C=1; preprocessing fitted on training only. Training: before 2026-04-01. OOS: 2026-04-01 through 2026-12-08.

**Primary metric:** date-first OOS mean Brier score; improvement = baseline minus augmented (positive favors augmented).

| Metric | Baseline | Augmented |
|---|---:|---:|
| Event-weighted Brier | 0.21813448 | 0.21814197 |
| Log loss | 0.62740222 | 0.62741615 |
| ROC AUC | 0.71861150 | 0.71845774 |

The primary date-first paired Brier improvement was **−0.00001691** (augmented worse). The 5,000-replication circular seven-date block-bootstrap 95% interval was **[−0.00002986, −0.00000599]**, wholly below zero.

The fitted standardized high-volatility coefficient was **+0.00113**, opposite the frozen negative prediction. In OOS raw rates, sign reversal occurred in 44.54% of low-volatility events and 44.87% of high-volatility events, also opposite the predicted direction.

## Independent reproduction

A separate NumPy/SciPy implementation independently rebuilt the model design and optimized the penalized logistic objective. It used the same frozen event-level panel and reproduced the same 54,921 OOS observations and 252 dates.

Independent event-weighted Brier: 0.21814237 baseline vs 0.21814359 augmented. Independent date-first paired improvement: **−0.00000438**, with 95% seven-date interval **[−0.00001326, +0.00000521]**. The independent point estimate is also negative, but its interval crosses zero. Independent log loss was 0.62741375 vs 0.62741530; AUC 0.71863677 vs 0.71819330.

The independent implementation's small solver-level difference is explicitly retained rather than hidden. It does not establish a positive predictive effect and does not change the inconclusive disposition.

## Implementation correction

During review, the first label implementation incorrectly treated a zero funding observation as a sign change because it compared sign codes for inequality. The frozen definition requires a strictly opposite sign. The implementation was corrected to require the product of future and trigger rates to be negative, and all final event labels, models, bootstrap intervals and independent checks reported here were recomputed from that strict definition. The preliminary zero-counting output is superseded and is not used in the published results.

## Interpretation and limitations

- The frozen negative prediction was not supported: the fitted high-vol coefficient was positive, and the OOS raw reversal rate was marginally higher in high-volatility events.
- The primary model's incremental Brier performance was worse, with its date-block interval wholly negative. The independent solver reproduced the negative point estimate but its interval crossed zero. This warrants an inconclusive rather than universal rejection.
- OOS sign-reversal prevalence (45.45% before unsupported-group exclusion) was lower than training prevalence (48.02%), indicating temporal distribution shift.
- Repeated episodes can overlap in their 24-hour outcome windows; date-block resampling addresses some temporal dependence but not all cross-sectional symbol dependence. No causal inference.
- The group fixed-effect model excludes 1,795 OOS events in four metadata groups unseen during training.
- Current-active survivor cohort, incomplete historical delisting evidence, funding publication-time unknown, no historical spread/depth/market-impact evidence.
- Related absolute-magnitude reversion feasibility preview occurred before this outcome-specific freeze; no sign-reversal outcomes were viewed before the freeze.
- No validated/promotable trading alpha is established.

**Final disposition: TEST_COMPLETED_INCONCLUSIVE — NOT ADVANCED.** Do not tune, reverse, re-window or reopen this event mechanism.