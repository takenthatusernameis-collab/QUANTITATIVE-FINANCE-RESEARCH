# Closed Candidate — FINRA Off-Exchange Short-Volume Dispersion / Industry RV

**ID:** `QFR-2026-12-02-FINRA-OFFEX-SHORT-VOLUME-DISPERSION-INDUSTRY-RV-01`  
**Closed:** 2026-12-02T20:10:40Z  
**Disposition:** INCONCLUSIVE — SOURCE NOT ACCEPTED  
**Hypothesis:** IDEA — NOT ADMITTED  
**Substantive source cycles:** 2/2  
**Model/backtest:** NOT RUN

## Evidence

- Cycle 1 [#46957848310](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46957848310): 4/7 dates returned HTTP 200; 2009/2013/2018 returned HTTP 403 with empty bodies.
- Cycle 2 [#46959068325](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46959068325): all seven 2019–2026 point samples returned HTTP 200.
- The initial cycle-2 parser treated the documented final record-count trailer as an invalid row. The parser was corrected and the unit tests expanded.
- Admission guard [#46960159107](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46960159107): 499 tests passed, 10 expected skips, zero failures.
- Corrective verification [#46960288042](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/46960288042): 7/7 files available, schemas valid, trailer counts reconciled, zero invalid rows/duplicates/volume-hierarchy violations/unknown market codes.
- Final metadata-only evidence: [preflight manifest](../reports/generated/finra-short-volume-source-preflight/46960288042/preflight.json).

## Unresolved gates

Point-sampled reachability is not full daily coverage. The older 403 responses have an unresolved cause. Last-Modified/ETag do not reveal first-publication timing, prior versions or corrections. FINRA Query API terms are not confirmed to govern direct CDN downloads. No full literature novelty screen or matched-universe review has been completed.

Close as INCONCLUSIVE, not as evidence of poor predictive performance. Do not reuse this exact route/ID or proceed to a model/backtest. Reopen only through materially new source evidence and a new timebox.
