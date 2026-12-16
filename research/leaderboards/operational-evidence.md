# Operational and source-coverage evidence

This board records diagnostics about acquisition coverage, catalogue metadata and data-quality selection. Entries here are **not predictive mechanisms, market forecasts, causal findings, trading strategies or alpha**. Each entry is explicitly not a market forecast. They must not be copied to the predictive-mechanism or realized strategy-alpha leaderboards.

## 2026-12-14 — opening-time metadata versus observed candle-history coverage

**Disposition:** TEST_COMPLETED_ADVANCE

**Experiment:** 20261214-opening-time-history-coverage  
**Claim class:** operational/source-coverage diagnostic only.  
**Disposition:** the frozen directional coverage hypothesis advanced; source and historical-universe acceptance remain NOT_ESTABLISHED.

### Frozen question

Within the pinned 1,167-member active cross-margin survivor cohort, is a non-empty current-snapshot MEXC openingTime field associated with fewer validated daily candle rows than a missing openingTime field?

### Evidence

- Pinned MEXC run 48133793141 / artifact 16212166674 / SHA-256 eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de.
- 1,180 catalogue records; exact 1,167 active cross-margin cohort retained.
- 870 contracts had openingTime present (mean 255.37 validated candle rows; median 174); 297 had it absent (mean 1,337.02; median 1,311).
- Four mixed raw typeLabel × quoteCoin strata contained 1,139 contracts. The remaining 28 were retained in cohort accounting but did not identify the within-stratum contrast.
- Frozen stratum-weighted mean difference (known minus unknown): **−764.364 validated daily rows**.
- 10,000 within-stratum permutations: two-sided p = **0.00009999**.
- Primary 10,000-draw stratified contract-bootstrap 95% interval: **[−809.05, −717.97] rows**.
- Independent pandas/NumPy reproduction matched the point estimate and permutation p-value; its 95% interval was [−808.95, −719.39].

### Interpretation and boundaries

The association is consistent with openingTime being more commonly populated for contracts with shorter observed acquisition histories. It does **not** establish historical listing age, complete or accurate listing timestamps, or that candle inception equals listing. The archive is left-censored at 2021-01-01 and the catalogue is a current snapshot, not a delisting archive.

The result does not change universe eligibility, remove assets, alter source acceptance or establish historical-universe acceptance. Keep both acceptance statuses NOT_ESTABLISHED. No forecast, strategy, portfolio or alpha claim is made.

### Reproducible artifacts

- [Pre-outcome preregistration](../experiments/20261214-opening-time-history-coverage/PREREGISTRATION.md)
- [Results](../experiments/20261214-opening-time-history-coverage/RESULTS.md)
- [Independent reproduction](../experiments/20261214-opening-time-history-coverage/INDEPENDENT_REPRODUCTION.md)
- [Primary analysis](../experiments/20261214-opening-time-history-coverage/analyze.py)

