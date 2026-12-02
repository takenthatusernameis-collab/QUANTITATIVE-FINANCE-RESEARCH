# NY Fed SOFR volume / EFFR-SOFR basis source screen — cycle 1

**Date:** 2026-12-02  
**Candidate:** `QFR-2026-12-02-NYFED-SOFR-VOLUME-ANOMALY-EFFR-SOFR-BASIS-RV-01`  
**Status:** IDEA — NOT ADMITTED; LOW source-only task, cycle 1/2 complete  
**Source run:** [#46906000381](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46906000381)  
**Source SHA:** `28d50b3e3f80ee5786bc3fed74a1ccfc1e0f8741`  
**Manifest:** [preflight.json](../../../generated/nyfed-sofr-volume-basis-source-preflight/46906000381/preflight.json)  
**Raw responses:** [30-day Actions artifact](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46906000381/artifacts/15618307183)

## Candidate

The proposed mechanism is that unusual secured-repo transaction volume may signal changing market depth/participation and contain incremental information about future volatility in the secured/unsecured overnight funding basis. The feature is the absolute log SOFR-volume deviation from the median of the previous 26 SOFR observations with the same weekday. The target is the five-change realized variance of (SOFR-EFFR), expressed in basis points squared. This is a forecast hypothesis, not a causal or trading claim.

This is related to, but distinct from, the completed OFR collateral-rate-wedge → SOFR tail-dispersion forecast. The earlier study uses a collateral-price wedge and forecasts within-SOFR distribution width. This candidate uses repo transaction quantity and forecasts the secured/unsecured funding basis. Any later study must disclose this related-hypothesis family; the results are not independent discoveries.

## Cycle 1 result

The exact-SHA source preflight completed successfully. All eight initial technical gates passed.

| Check | Result |
|---|---:|
| SOFR observations | 2,164 |
| EFFR observations | 2,176 |
| Paired basis observations | 2,164 |
| Date-union coverage | 99.4485% |
| Positive SOFR volume coverage | 100% (2,164/2,164) |
| SOFR volume range | $702bn–$3,508bn |
| Invalid/duplicate rows | 0 |
| Non-empty revision-indicator flags | 0 in current snapshot |
| Eligible origins before non-overlap | 2,026 |
| Non-overlapping forecast origins | 406 |
| First feature origin | 2018-10-02 |
| Last feature origin | 2026-11-16 |
| First target effective date | 2018-10-05 |
| Last target effective date | 2026-11-27 |

The 406-origin count was independently reconstructed from the preserved raw JSON. The reconstruction also found 12 EFFR-only dates and zero SOFR-only dates. The exact mismatch list and calendar-gap inventory are being added to the cycle-2 manifest.

No volume values were imputed. No target dates were on or before the conservative feature-availability date. The last fully paired basis observation used for each baseline ends at the SOFR feature value date; EFFR for that same value date is published at approximately 09:00 ET, so it is available before the conservative one-business-day post-revision buffer expires.

## Publication and vintage review

Official NY Fed documentation states:
- SOFR is published at approximately 08:00 ET for the prior business-day value date.
- EFFR is published at approximately 09:00 ET for the prior business day.
- SOFR and EFFR may be republished around 14:30 ET on the same day.
- SOFR summary statistics may be updated on a lagged quarterly basis and may differ from the original publication.

The source task therefore imposes one full additional NY Fed business-day buffer after the SOFR publication date and requires every target effective date to be strictly later. The historical Markets API remains a current snapshot, not an immutable first-publication archive. Empty revision-indicator fields do not prove that no retrospective revisions occurred. Maximum evidence tier is PROVISIONAL.

Official references:
- [SOFR publication](https://www.newyorkfed.org/markets/reference-rates/sofr)
- [EFFR publication](https://www.newyorkfed.org/markets/reference-rates/effr)
- [Publication and revision policy](https://www.newyorkfed.org/markets/reference-rates/additional-information-about-reference-rates)
- [Markets Data API](https://markets.newyorkfed.org/static/docs/markets-api.html)
- [2018-12-05 closure notice](https://www.newyorkfed.org/markets/opolicy/operating_policy_181204)
- [2026-04-03 closure notice](https://www.newyorkfed.org/markets/opolicy/operating_policy_260312a)
- [2026-07-03 closure notice](https://www.newyorkfed.org/markets/opolicy/operating_policy_260618a)

## Cycle 2 required

The updated preflight records EFFR-only/SOFR-only dates and multi-day calendar gaps explicitly. Cycle 2 must:
1. Re-run the exact official APIs and preserve the new raw response artifact.
2. Independently confirm the 12 EFFR-only dates, zero SOFR-only dates, and that no unexplained calendar gap exceeds the frozen threshold.
3. Confirm the 08:00/09:00/14:30 publication alignment and quarterly revision ceiling.
4. Recalculate the non-overlapping origin count from the new raw artifact.
5. Keep the candidate unadmitted until the source task closes and a separate timeboxed hypothesis preregistration is frozen.

No model, backtest, parameter tuning, holdout inspection, PnL calculation or strategy ranking was performed or authorized in this cycle.
