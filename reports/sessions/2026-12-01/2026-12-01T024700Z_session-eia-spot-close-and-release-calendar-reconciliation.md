# EIA Henry Hub Spot-Close and WNGSR Release-Calendar Reconciliation

**Session date:** 2026-12-01  
**Scope:** source-only continuation of `QFR-2026-12-01-EIA-REGIONAL-STORAGE-SHOCK-GAS-SPOT-VOL-01`  
**Disposition:** IDEA remains NOT ADMITTED; no model or backtest executed.

## Executive result

This session resolved two concrete documentation gaps in the EIA regional-storage candidate:

1. EIA's own Natural Gas Monthly Appendix A identifies the Henry Hub Refinitiv series as an average of **daily closing spot prices**.
2. EIA's October 19, 2023 notice confirms that the WNGSR release scheduled for November 9 was delayed and that **two weeks of official statistics were released on November 16**.

The daily-close basis is now documented, but the exact Refinitiv assessment cutoff, date-label convention and historical revision policy remain unverified. The 2023 co-release is now explicitly excluded from the event sample, as are adjacent windows affected by the schedule exception.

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
- Add deterministic regression coverage for the new source URLs, dates and event-window exclusions.

The historical calendar is still not fully reconstructed. The regular Thursday convention plus known holiday/special dates is not proof that every historical weather, preapproved or unscheduled exception has been identified.

## Scientific decision

**Source acceptance remains NOT_ACCEPTED.** The daily-close definition is a useful improvement, not a complete target-vintage or timing audit.

Outstanding gates:

1. Verify the Refinitiv daily observation's exact assessment cutoff and whether the date label is trade date or delivery date.
2. Establish the historical revision/correction policy or obtain a suitable immutable outcome archive.
3. Reconcile all historical WNGSR publication dates, not only the known 2023 systems-upgrade exception and currently listed holiday exceptions.
4. Freeze and run the 2018 and 2024 sample-transition exclusion sensitivities only after source acceptance and a formal timebox.
5. Establish incremental novelty beyond national storage surprise, seasonality and recent Henry Hub spot volatility.

No preregistration, timebox, model implementation, empirical-result inspection, backtest, strategy ranking or trading claim was made in this session. The December 1 daily real-data backtest minimum was already met by the independent H.4.1 reserve-supply experiment; no duplicate experiment was launched.

## Verification status

The new deterministic tests and exact-SHA source preflight are to be run against the committed source revision. The source workflow is metadata-only and cannot admit the hypothesis. Final run IDs, source hashes and test outcomes belong in the canonical handoff after verification.
