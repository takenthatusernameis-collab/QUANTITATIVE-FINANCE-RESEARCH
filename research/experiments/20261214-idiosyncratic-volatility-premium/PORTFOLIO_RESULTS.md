# Idiosyncratic-volatility long/short portfolio — results

**Disposition: TEST_COMPLETED_REJECT**  
**Source:** MEXC run 48133793141 / artifact 16212166674  
**Input SHA-256:** `eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de`  
**Pre-outcome specification:** [PORTFOLIO_PREREGISTRATION.md](PORTFOLIO_PREREGISTRATION.md)

## Executive result

The frozen low-idiosyncratic-volatility-long / high-idiosyncratic-volatility-short portfolio did not produce a positive net spread. Across 141 non-overlapping five-day rebalance dates and three eligible settlement-compatible sleeves, the equal-sleeve date-first gross spread averaged **−0.413% per five-day block**. Fixed full-turnover costs averaged **0.520%**, producing a no-funding net return of **−0.933% per block**.

The 95% circular moving-block bootstrap interval for the no-funding net return was **[−1.409%, −0.426%]**, wholly below zero. The result therefore fails the frozen advance criteria and is classified REJECT. This is not a validated trading strategy.

## Pinned evidence and data integrity

- 1,180 catalogue records; exact raw predicate yields 1,167 active cross-margin perpetuals.
- All 1,167 eligible candle-member and 1,167 funding-member hashes matched the pinned coverage manifest.
- 619,271 eligible candle rows and 1,808,234 funding settlements were parsed.
- ZIP CRC passed; raw catalogue, server-time, catalogue snapshot, coverage and request-provenance hashes matched their embedded manifests.
- The two zero-candle symbols remain explicit: `BSTOCK_USDT`, `MODSTOCK_USDT`.
- All six malformed OHLCV rows remain quarantined in the two original raw validation-failure members; no rows were repaired or interpolated.
- No funding pagination/count reconciliation failures were found.

The 1,167 contracts are a current active cross-margin survivor cohort, not a historically complete MEXC universe. Source and historical-universe acceptance remain `NOT_ESTABLISHED`.

## Frozen execution

- Signal: 60 consecutive daily residual returns, sample standard deviation, leave-one-out peer residuals within raw `typeLabel × quoteCoin`, minimum nine peers.
- Sleeves: raw `typeLabel × quoteCoin × settleCoin`; minimum 20 signal-ready names.
- Long lowest-volatility quintile; short highest-volatility quintile; equal dollar weight; 1.0x per leg and 2.0x gross.
- Signal at close t, entry at open t+1, exit at open t+6; five daily holding sessions; five-calendar-day rebalance cadence anchored at 2025-01-01.
- Any selected trade with a missing/non-consecutive forward bar is invalidated and left in cash; no future-path replacement.
- 13 bp per traded notional per side, applied to full entry and exit turnover. Full execution costs 52 bp of sleeve NAV per five-day block.
- Funding is treated only as realized cash flow. It is included only when the full holding interval is within that symbol's reconciled funding-history bounds. Missing history is unknown, not zero.

## Composite results

| Measure | Result per five-day block |
|---|---:|
| Gross long-minus-short spread | −0.413% |
| Full-turnover costs | 0.520% |
| Net, no funding | **−0.933%** |
| 95% block-bootstrap interval | **[−1.409%, −0.426%]** |
| Observed funding adjustment (partial coverage) | −0.055% |
| Net plus observed funding only (not fully net) | −0.988% |
| Same-sleeve equal-weight long-only benchmark, net | −0.802% |
| Deterministic equal-weight 1x/1x market-neutral benchmark, net | −0.606% |

No-funding metrics: annualized Sharpe −2.06; annualized Sortino −2.38; maximum drawdown −78.6%; win rate 42.6%; profit factor 0.534. These are descriptive statistics for the equal-sleeve composite, not a common-currency NAV.

### Cost sensitivity (no funding)

| Cost per side | Mean net return | 95% block interval |
|---:|---:|---:|
| 0 bp | −0.413% | [−0.889%, +0.093%] |
| 5 bp | −0.613% | [−1.089%, −0.106%] |
| 8 bp | −0.733% | [−1.209%, −0.226%] |
| 13 bp | −0.933% | [−1.409%, −0.426%] |
| 20 bp | −1.213% | [−1.689%, −0.706%] |

### Settlement-compatible sleeves

| Sleeve | Blocks | Gross spread | Net, no funding | 95% interval | Funding coverage |
|---|---:|---:|---:|---:|---:|
| typeLabel 0 / USDC / USDC | 108 | −0.148% | −0.668% | [−1.489%, +0.149%] | 99.1% |
| typeLabel 0 / USDT / USDT | 141 | −1.069% | −1.589% | [−2.410%, −0.824%] | 75.9% |
| typeLabel 2 / USDT / USDT | 68 | +0.110% | −0.409% | [−1.681%, +0.932%] | 99.9% |

The long and short legs do not show robust positive attribution across sleeves. The typeLabel 0 / USDT sleeve has negative mean P&L in both legs; the typeLabel 2 / USDT sleeve's small positive gross spread is insufficient to cover turnover costs.

## Sample size, uncertainty and funding

There were 141 date-first rebalance observations and 317 sleeve-date observations. The seven-rebalance moving-block design implies approximately 20.1 independent blocks. Observed date-level standard deviation was 3.86%; the approximate 80%-power MDE was 2.41% per five-day block, so the test is underpowered for small effects.

Of 28,418 selected leg slots, four had invalid forward open paths and remained in cash. Full-interval funding history covered 24,382 slots (85.8%). The observed funding adjustment is a coverage-limited sensitivity, not a fully net result. The USDT/typeLabel 0 sleeve has the weakest funding coverage (75.9%).

## Independent reproduction

A separately implemented standard-library/NumPy path reparsed the raw archive members, rebuilt the peer residuals and 60-day signal windows, and independently recomputed all 317 sleeve-date portfolio observations. The two paths matched:
- signal-ready sample size and quintile sizes exactly;
- gross spread, costs and both benchmarks exactly;
- funding adjustment within (1.1 × 10^{-17});
- net returns within (1.4 × 10^{-17}).

## Disposition and limitations

**REJECT.** The 13 bp/side net result is negative with a block interval wholly below zero, all three sleeves have negative mean no-funding net returns, and the composite underperforms both stated benchmarks. No parameter rescue or post-outcome change was made.

This is exploratory historical evidence only. The cohort is survivor-conditioned; no untouched future holdout exists; funding coverage is incomplete; the cross-sleeve average is not an executable common-currency portfolio; and historical spread, depth, fills and market impact are unavailable. Source and historical-universe acceptance remain `NOT_ESTABLISHED`; no validated/promotable trading alpha is established.
