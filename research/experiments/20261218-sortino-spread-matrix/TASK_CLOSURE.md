# Task closure — MEXC Sortino spread matrix

**Completion:** `TEST_COMPLETED_INCONCLUSIVE`  
**Research disposition:** do not advance as validated trading alpha  
**Completed:** 2026-12-18  
**Experiment:** `20261218-sortino-spread-matrix`

## Deliverables and verification

- Evaluated every combination in the 366 × 366 grid: 133,956 unique parameter pairs.
- Preserved both the all-defined Sortino ranking and a separate minimum-evidence ranking.
- Produced a 366 × 366 Sortino matrix, a 366 × 366 status matrix, a compressed full-row results ledger, top-100 raw/eligible leaderboards, equity curves, rebalance ledgers, a heatmap, and machine-readable QA.
- Deterministic unit tests: 13 passed, including a differential test matching the Numba-accelerated daily portfolio kernel against the slower Python reference over edge cases.
- Independent reproduction: PASS for the selected eligible configuration and the raw all-defined winner. The maximum absolute daily-return differences were 1.3861e-13 and 4.8259e-13 respectively; ledger fields and rows also reconciled.
- Final output validator: PASS; 133,956 unique combinations and both matrices have the required dimensions.

## Primary result

The highest evidence-eligible Sortino is the **201-day lookback / 328-day scheduled holding** combination:

- Annualized Sortino: **4.11018**.
- Cumulative quote-normalized return: **+24.7838%**.
- Annualized volatility: **13.0725%**.
- Maximum drawdown: **−4.0522%**.
- Measured daily returns: **1,800 / 1,800** (100% coverage).
- Scheduled blocks: 6; all 6 were force-flattened by the strict 1.0x gross-to-current-equity guard.
- Actual known invested time: **7 position-days**; **1,793 cash days** (99.61%).

The +24.78% / 4.11 Sortino result is therefore a mostly-cash, risk-liquidated path. It is **not** evidence that the portfolio continuously held positions for the scheduled 328 days. The risk guard caused each block to exit after one or two days and prevented replacement until the originally scheduled next rebalance. This materially changes the economic interpretation and must remain prominent in any downstream summary.

## Raw leaderboard versus evidence-eligible winner

The highest Sortino among all defined rows is **51-day lookback / 86-day holding**, Sortino **23.3315**. It has only **172 measured daily returns (9.56% coverage)**, two valid holding blocks, one invalid block, and stopped at a selected-contract data gap. It is preserved with its own separate curve and ledger, but it does not pass the evidence floor and is not the selected result.

## Why the result is inconclusive

1. The maximum is selected from 133,956 parameter combinations using the same full sample, so multiple-testing and in-sample selection bias are substantial. No final holdout, walk-forward confirmation, PBO, or Deflated Sharpe calculation was performed.
2. The 1,180-contract input is a single observed current MEXC catalogue response. Historical listings/delistings and independent catalogue exhaustiveness remain `NOT_ESTABLISHED`; survivor bias is unresolved.
3. Fees, spread, slippage, market impact, funding, borrow/financing, collateral conversion spreads, and execution/market-depth constraints are absent. The report is gross historical price P&L, not net investable return.
4. The 1.0x gross-to-current-equity rule is a conservative synthetic constraint, not a MEXC exchange margin/liquidation model. It caused early forced exits in the best configuration.
5. The 1,800-day path includes 1,793 zero-return cash days. A high Sortino in this setting is not sufficient evidence of a stable economic premium.

## Decision and re-entry standard

The experiment is implemented and its deliverables are independently reproduced. The research hypothesis is **not advanced**. Reconsideration would require a separately frozen study using a defensible point-in-time universe, realistic measured or bounded costs and funding, a portfolio margin/exposure model that matches the intended no-leverage interpretation, and genuinely later or otherwise independent validation. No such acquisition or follow-up was performed here.
