# SPF source-route closure and candidate-pipeline handoff

**Recorded:** 2026-12-06T05:40:00Z  
**Candidate:** `CAND-2026-12-05-SPF-DISPERSION-TREASURY-CURVE-VOL`  
**Disposition:** INCONCLUSIVE / INFEASIBLE — official workbook retrieval not established  
**Admission:** never admitted; no preregistration, model or backtest

## Cycle 2 result

Cycle 1 had already established that the combined D1/D2/D3 workbooks could not be retrieved in the local runtime before HTTP. Cycle 2 tested a materially different official representation: the Philadelphia Fed's variable-specific TBOND page links to an individual-variable cross-sectional dispersion workbook. The official page was readable, but following its workbook link returned an internal access error in the web retrieval service. No HTTP status, workbook bytes, checksum, sheets, rows, missingness, errata reconciliation or terms could be verified.

The official documentation confirms that the per-variable workbook representation exists and contains D1/D2/D3 worksheets where available. That documentation does not substitute for inspecting the actual workbook. Sources: [TBOND data page](https://www.philadelphiafed.org/surveys-and-data/tbond), [SPF dispersion documentation](https://www.philadelphiafed.org/surveys-and-data/real-time-data-research/dispersion-forecasts).

The main-branch authenticated dispatch allowlist has no SPF-specific command. No owner-authorized fixed-target runner exists. PR #15 and its listener were not changed; no runner was self-authorized. No alternative public mirror or vintage archive was established during this bounded cycle.

## Decision

Close the exact candidate route early rather than leave an active assignment with no authorized next action. This is an execution/access feasibility conclusion, not a performance rejection and not proof that the Philadelphia Fed source itself is invalid.

**Re-entry condition:** a materially different, already-authorized official acquisition route or independently published point-in-time representation, under a new task identity and timebox. Do not retry the combined or per-variable XLSX links unchanged, do not infer source acceptance from the PDF documentation, and do not weaken vintage/timing criteria.

## Pipeline continuation

Promote the existing BIS LBS currency-claim dispersion → FX realized-volatility reserve to the next bounded source/target preflight. It has a distinct international bank-balance-sheet mechanism. Initial literature screening found BIS research on currency choice and international bank exposures, but no directly identical forward FX realized-volatility forecast. That is a preliminary novelty screen, not proof of novelty.

The new task is limited to official BIS LBS metadata/history/revision timing and a separate daily FX target's coverage, corrections and publication availability. No model or backtest is authorized. Preserve the Z.1 Treasury-flow and CFTC CDS-turnover concepts as untested reserves.
