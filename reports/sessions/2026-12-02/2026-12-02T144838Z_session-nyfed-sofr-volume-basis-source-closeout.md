# NY Fed SOFR volume / EFFR-SOFR basis source screen — final disposition

**Date:** 2026-12-02  
**Candidate:** `QFR-2026-12-02-NYFED-SOFR-VOLUME-ANOMALY-EFFR-SOFR-BASIS-RV-01`  
**Source task:** LOW, 2/2 cycles complete; CLOSED — PROVISIONAL_ACCEPTED  
**Cycle 1:** [#46906000381](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46906000381)  
**Cycle 2:** [#46906956934](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46906956934)  
**Final manifest:** [preflight.json](../../../generated/nyfed-sofr-volume-basis-source-preflight/46906956934/preflight.json)  
**Cycle-2 raw artifact:** [30-day Actions artifact](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46906956934/artifacts/15619077187)

## Final source evidence

| Check | Result |
|---|---:|
| SOFR rows | 2,164 |
| EFFR rows | 2,176 |
| Paired basis dates | 2,164 |
| Paired coverage of date union | 99.4485% |
| Positive SOFR volume | 2,164/2,164 (100%) |
| SOFR volume range | $702bn–$3,508bn |
| Invalid/duplicate rows | 0 |
| Non-empty revision-indicator flags | 0 in current snapshot |
| Eligible origins before non-overlap | 2,026 |
| Non-overlapping forecast origins | 406 |
| First feature origin | 2018-10-02 |
| Last feature origin | 2026-11-16 |
| First target date | 2018-10-05 |
| Last target date | 2026-11-27 |

Cycle 1 and cycle 2 raw response bodies were byte-for-byte identical. The SHA-256 hashes were:
- SOFR: `94ea759ae1a1f99f16433cbe7cf07ecd06d21a6f9ce51f38660387d2f2407b72`
- EFFR: `b46eaacaeb7d858a8932e8f27ccffcc07f40dcb22916f0b327326cb9a6c6bec2`

The 406 non-overlapping forecast origins were independently reconstructed from the preserved raw JSON. All ten final technical gates passed.

## Publication-calendar reconciliation

The exact 12 EFFR-only dates were:
`2018-12-05`, `2019-04-19`, `2020-04-10`, `2020-07-03`, `2021-04-02`, `2021-12-24`, `2022-04-15`, `2023-04-07`, `2024-03-29`, `2025-04-18`, `2026-04-03`, `2026-07-03`.

There were zero SOFR-only dates. The 2018-12-05 NY Fed statement explicitly says SOFR/BGCR/TGCR were not published while EFFR publication remained on schedule. The April 3 and July 3, 2026 statements similarly document no Treasury repo reference-rate publication while EFFR continued on its normal Federal Reserve holiday calendar. Other mismatches are consistent with Good Friday, July 3 and Christmas Eve repo-market closures.

The raw date sequences contained 70 SOFR and 59 EFFR gaps longer than three calendar days. Independent review found every one was exactly four calendar days, spanning Thursday-to-Monday or Friday-to-Tuesday long weekends. Maximum gap was four days; no unexplained longer gap was present.

Official references:
- [NY Fed publication and revision policy](https://www.newyorkfed.org/markets/reference-rates/additional-information-about-reference-rates)
- [2018-12-05 closure statement](https://www.newyorkfed.org/markets/opolicy/operating_policy_181204)
- [2026-04-03 closure statement](https://www.newyorkfed.org/markets/opolicy/operating_policy_260312a)
- [2026-07-03 closure statement](https://www.newyorkfed.org/markets/opolicy/operating_policy_260618a)

The NY Fed says SOFR is published around 08:00 ET and EFFR around 09:00 ET for the prior business day. It may republish affected rates and summary statistics around 14:30 ET. SOFR summary statistics are updated shortly after quarter-end and may differ from original publications. The current API has no non-empty revision-indicator flags, but that does not prove first-publication values are preserved. The historical API is a current snapshot, not an immutable first-release archive.

## Final disposition

**PROVISIONAL_ACCEPTED — source task CLOSED after 2/2 cycles.**

The source route is adequate for a retrospective exploratory forecast test with strict publication-lag controls, but the historical volume feature can contain retrospective quarterly revisions. All later results must remain PROVISIONAL and cannot be called genuinely point-in-time, real-time, deployable or independently validated without an authoritative first-release archive or prospective immutable capture.

No model or backtest was run under the source-only task. A separate MEDIUM hypothesis timebox and preregistration were created before model implementation:
- [Frozen preregistration](../../../research/PREREGISTERED-QFR-2026-12-02-NYFED-SOFR-VOLUME-ANOMALY-EFFR-SOFR-BASIS-RV-01.md)
- [MEDIUM implementation task](../../../tasks/SOFR-VOLUME-BASIS-FORECAST.md)

The new hypothesis timebox starts 2026-12-02T14:49:01Z, permits at most four substantive cycles, has an implementation deadline of 2026-12-05T14:49:01Z and a final conclusion deadline of 2026-12-07T14:49:01Z.
