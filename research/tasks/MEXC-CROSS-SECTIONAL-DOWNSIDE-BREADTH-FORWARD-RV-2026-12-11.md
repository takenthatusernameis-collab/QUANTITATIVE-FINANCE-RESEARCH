# Next mandatory hypothesis test — cross-sectional downside breadth → forward group RV

**Task ID:** MEXC-CROSS-SECTIONAL-DOWNSIDE-BREADTH-FORWARD-RV-2026-12-11  
**Status:** READY FOR NEXT AGENT  
**Priority:** HIGH — mandatory empirical test  
**Difficulty/timebox:** MEDIUM; maximum 4 substantive cycles or 5 calendar days  
**Mode:** existing pinned MEXC Futures archive only; no new market-data requests

## Reconcile first
Read current README, latest main, experiment registry, alpha leaderboard and prior results. Do not tune/reopen category×quote HHI → forward RV (inconclusive), same-category lagged-return diffusion (rejected), HAR-RV (inconclusive), turnover surprise (forecast-only advance), or any other closed mechanism.

## Hypothesis
Within each MEXC asset-category × quote-denomination group, a high breadth of negative prior-day returns predicts higher next-five-session group realized variance beyond trailing group RV20, requiring 20 consecutive daily return intervals (21 consecutive closes); never bridge missing dates. Mechanism: broad downside participation reflects common stress / synchronized selling pressure; it is not trading-activity concentration or peer-return diffusion.

Signal: fraction of point-in-time signal-ready members with strictly negative prior-day close-to-close log return. Freeze the exact timestamp convention and require all inputs through decision date t only. Baseline: group mean trailing-20-session realized variance calculated only from 20 consecutive daily return intervals (21 consecutive closes); never bridge missing dates. Target: mean member sum of next five consecutive daily squared log returns. Augmented model: baseline + lagged downside breadth + group fixed effects.

## Universe and data
- Only Actions run 48133793141 / artifact 16212166674; ZIP SHA-256 eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de.
- Verify ZIP SHA, CRC, manifest, 1,180 catalogue records and exact Trend Quality eligibility (1,167).
- Preserve all categories, quote/settlement denominations and all eligible symbols in the universe ledger. Do not mix quote denominations.
- Use only existing candles; no funding predictor, no new requests.
- Category×quote group-date readiness: at least 10 signal-ready members, at least 10 forward-complete target members and at least 80% target coverage. Compute the signal before looking at target availability.
- Five consecutive daily forward returns; no missing date may be bridged.

## Freeze before outcomes
1. Compare at most two genuinely distinct formulations; score six 0–2 priority components and explain selection.
2. Freeze signal, baseline, target, information cut-off, sample, date split, purge, metric, group-readiness and block-bootstrap method before target/outcome analysis.
3. Use training decision dates through 2023-12-26 and OOS 2024-01-01 through 2026-12-03, with five-session purge; if a data-availability limitation requires a change, document it before outcome calculation.
4. Primary metric: date-first group QLIKE. Fit on training only. Use circular seven-date moving-block uncertainty (at least 2,000 replications, deterministic seed).
5. Report category/quote input coverage separately from model-ready and OOS group coverage. Explicitly disclose if only crypto/unclassified groups survive.
6. Re-run independently from the exact pinned archive; require deterministic result reproduction.

## Required disposition
TEST_COMPLETED_ADVANCE, TEST_COMPLETED_REJECT or TEST_COMPLETED_INCONCLUSIVE. Forecast-only is never trading alpha. Update experiment registry, README, separate alpha/predictive leaderboard and timestamped report. Preserve negative/inconclusive history. Prepare one successor only after the actual test.

## Boundaries
No new MEXC/other-venue requests, workflow changes/dispatches, future capture, paper/mock trading, live trading, capital deployment, credentials, schedule/cron or external automation changes. Do not access protected separate 256-panel indices 584–730. Keep source and historical-universe acceptance NOT_ESTABLISHED.