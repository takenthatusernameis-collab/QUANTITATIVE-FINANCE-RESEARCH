# Synthetic-spread cash-overlay results

**Disposition: NO OVERLAY PASSED TRAINING SELECTION.**

## Design

Six pre-registered indicators were tested across eight training-ranked Sortino portfolio configurations and twelve rebalance cadences (96 paired baseline cells). The 2,304-row overlay panel covers six indicators, 96 cells, and 0/8/13/20 bp one-way overlay-switch cost assumptions.

Training: 2022-01-04 to 2024-12-31. Chronological OOS: first return 2025-01-03 to 2026-12-08. The OOS period had already been inspected for the underlying portfolio strategies, so it is OOS for this new overlay-selection process but is not a pristine holdout.

## Training-only selection

| Indicator | Median training Δ Sortino | Median drawdown improvement | Rebound capture | Positive parameter-pair clusters |
|---|---:|---:|---:|---:|
| EMA 12/26 | -1.3064 | +0.0237 | 70.7% | 1/8 |
| SMA 20/50 hysteresis | -1.2181 | +0.0932 | 67.2% | 2/8 |
| ROC 20/5 | -1.5785 | -0.0248 | 60.4% | 2/8 |
| RSI 14 (40/55) | -1.3016 | +0.0226 | 66.2% | 1/8 |
| 50-day drawdown / SMA20 | -1.6006 | +0.0686 | 59.9% | 0/8 |
| Downside volatility 90/75 | -1.1736 | 0.0000 | 81.1% | 1/8 |

Every candidate had a negative median training Sortino delta. None met the frozen training selection rule; no indicator was selected for OOS promotion.

## OOS descriptive check

At 13 bp per one-way overlay switch, all six indicators had negative median paired Sortino deltas. Only 65/96 cells had finite Sortino for both baseline and overlay; the other 31 baseline cells exhausted NAV. Depending on the indicator, the overlay rescued 8–14 of those 31 cells, but 17–23 cells still exhausted NAV.

Paired 20-day circular moving-block bootstrap (1,000 replicates), using the eight parameter-pair clusters:

| Indicator | Median cluster Δ Sortino | 95% interval |
|---|---:|---:|
| EMA 12/26 | -0.1372 | [-0.9348, 0.2738] |
| SMA 20/50 hysteresis | -0.1639 | [-0.9099, 0.2021] |
| ROC 20/5 | -0.2512 | [-1.3170, 0.3421] |
| RSI 14 (40/55) | -0.1951 | [-1.1113, 0.3869] |
| 50-day drawdown / SMA20 | -0.3217 | [-1.1866, 0.0522] |
| Downside volatility 90/75 | -0.2428 | [-0.8298, -0.0091] |

The paired cluster-median Sortino delta was negative for every indicator at each of 0, 8, 13 and 20 bp switching costs. Thus the negative result is not explained only by the assumed overlay transaction cost. Drawdown sometimes improved, but rebound capture was usually too low to preserve Sortino.

## Interpretation

The tested rules can reduce exposure and rescue some paths from NAV exhaustion, but the drawdown relief came with too much missed positive spread performance. No cash overlay is supported for promotion by this experiment. Base scheduled pair-reselection and intrablock rebalance costs are not fully modeled; source acceptance and historical-universe completeness remain NOT_ESTABLISHED. This is not a claim of executable alpha.