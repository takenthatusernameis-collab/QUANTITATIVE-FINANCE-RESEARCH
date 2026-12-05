# Session report — RBA daily EER artifact access disposition

**Timestamp:** 2026-12-05T11:49:32Z  
**Starting main:** 184e174214d6b7902ca02bb6df0ee8775cc1d8eb  
**Task:** QFR-2026-12-05-RBA-REALTIME-DAILY-EER-CROSS-COUNTRY-DISPERSION-SOURCE-01

## Verified official documentation

- The RBA readme identifies the supplementary archive and says Section 2's daily EER dataset is in `Daily_EERs.zip`; the top-level supplementary archive URL is the one frozen in the task.
- The official data page says the daily dataset contains real-time monthly vintages of daily bilateral and effective exchange rates, nominal and real. It describes the vintages as information available at each month-end and explains that the purpose is to reflect publication delays in CPI and trade weights.
- The readme specifies one CSV per country, keyed by ISO-3, in each folder. `Daily_NEER` and `Daily_REER` contain monthly-vintage columns. Vintages use NER, nowcast CPI and trade weights available at midnight on the final day of the vintage month.
- `Daily_NEER_actuals` and `Daily_REER_actuals` contain target actuals built using June 2023 NER/CPI while retaining the trade-weight regime applicable to the forecast period.
- Daily bilateral exchange rates are not supplied because of third-party provisions. This is a material usage/rights distinction; no blanket reuse permission for every input is inferred.
- The RBA paper itself evaluates EER forecasts using real-time daily data. This is substantial direct literature overlap. The proposed cross-country dispersion target may be distinct, but novelty is not established by the readme alone.

Official sources:
- https://www.rba.gov.au/publications/rdp/2025/2025-09/read-me.html
- https://www.rba.gov.au/publications/rdp/2025/2025-09/data.html
- https://www.rba.gov.au/publications/rdp/2025/2025-09/rdp-2025-09-supplementary-information.zip

## Exact artifact-access attempts

- The documented ZIP URL was attempted with the container download utility; the download failed before a file was created.
- A direct Python HTTPS request to the same exact URL failed before HTTP with `Temporary failure in name resolution`.
- The web reader could retrieve both official HTML documentation pages, but opening the exact ZIP URL returned an internal access error.
- No HTTP status, response headers, byte count, archive bytes or checksum were obtained. These are execution/access failures, not an RBA HTTP rejection and not evidence that the RBA source itself is invalid.
- No nested `Daily_EERs.zip` was extracted or inspected. Country count, ISO-3 coverage, CSV headers, date ranges, missingness and actual vintage columns remain unknown.

## Runner/authorization reconciliation

- Current main has no RBA-specific source-preflight workflow in `.github/workflows`.
- The mainline PR #15 bridge is open/draft and its exact owner-comment allowlist has no RBA command. It accepts only listed commands.
- No owner-authored RBA command was present, and no workflow was dispatched or created. The access failure is now sufficiently diagnosed to propose a future fixed-target, least-privilege, exact-SHA runner route, but that route requires an owner-authored allowlist command on main. This session did not impersonate owner authorization or bypass the bridge.
- The existing task's Cycle 2 is explicitly conditional on Cycle 1 first establishing that the artifact is downloadable and structurally usable. That prerequisite was not met; no Cycle 2 reconciliation or model work is authorized under this task.

## Disposition

Close the source-only task early as **INCONCLUSIVE / INFEASIBLE — ARTIFACT ACCESS NOT ESTABLISHED IN AVAILABLE RUNTIME**. This is not a performance NO-GO and does not reject the RBA data itself. Do not substitute third-party mirrors, current-vintage BIS data or a different source under this identity.

A follow-on would need a new, separately timeboxed task and explicit owner authorization for a fixed-target runner to retrieve only the official RBA archive, capture HTTP metadata and SHA-256, inspect the nested ZIP, and then apply the original country/vintage/target/rights gates. No model, preregistration, backtest, holdout inspection or trading claim is authorized.

## Research-production accounting

No real-data hypothesis backtest was completed in this session. This source preflight does not satisfy the repository's daily real-data backtest minimum. Record the target as missed rather than fabricating a result or weakening admission standards.

## Repository changes

- Marked the RBA source-only task closed in the task file, active queue and hypothesis registry.
- Updated the README operating state to identify the exact unresolved access gate and prohibit an unauthorized retry.
- Added this evidence and handoff report.
