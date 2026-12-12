# Results — contract age / maturation → forward RV

**Disposition: TEST_COMPLETED_INCONCLUSIVE (forecast-only).**

Pinned archive SHA-256 verified exactly: `eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de`.

The official snapshot yielded 1,167 active cross-margin perpetuals under the exact predicate. 303 symbols had openingTime and at least 300 validated daily bars and entered this model-specific panel; all categories and quote/settlement denominations were retained. Panel: 144,748 rows, 765 dates, 30 October 2024–3 December 2026. Training: 73,543 rows / 530 dates through 12 April 2026. Five-date purge. OOS: 69,690 rows / 230 dates from 18 April 2026.

| Metric | Baseline | Age augmented |
|---|---:|---:|
| OOS demeaned-log-RV MSE | 1.6147584933 | 1.6144245369 |

Relative MSE reduction: 0.02068%. Fitted log-age coefficient: +0.0436287, opposite the preregistered negative direction. Date-first paired loss difference (augmented minus baseline): −0.0003339564. 95% circular seven-date block interval (5,000 replicates): [−0.00176091, +0.00106326], crosses zero.

The tiny point improvement is not robust and the coefficient contradicts the directional prediction. The frozen decision is INCONCLUSIVE, not advance and not definitive economic rejection. Current-catalogue survivor and openingTime coverage limitations apply. No causal inference or trading alpha is established.
