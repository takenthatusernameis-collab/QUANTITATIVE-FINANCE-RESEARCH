# Results — MEXC idiosyncratic-volatility premium

**Experiment:** `20261214-idiosyncratic-volatility-premium`  
**Disposition:** **TEST_COMPLETED_ADVANCE (forecast-only)**  
**Pre-outcome freeze:** [PREREGISTRATION.md](PREREGISTRATION.md), committed as `d08f3c9` before forward-return evaluation.

## Source and cohort integrity

- Acquisition run: [48133793141](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/48133793141)
- Artifact: `16212166674`
- Archive SHA-256: `eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de`
- ZIP CRC: PASS.
- Catalogue: 1,180; exact active cross-margin predicate: 1,167.
- All 1,167 eligible candle-member SHA-256 values verified; 619,271 validated candle rows parsed.
- Two eligible contracts have zero candle rows. Six malformed source rows remain in the acquisition quarantine; none was repaired or interpolated.
- All categories, quote denominations and settlement denominations remain in the membership ledger. Source and historical-universe acceptance remain NOT_ESTABLISHED.

## Feature coverage

The frozen 60-consecutive-residual-day feature and controls were available for 989 symbols / 367,460 symbol-date rows in the evaluation window. Applying the preregistered minimum of 20 complete observations per raw `typeLabel × quoteCoin` stratum/date left 964 symbols / 357,071 rows over 702 dates.

- Median rankable cross-section: 473 symbols/date (range 261–963).
- Rankable categories: 734 crypto, 195 unclassified, 16 commodity, 13 equity and 6 FX.
- Eligible strata: `0|USDT` (673 symbols, 702 dates), `0|USDC` (36 symbols, 537 dates), `2|USDT` (255 symbols, 340 dates).
- The remaining 203 cohort members remain in membership accounting; they are not silently removed from the universe.

## Primary result

The primary statistic is the date-first mean Spearman rank correlation between **low idiosyncratic volatility** and the next five-session leave-one-out peer-residual return.

| Metric | Result |
|---|---:|
| Mean rank IC | **+0.06538693** |
| 95% circular 7-date block interval | **[+0.04623573, +0.08408392]** |
| Predeclared MDE | +0.042 |
| Evaluation dates | 702 |
| Bootstrap replications | 5,000 |

The interval is wholly positive and the point estimate exceeds the predeclared MDE. The frozen direction is supported, so the disposition is ADVANCE **for further forecast/portfolio validation only**.

## Secondary diagnostics

| Metric | Result | 95% 7-date block interval |
|---|---:|---:|
| Low-volatility quintile minus high-volatility quintile mean 5-day residual return | +0.00750176 | [+0.00298631, +0.01198318] |
| Conditional coefficient on log idiosyncratic volatility (controls: residual momentum and peer beta) | −0.00379480 | [−0.00599598, −0.00166279] |

The secondary coefficient has the predicted negative sign. The residual-return spread is approximately 75 basis points per five-session horizon, **gross and benchmark-relative**; it is not an executable portfolio return and has no fee, slippage, funding, borrow, capacity or numeraire conversion adjustment.

Group-level mean rank ICs:
- `0|USDC`: +0.07355 over 537 dates.
- `0|USDT`: +0.06669 over 702 dates.
- `2|USDT`: +0.03857 over 340 dates.

## Decision and limitations

This is an exploratory cross-sectional predictive association on the current-active MEXC survivor cohort. It is not causal evidence, not a fully investable portfolio, and **not trading alpha**. The cohort is not a historical point-in-time universe; contemporaneous leave-one-out peer returns use the observed current cohort; the residual target is not a numeraire-normalized P&L series. The test is not a chronological strategy backtest.

The next step is a separate preregistered long/short portfolio feasibility and net-cost validation. Do not tune the signal or reinterpret this advance as proof of tradability.
