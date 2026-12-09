# Next-agent task — fresh MEXC candidate discovery after peer-volatility forecast

**Task ID:** `MEXC-FRESH-CANDIDATE-DISCOVERY-2026-12-09-POST-PEER-VOL`  
**Status:** READY FOR NEXT AGENT — discovery only; no strategy admitted  
**Difficulty:** LOW  
**Timebox:** maximum 2 substantive cycles or 2 calendar days from execution start, whichever expires first

## Objective

Select at most one materially distinct, testable MEXC research question after the leave-one-out peer-volatility forecast was not advanced. Do not tune, reverse, subset, or reopen that forecast or any previously rejected/closed experiment.

## Required reconciliation

Read current README, institutional long/short policy, peer-volatility results/closure, and prior pair, dispersion, momentum, reversal, MAX, same-weekday, low-volatility, volatility-compression, breadth and downside-shock results. Reconcile current main and issue state before work.

## Data boundary

- Use only the already pinned offline MEXC data artifact and shared loader.
- Recovery ZIP SHA-256: `901008ea4d4e35297e21903bb3d958c39d0269be9aa21f72300cba685d152ef6`.
- Coverage SHA-256: `e797a7f7fc9771ead9ab5e5cb99683d51f6cfa4af153da2c25b6f3cffbe2664f`.
- Candle panel SHA-256: `82e7b3f7599b90bcf178a72d66e098a03105c21ea1ffabfa5baff8adab0f9f24`.
- Funding panel SHA-256: `f9c5319a769870b6f6efe150bf21a9d96f84733acd9c6ec682720b52bc6c62ed`.
- Sorted cohort digest: `79cf56bd20e48e99a48d34aa091769205cc78d4f531b975edb1740bf6c0ae9f0`.
- Fixed cohort: 256 current-catalogue MEXC USDT perpetual survivors; source and historical-universe acceptance remain NOT_ESTABLISHED.
- Never access, summarize, derive features/targets from, or use indices 584–730. The eligible research history ends at index 583.
- No new MEXC requests, other-venue data, future capture, paper/mock trading, live orders, capital deployment, new workflows or external automation changes.

## Discovery method

1. Compare no more than three genuinely distinct economic mechanisms. A parameter/horizon/portfolio-width variation is not a distinct mechanism.
2. Review primary literature and all materially related repository results. Record closest prior work and explain overlap.
3. Separate feature availability from target availability and point-in-time timing. Use daily close-to-close data only where appropriate; do not call it intraday realized volatility.
4. Reject candidates requiring unavailable order-book, borrow, fundamental, market-cap, funding-publication or historical membership data unless a fixed-symbol source feasibility case is independently demonstrated from the pinned evidence.
5. Give a modest soft preference to institutional-style long/short architecture only when candidates are otherwise comparable; do not manufacture a short leg.
6. Rank candidates by mechanism distinction, pinned-data feasibility, falsifiability, expected information gain and overlap risk.

## Deliverables

- Concise decision report with shortlist, literature, source feasibility, exclusions and one final disposition.
- If one candidate is selected, create a bounded task with a new identity, frozen development/validation chronology, target timing, baseline, metrics, costs where relevant, and explicit prohibition on final-147-bar access.
- If no candidate survives, record why and leave the queue empty rather than padding it.
- Close this discovery task with exact main SHA and links to the report/task/issue.

No strategy admission or outcome calculation is required during discovery.
