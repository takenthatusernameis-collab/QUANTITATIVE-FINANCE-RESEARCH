# Task: first institutional-style cross-sectional long/short portfolio comparison

**ID:** `MEXC-INSTITUTIONAL-LS-2026-12-08`  
**Priority:** HIGH  
**Status:** completed — two candidates tested; both inconclusive and not advanced  
**Parent:** institutional long/short preference and MOCA pair-data audit  
**Data mode:** offline, historical-only; no new MEXC requests  
**Target branch:** `main`

## Objective

Use the existing pinned MEXC 256-contract price/funding panel to conduct one predeclared portfolio-level comparison of two institutional-style long/short hypotheses:

1. **Cross-sectional 6–1 momentum:** long the strongest recent relative performers and short the weakest.
2. **Betting Against Beta (BAB):** long a low-beta basket and short a high-beta basket, with beta-adjusted legs and a fixed gross-leverage cap.

This is a distinct portfolio-level question, not another all-pairs screen. The pair-data audit found that 67/74 selected cointegration pairs share one instrument and that the raw pair tests have broad common-factor dependence. Do not select, exclude or favour any named token because of that result. Keep all 256 data-eligible symbols in the fixed cohort.

The user has established a soft preference for systematic institutional-style long/short ideas. The preference is not a reason to loosen gates or to advance a weak result. Follow [INSTITUTIONAL_LONG_SHORT_RESEARCH_POLICY.md](../INSTITUTIONAL_LONG_SHORT_RESEARCH_POLICY.md) and the root README.

## Frozen evidence boundary

Input directory:

`data/mexc/strategy_inputs/20261207-data-eligible-crypto-usdt-perps/`

Use the checked-in candle and funding panels plus their source manifest. Verify the pinned panel hashes and the exact 256-symbol cohort before computation. Do not make network requests or download fresh data.

- Shared calendar: 731 daily bars, 2024-12-07 through 2026-12-07.
- Strategy development: first 438 bars (60%).
- Hypothesis-specific chronological validation: next 146 bars (20%).
- Do not use the final 147 bars for strategy outcomes. That period was exposed during the earlier pair-screen error and is not an untouched holdout.
- The complete data span has also been inspected for other hypotheses and the audit. Even though these two portfolio definitions are new, label the later segment **exploratory chronological validation**, not pristine independent confirmation.
- The 256 symbols are a current-catalogue survivor cohort. Historical listing/delisting acceptance and complete historical-universe acceptance remain `NOT_ESTABLISHED`. Do not generalize results to the complete historical MEXC universe.

Freeze and commit the exact calculation definitions before inspecting any validation portfolio returns. Do not alter the split after seeing outcomes.

## Candidate A — cross-sectional 6–1 momentum

At each weekly signal date (t), rank the full 256-contract cohort by the 126-day cumulative log return ending 21 daily bars before (t):

[
s_{i,t} = log(C_{i,t-21}/C_{i,t-147})
]

- Long the top quintile and short the bottom quintile; for 256 eligible contracts this is 51 names per leg, using a deterministic symbol-order tie-break.
- Equal-dollar weight within each leg.
- Target 1.0x NAV long and 1.0x NAV short (2.0x gross; zero initial dollar net).
- Rebalance every seven daily bars.
- Do not add a market-cap or volume top-N restriction. If a data-validity issue makes an instrument unusable at a decision date, document it and its cause; do not silently substitute another name.
- Compare combined net results with long-only winner, short-only loser, equal-weight full-cohort and passive HODL/cohort benchmarks.

This is a fixed 6–1 relative-strength definition. Do not sweep formation, skip, rebalance, holding or quantile parameters.

## Candidate B — cohort-proxy Betting Against Beta

Construct a daily equal-weighted simple-return proxy from the other 255 cohort contracts for each asset (leave the asset itself out of its benchmark). This is a **fixed-cohort equal-weight proxy**, not an accepted market-cap-weighted market portfolio.

At each weekly close signal date:

1. Estimate each contract's OLS beta with intercept using its prior 126 daily close-to-close log returns against its leave-one-out cohort proxy over the same dates.
2. Rank all 256 estimates. Long the bottom beta quintile and short the top beta quintile, 51 assets per leg, equal weighted within each leg before scaling.
3. Let (eta_L) and (eta_H) be the equal-weight average estimated betas of the low- and high-beta legs. Target each leg to unit cohort-proxy beta: theoretical long gross (g_L=1/eta_L), theoretical short gross (g_H=1/eta_H).
4. Apply a single proportional scale to both legs if (g_L+g_H>2.0), so total gross exposure never exceeds 2.0x NAV. This preserves beta balance while imposing the fixed gross cap. Report the resulting dollar net exposure; do not call the portfolio dollar-neutral unless it actually is.
5. If either leg beta is non-positive, non-finite, or the beta estimates cannot be computed for the complete fixed cohort, mark that rebalance unavailable and report the count. Do not silently drop assets and form a different quintile.

The primary BAB return is the beta-scaled, gross-capped long/short portfolio. Also report the raw low-beta and high-beta leg contributions and theoretical uncapped gross for diagnostic purposes. Do not add an alternative beta estimator or a parameter grid.

## Timing, P&L and costs

