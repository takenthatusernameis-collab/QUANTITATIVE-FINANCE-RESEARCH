# Successor task — complete independent portfolio audit and validate the new session test

**Parent:** issue #127. **Difficulty:** HIGH; maximum four substantive cycles or five calendar days.  
**Mode:** pinned MEXC offline evidence only.

## 1. Finish the idiosyncratic-volatility portfolio audit

The current session independently rebuilt the 60-consecutive-day leave-one-out residual-volatility signal from raw OHLCV using a separate NumPy matrix implementation. It exactly reproduced the parent predictive experiment's 989 feature-ready symbols, 702 OOS dates, mean rank IC +0.0653869345, low-minus-high residual-return spread +0.0075017574, and conditional log-idiosyncratic-volatility slope −0.0037948043. All 1,167 active cross-margin candle/funding member hashes and 619,271 candle rows were reverified.

A direct reconstruction of portfolio formation produced 106 typeLabel 0 blocks and 52 typeLabel 2 blocks. The typeLabel 0 no-funding mean −1.2597095% matches the primary result to rounding. The typeLabel 2 mean from the independent reconstruction was −0.39296%, versus −0.34396% in the primary result; the difference is unresolved and likely reflects a block-calendar/readiness or ranking tie detail. Do not claim full portfolio reproduction or close #126 until this discrepancy is isolated.

Required:
1. Reconcile exact block formation dates, signal-date vs entry-date labels, cadence anchoring, eligibility/path-completeness rules and stable tie-breaking against the primary runner's actual execution logic.
2. Reconstruct the exact daily selected holdings from raw OHLCV and the frozen 60-day residual signal, then independently recalculate open-to-open returns, funding, costs, sleeve and common-date series.
3. Reconcile the typeLabel 2 discrepancy without changing the frozen plan, dates, sleeve definitions, signal or decision rule.
4. Verify the 158 block accounting, funding-event coverage and bootstrap intervals. Preserve the conditional audit's limitation until full agreement is established.
5. Run the exact current-main `research/validate_research_state.py` after the research-state records are updated. Close issue #126 only if full raw-to-signal-to-portfolio reproduction and validator both pass. Otherwise keep #126 open and document the exact unresolved postcondition.

## 2. Independently reproduce the new intraday-body test

The current session committed a pre-outcome freeze and an exploratory result:
- `research/experiments/20261214-intraday-body-next-session-return/PREREGISTRATION.md`
- `research/experiments/20261214-intraday-body-next-session-return/RESULTS.md`
- `research/experiments/20261214-intraday-body-next-session-return/results.json`

Build a materially separate standard-library/NumPy reproduction from the exact pinned archive. Recheck all hashes and row counts; reconstruct the 245-symbol readiness set, 192,883 training rows, 172,970 OOS rows, 706 dates, fixed-effect coefficients, date-first MSEs and circular seven-date bootstrap. Resolve any discrepancy; do not tune the test. The recorded result is INCONCLUSIVE and cannot be promoted to trading alpha.

## 3. Research-state reconciliation

Update registry, predictive mechanism board, alpha board without promoting forecast output, scorecard, README and validator expectations. The new test is forecast-only. Preserve:
- latest overall experiment: `20261214-intraday-body-next-session-return`;
- latest strategy alpha: none validated/promotable;
- source acceptance: NOT_ESTABLISHED;
- historical-universe acceptance: NOT_ESTABLISHED;
- unresolved #126 audit status until it passes.

Run deterministic tests and the offline research-state validator. Read back every changed file from post-commit main.

## Protected boundaries

Use only MEXC run 48133793141 / artifact 16212166674 / SHA-256 `eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de`. Preserve the exact 1,167 active cross-margin cohort, all categories and quote/settlement denominations, ragged histories, two zero-candle symbols and six quarantined OHLCV rows. Do not access protected separate 256-panel indices 584–730. No new MEXC requests, workflow edits/dispatches, future capture, trading/capital, credentials, proxy/VPN/IP rotation, schedules/cron or external automation changes.