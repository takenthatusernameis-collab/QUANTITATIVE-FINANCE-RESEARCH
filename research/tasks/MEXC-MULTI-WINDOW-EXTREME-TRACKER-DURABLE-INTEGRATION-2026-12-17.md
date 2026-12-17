# Durable integration — multi-window extreme gainer/loser tracker

**Parent:** user-directed issue #141.  
**Status:** COMPLETED — all durable integration and exact Actions acceptance gates passed in run 50027159452.  
**Difficulty:** HIGH; maximum one substantive implementation cycle or two calendar days.  
**Mode:** pinned offline archive only; no new research hypothesis or parameter search.

## Reconcile first

Read current main, issue #141, this task, the frozen preregistration, and:
- `research/experiments/20261216-multi-window-extreme-gainer-loser-tracker/RESULTS.json`
- `research/experiments/20261216-multi-window-extreme-gainer-loser-tracker/RESULTS.md`
- `reports/sessions/2026-12-17/2026-12-17T015200Z_multi-window-extreme-tracker-local-run.md`

These record a local primary run and materially separate pandas reproduction. Do not treat them as durable code or a GitHub Actions validation pass. Issue #141 remains open until every acceptance item below passes.

## Frozen specification and source

Use only MEXC run 48133793141 / artifact 16212166674 / archive SHA-256 `eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de`. Preserve the exact 1,167 active cross-margin cohort from 1,180 catalogue records, all categories and quote/settlement denominations, all 1,180 coverage rows, ragged histories, 13 outside-cohort records, two zero-candle symbols and six quarantined OHLCV rows. Do not access protected separate 256-panel indices 584–730.

The frozen design is in `research/experiments/20261216-multi-window-extreme-gainer-loser-tracker/PREREGISTRATION.md`: formation windows 1/3/5/7/14/30, forward horizons 1/3/5/7/14/30, minimum breadth 20, next-observed-open entry, open-to-open H-interval return, symbol-ascending ties, 30-date circular block bootstrap, 5,000 replications, seed 20261216 and Holm correction across all 36 cells.

## Local result anchors — do not tune

- Ranked dates by formation: 2,162 / 2,160 / 2,158 / 2,156 / 2,149 / 2,133 for L=1/3/5/7/14/30; no insufficient-breadth date.
- No 36-cell spread survives Holm correction at 5%. The largest unadjusted cell is L30/H30: mean +26.29%, 95% block interval [+6.68%, +50.05%], raw p=0.002, Holm p=0.072. Descriptive only.
- L1 compatibility with the prior 2,162-event study: identity FNV-1a64 `172765d4c743f2ed`; identity plus signal returns and common H1/H3/H5/H7/H14/H30 outcomes `e00c306eca7a5f51`. Both matched the existing `EVENT_LEDGER.csv` exactly.
- Independent pandas long-form reproduction matched all selected identities across all six formation windows, all signal returns, all selected forward outcomes, and all 36 cell means/CIs/raw p-values. Mismatch counts were zero; maximum reported summary differences were zero.
- Correct chronological windows with 30-calendar-day separation and H30 endpoint purge: development 2021-01-01–2023-12-02; validation 2024-01-31–2024-12-02; later exploratory 2025-01-31–2026-12-03. Later period is not an untouched holdout.

## Required durable implementation

1. In a genuine GitHub Actions checkout, add a deterministic primary runner and materially separate independent raw-archive runner under the tracker experiment directory. Reuse the existing archive/cohort/hash parser where possible; do not duplicate or weaken the source schema.
2. Generate a full event ledger with one date/window row, all six horizon outcomes, exact entry/exit timestamps and elapsed hours, signal returns, breadth, ties, winner/loser identity, spread and rank-bucket baselines. Generate a date/window coverage ledger retaining insufficient-breadth and outcome-missingness reason codes.
3. Include complete winner/loser category, quote and settlement breakdowns; repeated-symbol concentration (unique symbols, top-1 and top-10 event shares); means, medians, standard deviations, 5th/25th/75th/95th percentiles, positive fractions and tail summaries.
4. Implement the 30-calendar-day split buffers and require each event's 30-observed-interval endpoint to remain within its split. Do not use the later period as an untouched holdout.
5. Add deterministic tests for all six formation boundaries and six horizon boundaries, exact daily adjacency, missing/ragged histories, insufficient breadth, symbol-ascending ties for both extremes, zero/non-finite prices, no look-ahead, next-open entry, endpoint indexing, split purges, missing outcomes and byte-identical regeneration.
6. Independently reproduce the complete 36-cell summary and ranking identities from raw archive bytes. Re-run the L1 compatibility control against the existing committed event ledger, including all common horizons. Fail closed on any mismatch.
7. Persist compressed event and coverage ledgers, source hashes, machine-readable result/independent-check JSON, readable report, code and tests. The local uncompressed ledgers were 15,546,535 bytes and 587,259 bytes; deterministic gzip sizes were approximately 6.10 MB and 104 KB. Keep the compressed full ledgers in the repository if feasible.

