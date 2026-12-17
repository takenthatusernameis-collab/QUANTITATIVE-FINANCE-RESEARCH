# 2026-12-17 session — multi-window extreme gainer/loser tracker

**Parent:** issue #141.  
**Local empirical disposition:** TEST_COMPLETED_INCONCLUSIVE_DESCRIPTIVE.  
**Independent local reproduction:** PASS.  
**Durable repository integration:** PARTIAL; full ledgers and executable runners are not yet committed.  
**Exact GitHub Actions validator for this tracker:** NOT_RUN.

## Preparation

The requested preparation wait completed: 38 successive 10-second terminal intervals, totaling 380 seconds. The execution plan was refined at each checkpoint before repository reconciliation.

## Canonical task reconciliation

The preceding issue #140 was already closed as a bounded NO_GO. The correct active assignment was issue #141, not the closed issue #140 or the older checkout-blocker issue #136. Issue #141's frozen design and preregistration were read before outcome calculations.

## Source verification

- Pinned artifact: MEXC run 48133793141 / artifact 16212166674.
- Archive SHA-256: eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de.
- ZIP CRC: PASS.
- Catalogue records and coverage rows: 1,180 each.
- Exact active cross-margin cohort: 1,167.
- All 1,167 eligible candle-member SHA-256 values verified locally.
- Six quarantined OHLCV rows excluded; no repair or interpolation.
- Two zero-candle symbols retained in coverage.
- No new MEXC requests or protected 256-panel access.

## Empirical execution

The complete 6×6 formation/forward-horizon grid was calculated locally using the frozen signal, next-observed-open entry, open-to-open horizon, minimum breadth, tie rule, 30-date circular moving-block bootstrap (5,000 replications, seed 20261216) and Holm correction across all 36 cells.

Ranked dates by formation window: L1 2,162; L3 2,160; L5 2,158; L7 2,156; L14 2,149; L30 2,133. No date/window failed the frozen 20-contract breadth threshold.

No cell survives Holm correction at 5%. The most extreme unadjusted cell is L30/H30: mean gainer-minus-loser spread +26.29%, 95% block interval [+6.68%, +50.05%], raw bootstrap p=0.002, Holm p=0.072. The effect is highly right-skewed and unstable across chronological splits; it is descriptive only.

## Compatibility and independent reproduction

The L1 selection produced the same 2,162 event dates as the prior daily-extreme study. A deterministic FNV-1a 64-bit hash of the complete sequence of signal timestamp, winner, loser, signal returns and common-horizon (1,3,5,7,14,30) winner/loser returns matched the existing committed event ledger: e00c306eca7a5f51. The identity-only hash also matched: 172765d4c743f2ed.

A materially separate pandas long-form implementation independently parsed the raw archive and reproduced all selected identities across all six formation windows, signal returns, selected forward outcomes and all 36 summary means, bootstrap confidence intervals and raw p-values. Identity, signal-return and selected-outcome mismatch counts were all zero; reported summary differences were zero.

## Chronological splits

Thirty-calendar-day buffers were applied around split boundaries, and each event's 30-observed-interval endpoint had to remain within its split. Representative L1/H1, L1/H5 and L30/H30 spreads were:

- Development, 2021-01-01–2023-12-02: 1,034 L1/H1 events, +0.22%; L1/H5 +3.36%; L30/H30 +7.47% (1,005 events).
- Validation, 2024-01-31–2024-12-02: 276 L1/H1 events, +1.09%; L1/H5 +1.50%; L30/H30 −9.91% (276 events).
- Later exploratory, 2025-01-31–2026-12-03: 641 L1/H1 events, −1.52%; L1/H5 +1.39%; L30/H30 +56.75% (641 events).

The later period is not an untouched holdout. Full split summaries are in the local machine-readable output, and representative values are recorded in RESULTS.json.

## Durable artifacts and remaining blocker

Committed to main:
- research/experiments/20261216-multi-window-extreme-gainer-loser-tracker/RESULTS.json
- research/experiments/20261216-multi-window-extreme-gainer-loser-tracker/RESULTS.md

Generated locally but not durably committed:
- Full event ledger: 15,546,535 bytes uncompressed; approximately 6.1 MB with deterministic gzip.
- Date/window coverage ledger: 587,259 bytes uncompressed; approximately 104 KB with deterministic gzip.
- Primary and independent executable runners and deterministic edge-case tests.

The available terminal still cannot resolve github.com and has no genuine local Git checkout. GitHub connector reads/writes are API operations, not a local checkout. The exact research-state validator was therefore not run for this tracker. The next agent has a bounded continuation to integrate the code and compressed ledgers through the existing approved GitHub Actions checkout path, run deterministic tests and the exact validator, and read back the final commit.

## Governance

Issue #141 remains open until durable implementation, ledger persistence, tests, exact validator and post-commit readback pass. The local result is not promoted to a new predictive mechanism or strategy alpha. Source acceptance and historical-universe acceptance remain NOT_ESTABLISHED. No workflow dispatch, schedule modification, wake-up automation change, trading or capital deployment occurred.
## Subsequent canonical Actions verification

After the README update, the existing `qfr-offline-research-state.yml` push workflow ran in a genuine GitHub-hosted checkout. [GitHub Actions run 49955761470](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/49955761470) completed successfully. Focused deterministic tests, exact pinned-archive download, existing daily-extreme ledger rebuild, independent event-ledger check, finalizer, primary/independent idiosyncratic-volatility portfolio reproductions and the exact `python research/validate_research_state.py` all passed. Validator output: `PASS: QFR research-state consistency`; registry 45 entries / 44 completed / 1 infeasible; latest overall experiment remains `20261216-daily-extreme-perpetual-event-study`; canonical successor remains issue #141.

Scope distinction: this run did **not** execute the new multi-window tracker runner or persist its full 6×6 event/coverage ledgers, because those scripts have not yet been integrated into the existing Actions pipeline. The canonical repository validator has passed, but tracker-specific durable integration remains pending under issue #142.
