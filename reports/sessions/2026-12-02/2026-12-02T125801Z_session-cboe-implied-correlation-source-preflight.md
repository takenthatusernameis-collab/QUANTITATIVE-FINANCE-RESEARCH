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


## Cycle 1 result — exact-SHA runner

[GitHub Actions #46889516778](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46889516778) completed successfully with zero execution errors. The exact dispatched source SHA was checked out and the metadata-only manifest was persisted at [preflight.json](../../../reports/generated/cboe-implied-correlation-term-structure-source-preflight/46889516778/preflight.json).

- COR1M: 1,177 live observations, 4 invalid rows over the full 2006–2026 file, zero duplicates.
- COR1Y: 1,174 live observations, 7 invalid rows over the full 2006–2026 file, zero duplicates.
- Cboe date alignment: 99.237%; 1,171 common live observations.
- French target: 49 industries, 1,138 post-launch dates, 100% coverage at the 45-industry minimum; latest date 2026-09-30.
- Common eligible dates: 1,128, from 2022-03-18 through 2026-09-30.
- Feature source was NOT_ACCEPTED because the first parser counted invalid rows across the full history without classifying their dates. The manifest did not preserve those dates, so it is not known whether any are live.
- Target source was PROVISIONAL_ACCEPTED. Overall source acceptance remained NOT_ACCEPTED.

## Cycle 2 parser correction

Commit [2e3c948](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/commit/2e3c94867125840ca0529517c28ee50da09783fa) adds date-scoped invalid-row diagnostics and separate live duplicate counts. It does not relax the frozen live-data threshold; it prevents excluded pre-launch backfilled history from incorrectly failing a live-only study. The next exact-SHA run must record invalid-row dates and determine whether eligible live observations contain any defects.

The Cboe official vendor notice establishes COR1M and COR1Y's live effective date as 2022-03-18: https://cdn.cboe.com/resources/index_values/2022/03042022_CSMI_Index_Vendor_Notice_ImpliedCorr.pdf. Cboe's implied-correlation page describes the top-50 SPX basket: https://www.cboe.com/us/indices/implied. A related Cboe Main Channel EOD product page says its data are proprietary, prohibits external redistribution, and describes next-trading-day distribution shortly after 09:30 ET; exact applicability and internal-use terms for these specific CSMI files still require confirmation: https://datashop.cboe.com/main-channel-end-of-day-summary. The French target remains current-vintage. These are hard unresolved gates, independent of the mechanical download result.

