# HAR-RV multi-horizon volatility memory — 2026-12-11

**Disposition: `TEST_COMPLETED_INCONCLUSIVE`.** The augmented HAR-RV point estimate improves mean date-first QLIKE by 1.02%, but the seven-date moving-block 95% interval includes zero. This is a forecast diagnostic, not trading alpha.

## Data integrity

The exact historical MEXC Futures acquisition artifact was downloaded from the already-existing GitHub Actions artifact (run `48133793141`, artifact `16212166674`). Its SHA-256 is `eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de`; ZIP CRC and manifest checks passed.

Applying the exact README/Trend Quality eligibility predicate to the 1,180-record catalogue produced 1,167 active cross-margin perpetuals and 619,271 candle rows. The cohort retains all asset categories and quote/settlement denominations. It is a current-catalogue snapshot, not an accepted point-in-time historical universe.

## Results

| Measure | Result |
|---|---:|
| Instruments with usable training history | 178 |
| Instruments meeting 100-training-observation minimum | 160 |
| Training observations | 106,403 |
| OOS instruments | 160 |
| OOS observations | 170,880 |
| OOS decision dates | 1,068 |
| Baseline mean date-first QLIKE | 0.67600119 |
| Augmented HAR-RV mean date-first QLIKE | **0.66913399** |
| Difference (HAR − baseline) | **−0.00686720** |
| Relative loss change | **−1.016%** |
| 95% seven-date moving-block interval | **[−0.01771646, +0.00423936]** |

The interval spans improvement and deterioration. The frozen advance criterion is not met.

### Category readiness

| Category | OOS instruments | OOS observations |
|---|---:|---:|
| Crypto | 131 | 139,908 |
| Unclassified | 28 | 29,904 |
| Commodity | 1 | 1,068 |
| Equity | 0 | 0 |
| FX | 0 | 0 |
| Index / precious metal | 0 | 0 |

No category was filtered from universe membership. The model's minimum-history rule explains the narrower OOS representation.

## Candidate feasibility screen

A stale-bar catch-up idea was screened as a possible distinct mechanism. Defined as zero-volume or a zero-range bar with unchanged close, its training prevalence was exactly 0.0%; it was bypassed as infeasible because there were no training events. OOS prevalence was 0.287%, which is not sufficient to rescue a no-training-event design.

## Independent reproduction

`analyze.py` rebuilds the exact cohort from the pinned ZIP, verifies the archive SHA-256 and manifest, constructs contiguous daily RV features and five-day forward targets, fits both per-symbol models, and repeats the 5,000-draw bootstrap. A second run reproduced all primary metrics to floating-point precision.

## Limitations

- Forecast error is not realized strategy return or trading alpha.
- Current-catalogue survivor selection and historical delisting coverage remain unresolved.
- Only 160 of 1,167 instruments met the model-specific history threshold.
- Equity, FX and other categories did not meet the minimum history requirement.
- The model was specified and run within this session, not preregistered before the session; treat the result as exploratory, not confirmatory.
- No funding, fees, slippage, financing or execution model was needed because no portfolio strategy was tested.

**Conclusion:** `TEST_COMPLETED_INCONCLUSIVE`. Retain the finding as a negative/ambiguous forecast diagnostic; do not promote it to trading alpha or tune the same hypothesis in the next session.
