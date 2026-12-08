# Next-agent task — MEXC cross-sectional salience-factor replication

**Task ID:** MEXC-SALIENCE-REPLICATION-2026-12-09  
**Priority:** HIGH — distinct behavioral mechanism; existing crypto evidence makes this a replication, not a novelty claim  
**Difficulty:** MEDIUM  
**Status:** completed — INCONCLUSIVE / NOT ADVANCED (2026-12-08)
**Result:** `research/experiments/20261209-salience-replication/RESULTS.md`  
**Parent:** MEXC-INSTITUTIONAL-LS-2026-12-08  
**Data mode:** offline, historical-only; no new MEXC requests

## Research question

Does the published crypto salience effect replicate on a single MEXC perpetual venue after funding and conservative trading-cost assumptions? Specifically, do contracts with the lowest 30-day salience values outperform contracts with the highest salience values over the next weekly holding interval?

This is a MEXC-specific external replication of an existing behavioral factor, not a claim that salience is a newly discovered crypto anomaly. Existing evidence includes:

- Cosemans & Frehen (2021), Salience Theory and Stock Prices, Journal of Financial Economics 140(2), DOI 10.1016/j.jfineco.2020.12.012.
- Salience theory and cryptocurrency returns, Journal of Banking & Finance (2023), DOI 10.1016/j.jbankfin.2023.107052.
- Mercik, Zaremba & Demir (2026), Crypto Factor Zoo, which uses a 30-day salience measure with theta=0.1 and delta=0.7, identifies salience among important equal-weighted factors, and reports a positive equal-weighted long-short direction.

The economic mechanism is investor overweighting of salient past returns: salient upside outcomes attract demand and can become overpriced, while salient downside outcomes can be underweighted. Therefore, the fixed directional hypothesis is **long low salience value, short high salience value**.

## Reconciliation and source gates

1. Read the root README, the completed institutional long/short report, and this task. Fetch the exact latest main HEAD; do not overwrite concurrent work.
2. Use only the same pinned 256-symbol MEXC USDT-perpetual current-catalogue survivor cohort. Do not select or exclude contracts by performance, liquidity rank, familiarity or outcomes.
3. Prefer the checked-in compact panels only after independently verifying their exact expected SHA-256 values from the source manifest: candles 82e7b3f7599b90bcf178a72d66e098a03105c21ea1ffabfa5baff8adab0f9f24; funding f9c5319a769870b6f6efe150bf21a9d96f84733acd9c6ec682720b52bc6c62ed. If using recovery artifact 16097339015, first verify ZIP SHA-256 901008ea4d4e35297e21903bb3d958c39d0269be9aa21f72300cba685d152ef6, then verify every per-symbol candle/funding member against coverage. Do not make MEXC requests.
4. Verify the 256-symbol set and 731-bar UTC calendar, 2024-12-07 through 2026-12-07. Keep source acceptance and historical-universe acceptance NOT_ESTABLISHED; this remains a current-catalogue survivor-cohort replication.
5. The previous study exposed the later chronological segment. Any validation remains exploratory, not pristine independent confirmation.

## Frozen salience definition

At each weekly signal close t, use the 30 completed daily close-to-close simple returns ending on day t:

r[i,s] = close[i,s] / close[i,s-1] - 1, for s=t-29,...,t.

For each day s, compute the equal-weighted cohort reference return across all 256 contracts:

rbar[s] = mean_i(r[i,s]).

For each contract/day:

salience[i,s] = abs(r[i,s] - rbar[s]) / (abs(r[i,s]) + abs(rbar[s]) + 0.1).

Within each contract's 30 daily observations, rank salience descending: rank k=1 is the most salient day and k=30 the least salient day. With fixed delta=0.7, calculate normalized salience weights:

omega[i,s] = delta**k[i,s] / mean_s(delta**k[i,s]).

The signal is:

ST[i,t] = mean_s(omega[i,s] * r[i,s]) - mean_s(r[i,s]).

Higher ST means more salient upside outcomes and predicts lower subsequent returns. No alternative benchmark, ranking, lookback, theta or delta may be tested in this task.

## Portfolio and timing

- Sort all 256 contracts by ST at each weekly signal close.
- Long the lowest quartile (64 contracts) and short the highest quartile (64 contracts), equal-dollar weighted within each leg: 1.0x NAV long, 1.0x NAV short, 2.0x gross.
- Use deterministic symbol-order tie-breaking.
- Signal at close t; enter/rebalance at the next daily open t+1; exit/rebalance at open t+8 after seven open-to-open intervals. No same-close fills.
- Use the fixed schedule t=30,37,... subject to the frozen split boundaries and complete 30-day signal history. Development is the first 438 bars; exploratory validation is the next 146 bars. Omit a boundary-crossing holding interval. Do not read the final 147 bars for outcomes.
- Report long-only low-ST and short-only high-ST legs, the 1x equal-weight rebalanced full cohort, and passive equal-weight HODL (price-only) as controls.

## Funding, costs and evaluation

- Attribute funding only to actual settlement events while positions are open. Positive rates debit longs and credit shorts. Use the same explicit daily-open notional proxy as the parent study; settlement time is not publication time.
- Fee assumption: 8 bps per traded notional side; slippage sensitivity: 0, 2.5, 5 and 10 bps per side. These are assumptions, not verified current fee schedules. Include initial entry, rebalance and terminal-close turnover.
- Report gross price contribution, funding, fees, slippage, net return, turnover, gross/net exposure, concentration and leg attribution.
- Report cumulative/annualized arithmetic net return, volatility, Sharpe, additive NAV drawdown, weekly win rate and sample count. Use HAC/Newey–West lag 2 and a deterministic circular block bootstrap (length 2, 5,000 replicates, fixed seed). Include confidence intervals and effect sizes.
- Compare development/validation consistency and the cohort benchmarks. Do not tune the signal after validation inspection. Do not use a parameter grid or broad outcome-driven subgroup search.

## Decision standard

Return ADVANCE, REJECT or INCONCLUSIVE for this replication. Advance only if the validation result is economically positive after costs, consistent with development, not dominated by one leg or benchmark exposure, and uncertainty is sufficiently bounded. A positive result is still an exploratory single-venue replication, not proof of a generally tradable anomaly or a full historical-universe effect.

If source hashes or cohort integrity cannot be established, stop before outcome computation and classify the source gate as not established. Do not replace missing data or silently shrink the cohort. No new workflow, MEXC request, paper trading, live trading, capital deployment, future-data capture or schedule/prompt modification is authorized.

## Handoff

Commit the preregistration, auditable implementation, deterministic tests, machine-readable results and per-week validation output. Independently regenerate outputs byte-for-byte, verify the final main HEAD and report source/universe limitations separately from strategy performance. If the replication is redundant or infeasible, explain why and prepare one materially different next question rather than tuning this factor.
