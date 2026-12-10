# MEXC month-end price-pressure reversal test — 2026-12-10

**Disposition: `TEST_COMPLETED_INCONCLUSIVE`.** The training slope has the preregistered negative sign and OOS MSE is marginally lower, but the moving-block confidence interval crosses zero. No strategy return, tradability or causal claim is supported.

## Frozen hypothesis and source

The frozen plan is [`PLAN.md`](PLAN.md). The question is whether a final UTC calendar-day return at month-end predicts partial reversal over the next five daily bars, beyond the preceding five-day return. The proposed mechanism is temporary month-end rebalancing/window-dressing price pressure. This calendar-event mechanism is distinct from the repository's unconditional one-day cross-sectional reversal and is not a parameter variation of that study.

Input was the already-acquired MEXC Futures archive from Actions run `48133793141`, artifact `16212166674`, SHA-256 `eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de`. ZIP CRC validation passed. The archive's raw catalogue contains 1,180 unique records; applying the exact README/Trend Quality rule (futureType=1, positionOpenType in {2,3}, state=0, apiAllowed not false, non-empty symbol) selected 1,167 active cross-margin perpetuals. No category, quote, settlement, age, liquidity or volume restriction was imposed.

The selected current-catalogue cohort metadata contains 776 crypto, 162 equity, 22 commodity, 6 FX and 201 unclassified instruments. It is not a point-in-time historical universe; catalogue exhaustiveness and historical listing/delisting coverage remain `NOT_ESTABLISHED`.

## Frozen method

- Event: final UTC calendar day of each month.
- Feature: final-day close-to-close return.
- Control: preceding five-day close-to-close return.
- Target: compounded close-to-close return over the next five consecutive UTC daily bars.
- Training events: January 2021–December 2024.
- OOS events: January 2025–November 2026 (23 month-end dates; December 2026 excluded because five future bars are unavailable).
- Eligibility: at least 18 training events and 6 OOS events per symbol.
- Baseline: next-five-bar return ~ symbol fixed effects + preceding-five-day return.
- Augmented: baseline + final-day return.
- Primary metric: date-first, then symbol-average OOS squared forecast error.
- Uncertainty: 5,000 circular moving-block bootstrap replicates over chronological OOS month-end dates, block length 3 months, seed `20261210`.

All observations require the final-day candle, preceding five bars and following five bars to be present as consecutive daily timestamps. The source archive hash pins the exact inputs. The reproduction uses no network access and no funding data.

## Results

| Measure | Result |
|---|---:|
| Eligible MEXC perpetual catalogue | 1,167 |
| Symbols meeting training and OOS readiness | 156 |
| Training symbol-month observations | 5,513 |
| OOS symbol-month observations | 3,588 |
| OOS month-end dates | 23 |
| Training slope on final-day return | **-0.030441** |
| Baseline OOS date-first MSE | 0.02090953 |
| Augmented OOS date-first MSE | **0.02090114** |
| Augmented minus baseline MSE | **-0.00000839** |
| 95% moving-block interval | **[-0.00006837, +0.00006296]** |

The slope direction is consistent with reversal and the point estimate improves OOS MSE by approximately 0.04%. However, the confidence interval includes both improvement and deterioration. The frozen advance criteria are therefore not met; the result is `TEST_COMPLETED_INCONCLUSIVE`.

### Readiness and category representation

Of the 156 model-ready symbols, 129 are classified crypto, 1 commodity and 26 unclassified. No equity or FX instrument met the frozen historical event-count thresholds. This is a history/readiness outcome, not a universe-membership filter. OOS observations: crypto 2,967; commodity 23; unclassified 598.

The selected cohort still includes all categories and quote denominations. The result cannot be generalized to newer equity, FX or other contracts lacking sufficient 2021–2026 month-end observations.

## Interpretation and limitations

- This is a weak, statistically unresolved calendar-event forecast diagnostic, not a profitable strategy or causal finding.
- UTC month-end is not verified to correspond to a local market close for every tokenized equity, commodity or FX contract.
- The 156-symbol estimation cohort is drawn from a current-catalogue survivor snapshot; delisted contracts are not represented.
- The source catalogue endpoint does not document pagination, so exchange-wide exhaustiveness is not established.
- Daily candles cannot identify actual institutional rebalancing flows; the proposed mechanism is an interpretation, not observed flow evidence.
- No fees, spreads, slippage, funding, margin or execution assumptions were applied because this is not a trading simulation.
- Source acceptance and historical-universe acceptance remain `NOT_ESTABLISHED`.

## Reproduction

```bash
python3 research/experiments/20261210-month-end-flow-reversal/analyze.py --zip /path/to/mexc-acquisition.zip --out results.json
```

The archive must match the pinned SHA-256. The script uses NumPy for the within-symbol OLS fit and the Python standard library for data validation and bootstrap. It makes no network requests.