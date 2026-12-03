# ECB BLS weighting and runner-gate review

**Timestamp (UTC):** 2026-12-03T13:56:10Z  
**Repository state at start:** `958f776f1195734faf46c1a1c45f5a54ee8397ed`  
**Task:** [Fresh hypothesis discovery — ECB BLS source screen](../../../../tasks/FRESH-HYPOTHESIS-DISCOVERY-2026-12-02.md)  
**Status:** DOCUMENTATION / FEASIBILITY REVIEW ONLY; Cycle 2 exact-SHA runner preflight NOT EXECUTED  
**Candidate:** IDEA — NOT ADMITTED

## Work performed

Reconciled the current README, latest commits, active queue, task timebox, registry, recent Actions runs and live PR #15 control bridge. The sole active task remains the LOW, two-cycle ECB BLS country-level credit-standard dispersion → sovereign-spread realized-variance source screen. Cycle 1 is complete; Cycle 2 is pending. The fixed implementation/final-conclusion deadline remains **2026-12-04T21:02:00Z**.

The live control bridge allowlist has no ECB BLS or Eurostat command. The only currently available routes are exact pre-authorized commands for other fixed workflows. No arbitrary comment, manual dispatch, PR merge, bridge authorization change, new credential or scheduled-automation change was attempted. The required exact-SHA runner therefore remains unavailable for this source task.

## New official documentation findings

1. The ECB BLS portal's concept view exposes country-level series and shows many country filters with 333 series each; an example is `BLS.Q.DE.ALL.Z.H.H.B3.ST.S.FNET`. This is a visible catalogue example, not proof of complete history, stable cross-era keys or an exhaustive API inventory. [ECB BLS concept view](https://data.ecb.europa.eu/data/concepts/bank-lending-survey?tags_array%5B0%5D=Bank+lending+survey).
2. The official 2026 BLS user guide distinguishes country **unweighted** net percentages (`FNET`) from **weighted** net percentages (`BFNET`). It separately documents euro-area aggregation methods and response-frequency measures. [ECB BLS user guide](https://www.ecb.europa.eu/stats/pdf/bls_user_guide_202604.et.pdf).
3. This makes raw cross-country standard deviation of FNET an unsafe default. Different national bank sample sizes and composition can distort apparent dispersion. Cycle 2 must inventory FNET and BFNET availability, weighting semantics, sample/response metadata and country coverage per survey round. BFNET is a candidate measure, not automatically comparable or accepted; weighting does not itself solve changing sample composition.
4. The ECB SDMX API supports metadata-driven discovery and data retrieval. The portal also explains that some series are available only in the web-services/API layer, so a portal UI search or one visible series is not an exhaustive catalogue. [ECB API overview](https://data.ecb.europa.eu/help/api/overview); [portal data layers](https://data.ecb.europa.eu/help/how-do-ecb-data-portal-layers-work).
5. Eurostat's SDMX 2.1 API supports dataset, key and time-filtered queries, but the latest version only is exposed; when an observation is updated, the prior value is lost. This confirms the current-vintage limitation already recorded for `irt_lt_mcby_d`. [Eurostat SDMX 2.1 query guide](https://ec.europa.eu/eurostat/en/web/user-guides/data-browser/api-data-access/api-detailed-guidelines/sdmx2-1/data-query).

## Updated feasibility assessment

- **Feature availability:** plausible; exact SDMX keys, historical coverage and country-round completeness remain unverified on the authorized runner.
- **Feature comparability:** unresolved. FNET cannot be used as an unqualified dispersion measure; BFNET and sample metadata require explicit audit.
- **Feature vintage:** dated report pages/PDFs offer a contemporaneous anchor, but broad immutable country-panel reconstruction has not been demonstrated.
- **Target availability:** daily Eurostat country yields are technically discoverable, but current-vintage-only semantics do not establish point-in-time target vintages.
- **Target timing:** first publication/availability timing and common-calendar alignment remain unverified.
- **Hypothesis admission:** prohibited until all source and design gates pass.

## Disposition and next action

Cycle 2 remains pending and has **not** been counted as executed. This is not a source rejection and not a performance result. No model, backtest, holdout inspection, ranking, PnL or trading claim was produced.

The exact timebox is unchanged. If a fixed authorized exact-SHA runner route is still unavailable by **2026-12-04T21:02:00Z**, close the current discovery task INCONCLUSIVE/INFEASIBLE for execution/access, vintage and comparability constraints. Preserve the official daily-yield lead for a new separately timeboxed task; do not silently substitute a four-country PDF feature or treat BFNET as accepted without evidence.

## Repository changes

- Updated the active task with the FNET/BFNET comparability gate.
- Updated README with the same operational constraint and unchanged runner/deadline status.
- No workflow, bridge, permission, credential or PR state changed.
- No new hypothesis or timebox was admitted.

No daily backtest is claimed from this source/documentation work. The 2026-12-03 daily KPI was not established by this session.
