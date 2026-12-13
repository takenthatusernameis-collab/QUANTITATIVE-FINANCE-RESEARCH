# Results — reported index-origin breadth and market-adjusted residual volatility

**Disposition: TEST_COMPLETED_INCONCLUSIVE.** Exploratory cross-sectional association only; not a forecast, causal effect or trading alpha.

## Data and sample

- Exact MEXC archive: run 48133793141 / artifact 16212166674.
- ZIP SHA-256: `eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de`; ZIP CRC passed.
- Exact active cross-margin membership: 1,167 of 1,180 catalogue records.
- All 1,167 selected candle-member hashes matched coverage.csv.
- 1,100 contracts had 30 consecutive validated daily returns, 2026-11-08 through 2026-12-07; 67 were not ready under this fixed window.
- Model-ready raw typeLabel counts: 0=748, 2=347, 4=4, 3=1.
- Quote counts: USDT=1,028, USDC=41, USD=10, USD1=21.
- Every category, quote and settlement denomination remained in the membership audit. No category/quote filter defined universe membership.

The feature is the number of distinct non-empty tokens in the 2026-12-08 snapshot's indexOrigin field. The outcome is log mean squared leave-one-out market-adjusted residual return over the preceding 30 consecutive daily returns. The field semantics and historical values are not independently established.

## Primary results

The frozen full-sample model produced:
- Index-origin breadth coefficient: **−0.139024** (directionally consistent with the prediction).
- Adjusted R²: 0.036786 baseline → 0.037437 augmented.
- Within-typeLabel × quoteCoin permutation p-value: **0.21196** (5,000 permutations).
- Model-ready symbols: 1,100.
- Distinct indexOrigin token counts ranged from 1 to 8.

The full-sample HC3 standard error was not estimable because the raw typeLabel=3 stratum contains one observation and has leverage exactly 1.0. This limitation was not hidden or repaired in the primary result.

## Independent sensitivity

A separate pandas/Statsmodels implementation independently rebuilt the archive and reproduced the coefficient (−0.139024). Excluding only the singleton typeLabel=3 observation for HC3 estimability (n=1,099) yielded HC3 SE 0.100431 and 95% CI [−0.335866, +0.057817], which crosses zero. Its 5,000 within-stratum permutation p-value was 0.21676. This is a sensitivity, not a replacement for the frozen full-sample primary estimate.

## Conclusion

The negative point estimate is not statistically resolved: the within-stratum permutation result is non-significant, and the independent HC3 sensitivity interval crosses zero. The frozen advance criterion is not met. The result is **INCONCLUSIVE**, not a rejection of every possible index-source robustness mechanism.

The field is a current 2026-12-08 snapshot, while the volatility window ends 2026-12-07. This is a near-contemporaneous cross-sectional association, not a historical point-in-time forecast or causal claim. UTC daily bars may not align with underlying equity/commodity cash-market sessions. Residual cross-sectional dependence and snapshot survivorship remain. Source acceptance and historical-universe acceptance remain **NOT_ESTABLISHED**. No validated/promotable trading alpha is established.

Reproduction: [primary analysis](analyze.py), [independent reproduction](independent_reproduce.py), [machine-readable results](results.json), [pre-outcome freeze](PREREGISTRATION.md).
