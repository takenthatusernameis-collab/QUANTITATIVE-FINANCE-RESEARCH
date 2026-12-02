# FINRA Reg SHO daily short-volume source-screen opening

**Session timestamp (UTC):** 2026-12-02T19:55:29Z
**Starting mainline:** `5e25ed7600f05370e29b71924c37cb212c512205`  
**Control surface:** [draft PR #15](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/pull/15), retained open and in draft.

## Objective and current state

The current research queue was empty. No Actions run was in progress at inspection. This workstream's formal two-day timebox starts when the opening commit reached mainline at 2026-12-02T19:55:29Z; earlier prompt refinement and draft preparation do not consume a substantive research cycle. The December 2 daily empirical backtest minimum had already been met by the CFTC TFF top-four breadth / VIX experiment [run #46780148747](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46780148747), so no duplicate backtest was started.

A distinct source candidate was selected for a LOW, two-cycle, source-only feasibility test. The candidate remains IDEA / NOT ADMITTED. No model, target construction, PnL, ranking or holdout analysis is authorized.

## Source semantics and limits

FINRA's official Reg SHO dataset is daily short-sale aggregate volume by security for trades executed and reported to FINRA trade reporting facilities; FINRA documents the API dataset as a rolling 12-month period only. The separate public daily-file URL pattern is being tested, not assumed complete. FINRA's user guide describes Short Volume as reported short-sale and short-sale-exempt regular-session execution volume; Total Volume is all executed regular-session volume in the relevant FINRA-reported files. The daily series is not short interest, not a net short position and not all-exchange consolidated volume. The guide says NMS-stock files on or after 2026-02-23 may carry fractional share quantities to six decimals. The parser therefore uses Decimal.

Data-use terms, historical first-publication timing, correction/revision policy and full archive retention remain unresolved. The preflight records hashes/counts only and never persists raw files or security-level values. Source acceptance stays NOT_ACCEPTED even if representative samples succeed.

## Work added in this opening commit

- `research/finra_short_volume_source_preflight.py`: bounded seven-date download and metadata-only parser.
- `research/test_finra_short_volume_source_preflight.py`: deterministic parser and fail-closed regression tests.
- `.github/workflows/finra-short-volume-source-preflight.yml`: exact-SHA PR #15 dispatch, pinned runner, read-only preflight and guarded evidence persistence.
- `.github/workflows/chatgpt-control-pr-dispatch.yml`: fixed exact command mapping with source-SHA duplicate suppression.
- `research/test_control_dispatch_contract.py`: exact command/provenance regression.
- `tasks/FINRA-SHORT-VOLUME-SOURCE-PREFLIGHT.md`, `tasks/ACTIVE-QUEUE.md`, `research/HYPOTHESIS-REGISTRY.md` and README handoff.

## Verified / unverified at opening

**VERIFIED:** the source-task opening commit is `5e25ed7600f05370e29b71924c37cb212c512205`; the current admission-guard run #439 passed; no concurrent Actions runs; PR #15 open/draft; daily KPI already met by run #46780148747. FINRA guide field semantics and fractional-share change were reviewed.

**UNVERIFIED:** historical CDN file availability across years; completeness/retention; first-publication timestamps; file corrections/revisions; FINRA research-use and derived-data terms; literature novelty; any incremental predictive content.

## Next action

After the opening commit passed admission-guard run #440 and deterministic tests, dispatch the exact command `/qfr-preflight-finra-short-volume-source` via PR #15. Verify bridge and target run SHA provenance, inspect all seven sample outcomes and persist the metadata-only manifest. If source issues remain, use at most one materially different second cycle; otherwise close INCONCLUSIVE/INFEASIBLE. No model/backtest until separate source and novelty gates are met.

**Research versus operations:** this commit creates a timeboxed source-only screen for a fresh research candidate; it is not an empirical hypothesis result. The app-level ChatGPT scheduled automation was not inspected or changed.