- Signal information is available at the daily close (t); enter/rebalance at the next daily open. Hold to the next weekly rebalance open (seven open-to-open intervals). No same-close fills.
- Use the MEXC linear-perpetual price return convention and the signed position notional. Clearly test position/return sign handling.
- Attribute funding only to actual settlement events occurring during an open position. Positive funding means longs pay shorts and negative funding reverses the cash flow; apply the sign to the signed notional. Do not use funding as a predictive feature, and do not assume settlement time proves earlier publication.
- Charge the established research baseline fee assumption of 8 bps per traded notional side, explicitly labelled an assumption rather than a verified current fee schedule. Show slippage sensitivities of 0, 2.5, 5 and 10 bps per traded notional side. Apply costs to actual entry, exit and rebalance turnover; include terminal close costs.
- Report gross return, funding contribution, fees, slippage and net return separately. Do not imply that historical spreads, depth, fills, borrow availability or liquidation behaviour are observed: they are not established in the current compact panel.

## Baselines, diagnostics and statistics

For each strategy and split, report:
- cumulative and annualized net/gross return, annualized volatility, Sharpe, max drawdown, weekly win rate and weekly observation count;
- long-leg and short-leg contribution, turnover, funding, cost drag and the full cost sensitivity;
- gross/net exposure, cohort-proxy beta, residual beta, position concentration and exposure drift;
- development versus validation consistency and, where feasible, broad market/regime breakdowns fixed without outcome-driven subgroup selection;
- equal-weight cohort, long-only/short-only legs and HODL/cohort baselines.

Use one predeclared uncertainty method appropriate to weekly portfolio returns (for example HAC/Newey–West with a fixed lag choice and a block-bootstrap sensitivity). Adjust the two primary strategy comparisons for multiple testing, e.g. Holm. Report effect sizes and confidence intervals, not only p-values. The validation segment contains only about 20 weekly observations; acknowledge low power and return `INCONCLUSIVE` when uncertainty is material. Do not lower statistical or economic gates after viewing results.

## Required implementation and outputs

Implement a small, auditable historical backtest module, deterministic tests and machine-readable outputs. Suggested locations:

- `research/mexc_cross_sectional_long_short.py`
- `tests/test_mexc_cross_sectional_long_short.py`
- `research/experiments/20261208-cross-sectional-long-short/RESULTS.md`
- `research/experiments/20261208-cross-sectional-long-short/RESULTS.json`
- `research/experiments/20261208-cross-sectional-long-short/VALIDATION.csv` (or equivalent concise per-week output)

Tests must include at least: exact cohort/panel hash checks; no future information in signals; signal-to-next-open execution timing; 126/21-bar momentum timing; leave-one-out beta benchmark; positive/negative beta fail-closed handling; deterministic top/bottom quintile ties; beta neutrality and 2.0x gross cap; signed funding direction; turnover/cost accounting including final close; no reading of final 147 bars for strategy outcomes; reproducible output regeneration.

Use only the checked-in panels and dependencies already present in the repository. Avoid new packages, data collection, CI workflows or general-purpose frameworks.

## Decision standard

End with `ADVANCE`, `REJECT` or `INCONCLUSIVE` for each candidate and for the comparison. The conclusion must reflect net costs, leg-level economics, portfolio exposures, stability and validation uncertainty. Institutional resemblance, positive gross returns, a strong development statistic or the soft research preference is not evidence of success.

Even a positive exploratory result is not a deployment signal. A further independent research decision would be needed before any claim of robust factor evidence. No forward paper simulation, paper positions, live trading, capital deployment, new MEXC data acquisition or scheduled workflow is allowed.

## Handoff on completion

Update the experiment results, tests, and this task's completion status. Provide the next agent with one evidence-led question, not an automatic parameter sweep. If neither candidate survives, explain which evidence would distinguish a genuinely weak effect from insufficient validation power and move to a materially different hypothesis rather than repeatedly varying these two recipes.


## Execution result (2026-12-08)

The fixed 256-contract comparison was executed offline from recovery artifact 16097339015. The artifact SHA-256 was verified as 901008ea4d4e35297e21903bb3d958c39d0269be9aa21f72300cba685d152ef6; the ZIP integrity check passed with 2,376 unique members. All 512 per-symbol candle/funding gzip members matched the SHA-256 values in coverage. The deterministic cohort digest was 79cf56bd20e48e99a48d34aa091769205cc78d4f531b975edb1740bf6c0ae9f0. The calculation used 347,594 candle rows and 679,301 funding rows.

The compact-panel SHA-256 values in the source manifest were preserved, but the compact panel bytes were not independently rehashed in this runtime. This deviation is disclosed in the results report; the analysis instead used the original artifact after verifying its archive and every raw per-symbol member hash.

At 5 bps slippage, 20-observation exploratory validation net cumulative returns were -12.31% for 6–1 momentum and -12.86% for BAB. Both were negative before slippage. Momentum had a -0.241 cohort-proxy beta; BAB was cohort-proxy beta-neutral with +0.720x mean dollar net exposure and a 2.0x gross cap. The equal-weight rebalanced cohort benchmark returned -6.78%. HAC p-values were 0.385 and 0.398; Holm-adjusted p-values were 0.771. Two-week circular block-bootstrap confidence intervals included zero. Both candidates and the comparison are INCONCLUSIVE and NOT ADVANCED; the 20-week validation sample is low-power.

Nine deterministic tests passed. Two independent full regenerations produced byte-identical result and weekly-output files. The final 147 bars were not accessed by the strategy outcome engine. See the experiment results and next-agent task committed alongside this status update.
