# Preregistration — OFR collateral-rate wedge and future SOFR tail dispersion

**Hypothesis ID:** QFR-2026-11-30-OFR-COLLATERAL-WEDGE-SOFR-DISPERSION-01

**Preregistration frozen (UTC):** 2026-11-30T00:21:35Z

**Timebox start (UTC):** 2026-11-30T00:21:35Z

**Difficulty:** MEDIUM

**Difficulty rationale:** Both official source families have passed a bounded, hash-recorded feasibility screen. The remaining work is a moderate forecasting implementation: exact two-business-day publication alignment, lag-only baseline features, purged chronological splits, reproducible regression and dependence-aware inference. It is more than a small descriptive check but does not require a new data architecture or complex model family.

**Maximum substantive cycles:** 4

**Implementation deadline (UTC):** 2026-12-02T00:21:35Z

**Final research conclusion deadline (UTC):** 2026-12-05T00:21:35Z

**Expiry rule:** The earlier of four substantive cycles or the stated calendar deadline governs. If a valid backtest is not completed by expiry because source identity, execution or implementation remains unresolved, close as INCONCLUSIVE/INFEASIBLE; elapsed time is never a performance NO-GO. Do not extend automatically, reset the clock, alter the frozen specification or reuse the test sample for tuning.

## Question and mechanism

Does the lagged preliminary tri-party agency/GSE-minus-Treasury collateral-rate wedge predict the mean SOFR 99th-minus-1st transaction-rate percentile spread over the next five SOFR effective dates, beyond SOFR's own recent tail-dispersion history?

The proposed mechanism is that a relative funding-cost divergence across collateral classes may reveal repo-market segmentation or funding pressure before that pressure appears in the tails of Treasury-collateral repo transaction rates. The directional prediction is positive: a larger agency/GSE-minus-Treasury rate wedge should be associated with higher subsequent SOFR tail dispersion. This is a predictive association, not a causal claim.

## Novelty boundary

