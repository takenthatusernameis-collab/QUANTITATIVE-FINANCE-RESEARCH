# H.8 C&I share / Bank of Canada broad USD FX source preflight

**Task ID:** H8-CREDIT-COMPOSITION-BOC-FX-SOURCE-PREFLIGHT-2026-12-02  
**Candidate ID:** `QFR-2026-12-02-H8-CREDIT-COMPOSITION-BOC-USD-FX-RV-01`  
**Status:** CLOSED — INCONCLUSIVE/INFEASIBLE AFTER 2/2 SUBSTANTIVE CYCLES  
**Priority / difficulty:** MEDIUM / LOW  
**Start:** 2026-12-02T06:05:19Z  
**Maximum effort:** 2 substantive cycles; 2 calendar days  
**Implementation deadline:** 2026-12-03T06:05:19Z  
**Final conclusion deadline:** 2026-12-04T06:05:19Z  
**Hypothesis admission:** NOT ADMITTED  
**Model/backtest authorization:** NONE

## Objective

Determine whether a first-release-only Federal Reserve H.8 commercial-bank credit-composition feature and a separately sourced Bank of Canada daily FX panel can support a strictly forward, five-complete-interval forecast of broad USD FX realized variance.

This is a source-feasibility task only. Do not fit, tune, backtest, inspect model outcomes, rank a strategy, or promote the candidate during this task.

## Candidate mechanism

The candidate asks whether contraction in the share of commercial and industrial (C&I) loans within total commercial-bank loans and leases contains incremental information about subsequent broad USD FX volatility.

For weekly observation (t), the frozen candidate feature is:

`x_t = -100 × [ln(TOTCI_t / TOTLL_t) - ln(TOTCI_{t-4} / TOTLL_{t-4})]`

Positive values mean the C&I share of total loans/leases contracted over four weekly observations. The sign is an economic hypothesis, not an empirical finding.

- `TOTCI`: Commercial and Industrial Loans, All Commercial Banks.
- `TOTLL`: Loans and Leases in Bank Credit, All Commercial Banks.
- Both ALFRED pages currently identify weekly, Wednesday-ending, seasonally adjusted series in billions of U.S. dollars, with release-date history beginning 1996-12-06.
- The `TOTLL` title history contains intervals beginning 2019-08-09 and 2019-10-25. Record these explicitly; do not silently assume that a title change proves an unchanged economic definition.
- Use ALFRED's `Observations, Initial Release Only` output for both series. This is a first-release-only panel, not a claim that every lagged observation equals the latest revised vintage available on a later signal date.

## Target candidate and exact timing

The target candidate is the median squared daily log return across eligible non-USD currency crosses derived from the Bank of Canada's `FX_RATES_DAILY` group.

The Bank of Canada publishes each foreign-currency rate as Canadian dollars per unit of foreign currency. For currency (c):

`USD_per_c = CAD_per_c / CAD_per_USD`

Include CAD itself as `1 / CAD_per_USD`; exclude the USD identity. Require at least 20 eligible currencies on every target interval. Do not forward-fill, interpolate, or turn missing observations into zero.

The target is a forecast proxy only. The Bank of Canada explicitly describes these as daily-average, indicative rates, not closing prices or rates at which transactions necessarily occur. No executable PnL or trading claim is authorized.

### Release-time alignment

- H.8 observations are weekly levels as of close-of-business Wednesday.
- H.8 is generally released Friday at 4:15 p.m. Eastern; when Friday is a federal holiday it is generally released Thursday at 4:15 p.m. Eastern.
- The Bank of Canada publishes daily-average FX rates by 4:30 p.m. Eastern on days its Ottawa Head Office is open. The daily average represents quotes across the business day, not a point-in-time close.
- Therefore, the Bank of Canada observation dated on the H.8 release day is not a clean post-signal target observation, even if its publication follows the H.8 release by approximately 15 minutes.
- Use the latest Bank of Canada observation strictly before the H.8 release date for baseline information.
- Find the first Bank of Canada observation date strictly after the H.8 release date. The first target return begins at that fully post-signal daily-average observation and ends at the next observation. Use the next five complete daily-average intervals. The interval ending at the first post-signal observation is excluded because its starting average predates the signal.
- Apply actual H.8 release dates and actual Bank of Canada observation dates; do not infer holiday calendars from weekday cadence.

## Cycle 1 — completed: official-source and novelty screen

The official-source review found:

1. [ALFRED TOTCI](https://alfred.stlouisfed.org/series?seid=TOTCI) and [ALFRED TOTLL](https://alfred.stlouisfed.org/series?seid=TOTLL) expose release-date and unit-history metadata and an initial-release-only download route. This is promising but has not yet been downloaded or reconciled in a runner.
2. The [Federal Reserve H.8 release calendar](https://www.federalreserve.gov/releases/h8/) documents the Friday/Thursday-holiday 4:15 p.m. Eastern schedule. The [H.8 methodology page](https://www.federalreserve.gov/releases/h8/about.htm) states that weekly levels are Wednesday close-of-business estimates based primarily on a voluntary panel of about 850 institutions representing around 90% of commercial-bank assets; panel shifts and nonbank structural activity are adjusted in historical levels.
3. The [Bank of Canada FX background page](https://www.bankofcanada.ca/rates/exchange/background-information-on-foreign-exchange-rates/) documents daily-average rates published by 16:30 ET, the currency universe, indicative-rate limitations, and methodology/currency-list changes in May 2017, January 2020 and May 2026. The [Valet API](https://www.bankofcanada.ca/valet/docs) is public and requires no registration, but its documented interface does not establish a per-observation first-release or complete historical revision archive.
4. Related literature establishes a two-way bank-credit/FX nexus, not this exact predictive claim:
   - [BIS Working Paper 1161, Global bank lending and exchange rates](https://www.bis.org/publications/working-paper-1161-global-bank-lending-and-exchange-rates) studies cross-currency bank lending flows and exchange-rate effects.
   - [IMF WP/26/81, Bank Lending Margins and the Exchange Rate Uncertainty Channel](https://www.imf.org/en/publications/wp/issues/2026/04/11/bank-lending-margins-and-the-exchange-rate-uncertainty-channel-575360) studies the reverse direction, from USD FX volatility to US bank lending and balance-sheet contraction.

The candidate's possible contribution is narrower: test whether a public, aggregate, first-release H.8 credit-composition signal has incremental short-horizon predictive information for broad USD FX volatility. Do not claim a new causal mechanism or literature novelty without a separate review.

## Cycle 2 — completed: exact-SHA runner preflight

Implement one bounded, read-only source-preflight workflow and deterministic tests. Proposed exact command:

`/qfr-preflight-h8-credit-boc-fx-source`

Proposed workflow:

`.github/workflows/h8-credit-boc-fx-source-preflight.yml`

The temporary exact owner-comment command was added only after the workflow and deterministic tests were committed and the admission guard passed. The target checked out the exact dispatched `source_sha`, validated fixed control-PR/owner provenance, and suppressed cross-comment duplicate runs by source SHA. The command and workflow are now retired after the final bounded run; the PR #15 control surface remains open and in draft.

The workflow should:

1. Download both ALFRED initial-release-only panels, selecting all available vintage dates; preserve raw ZIPs in a short-retention artifact and commit no raw data.
2. Parse the official H.8 annual release-date index across the available history; compare each ALFRED first-release date with the official date and conservatively use the later date if a mismatch is documented.
3. Validate finite positive values, duplicates, observation-date coverage, common `TOTCI`/`TOTLL` dates, weekly Wednesday-ending frequency, seasonal adjustment and unit-history consistency. Record the `TOTLL` title intervals and any value revisions versus current history without replacing first-release values.
4. Retrieve the Bank of Canada `FX_RATES_DAILY` group for 2017-01-03 through the current date in bounded date chunks. Preserve raw JSON in the artifact; record hashes, headers, series metadata, currency-level coverage, missing/error counts, nonpositive/non-finite values and daily currency counts.
5. Check at least 20 eligible currencies, at least 95% date coverage with 20 or more currencies, and at least 200 complete non-overlapping forecast windows after a 22-observation baseline warm-up and the five-interval target horizon.
6. Inspect the Bank of Canada documentation and change appendix for a per-observation first-release/revision history. Do not infer immutability from a current API response or a methodology-change list.
7. Emit a metadata-only manifest with separate feature-source and target-source decisions. A completed execution with an unaccepted source is a successful source-screen result, not a workflow error.

## Frozen source acceptance gates

### H.8 feature source

Accept only if both initial-release-only archives are fully parsed; paired weekly observations are complete, unique, finite and positive; units/frequency/seasonal adjustment are stable; the H.8 official release-date calendar is reconciled; and at least 1,200 paired weekly observations remain. Preserve any mismatch or structural break rather than smoothing it away.

### Bank of Canada target source

Accept only if the official API provides a stable eligible currency panel with at least 20 currencies, at least 95% daily coverage, no duplicate dates, no invalid positive-rate values, at least 200 complete non-overlapping aligned windows, and an authoritative per-observation first-publication/revision policy sufficient for historical point-in-time use.

If the documented Valet API and official change records do not establish historical first-release/revision integrity, set `target_source_acceptance=NOT_ACCEPTED`. Do not silently downgrade this gate to a current-vintage historical backtest. A prospective-capture alternative would require a new task and a sufficiently long sample.

Overall source acceptance is NOT_ACCEPTED unless both feature and target sources pass. The hypothesis remains IDEA — NOT ADMITTED in all cases until a separate novelty review and formal preregistration.

## Stop conditions and handoff

- Maximum two substantive cycles; no extension.
- If the runner cannot reproduce the source or the Bank of Canada revision policy is unavailable, close the source task INCONCLUSIVE/INFEASIBLE and retain the evidence. This is not a performance rejection.
- Do not retry the closed CFTC/H.10 route, do not reopen the OFR/ECB route, and do not use ECB data in this task.
- Do not touch the currently empty `agent/jolts-alfred-initial-release-source-probe-20261202` branch without evidence that its owner has released it.
- The 2026-12-02 daily real-data backtest minimum is already met by [CFTC TFF backtest #46780148747](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46780148747). No duplicate backtest is needed.
- Persist only the metadata manifest and decision report in Git. Keep raw source files in a short-retention workflow artifact.

## Final disposition — 2026-12-02

Cycle 2 completed. The final exact-SHA preflight [run #46832056940](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46832056940) executed successfully against source commit `bacd9b1d33c350b0dc4aaf0c15de227c9f33cde7`, passed all 15 dedicated deterministic tests, preserved the raw inputs in a 30-day artifact and committed the metadata-only [manifest](../reports/generated/h8-credit-boc-fx-source-preflight/46832056940/preflight.json). Its execution status is `COMPLETED` with no execution errors; its source acceptance is `NOT_ACCEPTED`.

### H.8 feature-source result

- 1,564 paired weekly observations for both series, 1996-12-04 through 2026-11-18.
- Identical date sets; zero duplicate dates, missing initial values, invalid observations or weekly frequency gaps.
- 1,554/1,564 ALFRED first-release dates match the official H.8 release-date index; ten remain unmatched.
- The ALFRED metadata parser captured a page-footer “data source” row as a second seasonal-adjustment interval. This caused two metadata gates to fail; it is a parser artifact, not proof of an actual seasonal-adjustment break.
- The three TOTLL title intervals and all first-release/current-history differences remain preserved. First-release values were not replaced by current history.

The H.8 feature source remains `NOT_ACCEPTED` because the ten release-date mismatches are unresolved and the final run did not establish clean metadata acceptance.

### Bank of Canada target-source result

- 2,473 daily observations from 2017-01-03 through 2026-12-01, across 26 currency series.
- Minimum 23 eligible currencies after the stable-method start; 95.525% weekday coverage with at least 20 eligible currencies.
- 406 complete non-overlapping forecast windows; minimum 21 currencies per target interval.
- Zero duplicate dates and zero invalid/nonpositive/non-finite rates.
- The authoritative per-observation first-release/revision-history gate failed: the documented Valet schema exposes dated current values without a version/vintage field or documented revision-history endpoint.

The Bank of Canada target source remains `NOT_ACCEPTED`. Its daily-average indicative rates are not executable closing prices.

### Closure and restrictions

The task is closed **INCONCLUSIVE/INFEASIBLE for this exact source route after 2/2 substantive cycles**. This is not a forecast-performance rejection. The candidate remains `IDEA — NOT ADMITTED`; no hypothesis preregistration, model, backtest, PnL calculation or trading decision is authorized.

The exact bridge command and manually dispatchable workflow were retired. The source module, deterministic tests, manifest and historical reports remain for audit. Do not retry this route or extend its timebox. A future alternative source architecture requires a materially different task identity and fresh timebox.

The 2026-12-02 daily real-data backtest minimum was already met by [CFTC TFF run #46780148747](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46780148747). This source-only task is not a backtest.

See the [closure record](../research/CLOSED-QFR-2026-12-02-H8-CREDIT-COMPOSITION-BOC-USD-FX-RV-01.md) and [timestamped session report](../reports/sessions/2026-12-02/2026-12-02T073322Z_session-h8-credit-boc-fx-source-closeout.md).
