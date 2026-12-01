# Session report — EIA Henry Hub ALFRED target-vintage route discovery

- **Session ID:** session-eia-alfred-dhhngsp-target-vintage-route
- **Wake-up start (UTC):** 2026-12-01T05:23:45Z
- **Main at first inspection:** `e7a945a5a83be2b7fd44314125f00072b43d7a20`
- **Objective:** continue the EIA regional-storage source-feasibility screen by searching for a historical first-release route for its Henry Hub spot-price target, without admitting or backtesting the candidate hypothesis.

## RESULT

A plausible date-level target-vintage route was identified in ALFRED, but the data have **not yet been downloaded or reconciled**. This is a meaningful source-design improvement, not source acceptance.

### ALFRED metadata findings

- [DHHNGSP series page](https://alfred.stlouisfed.org/series?seid=DHHNGSP) identifies Henry Hub Natural Gas Spot Price, series DHHNGSP, daily frequency, dollars per million BTU, with the U.S. Energy Information Administration as source. Its series metadata range begins **2014-12-10** and extends through **2026-11-25**.
- The associated [Natural Gas Spot and Futures Prices (NYMEX) release page](https://alfred.stlouisfed.org/release?rid=342) begins on **2014-12-17** and extends through 2026-11-25. The seven-day discrepancy is retained rather than explained away. The next source task uses the later date, **2014-12-17**, as the conservative tracking boundary and treats initial-release dates on or before it as backfill/initial-ingestion rows.
- ALFRED's [Download Data Help](https://alfred.stlouisfed.org/help/downloaddata) explicitly describes the Initial Release Only output as first-released values, with `realtime_start_date` recording when each initial value was released to the public. It excludes later revisions.
- ALFRED's [general help](https://alfred.stlouisfed.org/help) says new/revised observations are typically added within one business day. Its release-date hierarchy is: actual source date when available, then data-provider date, then the date the series first became available in FRED. ALFRED verifies values against the original source when possible, but some sources do not retain historical published estimates and third-party data services are used.
- Consequently, ALFRED can plausibly supply a date-level initial-vintage panel, but it does not by itself establish the exact intraday Refinitiv assessment cutoff or prove that every realtime-start date is the source's actual publication timestamp.

### Novelty screen

The economic mechanism is not automatically novel. Existing research has already studied:
- weekly gas-storage report announcement effects on intraday futures volatility (Linn & Zhu, 2004; [article](https://onlinelibrary.wiley.com/doi/abs/10.1002/fut.10115));
- storage-change surprises and their effects on U.S. natural-gas futures and spot prices, including futures-to-spot information flow (Chiou-Wei, Linn & Zhu, 2014; [article record](https://ideas.repec.org/a/eee/jimfin/v42y2014icp156-173.html));
- analyst storage forecasts as information beyond seasonal patterns and past storage flows, and the market's pre-announcement incorporation of those forecasts (Ederington et al., 2019; [article](https://journals.sagepub.com/doi/10.5547/01956574.40.5.lede)).

The proposed cross-region dispersion feature may still be distinct, but only if it adds information beyond national storage surprise, seasonality, recent Henry Hub volatility and (where reproducible) analyst-forecast information. No novelty pass is claimed.

## RESEARCH AND KPI

The EIA candidate remains **IDEA — NOT ADMITTED**. No ALFRED target values were downloaded, no model was fitted, no empirical forecast result was inspected, and no backtest was run.

The 1 December daily real-data backtest minimum was already met by the distinct H.4.1 reserve-supply/Treasury-curve-volatility experiment [run 46545607461](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46545607461). That frozen experiment was rejected under its five-part support rule; this source-only screen is not counted as another backtest. No duplicate run was launched.

## CHANGED

- Added [bounded source task](../../../../tasks/EIA-DHHNGSP-ALFRED-TARGET-VINTAGE-PREFLIGHT.md) with one substantive cycle, exact acceptance criteria and a hard expiry.
- Added [active task queue](../../../../tasks/ACTIVE-QUEUE.md).
- Updated `README.md` and the EIA row in `research/HYPOTHESIS-REGISTRY.md` to record the candidate ALFRED route without changing the unadmitted disposition.
- No code, workflow, raw market data, ZIP or CSV was changed or committed in this session.

## VERIFIED / UNVERIFIED

**VERIFIED:** public ALFRED series metadata, release metadata, initial-release download semantics and ALFRED's documented release-date methodology; prior EIA source manifest and current-vintage target-window count remain unchanged.

**UNVERIFIED:** actual DHHNGSP initial-release ZIP/schema/row coverage; per-observation realtime-start dates; revision differences; the number of five-return windows passing the strict post-event date gate; exact Refinitiv cutoff/date-label semantics; complete historical WNGSR publication calendar; transition-exclusion sensitivity; incremental novelty.

## NEXT

Execute the single bounded source-only task by extending the existing EIA preflight. Select all ALFRED vintage dates, preserve the ZIP before parsing, reconcile the first-release panel, and build target windows only when the baseline and all five subsequent daily prices were first released strictly after the WNGSR event date. Keep overall source acceptance `NOT_ACCEPTED`; do not fit a model or backtest.