The feature family and repo-market segmentation are not new in isolation. Hu, Pan and Wang document collateral-dependent segmentation in tri-party repo pricing ([Tri-Party Repo Pricing, published online 5 June 2020; journal issue 2021](https://doi.org/10.1017/S0022109019000863)). Federal Reserve research studies dealer balance-sheet constraints and cross-segment repo intermediation spreads ([FEDS Notes, 23 September 2024](https://www.federalreserve.gov/econres/notes/feds-notes/dealer-balance-sheet-constraints-evidence-from-dealer-level-data-across-repo-market-segments-20240923.html)). A Dallas Fed study uses money-market rate dispersion to measure contemporaneous monetary-policy transmission ([16 December 2025](https://www.dallasfed.org/research/economics/2025/1216-sws-transmit)). The distinct test here is the lagged preliminary agency/GSE-versus-Treasury tri-party rate wedge as an incremental predictor of future SOFR percentile-tail dispersion. This is a focused novelty screen, not proof that all related literature has been exhausted.

## Frozen source snapshot

Source acceptance was completed before admission:

- Source-preflight run: [46327506183](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46327506183)
- Source-preflight commit: 352512f03feb00423d95b5c160a2454c0f71aee1
- Manifest: reports/generated/ofr-repo-collateral-wedge-source-preflight/46327506183/preflight.json
- Manifest Git blob SHA: e6fbcc72b235be04cd8d6f99569ac975b93a247c
- OFR agency/GSE preliminary data SHA-256: 5a072372fcb028fa5c7112d9d4fcb83e647350c05b9ffd80b702db4bb8afec98
- OFR Treasury preliminary data SHA-256: 9cdaf21b79afead864f86d7bc80831ca9e518471ce3aea64b1e8ecba183938d3
- NY Fed SOFR data SHA-256: 003066fa686b760573b7e850ffe573dd0c22c89cd9b0786685308f20d3ae3084
- OFR metadata and disclosure-edit hashes are also pinned in the implementation. A live hash mismatch is a source-snapshot failure: do not backtest against a silently changed dataset. Preserve the mismatch and classify the work INCONCLUSIVE/INFEASIBLE pending a new accepted source snapshot and a new preregistration if the source, vintage or sample changes materially.

The accepted snapshot contains 2,155 dates for each preliminary OFR series (2018-04-02 through 2026-11-24), 2,161 SOFR effective-date observations (2018-04-02 through 2026-11-25), two SOFR percentile-missing rows (0.09255%), no OFR null rows, and 2,139 complete forward-only five-day target windows before the additional baseline-history requirement.

Official source documentation:
- [OFR U.S. Repo Markets Data Release](https://www.financialresearch.gov/short-term-funding-monitor/datasets/repo/)
- [OFR data documentation and publication/revision policy](https://www.financialresearch.gov/short-term-funding-monitor/documentation/)
- [OFR tri-party methodology PDF](https://www.financialresearch.gov/data/files/2021-04--Methodology-TPR.pdf)
- [New York Fed SOFR methodology](https://www.newyorkfed.org/markets/reference-rates/sofr)
- [New York Fed reference-rate publication and revision information](https://www.newyorkfed.org/markets/reference-rates/additional-information-about-reference-rates)

## Frozen data and timing rules

1. Use only REPO-TRIV1_AR_AG-P (preliminary tri-party agency/GSE average rate excluding Federal Reserve transactions) and REPO-TRIV1_AR_T-P (preliminary tri-party Treasury average rate excluding Federal Reserve transactions). Do not substitute quarterly final series.
2. Use the exact source snapshot and date bounds accepted by the pinned preflight manifest. The implementation must re-fetch and verify the exact metadata, data and disclosure-edit SHA-256 values before constructing a model dataset. No silent source refresh or data blending is permitted.
3. For each repo observation date r, the feature is the same-day difference agency_GSE_rate minus Treasury_rate, in percentage points. Treat it as available at 15:00 ET on the second subsequent SOFR business/effective-date index, consistent with the accepted preflight alignment.
4. The signal's availability date is the SOFR calendar date at index r_index + 2. The last SOFR observation available at 15:00 ET on that date is the preceding effective-date index r_index + 1, because SOFR is normally published at approximately 08:00 ET on the business day after its value date.
5. The target is the arithmetic mean of SOFR percentPercentile99 minus percentPercentile1 over the five SOFR effective dates immediately after the signal-availability date: calendar indices r_index + 3 through r_index + 7. All five target values must be present. No interpolation or imputation.
6. Baseline predictors, all known by the signal time, are (a) the latest available SOFR tail dispersion, (b) its trailing five-effective-date mean, and (c) its trailing 22-effective-date mean. These windows end at index r_index + 1; the 22 observations must all be present. The candidate model adds only the current repo collateral-rate wedge.
7. Keep observations on the SOFR business/effective-date calendar. Never shift targets to fill a missing date. Exclude only rows whose frozen feature or target windows are incomplete; report the count and dates excluded.

## Frozen model and evaluation

- Fit two ordinary least-squares models with an intercept: baseline features [SOFR lag-1, trailing-5 mean, trailing-22 mean]; augmented features [the same three features, current collateral-rate wedge].
- Standardize each predictor using the training partition's mean and population standard deviation only. Apply those training statistics unchanged to validation and test. Reject constant or rank-deficient designs; do not add regularization or tune model settings.
- Sort eligible rows by signal-availability date. Use chronological 60% train / 20% validation / 20% test boundaries based on the full eligible-row count: b1=floor(0.60*n) and b2=floor(0.80*n). Purge the five observations immediately before each validation/test boundary: train indices [0, b1-5), validation [b1, b2-5), test [b2, n). No shuffle and no random split. Require at least 800 train, 250 validation and 250 test rows.
- Fit once on train only. Do not refit on validation or test and do not select parameters using either partition. Validation is a frozen confirmation gate, not a tuning set.
- Report RMSE and MAE for both models on validation and test. RMSE improvement is (baseline_RMSE - augmented_RMSE) / baseline_RMSE.
- On the test partition, compute paired squared-error improvement baseline_error² minus augmented_error². Estimate its 95% percentile interval with 2,000 moving-block bootstrap replications, block length 20 observations, NumPy seed 20261130. Positive values favor the augmented model.
- Report the augmented model's standardized wedge coefficient. The preregistered directional expectation is strictly positive.
- Frozen support criteria (all must pass): validation RMSE improvement at least 1.0%; test RMSE improvement at least 1.0%; lower bound of the test paired-loss 95% block-bootstrap interval strictly above zero; standardized wedge coefficient strictly positive; and all minimum sample counts satisfied.
- If the data snapshot is accepted and the model completes but one or more support criteria fail, disposition is REJECTED under this frozen forecasting specification. Do not retune, change the target, alter the lag, add features, change the universe or reuse the test sample. A materially different question requires a new hypothesis ID and timebox.

## Vintage, interpretation and limitations

OFR states that preliminary observations may differ from later quarterly final releases. The pinned source is a current preliminary-series snapshot, not an archived point-in-time database of every historical first publication. Therefore even a successful backtest is PROVISIONAL, not independently validated; historical preliminary revisions cannot be ruled out from this source screen alone. OFR tri-party collateral classes are agreed-upon classes and may not match the securities ultimately allocated under the market's as-good-or-better convention. OFR rates are volume-weighted means and are not directly comparable to the New York Fed's volume-weighted median or identical transaction population. SOFR percentiles are published distribution summaries, not transaction-level microdata. The result is a forecast test only: no causal inference, strategy PnL, trading edge or live-use claim.

## Reproducibility and expiry

Persist the exact derived source panel, eligible forecast rows, result manifest, source hashes, split dates/counts, model coefficients, metrics, bootstrap seed/settings and run/commit IDs. Preserve rejected and inconclusive results. If the run's source SHA-256 values do not match the accepted snapshot, do not estimate the model. At the timebox deadline, close unresolved work as INCONCLUSIVE/INFEASIBLE; never infer a performance failure from a runner or source failure.
