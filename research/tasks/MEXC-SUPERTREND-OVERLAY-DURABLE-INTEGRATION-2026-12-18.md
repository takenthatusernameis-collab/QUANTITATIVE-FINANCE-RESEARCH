# Daily Supertrend overlay — durable implementation and independent acceptance

**Status:** COMPLETED — durable implementation and independent Actions acceptance verified  
**Parent research:** `20261216-multi-window-extreme-gainer-loser-tracker/supertrend_overlay`  
**Claim class:** event-conditioned historical indicator overlay only; not predictive alpha, an executable portfolio, or a forward simulation.  
**Source:** MEXC run 48133793141 / artifact 16212166674 / archive SHA-256 `eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de`.

## Reconciliation

The frozen specification is already committed at:
- `research/tasks/MEXC-SUPERTREND-EXTREME-GAINER-CONTINUATION-2026-12-17.md`
- `research/experiments/20261216-multi-window-extreme-gainer-loser-tracker/supertrend_overlay/PREREGISTRATION.md`

The frozen overlay result report is committed at:
- `research/experiments/20261216-multi-window-extreme-gainer-loser-tracker/supertrend_overlay/RESULTS.md`

It reports a 36-cell event-conditioned overlay. No cell survives Holm correction at 5%; the most favorable adjusted result is still p=0.072. The 30/30 cell has a -13.98% mean incremental return (95% block interval [-26.31%, -4.36%], Holm p=0.072). Results are gross price-only, event-overlapping and not a capital-constrained portfolio.

**Completion evidence:** the durable primary runner, independent pandas/raw-archive checker, six event ledgers, compressed 36-cell summary, checksums and deterministic tests are present on main and were executed through the existing push-triggered Actions checkout. See `research/experiments/20261216-multi-window-extreme-gainer-loser-tracker/supertrend_overlay/DURABLE_ACCEPTANCE.md` for the exact run, commit, independent-reproduction counts and disposition. The old local DNS limitation was bypassed using the already-authorized Actions checkout path; no connector file snapshot was represented as a checkout.

## Frozen design — do not change

Follow the frozen rules exactly in the task and PREREGISTRATION.md:
- UTC daily OHLCV only; never synthesize 4-hour bars.
- HL2, ATR(10), Wilder RMA seeded by first-ten-TR SMA, multiplier 3.0.
- Reset indicator state at every missing calendar-daily candle; no gap bridging.
- Initial ATR-ready state bearish; initialization is not a flip.
- Signal only after completed daily close; enter at next observed daily open.
- Gainer long requires a fresh bearish-to-bullish flip; loser short requires a fresh bullish-to-bearish flip.
- Already-aligned state is not a fresh entry.
- Exit at next observed open after first opposite completed flip, or exact parent H-horizon open, whichever occurs first and is valid.
- No-entry legs remain cash at zero; unavailable parent endpoints remain missing.
- 50/50 paired notional; compare managed pair with same-event passive pair.
- L/H = {1,3,5,7,14,30}; 36 fixed cells; 30-observation circular block bootstrap, 5,000 replications, seed 20261217; Holm correction across all 36.
- Keep the original parent event identities and parent ledgers unchanged.

## Required work

1. Reconcile current main, parent tracker, overlay preregistration/results, issue state and existing workflow before editing.
2. In the approved GitHub Actions checkout, add a deterministic primary overlay runner and a materially separate pandas-based raw-archive reproduction. The independent implementation must not import or call primary Supertrend logic.
3. Produce six event-level trade ledgers, one per formation window, with all selected event identities, trend state, flip/entry/exit timestamps, prices, leg statuses, exit reasons, delays, holding intervals, passive/managed returns and incremental paired returns.
4. Produce a machine-readable 36-cell summary, date/coverage diagnostics, per-leg participation and trade distributions, deterministic gzip outputs, row/byte counts and SHA-256 checksums.
5. Add deterministic tests for ATR seed/warm-up, missing-day resets, initialization-not-flip, fresh-flip entries, next-open execution, opposite-flip exits, horizon caps, already-aligned/no-entry, too-late flips, return signs and missing endpoints.
6. Recalculate the complete overlay from the exact pinned archive and parent event ledgers. Compare every event/trade field and all 36 summary metrics; hard-fail any mismatch. Verify parent tracker outputs and L1 compatibility remain unchanged.
7. Extend the existing `.github/workflows/qfr-offline-research-state.yml` push-triggered path/job only as needed to execute the overlay tests/build/independent check/finalization. Do not add a schedule, dispatch interface, permissions or external automation.
8. Read back the successful run, resulting main commit, all six ledger hashes, machine result, independent audit and exact `python research/validate_research_state.py` output before declaring acceptance.
9. Update the overlay RESULTS.md with exact durable evidence and append a dated session report. Keep this descriptive extension out of predictive-alpha and strategy-alpha leaderboards.

## Existing local-result anchors — diagnostic only

The current RESULTS.md reports (percentage units):
- L1/H14 incremental mean +2.99%, 95% interval [+0.11%, +6.72%], Holm p=1.0000.
- L5/H1 incremental mean -0.71%, interval [-1.17%, -0.23%], Holm p=0.2520.
- L30/H30 incremental mean -13.98%, interval [-26.31%, -4.36%], Holm p=0.0720.
- No 36-cell result survives Holm correction at 5%.
- Entry participation is low for longer formation windows; always show entry rates and paired-event counts.
These values must be independently regenerated, not copied into machine outputs as if newly calculated.

## Execution and safety boundaries

Use only the exact pinned offline archive and already-authorized GitHub Actions route. No new MEXC requests, APIs, external data, future capture, protected-panel access, workflow schedule/dispatch changes, wake-up automation changes, credentials, proxy/VPN/IP rotation, trading, capital deployment, paper/mock/live simulation or human-operated steps. Do not weaken acceptance gates or treat API snapshots as a checkout.

If the approved Actions route cannot run, record the exact run/job/step failure and leave the task open. Do not claim code execution, independent reproduction or validator success. Keep source acceptance and historical-universe acceptance NOT_ESTABLISHED. No validated/promotable trading alpha is established.

**Acceptance state at handoff:** the original outstanding requirements have since been satisfied and independently accepted in genuine Actions run [50201331750](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/50201331750); see the completion record below and `supertrend_overlay/DURABLE_ACCEPTANCE.md`.


## Completion record — 2026-12-18

Issue [#143](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/issues/143) is complete. The exact frozen overlay was rebuilt from the pinned archive in genuine GitHub Actions run [50201331750](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/50201331750), on commit `6f1cfc0f4a868d069a7c9e0f1b0dd7a0261270a4`. The run passed all seven Supertrend edge-contract tests, the primary build, independent pandas/raw-archive reproduction, compression and hash verification for all seven compressed overlay ledgers, and the exact offline research-state validator.

Independent evidence: 12,918 event rows; 2,015,208 trade-field checks; 77,508 pair-field checks; 2,016 summary-metric checks across 36 cells; zero maximum trade, pair or summary difference. All six event ledgers and the 36-cell summary are retained and checksummed. The full overlay remains event-conditioned, gross price-only descriptive evidence; no cell survives Holm correction at 5%, and no predictive or trading-alpha promotion is allowed.

A later full-repository run [50259415567](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/50259415567) again passed every overlay test/build/reproduction/finalization step, then failed the repository-wide validator because the registry had advanced while the scorecard had not. That separate canonical-state repair is assigned to [issue #144](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/issues/144); it does not invalidate the successful overlay-specific acceptance run above.
