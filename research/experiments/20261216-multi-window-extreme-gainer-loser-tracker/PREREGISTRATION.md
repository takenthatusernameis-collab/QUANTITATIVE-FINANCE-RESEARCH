# Preregistration — multi-window extreme gainer/loser forward-performance tracker

**Frozen:** 2026-12-16, before this tracker’s additional formation-window outcomes are calculated  
**Parent task:** `research/tasks/MEXC-MULTI-WINDOW-EXTREME-GAINER-LOSER-TRACKER-2026-12-16.md`  
**Claim class:** descriptive forward-performance/event study; not a new independent predictive mechanism and not trading alpha  
**Source:** MEXC run 48133793141 / artifact 16212166674 / SHA-256 `eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de`

## Research question

Across six trailing-return formation windows, what are the subsequent open-to-open return distributions of the single highest-return and lowest-return MEXC perpetual in the available cross-section? Does the gainer-minus-loser spread vary systematically with formation and holding horizon? This is a measurement question, not a directional forecast or investment recommendation.

## Frozen grid

- Formation windows (observed adjacent daily intervals): 1, 3, 5, 7, 14, 30.
- Forward horizons (observed daily intervals after next-open entry): 1, 3, 5, 7, 14, 30.
- One top gainer and one top loser per eligible UTC signal date and formation window.
- At least 20 rankable contracts per date/window.
- Symbol-ascending tie-break; all ties and available breadth recorded.
- 36 formation × horizon cells; Holm correction across all 36 gainer-minus-loser spread comparisons.

## Signal, entry and outcome

At completed daily close (t), the (L)-interval formation return is (C_t/C_{t-L}-1), but only when all (L+1) observations are present, strictly ordered and exactly 86,400 seconds apart. No gaps are bridged. Rank all eligible contracts with valid formation data. The signal is not available until after close (t); enter at the next observed daily open. For horizon (H), exit at the open (H) subsequent observed daily intervals after entry. Preserve exact timestamps and elapsed hours. An unavailable or invalid required open makes the outcome missing, not imputed.

## Universe and source controls

Use the exact 1,167 active cross-margin cohort from the pinned archive, without category, quote/settlement, volume, age or liquidity filters. Validate the archive SHA, ZIP CRC, 1,180 candle-member hashes, coverage ledger and manifest. Retain all 1,180 catalogue records in coverage accounting, including 13 outside the ranking cohort, two zero-candle symbols and six quarantined OHLCV rows. Do not access protected panel indices 584–730. Keep membership, history readiness and outcome availability separate. Historical-universe/source acceptance remain NOT_ESTABLISHED.

## Baselines and reporting

For each date/window/horizon, calculate same-date equal-weight cohort, top-decile, bottom-decile and middle-40–60% forward returns on the same eligible rankable members. Report event counts, date counts, breadth, ties, missingness, mean, median, standard deviation, 5th/25th/75th/95th percentiles, positive-return fraction, tail summaries, repeated-symbol concentration and category/quote/settlement breakdowns. No inference from OHLC high/low to executable fills.

## Inference and chronology

Use paired date-level gainer-minus-loser series. Circular moving-block bootstrap: 30 date observations per block, 5,000 replications, fixed seed 20261216. Preserve date alignment and disclose missingness and effective independent blocks. Holm-adjust two-sided bootstrap sign probabilities across all 36 cells. Development: 2021–2023; validation: 2024; later exploratory: 2025–2026-12-03. Purge any signal whose 30-observed-interval endpoint crosses the relevant split boundary and keep at least 30 calendar days between split windows. Later exploratory dates are not an untouched holdout.

## Compatibility and interpretation

The one-day formation cells must reproduce the existing daily-extreme study’s selected identities and the common-horizon outcomes (1, 3, 5, 7, 14, 30; the existing study additionally reports horizon 2). Any mismatch must be resolved and documented before interpretation. This compatibility check is not independent confirmation.

No lookback/horizon is selected after outcome inspection. Report the full grid, including negative and inconclusive cells. No net-tradability claim is permitted because historical spread, depth, fills, market impact and reliable point-in-time fee schedules are not established. No alpha promotion.

## Reproducibility

Reuse the existing pinned-archive parser, hash checks and cohort/coverage logic. Add deterministic tests for exact adjacency, all window boundaries, missing/ragged bars, insufficient breadth, ties, no look-ahead, next-open entry, horizon endpoints, split purge and byte-identical regeneration. Independently reproduce ranking identities and the full 36-cell summary from raw archive bytes via a materially separate implementation. Persist full event and coverage ledgers, hashes, machine-readable results, readable report and independent reproduction evidence.

## Operational boundaries

Pinned archive only. No new MEXC requests, API probes, future capture, external market-data acquisition, protected panel access, workflow dispatch or schedule changes, cron, wake-up automation changes, credentials/proxy/VPN/IP rotation, trading, paper/mock/live simulation or capital deployment. Autonomous implementation only; do not request user uploads, manual commands or human workflow operation.
