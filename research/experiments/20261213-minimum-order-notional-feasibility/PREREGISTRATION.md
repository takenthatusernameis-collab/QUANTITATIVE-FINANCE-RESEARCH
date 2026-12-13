# Pre-outcome freeze — MEXC minimum-order notional feasibility

**Experiment ID:** 20261213-minimum-order-notional-feasibility  
**Task start UTC:** 2026-12-13T13:29:10.087Z  
**Pre-outcome freeze UTC:** 2026-12-13T13:33:51.425Z  
**Source:** MEXC Futures run 48133793141 / artifact 16212166674  
**Archive SHA-256:** eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de  
**Claim class:** current-snapshot execution-feasibility diagnostic; not forecast, causal evidence or trading alpha.

## Bounded candidate screen (metadata/field availability only)

| Candidate | Plausibility | Distinctness | Point-in-time fields | All-category breadth | Chronological OOS / measurement feasibility | Materiality | Total / 12 | Decision |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| MEXC minimum contract lot → feasible per-name notional at a small equal-weight long/short budget | 2 | 2 | 2 | 2 | 1 | 2 | **11** | Selected |
| MEXC conceptPlate overlap → same-day residual co-movement | 2 | 1 | 1 | 2 | 1 | 1 | 8 | Not selected; current taxonomy snapshot and adjacent to prior index-origin/commonality work |
| Current maker/taker fee schedule → historical turnover allocation | 2 | 1 | 1 | 2 | 1 | 1 | 8 | Not selected; current-only fees and overlap with excluded turnover/volume mechanisms |

Scores are ordinal research-priority judgments, not probabilities or alpha estimates. The selected candidate is an execution-constraint audit, not a return forecast. The all-category MEXC membership rule is unchanged.

## Falsifiable hypothesis

For a hypothetical **100 quote-unit NAV**, **2.0x gross exposure** (one NAV long and one NAV short), and **20 equal-weight names per side**, each intended line is 5 quote units. The frozen hypothesis is that the current MEXC minimum tradable contract lot makes at least 10% of the observed 1,167-contract active cross-margin cohort infeasible at that 5-unit line size, and that feasibility varies materially across the exchange's explicit all-category labels after retaining quote-denomination strata.

The baseline is a frictionless lot-size model in which all 1,167 catalogue members can accept a 5-unit order. The primary metric is the fraction of the full 1,167-member cohort whose minimum-lot notional is no more than 5 quote units. The fixed sensitivity is the same fraction at 50 quote units per line (tenfold NAV), not a post-hoc threshold search.

## Frozen source, cohort and price timestamp

- Verify archive SHA-256 and ZIP CRC before parsing.
- Rebuild exact membership: `futureType == 1`, `positionOpenType in {2,3}`, `state == 0`, `apiAllowed is not false`, and non-empty `symbol`; expected 1,167 of 1,180.
- Preserve all 1,167 members, all explicit categories (`crypto`, `equity`, `commodity`, `fx`, `unclassified`), every quote/settlement denomination, and all missing/short/ragged-history reasons. Category or denomination does not determine membership.
- Verify each used candle member SHA-256 against the source `coverage.csv`.
- Use the latest **completed** daily close whose bar-open timestamp is no later than 2026-12-07 00:00 UTC. Do not use the 2026-12-08 00:00 UTC bar because the catalogue snapshot was observed at 2026-12-08 18:44:38 UTC and that daily bar was still in progress at the snapshot. No interpolation, gap bridging, or row repair.
- Keep the two contracts with no candle rows and any other missing-price contracts in the full denominator as `PRICE_NOT_READY`; do not silently drop them.

## Frozen contract-lot calculation

- Round `minVol` upward to the next `volUnit` increment: `min_lot_volume = ceil(minVol / volUnit) * volUnit`. Report invalid/non-positive fields as not assessable, never zero.
- For linear contracts where `settleCoin == quoteCoin`, quote-notional floor is `min_lot_volume * contractSize * last_completed_close`.
- The ten USD-quoted coin-settled contracts (`settleCoin != quoteCoin`) are inverse-style contracts in this snapshot; treat quote notional as `min_lot_volume * contractSize` and report this subgroup separately. If a contract cannot be confidently assigned to one of these mechanics, classify it `MECHANICS_NOT_ASSESSABLE`, retaining it in the denominator.
- Do not convert USD, USD1, USDC or USDT to one another. All thresholds are in the contract's own quote units; report quote and settlement counts separately.
- Feasibility at 5/50 quote units means only that one minimum lot fits the illustrative line budget. It does not assert liquidity, depth, fees, slippage, margin, borrow, account eligibility, or ability to execute the portfolio.

## Frozen analysis and decision rules

1. Primary: census counts and percentages for assessable, feasible and infeasible contracts at 5 and 50 quote units, retaining the full 1,167 denominator.
2. Report category × quoteCoin × settleCoin coverage and minimum-notional distributions; show category-level feasibility without removing sparse categories.
3. Secondary: test category heterogeneity in log minimum-notional using a 5,000-draw permutation of category labels within quoteCoin strata (seed 20261213), preserving the stratum counts. Report sparse strata and do not infer beyond this current snapshot. If the permutation is unsupported by within-stratum variation, report NOT_ESTIMABLE rather than changing strata.
4. Advance the operational hypothesis only if at least 10% of the full cohort is not assessable or exceeds the 5-unit line budget, and the tenfold-budget comparison improves feasibility. Otherwise reject the frozen material-exclusion hypothesis. In either case, this remains a descriptive feasibility finding, not alpha.
5. An independent implementation must reconstruct the cohort, lot rounding, contract-mechanics branches and primary counts from the ZIP without importing the primary analysis module.

## Limitations and safeguards

This is a single catalogue snapshot (2026-12-08) combined with last completed daily prices available before that snapshot. It is not a live quote, historical rule series, order-book/depth estimate, or proof of execution. Quote denominations are not FX-converted. Current-active survivorship, incomplete historical delisting coverage, and the undocumented completeness of the one-response catalogue remain unresolved. Keep `source_acceptance` and `historical_universe_acceptance` as `NOT_ESTABLISHED`. No validated/promotable trading alpha is established.

No new market-data requests, workflows/dispatches, future capture, paper/mock/live trading, capital, credentials, proxy/VPN/IP rotation, schedules/cron or external automation changes. Do not access the separate protected 256-contract panel or candle indices 584–730.
