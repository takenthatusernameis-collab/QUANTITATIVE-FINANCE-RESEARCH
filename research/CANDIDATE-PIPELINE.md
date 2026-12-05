# Unadmitted Candidate Pipeline

Last reconciled: 2026-12-05

This file is the durable working inventory for research ideas that have not passed the admission gates. It is intentionally separate from:

- `tasks/ACTIVE-QUEUE.md`, which points to the one current assignment;
- `research/HYPOTHESIS-REGISTRY.md`, which records admitted, completed, rejected, parked and closed hypothesis outcomes;
- preregistrations, which freeze admitted experiments.

A source failure closes or parks the affected candidate/task, not this pipeline. Preserve useful candidate work and advance the next eligible candidate rather than restarting discovery from zero.

## Candidate state definitions

- **SCREENING** — the next unadmitted candidate to investigate. This is not source acceptance or hypothesis admission.
- **SCREENING** — a bounded source, target, timing or novelty screen is in progress under a task referenced by the active queue.
- **RESERVE** — sufficiently distinct to keep, with a specific next action; it must not be presented as source-accepted.
- **PARKED** — a known blocker prevents current execution. Record the exact re-entry condition; do not count it as a ready reserve.
- **CLOSED** — the candidate or exact route is exhausted. Do not retry under the same identity or relabel it.
- **ADMITTED** — move it into the hypothesis registry and create a preregistration before substantive model implementation. It no longer belongs in the unadmitted queue.

## Current inventory

| Priority | Candidate | State | Mechanism and falsifiable direction | Current evidence and blockers | Next action / re-entry condition |
|---|---|---|---|---|---|
| 1 | `CAND-2026-12-05-SPF-DISPERSION-TREASURY-CURVE-VOL` — cross-sectional professional-forecaster disagreement → subsequent Treasury curve realized variance | **SCREEN NEXT** | Forecast disagreement may add information about subsequent Treasury curve volatility beyond a frozen lagged-volatility baseline. The target window must begin strictly after the official SPF release date. | The Philadelphia Fed publishes D1/D2/D3 cross-sectional dispersion files for surveys since 1968Q4 and a historical release-date file. Exact release dates are documented from 1990Q2, but the 1990Q2 survey was not conducted in real time; earlier true dates are unknown. Historical data have an errata record, and the current dataset is a revised download. During Cycle 1, the official workbook links returned an internal error in the web reader and local download failed before HTTP because this runtime could not resolve www.philadelphiafed.org. No workbook bytes, hash, sheet schema, target history or data-use terms were obtained. The feature source is therefore NOT ACCEPTED; this is an execution-environment failure, not a finding that the official source is invalid. Historical first-publication vintages, time-of-day availability, actual usable sample, target archive acceptance and specific novelty also remain unestablished. | Continue only through Cycle 2 if a materially different, already-authorized retrieval path is available. The current main-branch bridge has no SPF-specific allowlisted command; do not amend PR #15 or self-authorize a runner. If no approved route exists by the task deadline, park this candidate as INCONCLUSIVE/INFEASIBLE and advance discovery. Do not admit or backtest unless both sources pass and novelty/multiplicity review is complete. |
| 2 | Treasury investor-class auction allotment composition → subsequent yield/curve volatility | **PARKED — RELATED-WORK OVERLAP** | Investor-class allocation may proxy for changing marginal duration demand, but this is too close to the already-screened Treasury auction-demand family without a materially distinct mechanism and test. | The prior discovery found official investor-class allotment tables and a published release time, but no distinct preregisterable feature/target design was accepted. A related Treasury auction-demand task was already closed inconclusive. | Reconsider only after a literature and registry comparison establishes a genuinely distinct information set, mechanism and falsifiable target. Do not revive the old auction-demand identity or use a parameter-only variation. |
| 3 | Daily Treasury cash-flow shocks → subsequent broad-market realized variance | **PARKED — PUBLICATION/VINTAGE GAP** | Realized cash-flow surprise intensity may proxy for short-horizon liquidity shocks. | Historical parser and coverage work exists, but archive-wide first-publication timestamps and revision treatment remain insufficiently established; five historical PDFs lack a documented 4 p.m. timing note and two API/PDF detail discrepancies remain unresolved. | Re-enter only when an authoritative historical availability/revision policy resolves the outstanding timing and reconciliation questions. Do not rerun completed parser-only work or treat it as a backtest. |
| 4 | H.4.1 reserve supply → SOFR tail dispersion | **PARKED — NO INDEPENDENT TARGET SAMPLE** | A first-release reserve-supply change may add information about later SOFR dispersion. | The feature panel was provisionally accepted, but the available SOFR test window was already used by the completed OFR experiment; there is no independent historical test window of adequate length. | Reconsider only with a sufficiently large non-overlapping prospective sample or a materially different, independently accepted target. Do not reuse the completed test set. |
| 5 | H.8 bank Treasury/agency holdings → Treasury curve volatility | **CLOSED — SOURCE PREFLIGHT INCONCLUSIVE** | Bank portfolio holdings may affect duration absorption. | The previous bounded preflight found a cross-era classification/parser break and the tested Treasury XML target route returned 404. See [the closed discovery record](FRESH-HYPOTHESIS-DISCOVERY.md) and [registry disposition](../research/HYPOTHESIS-REGISTRY.md). | Do not repeat the same route. A materially different official target archive and an explicit new source design would require a new candidate identity and timebox. |

