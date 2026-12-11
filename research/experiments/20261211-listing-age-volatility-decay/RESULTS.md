# Results — MEXC contract-age volatility decay

**Disposition: TEST_COMPLETED_ADVANCE (exploratory event study only; not trading alpha).**

## Input and cohort
- Pinned archive SHA-256 verified: `eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de`.
- ZIP CRC test passed.
- Raw MEXC contract catalogue: 1,180 perpetual records.
- Exact active cross-margin predicate selected 1,167 contracts; all categories and quote denominations retained.
- 870/1,167 had nonzero openingTime; 297 had zero/unknown openingTime.
- 791 contracts had 15 consecutive post-opening daily bars; 79 of the known-opening-time contracts lacked the full window.
- No missing candle file, OHLC invariant failure or zero-window variance occurred in the event sample.

## Frozen result
| Statistic | Result |
|---|---:|
| Event contracts | 791 |
| Mean log early/later RV ratio | +0.241130 |
| Median log ratio | +0.279031 |
| Geometric mean early/later RV ratio | 1.2727x |
| Median early/later RV ratio | 1.3218x |
| Positive ratios | 473 / 791 (59.80%) |
| Negative ratios | 318 / 791 |
| 95% bootstrap CI for mean log ratio | [0.158074, 0.323959] |
| Ratio-scale 95% CI | [1.1713x, 1.3826x] |
| One-sided bootstrap p-value floor | 0.000100 |
| One-sided sign-test p-value | 1.98e-8 |

The first seven post-opening daily returns had higher realized variance than the next seven on average. The mean log ratio implies a geometric mean early/later RV ratio of approximately 1.273.

## Composition (descriptive only)
TypeLabel × quote counts: 0|USDT 404; 2|USDT 320; 0|USDC 31; 0|USD1 15; 0|USD 8; 2|USDC 4; 2|USD1 4; 4|USDT 2; 4|USD1 2; 3|USDC 1. Numeric typeLabel values are preserved as supplied; no unsupported label interpretation or subgroup inference is made.

## Interpretation and limitations
This is a survivor-conditioned event-time volatility comparison. The current active contract cohort omits contracts no longer active at the snapshot, so survivorship/selection bias may materially affect the result. A current catalogue openingTime field is not a complete historical listing/delisting archive. It is not a causal estimate, forecast alpha or executable strategy. Source acceptance and historical-universe acceptance remain NOT_ESTABLISHED. No validated/promotable trading alpha is established.

The test used only the pinned MEXC archive. No new market-data request, workflow, schedule change, trading or protected 256-panel index access occurred. See PLAN.md, analyze.py and INDEPENDENT_AUDIT.md.