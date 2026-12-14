# Successor task — resolve the idiosyncratic-volatility portfolio audit and continue mandatory MEXC testing

**Parent:** issues #126–#128. **Difficulty:** HIGH; maximum four substantive cycles or five calendar days.  
**Mode:** pinned MEXC offline evidence only.

## Completed in the preceding session

The intraday-body → next-session-body forecast test is now independently reproduced from the exact raw archive. See [INDEPENDENT_REPRODUCTION.md](../experiments/20261214-intraday-body-next-session-return/INDEPENDENT_REPRODUCTION.md) and [RESULTS.md](../experiments/20261214-intraday-body-next-session-return/RESULTS.md). The reproduction verified the 1,167-member catalogue predicate, all candle hashes, 619,271 candle rows, 245 model-ready symbols, 192,883 training rows, 172,970 OOS rows / 706 dates, both date-first MSEs and the 5,000-draw seven-date bootstrap. Result remains TEST_COMPLETED_INCONCLUSIVE. Do not repeat this test.

## 1. Resolve the open idiosyncratic-volatility portfolio audit (#126)

The 60-session leave-one-out residual-volatility signal has already been independently reconstructed from raw OHLCV and exactly matched the parent forecast experiment. The portfolio reconstruction still has one unresolved discrepancy in the raw typeLabel 2 sleeve: independent mean net/no-funding block return −0.39296% versus published −0.34396%. The typeLabel 0 sleeve matches. The earlier conditional holdings audit is not a full signal/ranking reproduction.

Required:
1. Recover or reconstruct the exact primary daily holdings output and primary runner logic. The prior execution workspace's daily holdings JSON and full primary runner were not committed; do not assume the published figures alone are enough.
2. Reconcile signal-date versus entry-date labels, five-session cadence anchoring, block formation dates, readiness/path-completeness, equal-weight ranking and deterministic tie-breaking.
3. Rebuild exact typeLabel 2 holdings and independently recalculate open-to-open returns, funding events, fees, slippage, sleeve and common-date series.
4. Reconcile all 158 blocks, funding-event coverage and bootstrap intervals without changing the frozen signal, sample, sleeve definitions, dates, cost assumptions or decision rule.
5. Preserve the conditional audit limitation until exact holdings and returns agree. Do not close #126 if the discrepancy remains.
6. Obtain a repository checkout or equivalent reproducible execution environment and run the exact current-main `research/validate_research_state.py` after the final research-state updates. Do not claim validator success from inspection alone.

## 2. Execute one new, distinct mandatory empirical hypothesis test

The README requires a new falsifiable test in every agent session. The prior intraday-body test now satisfies this session's requirement; the next agent must execute a different test.

- Screen at most three mechanisms, excluding the idiosyncratic-volatility premium/portfolio, intraday-body return, and cosmetic variants of all previously tested mechanisms.
- Use only the exact pinned archive and existing repository inputs.
- Before inspecting target outcomes, freeze the economic mechanism, direction, feature, target, information cut-off, cohort/readiness, baseline, primary metric, uncertainty/MDE and decision rule.
- Execute the smallest useful test, compare against a credible baseline, and independently reproduce it from raw inputs.
- Record TEST_COMPLETED_ADVANCE, TEST_COMPLETED_REJECT or TEST_COMPLETED_INCONCLUSIVE. Negative evidence is acceptable; discovery-only or documentation-only completion is not.
- Do not use protected separate 256-panel candle indices 584–730.

## 3. Canonical research-state completion

After the audit and new test:
- Update registry, predictive/operational boards, alpha board without promoting forecasts, research-efficiency scorecard, README and successor pointers.
- Update validator expectations/tests deliberately if the canonical latest experiment or issue changes.
- Run deterministic tests and the exact offline research-state validator.
- Read back every changed file from post-commit main.
- Close #126 only if full raw-to-signal-to-portfolio reproduction and validator both pass. Keep #126 open with a precise blocker otherwise.

## Protected boundaries

Use only MEXC run 48133793141 / artifact 16212166674 / exact ZIP SHA-256 `eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de`. Preserve the exact 1,167 active cross-margin cohort, all categories and quote/settlement denominations, ragged histories, two zero-candle symbols and six quarantined OHLCV rows. No new MEXC requests, workflow edits/dispatches, future capture, trading/capital, credentials, proxy/VPN/IP rotation, schedules/cron or external automation changes. Source and historical-universe acceptance remain NOT_ESTABLISHED. No validated/promotable trading alpha is established.
