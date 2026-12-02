# LOW source-feasibility task — NY Fed SOFR volume / unsecured-secured funding-basis volatility

**Candidate ID:** `QFR-2026-12-02-NYFED-SOFR-VOLUME-ANOMALY-EFFR-SOFR-BASIS-RV-01`  
**Status:** COMPLETE — PROVISIONAL_ACCEPTED; source-only task closed after 2/2 cycles  
**Task start (UTC):** 2026-12-02T14:34:47Z  
**Difficulty:** LOW — two substantive cycles; one official API family and one paired target construction  
**Implementation/source-screen deadline (UTC):** 2026-12-04T14:34:47Z  
**Final task conclusion deadline (UTC):** 2026-12-04T14:34:47Z  
**Expiry rule:** If source semantics, coverage, alignment or reproducibility remain unresolved at either the two-cycle cap or deadline, close this exact route as INCONCLUSIVE/INFEASIBLE. Do not admit a model, backtest, tune, or inspect empirical performance.

## Candidate research question (not admitted)

Does an unusual daily change in the **quantity of secured overnight repo activity** contain incremental information about subsequent volatility in the **secured-versus-unsecured overnight funding basis**, beyond the basis' own recent realized-variance dynamics?

- Feature candidate: absolute log-volume anomaly for SOFR effective date (t), computed against the median of the previous 26 SOFR observations having the same weekday. No future observations enter the reference median.
- Feature availability: SOFR is published for its prior business-day value date at approximately 08:00 ET. Allow the same-day revision window through approximately 14:30 ET, then impose one additional full New York Fed business-day buffer. The candidate signal is therefore treated as available on the second business day after its SOFR effective date.
- Target candidate: five-observation realized variance of daily changes in (SOFR-EFFR), expressed in basis points, using six consecutive paired effective dates. Every target effective date must be strictly later than the conservative feature-availability date.
- Baseline candidate: HAR-RV(1,5,22) of the paired funding-basis changes, using only observations fully available by the feature date. These definitions are for feasibility/alignment screening only; the final model, splits, acceptance thresholds and bootstrap must be frozen in a separate hypothesis preregistration if sources pass.

This is a forecast hypothesis, not a causal claim, trading strategy, PnL test or authorization for live use.

## Why this is materially distinct

The completed OFR collateral-wedge study used a **price-based collateral-class wedge** to forecast SOFR transaction-rate-tail dispersion. This candidate instead uses **transaction quantity/volume anomaly** as the proposed liquidity-depth mechanism and targets the **secured/unsecured funding basis**, not SOFR's within-market percentile width. The questions are related within the repo/funding complex; disclose this related-hypothesis family and do not compare their forecast scores as independent discoveries. This is not a parameter variation of the OFR model.

The literature screen found adjacent, not identical, work:
- Shapir and David-Pur (2023), *Shedding light on the dynamics of the secured overnight financing rate*, examines SOFR-EFFR and SOFR-IOER spreads and their drivers. DOI: https://doi.org/10.1111/irfi.12439.
- Krishnamurthy, Nagel and Orlov (2014), *Sizing Up Repo*, studies repo-volume contractions and repo-market runs using crisis-era repo data. DOI: https://doi.org/10.1111/jofi.12168.
- The New York Fed publishes SOFR transaction volume and distribution percentiles as part of the official reference-rate output.

The narrow candidate distinction is the incremental forecasting content using a conservative publication-aligned historical construction of an abnormal SOFR volume measure for future EFFR-SOFR basis variance. Do not claim the broader economic mechanism is novel.

## Authoritative sources

1. NY Fed SOFR page and methodology: https://www.newyorkfed.org/markets/reference-rates/sofr
2. NY Fed EFFR page and methodology: https://www.newyorkfed.org/markets/reference-rates/effr
3. NY Fed publication/revision policy: https://www.newyorkfed.org/markets/reference-rates/additional-information-about-reference-rates
4. NY Fed Markets Data API documentation: https://markets.newyorkfed.org/static/docs/markets-api.html
5. SOFR endpoint: https://markets.newyorkfed.org/api/rates/secured/sofr/search.json
6. EFFR endpoint: https://markets.newyorkfed.org/api/rates/unsecured/effr/search.json

The NY Fed says SOFR is published at approximately 08:00 ET for the prior business-day value date and EFFR at approximately 09:00 ET for the prior business day. The NY Fed may republish affected rates and summary statistics around 14:30 ET on the same day. SOFR summary statistics may also be updated on a lagged quarterly basis and may differ from the original publication. The historical API is therefore not presumed to be a complete immutable first-publication archive.


## Cycle 1 completed — 2026-12-02T14:43:50Z

