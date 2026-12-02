# Fresh Hypothesis and Data-Source Discovery

**Task type:** Research-factory discovery (not an admitted hypothesis)  
**Status:** ACTIVE  
**Difficulty:** LOW  
**Start:** 2026-12-02T20:10:40Z  
**Maximum substantive cycles:** 2  
**Implementation deadline:** 2026-12-04T20:10:40Z  
**Final conclusion deadline:** 2026-12-04T20:10:40Z

## Objective

Prevent the research factory from stalling when all current candidate tasks have closed, without inventing a hypothesis or forcing a model to fit whatever data happens to be easiest. Discover a small, evidence-backed shortlist of materially different quantitative-finance research directions using the actual public data access, runner environment, storage, compute and licence constraints available to this repository.

The daily empirical backtest minimum for 2026-12-02 was already satisfied by the CFTC TFF top-four breadth / VIX experiment [run #46780148747](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46780148747). Do not rerun it or count source preflights as empirical backtests. For the next day, pursue a real-data backtest only if a distinct candidate clears source acceptance, target acceptance, novelty and preregistration gates.

## Cycle 1 — discovery and comparative screening

Produce at least three materially different candidate mechanisms, unless the available evidence only supports fewer. For each, record:

- the economic mechanism and a falsifiable outcome;
- a candidate feature and target with a genuinely matched universe and timing;
- the simple baseline the feature must beat;
- official source endpoints, downloadable history and update cadence;
- first-publication availability, revision/correction history and vintage controls;
- sample size, daily/weekly coverage, missing-data and survivorship risks;
- access restrictions, API quotas, storage/redistribution terms and runner compatibility;
- prior related hypotheses in this repository and an initial literature/novelty screen;
- the smallest decisive source test and likely failure modes.

Start by inspecting the available environment and data sources, not by selecting a familiar model. Distinguish a source being downloadable now from it having been available at the time the feature would have been used. Do not reopen closed routes merely by changing URL spelling or adding retries.

## Cycle 2 — choose one bounded validation or close

Select at most one candidate for a bounded source preflight only when its mechanism is materially distinct, official history is reproducible, point-in-time timing can plausibly be established, the feature and target universes match, and data-use terms permit the intended research workflow.

The source preflight must use an exact-SHA runner, deterministic tests, a metadata-only evidence manifest and explicit PASS/FAIL/INCONCLUSIVE gates. If no candidate meets the minimum standard, close this discovery task with a ranked shortlist and the precise missing evidence. Do not create a speculative queue item merely to appear active.

## Hard rules

- No model/backtest until both feature and target sources are accepted and the hypothesis has a preregistration.
- Do not use the test set for candidate selection, tuning or repeated retries.
- No cosmetic parameter sweeps, relabelled repeats or multiple hypotheses on the same frozen outcome without multiplicity control.
- Preserve closed findings and negative results; do not lower acceptance thresholds after observing source results.
- Prefer public/free and GitHub-native routes, but never confuse zero cost with point-in-time integrity or redistribution rights.
- Keep this task within two substantive cycles; if no candidate is defensible, close INCONCLUSIVE and state why.
