# EIA regional storage source preflight — first-release reconstruction and spot-target replacement

**Date:** 2026-12-01 (UTC)
**Repository base:** `aac968ec1e9e483b5b927d9f80c0524dca215db8`
**Prior source-only run:** [46558619114](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46558619114)
**Candidate:** `QFR-2026-12-01-EIA-REGIONAL-STORAGE-SHOCK-GAS-SPOT-VOL-01`
**Disposition:** IDEA / NOT ADMITTED. This session adds a materially different target audit and explicit first-release reconstruction; it does not admit a model or run a backtest.

## Why the source design changed

The prior source screen used a synthetic 45-calendar-day NYMEX constant-maturity target. It was not executable, ended on 2024-04-05 and supplied only 259 complete forecast windows. The EIA Henry Hub daily spot series already retrieved by the preflight has much longer coverage (the previous run parsed 7,505 observations from 1997-01-07 through 2026-11-24) and is the economically direct physical-market outcome. The implementation now evaluates that series as an outcome-only target, while retaining the shorter NYMEX construction only as a cross-check.

The spot target is deliberately not accepted as fully point-in-time: EIA identifies Refinitiv as the source, but the exact historical assessment clock and target revision policy have not been independently pinned. The target alignment is therefore a conservative hypothesis, not a verified timestamp claim.

## First-release feature reconstruction

The revision workbook contains a unique, contiguous weekly panel from 2015-06-19 through 2026-04-10. The previous run compared 4,520 numeric cells against current history: 233 values differed (5.1549%), confirming that current-history values cannot be silently substituted for the original-estimate archive. The new code explicitly builds the feature panel from the revision workbook's original estimates, requires one EIA-912 row per week, five finite nonnegative regional values, and contiguous weekly dates, and hashes the canonical five-region panel. It excludes pre-2015-11-13 backfill and does not backfill the 32 later current-history weeks after the revision archive tail.

Sample regimes are now explicit:

- 2015 sample first releases before the 2018 transition.
- Week endings 2018-07-13 through 2018-08-31: first releases on the old 2015 sample, later revised to blended values.
- 2018 sample first releases from week ending 2018-09-07.
- Week endings 2024-09-20 through 2024-11-08: first releases on the old 2018 sample, later revised to blended values.
- 2024 sample first releases from week ending 2024-11-15.

Official source documents: [2018 sample transition](https://ir.eia.gov/ngs/samplechanges2018.html) and [2024 sample transition](https://ir.eia.gov/ngs/samplechanges2024.html). Transition windows are labeled and must receive a frozen exclusion sensitivity before admission.

## Spot target alignment

For the regular Thursday 10:30 a.m. ET WNGSR release, the provisional target uses the Thursday Henry Hub spot observation as the pre-release baseline and the next five weekday delivery observations, Friday through the following Thursday. Five squared log changes are computed across those six prices. This avoids using a same-day post-release spot assessment as if it were known before the report; however, the source-specific Refinitiv assessment clock and historical vintage policy remain unverified. The target is outcome-only, current-vintage and non-executable; it is not a predictor or a trading price.

The historical release-date calendar is still approximated from the regular Thursday schedule with federal-holiday and known-special-closure exclusions. Weather and other special publication exceptions must be reconciled before admission.

## Engineering changes

- Added deterministic first-release panel reconstruction and hashing.
- Added explicit 2018 and 2024 sample-regime labels.
- Added five-session post-release Henry Hub spot target-window construction.
- Kept the synthetic NYMEX target as a diagnostic cross-check, not the primary target.
- Added regression tests for original-value selection, duplicate/gap rejection, transition labels, next-session alignment and incomplete-window rejection.
- Kept `source_acceptance=NOT_ACCEPTED`, `backtest_status=NOT_RUN`; no model, timebox, preregistration or backtest is created.

## Remaining gates

1. Verify the runner's spot-target window count and date coverage against the live EIA page.
2. Pin the Refinitiv spot assessment/delivery convention and determine whether historical values are revised; if not verifiable, replace the target source in-session rather than waive the gate.
3. Reconstruct actual historical WNGSR release dates from the official report archive rather than relying solely on the regular Thursday rule.
4. Freeze transition-week sensitivity for 2018 and 2024.
5. Establish incremental novelty beyond national storage surprise, seasonality and recent Henry Hub volatility.
6. Only then consider source acceptance and a separately timeboxed preregistration.

The 2026-12-01 daily empirical-production minimum was already met by the completed H.4.1 Treasury-curve volatility backtest [46545607461](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46545607461). This source-only engineering work does not count as another backtest.
