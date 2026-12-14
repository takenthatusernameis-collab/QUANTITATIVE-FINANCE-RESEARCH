# Results — MEXC idiosyncratic-volatility long/short validation

**Disposition: TEST_COMPLETED_INCONCLUSIVE.**  
The pre-outcome portfolio design was committed first at [PREREGISTRATION.md](PREREGISTRATION.md) (commit `b65ee94`), before calculating portfolio outcomes.

## Source integrity

- MEXC acquisition run 48133793141 / artifact 16212166674.
- Archive SHA-256: `eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de`; ZIP CRC PASS.
- Exact catalogue 1,180; active cross-margin perpetual cohort 1,167.
- Verified all 1,167 candle and all 1,167 funding member-file hashes.
- 619,271 candle rows and 1,808,234 funding rows.
- Funding manifest: all 1,180 symbols' returned pages/counts reconciled. This does not cure symbol-specific left-censoring of the retained funding history.
- All categories, quote and settlement denominations remain in cohort accounting. Two zero-candle symbols and six quarantined OHLCV rows were not repaired or silently removed.

## Sleeve readiness

Only two raw `typeLabel × quoteCoin × settleCoin` sleeves met the frozen 40-name catalogue minimum:

| Sleeve | Catalogue names | Eligible 5-day blocks | Median names/block |
|---|---:|---:|---:|
| 0 / USDT / USDT | 697 | 106 | 476.5 |
| 2 / USDT / USDT | 396 | 52 | 117.9 |

All other sleeves remained recorded but below the minimum: 0/USDC/USDC (36), 0/USD1/USD1 (15), and all remaining sleeves (1–4 names).

The second sleeve is only eligible from 17 March 2026 under the frozen signal and path-completeness rules. The combined equal-sleeve estimate therefore uses the 52 dates common to both sleeves (17 March–27 November 2026), not an index-aligned or pooled-notional series.

## Primary results — no-funding net of frozen fee/slippage

The portfolio is 1x long low idiosyncratic volatility and 1x short high idiosyncratic volatility, equal-weighted, 2x gross. Each five-session round trip charges 13 bp per traded notional on 2x entry and 2x exit turnover: 52 bp of NAV per block. This is a conservative scenario, not a verified historical fee schedule or order-book execution estimate.

| Sleeve | Mean gross/block | Fee + slippage | Mean net/block | 95% 2-block bootstrap interval |
|---|---:|---:|---:|---:|
| 0/USDT/USDT | −0.7397% | −0.5200% | **−1.2597%** | [−1.8363%, −0.6700%] |
| 2/USDT/USDT | +0.1760% | −0.5200% | **−0.3440%** | [−1.4033%, +0.7837%] |
| Equal-sleeve common dates | — | — | **−0.7876%** | [−1.6343%, +0.1207%] |

The first sleeve's interval is wholly negative. The second sleeve is negative on average but imprecise. The combined mean is negative, but its upper interval remains above zero; under the frozen decision rule the combined result is **INCONCLUSIVE**, not REJECT or ADVANCE.

## Funding sensitivity

Funding pages and member hashes reconcile, and selected positions in the evaluated blocks had a first reported settlement no later than entry. Funding event cash flows use the frozen sign convention (positive rate: long pays, short receives) and fixed entry notional because intraday settlement mark prices are not present in the daily panel. Event coverage averaged 100.0% of selected positions in sleeve 0/USDT/USDT and 99.12% in sleeve 2/USDT/USDT. The funding-adjusted observed-event sensitivity reduced the combined common-date mean to −0.8013% per block (95% interval [−1.6912%, +0.0535%]). This remains a sensitivity, not fully certified net P&L: funding history is left-censored at symbol-specific first settlement, and intrainterval notional is approximated.

## Benchmarks and diagnostics

| Sleeve | Long leg price return | Short-leg contribution | Long-only gross benchmark | Random zero-net gross benchmark |
|---|---:|---:|---:|---:|
| 0/USDT/USDT | −0.5233% | −0.2164% | −0.1549% | −0.3861% |
| 2/USDT/USDT | +0.2500% | −0.0740% | +0.1681% | +0.1052% |

The long-only benchmark's net-of-same-cost means were −0.4149% and −0.0919% respectively; deterministic random zero-net benchmark net means were −0.9061% and −0.4148%. The signal portfolio's mean net results were worse than both long-only net benchmarks in both sleeves.

Additional primary diagnostics (no-funding net series):
- Sleeve 0: 106 blocks; win rate 29.25%; profit factor 0.336; annualized five-session Sharpe −3.50; Sortino −3.70; compounded max drawdown −77.09%; gross turnover 4.0x per block.
- Sleeve 2: 52 blocks; win rate 42.31%; profit factor 0.810; annualized five-session Sharpe −0.73; Sortino −1.00; compounded max drawdown −32.15%; gross turnover 4.0x per block.
- Mean beta to same-sleeve equal-weight cohort: +0.070 (sleeve 0) and −0.987 (sleeve 2). The second sleeve is not market-neutral in realized returns despite zero net notional at formation.

Cost sensitivity on common dates, with observed funding sensitivity: 0 bp/side −0.2813%; 5 bp −0.4813%; 10 bp −0.6813%; 13 bp −0.8013%; 20 bp −1.0813% per five-session block. Even zero trading cost does not make the combined observed-funding sensitivity positive.

## Task deviations and limitations

The successor task described a common portfolio window beginning 2025-01-01. The pre-outcome freeze instead began 2025-06-20 because the retained funding archive is left-censored: the earliest funding event in the full catalogue is 2025-06-17, while symbol-specific first settlements vary later. This change was made before portfolio outcomes were calculated, but it is a deviation from the task's stated window and limits representativeness. A no-funding return series from 2025-01-01 was not calculated; do not infer that the present estimates cover that earlier period. The pre-outcome MDE was not estimated because no outcome-blind pilot standard deviation for the portfolio block spread was available.

## Limitations and disposition

- This is a current-active survivor cohort, not a point-in-time historical listing/delisting universe. Source and historical-universe acceptance remain NOT_ESTABLISHED.
- Only the two USDT/USDT sleeves were eligible; no incompatible quote/settlement NAVs were combined.
- Funding cash-flow conversion is approximate fixed-entry-notional accounting; no intraday settlement mark is available.
- 13 bp/side is a frozen cost scenario; historical fee schedules, depth, spread and market impact are not established.
- The combined uncertainty interval crosses zero and the combined mean is negative. **TEST_COMPLETED_INCONCLUSIVE** under the frozen rule. Do not tune or reopen the signal.
- No validated/promotable trading alpha is established.

The primary calculation is locally reproducible from the pinned archive and committed pre-outcome freeze. A materially independent raw-to-portfolio reproduction and the repository offline-state validator remain outstanding; issue #126 is therefore not closed.


The full daily holdings/portfolio output and primary analysis runner remain in the execution workspace and have not yet been committed as a complete reproducibility bundle. The committed independent audit script requires the daily holdings JSON as an input. These persistence and full signal/ranking reproduction gaps are assigned to issue #127; issue #126 remains open.
