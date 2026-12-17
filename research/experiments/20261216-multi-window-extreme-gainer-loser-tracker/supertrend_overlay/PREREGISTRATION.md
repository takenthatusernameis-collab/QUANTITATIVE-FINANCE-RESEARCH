# Preregistration — daily Supertrend overlay on extreme-gainer/loser events

**Frozen:** 2026-12-17, before Supertrend overlay outcomes are calculated.
**Parent event study:** 20261216-multi-window-extreme-gainer-loser-tracker
**Claim class:** event-conditioned historical strategy overlay; not a new signal-discovery experiment, forward simulation or tradable alpha.

## Research question

Once the parent event tracker has selected the top gainer and top loser at a completed UTC daily close, do fresh daily Supertrend entry flips and opposite-flip exits improve the subsequent event-specific holding-period results relative to passively holding the same selected gainer long and loser short?

This overlays the exact existing event identities and horizons. It does not rerank assets, change event timestamps, change holding periods or modify parent event-study results.

## Source constraint

Use only MEXC offline archive run 48133793141, artifact 16212166674, SHA-256 eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de. It contains daily UTC OHLCV, not 4-hour data. No intraday bars may be synthesized and no new source requests are permitted. Source acceptance and historical-universe acceptance remain NOT_ESTABLISHED.

## Indicator definition

Daily Supertrend, HL2, ATR period 10, multiplier 3.0. True range uses high-low for the first bar in each contiguous run, and thereafter the maximum of high-low and the two previous-close gaps. ATR is Wilder RMA seeded with the SMA of the first ten true ranges. Ten consecutive valid daily bars are required. Every missing calendar-daily bar resets the indicator. At first ATR readiness the initial state is bearish; that initialization is not a flip. Standard final-band ratchets apply; flips require a completed close strictly through the active final band.

## Event-conditioned rules

For the selected top gainer, enter long only after a fresh bearish-to-bullish flip on or after the event signal close. For the selected top loser, enter short only after a fresh bullish-to-bearish flip on or after the event signal close. In both cases execute at the next observed daily open after the flip. A state already aligned at event selection is not an entry.

Exit each entered leg at the next observed daily open after the first completed opposite flip following entry, provided that it is no later than the parent event's existing H-horizon endpoint. Otherwise exit at the exact parent H-horizon open. No same-close fills or intraday stop assumptions. Pyramiding is disabled.

Long return is exit/entry - 1. Short return is 1 - exit/entry. Each side is 50% of paired notional. A valid no-entry side remains in cash and has zero active paired return. Unavailable parent horizon endpoints remain missing and are excluded from paired comparisons, never imputed.

## Comparators and inference

Passive paired benchmark: 50% selected gainer long plus 50% selected loser short, using the parent tracker's exact H-horizon open-to-open returns.

Primary estimand: same-date Supertrend-managed pair return minus passive pair return. Report gainer and loser trade distributions, entry rates, active pair return, passive pair return, incremental return, number of paired events and duration separately.

The fixed family contains all 36 combinations of formation and forward horizons, each in {1, 3, 5, 7, 14, 30}. Use circular moving-block bootstrap, 30 date observations per block, 5,000 replications, seed 20261217, with Holm correction across all 36 tests. Keep missing event dates in the bootstrap chronology.

## Integrity, validation and reporting

Do not change the parent tracker's frozen 1,167-contract active cross-margin cohort, six formation windows, six forward horizons, ranking ties, event identities, next-open convention, original ledgers or existing L1 compatibility control. The parent result must remain byte-identical where the original builder outputs are concerned, apart from additive metadata and new overlay files.

Build primary Supertrend outputs from the raw arrays already verified by the parent builder. Independently re-read the pinned raw archive, re-hash selected candle members, independently compute Supertrend with pandas and reconstruct every event-level trade and each of the 36 summary cells. Hard-fail any mismatch. Persist six event ledgers, a 36-cell summary, readable report, independent evidence, checksums and deterministic gzip ledgers.

No fee, slippage, funding, spread, depth, impact or capacity inputs are available; results are gross price-only, event-level and not a capital-constrained simulation. Parent later-exploratory dates are not an untouched holdout. No predictive-alpha promotion.
