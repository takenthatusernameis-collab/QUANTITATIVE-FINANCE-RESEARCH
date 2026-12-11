# Category × quote-group notional concentration → forward realized variance

**Disposition: TEST_COMPLETED_INCONCLUSIVE**  
**Claim class: forecast diagnostic only; not trading alpha.**  
**Run date:** 2026-12-11

## Frozen question and comparison

Does within-group concentration of daily traded amount predict the next five sessions' group realized variance beyond the group's trailing-20-session variance?

The preferred mechanism was that concentration of activity into fewer instruments within a comparable MEXC category × quote denomination could signal fragility. The alternative shortlisted formulation pooled category groups across quote denominations; it was rejected before outcome calculation because MEXC amount is denomination-specific and no common-numeraire conversion is established. The chosen design retained separate category × quote groups.

Signal: daily HHI, sum of squared member shares of daily amount, computed from all point-in-time signal-ready members in the category × quote group. No currencies are pooled. The target is the mean across forward-complete group members of the sum of their next five consecutive daily squared close-to-close log returns. The baseline is the corresponding group mean trailing-20-session realized variance; all 20 return intervals must be supported by 21 consecutive daily closes, and missing dates are never bridged. The augmented model adds log HHI to log baseline and group fixed effects.

A group-date requires at least 10 signal-ready members, at least 10 forward-complete target members, and at least 80% target coverage of the signal-ready group. HHI is computed before and independently of forward target availability. Five decision sessions are purged at the train/OOS boundary. Training decision dates end 2023-12-26; OOS is 2024-01-01 through 2026-12-03. Model fitting and retransformation smearing use training only. Primary metric is date-first, equally weighted group QLIKE. Uncertainty uses 5,000 circular seven-date moving-block bootstrap replications (seed 20261211).

The freeze occurred during this session, before calculating the target/model outcomes. It is exploratory and non-confirmatory.

## Source and universe

Only existing Actions run 48133793141 / artifact 16212166674 was used. ZIP SHA-256 `eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de`; ZIP CRC passed. The pinned catalogue has 1,180 records; the exact Trend Quality rule selected 1,167 active cross-margin perpetuals. All 1,167 identities were retained in the universe ledger, including crypto 775, equity 162, commodity 21, FX 6 and unclassified 203. Quote denominations: USDT 1,095, USDC 41, USD1 21, USD 10. The archive has 619,271 candle rows across 1,165 symbols with rows; two eligible symbol files contain no usable candle rows.

Thirteen category × quote groups were represented. Seven attained at least ten model-ready members on at least one date: commodity|USDT, crypto|USD, crypto|USD1, crypto|USDC, crypto|USDT, equity|USDT, unclassified|USDT. The 5,496 ready group-dates were not evenly distributed. Only crypto|USDT and unclassified|USDT had both training and OOS group-date support. Training: 1,476 group-dates over 1,070 dates. OOS: 2,136 group-dates over 1,068 dates. Thus the OOS inference is materially narrower than the full eligible MEXC catalogue and does not establish effects for equity, commodity, FX or non-USDT groups.

## Results

| Measure | Baseline | Augmented |
|---|---:|---:|
| Mean date-first group QLIKE | 0.14679492 | 0.14718438 |

Augmented-minus-baseline loss was +0.00038946, a 0.265% deterioration. The 95% circular seven-date block interval was [-0.00975028, +0.01039564], crossing zero. The training log-HHI coefficient was -0.255799 (p=1.54e-16), opposite the preregistered positive fragility prediction. Despite that in-sample association, the OOS augmented model did not improve mean QLIKE.

**Disposition: TEST_COMPLETED_INCONCLUSIVE.** The frozen advance criterion was not met; the uncertainty interval does not establish a definitive OOS deterioration either. Do not tune, re-window, normalize HHI after seeing outcomes, or reopen this specification.

## Interpretation and limitations

- The result is a forecast-loss comparison, not portfolio return, realized strategy alpha, causality or evidence of executable trading.
- Current-catalogue survivor selection remains; historical listing/delisting membership is not established.
- The category classifier uses MEXC's descriptive typeLabel/conceptPlate fields and preserves unknowns as unclassified.
- Amount is kept in its native quote denomination. No USD notional is claimed and no cross-quote aggregation occurs.
- The two OOS groups are crypto|USDT and unclassified|USDT only. This is a severe breadth limitation.
- Daily candles cannot establish intraday execution, spread, depth, aggressor flow or the causal mechanism.
- The analysis freeze occurred in-session; the result is exploratory, not confirmatory.
- Source acceptance and historical-universe acceptance remain NOT_ESTABLISHED.

No new MEXC requests, workflow changes/dispatches, future capture, paper/mock trading, live trading, capital deployment, credentials or automation changes occurred. No protected separate 256-panel indices 584–730 were accessed.

## Reproduction

The archived analysis used Python with pandas, NumPy and statsmodels. It verifies the exact ZIP SHA-256 and ZIP CRC before parsing. Two executions produced byte-identical result JSON (SHA-256 `d20173dea3fcebb9c48cc482c4ec6f0e6af16db36e32e3df490a7ad49854dad5`) and OOS date-series CSV (SHA-256 `bf3df27d4c3c2c01f05c40046a4b0be8223677b5ba0a93e48f39f9f8f82fbaf3`).

**No validated/promotable trading alpha is established.**