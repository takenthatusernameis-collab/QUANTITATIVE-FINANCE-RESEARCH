# Session report — post-dispersion candidate discovery

**Date:** 2026-12-10  
**Disposition:** NO NEW HYPOTHESIS QUALIFIED  
**Scope:** bounded literature and offline-feasibility discovery only

## Reconciliation

The current `main` README and issue #74 identify the authoritative assignment: compare at most three materially distinct mechanisms using only already-pinned offline data. The independent dispersion audit is complete. Its disposition remains **INCONCLUSIVE — NOT ADVANCED**.

The corrected independent audit found:
- Baseline RV1/RV7/RV28 model OOS R²: 0.598182.
- Baseline plus cross-sectional dispersion OOS R²: 0.598677.
- Incremental OOS R²: 0.000495.
- Mean validation QLIKE worsened from 0.397969 to 0.399661.
- Paired QLIKE improvement: -0.001692; 95% seven-day block-bootstrap interval [-0.006476, +0.003125].

The corrected result does not justify reopening the hypothesis. Indices 584–730 were not accessed in this discovery.

## Candidate comparison

At most three candidate mechanisms were assessed:

| Candidate | Economic question | Feasibility / overlap | Decision |
|---|---|---|---|
| Downside-market beta asymmetry | Does lagged sensitivity on negative cohort-market days explain subsequent cross-sectional returns or downside risk? | Daily close returns can form a proxy, but the mechanism is already directly studied in crypto downside-risk pricing; a return-premium claim is especially vulnerable to survivor bias and historical membership uncertainty. | Do not advance |
| Idiosyncratic/residual risk premium | Does asset-specific residual variance predict subsequent returns after a common cohort factor is removed? | Daily prices support a simple factor residual, but crypto idiosyncratic-volatility pricing has been studied; common-factor choice and survivor-conditioned sample make incremental novelty weak. | Do not advance |
| Cross-asset residual-dependence state | Does changing dependence among ex-ante residuals forecast market downside risk? | Closely overlaps the 2026 residual-structural-state downside-risk forecasting paper; the published design uses intraday observations and a fixed 24-asset Binance sample. The pinned MEXC daily OHLC panel cannot reproduce that information set or establish comparable novelty. | Do not advance |

### Literature checked

- Zhang et al. (2021), *Downside risk and the cross-section of cryptocurrency returns*, Journal of Banking & Finance. [Bibliographic record and abstract](https://ideas.repec.org/a/eee/jbfina/v133y2021ics0378426621002053.html).
- Dobrynskaya (2024), *Is downside risk priced in cryptocurrency market?* [Bibliographic record and abstract](https://ideas.repec.org/a/eee/finana/v91y2024ics1057521923004635.html).
- Zhang & Li (2020), *Is idiosyncratic volatility priced in cryptocurrency markets?* [Bibliographic record and abstract](https://ideas.repec.org/a/eee/riibaf/v54y2020ics0275531920301926.html).
- *Residual Structural State and Short-Horizon Downside-Risk Forecasting in Cryptocurrency Markets* (2026), [publisher article](https://doi.org/10.3390/math14091509). The article describes an intraday Binance design and explicitly evaluates residual structural information beyond HAR-style baselines.

## Decision

**No candidate qualifies for admission.** This is not a negative empirical result: no candidate outcomes were calculated, no model was fitted, and no new hypothesis was preregistered.

The limiting issue is not lack of possible mechanisms. It is the weak combination of incremental novelty and data adequacy in the currently pinned daily survivor cohort. The cohort has 256 current-catalogue survivors, source acceptance is NOT_ESTABLISHED, and historical-universe acceptance is NOT_ESTABLISHED. The discovery used only the already-known panel and did not access indices 584–730 or compute candidate outcomes.

## Successor task

Prepare an offline-only audit of existing MEXC lifecycle and coverage evidence. The immediate objective is to determine whether already-pinned announcement/event records and acquisition manifests can resolve any of the known opening-time, leading-history, delisting and coverage gaps without new market-data requests. This is a data-acceptance task, not a strategy or hypothesis test.

## Boundaries observed

No outcome calculations, model fitting, final-segment access, MEXC/other-venue requests, new workflows, future capture, paper/mock trading, live orders, capital deployment, credentials or external automation changes occurred. No source or historical-universe acceptance claim is made.
