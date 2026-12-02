# Session wake-up — 2026-12-02T125801Z: Cboe implied-correlation source preflight admission

## Objective

Reconcile current main, confirm the prior daily empirical KPI and empty active queue, then admit one bounded, source-only screen for a materially different options-implied correlation term-structure hypothesis. No backtest is warranted because the 2026-12-02 daily minimum was already met by CFTC TFF run #46780148747.

## Initial repository state

- Main at start: `ed525fdb32d70a1cc5865202945a92527b39ba54`.
- Active queue was empty; no admitted hypothesis or bounded source/engineering task remained active.
- All recent Actions runs were completed; no concurrent owner or duplicate experiment was identified.
- PR #15 remained open and draft.
- The previous CFTC TFF top-four breadth / VIX realized-variance hypothesis was closed REJECTED. Its holdout must not be reused.
- The H.8/Bank of Canada, OFR/ECB, H.10, DOL, CFTC Weekly Swaps and CFTC cleared-margin source routes remain closed under their existing identities.

## Candidate and rationale

Candidate: `QFR-2026-12-02-CBOE-IMPLIED-CORRELATION-TERM-STRUCTURE-INDUSTRY-RC-01`.

The proposed feature is the live Cboe implied-correlation term-structure slope (COR1Y-COR1M). The target is next-20-session realized average correlation across the full 49-industry daily portfolio panel. The mechanism differs from prior macro, funding, positioning and repo-spread experiments. A bounded literature screen found related correlation-risk-premium and implied-correlation-term-structure work, so novelty remains provisional and requires broader review before any model admission.

The source screen explicitly treats the Cboe top-50 constituent basket versus the 49-industry target as a material proxy mismatch. Only live Cboe observations from 2022-03-18 onward are eligible; pre-launch back-tested history is excluded.

## Frozen source-only task

- Difficulty: LOW.
- Start: 2026-12-02T12:58:01Z.
- Maximum substantive cycles: 2.
- Implementation deadline: 2026-12-03T12:58:01Z.
- Final conclusion deadline: 2026-12-04T12:58:01Z.
- Feature sources: official Cboe COR1M and COR1Y daily-history CSVs.
- Target source: Kenneth R. French 49 Industry Portfolios daily value-weighted returns.
- Mechanical gates: exact schema, unique dates, valid OHLC range, live launch date, freshness, at least 700 live observations per Cboe series, at least 99% Cboe date alignment, 49 target columns, at least 95% target-date completeness at 45 portfolios, and at least 700 common eligible dates.
- Hard unresolved gates: Cboe first-publication time, revision policy and research-use licensing; French current-vintage status; top-50-versus-industry target alignment.
- No model, backtest, PnL, strategy ranking or trading claim is authorized.

## Initial work

The repository changes add a standard-library parser, deterministic fixtures, an exact-SHA workflow, an owner-only PR #15 dispatch command, a timeboxed source task, and registry/queue/README entries. The workflow is read-only with respect to source providers and persists only a metadata manifest. The exact-SHA source run is pending; this report must be updated with its result before the session is considered complete.

## Daily KPI

The 2026-12-02 real-data backtest minimum was already met by [CFTC TFF concentration-breadth / VIX run #46780148747](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46780148747). No duplicate backtest was launched.