## Approved execution route

The available local terminal previously failed ordinary DNS for github.com. Do not use a proxy, VPN, alternate identity, API pseudo-checkout or manual Base64 transport. Use the existing approved GitHub Actions checkout path. The current `.github/workflows/qfr-offline-research-state.yml` is already triggered by pushes touching `research/experiments/20261216-daily-extreme-perpetual-event-study/**` and performs a genuine checkout, downloads the exact pinned artifact, runs the existing ledger builder/independent check/finalizer, runs portfolio checks and the exact `python research/validate_research_state.py`, then commits generated files under that event-study directory.

A minimal integration route is to extend the existing `build_ledgers.py` to invoke the tracker runner after its current successful build, and place the generated compressed tracker ledgers under a nested directory inside `research/experiments/20261216-daily-extreme-perpetual-event-study/` so the existing workflow's `git add` includes them. Do not modify workflow triggers, schedules or permissions. Ensure the runner is deterministic and does not issue MEXC requests.

## Governance and closure

- Keep this descriptive extension out of predictive-mechanism and strategy-alpha leaderboards. Do not call it a new predictive mechanism or trading strategy.
- Source acceptance and historical-universe acceptance remain NOT_ESTABLISHED. No validated/promotable trading alpha is established.
- No new MEXC requests, API probes, future capture, workflow dispatch/schedule changes, wake-up automation changes, credentials/proxy/VPN/IP rotation, trading, paper/mock/live simulation or capital deployment.
- After a successful genuine Actions run, read back the final commit, verify ledger hashes/bytes, full compatibility, independent reproduction, tests and exact validator output. Then update the canonical task/report and close #141 only if all acceptance criteria pass.
- If the approved Actions route fails, record the exact run/job/step error and keep #141 open. Do not claim completion or create another successor merely to move the queue.

## Canonical validator status update — 2026-12-17

The existing push-triggered workflow completed successfully in a genuine GitHub-hosted checkout: [run 49955761470](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/49955761470). It ran the exact research-state validator and returned `PASS: QFR research-state consistency` (45 registry entries, 44 completed, 1 infeasible). It also rebuilt/reproduced the pre-existing daily-extreme ledger and ran the existing portfolio checks. This run did not execute the new multi-window tracker runner or persist its full 6×6 ledgers. Repeat the exact validator after tracker integration; do not treat the current repository-level pass as certification of tracker-specific code.


## Final acceptance — 2026-12-17

The approved GitHub Actions checkout path completed successfully in [run 50027159452](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/50027159452). All 20 substantive workflow steps passed, including the exact tracker unit tests, primary build, independent raw-archive reproduction, compression/hash checks, portfolio regression suite, exact repository validator, and automatic commit/readback. No workflow schedule or dispatch change was made.

The tracker source, independent checker, tests and nine deterministic compressed CSV ledgers are durably committed. Independent reproduction matched all 12,918 event identities and formation returns, 155,016 entry/exit timestamp pairs, 36 summary cells and all selection-breakdown counts. It independently reproduced 12 selection breakdowns (six windows × two sides) for category, typeLabel, quoteCoin, settleCoin, repeated-symbol concentration and top-10 coverage. Maximum absolute summary difference: 8.881784197001252e-16. The L1 compatibility control matched all 2,162 legacy event identities and common forward horizons.

Latest main commit after generated-ledger persistence: `ccce9e9dcf66927c3865da78131cfb43fecb2afc`. Full results and checksums are in the tracker directory. Disposition remains `TEST_COMPLETED_INCONCLUSIVE_DESCRIPTIVE`; no cell passes 5% Holm correction. Source acceptance and historical-universe acceptance remain `NOT_ESTABLISHED`. No predictive/alpha promotion.
