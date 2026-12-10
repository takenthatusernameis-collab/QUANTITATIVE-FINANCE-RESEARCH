# Successor task — offline MEXC lifecycle and coverage evidence audit

**Task ID:** `MEXC-OFFLINE-LIFECYCLE-COVERAGE-EVIDENCE-AUDIT-2026-12-10`  
**Status:** READY — data-acceptance audit only  
**Difficulty:** MEDIUM  
**Maximum substantive cycles:** 4  
**Elapsed limit:** 5 calendar days  
**Mode:** existing committed evidence only; no market-data acquisition

## Objective

Determine whether already-committed MEXC catalogue, announcement-event, acquisition and coverage evidence can support a defensible point-in-time lifecycle/eligibility map for the pinned perpetual-contract panel. Resolve what can be resolved from existing evidence, quantify what remains unknown, and produce a precise re-entry decision for future cross-sectional research.

This task follows the 2026-12-10 candidate discovery, which found no sufficiently novel and data-credible hypothesis. It is not a strategy study and must not calculate candidate performance.

## Starting evidence

- Canonical operating contract: `README.md`.
- Independent dispersion audit: `research/experiments/20261209-cross-sectional-dispersion-vol-forecast/INDEPENDENT_AUDIT.md`.
- Exact pinned cohort digest: `79cf56bd20e48e99a48d34aa091769205cc78d4f531b975edb1740bf6c0ae9f0`.
- Rebuilt candle panel: 347,594 rows, SHA-256 `82e7b3f7599b90bcf178a72d66e098a03105c21ea1ffabfa5baff8adab0f9f24`.
- Rebuilt funding panel: 679,301 rows, SHA-256 `f9c5319a769870b6f6efe150bf21a9d96f84733acd9c6ec682720b52bc6c62ed`.
- Prior acquisition evidence reports 1,184 current perpetual catalogue records, 297 with missing/invalid openingTime at the earlier checkpoint, and unresolved leading-history cases. Re-fetch the committed manifests and use their actual current contents; do not assume these counts are unchanged.
- Source acceptance and historical-universe acceptance remain NOT_ESTABLISHED.

## Required work

1. Reconcile current `main`, all relevant committed MEXC catalogue snapshots, announcement index/article/event outputs, eligibility intervals, acquisition manifests, coverage tables and prior audit reports. Search for duplicate, stale, contradictory or superseded evidence before writing.
2. Build an evidence matrix for every pinned cohort symbol and, separately, every symbol in the latest committed perpetual catalogue. Preserve exact MEXC symbol identity and product type. Do not silently normalize aliases or merge contract generations.
3. For each symbol, distinguish:
   - observed catalogue membership and snapshot time;
   - MEXC-reported opening/creation time, if present;
   - announcement evidence for listing, suspension, delisting or contract migration;
   - observed first/last candle timestamps;
   - leading/internal/trailing candle gaps;
   - funding-history coverage and settlement timestamps;
   - whether evidence supports an eligibility interval, only a lower/upper bound, or no defensible conclusion.
4. Reconcile announcements to catalogue/data symbols conservatively. Record exact article IDs/URLs, publication timestamps, parsed event dates, raw/parsed hashes and confidence/reason codes. An announcement date is not automatically an effective trading timestamp. Keep ambiguous mappings unresolved.
5. Quantify the 297-openingTime issue and known leading-history gaps using current committed records. Separate missing metadata from evidence of pre-listing history, acquisition failure, endpoint retention limits and unknown causes.
6. Do not infer publication availability from funding settleTime. Funding can be classified as observed settlement history only unless separate committed evidence establishes when it became public.
7. Add deterministic tests for one-to-one symbol coverage, duplicate event handling, conflicting lifecycle evidence, ambiguous aliases, interval ordering, gap classification, unknown-state preservation and reproducible summary hashes.
8. Do not calculate returns, strategy outcomes, forecast targets, candidate diagnostics or model metrics. Do not read or parse indices 584–730 from the pinned candle panel; this task does not need price outcomes at all.
9. Do not make MEXC or other-venue requests, create workflows, dispatch jobs, capture future data, access credentials, or change external automation. Do not use another venue to fill missing lifecycle records.
10. Produce a machine-readable per-symbol evidence table, a concise audit report, tests and a clear acceptance decision. If the evidence cannot establish complete point-in-time membership, explicitly preserve NOT_ESTABLISHED and list the exact evidence needed to change that status.

## Acceptance criteria

- Every symbol in the pinned 256 cohort and every symbol in the latest committed perpetual catalogue has exactly one reconciliation row, with duplicates and unmatched records separately enumerated.
- Every inferred interval is traceable to a committed primary MEXC evidence record; no inferred effective date is silently treated as fact.
- Unknown, conflicting and missing states remain explicit.
- All candle/funding coverage summaries reconcile to the committed manifests without changing source files.
- Tests pass and repeated generation produces byte-identical machine-readable outputs.
- The report distinguishes current catalogue snapshot, observed historical activity, listing/delisting evidence, data availability and actual point-in-time eligibility.
- No source or historical-universe acceptance claim is made unless every relevant acceptance requirement is independently satisfied.

## Deliverables

- `research/experiments/20261210-offline-lifecycle-coverage-audit/REPORT.md`
- machine-readable symbol/event reconciliation outputs;
- deterministic tests and reproducibility hashes;
- a session report;
- a successor recommendation identifying the highest-value missing evidence or, if lifecycle uncertainty is materially resolved, a new hypothesis-discovery task.

## Boundaries

Read-only use of committed repository evidence. No live orders, capital deployment, credentials, private endpoints, alternate venues, proxies, VPNs, IP rotation, access-control bypasses, new market-data requests, workflows, future capture, paper/mock trading or external automation changes. Do not change the separate ChatGPT wake-up schedule.

**Difficulty/timebox:** MEDIUM — maximum 4 substantive cycles or 5 calendar days, whichever expires first. Tool calls, formatting and unchanged retries are not substantive progress.
