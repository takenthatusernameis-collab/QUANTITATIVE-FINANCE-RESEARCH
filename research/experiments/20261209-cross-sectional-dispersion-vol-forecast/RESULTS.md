# MEXC cross-sectional return-dispersion volatility forecast — results and closure

**Disposition: INCONCLUSIVE — NOT ADVANCED.**  
**Completed:** 2026-12-09  
**Scope:** fixed-cohort predictive diagnostic; not a trading strategy, causal disagreement measure, or novelty claim.

## Frozen inputs and provenance

- Recovery ZIP SHA-256: `901008ea4d4e35297e21903bb3d958c39d0269be9aa21f72300cba685d152ef6`.
- Coverage CSV SHA-256: `e797a7f7fc9771ead9ab5e5cb99683d51f6cfa4af153da2c25b6f3cffbe2664f`.
- Rebuilt candle panel SHA-256: `82e7b3f7599b90bcf178a72d66e098a03105c21ea1ffabfa5baff8adab0f9f24`.
- Rebuilt funding panel SHA-256: `f9c5319a769870b6f6efe150bf21a9d96f84733acd9c6ec682720b52bc6c62ed`.
- Sorted 256-symbol cohort digest: `79cf56bd20e48e99a48d34aa091769205cc78d4f531b975edb1740bf6c0ae9f0`.
- Rebuilt compact panels: 347,594 candle rows and 679,301 funding rows. All hashes matched the frozen task.
- Funding was not used. Its publication availability remains unknown.
- Source acceptance and historical-universe acceptance remain `NOT_ESTABLISHED`; this is a current-catalogue survivor cohort.

## Frozen model and chronology

- Predictor: population variance (`ddof=0`) across all 256 same-day close-to-close returns ending at signal close t.
- Baseline: aggregate equal-weight cohort RV1, RV7 and RV28 through t.
- Augmented model: baseline plus exactly one cross-sectional dispersion predictor.
- Target: sum of the next seven squared equal-weight cohort daily returns, beginning strictly after t. This is a daily squared-return variance proxy, not intraday realized variance.
- Pooled OLS on log target, development-only predictor scaling and fitting, no validation refit, no clipping or smearing correction.
- Development origins 28–430: 403 dates. Exploratory validation origins 438–576: 139 dates. Every target ends by index 583.
- Corrected outcome engine constructs only a 256 × 584 close matrix ending at index 583 (2026-07-13). Indices 584–730 are not loaded into outcome arrays or diagnostics.
- The full compressed input-panel hashes were checked as required by the frozen source manifest. No outcome was computed from the later segment.

## Validation results

| Metric | Baseline | + dispersion |
|---|---:|---:|
| Mean QLIKE | 0.397969 | 0.399661 |
| Log-RMSE | 1.106194 | 1.105134 |
| Pooled OOS R² vs development-mean target | — | -5.599305 |

- Paired QLIKE improvement (baseline minus augmented): **-0.001692**; negative means the augmented forecast is worse.
- Seven-date circular block bootstrap, 5,000 replicates, seed `20261209`: 95% interval **[-0.006476, +0.003125]**.
- QLIKE improved on 49/139 validation dates (35.3%).
- Five largest positive date contributions account for 42.2% of positive contributions; the largest single date accounts for 15.2%.
- The largest constituent share of aggregate cross-sectional dispersion was 28.6%; the top five together contributed 39.4%. TAIKO_USDT was the largest single dispersion contributor. This is descriptive, not a basis for exclusion.
- Validation augmented log-RMSE was marginally lower by about 0.00106, but QLIKE worsened and pooled OOS R² was strongly negative.
- Development in-sample QLIKE was 0.334230 baseline and 0.332616 augmented; this is descriptive fit, not validation evidence.

## Decision

**INCONCLUSIVE — NOT ADVANCED.** The augmented feature does not improve the preregistered primary validation metric. Its paired confidence interval crosses zero, and pooled OOS R² versus the development-mean target is strongly negative. The small log-RMSE improvement is insufficient to override the primary QLIKE and R² failures. Do not tune, reverse, change the variance estimator, use asymmetric components, add features, change the horizon, or search asset subsets to rescue this candidate.

## Process and reproducibility qualification

An initial implementation attempt materialized the full 731-bar return array before the final-segment boundary was audited. Those preliminary outputs were discarded. The outcome engine was then changed to filter input rows at index 583 before constructing the price matrix, and the implementation SHA-256 was captured before the corrected outcome run. Corrected outputs were regenerated twice with byte-identical `RESULTS.json` output. This correction is disclosed rather than treating the initial attempt as valid evidence.

- Corrected local implementation SHA-256 before outcomes: `79455ece32485dc94ec6b96ad6a7a55666bd6f1d75da0e5f2ee3e9ca67167235`.
- Corrected result SHA-256: `c5e33755dd19ba894232105495ca61f4f466d10ca93ba61fff86bcd68feb833d`.
- Seven local deterministic contract tests: PASS. No Actions workflow was added or dispatched.
- The committed implementation is a cleaned reproduction of the frozen local run script; its source hash is therefore not claimed to be identical to the pre-outcome local script hash.

## Limitations

The 256 instruments are current-catalogue survivors, not a complete historical MEXC universe. Historical listing/delisting acceptance is not established. The validation period is exploratory and the underlying panel has prior repository exposure. The target is a daily squared-return proxy, not intraday realized variance. This result is predictive association only and says nothing about causal disagreement or tradability.

No new MEXC/other-venue requests, funding predictor, new workflow, future capture, paper/mock trading, live orders, capital deployment, credentials, or external automation changes occurred.
