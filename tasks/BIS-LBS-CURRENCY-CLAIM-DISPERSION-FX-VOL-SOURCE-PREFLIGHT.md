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
