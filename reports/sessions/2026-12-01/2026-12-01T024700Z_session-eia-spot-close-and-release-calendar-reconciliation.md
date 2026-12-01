# EIA Henry Hub Spot-Close and WNGSR Release-Calendar Reconciliation

**Session date:** 2026-12-01  
**Scope:** source-only continuation of `QFR-2026-12-01-EIA-REGIONAL-STORAGE-SHOCK-GAS-SPOT-VOL-01`  
**Disposition:** IDEA remains NOT ADMITTED; no model or backtest executed.

## Executive result

This session resolved two concrete documentation gaps in the EIA regional-storage candidate:

1. EIA's own Natural Gas Monthly Appendix A identifies the Henry Hub Refinitiv series as an average of **daily closing spot prices**.
2. EIA's October 19, 2023 notice confirms that the WNGSR release scheduled for November 9 was delayed and that **two weeks of official statistics were released on November 16**.

The daily-close basis is documented, but the exact Refinitiv assessment cutoff, date-label convention and historical revision policy remain unverified. The 2023 co-release is explicitly excluded from the event sample, as are adjacent windows affected by the schedule exception.

## Official source findings

- [EIA Natural Gas Monthly, Appendix A, Explanatory Note 9](https://www.eia.gov/naturalgas/monthly/pdf/appendix_a.pdf) states that the Henry Hub natural-gas spot series is the simple average of daily closing spot prices and that Refinitiv (an LSEG business) publishes the series for EIA republication.
- [EIA natural-gas price definitions](https://www.eia.gov/dnav/ng/TblDefs/ng_pri_fut_tbldef2.asp) identify Refinitiv as the spot-price source and define spot as a one-time open-market transaction for immediate delivery.
- [EIA's October 19, 2023 release-delay notice](https://www.eia.gov/pressroom/releases/press545.php) states that the scheduled November 9 WNGSR was delayed and that two weeks of official statistics would be published November 16.
- [EIA's WNGSR schedule](https://ir.eia.gov/ngs/schedule.html) and [methodology](https://ir.eia.gov/ngs/methodology.html) establish the regular Thursday 10:30 a.m. Eastern release convention, subject to federal holidays and preapproved exceptions.

The two co-released report weeks are inferred from the weekly Friday reporting cadence as week endings November 3 and November 10, 2023. They are not independent release events and must not be counted as two separately timed shocks.

## Repository implementation

The metadata-only preflight was hardened to:

- Retrieve and SHA-256-manifest the EIA Appendix A PDF and the 2023 delay notice.
- Record the daily-closing-price basis while retaining explicit flags that the exact assessment cutoff and historical revision policy are unverified.
- Record the November 9 to November 16 release delay.
- Explicitly exclude the two inferred co-released week-ending rows (2023-11-03 and 2023-11-10).
- Conservatively exclude adjacent forecast windows that intersect the known 2023 special schedule dates.
- Expose separate counters for co-released rows and special-schedule exclusions.
- Decode HTML entities before schedule-notice checks, with regression coverage for the en-dash date range.
- Add deterministic regression coverage for the new source URLs, dates and event-window exclusions.

The historical calendar is still not fully reconstructed. The regular Thursday convention plus known holiday/special dates is not proof that every historical weather, preapproved or unscheduled exception has been identified.

## Final source-preflight results

The final exact-SHA source run was [46565386892](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46565386892), checked out from source commit `928048ae9408a95772f1122024c84ce4c8b95956`. It completed successfully, persisted [the final manifest](../reports/generated/eia-ngs-regional-storage-source-preflight/46565386892/preflight.json), and passed **27/27 dedicated deterministic tests**. All HTTP retrievals and all source-documentation/technical acceptance checks passed, including the 2023 system-upgrade delay check.

Key evidence in the final manifest:

| Item | Result |
|---|---:|
| Original-estimate first-release rows | 544 |
| Values differing from current history | 233 / 4,520 (5.1549%) |
| Refinitiv daily spot observations | 7,505 |
| Complete five-return spot windows | 325 |
| Holiday/special-schedule exclusions | 208 |
| Co-released 2023 week-ending rows excluded separately | 2 |
| Incomplete spot windows | 9 |
| Special-schedule exclusions | 3 |
| Synthetic NYMEX diagnostic windows | 259 (through 2024-04-05) |

The final spot target-window hash is `311abf36f64af5e72083fa54fc900865deaa23291a2f504d0c76b8d1a4c5da8f`. The EIA Appendix A PDF hash is `80bb5b857c0819922293df61df6cae8f9df81bc291d0266d71dcc61905872cf7`; the 2023 delay-notice hash is `095090f22ae35bdcad32cee24e7c173e87671c8bc4cf2b56cee176c7018e2a93`.

### Verification corrections

The first follow-up preflight, [46565083698](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46565083698), passed 26 tests and completed retrieval, but its 2023 notice check was false because the HTML text helper did not decode `&ndash;`. The next revision added HTML entity decoding. Its first regression assertion incorrectly expected an ASCII hyphen rather than the correctly decoded Unicode en dash; the admission guard [46565257839](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46565257839) failed, and preflight [46565283935](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46565283935) stopped at the test gate without retrieving data or persisting a manifest. The test was corrected to expect the decoded en dash. The subsequent [admission guard 46565361032](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46565361032) and final preflight both passed.

The source workflow is metadata-only. Its technical checks passing does not promote the hypothesis or validate the target's full historical timing/vintage semantics.

## Scientific decision

**Source acceptance remains NOT_ACCEPTED.** The daily-close definition and known 2023 schedule exception are meaningful improvements, not a complete target-vintage or publication-calendar audit.

Outstanding gates:

1. Verify the Refinitiv daily observation's exact assessment cutoff and whether the date label is trade date or delivery date.
2. Establish the historical revision/correction policy or obtain a suitable immutable outcome archive.
3. Reconcile all historical WNGSR publication dates, not only the known 2023 systems-upgrade exception and currently listed holiday exceptions.
4. Freeze and run the 2018 and 2024 sample-transition exclusion sensitivities only after source acceptance and a formal timebox.
5. Establish incremental novelty beyond national storage surprise, seasonality and recent Henry Hub spot volatility.

No preregistration, timebox, model implementation, empirical-result inspection, backtest, strategy ranking or trading claim was made in this session. The December 1 daily real-data backtest minimum was already met by the independent H.4.1 reserve-supply experiment [run 46545607461](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46545607461); no duplicate experiment was launched.

## Canonical handoff

- Source implementation commit: `d66dac5ad607668421c09fbd89d36f6e2a4f6880`.
- HTML entity decoding commit: `5a197937ceb493b8279ef37f5eb3dff8481909c6`.
- Corrected regression fixture / final preflight source commit: `928048ae9408a95772f1122024c84ce4c8b95956`.
- Evidence persistence commit: `7d4feb84b4757d244f0377365f6eadb1e28a1c57`.
- Final manifest: `reports/generated/eia-ngs-regional-storage-source-preflight/46565386892/preflight.json`.
- Next work remains source-only: exact Refinitiv cutoff/date-label and revision-policy research, followed by full historical WNGSR release-date reconstruction. Do not preregister or backtest until source acceptance and novelty review are complete.
