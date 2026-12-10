# Session report — exact dispersion-audit input recovery

**Date:** 2026-12-10  
**Task:** `MEXC-DISPERSION-AUDIT-INPUT-RECOVERY-2026-12-10` (issue #73)  
**Disposition:** COMPLETED — exact pinned inputs recovered and verified; independent numerical audit remains a separate task.

## Recovery source

Downloaded the already-created GitHub Actions artifact **16097339015** from workflow run **47902763003** (`mexc-recovery-16097339015.zip`). The ZIP is 30,192,876 bytes; SHA-256 is `901008ea4d4e35297e21903bb3d958c39d0269be9aa21f72300cba685d152ef6`. ZIP integrity test passed; 2,376 unique members were present. This is the exact artifact named by the frozen task, not the later 1,180-contract acquisition artifact.

## Deterministic reconstruction

Extracted `coverage.csv` from the exact ZIP and verified SHA-256 `e797a7f7fc9771ead9ab5e5cb99683d51f6cfa4af153da2c25b6f3cffbe2664f` (876,061 bytes; 1,184 instrument rows).

Reproduced the already-committed `research/mexc_cross_sectional_dispersion_vol_forecast.py::build` selection and serialization algorithm locally, with no external requests:
- verified each selected raw candle and funding member against its coverage SHA-256;
- verified candle OHLC validity, daily UTC alignment, strict continuity and row counts;
- verified funding symbol identity, millisecond timestamps, monotonicity, finite rates, reported counts and coverage;
- reconstructed exactly 256 eligible symbols;
- sorted and serialized compact panels with the original deterministic gzip settings.

Exact results:

| Object | Bytes | SHA-256 | Result |
|---|---:|---|---|
| Recovery ZIP | 30,192,876 | `901008ea4d4e35297e21903bb3d958c39d0269be9aa21f72300cba685d152ef6` | Exact |
| Coverage CSV | 876,061 | `e797a7f7fc9771ead9ab5e5cb99683d51f6cfa4af153da2c25b6f3cffbe2664f` | Exact |
| Candle panel | 4,944,738 | `82e7b3f7599b90bcf178a72d66e098a03105c21ea1ffabfa5baff8adab0f9f24` | Exact |
| Funding panel | 5,014,495 | `f9c5319a769870b6f6efe150bf21a9d96f84733acd9c6ec682720b52bc6c62ed` | Exact |

The rebuilt panel Git blob SHA-1 values also match the existing repository objects:
- candles: `7ef511a7baa88d8f3ee36f0f5d76475f0291f08a`
- funding: `7c2f15e5304f8c0b25d18c62f626e4ab1bc9ee44`

The sorted 256-symbol cohort digest matches exactly: `79cf56bd20e48e99a48d34aa091769205cc78d4f531b975edb1740bf6c0ae9f0`. Reconstructed row counts are 347,594 candle rows and 679,301 funding rows. All 256 raw candle members and all 256 raw funding members passed per-member hash checks.

## Repository availability and handoff

The exact candle and funding panels were already present at the canonical repository paths; this run independently reconstructed them and matched both Git blob IDs and SHA-256 values. The exact coverage CSV remains available as the `coverage.csv` member of retained artifact 16097339015. The recovery ZIP remains downloadable from run 47902763003 / artifact 16097339015 (retention recorded through 2027-01-07 in the acquisition report).

Machine-readable recovery manifest: `research/experiments/20261209-cross-sectional-dispersion-vol-forecast/RECOVERY_MANIFEST.json`.

**Issue #72 remains open and is now unblocked.** The next agent should resume the frozen independent numerical audit using the canonical panels and the exact recovery artifact/coverage member. No model outcomes, forecasts, QLIKE, OOS R², bootstrap, or final-segment price values were calculated or accessed in this recovery task.

No MEXC/other-venue requests, new workflows, dispatches, alternate datasets, trading, capital, credential, or automation changes occurred. Source acceptance and historical-universe acceptance remain `NOT_ESTABLISHED`.
