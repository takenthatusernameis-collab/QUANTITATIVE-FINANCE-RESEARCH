# Corrected audit closure — MEXC 50-day cross-sectional momentum

**Audit task:** MEXC-50D-MOMENTUM-CORRECTED-AUDIT-PUBLICATION-2026-12-08  
**Completed:** 2026-12-08  
**Disposition:** COMPLETED — REJECTED_FOR_THIS_FIXED_256_CONTRACT_CURRENT_CATALOGUE_SURVIVOR_COHORT

## Completed

- Rechecked the pinned recovery artifact 16097339015 from Actions run 47902763003 and its ZIP SHA-256.
- Re-ran the offline source gate: exact 256-symbol digest, 256 raw perpetual identities, all 512 selected candle/funding hashes, 347,594 candles, 679,301 funding rows and all timestamp/count/metadata checks passed.
- Replayed the frozen hypothesis with full close-plus-open turnover on every interval: 4.0x for the 2.0x-gross long/short book, 2.0x for each 1.0x one-leg/cohort book, and zero for HODL.
- Corrected the stale test that had expected zero turnover on a subsequent interval.
- Reconciled all 144 legacy validation rows. Signal/entry/exit dates and four long/short price/funding fields match at six-decimal precision; the turnover/cost/net differences are intentional and corrected.
- Ran the momentum and turnover contract tests: **10 passed**. Compilation passed for the strategy and tests.
- Two full local replays were byte-identical for RESULTS.json, RESULTS_FULL.json.gz and the full-precision local daily CSV. The checked-in CSV is an explicitly documented six-decimal reconciliation export with corrected costs/net/turnover, not a byte-identical copy of the full-precision local CSV; see SOURCE_MANIFEST.json.

## Corrected evidence

At 8 bp fees plus 5 bp slippage per traded side:
- Validation LS additive net: -1.0038059514485727 initial-NAV units across 144 observations; mean daily net -0.00697087466283731; mean turnover 4.0x.
- Price P&L -0.3095617170735725; funding +0.054555765625; fees -0.4608; slippage -0.288.
- HAC lag-7 t -6.544808878; block-bootstrap 95% CI for daily mean [-0.0090795276, -0.0048598077].
- Fully funded development LS -1.3507189199614666.
- Validation controls: long-only -0.6524212288353289; short-only -0.3513847226132436; 1x cohort -0.42070352065749606; HODL -0.17421884614021213.
- Both long and short legs are net-negative.

## Boundaries and limitations

Validation remains exploratory, not pristine OOS. Indices 584–730 were excluded from outcome calculations. Source and historical-universe acceptance remain NOT_ESTABLISHED. Funding settlement time does not establish publication availability; fees and slippage are assumptions; OHLC data do not establish fills, depth, execution capacity, margin or liquidation.

No new MEXC requests, workflows, dispatch bridges, external scheduler/schedule changes, paper trading, live orders, capital deployment or future-data capture occurred.

## Handoff

The frozen momentum study is closed and must not be tuned or reopened under this identity. The next agent task is research/tasks/MEXC-FRESH-CANDIDATE-DISCOVERY-2026-12-08.md. Institutional-style long/short research is only a modest tie-break preference.
