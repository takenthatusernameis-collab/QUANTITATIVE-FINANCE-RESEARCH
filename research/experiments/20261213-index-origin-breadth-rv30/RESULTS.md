# Results — MEXC index-origin breadth and trailing RV30

**Disposition: TEST_COMPLETED_REJECT.**  
**Claim class:** current-snapshot cross-sectional descriptive calibration only; not a forecast, causal effect or trading alpha.

## Source and cohort integrity

- Pinned run 48133793141; artifact 16212166674.
- ZIP SHA-256: `eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de`; ZIP CRC passed.
- Coverage SHA-256: `83002bda103a3c796006f5b8e149fb7ac8baadb30e11efee5e3ba23fb45a8193`.
- Exact active cross-margin predicate reconstructed 1,167 unique contracts from 1,180 perpetual catalogue records.
- All 1,167 cohort candle-member SHA-256 hashes matched coverage.csv.
- All categories, quote denominations and settlement denominations remain represented in cohort accounting. Quote counts: USDT 1,095; USDC 41; USD1 21; USD 10. TypeLabel counts: 0=758, 2=404, 4=4, 3=1.
- The current catalogue is a single list response; completeness and historical delisting coverage remain unproven.

## Frozen sample

Thirty consecutive close-to-close log returns from 2026-11-07 through 2026-12-07 required 31 consecutive daily closes.

- Full cohort: 1,167.
- Window-ready: 1,100.
- Not window-ready: 67 (67 had a non-31-row window).
- Estimable conditional sample: 1,087.
- Thirteen window-ready contracts in strata with fewer than five members or no within-stratum predictor variation remain in cohort accounting but do not identify the frozen within-stratum slope.
- Estimable strata: typeLabel × quoteCoin = 0|USD (10), 0|USD1 (15), 0|USDC (36), 0|USDT (687), 2|USDT (339).
- Model design rank 6; maximum hat leverage 0.10084; median 0.00329.

## Primary result

The frozen prediction was negative: more distinct index-origin reference venues were expected to be associated with lower trailing RV30 after raw typeLabel and quoteCoin controls.

Instead, the conditional coefficient was positive:

| Metric | Result |
|---|---:|
| OLS coefficient on distinct indexOrigin count | +0.175949 |
| HC3 standard error | 0.030276 |
| Two-sided p-value | 6.19e-9 |
| HC3 95% interval | [+0.116608, +0.235289] |
| Baseline adjusted R² | 0.234945 |
| Augmented adjusted R² | 0.262334 |
| Adjusted R² change | +0.027388 |
| Unadjusted Spearman rho | +0.355312 |
| Spearman p-value | 1.08e-33 |
| Within-stratum residualized-feature permutation, 5,000 draws | two-sided p=0.000200; one-sided negative p=1.000 |

The sign and interval clearly oppose the preregistered directional prediction. The frozen rule therefore yields **REJECT**, not an advance. The positive conditional association is reported rather than reinterpreted as a post-hoc new hypothesis.

## Independent reproduction

A materially separate pandas/statsmodels implementation reproduced n=1,087, coefficient +0.17594858711813086, HC3 SE 0.030276122959225958, 95% CI [+0.11660847652654174,+0.23528869770971997], adjusted R² values, Spearman correlation, permutation result and maximum leverage. Maximum coefficient difference versus the primary NumPy implementation was approximately 1.0e-14.

## Interpretation and limitations

The result does not show that additional reference venues cause volatility. `indexOrigin` is a current 2026-12-08 catalogue snapshot; historical changes in reference-source composition are unavailable. The observed association may reflect omitted product characteristics, asset composition, common market shocks, settlement-coin differences or selection among current survivors. HC3 and within-stratum permutation do not fully remove cross-sectional dependence. Thirteen small/constant strata and 67 incomplete windows were retained in cohort accounting but not in the primary slope estimate. The current snapshot is not a historical-universe archive.

This is not a temporal forecast, direct measure of index quality, executable liquidity/depth observation, trading signal or alpha. Keep source acceptance and historical-universe acceptance **NOT_ESTABLISHED**. **No validated/promotable trading alpha is established.**

## Reproduction

Unpack the pinned artifact and run:

```bash
python analyze.py --data-dir /path/to/unpacked-artifact --archive /path/to/artifact.zip
python independent_reproduce.py --data-dir /path/to/unpacked-artifact --archive /path/to/artifact.zip
```

The two implementations are intentionally separate. Both verify the archive, coverage manifest and all 1,167 cohort candle-member hashes before estimating the model.
