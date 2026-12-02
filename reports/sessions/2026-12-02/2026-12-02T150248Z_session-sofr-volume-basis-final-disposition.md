# Session — SOFR volume anomaly / EFFR-SOFR basis variance: final disposition

**Session timestamp (UTC):** 2026-12-02T15:02:48Z  
**Hypothesis ID:** QFR-2026-12-02-NYFED-SOFR-VOLUME-ANOMALY-EFFR-SOFR-BASIS-RV-01  
**Final status:** CLOSED — INCONCLUSIVE  
**Evidence tier:** PROVISIONAL

## Research output

The admitted forecast experiment completed its frozen four-output work plan. The exact-source empirical execution passed, an independent audit reproduced the result from the downloaded raw-source artifact, and the frozen disposition is **INCONCLUSIVE**. The augmented model underperformed the HAR-RV baseline on validation and test, but the preregistered NO-GO conjunction did not trigger because the standardized training volume coefficient was positive.

## Execution provenance

- Initial exact-source attempt: [run #46908917212](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46908917212), failed during direct module import.
- Repair: [commit 372844472196dee15731e225d361e40a0d595873](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/commit/372844472196dee15731e225d361e40a0d595873); admission guard [#46909029087](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46909029087) passed.
- Final empirical execution: [run #46909164953](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46909164953), workflow_dispatch, exact source SHA 372844472196dee15731e225d361e40a0d595873, forecast and persist-evidence jobs both successful.
- Raw-source/implementation artifact: [artifact #15619144769](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46909164953/artifacts/15619144769), 53,747-byte ZIP, 30-day retention. It contains the synthetic implementation-acceptance result, empirical result and exact raw SOFR/EFFR JSON response bodies.
- Metadata-only persisted result: [forecast.json](../../generated/sofr-volume-basis-forecast/46909164953/forecast.json).
- Accepted source manifest: [cycle-2 preflight manifest](../../generated/nyfed-sofr-volume-basis-source-preflight/46906956934/preflight.json).

## Independent artifact audit

The ZIP was downloaded and inspected in the audit runtime. SHA-256 was independently recomputed over the raw JSON bodies:

| Source | Rows | Independently computed SHA-256 |
|---|---:|---|
| SOFR | 2,164 | 94ea759ae1a1f99f16433cbe7cf07ecd06d21a6f9ce51f38660387d2f2407b72 |
| EFFR | 2,176 | b46eaacaeb7d858a8932e8f27ccffcc07f40dcb22916f0b327326cb9a6c6bec2 |

Both hashes exactly match the persisted forecast and accepted cycle-2 manifest.

The independent reconstruction found 2,164 paired basis dates, 2,176 union dates, 12 EFFR-only dates, zero SOFR-only dates and 99.4485% paired coverage. It rebuilt 406 non-overlapping forecast origins from 2018-10-02 through 2026-11-16; target effective dates run from 2018-10-05 through 2026-11-27. Every target begins strictly after feature availability, contains six consecutive paired effective dates, and has five consecutive basis changes. The frozen chronological split is 243 train / 80 validation / 81 test with purged origin indices 243 and 324. Cross-partition target-return interval overlap counts are zero.

The audit independently refit train-standardized OLS models and reproduced the persisted metrics and coefficients to floating-point precision:

| Partition | Baseline RMSE | Augmented RMSE | Baseline MAE | Augmented MAE | RMSE improvement |
|---|---:|---:|---:|---:|---:|
| Train (243) | 1.545287504 | 1.543274208 | 1.062852365 | 1.061426895 | +0.1303% |
| Validation (80) | 1.363727887 | 1.377480752 | 1.093466344 | 1.109313642 | -1.0085% |
| Test (81) | 1.282027855 | 1.302500596 | 1.035981900 | 1.058729951 | -1.5969% |

The standardized training coefficient on the volume-anomaly feature is **+0.081133296**.

The independently recomputed paired test squared-error improvement (baseline loss minus augmented loss) has mean **-0.052912382**. The preregistered circular moving-block bootstrap (2,000 replications, block length 5 origins, seed 20261202) reproduces the 95% percentile interval **[-0.080063044, -0.027242733]**; zero of the 2,000 bootstrap draws is positive. The interval is entirely below zero, indicating worse paired test loss for the augmented model.

## Frozen decision

The validation and test RMSE improvement thresholds both fail; the paired bootstrap lower bound is not positive. Therefore the all-criteria provisional-promotion rule fails.

The frozen NO-GO rule requires both:
1. Test RMSE at least 1% worse than baseline; and
2. A non-positive standardized training volume coefficient.

The first condition holds (-1.5969% improvement), but the second does not (+0.081133). The exact preregistered disposition is therefore **INCONCLUSIVE**, not NO-GO. The result is not retuned, and no validation/test reuse or alternate specification is authorized.

## Evidence ceiling and related work

The historical NY Fed Markets API is a current-vintage snapshot. SOFR summary statistics may be revised on a lagged quarterly basis; no immutable historical first-publication volume archive was established. The result is therefore retrospective and **PROVISIONAL**. It cannot support a genuine point-in-time, real-time, causal, trading-edge, PnL, live-use or deployment claim.

The candidate is related to the earlier OFR collateral-rate-wedge → SOFR tail-dispersion experiment. These are not independent discoveries and must be discussed as a related hypothesis family.

## Cycle accounting and KPI

All four planned substantive outputs are complete:

1. Implementation acceptance — deterministic source/model tests and network-free synthetic end-to-end check passed in the final run.
2. Empirical execution — exact-source forecast completed and raw bodies preserved.
3. Independent audit — hashes, reconstruction, timing, split/purge, metrics, coefficients and bootstrap independently reproduced.
4. Final disposition — frozen INCONCLUSIVE result and repository handoff completed.

The 2026-12-02 daily real-data backtest minimum was already met by the distinct CFTC TFF concentration-breadth / VIX experiment [#46780148747](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46780148747). This SOFR experiment was additional research and does not change the daily KPI assessment.

## Repository changes and next action

Updated the task, registry, queue, preregistration and README. Removed the normal bridge command /qfr-run-sofr-volume-basis-forecast from the owner-only control listener. The workflow and research code remain in the repository as historical audit material; do not dispatch this closed specification again. Any independent replication or materially changed source/feature/target requires a new hypothesis identity, novelty review and difficulty-adjusted timebox.

There are now **zero active workstreams**. The next wake-up should conduct fresh, materially distinct hypothesis discovery and source-feasibility screening rather than reopening this experiment.

## Research versus operations

- Research: raw-source verification, independent reconstruction, OLS/metric/bootstrap audit and final hypothesis disposition.
- Operations: workflow repair, artifact retrieval, atomic Git Data API commit and retirement of the bridge command.
- No live orders, capital deployment, trading strategy or PnL analysis occurred.


## Post-closeout candidate discovery — not admitted

A bounded literature/source discovery screen revisited the repository's existing JOLTS industry-dispersion idea. The official [BLS archived JOLTS release index](https://www.bls.gov/bls/news-release/jolts.htm) lists monthly releases back to February 2004 and includes HTML/TXT/PDF formats in different eras. BLS explicitly cautions that archived release data may have been revised in subsequent releases. The [BLS JOLTS presentation methodology](https://www.bls.gov/opub/hom/jlt/presentation.htm) states that monthly estimates are released at 10:00 a.m. Eastern on preannounced dates, usually in the second week of the month. The current [October 2026 release](https://www.bls.gov/news.release/jolts.htm) contains industry-level non-seasonally adjusted quits and layoffs/discharges rate tables (Tables 11 and 12) and notes that the prior month is revised.

This makes the existing JOLTS candidate a plausible next **source-only** investigation, not an admitted model. The archive index's coverage and publication-time statements are encouraging, but the BLS revision warning means that immutable first-release integrity cannot be assumed from the current LABSTAT series or from the index alone. A bounded preflight should sample cross-era archived release files, reconstruct the ten intended private-industry series, identify historical table/schema breaks, map each observation to its first archived release and scheduled publication timestamp, and establish the target-market close after the 10:00 a.m. ET release. No new task, timebox, source acceptance, model implementation or backtest was started in this session. The existing registry status remains IDEA — NOT ADMITTED.

**Next wake-up priority:** decide whether to open a LOW, two-cycle source-only JOLTS preflight. If first-release archive integrity or target timing cannot be established within that budget, close the route without admitting the hypothesis.
