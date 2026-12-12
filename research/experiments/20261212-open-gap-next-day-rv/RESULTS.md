# UTC daily open-gap shock → next-day realized variance

**Disposition: TEST_COMPLETED_REJECT.** Adding absolute UTC daily open/previous-close gap worsened chronological OOS QLIKE; the 95% seven-date block interval for augmented-minus-baseline loss was strictly positive. Forecast diagnostic only; not trading alpha.

## Data integrity and cohort
- Exact source: MEXC run 48133793141 / artifact 16212166674.
- ZIP SHA-256: eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de; ZIP CRC passed.
- Raw catalogue: 1,180 records; exact active cross-margin predicate selected 1,167.
- Membership: 776 crypto, 162 equity, 22 commodity, 6 FX, 201 unclassified.
- All quote denominations retained: USD, USD1, USDC, USDT.
- 1,145 contracts produced usable paired observations; 22 had no qualifying continuous sample under the frozen 10-day-history/consecutive-day requirement. No membership filter was applied.
- Paired rows: 602,189; development: 209,462; OOS: 392,408 across 648 dates.
- Development: 2021-01-11 to 2025-02-26. OOS: 2025-02-28 to 2026-12-07. One predictor date purged.

## Results
| Measure | Baseline | Gap-augmented |
|---|---:|---:|
| Mean date-first OOS QLIKE | -4.78240837 | -4.78221808 |

- Augmented-minus-baseline: **+0.0001902842** (worse; +0.00398% relative to absolute baseline loss).
- 95% circular seven-date block interval: **[+0.0000737866, +0.0003350636]**.
- 5,000 replications; seed 20261212.
- Development model gap coefficient: +91.44497, but the predictor was almost absent in development.
- Nonzero gaps: **14 / 209,462 development rows (0.00668%)** versus **1,037 / 392,408 OOS rows (0.26427%)**. This severe prevalence shift undermines transportability.
- Across the paired panel, 99.8255% of gap observations were exactly zero.

## Category readiness (OOS)
All categories remained in cohort membership. OOS contributors: crypto 776 symbols / 274,970 observations; unclassified 201 / 100,275; equity 140 / 6,820; commodity 22 / 6,972; FX 6 / 3,371. Quote coverage: USD 10, USD1 21, USDC 41, USDT 1,073 symbols. These are model-ready contributors, not a new universe definition.

## Interpretation
The augmented forecast is worse and the uncertainty interval excludes zero in the wrong direction. The open-gap feature is almost always exactly zero in development and becomes materially more frequent OOS (about 39.5 times the development prevalence). This is not a credible stable predictive mechanism in this daily MEXC panel. Reject this frozen specification; do not tune, re-window, or reinterpret the gap feature as trading alpha.

## Limitations
Daily UTC candle opens often equal the prior close, so this field may not encode a distinct market-open information event for 24/7 perpetuals. The sample is conditioned on today's active catalogue and available history. Historical delistings and point-in-time universe membership are not established. Source acceptance and historical-universe acceptance remain NOT_ESTABLISHED. The in-session design is exploratory. No strategy, costs, or realized portfolio alpha was tested.

Independent NumPy least-squares reconstruction and the 5,000-draw block bootstrap match the primary calculation to floating-point precision; see INDEPENDENT_AUDIT.md.
