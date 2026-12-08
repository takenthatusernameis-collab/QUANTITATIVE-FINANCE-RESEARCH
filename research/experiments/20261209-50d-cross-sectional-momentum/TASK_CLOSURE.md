# AUDIT UPDATE — ORIGINAL COST RESULTS SUPERSEDED

The independent audit found that the original replay used drift-netted turnover (~0.545x mean) despite the frozen task requiring full open plus full close turnover (4.0x per 2.0x-gross long/short interval). The source implementation and deterministic turnover tests have been corrected. The strategy remains rejected for this fixed cohort; corrected independent validation net at 8 bp fee + 5 bp slippage is -1.0038059514 initial-NAV units over 144 observations. See [the audit report](../../../reports/sessions/2026-12-08/2026-12-08T094500Z_session-momentum-independent-audit-turnover-correction.md) and [the corrected publication task](../../../tasks/MEXC-50D-MOMENTUM-CORRECTED-AUDIT-PUBLICATION-2026-12-08.md). The daily CSV and compressed full metrics remain stale until regenerated.

---

# Task closure — MEXC 50-day cross-sectional momentum

**Task:** `MEXC-50D-CROSS-SECTIONAL-MOMENTUM-2026-12-09`  
**Completed:** 2026-12-08 06:18 UTC  
**Disposition:** `REJECTED_FOR_THIS_FIXED_256_CONTRACT_CURRENT_CATALOGUE_SURVIVOR_COHORT`

## Work completed

- Re-read the current README and frozen task; no new MEXC requests or workflow changes were made.
- Downloaded the exact pinned Actions artifact `16097339015` from run `47902763003`; verified the archive SHA-256 before extraction.
- Independently reconstructed the exact 256-symbol cohort and verified the expected sorted-symbol digest.
- Verified all 256 selected raw MEXC contract identities, 512 selected candle/funding member hashes, 347,594 candle rows and 679,301 funding rows.
- Reconciled the 731-bar common calendar, OHLC/volume/amount invariants, funding row counts, page-count metadata, request logs where present, inherited validated sources, timestamps, symbol identity and funding history coverage.
- Executed the frozen 50-day close momentum ranking and reran the implementation; result JSON, daily validation CSV and source manifest were byte-identical across the two runs.
- Seven deterministic tests passed.
- Persisted the source gate, compact and full machine-readable results, main-strategy daily validation series, implementation, tests and report.

## Decision evidence

At 8 bp fee plus 5 bp slippage per traded side, validation additive net return was `-0.3570416` initial-NAV units over 144 daily observations. The 95% circular block-bootstrap interval for the daily mean was approximately `[-0.004576, -0.000379]`; HAC lag-7 t-statistic was `-2.3363`. The fully funded development subset was also negative (`-0.2361491`), and the strategy underperformed the 1x equal-weight daily-rebalanced cohort benchmark (`-0.0547348` validation additive return).

The long leg net contribution was approximately `-0.326228`; the short leg was approximately `-0.030814`. Both legs were net-negative in validation. The validation period is exploratory, not pristine OOS. Source and historical-universe acceptance remain `NOT_ESTABLISHED`.

## Protected boundaries

No final-segment outcomes (indices 584–730), parameter tuning, alternate universes, MEXC network requests, paper trading, live orders, capital deployment, future-data capture, new workflows, dispatch bridge, scheduler or external automation changes were performed.

## Handoff

The frozen momentum replication is closed and must not be tuned or reopened under this identity. The next agent task is [independent audit of this replication](../../tasks/MEXC-50D-CROSS-SECTIONAL-MOMENTUM-INDEPENDENT-AUDIT-2026-12-09.md). If the audit confirms the result, continue with fresh candidate discovery rather than repeating another cosmetic momentum parameter variant.
