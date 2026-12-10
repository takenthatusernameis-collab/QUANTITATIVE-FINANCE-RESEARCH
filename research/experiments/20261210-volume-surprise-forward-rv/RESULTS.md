# Turnover surprise and forward realized variance — 2026-12-10

**Disposition: `TEST_COMPLETED_ADVANCE`**  
**Claim:** abnormal quote-turnover surprise improved five-day realized-variance forecasts beyond trailing realized variance in this exploratory historical survivor-cohort panel. This is not a trading-return result.

## Frozen hypothesis and data

The frozen plan is in [`PLAN.md`](PLAN.md). The test asks whether a daily quote-turnover shock at (t), measured against that instrument's prior 20-day median, adds information about realized variance over (t+1) through (t+5), conditional on the instrument's trailing 20-day realized variance.

The exact input was the committed broad MEXC cross-margin panel:

- Candle panel SHA-256: `5c468688311fa8866500e21ca235f864fa5aa9fcebbea919837668470e3e45e3`
- Catalogue: 1,167 active cross-margin perpetuals selected with the copied Trend Quality rule.
- The dataset preserves all categories, quote/settlement assets and ragged history. Model-readiness is decided only inside this experiment.
- **No observation on or after 2024-12-07 was used.** Training decision dates are 2021-02-01 to 2022-12-31. OOS decisions are 2023-01-01 to 2024-12-01; the latest five-day target ends 2024-12-06. Thus this test does not use the subsequent period of the old frozen 256-contract study.

For each instrument, the feature is (log(Amount_t / Median(Amount_{t-20:t-1}))). The target is the sum of the next five squared daily close-to-close log returns. The baseline uses (log(RV20)). Both models use instrument fixed intercepts, are estimated only in the training window, and forecast the same paired OOS observations. Evaluation is mean QLIKE, first averaged across symbols per decision date, then equally across dates. Uncertainty uses 2,000 moving-block bootstrap draws of four consecutive OOS decision dates, preserving the full cross-section within each date.

The executable, standard-library-only reproduction script is [`analyze.py`](analyze.py). It verifies the panel hash from the dataset manifest, stops using candle rows after 2024-12-06, and writes the machine-readable output in [`results.json`](results.json). No network requests are made.

## Results

| Measure | Result |
|---|---:|
| Candidate symbols with at least one usable 26-bar sample before the training minimum | 265 |
| Symbols meeting the frozen minimum of 20 training observations | 101 |
| Training observations | 10,716 |
| Training decision dates | 139 |
| OOS symbols | 101 |
| OOS observations | 14,241 |
| OOS decision dates | 141 |
| Baseline mean date-level QLIKE | 0.660042 |
| Augmented mean date-level QLIKE | **0.643887** |
| Difference (augmented − baseline) | **−0.016155** |
| 95% moving-block bootstrap interval for difference | **[−0.024041, −0.008359]** |
| Training coefficient on turnover surprise | **+0.190998** |

The augmented model's mean date-level QLIKE was about **2.45% lower** than the baseline. The turnover-surprise coefficient was positive, and the full 95% moving-block interval for the OOS loss difference was below zero. Both frozen advance criteria were met.

Within the OOS sample, 92 crypto symbols contributed 12,972 observations and 9 unclassified symbols contributed 1,269. No equity, commodity or FX instruments met the historical training-history requirement in this pre-2024-12-07 sample. This is a limitation of the result, not an asset-category exclusion from the broader research universe.

## Interpretation and limitations

- The outcome supports advancing this *forecasting question* to a separately specified validation, not declaring a profitable strategy or causal relationship.
- The sample is selected from a **current-catalogue survivor cohort**. It is not a point-in-time historical universe and is subject to survivorship/selection limitations.
- The result is driven by 101 instruments with sufficient earlier history; it does not demonstrate the same effect for recently listed contracts or the full 1,167-contract catalogue.
- Turnover surprise is dimensionless and computed within each instrument, so currencies are not pooled as portfolio P&L. No cross-quote NAV or trading returns are calculated.
- This is a forecast diagnostic. No trading fees, slippage or funding costs are modeled because no strategy return is being claimed.
- Funding history was not used as a predictor.
- The old 256-contract inputs and their published results remain unchanged.

## Reproduction

From the repository root, with the committed broad panel available:

```bash
python3 research/experiments/20261210-volume-surprise-forward-rv/analyze.py \
  --data-dir data/mexc/research_universes/20261208-active-cross-margin-all-categories \
  --output research/experiments/20261210-volume-surprise-forward-rv/results.json
```

The script uses Python's standard library only. Its pinned candle input SHA-256 must match the committed panel; otherwise it stops.

## Required next research step

Treat the result as an admitted exploratory forecasting lead, not as a strategy. A subsequent session should test a genuinely distinct follow-up or independently challenge this signal on a separately frozen design, while preserving the standing requirement to run at least one new hypothesis test in every session.


## Independent audit addendum — 2026-12-10

A separate local statsmodels fixed-effects OLS implementation reproduced the baseline and augmented slopes, training residual smearing factors, and OOS mean date-level QLIKE to floating-point precision. A separate moving-block bootstrap using the standard-library RNG and the frozen seed reproduced the committed 95% interval [-0.0240409041, -0.0083589244]. An alternate NumPy RNG implementation produced a slightly different interval, as expected from a different random stream; both intervals are wholly below zero and leave the frozen disposition unchanged.

The committed reproduction script contains a defensive log-forecast bound of [-60, 40]. The independently reconstructed baseline log forecasts ranged from -6.870 to -2.995 and augmented log forecasts from -6.894 to -1.823, so that bound is inactive for every OOS forecast and does not change the frozen model's results. The experiment remains an exploratory forecasting result; source and historical-universe acceptance remain NOT_ESTABLISHED.
