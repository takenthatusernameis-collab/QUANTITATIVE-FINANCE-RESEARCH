# CFTC TFF top-four concentration / VIX — bounded source preflight

- Status: ACTIVE — source feasibility only; no quantitative hypothesis admitted
- Candidate ID: QFR-2026-12-01-CFTC-TFF-TOP4-CONCENTRATION-VIX-RV-01
- Difficulty: LOW
- Start (UTC): 2026-12-01T23:49:35Z
- Maximum substantive cycles: 2
- Hard implementation deadline (UTC): 2026-12-02T23:49:35Z
- Hard final conclusion deadline (UTC): 2026-12-03T23:49:35Z
- Cycle 1: implement a reproducible official-source preflight and execute it on the authorized GitHub-hosted runner.
- Cycle 2: independently reconcile the manifest, decide source acceptance and either admit a separately preregistered hypothesis or close this exact source route.
- Expiry: close INCONCLUSIVE/INFEASIBLE if source, timing, universe or target gates remain unresolved; do not infer a performance NO-GO.

## Candidate question — not admitted

Does the cross-market breadth of elevated top-four gross position concentration in the CFTC Traders in Financial Futures (TFF) futures-only panel add information about the next five-session realized variance of the VIX index beyond a HAR-RV baseline?

This is a forecast-only research candidate. The feature is the fraction of eligible TFF contract markets whose largest-four-trader gross long or gross short concentration exceeds its own trailing 156-valid-weekly-report 90th percentile. It does not identify individual traders, common funds, causal influence or executable positions. The target is VIX index realized variance, not a trading return.

## Novelty screen

Existing work studies COT net-position shocks and volatility in individual currency futures, trader positioning and VIX-related risk flows in commodity futures, and concentration measures in futures risk premia or clearing-market microstructure. The candidate's proposed incremental question is narrower: whether the cross-market breadth of top-four concentration contains out-of-sample information about subsequent VIX volatility-of-volatility beyond VIX's own HAR-RV history. This is a candidate distinction, not a claim that the mechanism is wholly unprecedented. Reject it if the full literature review finds an equivalent test.

Relevant starting points:
- Wang (2002), [The effect of net positions by type of trader on volatility in foreign currency futures markets](https://doi.org/10.1002/fut.10021).
- Cheng, Kirilenko and Xiong (2015), [Convective Risk Flows in Commodity Futures Markets](https://doi.org/10.1093/rof/rfu043).
- [Futures Commission Merchants Concentration and Commodity Futures Market Microstructure](https://doi.org/10.1002/fut.70116), first published 2026-05-31.
- CFTC [TFF variable definitions](https://www.cftc.gov/MarketReports/CommitmentsofTraders/HistoricalViewable/cotvariablestfm.html).

## Frozen source screen

1. Feature source: official CFTC TFF Futures Only dataset gpe5-46if. Verify that official annual text-archive links exist for the sampled years; this bounded screen does not perform row-level archive/API reconciliation. Required fields: report date, contract market code, open interest, Conc_Gross_LE_4_TDR_Long, Conc_Gross_LE_4_TDR_Short, and Traders_Tot_All.
2. Target: official Cboe VIX daily history CSV, close only.
3. Study-history candidate: 2010-07-20 through 2024-12-31. The cutoff deliberately excludes the 2025 reporting interruption and the announced 2026 semiweekly publication transition.
4. Availability: CFTC says reports normally contain prior-Tuesday positions and are released Friday at 15:30 ET; federal holidays may delay one or two days. Use a conservative eight-calendar-day lag from the report/as-of date and begin the target strictly after that lag. This is an assumption supported by the normal schedule, not an exact historical release-date archive.
5. Explicitly exclude known interruption windows: 2013-10-01–2013-10-29; 2018-12-18–2019-01-29; 2023-01-31–2023-03-14. Exclude isolated report dates with documented material corrections or reporting errors in the preflight code. The special-announcements page must be hashed and retained.
6. Use CFTC_Contract_Market_Code as the primary market key. CFTC_Commodity_Code is a broad classification, not a unique underlying: different instruments can share it (for example, Treasury bond maturities and swap tenors). Do not deduplicate on commodity code alone. Drop only explicitly mapped constituent contracts when their official consolidated series is present. Exclude the target-linked VIX futures contract from the predictor panel. Require at least 156 prior valid weekly report observations per market (excluding the current report), at least 10 mature contract markets per report date, and at least 300 complete post-lag target origins after that warm-up.
7. Reconcile report-date keys, duplicate contract keys, concentration field completeness and percentage scale; verify VIX date uniqueness, positivity and five-session forward coverage. No missing value may be filled.
8. Preserve source hashes, URLs, HTTP metadata, retrieval timestamp, schema, exclusions and limitations in the manifest.

## Acceptance and stop rules

- PROVISIONAL_ACCEPTED is the maximum initial result because the public CFTC archive is not a complete immutable first-release-vintage history, historical release dates are not exhaustively listed, and the Cboe historical VIX CSV has no immutable revision log.
- A completed run with source_acceptance=NOT_ACCEPTED is valid negative feasibility evidence. A network, parser, schema, pagination or runtime error is execution_status=ERROR and must fail closed.
- Do not use the CFTC Weekly Swaps source route, FCM reports or closed COT-related market samples as substitutes; they are different datasets and semantics.
- No model fitting, backtest, validation/test inspection, parameter search, ranking or trading claim is authorized by this source task.
- Any materially changed feature, target, universe, lag or data source requires a new candidate ID and a new source-feasibility decision.

## Cycle 1 finding

The first exact-SHA runner execution (#46775975366) completed its deterministic tests and official archive/special-announcement checks, but correctly returned NOT_ACCEPTED because the public API names the gross concentration fields without the `_All` suffix. This is a field-mapping defect in the preflight implementation, not a source-feasibility conclusion. Cycle 2 corrects the aliases and reruns the same frozen source screen.

## Execution

- Fixed workflow: .github/workflows/cftc-tff-concentration-vix-source-preflight.yml.
- Exact control-PR command: /qfr-preflight-cftc-tff-concentration-vix-source.
- The workflow checks out the exact authorized main SHA, runs deterministic tests, downloads public read-only sources, uploads the manifest and persists it only if main still equals the dispatched SHA.