**Pipeline health:** one candidate is in screening but blocked on source-file retrieval; three are parked for explicit reasons; one is closed. This is not a healthy reserve depth. Replenish the pipeline with at least three materially different candidate concepts where evidence supports them, without padding it with variants of closed or related hypotheses. A parked candidate does not count toward the reserve target.



### Cycle 1 disposition — 2026-12-05

- The official SPF dispersion landing page and documentation were readable. They describe D1/D2/D3 files, each workbook organized by variable worksheets, and cross-sectional percentiles/dispersion across forecast horizons. The official historical release-date file was readable from 1990Q2 onward.
- The documentation says the first real-time Philadelphia Fed survey was 1990Q3; the 1990Q2 survey was not conducted in real time. The release-date file says true deadline/news-release dates before 1990Q2 are unknown. It also documents shutdown-related delays and the 2025Q4 missing historical jump-off values for most variables, with interest-rate exceptions.
- The current published workbook links could not be retrieved: the web reader returned an internal access error for the XLSX files, the container download failed, and direct curl failed with DNS resolution error before HTTP. No HTTP response, workbook bytes, checksum, sheet names, rows, missingness, actual sample count or licence terms were established.
- The SPF page identifies an errata record (last updated 2025-05-16); the cross-sectional dispersion files were last updated 2026-11-16 and documentation 2026-11-20. These are current-vintage files, not proof of original first-release vintages.
- **Feature source:** NOT ACCEPTED (binary retrieval and workbook inspection not completed). **Target source:** NOT TESTED / NOT ACCEPTED. **Candidate:** remains unadmitted. No preregistration, model or backtest.
- This is one substantive source-feasibility cycle consumed and an execution-environment failure before HTTP, not an HTTP rejection by the Philadelphia Fed. The current main-branch control listener has no SPF-specific allowlisted dispatch command. Do not modify PR #15 or create a self-authorizing command. Cycle 2 is permitted only with a materially different, already-authorized acquisition path; otherwise close this candidate at the task deadline and advance/replenish the pipeline.

## Operating loop

1. Reconcile this inventory, the registry, closed records, current runs and active queue before selecting work. Preserve candidate IDs and prior findings.
2. Keep a working shortlist of at least three materially different, actionable candidate concepts where the evidence supports that many. Aim for one `SCREEN NEXT` and at least two genuine `RESERVE` candidates. If fewer qualify, state why and continue discovery; never manufacture candidates to hit a count.
3. For each proposal, record its mechanism, falsifiable prediction, baseline, feature/target pair, official source route, data frequency/history, first-publication and revision treatment, universe/coverage, access/terms, related work, known blockers and one concrete next action.
4. Screen candidates comparatively. Select on research value, distinctness, credible measurement and feasible evidence—not merely on which file is easiest to download.
5. Run one bounded source/target preflight at a time. Keep the remaining candidates in the pipeline. If a candidate fails, classify the failure and move it to PARKED or CLOSED with the exact evidence and re-entry condition; advance the next eligible candidate without closing the pipeline.
6. Replenish reserve candidates while an individual source task is running or after a candidate is consumed. A candidate's cycle/timebox limit applies to that candidate, not to the whole inventory.
7. Promote to ADMITTED only after feature and target sources separately pass, novelty/multiplicity review passes, and a complete preregistration is frozen. Then update the registry and active queue. No model or backtest before this point.
8. Count only distinct valid real-data hypothesis backtests toward the daily empirical target. Discovery, source preflights, parser tests, documentation and repairs do not count.

## Failure classification and fallback

- **Execution failure before HTTP**: distinguish local DNS/routing/TLS/runtime failure from source rejection. Use only a matching, already-authorized exact-SHA runner/command. A generic network probe is not source acceptance.
- **Access-control or terms restriction**: stop the affected route. Do not bypass with proxies, VPNs, IP rotation, alternate identities, private endpoints or new credentials.
- **Incomplete history, vintage, release-time, coverage or target mismatch**: mark the candidate not accepted; only investigate a materially different official source representation when the reason and authorization support it.
- **Schema/parser defect**: repair only if the underlying source remains suitable; validate affected history and adjacent eras. Parser success is not a hypothesis result.
- **Negative empirical result**: preserve and close under the frozen specification. Do not retune, relabel or recycle the test set.

Never let one failed candidate reset discovery. Never let a backlog entry silently become an admitted hypothesis. Keep the candidate inventory concise and remove stale entries when their evidence changes.
