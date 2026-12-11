# Cross-sectional return commonality → five-session forward market variance

**Disposition: TEST_COMPLETED_REJECT**  
**Claim class:** forecast diagnostic only; not trading alpha.  
**Input:** MEXC run 48133793141 / artifact 16212166674 / SHA-256 `eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de`.

## Hypothesis

A rise in average pairwise correlation across MEXC perpetual returns may indicate stronger common-factor synchronization and therefore greater subsequent variance in an equal-weight MEXC market-return index, beyond the index's own HAR-style realized-variance history.

The feature is the trailing 20-day average off-diagonal Pearson correlation, using only symbols with 20 consecutive active daily returns and requiring at least 100 symbols. The target is the sum of squared equal-weight index returns over the next five sessions. The baseline uses log RV1, RV7 and RV28; the augmented model adds training-standardized average correlation.

## Data and coverage

- Raw catalogue: 1,180 MEXC perpetuals.
- Exact Trend Quality active cross-margin predicate: 1,167 symbols.
- Categories retained: 776 crypto, 162 equity, 22 commodity, 6 FX, 201 unclassified.
- Quote denominations retained: 1,095 USDT, 41 USDC, 10 USD, 21 USD1.
- Eligible candle rows: 619,271; funding rows: 1,808,234.
- 2,334 per-symbol candle/funding member hashes and row counts independently reconciled; archive SHA, ZIP CRC and coverage hash passed.
- Six malformed source rows were quarantined by the acquisition; no price was repaired or interpolated.
- 1,551 dates had at least 100 active consecutive-return observations.
- 1,519 feature/target rows; training 446 dates (2022-10-07 to 2023-12-26); five-date purge; OOS 1,068 dates (2024-01-01 to 2026-12-03).
- Median complete-window correlation cohort: 254 symbols (range 101–1,104); median daily market-index cohort: 263 symbols.
- Every asset category contributed at least some OOS market-index observations. The rolling correlation cohort was dominated by crypto and unclassified instruments; category and quote observation counts are in `results.json`.

## Results

| Metric | Baseline | Augmented |
|---|---:|---:|
| OOS mean QLIKE | 1.176897 | 1.603702 |

- Augmented-minus-baseline QLIKE: **+0.426805** (36.27% worse).
- Training coefficient on standardized average correlation: **−0.184475**, opposite the frozen positive prediction.
- Seven-day circular moving-block bootstrap, 5,000 draws: 95% interval **[+0.258557, +0.644340]** for augmented-minus-baseline loss.

The confidence interval is entirely above zero: the correlation feature materially worsened the predeclared primary forecast metric. The fitted coefficient also has the opposite sign. **Reject this daily average-correlation specification** for this MEXC current-catalogue survivor cohort. This does not reject every possible measure of cross-asset commonality or systemic risk.

## Independent reproduction

A separate statsmodels OLS implementation independently re-estimated the training models, smearing factors, OOS forecasts, QLIKE and bootstrap from the persisted design matrix. It reproduced baseline QLIKE 1.176897497089, augmented QLIKE 1.603702145216 and the interval [0.258557265745, 0.644340382087]. Direct pairwise-correlation matrices on five windows independently matched the fast average-correlation identity to a maximum absolute error of 1.11e-16. The exact source archive, ZIP CRC, coverage hash, all 2,334 eligible per-symbol candle/funding member hashes and row counts passed.

## Interpretation and limitations

- The source catalogue is a single current response; catalogue exhaustiveness and historical listing/delisting coverage remain unestablished.
- This is a current-catalogue survivor cohort, not a point-in-time historical universe.
- Percentage returns across USDT, USDC, USD and USD1 quote denominations were combined without a separate numeraire conversion. This is a material comparability limitation.
- The equal-weight index is descriptive, date-varying and not an investable portfolio.
- The design was frozen in-session before outcome calculation; this is exploratory, not confirmatory.
- The result is a forecast diagnostic, not causal evidence or trading alpha. **No validated/promotable trading alpha is established.**

No new MEXC requests, other-venue data, workflows/dispatches, future capture, schedule/cron or external automation changes, paper/mock trading, live trading, capital deployment, credentials or protected 256-panel index access occurred.

## Literature context

The commonality/correlation mechanism is established in the literature; see Jacquier & Marcus (2001), [Asset Allocation Models and Market Volatility](https://doi.org/10.2469/faj.v57.n2.2430), and [Volatility Forecasting with Machine Learning and Intraday Commonality](https://academic.oup.com/jfec/article/22/2/492/7081291) (Journal of Financial Econometrics, 2024). Capera Romero & Opschoor (2024), [Realized Variances vs. Correlations](https://www.econstor.eu/bitstream/10419/303237/1/1903199492.pdf), also examine the incremental role of realized correlations in multivariate volatility forecasts. This MEXC experiment makes no novelty claim; it tests a new data/cohort/target implementation and rejects the frozen specification.
