# MEXC leave-one-out peer-volatility forecast — results and closure

**Task:** `MEXC-LEAVE-ONE-OUT-VOL-SPILLOVER-2026-12-09`  
**Disposition:** **INCONCLUSIVE — NOT ADVANCED**  
**Scope:** research-only predictive diagnostic; not causal contagion and not a trading strategy.

## Input verification

- Recovery ZIP SHA-256: `901008ea4d4e35297e21903bb3d958c39d0269be9aa21f72300cba685d152ef6` — PASS.
- ZIP integrity test — PASS.
- Coverage CSV SHA-256: `e797a7f7fc9771ead9ab5e5cb99683d51f6cfa4af153da2c25b6f3cffbe2664f` — PASS.
- Deterministically rebuilt 256-symbol digest: `79cf56bd20e48e99a48d34aa091769205cc78d4f531b975edb1740bf6c0ae9f0` — PASS.
- Candle panel SHA-256: `82e7b3f7599b90bcf178a72d66e098a03105c21ea1ffabfa5baff8adab0f9f24` — PASS.
- Funding panel SHA-256: `f9c5319a769870b6f6efe150bf21a9d96f84733acd9c6ec682720b52bc6c62ed` — PASS.
- Rows: 347,594 candles and 679,301 funding observations.
- Shared loader checks passed: cohort equality, row counts, hashes, schemas, finite values, UTC timestamps, monotonicity, uniqueness, continuity and OHLC invariants.
- The cohort is a 256-contract current-catalogue survivor sample. Source acceptance and historical-universe acceptance remain `NOT_ESTABLISHED`.

## Frozen model and chronology

- Development origins: 28–430 (403 dates); each target ends by index 437.
- Exploratory validation origins: 438–576 (139 dates); each target ends by index 583.
- No target straddles the boundary. The last target return ends at close index 583.
- Final indices 584–730 were not accessed.
- Features: own RV7 and RV28 plus leave-one-out PEER7, defined over exactly 255 other contracts.
- Target: next seven completed daily squared close-to-close returns. This is a daily squared-return variance proxy, not intraday realized variance.
- Pooled OLS with 256 asset fixed effects; development-only predictor scaling and fitting; no validation refit.
- Funding was not used because publication availability is unknown.

## Validation results

| Metric | Own-history baseline | + peer volatility |
|---|---:|---:|
| Mean QLIKE (lower is better) | -2.835954 | -2.882517 |
| Log-RMSE (lower is better) | 1.075608 | 1.078444 |

- Mean paired QLIKE improvement (baseline minus augmented): **+0.046564**.
- 7-date circular block bootstrap, 5,000 replicates, seed 20261209: **95% interval [+0.009302, +0.107115]**.
- Augmented forecast mean daily cross-sectional Spearman: **0.5008**.
- Pooled OOS R² of log target versus development-mean benchmark: **-0.2343**.

QLIKE improves and its date-block interval excludes zero, but log-RMSE is slightly worse and the mean benchmark R² is negative.

## Concentration audit

- QLIKE improvement is positive on 102 of 139 validation dates.
- The five largest positive date contributions account for 52.7% of all positive date contributions; the largest single date accounts for 12.0%.
- Positive mean per-asset contributions occur for 132 of 256 assets.
- **TAIKO_USDT alone accounts for 61.4% of the sum of positive per-asset contributions.** The top five assets account for 70.6%.

The preregistered rule requires improvement not to be driven by one or a few assets/dates. That condition fails. The other metrics also do not show consistent improvement. Therefore the candidate is not advanced; do not change the specification, remove TAIKO, or run subgroup/parameter searches to rescue it.

## Limitations and process notes

- The panel has prior repository exposure. Validation is exploratory, not pristine unseen evidence.
- The 256 symbols are current-catalogue survivors; historical listing/delisting completeness is not established.
- The peer feature is descriptive predictive association; it does not identify causal contagion or an executable edge.
- The preregistered task froze the model and chronology before outcome calculation, but the implementation hash was not captured before the first outcome run. This procedural limitation is disclosed; the committed implementation is a post-outcome reproducibility artifact.
- The local analysis harness was corrected before final reporting after detecting a one-day target-index alignment error in its first draft. Only the corrected chronology is reported; the initial erroneous output was discarded and is not evidence.
- The offline analysis reused the shared loader's validation logic verbatim in a local harness, but did not import and execute the repository module directly in this session. The committed replay script imports the canonical `mexc_strategy_universe.load_panels` function, but that committed script was not run against the GitHub-hosted panel files here. Treat the committed replay as a reproducibility artifact pending execution in the repository environment.
- No new MEXC requests, other-venue data, workflows, future capture, paper/mock trading, live orders, capital deployment, or external automation changes occurred.

## Reproduction

Run `python research/mexc_peer_volatility_spillover.py` from the repository root with the pinned strategy input directory present. The script calls the shared `research.mexc_strategy_universe.load_panels` validator. Deterministic contract tests are in `tests/test_mexc_peer_volatility_spillover.py`.
