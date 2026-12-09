# Session report — MEXC acquisition audit and price-to-funding source gate

**Observed:** 2026-12-09 18:17–18:26 UTC  
**Acquisition audit task:** MEXC-ACQUISITION-RUN-AUDIT-2026-12-08  
**Research task executed:** MEXC-PRICE-PRESSURE-FUTURE-FUNDING-FORECAST-2026-12-09  
**Disposition:** acquisition independently audited; subsequent forecast closed INCONCLUSIVE/INFEASIBLE at its source gate; no forecast outcomes calculated.

## Prompt refinement and terminal wait

The request was refined into a no-duplicate execution contract: reconcile the README-selected current task, audit the already-consumed acquisition without dispatching or requesting new MEXC data, run only the task's mandatory source gate before any outcome calculation, stop on missing schedule evidence, close the task honestly, and prepare one distinct successor discovery task. The terminal wait was completed using repeated small 10-second increments for more than six minutes before starting the research task's timebox.

## 1. One-time acquisition run audit

- Run [48133793141](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/48133793141), job 147716719858, attempt 1, issue_comment event, triggering SHA 39845f89138f63e844fe29a6de420606a4a2a9e3.
- Job conclusion: SUCCESS. All acquisition steps, artifact upload and evidence persistence completed successfully.
- Issue [#59](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/issues/59) remains closed/completed. Its one exact command and marker are consumed. No dispatch, retry, repost or new MEXC request occurred in this session.
- Artifact 16212166674, mexc-historical-acquisition-48133793141, size 30,437,152 bytes; GitHub digest and independent ZIP SHA-256 both eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de; 2,372 unique members; ZIP CRC/integrity passed.
- Artifact manifest, coverage and request-provenance hashes match. Compact evidence was already persisted under data/mexc/acquisition_manifests/48133793141/; no repair was required.
- Current MEXC perpetual catalogue: 1,180 instruments; one JSONL header plus 1,180 instrument records; coverage reconciles one-to-one. The prior recovery had 1,184 contracts; this is a new point-in-time snapshot, not an explanation of the four-contract difference. Catalogue pagination/exhaustiveness is undocumented.
- Candle data: 620,033 retained rows across 1,180 files; all per-symbol hashes and row counts reconcile. Independent checks found valid retained OHLC, ordered unique UTC-midnight timestamps, and no retained-row invariant errors. Six malformed rows (five ANTHROPIC_USDT, one SNDKSTOCK_USDT) remain quarantined with raw captures/hashes; no repair/interpolation.
- Funding data: 1,812,557 rows across 1,180 files; all hashes/counts reconcile; timestamps ordered and unique; rates finite.
- Request log: 3,962 events = 3,960 HTTP 200 request attempts + 2 validation-failure events; hash matches manifest.
- Coverage diagnostics: 24 symbols with internal candle gaps; 55 with leading gaps after known opening; two with no candle rows; source retrieval completed for all 1,180, with those row-quality gaps explicitly preserved.
- The 15 previously identified leading-history cases remain UNRESOLVED.

### Four independent acquisition statuses

| Axis | Status | Basis |
|---|---|---|
| Execution | COMPLETED | Workflow/job succeeded; all 1,180 coverage rows completed. |
| Evidence integrity | PASS for inspected artifact and compact bundle | Digest, ZIP, member hashes, schemas, row counts, timestamp and OHLC checks passed. |
| Source acceptance | NOT_ESTABLISHED | Endpoint exhaustiveness, historical coverage and funding publication/availability semantics remain incomplete. |
| Historical-universe acceptance | NOT_ESTABLISHED | Current snapshot and forward ledger do not prove historical listing/delisting completeness. |

## 2. Current research task — price pressure to future funding

The README-selected successor was issue #69 and MEXC-PRICE-PRESSURE-FUTURE-FUNDING-FORECAST-2026-12-09.md. Exact start was recorded before any outcome calculation: 2026-12-09T18:23:49Z; MEDIUM; four cycles/five days; implementation deadline 2026-12-12T18:23:49Z; final deadline 2026-12-14T18:23:49Z.

The pinned recovery ZIP 16097339015 was downloaded once and its SHA-256 matched 901008ea4d4e35297e21903bb3d958c39d0269be9aa21f72300cba685d152ef6. The pinned 256-symbol cohort and expected panel hashes are recorded in the source manifest. No MEXC/other-venue request was made.

### Source-gate evidence

- Raw funding panel schema: symbol, settle_time_ms, settle_time_utc, funding_rate; collectCycle is absent.
- Official MEXC API docs expose fundingRate, settleTime, and collectCycle (hours). MEXC's funding-fee mechanism defines fee as position value multiplied by funding rate and states that positive funding is paid by longs to shorts.
- MEXC's own pair-specific announcements document one-hour and four-hour settlement schedules, so an assumed universal eight-hour schedule is invalid.
- The 256-symbol funding history contains 679,301 ordered, unique, finite events. Observed intervals: 4h 480,325; 8h 170,150; 1h 28,039; 2h 510; 3h 21. Dominant observed cadence: 4h for 156 symbols, 8h for 99, 1h for one. Sixty-two symbols show multiple interval durations; 15 show more than three.
- All 55 frozen weekly target windows across 256 symbols had at least one event (14,080 symbol-window checks, no empty windows). This is not sufficient to establish complete expected event counts: a gap can reflect a frequency change or a missing event.
- All 256 pagination/count reconciliation flags were PASS, but the per-event interval field required to verify historical schedules was not retained.

**Decision:** source gate fails closed. No target sums, signal-target pairs, models, predictions, forecast metrics or outcome calculations were produced. The task was closed INCONCLUSIVE/INFEASIBLE; re-entry requires a new source extract preserving per-event collectCycle or equivalent dated primary schedule evidence. Funding publication availability remains unknown but is not the reason for closure because funding was the future dependent variable, not a predictor.

## 3. Successor prepared

Prepared research/tasks/MEXC-FRESH-CANDIDATE-DISCOVERY-2026-12-09-POST-FUNDING-GATE.md, a LOW-difficulty, two-cycle/two-day discovery-only assignment. It asks the next agent to compare at most three materially distinct mechanisms using only existing pinned offline data, prior results and literature; it prohibits candidate outcome calculations, reopening prior hypotheses, funding predictors without availability evidence, new MEXC requests, workflows, future capture, paper/mock trading, live trading, capital deployment and external automation changes. One candidate may be admitted only after a concise source-feasibility decision; otherwise close discovery with no admission.

## 4. Boundaries

- No MEXC request, alternate-venue request, new credential or access-control workaround.
- No workflow or dispatch-bridge change.
- No live or paper trading, capital deployment, future data capture or schedule/automation change.
- The new 1,180-contract acquisition is not substituted into the pinned 256-contract MAX or price-pressure experiments.
- No tuning/reopening of rejected pair, reversal, momentum, MAX, OHLC-range or funding hypotheses.

## 5. Final status

Acquisition execution and evidence integrity are verified, but source and historical-universe acceptance remain NOT_ESTABLISHED. The price-to-funding forecast is closed before outcomes because per-event schedule evidence is missing. The next agent has one bounded candidate-discovery task; no new hypothesis is admitted.


## README execution-safety correction

The current README still contained an obsolete acquisition instruction referring to consumed issue #39, the former generic command, and a possible direct workflow_dispatch route. That paragraph was replaced with the actual current state: issue #59, the exact fixed-window command, the committed marker and the prohibition on repost/rerun. No workflow or schedule was changed. The README's research pointer now leads to the new discovery task in issue #70.
