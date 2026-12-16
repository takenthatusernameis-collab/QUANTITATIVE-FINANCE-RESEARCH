# Multi-window extreme gainer/loser forward-performance tracker

**Task ID:** MEXC-MULTI-WINDOW-EXTREME-GAINER-LOSER-TRACKER-2026-12-16  
**Status:** DESIGN_FROZEN — implementation and empirical run pending  
**Parent:** user-directed follow-on after issue #140 no-go  
**Source:** pinned MEXC run 48133793141 / artifact 16212166674 / SHA-256 `eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de`.

## Objective and claim class

Build a reproducible historical tracker showing how the cross-sectional top gainer and top loser perform after ranking over multiple formation windows. This is a descriptive event/performance measurement extension of the existing daily-extreme study, not a new independent predictive mechanism, not a forward paper simulation, and not a tradable strategy. It must not be used to imply validated alpha.

The existing one-day formation / 1, 2, 3, 5, 7, 14 and 30 observed-interval result must be reproduced as a compatibility control. The additional formation windows are reported as separate descriptive panels, not presented as independent confirmatory hypotheses.

## Frozen universe and source

- Use only the exact pinned offline archive above and verify archive SHA-256, ZIP CRC, manifest/run ID, all 1,180 candle-member hashes and coverage rows before calculation.
- Ranking cohort: exact 1,167 active cross-margin perpetuals using the established rule: `futureType == 1`, `positionOpenType in {2,3}`, `state == 0`, `apiAllowed is not false`, and non-empty symbol.
- Preserve all categories and quote/settlement denominations. Do not apply a category, volume, age, liquidity, quote-asset or arbitrary top-N filter.
- Preserve the 1,180-record catalogue coverage ledger, the 13 outside-cohort records, zero-candle symbols, quarantined rows, ragged histories and exact reason codes. Membership, data availability, feature readiness and outcome availability are separate.
- Current active-survivor cohort only; historical listing/delisting completeness and source acceptance remain NOT_ESTABLISHED.

## Frozen formation and selection

For each completed UTC daily signal close (t), calculate each eligible symbol's cumulative simple price return over formation windows (L \in \{1,3,5,7,14,30\}) observed daily intervals, using close at (t) divided by close at the exact (L)-interval predecessor minus one.

A symbol is rankable for a given (L,t) only if all (L+1) daily bars exist with strictly increasing timestamps exactly 86,400 seconds apart, all closes are finite and positive, and no missing interval is bridged or filled. Rank the entire available cross-section independently for each formation window and date. Select exactly one maximum-return top gainer and one minimum-return top loser per eligible date/window. Resolve ties by symbol ascending and retain tie counts, breadth, ranking gap and missingness.

Require at least 20 rankable contracts for a date/window. If fewer exist, record the date/window as insufficient breadth; do not reduce the threshold after seeing results. Do not use any current metadata as a historical predictor.

## Frozen forward-performance horizons and execution convention

For each selected symbol/date/window, report forward horizons (H \in \{1,3,5,7,14,30\}) observed daily intervals. The signal is known only after close (t). Enter at the next observed daily bar open and exit at the open of the (H)-th subsequent observed daily interval after entry, matching the prior daily-extremes event-study convention. Record exact UTC entry/exit timestamps and elapsed hours. Missing/non-positive required opens make that event/horizon unavailable; never bridge, interpolate or synthesize.

Report top-gainer and top-loser returns separately and their gainer-minus-loser spread. Include same-date equal-weight cohort, top-decile, bottom-decile and middle-40–60% rank-bucket baselines using the same formation-window ranking and valid horizon members. These are descriptive baselines, not executable benchmarks. Include medians, quantiles, hit rates, 5th/95th percentiles, tail summaries, repeated-symbol concentration and category/quote/settlement breakdowns.

## Inference and multiplicity

- Primary descriptive estimand: mean gainer-minus-loser forward open-to-open return for each of the 36 formation-window × forward-horizon cells.
- Report median and distributional summaries alongside means because extreme-event returns are expected to be right-skewed.
- Build date-level paired spread series. Use a circular moving-block bootstrap with 30 date observations per block, 5,000 replications and a fixed documented seed; disclose effective block counts and missing-date handling.
- Apply Holm correction across all 36 spread comparisons. Do not select or promote a preferred lookback/horizon after seeing results.
- Show development (2021–2023), validation (2024), and later exploratory (2025–2026-12-03) summaries with a 30-observed-interval endpoint purge and at least a 30-calendar-day separation. The later period is not an untouched holdout because this archive has prior research exposure.
- Treat the one-day formation cells as a direct compatibility check against the prior event study; any mismatch must be resolved before interpreting other cells.

## Required implementation and verification

1. Reuse/extend the existing daily-extreme parser and exact source-verification functions; do not fork a second archive parser or duplicate the coverage schema.
2. Freeze this specification before outcome calculation. Implement deterministic ranking, next-open entry, horizon mapping, breadth threshold, tie handling, split purge and 36-cell inference.
3. Add unit tests for every formation/horizon boundary, exact daily adjacency, missing/ragged histories, insufficient breadth, ties, zero/invalid prices, no look-ahead, and deterministic byte-identical output.
4. Independently reproduce the ranking identities and the full 36-cell summary from the raw archive through a materially separate calculation path.
5. Persist event ledger, date/window coverage ledger, source hashes, machine-readable results, readable report and independent-reproduction report. Keep full generated ledgers in the repository if within normal size constraints; otherwise use the already-authorized repository artifact persistence path without manual Base64 transport.
6. Update the experiment registry and relevant descriptive/operational board only after independent reproduction passes. Do not add to predictive-mechanism or strategy-alpha boards.
7. Run the exact research-state validator in a genuine GitHub Actions checkout, verify post-commit `main`, and retain all source/universe caveats.

## Boundaries

No fresh MEXC requests, API probes, future capture, protected 256-panel access, external market-data acquisition, workflow dispatch/schedule/cron changes, wake-up automation changes, credential/proxy/VPN/IP rotation, trading, paper/mock/live simulation or capital deployment. Use only already-authorized autonomous execution routes. Do not ask the user to upload files, run commands, repair infrastructure, or manually continue. If an autonomous execution dependency is unavailable, record BLOCKED_AUTONOMOUS and preserve the frozen design; do not ask for human intervention or weaken requirements.
