# Closed Task: OFR Collateral-Wedge Variation / ECB USD FX Target Source Preflight

**Status:** CLOSED — INCONCLUSIVE/INFEASIBLE after 2/2 cycles  
**Priority:** Medium  
**Difficulty:** LOW  
**Task ID:** `OFR-COLLATERAL-WEDGE-ECB-USD-FX-SOURCE-PREFLIGHT-2026-12-02`  
**Candidate hypothesis ID:** `QFR-2026-12-02-OFR-WEDGE-VARIATION-ECB-USD-FX-RV-01`  
**Started:** 2026-12-02T04:41:12Z  
**Maximum effort:** 2 substantive cycles / 2 calendar days; no extension  
**Implementation deadline:** 2026-12-03T04:41:12Z  
**Final conclusion deadline:** 2026-12-04T04:41:12Z  

## Objective

Determine whether an official, sufficiently complete and point-in-time-defensible ECB foreign-exchange reference-rate panel can serve as the target for a materially different research question: whether instability in the preliminary OFR tri-party agency/GSE-minus-Treasury collateral-rate wedge predicts subsequent broad USD FX volatility.

This is a **source-feasibility task only**. It does not admit the hypothesis, fit a model, inspect performance, or authorize a backtest.

## Candidate mechanism and target

The existing OFR source preflight (run [46327506183](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46327506183)) pinned the preliminary agency/GSE and Treasury repo-rate series and the SOFR effective-date calendar. The new candidate changes the feature from the wedge level to the five-observation RMS of its first differences. The current wedge level remains a control.

The target candidate is the median squared USD-cross log return across all available ECB-published currencies except USD, calculated over each consecutive ECB fixing interval. For each foreign currency, USD per currency is derived as USD per EUR divided by currency units per EUR; the EUR cross uses the published USD-per-EUR rate. USD itself is excluded. Each daily cross-sectional observation requires at least 20 currencies. No missing rate may be forward-filled, interpolated, or treated as zero.

## Source and timing architecture

1. Reuse the exact pinned OFR source through `research.ofr_collateral_wedge_sofr_dispersion.fetch_pinned_sources()`; do not re-download it through an alternate endpoint or change its accepted hash contract.
2. Retrieve the current ECB EXR daily all-currency series using SDMX key `D..EUR.SP00.A`, from 2018-04-02 through the current date.
3. Retrieve the same period with `includeHistory=true` in SDMX GenericData format. Parse historical versions and validity intervals, including `validFromDate`, `validToDate`, and action fields where supplied.
4. Probe the documented `updatedAfter` delta interface. Do not confuse a delta response with a complete historical vintage archive.
5. Compare first-version validity timestamps for recent USD observations with the ECB's usual around-16:00 Central European publication time. A database-validity timestamp is not automatically a public-release timestamp.
6. The OFR feature becomes available at 15:00 ET on the second subsequent SOFR business/effective-date index. ECB reference rates are normally published around 16:00 CET from a concertation around 14:10 CET, before that OFR availability time.
7. For baseline features, use the latest ECB fixing on or before the feature-availability date. Skip the first fixing interval after signal availability because it spans pre-signal time. The first target return must begin at the first ECB fixing after signal availability and end at the next fixing. Use the next five complete fixing intervals for the target.

ECB reference rates are informational fixings, not executable transaction prices. The resulting target is a forecasting proxy, not trading P&L.

## Acceptance criteria

