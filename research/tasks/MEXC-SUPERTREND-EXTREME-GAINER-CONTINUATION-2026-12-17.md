# MEXC daily Supertrend continuation overlay on the extreme gainer/loser tracker

**Task ID:** MEXC-SUPERTREND-EXTREME-GAINER-CONTINUATION-2026-12-17
**Parent:** completed multi-window extreme gainer/loser tracker (issue #141 / #142)
**Claim class:** event-conditioned historical strategy overlay; not a new independent signal-discovery study, forward simulation, executable strategy, or alpha claim.

## Objective

Extend the completed six-formation-window / six-forward-horizon top-gainer, top-loser and gainer-minus-loser spread tracker with deterministic Supertrend entry and exit rules. For every already-selected top gainer and top loser event, determine whether a fresh Supertrend flip would create an entry, and how the resulting position performs until an opposite flip or the event's existing horizon endpoint.

The original ranking identities, event dates, formation windows, holding horizons, next-open conventions, event outcomes and compatibility controls must remain unchanged. The overlay is an additional ledger and report, not a rewrite of the parent event study.

## Source and timeframe constraint

Use only the exact pinned offline MEXC archive:
- acquisition run 48133793141;
- artifact 16212166674;
- ZIP SHA-256 eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de.

The archive contains UTC daily OHLCV bars, not four-hour bars. Therefore use daily Supertrend (1D). Do not synthesize 4-hour bars from daily OHLC, request fresh MEXC data, or introduce other external sources. A four-hour variant is not part of this task.

The parent universe remains the verified 1,167 active cross-margin perpetual cohort from the 1,180-row source catalogue. Preserve every category, denomination and existing data-readiness distinction. Source acceptance and historical-universe acceptance remain NOT_ESTABLISHED.

## Frozen Supertrend rules

- Timeframe: UTC daily.
- Source: HL2 = (high + low) / 2.
- ATR period: 10.
- Multiplier: 3.0.
- True range: max(high-low, abs(high-previous close), abs(low-previous close)); the first bar in each contiguous data run uses high-low.
- ATR: Wilder RMA with alpha 1/10, seeded by the simple average of the first 10 true ranges in that contiguous run.
- Warm-up: 10 consecutive valid daily bars. Reset ATR, bands and trend state after each missing calendar-daily candle. Do not bridge gaps.
- Initial state: bearish on the first ATR-ready candle. Initialization is not an entry signal.
- Final bands: standard Supertrend ratchet. A bearish state flips bullish only when the completed close is strictly above the current final upper band; a bullish state flips bearish only when the completed close is strictly below the current final lower band.
- All signal decisions occur after a completed daily close. No unfinished-candle or same-close execution.

### Entry and exit

For each selected top gainer:
1. Only a fresh bearish-to-bullish Supertrend flip at or after the event's completed signal close is an eligible long entry.
2. Enter at the next observed daily open after that flip.
3. An already-bullish state at selection time is not a new entry.

For each selected top loser:
1. Only a fresh bullish-to-bearish Supertrend flip at or after the event's completed signal close is an eligible short entry.
2. Enter at the next observed daily open after that flip.
3. An already-bearish state at selection time is not a new entry.

For either side:
- Exit at the next observed daily open after the first completed opposite Supertrend flip following entry, provided that open is no later than the existing event-specific horizon endpoint.
- Otherwise exit at precisely the parent tracker's existing H-th subsequent observed daily open.
- No intraday high/low stop fills, no same-close fills and no look-ahead.
- If the required parent horizon endpoints are unavailable, the pair outcome is unavailable, not imputed.
- If no fresh target flip occurs early enough to enter before the horizon cap, that leg remains cash for the paired comparison and its active leg return is zero. Retain the explicit no-entry status in the trade ledger.
- Pyramiding is disabled. No additional indicator filters, parameter search or post-result tuning.

### Return and paired benchmark

- Long trade return = exit open / entry open - 1.
- Short trade return = 1 - exit open / entry open.
- The paired Supertrend overlay allocates 50% notional to the selected gainer-long leg and 50% to the selected loser-short leg. An untriggered leg remains cash and contributes zero return.
- Passive paired benchmark uses the same event, same selected contracts, same horizon and same 50/50 allocation: 0.5 × (parent gainer forward return - parent loser forward return).
- Primary paired difference = Supertrend-managed pair return minus passive pair return, calculated only where both parent forward outcomes are available and both overlay leg statuses are either a completed trade or a valid no-entry state.
- Report conditional gainer and loser trade distributions separately from paired returns. Always report entry counts/rates and the paired event count to prevent low participation from being mistaken for strong unconditional performance.
- All results are gross price-only. Fees, slippage, funding, spread, depth, market impact and capacity are not established by this archive and must not be invented.

## Fixed event and horizon family

Reuse the parent tracker's exact six formation windows and six forward holding horizons:

L = {1, 3, 5, 7, 14, 30} and H = {1, 3, 5, 7, 14, 30} observed daily intervals.

This is a fixed 36-cell family. Do not change the parent event selection or holding endpoint mapping. Apply a circular moving-block bootstrap to the date-ordered paired incremental-return sequence with 30-observation blocks, 5,000 replications and seed 20261217. Apply Holm correction across all 36 cells. Keep missing paired events in the date sequence as missing bootstrap observations rather than compressing time.

## Required outputs

Persist under research/experiments/20261216-multi-window-extreme-gainer-loser-tracker/supertrend_overlay/:
1. A human-readable preregistration.
2. Six event-level trade ledgers (one per formation window), with event identity, selected symbols, trend state at event, flip timestamps, next-open entry/exit timestamps, prices, signed returns, exit reason, delay and holding intervals, both leg statuses, paired active/passive returns and incremental return.
3. A machine-readable 36-cell summary and readable results report.
4. An independent raw-archive reproduction report and checksum ledger.
5. Deterministically compressed gzip CSV ledgers, with source and output SHA-256 hashes, row counts and byte counts.

The parent tracker output must retain all original 6×6 event-study results and existing one-day compatibility. New overlay metrics must not be inserted into predictive-alpha leaderboards or presented as a standalone validated predictive mechanism.

## Verification and acceptance gates

- Keep the existing pinned source archive, cohort, coverage and parent tracker checks intact.
- Add deterministic unit tests for ATR warm-up/seed, daily-gap resets, initial-state-not-a-flip, fresh-flip entry, next-open execution, opposite-flip exit, horizon cap, already-aligned/no-new-flip non-entry, too-late flip, long/short return signs and missing horizon endpoints.
- The primary overlay must be reproducible byte-for-byte from the same pinned source and parent event ledgers.
- The independent checker must read/re-hash the pinned raw archive and independently recalculate Supertrend state, event-level entry/exit decisions, execution timestamps, paired returns and all 36 summary cells through a materially separate pandas implementation. It must not import or call the primary Supertrend implementation.
- Compare every event/trade field and every summary metric; any mismatch is a hard failure, not a tolerance adjustment.
- Run the existing GitHub Actions offline research-state workflow through its already-authorized main-branch push trigger. Do not modify its schedule, dispatch behavior or the wake-up automation.
- Read back the successful action run, resulting main commit and retained output hashes before marking complete.
- If an autonomous execution dependency fails, record BLOCKED_AUTONOMOUS and retain the evidence. Do not weaken the frozen design or ask for human intervention.

## Boundaries

No fresh MEXC requests, APIs, external data, future capture, protected-panel access, workflow schedule/dispatch changes, wake-up automation changes, credentials, proxy/VPN/IP rotation, trading, capital deployment, live or forward paper simulation, or human-operated steps. Use only the already-pinned archive and autonomous repository paths.

## Interpretation boundaries

The selected events overlap in time and symbols can repeat. The ledgers are event-level conditional comparisons, not a capital-constrained portfolio. The later exploratory parent-tracker dates are not an untouched holdout. This study can describe whether daily Supertrend entries/exits improve or worsen these selected events under gross OHLC open-to-open assumptions; it cannot establish executable profitability or validated alpha.
