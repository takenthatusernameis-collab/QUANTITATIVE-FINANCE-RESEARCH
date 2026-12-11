# Category × quote-group notional concentration → forward realized variance

**Disposition: TEST_COMPLETED_INCONCLUSIVE**  
**Claim class: forecast diagnostic only; not trading alpha.**  
**Run date:** 2026-12-11

## Design

Question: does within-group concentration of daily traded amount predict the next five sessions' group realized variance beyond trailing group RV20?

Signal: daily HHI, sum of squared member shares of daily amount, within each explicit MEXC category × quote-denomination group. Category classification uses the same repository helper fields: underlyingType, underlyingSubType, category, conceptPlate, assetClass, displayNameEn and baseCoinName; unknowns remain unclassified. No currencies are pooled. Target: mean across forward-complete group members of the sum of their next five consecutive daily squared close-to-close log returns. Baseline: group mean trailing-20-session realized variance; all 20 return intervals require 21 consecutive daily closes, and missing dates are never bridged. The augmented model adds log HHI to log baseline and group fixed effects.

A group-date requires at least 10 signal-ready members, at least 10 forward-complete target members, and at least 80% target coverage of the signal-ready group. HHI is computed independently of future target availability. Five decision sessions are purged at the train/OOS boundary. Training decision dates end 2023-12-26; OOS is 2024-01-01 through 2026-12-03. Model fitting and retransformation smearing use training only. Primary metric is date-first equally weighted group QLIKE. Uncertainty uses 5,000 circular seven-date moving-block bootstrap replications (seed 20261211). The freeze occurred in-session and is exploratory/non-confirmatory.

## Source and universe

Only existing Actions run 48133793141 / artifact 16212166674 was used. ZIP SHA-256 `eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de`; ZIP CRC passed. The pinned catalogue has 1,180 records; the exact Trend Quality rule selected 1,167 active cross-margin perpetuals. All identities were retained: crypto 776, equity 162, commodity 22, FX 6 and unclassified 201. Quote denominations: USDT 1,095, USDC 41, USD1 21, USD 10. The archive has 619,271 candle rows across 1,165 symbols with rows; two eligible symbol files contain no usable candle rows.

Thirteen category × quote groups were represented. Seven attained at least ten model-ready members on at least one date: commodity|USDT, crypto|USD, crypto|USD1, crypto|USDC, crypto|USDT, equity|USDT and unclassified|USDT. There were 5,552 ready group-dates. Only crypto|USDT and unclassified|USDT had both training and OOS group-date support. Training: 1,476 group-dates over 1,070 dates. OOS: 2,136 group-dates over 1,068 dates. The OOS inference is materially narrower than the full eligible catalogue.

## Results

| Measure | Baseline | Augmented |
|---|---:|---:|
| Mean date-first group QLIKE | 0.14545690 | 0.14600623 |

Augmented-minus-baseline loss was +0.00054933, a 0.378% deterioration. The 95% circular seven-date block interval was [-0.00943972, +0.01049643], crossing zero. The training log-HHI coefficient was -0.255518 (p=1.65e-16), opposite the preregistered positive fragility prediction.

**Disposition: TEST_COMPLETED_INCONCLUSIVE.** The frozen advance criterion was not met; uncertainty does not establish a definitive OOS deterioration either. Do not tune, re-window, normalize HHI after outcomes, or reopen this specification.

## Limitations

- Current-catalogue survivor cohort; historical listing/delisting membership is not established.
- The category classifier uses the repository's explicit metadata fields; unknowns remain unclassified.
- Amount remains in native quote denomination; no USD notional is claimed.
- Only crypto|USDT and unclassified|USDT contribute OOS.
- Daily candles cannot establish intraday execution, spread, depth, aggressor flow or causality.
- The in-session freeze is exploratory, not confirmatory.
- Source and historical-universe acceptance remain NOT_ESTABLISHED.

No new MEXC requests, workflow changes/dispatches, future capture, paper/mock trading, live trading, capital deployment, credentials or automation changes occurred. No protected separate 256-panel indices 584–730 were accessed.

## Reproduction

The archived analysis uses Python with pandas, NumPy and statsmodels and verifies the exact ZIP SHA-256 and ZIP CRC. Two local executions produced byte-identical local runner output JSON (SHA-256 `eabb5c55389416e60a59f0fcd004b2c8f14d734f8393c2b00d854c9e45bb8f12`) and OOS date-series CSV (SHA-256 `035e10d676bc46f67eb331a026b762acc6d9062bff7944f9c6a59760e43f1d85`). The date-series CSV was retained in the execution workspace and its hash recorded, but was not committed separately; results.json is the committed curated summary.

**No validated/promotable trading alpha is established.**