# Session report — EIA regional-flow / NYMEX futures-volatility admission

- Session ID: session-eia-regional-flow-futures-volatility-admission
- Wake-up inspection (UTC): 2026-12-01T07:22:09Z
- Admission/timebox start (UTC): 2026-12-01T07:40:41Z
- Main at inspection: 6f18442cb2fe4465fb08ba59c2c765618cd06b43
- Admission commits: edbc13f9c3f6dbae3df306867f614d1bd9cf40f5 (preregistration), 4723621e5f8fb357e9e2b054eef867bb3a259797 (task), 4f60a1af4aa81ef6f90838c86d8ab25f7b0fe5c5 (registry), b3dcae92726bdc06ba60fc12c9d67f986156b1dd (README), 34dd112fe2e7c32f445363abd1cf6e4981b3c8db (queue).

## RESEARCH OUTPUT

The daily real-data backtest minimum for 2026-12-01 was already satisfied by the distinct H.4.1 reserve-supply / Treasury curve-volatility experiment, [run #46545607461](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46545607461). That experiment was rejected under its frozen five-part support rule. This session did not count source or documentation work as another backtest.

A new hypothesis was admitted with a new identity: **cross-sectional dispersion in first-release regional storage flow rates → next-five-session 45-day constant-maturity NYMEX futures realized variance**. The feature is the population standard deviation of the five regional week-over-week stock-growth rates, where each week's stock is taken from its own original EIA-912 estimate. Aggregate flow, month seasonality, sample regime and HAR-RV form the baseline. The augmented model adds only regional flow dispersion.

The new hypothesis does not reopen the failed DHHNGSP ALFRED route. It does not substitute current-vintage spot or current-vintage storage values. The target is a different outcome source: EIA-published NYMEX daily futures prices, linearly interpolated to a synthetic 45-calendar-day constant maturity. The target is not directly executable and the research is forecast-only.

## SOURCE-FEASIBILITY FINDINGS

The completed EIA preflight [run #46593778196](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46593778196) parsed the original-estimate revision workbook and three official EIA futures contract pages:
- 544 unique, contiguous first-release regional rows, 2015-11-13–2026-04-10;
- 233/4,520 regional numeric cells (5.1549%) differ from current history, so first-release values must be retained;
- 2,115 synthetic 45-day constant-maturity prices, 2015-11-18–2024-04-05, with no missing interpolation pairs;
- 259 complete five-session target windows, WNGSR release dates 2015-12-03–2024-03-21 and target sessions through 2024-03-27;
- six otherwise eligible windows in the 2018 sample transition; zero 2024-transition windows because that transition starts after the target series ends;
- 175 federal-holiday/special-schedule exclusions, three special-schedule windows, two co-released 2023 report weeks and one incomplete target window.

The EIA performance evaluations for 2014-2016, 2017-2019 and 2020-2022 each state that WNGSR releases followed the established schedule throughout their respective periods:
- https://ir.eia.gov/ngs/wngsrevaluation_2017.pdf
- https://ir.eia.gov/ngs/wngsrevaluation_2020.pdf
- https://ir.eia.gov/ngs/wngsrevaluation_2024.pdf

The 2023 systems-upgrade delay from November 9 to November 16 and its two-week co-release are documented and excluded. The 2018-12-05 national day of mourning is also excluded. The 2024 performance evaluation's introduction says Tuesday, but its dedicated timing section says Thursday; that internal inconsistency is recorded rather than silently ignored. The dedicated schedule section agrees with the earlier performance evaluations and the official EIA schedule/methodology pages:
- https://ir.eia.gov/ngs/schedule.html
- https://ir.eia.gov/ngs/methodology.html
- https://www.eia.gov/pressroom/releases/press545.php

The target source is **PROVISIONAL**: the EIA pages identify official NYMEX daily closes at 2:30 p.m. Eastern and document the contract roll rule, but a historical price-correction archive is not available in the source preflight. The 45-day interpolated series is synthetic and non-executable. These limitations preclude PnL or strategy claims but do not prevent a bounded forecast-only test.

## NOVELTY SCREEN

Adjacent research studies storage-announcement volatility, national storage levels/surprises, seasonality and regional hedging/basis effects:
- Linn & Zhu (2004): https://doi.org/10.1002/FUT.10115
- Ergen & Rizvanoghlu (2016): https://ideas.repec.org/a/eee/eneeco/v56y2016icp64-74.html
- Suenaga, Smith & Williams (2008): https://doi.org/10.1002/fut.20317
- Brinkmann & Rabinovitch (1995): https://doi.org/10.5547/ISSN0195-6574-EJ-Vol16-No3-5
- Temperature, storage and natural-gas futures prices: https://doi.org/10.1002/fut.22402

The bounded search did not identify the exact incremental forecast of five-session constant-maturity futures variance using first-release cross-region flow-rate dispersion conditional on aggregate flow, seasonality and HAR-RV. This is preliminary, not proof of originality.

## HYPOTHESIS / RANKING

The new ID is QFR-2026-12-01-EIA-REGIONAL-FLOW-NYMEX-FUTURES-VOL-01. It is admitted at **PROVISIONAL_ACCEPTED for forecast-only use**. The exact feature, target, 60/20/20 chronological split, five-window purges, baseline, augmented model, block-bootstrap interval, 2018 transition sensitivity and six frozen decision criteria are recorded in [the preregistration](../../research/PREREGISTERED-QFR-2026-12-01-EIA-REGIONAL-FLOW-NYMEX-FUTURES-VOL-01.md).

No model code or empirical result was inspected before the preregistration was frozen. No strategy ranking, PnL or trading claim is authorized.

## TIMEBOX

- Difficulty: MEDIUM.
- Start: 2026-12-01T07:40:41Z.
- Maximum substantive cycles: 4.
- Implementation deadline: 2026-12-03T07:40:41Z.
- Final research conclusion deadline: 2026-12-06T07:40:41Z.
- The earlier of cycle cap or deadline governs. Unresolved work closes INCONCLUSIVE/INFEASIBLE; no automatic extension.

## CHANGED

- Added the new preregistration and admitted task with a distinct ID.
- Added the new row to the hypothesis registry without altering the closed ALFRED spot candidate.
- Updated the active queue and canonical README.
- No model implementation, workflow, raw source data or backtest was added in this admission session.

## VERIFIED / UNVERIFIED

**VERIFIED:** current main and absence of concurrent Actions runs at admission; existing source-preflight manifest; original-estimate feature coverage; futures price coverage, interpolation completeness and close-time documentation; 2014-2022 performance-evaluation statements about release schedule; 2023 exception notice; 2018 transition count; prior literature found in the bounded novelty search; admission-guard runs #46600376554, #46600504604 and #46600513293 all succeeded.

**PROVISIONAL / UNVERIFIED:** historical corrections to EIA's NYMEX price archive; the synthetic target's non-executable nature; whether regional flow dispersion adds any out-of-sample forecasting value; whether the sample has adequate power after warm-up and purges. These are explicit preregistered limitations and tests, not assumed successes.

## NEXT

Implement the frozen feature/target dataset and forecasting comparison, add deterministic tests, then run one exact-mainline empirical workflow. Preserve the original first-release values and the closed ALFRED spot disposition.
