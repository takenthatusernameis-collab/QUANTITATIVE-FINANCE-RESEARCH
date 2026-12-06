# BIS LBS Currency-Claim Dispersion → FX Realized Volatility: Source Preflight

**Task type:** pre-admission candidate source/target feasibility and novelty screen  
**Candidate ID:** `CAND-2026-12-05-BIS-LBS-CURRENCY-CLAIM-DISPERSION-FX-VOL`  
**Status:** ACTIVE — CYCLE 1 OF 2; NOT SOURCE-ACCEPTED; NOT AN ADMITTED HYPOTHESIS  
**Difficulty:** LOW  
**Start:** 2026-12-06T05:40:00Z  
**Maximum substantive cycles:** 2  
**Implementation deadline:** 2026-12-08T05:40:00Z  
**Final conclusion deadline:** 2026-12-08T05:40:00Z

## Objective

Determine whether official BIS Locational Banking Statistics (LBS) can support a reproducible, point-in-time measure of cross-currency dispersion in international bank claims and whether an independent daily FX target panel can support a strictly forward realized-volatility forecast.

This is source and design feasibility only. It is not hypothesis admission. No model, backtest, holdout inspection, PnL or trading claim is authorized.

## Candidate mechanism (not frozen)

Uneven changes in international bank balance sheets across reporting jurisdictions and currencies may proxy for heterogeneous funding/intermediation retrenchment. The candidate prediction is that higher cross-sectional dispersion in currency-specific break- and exchange-rate-adjusted changes in cross-border bank claims precedes higher realized FX volatility, beyond lagged currency volatility and broad dollar conditions.

The exact feature aggregation, currency universe, target currency orientation, forecast horizon and baseline must not be selected by inspecting target performance. Freeze them only after source coverage and novelty review.

## Official starting points

- BIS LBS overview: https://data.bis.org/topics/LBS
- BIS LBS tables and dashboards: https://data.bis.org/topics/LBS/tables-and-dashboards
- BIS LBS data: https://data.bis.org/topics/LBS/data
- BIS API/tools documentation: https://data.bis.org/help/tools
- BIS currency-choice research: https://www.bis.org/publ/work1184.pdf
- ECB euro foreign-exchange reference rates: https://www.ecb.europa.eu/stats/policy_and_exchange_rates/euro_reference_exchange_rates/html/index.en.html

The BIS says LBS measure internationally active banks' cross-border claims/liabilities across counterparties in more than 200 countries, capture around 95% of cross-border banking activity, and provide currency breakdowns. Break- and exchange-rate-adjusted changes approximate underlying quarterly flows. Reporting breaks, changes in population/methodology and subsequent revisions are explicit concerns. These properties make the source interesting but do not establish point-in-time acceptance.

## Cycle 1 — bounded source, target and novelty screen

1. Inspect the official BIS API/table metadata and identify exact series dimensions for currency, reporting jurisdiction, counterparty residence/sector, instrument and measure. Distinguish stocks from break- and FX-adjusted changes.
2. Establish earliest and latest observations, quarterly continuity, currency/jurisdiction coverage, missingness, duplicate keys, units and any classification/series breaks.
3. Determine actual publication dates and time-of-day for each release; identify whether historical first-release vintages or dated release files are available. Current revised downloads are not proof of point-in-time availability.
4. Quantify revision treatment, reporting-population changes and the effect of breaks on any cross-sectional dispersion measure. Do not bridge series mechanically without an official methodology.
5. Independently inspect a daily FX target. ECB reference rates are a candidate, not an accepted assumption. Establish exact currency coverage, quote direction, business-day calendar, full history, correction policy, publication time and lawful reuse terms.
6. Align each quarterly feature only to information demonstrably public before the target window. Define a conservative post-release lag; no same-day use without timestamp evidence.
7. Estimate the number of eligible non-overlapping forecast origins after currency coverage, missingness and purge rules. Quarterly frequency may constrain power; do not disguise this with overlapping observations treated as independent.
8. Compare against BIS and academic work on international bank claims, currency choice, global dollar funding, cross-border bank flows and FX volatility. The novelty claim must be incremental and materially distinct, not merely a new parameterization of known global-liquidity measures.

Persist a metadata-only evidence manifest and exact failure reasons. Do not commit raw data unless source terms expressly permit it.

## Cycle 2 — one material unresolved issue or close

Only one material uncertainty may receive Cycle 2. Use a materially different, already-authorized official representation or resolve a specific source/vintage/target gap. No unchanged retries, no self-authorized runner, no modification of PR #15 or its listener, and no new bridge command.

If no authorized route exists, close the candidate INCONCLUSIVE/INFEASIBLE and preserve the precise re-entry condition.

## Acceptance and authorization

- Feature and target sources are assessed independently.
- Accept only after history, schema, coverage, identifiers, publication timing, revision/vintage policy, legal terms and target alignment pass.
- A successful download is not source acceptance.
- A completed source preflight with NOT_ACCEPTED/INCONCLUSIVE is useful evidence, not a backtest.
- No preregistration, model or backtest until both sources pass and novelty/multiplicity review is complete.
- Use local/public access first. GitHub Actions may be used only through an existing exact-SHA owner-authored allowlisted command. Do not create or alter commands to authorize this task.
- Stop on access-control, regional, legal or terms restrictions. No proxies, VPNs, IP rotation, alternate identities, private endpoints or new credentials.
- Do not change scheduled ChatGPT/app automation or external systems.
- Research only; no live orders or capital deployment.


