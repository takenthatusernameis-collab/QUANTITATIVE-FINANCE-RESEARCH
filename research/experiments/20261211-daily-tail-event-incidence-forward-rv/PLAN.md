# Frozen plan — daily tail-event incidence → five-session forward RV

**Task:** MEXC-NEXT-HYPOTHESIS-AFTER-VOL-OF-VOL-2026-12-11 (issue #92)  
**Plan status:** FROZEN BEFORE OUTCOME CALCULATION  
**Source:** MEXC Futures acquisition run 48133793141 / artifact 16212166674  
**Source ZIP SHA-256:** `eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de`  
**Source main commit:** `39845f89138f63e844fe29a6de420606a4a2a9e3`  
**Planning main HEAD:** `056403feb13119c6d5d2ca4bb680e31f8243ed38`  
**Data mode:** exact pinned archive only; no new MEXC or other-venue requests.

## Candidate screen (0–2 per component)

| Candidate | Plausibility | Distinctness | Point-in-time fields | Breadth | OOS feasibility | Materiality | Total / 12 | Decision |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| Own-contract daily tail-event incidence → forward RV | 2 | 2 | 2 | 2 | 2 | 1 | **11** | Select |
| Cross-contract co-exceedance breadth → forward group RV | 2 | 1 | 2 | 1 | 2 | 1 | 9 | Reject before outcomes: overlaps the prior downside-breadth / cross-asset dependence work and creates category/constituent-readiness complications |
| Volume-normalized price impact → forward RV | 2 | 0 | 2 | 2 | 2 | 1 | 9 | Reject before outcomes: overlaps the already-tested Amihud/turnover mechanisms; traded amount is not a common-numeraire notional across quote denominations |

The selected mechanism is the recurrence of unusually large daily moves in the same contract. This is not a formal high-frequency jump test: only daily bars are available. The feature will be named **daily tail-event incidence**, not realized jump variation or an identified jump process.

## Literature and transfer limitations

- Chen, Zhang and Bouri (2024), *Can a self-exciting jump structure better capture the jump behavior of cryptocurrencies? A comparative analysis with the S&P 500*, Research in International Business and Finance, DOI [10.1016/j.ribaf.2024.102277](https://doi.org/10.1016/j.ribaf.2024.102277). The paper reports self-exciting jump clustering in cryptocurrency daily returns. It motivates testing recurrence; it does not validate this simple threshold proxy.
- Saef, Nagy, Sizov and Härdle (2024), *Understanding temporal dynamics of jumps in cryptocurrency markets: evidence from tick-by-tick data*, Digital Finance 6, 605–638, DOI [10.1007/s42521-024-00116-1](https://doi.org/10.1007/s42521-024-00116-1). Tick-level evidence reports temporal clustering of jumps in cryptocurrency markets. Our daily-only data cannot reproduce its intraday jump identification.
- Barndorff-Nielsen and Shephard (2006), *Econometrics of Testing for Jumps in Financial Economics Using Bipower Variation*, Journal of Financial Econometrics 4(1), 1–30, DOI [10.1093/jjfinec/nbi022](https://doi.org/10.1093/jjfinec/nbi022). Formal jump identification relies on high-frequency variation measures unavailable in this archive; this study therefore avoids claiming formal jumps.

## Frozen empirical design

### Universe and source

1. Recompute eligibility directly from the pinned raw MEXC catalogue using the exact Trend Quality rule: `futureType == 1`, `positionOpenType in {2,3}`, `state == 0`, `apiAllowed is not false`, and non-empty `symbol`.
2. Expected catalogue size is 1,180; expected eligible cohort is 1,167. Fail closed if either identity or count differs.
3. Include all eligible contracts with sufficient valid data, irrespective of category, quote asset, settlement asset, trading label, asset familiarity or current model readiness. No category classifier or category-based filter is used.
4. Use only validated candle files from the exact pinned ZIP. Preserve ragged histories and missing dates; never interpolate, carry forward or bridge a missing daily interval.
5. The source is a current-catalogue survivor cohort, not a historically complete universe. Source and historical-universe acceptance stay `NOT_ESTABLISHED`.

### Observation clock and signal

- Candle timestamps are UTC daily bar labels. A decision at label (t) is made only after that bar has closed; the close-to-close return ending at (t) is then known.
- For each eligible symbol, calculate (r_t = \log(C_t/C_{t-1})) only when the two candle labels differ by exactly 86,400 seconds.
- At decision (t), the robust reference scale is the median absolute return across the **60 immediately preceding consecutive returns**, (r_{t-79},\ldots,r_{t-20}), divided by 0.67448975.
- The signal is the count among the **20 most recent consecutive returns**, (r_{t-19},\ldots,r_t), whose absolute value exceeds 2.5 times that reference scale. The model feature is `log1p(tail_event_count_20)`.
- If any required timestamp is non-consecutive, any return is invalid, or the reference scale is non-positive/non-finite, the decision is not ready. No missing date is bridged.
- The robust threshold is fixed ex ante. Do not tune the multiplier, window, or event definition.

### Target and baseline

- Baseline predictor: `log(mean(r[t-19:t] ** 2))`, using the same latest 20 returns.
- Target: `log(sum(r[t+1:t+5] ** 2))`, the next five **consecutive** close-to-close daily returns.
- Baseline model per symbol: OLS with intercept and log-RV20.
- Augmented model per symbol: OLS with intercept, log-RV20 and log1p(tail-event count).
- Fit coefficients on training observations only. Forecasts are the exponentiated fitted log-targets, bounded only against floating-point overflow/underflow; no outcome-dependent clipping or feature transformation.

### Chronology and readiness

- Training decision labels: through 2023-12-26 inclusive.
- Purge: no decision labels from 2023-12-27 through 2023-12-31.
- OOS decision labels: 2024-01-01 through 2026-12-03 inclusive. The five-return target must end no later than the final available label 2026-12-08.
- Require at least 100 ready training observations and at least 20 ready OOS observations per symbol. Apply this threshold only after all point-in-time windows and targets have been constructed.
- OOS is exploratory because the universe is selected from a later current catalogue snapshot and the design was frozen in-session; do not call it pristine historical-universe OOS.

### Metrics and decisions

- Primary metric: date-first mean QLIKE, (\log(\hat v)+v/\hat v). Calculate symbol-level losses, average symbols within each OOS decision date, then average dates equally.
- Paired improvement is baseline QLIKE minus augmented QLIKE; positive values favor the tail-incidence model.
- Uncertainty: circular seven-decision-date moving-block bootstrap over the OOS date-level paired improvement series, 5,000 replications, seed 20261211.
- Secondary diagnostic: date-first log-RMSE. Also report pooled symbol-date counts, date coverage, coefficients, and per-year OOS QLIKE differences.
- `TEST_COMPLETED_ADVANCE` only if mean QLIKE improvement is positive, its 95% block interval is wholly above zero, and augmented log-RMSE is not more than 1% worse than baseline.
- `TEST_COMPLETED_REJECT` if mean QLIKE improvement is negative and the 95% block interval is wholly below zero.
- Otherwise `TEST_COMPLETED_INCONCLUSIVE`. Do not change criteria after seeing results.

## Reproduction and safeguards

- Verify the source ZIP SHA-256 and full ZIP CRC before parsing.
- Record exact source ZIP hash, eligible-symbol digest, feature/target row counts and output hashes.
- Independently reproduce feature construction, per-symbol fits, OOS date series, primary QLIKE, secondary log-RMSE and bootstrap using a separate calculation path. Require numerical agreement within stated floating-point tolerances and deterministic output hashes.
- No new market-data requests, workflows/dispatches, future capture, external automation or schedule/cron changes.
- No paper/mock trading, live trading, capital deployment, credentials or access-control workarounds.
- Do not use any separate protected 256-panel index window 584–730. This experiment uses only the pinned 1,180-record archive identified above.
- Do not reopen or cosmetically vary any prior tested mechanism, including the rejected volatility-of-volatility result.
- Forecast diagnostics must stay on the predictive-mechanism board, never the realized strategy-alpha board. State explicitly whether validated/promotable trading alpha exists.
