# Successor task — practical offline evidence validation and bounded historical research

**Parent:** issue #139 (revised by explicit user authorization on 2026-12-16).  
**Difficulty:** HIGH. **Maximum four substantive cycles or five calendar days, whichever comes first.**  
**Mode:** pinned MEXC offline evidence only; autonomous execution.

## Purpose and standard

Use the practical, artifact-driven engineering standard that proved effective in the repository's live paper-simulation pipelines. Do not make a genuine local Git clone, one exact repository-wide validator, or complete issue-tree reconciliation a prerequisite for all useful work.

Agents may inspect current-main files through the authorized GitHub connector and execute code/tests through an already-authorized GitHub Actions runner or another available autonomous runtime. Clearly distinguish source inspection from actual code execution. A connector snapshot is valid for reviewing source content, but it is not proof that Python tests ran. Record the exact file/blob SHAs, commit or branch refs, runner logs and artifact hashes used.

The objective is to validate the pinned data path, complete a bounded historical research test, and leave reproducible evidence—not to satisfy a checkout ritual.

## Priority 1 — verify the available pinned evidence

Use only MEXC run **48133793141**, artifact **16212166674**, exact ZIP SHA-256:

`eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de`.

1. Inspect available committed manifests, run metadata, artifact metadata and archive contents using authorized API/connector or runner access.
2. Verify the archive hash whenever the archive bytes are available. Verify manifest/member hashes, schema, timestamps, row counts and coverage against the strongest available evidence.
3. Preserve the pinned **1,167 active cross-margin cohort**, all categories/denominations, ragged histories, two zero-candle symbols and six quarantined OHLCV rows. Do not access protected separate 256-panel indices 584–730.
4. Record any unavailable artifact/member explicitly. Do not claim byte-level verification when only metadata or a connector snapshot is available.
5. A missing local Git checkout or inability to run the repository-wide validator must not stop independent source inspection, data-quality work, bounded research design or work on independently available pinned files.

No fresh MEXC requests are needed or permitted for this assignment.

## Priority 2 — practical deterministic validation

Test the actual data-to-signal-to-portfolio path for the idiosyncratic-volatility reconstruction where its inputs and implementation are available. Prefer focused tests over an all-or-nothing repository-wide gate.

At minimum, test:
- stable instrument identity, timestamp ordering/uniqueness and OHLC invariants;
- missing/ragged histories and the two zero-candle symbols;
- exact handling and quarantine of the six malformed OHLCV rows;
- deterministic feature/signal/ranking/portfolio outputs from the same pinned inputs;
- no look-ahead in feature/target alignment;
- persistence/reload consistency and hash mismatch detection where applicable.

Run tests in an authorized Actions runner or another autonomous execution environment. A narrowly scoped offline test workflow may be added or adapted if necessary, provided it only checks out repository code, consumes the pinned offline evidence, performs no network data acquisition, does not touch protected panel indices, and has no trading or external side effects. A normal push-triggered run is preferred over any human-operated dispatch. Do not modify the separate ChatGPT wake-up schedule or external automation.

The exact `python research/validate_research_state.py` command is a useful additional diagnostic if it can be run, but it is **not a prerequisite** for focused tests or the historical experiment. Report its status if attempted; do not block unrelated work on it.

## Priority 3 — one bounded historical empirical test

Proceed once the relevant inputs for the selected test have been verified sufficiently for its stated scope. Do not wait for full issue-tree reconciliation or the repository-wide validator.

- Prioritize the requested daily extreme-perpetual winners/losers event study, using only the pinned archive and only the permitted cohort.
- State clearly that the 1,167 active cross-margin cohort is a pinned survivor cohort unless independent point-in-time listing/delisting evidence supports a broader historical-universe claim.
- Freeze the event definition, sample, timing, baseline, costs, metrics, and chronological validation design before evaluating the test outcomes.
- Estimate independent units, missingness, overlap/dependence, attainable uncertainty and relevant selection bias before interpreting results.
- Run one bounded test against a credible baseline. Avoid broad sweeps and cosmetic parameter variants.
- Independently reproduce the material result from the raw archive or from a separately implemented path over the same hash-verified inputs.
- Keep exploratory/inconclusive results out of predictive and alpha leaderboards. Do not present predictive association as tradable alpha without defensible costs, execution assumptions and out-of-sample evidence.

If a required input is unavailable, continue any independent work that does not depend on it and mark only the affected claim/test as BLOCKED or INCONCLUSIVE. Do not turn a narrow missing capability into a repository-wide stop.

## State and issue reconciliation

Review relevant files and issues #126–#133 as needed to avoid conflicting claims and duplicate work. Do not make full issue-tree reconciliation a prerequisite to the empirical test. Do not close #126 or #133 merely because this task was relaxed; close either only when its own currently stated acceptance criteria are independently satisfied. Update registries, boards, scorecards and README pointers only when the evidence supports the change and relevant checks pass.

