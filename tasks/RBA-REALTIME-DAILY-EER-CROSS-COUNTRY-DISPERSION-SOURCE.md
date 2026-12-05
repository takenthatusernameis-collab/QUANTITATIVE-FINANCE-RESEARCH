# RBA real-time daily effective-exchange-rate panel — source feasibility

**Task ID:** QFR-2026-12-05-RBA-REALTIME-DAILY-EER-CROSS-COUNTRY-DISPERSION-SOURCE-01  
**Status:** CLOSED — INCONCLUSIVE / INFEASIBLE; OFFICIAL ARTIFACT ACCESS NOT ESTABLISHED; CLOSED 2026-12-05T11:49:32Z; hypothesis remains IDEA / NOT ADMITTED  
**Difficulty:** LOW; maximum two substantive cycles; hard expiry 2026-12-07T09:00:00Z  
**Started:** 2026-12-05T07:42:51Z

## Research lead

The Reserve Bank of Australia (RBA) December 2025 Research Discussion Paper RDP 2025-09 publishes supplementary daily effective-exchange-rate data with monthly real-time vintages. Its documentation says the daily dataset includes one CSV per country, monthly vintage columns for daily NEER and REER, and vintage inputs available as of midnight on each month's final day. The monthly-vintage construction explicitly accounts for CPI and trade-weight publication lags.

Official sources:
- [RBA data documentation](https://www.rba.gov.au/publications/rdp/2025/2025-09/data.html)
- [RBA supplementary-data readme](https://www.rba.gov.au/publications/rdp/2025/2025-09/read-me.html)
- [Supplementary information ZIP](https://www.rba.gov.au/publications/rdp/2025/2025-09/rdp-2025-09-supplementary-information.zip)
- [RBA paper abstract](https://www.rba.gov.au/publications/rdp/2025/2025-09.html)

The readme specifies Daily_EERs.zip, country CSVs keyed by ISO-3, folders Daily_NEER, Daily_REER, Daily_NEER_actuals and Daily_REER_actuals, and monthly vintage columns. The authors state that daily EER vintages use NER, nowcast CPI and trade weights available at the end of each vintage month. The actuals use June 2023 NER/CPI while retaining the trade-weight regime applicable to the forecast period.

## Candidate mechanism — not admitted

Cross-country dispersion in real-time daily REER momentum/volatility may contain incremental information about the next month's cross-country dispersion of realized NEER or REER returns, beyond a lagged target-dispersion baseline and global FX volatility.

This is only a novelty lead. The RBA paper already studies EER forecasting using daily real-time data; generic country-level EER predictability is therefore not novel. Any candidate must be materially different in its cross-sectional dispersion/risk-transmission target and must disclose this direct literature overlap. Do not preregister or backtest during this source-only task.

## Cycle 1 — inspect the exact public artifact

1. Download the official supplementary ZIP from the exact URL above; record retrieval time, HTTP status, byte count and SHA-256.
2. Enumerate ZIP members without extracting unnecessary material. Confirm the exact Daily_EERs.zip member, byte count and checksum.
3. Inspect all country CSV headers and date ranges. Establish country count, ISO-3 validity, duplicate dates, missingness, daily coverage, vintage-column count and vintage date semantics.
4. Verify that each vintage column contains only dates at or before that vintage's month-end, and that actuals can be aligned to genuinely future target windows without using future vintage columns.
5. Check the paper/readme's construction and actuals semantics, sample endpoints, exclusions, country eligibility and any usage/copyright restrictions.
6. Compare against all FX/EER-related registry entries and literature. Treat the RBA paper's own forecasting results as direct overlap, not as independent novelty evidence.

## Cycle 2 — bounded reconciliation

Only if Cycle 1 establishes that the artifact is downloadable and structurally usable, independently reproduce selected country/vintage rows from the CSVs, verify country/date coverage across early/middle/late vintages, and audit target construction, vintage-to-origin mapping and forward-only timing. Quantify the largest common-country panel. Do not run a model or inspect predictive outcomes.

If the ZIP is inaccessible or lacks the required data, diagnose once using the documented RBA route; do not substitute current-vintage BIS data or third-party mirrors. Stop after two substantive cycles.

## Acceptance gates

- Official RBA supplementary artifact retrieved and hashed.
- Daily panel structure, country universe and historical coverage independently verified.
- Monthly vintage columns and their end-of-month information sets correctly understood.
- Future target actuals are temporally valid and do not leak future information.
- Reproducible country eligibility and missingness thresholds.
- Usage terms compatible with internal research and evidence retention.
- Novelty assessment distinguishes the cross-sectional dispersion question from the RBA paper and all FX hypotheses in the registry.

Source acceptance is separate from execution success. A successful download is not source acceptance. If any gate fails, close INCONCLUSIVE/INFEASIBLE; do not promote the hypothesis.

## Protected constraints

No model, backtest, parameter search, holdout inspection, PnL claim, trading, paid data, private/account access, credentials, proxy/VPN/IP rotation, or live orders. Do not reopen closed MEXC or ECB tasks. Do not count this source task toward the daily real-data backtest minimum. Do not create a workflow or bridge command until the exact source task and need for runner execution are established; any future runner must be fixed-target, least-privilege, exact-SHA and owner-authorized through PR #15. Keep PR #15 open and draft.

## Closure / handoff

At expiry or after two substantive cycles, update the registry and queue with the exact source disposition and evidence. If source acceptance passes, a separate hypothesis preregistration and timebox are required before implementation. If not, retain the evidence and close; do not automatically extend.

## 2026-12-05 closure checkpoint — official archive access not established

- Official readme and data HTML pages were retrievable. They confirm that `Daily_EERs.zip` contains one ISO-3 CSV per country in each folder; monthly `Daily_NEER`/`Daily_REER` columns represent end-of-month information sets using NER, nowcast CPI and trade weights available at midnight on the final day of the vintage month. Separate actuals use June 2023 NER/CPI while retaining the trade-weight regime applicable to the forecast period.
- The exact top-level supplementary ZIP URL was attempted with the container download utility and failed before a file was created. A direct HTTPS request failed before HTTP with `Temporary failure in name resolution`. The web reader retrieved the official HTML but returned an internal access error for the exact ZIP URL. No HTTP status, headers, bytes, size or SHA-256 were obtained.
- No nested ZIP or CSV was inspected. Country count, ISO-3 universe, dates, missingness, vintage headers and target alignment therefore remain unverified. Usage terms for the dataset as distinct from the paper also remain unverified; third-party restrictions on daily bilateral exchange rates are explicitly noted by the RBA.
- The existing PR #15 bridge has no RBA command and current main has no RBA-specific source workflow. PR #15 remains open/draft. No unauthorized workflow or bridge modification was made.
- Cycle 2 was conditional on Cycle 1 establishing a downloadable, structurally usable archive. That prerequisite failed, so Cycle 2 was not authorized. The task closes early as INCONCLUSIVE / INFEASIBLE for artifact access, not as a performance NO-GO or a rejection of the RBA source.
- A follow-on requires a new task identity/timebox and an owner-authored, fixed-target, least-privilege, exact-SHA runner command on PR #15. No model, preregistration, backtest, holdout inspection or trading action occurred.
- This task did not satisfy the daily real-data backtest minimum.

See [session report](../reports/sessions/2026-12-05/2026-12-05T114932Z_session-rba-eer-artifact-access-disposition.md).
