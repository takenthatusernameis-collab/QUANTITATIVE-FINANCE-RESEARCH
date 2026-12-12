# Wick-rejection asymmetry → five-session forward realized-return skewness

**Disposition:** TEST_COMPLETED_REJECT (forecast diagnostic only).  
**Frozen mechanism:** asymmetric rejection in the prior daily candle's upper versus lower shadow may proxy one-sided failed price discovery and predict the sign/asymmetry of the next five daily close-to-close returns.

## Pre-outcome design record

The design was fixed in the analysis session before the primary outcome calculation. The runnable primary script was created at 2026-12-12 14:36:30 UTC (SHA-256 `04586dd50d05623e455aa76273d833e7109145fc63e7851ac17b4ce867c2430a`) before it was executed. This design file was committed after the run, so the repository does not provide a pre-outcome Git commit timestamp; treat the result as exploratory, not confirmatory.

- **Feature at close t:** wick imbalance = ((H − max(O,C)) − (min(O,C) − L)) / (H − L). It is bounded in [-1,1]. Positive values mean a longer upper shadow; negative values mean a longer lower shadow. It is not a buy/sell order-flow measure.
- **Target:** sample skewness of the next five strictly consecutive daily close-to-close log returns, t+1…t+5.
- **Baseline:** per-symbol OLS with intercept and trailing 22-return sample skewness available through t.
- **Augmented:** same baseline plus wick imbalance standardized using that symbol's training-only mean and population standard deviation.
- **Training:** signal dates 2021-01-22 through 2023-12-26 UTC.
- **Exploratory OOS:** signal dates 2024-01-01 through 2026-12-03 UTC; all five target returns end no later than 2026-12-08.
- **Readiness:** at least 100 complete training observations and 20 complete OOS observations per symbol; full-rank OLS required.
- **Primary metric:** date-first mean squared error (MSE): first average squared error across symbols within each UTC date, then average across dates.
- **Uncertainty:** paired circular moving-block bootstrap over the 1,068 OOS dates, block length seven, 5,000 draws, seed 20261212.
- **Decision:** REJECT if augmented-minus-baseline MSE is positive and its 95% interval is wholly above zero; ADVANCE if negative and wholly below zero; otherwise INCONCLUSIVE.
- **Missingness:** exact daily adjacency only; no forward-fill, interpolation, gap bridging or price repair. Six source-quarantined OHLCV rows are excluded by their exact timestamps.

## Candidate screen

| Candidate | Plausibility | Distinctness | Point-in-time | Breadth | OOS feasibility | Materiality | Total |
|---|---:|---:|---:|---:|---:|---:|---:|
| Wick-rejection imbalance → forward 5-return skewness | 2 | 1 | 2 | 2 | 2 | 1 | **10/12** |
| Volume-return elasticity → forward variance | 2 | 0 | 2 | 2 | 2 | 1 | 9/12; overlaps Amihud/turnover-surprise exclusions |
| Gap continuation/reversal | 1 | 0 | 2 | 2 | 2 | 1 | 8/12; overlaps open-gap and reversal exclusions |

The wick mechanism is not novel. Existing studies examine upper/lower candle shadows and return/volatility forecasting; this test is a bounded MEXC cross-margin replication with a distinct five-return skewness target. It is not a trading-rule test.

## Data

MEXC run 48133793141, artifact 16212166674, archive SHA-256 `eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de`. The 1,180-record raw perpetual catalogue yields exactly 1,167 instruments under the Trend Quality predicate: futureType=1, positionOpenType in {2,3}, state=0, apiAllowed not false, non-empty symbol. All 1,167 remain the research cohort; 160 satisfy model readiness. Source and historical-universe acceptance remain NOT_ESTABLISHED.