## Source, safety and autonomy boundaries

- No new MEXC requests, future capture, live trading/capital, credential creation, proxy/VPN/IP rotation, host pinning, alternate identities or access-control workarounds.
- Do not use the protected separate 256-panel indices 584–730.
- Do not dispatch unrelated workflows or modify the separate scheduled wake-up automation.
- Avoid any implementation path requiring a person to run commands, export/upload artifacts, repair DNS, change permissions or manually continue. Use already-authorized autonomous routes; if none exists, record the narrow blocked deliverable and continue independent work.
- Never fabricate a test pass, data hash, source acceptance or independent reproduction. Preserve raw evidence, exact hashes, code refs, runner logs and output artifacts.
- Keep source acceptance and historical-universe acceptance marked NOT_ESTABLISHED unless their own evidence requirements are met. No validated/promotable trading alpha is presumed.

## Required handoff

Commit the smallest useful set of code, tests, reports and task-state updates. Read back changed files and capture the resulting commit/blob SHAs. Report:
1. exact inputs and evidence verified;
2. focused tests actually executed, with runner/run IDs and results;
3. empirical test design, baseline, costs, OOS result and independent reproduction status;
4. limitations and remaining gates;
5. one bounded next action only if further work is justified.

Do not create duplicate continuation issues.

## Final execution and closeout — 2026-12-16

The user-authorized practical offline acceptance standard has been completed. No genuine local clone was required; the exact validator was run in the authorized GitHub Actions checkout.

### Frozen empirical dispositions

- Idiosyncratic-volatility low/high long-short portfolio: **TEST_COMPLETED_REJECT**. No-funding net mean −0.933% per five-day block; 95% seven-rebalance block interval [−1.409%, −0.426%]. The portfolio test was not promoted to alpha.
- Daily extreme-perpetual winners/losers event study: **TEST_COMPLETED_INCONCLUSIVE_DESCRIPTIVE**. 2,162 daily events; winner-minus-loser open-to-open spread indistinguishable from zero at all 1/2/3/5/7/14/30 observed-interval horizons after 30-date moving-block inference and Holm correction. Later dates are not an untouched holdout.

### Durable event-study artifacts

Committed under research/experiments/20261216-daily-extreme-perpetual-event-study/:

- EVENT_LEDGER.csv: 3,965,619 bytes; SHA-256 600c3a42a838c0e6a3f62fa31cd2428bba28554668260d0d44f3d6b2c267aa8e.
- COVERAGE_LEDGER.csv: 523,831 bytes; SHA-256 a2a8d202402d20f7da5002e72e246bbbe4aa319f1170a0d83f16e6349a4ae83f.
- Primary builder: build_ledgers.py; independent checker: independent_check.py; checksums: LEDGER_CHECKSUMS.md; machine evidence: LEDGER_BUILD_SUMMARY.json, INDEPENDENT_CHECK.json, REPRODUCTION_SUMMARY.json.

The primary builder verified all 1,180 candle-member and 1,180 funding-member hashes, 620,033 candle rows and 1,812,557 funding rows; the 1,167 active cross-margin cohort and six quarantined OHLCV rows were preserved. The independent pure-Python raw-archive path independently rehashed 1,167 eligible members and reproduced all 2,162 event identities, signal returns, breadth and tie counts plus 12,918 selected h1/h5/h30 open-to-open outcomes.

### Chronological-purge correction

The retained ledger applies the preregistered 30-observed-interval endpoint purge to both selected extremes. This removes five additional later-window events whose winner or loser 30-interval endpoint crossed 2026-12-03. The later exploratory split is therefore 640/671 after/before purge (not 645/671); corrected spreads are h1 −1.59%, h5 +1.30%, h30 +0.30%. This correction is disclosed in RESULTS.md and RESULTS.json; it does not change the overall inconclusive disposition.

### Validation and state integration

- 13 focused deterministic tests passed.
- Primary pandas and independent standard-library/NumPy portfolio paths passed the row-level and committed-reference comparison.
- Exact python research/validate_research_state.py passed in GitHub Actions after checking the committed event and coverage ledger hashes and independent verification state.
- Actions run: [49894948309](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/49894948309).
- Generated-ledger commit: 08b0f68dd7232b4a123f63d9fffccfd12d36afdb.
- The registry, alpha/predictive boards, scorecard and README preserve the inconclusive/rejected dispositions. Source acceptance and historical-universe acceptance remain NOT_ESTABLISHED.

**Disposition: COMPLETED.** No new MEXC requests, protected-panel access, future capture, trading/capital, credential changes or wake-up schedule changes occurred. No validated/promotable trading alpha is established.
