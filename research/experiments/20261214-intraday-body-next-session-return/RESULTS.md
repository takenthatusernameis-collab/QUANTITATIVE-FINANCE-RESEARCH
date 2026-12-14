# Results — intraday body → next-session body return

**Disposition: TEST_COMPLETED_INCONCLUSIVE (exploratory forecast only).**

## Source integrity
- Archive run 48133793141 / artifact 16212166674.
- SHA-256 `eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de`; ZIP CRC PASS.
- Raw catalogue 1,180; exact active cross-margin predicate 1,167.
- All 1,167 candle and 1,167 funding member hashes were rechecked; 619,271 candle rows reconciled. Funding is not used in this experiment.
- All categories and quote/settlement denominations remain in membership. Six quarantined OHLC rows and two zero-candle symbols were preserved.

## Frozen test and sample
The test asks whether the prior daily open-to-close body return adds information about the next daily open-to-close body return beyond the prior close-to-close return. A per-symbol fixed-effect baseline is compared with the same model plus lagged body return. Training target dates end 2024-12-31; OOS target dates run 2025-01-01 through 2026-12-07. Gaps are not bridged.

- Model-ready symbols: 245, all raw typeLabel 0; quoteCoin USDT 243 and USD 2.
- Training observations: 192,883.
- OOS observations: 172,970 across 706 dates.
- The other 922 eligible instruments remain in cohort accounting but do not meet the frozen 100-training-observation readiness rule for this fixed-effect design.

## Primary result
| Metric | Baseline | Augmented |
|---|---:|---:|
| Date-first OOS MSE | 0.002988147156 | 0.002988146685 |

Augmented-minus-baseline MSE: **−4.7141e−10** (a negligible 0.000016% reduction relative to baseline). The fitted incremental body coefficient is positive (+7.3607 in raw units), but the improvement is extremely small.

The 5,000-draw circular seven-date bootstrap 95% interval for date-level augmented-minus-baseline MSE is **[−1.1398e−9, +1.9295e−10]**, crossing zero.

**Disposition: TEST_COMPLETED_INCONCLUSIVE.** The direction is consistent with the frozen hypothesis, but the improvement is economically and statistically unresolved. Do not tune, reverse or re-window this specification.

## Independent reproduction
A separate raw-archive reconstruction independently reverified the 1,167-member catalogue predicate and candle hashes, rebuilt the 245-symbol panel, fitted the fixed-effect models on training data only, and reproduced both date-first OOS MSEs and the seven-date bootstrap interval. See [INDEPENDENT_REPRODUCTION.md](INDEPENDENT_REPRODUCTION.md). The reproduction confirms the same inconclusive disposition.

## Claim boundary and limitations
This is a coarse daily-session decomposition, not actual signed order flow, intraday price discovery, a causal result or trading alpha. Only 245 symbols had sufficient training support, all from raw typeLabel 0; the result cannot be generalized to the complete 1,167-member cohort. Source acceptance and historical-universe acceptance remain NOT_ESTABLISHED. No validated/promotable trading alpha is established.

The separate idiosyncratic-volatility portfolio audit still has an unresolved typeLabel 2 sleeve discrepancy. Issue #126 remains open, and the offline research-state validator has not been run. Successor issue #128 owns those remaining gates.
