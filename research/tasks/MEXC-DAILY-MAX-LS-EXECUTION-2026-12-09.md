# Successor task — execute the admitted MEXC Daily MAX long/short replication

**Task ID:** `MEXC-DAILY-MAX-LS-EXECUTION-2026-12-09`  
**Status:** READY — execute existing frozen task, do not redesign  
**Difficulty:** MEDIUM  
**Start:** 2026-12-09T15:48:00Z  
**Implementation deadline:** 2026-12-12T15:48:00Z  
**Final conclusion deadline:** 2026-12-14T15:48:00Z  
**Hard cap:** four substantive cycles or five calendar days, whichever occurs first  
**Mode:** offline historical replication; research-only

## Objective

Execute the already-admitted, frozen replication in [`research/tasks/MEXC-DAILY-MAX-LS-2026-12-08.md`](MEXC-DAILY-MAX-LS-2026-12-08.md). Test the published positive daily crypto MAX-effect direction on its specified 256-contract MEXC USDT-perpetual survivor cohort. This is replication, not a novelty claim.

Do not reopen rejected pair, reversal or 50-day momentum work. Do not select a different candidate, alter the sign, tune parameters, change the sample, expand the cohort or substitute the new 1,180-contract acquisition.

## Mandatory first steps

1. Reconcile current `main` and inspect this task, the root README, the institutional long/short policy, and the complete original MAX task.
2. Verify the pinned input files by exact SHA-256 and reconstruct the sorted 256-symbol cohort digest. Use only `data/mexc/strategy_inputs/20261207-data-eligible-crypto-usdt-perps/`.
3. Before calculating any strategy outcomes, record a concise frozen-run entry with the actual start timestamp, source hashes, cohort digest, cycle count, these deadlines, and all original acceptance criteria.
4. Run existing relevant deterministic tests and inspect available dependencies. Do not add a package, workflow, dispatch bridge, scheduled task or external automation.

## Frozen experiment — authoritative specification

The complete specification remains in the original task file. In particular:

- MAX is the maximum of the prior 30 completed daily close-to-close simple returns, inclusive of signal day.
- Long top 51 high-MAX and short bottom 51 low-MAX; equal weights, 1.0x NAV each leg, 2.0x gross, zero initial dollar net.
- Rebalance every seven daily bars; signal at close t, enter at open t+1, hold through the next rebalance at open t+8.
- Funding is realized P&L only for settlement events strictly inside open-position intervals; funding is not a predictor and settleTime is not proof of publication availability.
- Fee assumption 8 bp per traded notional side; slippage sensitivities 0, 2.5, 5 and 10 bp per side. Charge full actual entry, rebalance, exit and terminal-close turnover.
- Compare high-MAX long/short, each individual leg, 1x equal-weight weekly-rebalanced cohort, and passive equal-weight HODL.
- Development uses first 438 bars; exploratory chronological validation uses next 146 bars; do not read outcomes from final 147 bars.
- Fixed cohort is survivor-biased and does not establish a complete historical MEXC universe. State this limitation prominently.

No MEXC or other-venue network requests are permitted. Do not use the new 1,180-contract artifact as a replacement input.

## Required outputs and quality gates

Implement the reproducible engine and tests, then commit:
- implementation under `research/`;
- deterministic tests under `tests/`;
- RESULTS.md and machine-readable RESULTS.json;
- weekly result/attribution CSV as specified by the original task;
- source manifest with exact input hashes and cohort digest;
- concise closure decision: ADVANCE, REJECT or INCONCLUSIVE.

Tests must cover every case in the original task, especially no future-bar leakage, fixed-cohort fail-closed behavior, signed short P&L, funding event boundaries, full close/re-open turnover, terminal close, final-147-bar exclusion, and byte-identical regeneration.

Apply the original decision criteria without relaxation. Validation is exploratory, not pristine OOS. A positive gross result is insufficient; report funding, fees, slippage and net separately, plus uncertainty and baselines. If the short validation sample makes inference weak, choose INCONCLUSIVE rather than overstating evidence.

## Protected boundaries

- No new MEXC requests, alternate-venue data, future-data capture or paper/mock trading.
- No live orders, capital deployment, credentials, strategy deployment or account actions.
- No new GitHub Actions workflow, workflow dispatch, scheduler or external automation change.
- Do not change the separate ChatGPT/app wake-up automation.
- Do not read the final 147 bars for outcomes.
- Do not modify the frozen source cohort or rescue rejected hypotheses.

## Handoff

At conclusion, update the active queue and README pointer only as required. Record all four status dimensions separately: implementation/tests, input integrity, empirical decision, and source/historical-universe limitations. If the task cannot be completed by the deadline, close it honestly as INCONCLUSIVE/INFEASIBLE and explain the exact blocker; do not extend the timebox.

The preceding data acquisition audit is documented in [the 2026-12-09 session report](../../reports/sessions/2026-12-09/2026-12-09T154800Z_mexc-acquisition-independent-audit.md). Its new full-catalogue artifact does not alter this task's pinned 256-contract experiment.
