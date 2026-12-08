# Corrected audit publication — MEXC 50-day momentum

**Task ID:** MEXC-50D-MOMENTUM-CORRECTED-AUDIT-PUBLICATION-2026-12-08  
**Status:** COMPLETED  
**Completed:** 2026-12-08  
**Disposition:** REJECTED_FOR_THIS_FIXED_256_CONTRACT_CURRENT_CATALOGUE_SURVIVOR_COHORT

## Objective

Regenerate and publish the frozen 50-day MEXC cross-sectional momentum replication after the independent audit found that the original implementation used drift-netted turnover (~0.545x mean), contrary to the frozen full close-plus-open rule (4.0x per 2.0x-gross long/short interval). No hypothesis, cohort, chronology, funding convention or cost assumptions were changed.

## Source gate

Only Actions run 47902763003, artifact 16097339015, was used. ZIP SHA-256: 901008ea4d4e35297e21903bb3d958c39d0269be9aa21f72300cba685d152ef6. Coverage, raw contract, catalogue and exact 256-symbol hashes were reverified. The gate passed for 1,184 raw contracts, 256 selected perpetual identities, 512 raw candle/funding members, 347,594 candle rows and 679,301 funding rows. Source acceptance and historical-universe acceptance remain NOT_ESTABLISHED.

## Work and tests

- Regenerated RESULTS.json, RESULTS_FULL.json.gz, VALIDATION_DAILY.csv and SOURCE_MANIFEST.json.
- Full metrics archive contains the frozen segment/portfolio/slippage metrics. The main CSV contains exactly 144 long/short observations with dates and leg attribution.
- All 144 old/new rows matched for signal/entry/exit dates and long/short price/funding values after six-decimal normalization. The normalized comparison fingerprint is c06b34a1e973a9b7. Turnover and cost fields are intentionally corrected.
- Corrected the stale first/subsequent interval turnover assertion. Full LS round-trip turnover is 4.0x per interval, while a 1.0x one-leg/cohort portfolio incurs 2.0x.
- Ran tests/test_mexc_50d_momentum.py and research/experiments/20261209-50d-cross-sectional-momentum/test_turnover_contract.py: **10 passed**. Python compilation passed.
- Two full local replays were byte-identical for RESULTS.json, RESULTS_FULL.json.gz and the full-precision local daily CSV. The checked-in CSV is a six-decimal reconciliation export with fees, slippage, net and turnover corrected; it is not byte-identical to the 12-significant-digit local CSV. Its actual published size and Git blob are recorded in SOURCE_MANIFEST.json.

## Corrected reference results

At 8 bp fee plus 5 bp slippage per traded side:
- Validation LS additive net: -1.0038059514485727 initial-NAV units (144 observations), mean daily -0.00697087466283731, mean turnover 4.0.
- Price -0.3095617170735725; funding +0.054555765625; fees -0.4608; slippage -0.288.
- HAC lag-7 t -6.544808878; block-bootstrap 95% CI for daily mean [-0.0090795276, -0.0048598077].
- Fully funded development LS -1.3507189199614666.
- Validation controls: long-only -0.6524212288353289; short-only -0.3513847226132436; 1x cohort -0.42070352065749606; HODL -0.17421884614021213.
- Both legs are net-negative after costs.

## Conclusion and boundaries

Reject this frozen 50-day rule for this pinned 256-contract current-catalogue survivor cohort. Do not tune or reopen it under the same identity. Validation remains exploratory, not pristine OOS. Final indices 584–730 were excluded; source acceptance and historical-universe acceptance remain NOT_ESTABLISHED.

No new MEXC requests, alternate artifacts, final-segment outcomes, parameter search, paper trading, live orders, capital deployment, future-data capture, workflow changes, dispatch bridges or external schedule changes occurred.

## Next task

Proceed to research/tasks/MEXC-FRESH-CANDIDATE-DISCOVERY-2026-12-08.md. Institutional-style long/short is a modest tie-breaker, not a mandate. Do not reopen momentum, one-day reversal or all-pairs research.