- At least 1,800 usable ECB fixing dates across the requested history.
- At least 20 USD crosses with at least 95% historical date coverage.
- At least 99% of consecutive fixing intervals have 20 or more valid currency pairs.
- No duplicate currency/date observations; invalid/non-positive rates fail closed.
- At least 1,500 complete forecast-alignment windows after 22-fixing baseline history, five-observation wedge history, and five complete future FX intervals.
- The latest ECB fixing is no more than five calendar days old at retrieval.
- Every baseline endpoint is on or before feature availability; every target interval begins strictly after feature availability. The first post-signal interval that overlaps the signal time is skipped.
- The `includeHistory=true` response is parsed and its validity-time coverage, revision counts and recent publication-time alignment are reported.
- If at least 99% of history rows have validity timestamps, at least 95% of USD first-version observations across the full history align with the same-day 14:00–20:00 Central European publication window, and the recent five-date probe also passes, source acceptance may be `ACCEPTED`. If coverage/alignment pass and the recent probe passes but full-history timing does not, use `PROVISIONAL_ACCEPTED` with the limitation explicit. If the history response is unavailable/unparseable, the recent timing probe fails, or the coverage gates fail, use `NOT_ACCEPTED`.

## Bounded execution plan

- **Cycle 1:** run the exact-SHA source preflight workflow `ofr-ecb-usd-fx-source-preflight.yml` through the authorized control PR command `/qfr-preflight-ofr-ecb-usd-fx-source`. Inspect current CSV, full includeHistory response, validity intervals, recent publication-time comparison, currency coverage and aligned-window counts.
- **Cycle 2, only if needed:** use a materially different official ECB route or year-chunked history retrieval if the full-history response is oversized or its schema is incomplete. Do not retry an unchanged non-transient failure.
- Close after two cycles. If the source is accepted or provisionally accepted, close this source task and create a separate hypothesis preregistration with a MEDIUM 4-cycle / 5-day timebox before any model or backtest. If not accepted, close the candidate as source-infeasible and preserve the failure evidence.

## Research and repository boundaries

- No model, backtest, strategy performance inspection, trading recommendation, or live execution during this task.
- The daily real-data backtest minimum for 2026-12-02 was already met by [CFTC TFF backtest #46780148747](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46780148747); do not launch a duplicate.
- Keep raw ECB CSV/XML and derived rows in a short-retention workflow artifact only. Persist a metadata-only manifest to Git.
- No paid data, credentials, or live capital.

## Final disposition — 2026-12-02T05:13:57Z

**Closed early after the frozen 2/2 substantive-cycle cap; no timebox extension.**

1. [Run #46815313608](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46815313608) passed the 15 deterministic tests but failed before source retrieval because the workflow had not installed NumPy. Its error manifest is retained at `reports/generated/ofr-ecb-usd-fx-source-preflight/46815313608/preflight.json`.
2. Commit [105a1d2](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/commit/105a1d24136b6c445cb977f395ea6236c3a8bc4c) added the pinned dependency and a regression assertion; [admission guard #46815472594](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46815472594) passed.
3. [Run #46815553738](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46815553738) passed all 15 deterministic tests but failed before ECB retrieval because the live agency/GSE metadata hash differed from the pinned accepted hash (`c8a1204f…` expected; `f6d4eb4a…` observed). Its error manifest is retained at `reports/generated/ofr-ecb-usd-fx-source-preflight/46815553738/preflight.json`.

The second failure occurred inside the reused OFR feature loader before the data hash was checked and before any ECB current-series, `includeHistory`, or `updatedAfter` request. Therefore the ECB target source is untested, not rejected. No source acceptance is claimed.

The earlier OFR source preflight run 46327506183 retained only a metadata manifest, not raw source response bodies. Do not update the metadata hash or weaken the exact-snapshot gate. A future attempt requires a separate timeboxed task that first preserves and verifies the raw OFR metadata, preliminary series and disclosure responses in a short-retention artifact, then independently reruns the ECB target screen.

Candidate `QFR-2026-12-02-OFR-WEDGE-VARIATION-ECB-USD-FX-RV-01` remains IDEA — NOT ADMITTED. No model, backtest, performance inspection, causal/PnL claim, paid-data acquisition, credential use, live order or capital deployment occurred. The bridge command and manually dispatchable ECB workflow are retired; implementation, tests, manifests and this task remain for audit.

See the [canonical session report](../reports/sessions/2026-12-02/2026-12-02T051406Z_session-ofr-ecb-usd-fx-source-screen-disposition.md) and [active queue](ACTIVE-QUEUE.md).