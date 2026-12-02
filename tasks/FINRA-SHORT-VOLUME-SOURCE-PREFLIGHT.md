# FINRA Reg SHO Daily Short-Volume Source Preflight

**Candidate ID:** `QFR-2026-12-02-FINRA-OFFEX-SHORT-VOLUME-DISPERSION-INDUSTRY-RV-01`  
**Status:** ACTIVE — source-only feasibility; hypothesis remains IDEA / NOT ADMITTED  
**Difficulty:** LOW  
**Timebox start (UTC):** 2026-12-02T19:55:29Z
**Maximum substantive cycles:** 2  
**Implementation deadline (UTC):** 2026-12-04T19:55:29Z
**Final research conclusion deadline (UTC):** 2026-12-04T19:55:29Z
**Expiry rule:** Close unresolved source feasibility as INCONCLUSIVE/INFEASIBLE; do not infer a performance NO-GO.

## Candidate question (not admitted)

A candidate mechanism is whether cross-sectional dispersion in per-security FINRA off-exchange short-sale execution-volume shares contains incremental information about subsequent cross-industry realized return dispersion, beyond the target's own volatility history and the aggregate market-wide short-volume ratio.

This is only an idea for novelty review. It is not a claim that short executions predict bearish returns. FINRA's field is execution volume reported to FINRA trade reporting facilities, not short interest, outstanding short positions, or all-exchange consolidated volume. The same execution volume can be associated with liquidity provision or liquidity demand. No model or target construction is authorized by this source screen.

## Distinction and novelty checks

- Distinguish the execution-volume measure from SEC fails-to-deliver data (already rejected) and from Cboe market-center volume data (already screened with unresolved publication/vintage and participant taxonomy issues).
- Do not use the documented FINRA Reg SHO API as a historical archive: FINRA documents that dataset as rolling 12-month data only.
- The possible candidate is a cross-sectional dispersion aggregator, not a generic short-sale/return relation. Review research on short-sale flows, off-exchange executions, short-volume ratios, liquidity provision and market-wide commonality before any preregistration. Novelty is unverified.
- Any future feature must include explicit denominators, treatment of short-exempt quantity, market-code scope, symbol eligibility, delisted securities, corporate actions and daily coverage. No CUSIP/SIC join is assumed or authorized in this source-only stage.

## Cycle 1 — representative historical-file reachability and schema

Probe the public daily-file URL pattern on a GitHub-hosted runner at these representative regular-session dates:

- 2009-08-03
- 2013-01-02
- 2018-01-02
- 2020-03-16
- 2023-08-01
- 2025-01-02
- 2026-11-30

The candidate route is `https://cdn.finra.org/equity/regsho/daily/CNMSshvolYYYYMMDD.txt`. A successful current sample does not prove historical coverage. Record HTTP status, returned URL, byte length, SHA-256, ETag/Last-Modified/content type, row count, distinct-symbol count, market-code counts, invalid rows, duplicates, volume hierarchy checks and parser disposition. Parse decimal quantities with Decimal precision; FINRA's user guide says NMS-stock quantities may include six-decimal fractional shares in files dated on or after 2026-02-23. Keep raw source rows in runner memory only; do not commit, publish or persist security-level data.

## Cycle 1 disposition — 2026-12-02

Runner preflight [#46957848310](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46957848310) completed successfully and persisted [metadata-only manifest](../reports/generated/finra-short-volume-source-preflight/46957848310/preflight.json). Exact-SHA checkout and all deterministic/dispatch-contract tests passed. Seven dates were tested: 4/7 HTTP 200; three older dates (2009-08-03, 2013-01-02 and 2018-01-02) returned HTTP 403 with zero response bytes. Treat these as unavailable objects/statuses only: the result does not distinguish absent objects from policy denial. The 2020-03-16, 2023-08-01, 2025-01-02 and 2026-11-30 objects each contained roughly 8,200–12,400 unique symbols and all had valid headers, no duplicate day/symbol keys, no volume-hierarchy violations and no unknown market codes. Each contained one row with a date-mismatch/nonconforming shape, not yet classified. No raw file or security-level value was persisted. Evidence remains NOT_ACCEPTED; historical completeness, first publication/revision and data-use terms are unverified.

## Cycle 2 — conditional historical coverage and policy review

The second and final source-only cycle tests 2019-01-02, 2019-12-31, 2020-01-02, 2021-01-04, 2022-01-03, 2024-01-02 and 2026-11-30 to locate the accessible-history boundary. It adds a value-free row-shape diagnostic, distinguishing date-only/non-security trailer rows from symbol-less rows carrying volume/market data. The diagnostic must not emit raw cells or security identifiers. Rows with substantive fields but no symbol or mismatching trade date remain invalid.

This cycle also investigates:
- whether a FINRA-controlled historical index or archive inventory exists;
- whether the observed CDN URL scheme and retained files are documented as complete;
- first-publication timestamps and correction/revision policy;
- exact terms governing research use, storage, derived aggregate publication and redistribution;
- full regular-session / trade-reporting-facility coverage, market-code history and any reporting regime changes;
- whether this data can be used without paid access, API credentials or an organization-level entitlement.

Cycle 1 is complete; this is cycle 2 and the final allowed source screen. Do not access paid FINRA API endpoints or provision credentials. Do not persist raw files or security-level rows in GitHub artifacts. If this two-cycle source route cannot resolve the policy blockers, close it rather than add more wrappers or retries.

## Cycle 2 — conditional historical coverage and policy review

Only if representative samples across eras are available and parse cleanly, use the second cycle for a bounded set of additional years and an explicit investigation of:
- whether a FINRA-controlled historical index or archive inventory exists;
- whether the observed CDN URL scheme and retained files are documented as complete;
- first-publication timestamps and correction/revision policy;
- exact terms governing research use, storage, derived aggregate publication and redistribution;
- full regular-session / trade-reporting-facility coverage, market-code history and any reporting regime changes;
- whether this data can be used without paid access, API credentials or an organization-level entitlement.

No more than two substantive cycles. Do not access paid FINRA API endpoints or provision credentials. Do not persist raw files or security-level rows in GitHub artifacts. If this two-cycle source route cannot resolve the policy blockers, close it rather than add more wrappers or retries.

## Hard disposition gates

- `execution_status` distinguishes a successfully completed negative source screen from network/runtime/parser errors.
- `source_acceptance` remains `NOT_ACCEPTED` at this stage regardless of sample success because historical first-publication/revision policy, completeness and data-use terms remain to be established.
- `hypothesis_status=IDEA_NOT_ADMITTED`, `model_status=NOT_RUN`, `backtest_status=NOT_RUN`.
- Missing historical samples, incomplete coverage, unexplained schema/volume issues, or unverified rights mean INCONCLUSIVE/INFEASIBLE for this exact route.
- No preregistration, model fit, target calculation, PnL, ranking, holdout access or trading claim is authorized.