Exact-SHA source run [#46906000381](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46906000381) completed with `execution_status=COMPLETED` and `source_acceptance=PROVISIONAL_ACCEPTED`. The [metadata manifest](../reports/generated/nyfed-sofr-volume-basis-source-preflight/46906000381/preflight.json) is committed to main. The 30-day [raw-response artifact](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46906000381/artifacts/15618307183) contains the two exact JSON bodies; neither body was committed to Git.

Cycle-1 observations:
- SOFR: 2,164 unique rows, 2018-04-02 through 2026-12-01; 2,164/2,164 positive volume observations (100% coverage), $702bn–$3,508bn; zero invalid rows.
- EFFR: 2,176 unique rows over the same date endpoints; zero invalid rows.
- Paired basis: 2,164 observations over a 2,176-date union (99.4485% coverage).
- 406 non-overlapping five-change target windows survived the 26-same-weekday warm-up and conservative publication/revision lag. First origin 2018-10-02 / first target date 2018-10-05; last origin 2026-11-16 / last target date 2026-11-27.
- Zero missing/invalid SOFR volume rows, zero baseline calendar gaps, zero target calendar gaps and zero target dates on/before feature availability.
- The current API snapshot had no non-empty revision-indicator flags. This does **not** establish that no historical revisions occurred.

An independent reconstruction from the preserved raw JSON reproduced 2,026 eligible origins before target de-overlap and exactly 406 non-overlapping origins. It also identified 12 EFFR-only dates and no SOFR-only dates; the calendar reconciliation is being added to cycle 2. Official NY Fed policy explains the different calendars: SOFR is not published on SIFMA full-closure/repo-holiday dates, while EFFR follows the NY Fed holiday schedule. The special 2018-12-05 closure and 2026-04-03 / 2026-07-03 closures have explicit NY Fed notices:
- https://www.newyorkfed.org/markets/opolicy/operating_policy_181204
- https://www.newyorkfed.org/markets/opolicy/operating_policy_260312a
- https://www.newyorkfed.org/markets/opolicy/operating_policy_260618a

The source tier remains PROVISIONAL because SOFR summary statistics may be updated quarterly and the historical API is not an immutable first-publication archive. Cycle 2 must persist the exact EFFR-only/SOFR-only date lists, reconcile all multi-day gaps, and independently rerun the updated calendar checks. No model or backtest is authorized in this source-only task.

## Cycle 1 — exact-SHA technical source preflight

- Retrieve full available SOFR and EFFR histories from 2018-04-02 through the latest complete observation.
- Record exact response URLs, status, content type, bytes, SHA-256, ETag and Last-Modified metadata; preserve raw response bodies in a 30-day Actions artifact, never in Git.
- Validate JSON schema, finite positive SOFR volume, finite rates, duplicate keys, date coverage, revision indicators, missing values and paired-date overlap.
- Construct the conservative publication/availability mapping and target windows exactly as specified above. Require no target effective date on or before the feature-availability date.
- Report all skipped origins and reasons; do not fill missing observations or infer an unobserved business day.
- Persist a metadata-only manifest with execution status distinct from scientific source acceptance.

## Cycle 2 — independent semantics and alignment review

- Reconcile API fields and date semantics against the official NY Fed pages and API documentation.
- Verify that the 08:00/09:00 publication ordering and 14:30 same-day revision window are handled conservatively.
- Check whether the SOFR volume field is actually available throughout the candidate history, whether revision flags are meaningful for volume, and whether quarterly summary-statistic updates can alter historical values.
- Recalculate paired target coverage and non-overlapping forecast-origin counts independently from the persisted raw artifact.
- Record any source-vintage ceiling explicitly. A successful current snapshot may be at most PROVISIONAL_ACCEPTED; it cannot be called immutable first-release data without an authoritative archive.
- Do not begin model implementation or empirical backtesting in this source-only task.


## Cycle 2 completed — 2026-12-02T14:48:38Z

Exact-SHA source run [#46906956934](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46906956934) completed successfully with `source_acceptance=PROVISIONAL_ACCEPTED`. All 10 final technical gates passed. The [cycle-2 metadata manifest](../reports/generated/nyfed-sofr-volume-basis-source-preflight/46906956934/preflight.json) and 30-day [raw-response artifact](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46906956934/artifacts/15619077187) are preserved.

Cycle-2 independent checks:
- SOFR: 2,164 unique observations; EFFR: 2,176 unique observations; paired basis: 2,164 dates / 2,176-date union = 99.4485%.
- SOFR volume: 2,164/2,164 positive, finite values (100%); $702bn–$3,508bn.
- Exactly 12 EFFR-only dates and zero SOFR-only dates: 2018-12-05; 2019-04-19; 2020-04-10; 2020-07-03; 2021-04-02; 2021-12-24; 2022-04-15; 2023-04-07; 2024-03-29; 2025-04-18; 2026-04-03; 2026-07-03.
- The 2018-12-05 mismatch is explicitly documented by the NY Fed as no SOFR publication but normal EFFR publication. The 2026-04-03 and 2026-07-03 mismatches have separate NY Fed notices. The other mismatches coincide with repo-market holiday closures under the NY Fed's separate SIFMA/SOFR and Federal Reserve/EFFR calendars.
- SOFR has 70 and EFFR 59 gaps longer than three calendar days. Independent review found every such gap is exactly four calendar days, spanning a Thursday-to-Monday or Friday-to-Tuesday long weekend; maximum gap is four days. No unexplained longer gap exists.
- The exact SOFR and EFFR raw-response SHA-256 values were identical across cycle 1 and cycle 2, despite separate exact-SHA workflow runs. The cycle-2 response hashes are `94ea759ae1a1f99f16433cbe7cf07ecd06d21a6f9ce51f38660387d2f2407b72` (SOFR) and `b46eaacaeb7d858a8932e8f27ccffcc07f40dcb22916f0b327326cb9a6c6bec2` (EFFR).
- The updated implementation independently reconstructs 2,026 candidate origins and 406 non-overlapping forecast origins. First origin 2018-10-02; last origin 2026-11-16; first target 2018-10-05; last target 2026-11-27.
- All ten gates passed, including no SOFR-only dates, no unexplained gap over four calendar days, paired coverage, 100% volume coverage, 406 non-overlapping windows and strict future-only target alignment.

The current snapshot still has no non-empty revision-indicator flags; this is not evidence that historical first-release values are preserved. The NY Fed explicitly states that SOFR summary statistics are updated shortly after quarter-end and may differ from originally published values. EFFR summary statistics can also be updated on a lagged basis. The historical API is therefore a current-vintage snapshot, not a first-publication archive. This source route is accepted **PROVISIONALLY only**. Any empirical result must disclose possible retrospective feature revision and cannot support a real-time or deployability claim without first-release history or prospective capture.

**Source-only task conclusion:** PROVISIONAL_ACCEPTED, 2/2 cycles complete, closed early. No model or backtest was run under this task. A separate hypothesis preregistration with its own difficulty-adjusted implementation and conclusion deadlines is required before any model work.

## Hard technical acceptance gates

All must pass for `source_acceptance=PROVISIONAL_ACCEPTED`:

1. Both official APIs return HTTP 200 and valid, schema-matched JSON for the full requested interval.
2. SOFR and EFFR have at least 1,500 valid unique effective dates each; the paired basis panel has at least 1,400 valid dates and at least 99% coverage over the common date union.
3. At least 99% of paired SOFR observations have a finite, positive `volumeInBillions`; missing volume dates are reported and excluded, never imputed.
4. No duplicate effective-date keys, invalid/non-finite rates, negative volume, inverted dates or unexplained multi-day gaps in the paired panel.
5. At least 300 complete non-overlapping five-change target windows survive the 26-same-weekday feature warm-up, conservative availability lag and strict future-only target rule.
6. Every target uses six consecutive paired effective dates and exactly five basis changes; all target dates are strictly later than feature availability.
7. Deterministic tests cover schema, duplicates, missing/invalid values, weekday-matched historical feature construction, publication lag, same-day revision buffer, target non-overlap and look-ahead rejection.
8. The report distinguishes current-snapshot reproducibility from immutable historical first-release provenance.

If technical coverage passes but complete historical first-publication/revision vintages are unavailable, the maximum source tier is PROVISIONAL_ACCEPTED and the limitation must travel with every later result. If any hard technical gate fails, source acceptance is NOT_ACCEPTED and the candidate remains unadmitted.

## Expiry and stop rules

- Maximum two substantive cycles; the earlier of cycle cap or deadline governs.
- Do not repeat an unchanged non-transient endpoint failure.
- Do not update expected hashes merely because the live response changed; preserve both snapshots and diagnose.
- At expiry, close unresolved source work as INCONCLUSIVE/INFEASIBLE, not a model-performance NO-GO.
- A materially changed feature, target, source, lag or data architecture requires a new candidate ID and a new timeboxed task.
- Even if this source task passes, no model or backtest is authorized until a separate post-cutover preregistration freezes the model, splits, purges, minimum sample, acceptance criteria, bootstrap, related-hypothesis disclosure, implementation deadline and final conclusion deadline.