## Cycle 1 evidence update — 2026-12-06

### Verified from current official documentation

- BIS LBS is quarterly and covers outstanding claims/liabilities of banks located in reporting countries, with counterparties in 200+ jurisdictions. The BIS describes roughly 95% coverage of cross-border banking activity. Currency breakdowns permit BIS-calculated FX- and break-adjusted changes that approximate quarterly flows. This is a country-aggregated, unconsolidated banking-office measure, not bank-level data.
- The current BIS overview identifies 29 October 2026 as the latest release (2026-Q2) and 7 December 2026 as the next release date. The BIS release calendar states data are released no later than the listed date; it does not establish a time-of-day. The 7 December entry is explicitly a 2026-Q2 revision, not a new reference quarter.
- BIS authorities may submit revisions at any time during a quarter; revisions are incorporated in the next scheduled publication. The 29 October 2026 revision note documents current-quarter revisions and large reporting breaks for Canada, Italy, Netherlands, Portugal and Spain. A current-vintage download therefore cannot be treated as a historical first-release panel.
- The official BIS SDMX REST API v2 provides data, availability, schema and structure queries, with CSV/XML/JSON representations. API access is public, subject to the BIS API terms. BIS statistics may be reproduced with source attribution and subject to the other permitted-use conditions.
- Official publication-table inspection reveals a material dimensionality mismatch:
  - A5 is broken out by reporting-bank location and includes currency only in broad categories (local currency, foreign currencies, and selected major currencies plus “other currencies”); it does not expose a complete reporting-country × individual-currency panel.
  - A1 exposes currency, instrument, counterparty residence and sector, but is a summary table rather than the needed reporting-jurisdiction × currency cross-section.
  - A6.1 exposes counterparty-residence × currency/instrument/sector detail, but aggregates across reporting-bank locations. It could support a different counterparty-country × currency construct, not the originally described reporting-jurisdiction × currency construct.
- Official table examples identify A1, A5 and A6.1 as BIS publication tables. Exact SDMX dataflow/series keys, complete historical availability and programmatic payload schema have not yet been retrieved or validated.

### Independent daily FX target screen

- ECB reference rates cover 30 currencies against EUR and are usually published around 16:00 CET each working day, except TARGET closing days. The ECB states that they are for information purposes and strongly discourages transaction use.
- The ECB page exposes full-history CSV ZIP/XML downloads and links to the ECB Data Portal bilateral exchange-rate time series.
- This is potentially adequate for a non-executable forecast target, but not proof of executable market returns. Quote orientation, complete historical coverage, holidays, missingness, corrections/revisions, permitted reuse and exact daily data timestamps still require a reproducible source audit.
- For any future forecast, use a conservative lag: do not start a target window on the BIS scheduled release date without an actual publication timestamp. The release calendar's “no later than” wording supports a date bound only; a next-business-day-after-release policy would need to be frozen and independently checked against ECB publication timing.

### Cycle 1 disposition

Feature source: **NOT ACCEPTED** (exact SDMX keys, full history, cross-dimension and vintage evidence not established). The original reporting-country × detailed-currency feature appears unavailable in the public A5/A1 table structure; A6.1 offers a materially different counterparty-country × currency construction that must not be silently substituted under this candidate identity.

Target source: **PROVISIONAL LEAD ONLY / NOT ACCEPTED** (official daily reference-rate history and approximate publication time documented, but no data payload, complete coverage audit, correction policy or reuse audit completed).

Candidate: **NOT ADMITTED**. No model, preregistration or backtest. Cycle 1 is complete; Cycle 2 is reserved for the single material question of whether an already-authorized official SDMX representation can recover the intended dimensions and series keys. No new runner, bridge command, PR #15 change or access workaround is authorized. If the exact dimensions are not present in the official data structure, close this candidate INCONCLUSIVE/INFEASIBLE and treat A6.1 as a new candidate requiring a new ID and comparative novelty review.


## Final disposition — 2026-12-06

**Closed early: INCONCLUSIVE / INFEASIBLE — NO ALREADY-AUTHORIZED CYCLE-2 ROUTE.**

Cycle 2 was not executed: the current PR #15 exact-command allowlist has no BIS LBS SDMX command or matching fixed-target workflow. No already-authorized route exists for the one permitted SDMX dimensionality/key check. No new runner, workflow, command, bridge edit or PR change was authorized. The original reporting-jurisdiction × detailed-currency feature remains unestablished; A6.1's counterparty-country × currency representation is a different construct and cannot be substituted under this identity. Feature and target remain NOT ACCEPTED; no hypothesis admission, model or backtest.

Re-entry requires a new timeboxed task and a materially different, owner-authorized fixed-target official SDMX route, or independent official evidence that the required reporting-jurisdiction × detailed-currency dimensions and exact historical series are available. Any A6.1 counterparty-country × currency design requires a new candidate ID and separate novelty review. This closure is not a performance rejection.
