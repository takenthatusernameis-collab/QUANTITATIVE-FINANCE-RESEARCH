# Closed source-screen record: H.8 C&I share / Bank of Canada broad USD FX

**Candidate ID:** `QFR-2026-12-02-H8-CREDIT-COMPOSITION-BOC-USD-FX-RV-01`  
**Task:** `H8-CREDIT-COMPOSITION-BOC-FX-SOURCE-PREFLIGHT-2026-12-02`  
**Disposition:** CLOSED — INCONCLUSIVE/INFEASIBLE for this exact source route after 2/2 substantive cycles  
**Candidate status:** IDEA — NOT ADMITTED  
**Source acceptance:** NOT_ACCEPTED  
**Model/backtest:** Not run

## Final execution

The final exact-SHA source-preflight [run #46832056940](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46832056940) checked out source commit `bacd9b1d33c350b0dc4aaf0c15de227c9f33cde7`, completed with no execution errors, passed all 15 dedicated deterministic tests and uploaded the raw evidence in a 30-day Actions artifact (artifact ID `15581021004`). The metadata-only [manifest](../reports/generated/h8-credit-boc-fx-source-preflight/46832056940/preflight.json) was persisted by commit [8d83811](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/commit/8d8381167ffdbc82d81afaaafc036109cc54e0e8).

The preceding [admission guard #46831976777](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46831976777) passed **447 repository tests**, with ten existing optional-dependency skips. Earlier exact-SHA attempts in the same implementation cycle exposed workflow/parser integration defects; those were corrected before the final successful run.

## H.8 feature-source evidence — NOT_ACCEPTED

- ALFRED initial-release-only downloads produced 1,564 observations for each series, with identical weekly date sets from 1996-12-04 through 2026-11-18.
- There were zero duplicate dates, missing initial values, invalid observations or weekly frequency gaps.
- Only 1,554/1,564 ALFRED first-release dates matched the official H.8 release-date index. Ten dates remain unmatched for each series; no unsupported date substitution was made.
- The parser included an ALFRED page-footer “data source” row as a second seasonal-adjustment interval. This created false failures in the seasonal-adjustment label and metadata-contiguity checks. It is an implementation/parser limitation, not evidence that the underlying series actually changed seasonal adjustment.
- The three historical TOTLL title intervals were retained. The manifest records 1,563 differences between initial-release and current-history values for each series; initial-release observations were not replaced with current-vintage values.

The feature source did not pass its frozen release-date and metadata gates. No feature-source acceptance is claimed.

## Bank of Canada target-source evidence — NOT_ACCEPTED

- 2,473 daily observation dates from 2017-01-03 through 2026-12-01 across 26 foreign-currency series.
- After the stable-method start, 23–26 currencies were eligible; daily coverage with at least 20 currencies was 95.525%.
- 406 complete non-overlapping forecast windows passed, with at least 21 currencies in every target interval.
- There were zero duplicate dates and zero invalid/nonpositive/non-finite values.
- The hard revision/vintage gate failed. The documented Valet schema has no per-observation version/vintage field and the inspected OpenAPI/documentation exposed no authoritative per-observation first-release or revision-history endpoint.

The daily-average indicative FX rates are a forecast proxy only and are not executable transaction prices. The source cannot support the frozen historical point-in-time target requirement.

## Final decision and controls

The source-only task is closed **INCONCLUSIVE/INFEASIBLE for this exact route**, not REJECTED on forecasting performance. The candidate remains **IDEA — NOT ADMITTED**. No model was fitted, no backtest or PnL calculation was run, no strategy was ranked, and no trading activity occurred.

The exact owner-comment bridge command and manually dispatchable workflow have been retired. The parser module, its 15 deterministic tests, the immutable manifest, and historical reports remain for audit. The raw Actions artifact is short-retention (30 days). Do not retry this route or extend the two-cycle cap. A future attempt requires a materially different source architecture, a new task identity and a new difficulty-adjusted timebox.

The 2026-12-02 daily real-data backtest minimum was already met by the distinct [CFTC TFF concentration-breadth / VIX backtest #46780148747](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46780148747). This source-only task does not count as a backtest.

## Durable handoff

- [Task record](../../tasks/H8-CREDIT-COMPOSITION-BOC-FX-SOURCE-PREFLIGHT.md)
- [Active queue](../../tasks/ACTIVE-QUEUE.md)
- [Hypothesis registry](../../research/HYPOTHESIS-REGISTRY.md)
- [Source manifest](../generated/h8-credit-boc-fx-source-preflight/46832056940/preflight.json)
- [Final runner execution](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46832056940)
