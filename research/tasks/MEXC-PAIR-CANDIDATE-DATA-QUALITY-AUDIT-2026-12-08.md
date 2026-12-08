# Next-agent task — forensic data-quality audit of the full-universe pair screen

**Task ID:** `MEXC-PAIR-CANDIDATE-DATA-QUALITY-AUDIT-2026-12-08`  
**Priority:** HIGH — audit the highly concentrated development cointegration screen before admitting another strategy hypothesis  
**Difficulty:** MEDIUM  
**Parent:** `MEXC-ALL-PAIRS-SYSTEMATIC-LONG-SHORT-OOS-2026-12-08`  
**Input:** `research/experiments/20261208-all-pairs-systematic-long-short/`

## Objective

Independently determine why the 74 globally Benjamini–Yekutieli-selected development cointegration hypotheses are so highly concentrated: 67 of 74 contain `MOCA_USDT`, although the 256-symbol cohort was fixed without performance-based exclusions. Determine whether this concentration reflects legitimate common price dynamics, a data-quality artifact, or statistical dependence amplified by a hub instrument. Do not select or optimize a new strategy.

## Reconcile first

1. Read the current README, pair policy, completed pair research preregistration, final report and exact current `main` HEAD.
2. Verify the pinned source manifest, candle and funding panel hashes and the MEXC recovery artifact identity. The 256 symbols remain a current-catalogue survivor cohort; historical universe acceptance remains `NOT_ESTABLISHED`.
3. Inspect the complete `PAIR_LEVEL_SCREEN.csv` and `PAIR_VALIDATION.csv`; preserve the fact that no pair passed validation and final holdout was not opened.
4. Fetch and verify the existing GitHub Actions acquisition artifact `16097339015` if still available. Do not issue any new MEXC HTTP requests or substitute another venue.

## Independent forensic checks

Use all 256 assets and the already pinned source files. Do not narrow the investigation to MOCA or to the selected 74 pairs.

- Independently verify the 256 asset candle files against per-symbol SHA-256 values in the source manifest and the compact candle panel.
- For every asset, report OHLCV/amount availability, missing or zero volume, repeated closes, repeated OHLC bars, flat-run lengths, stale-looking intervals, duplicate timestamps, timestamp continuity, extreme return quantiles and abrupt price-scale changes.
- Compare raw per-contract candle archives with the compact panel and identify any schema conversion, precision rounding, scale, timezone or sorting differences.
- For `MOCA_USDT`, compare the same metrics against the full-universe distribution and inspect all 67 partner relationships separately.
- Independently recompute the pair screen for a representative sample including MOCA-partner and non-MOCA pairs; audit the two Engle–Granger orientations, p-value convention and multiplicity computation. Do not choose the sample based on validation or holdout outcomes.
- Quantify pair-degree concentration and the effect of overlapping pairs sharing the same symbol. Explain why 74 selected pairs are not 74 independent discoveries.
- Verify no source-data defect is concealed by the study's fail-closed rolling model. Separate a data defect from a legitimate non-stationary or short-lived relationship.

## Boundaries

- No new MEXC network requests, no additional data acquisition, no other-venue substitution.
- Do not change the pinned 256-symbol cohort or silently repair/rewrite the original source files.
- Do not retune either pair rule, loosen any validation threshold, rerun parameter searches or open the sealed final holdout to rescue candidates.
- No forward paper/mock trading, portfolio simulation, live trading, capital deployment, future data capture, credentials or account APIs.
- Do not change the ChatGPT/app wake-up automation or external schedules.
- A data-quality concern is not automatically proof that an instrument should be excluded; document a performance-independent, reproducible rule before proposing any new cohort.

## Deliverable

Commit `research/experiments/20261208-all-pairs-systematic-long-short/PAIR_DATA_QUALITY_AUDIT.md` with:

1. Exact audited main commit and source/archive/panel hashes.
2. Per-symbol data-quality summary over the complete cohort and explicit comparison of MOCA versus cohort distribution.
3. Raw-versus-compact data reconciliation, including sample-level reproducible evidence.
4. Independent pair-test spot-checks, degree concentration and dependence interpretation.
5. Data issues classified as confirmed defect, unresolved ambiguity or legitimate market behavior, with quantified impact.
6. Whether the MOCA hub result is explained by valid common price dynamics, data quirks or unresolved concerns.
7. Clear statement that no pair passed validation, no holdout was opened, and no strategy was promoted.
8. Recommendation for the next hypothesis only after the audit, with a falsifiable mechanism and data feasibility stated before outcome inspection.

Add a small deterministic audit script/test only if it materially improves reproducibility. Avoid creating a general-purpose data-quality framework or unnecessary workflow automation.

## Acceptance criteria

- Entire 256-symbol cohort is covered; no performance-based asset filtering.
- All source files/hashes reconcile or discrepancies are reported precisely.
- MOCA-specific findings are benchmarked against the cohort, not judged in isolation.
- Pair dependence and multiplicity caveats remain explicit.
- No holdout inspection, new strategy, paper simulation or live action occurs.
- Audit and task handoff are committed to `main` and verified against the final branch head.
