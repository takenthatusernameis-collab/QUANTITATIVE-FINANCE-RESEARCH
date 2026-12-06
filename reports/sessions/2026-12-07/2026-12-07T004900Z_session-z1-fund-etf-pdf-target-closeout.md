# Z.1 mutual-fund / ETF Treasury-flow source screen — Cycle 2 closeout

**Date:** 2026-12-07  
**Candidate:** `CAND-2026-12-05-Z1-FUND-ETF-TREASURY-FLOW-COMPOSITION-CURVE-VOL`  
**Disposition:** CLOSED — INCONCLUSIVE / INFEASIBLE; IDEA — NOT ADMITTED  
**Budget:** LOW, 2/2 substantive cycles consumed

## Objective

Test whether official dated Z.1 PDFs can provide a historically comparable mutual-fund versus ETF Treasury-acquisition feature, and whether official daily Treasury yields meet the frozen target timing/vintage requirements. This was source-only. No model or backtest was authorized.

## Verified PDF evidence

| Dated release | Document evidence | Result |
|---|---|---|
| 1998-06-11, 1998:Q1 | 124-page PDF; separate Mutual Funds sector F.122; no occurrence of "Exchange-traded funds" and no separate ETF sector | Paired feature unavailable in this sampled vintage |
| 2006-03-09, 2005:Q4 | 124-page PDF; distinct Mutual Funds and Exchange-traded funds rows; Treasury-security transaction rows present | Pair observable |
| 2009-03-12, 2008:Q4 | 123-page PDF; distinct mutual-fund and ETF rows | Pair observable |
| 2015-06-11, 2015:Q1 | 179-page PDF; distinct rows and Treasury-security transaction lines | Pair observable |

The PDFs are directly linked from the Federal Reserve's dated release archive. The 1998 PDF's absence of an ETF sector is a structural measurement limitation, not a network error. The sampled 2006, 2009 and 2015 PDFs demonstrate that the separate pair existed by 2006, but do not establish every intervening quarter or a complete continuous panel.

## Sample-size gate

The frozen minimum is 120 non-overlapping quarterly origins. Starting no earlier than the first sampled vintage with the distinct pair (2006-03-09, reporting through 2005:Q4) and extending through the latest released 2026:Q1 observation yields at most approximately 82–83 complete quarterly periods depending on whether the first observation is counted; even the deliberately generous 2001:Q1–2026:Q1 upper bound is only 101 quarterly observations. The prior task's approximate 102 upper bound is therefore conservative; in either case the count is below 120 before publication lag, missingness, vintage exclusions or target alignment. The 1998 vintage cannot extend the pair because ETF is not separately identified.

This hard gate fails. A full archive parse would not rescue the frozen 120-origin requirement without changing the feature definition or threshold, neither of which is permitted after screening.

## Publication/vintage observations

- The 1998 PDF front matter specifies 4:00 p.m. EDT on June 11, 1998.
- The 2015 PDF front matter specifies 12:00 noon Eastern on June 11, 2015.
- The 2015 release explains that seasonal factors are recalculated annually and that data are subject to ongoing revision when source data or methods change.
- Dated PDFs preserve individual published snapshots, but the bounded screen did not enumerate all reposts/corrections or reconstruct every quarter's first-release value.

Therefore, the PDF route is real and useful, but a full point-in-time panel is not accepted.

## Daily Treasury-yield target

Official Treasury documentation supports a daily par-yield curve history from 1990 and describes CMTs as interpolated yields based on indicative bid-side quotations obtained at or near 3:30 p.m. ET. The current table reports a publication timestamp for the current response, and the XML feed supports year/all-years retrieval.

The public documentation inspected does not establish a complete historical publication timestamp for each daily observation or an archive-wide correction/revision policy. Current CSV/XML history is not a dated first-release archive. The target therefore remains NOT ACCEPTED under the frozen point-in-time criterion.

## Final gate table

| Gate | Result |
|---|---|
| Current feature identities | Identified |
| Historical paired-category continuity | NOT ACCEPTED; ETF category absent in 1998 sample |
| 120 quarterly origins | FAIL; generous upper bound below 120 |
| Dated release snapshots | Verified for sampled PDFs |
| Archive-wide first-release/repost reconstruction | Not completed; not justified after sample gate failure |
| Treasury daily target history | Available |
| Historical target publication/vintage and correction policy | NOT ACCEPTED |
| Overall source acceptance | NOT ACCEPTED |
| Admission / model / backtest | Not authorized / not performed |

## Disposition and next action

Close only this candidate as INCONCLUSIVE/INFEASIBLE. This is not a predictive-performance rejection. Do not retry the same CSV ZIP URLs, substitute a different ETF proxy, use a different investor sector, lower the 120-origin threshold, or reopen this candidate under the same identity. A materially different feature or target is a new candidate and requires a fresh novelty review and timebox.

The active queue is now empty. Next action is comparative discovery and evidence-backed replenishment of the unadmitted candidate pipeline. Existing SPF, BIS, CFTC and Treasury route dispositions remain unchanged.

## Protected constraints and KPI

No workflow, runner, bridge command, credential, PR #15 state, scheduled automation, paid data, live trading or capital deployment was changed. No model, forecast, backtest, holdout inspection or PnL claim occurred. The 2026-12-06 daily real-data backtest target remains missed; source preflight does not count.
