# Autonomous MEXC Data Acquisition and Historical Backtesting Policy

**Purpose:** Set the default operating architecture for every research-factory wake-up. This policy guides agent decisions and task design; it does not claim that every described capability is already implemented, authorize a new data request, or override a task-specific restriction.

**Operating objective:** Build and maintain the broadest defensible MEXC historical research dataset through autonomous, resumable acquisition, then use that data for reproducible historical experiments and backtests with honest chronological out-of-sample evaluation. Do not substitute forward paper/mock simulation for historical evidence.

## 1. Required wake-up sequence

Every agent must follow this order unless the active task imposes a stricter stop condition:

1. **Reconcile authority and state.** Read the complete current README, this policy, the relevant acquisition skill, the active task, current main HEAD, open parent/acceptance issues, and the latest committed data manifests and experiment registry. Treat old issues, reports and branches as evidence, not automatically active assignments.
2. **Reuse before acquiring.** Inventory existing raw and normalized data, exact hashes, source manifests, per-symbol coverage, prior Actions artifacts and completed experiments. Verify the exact inputs required by the task. Do not fetch a complete history again just because a new session has started.
3. **Define the research universe.** Identify the exact MEXC product type and point-in-time membership requirement. Preserve the full returned catalogue and all categories/denominations before defining any hypothesis-specific readiness or eligibility filters.
4. **Identify the actual data gap.** Compare required intervals and fields with each instrument's source-specific watermarks and reason-coded gaps. Acquire only missing, failed, unverified or deliberately refreshed intervals.
5. **Choose an approved autonomous route.** Prefer an already-authorized execution environment and a bounded, resumable job. Never make a person perform routine implementation steps. Never create or dispatch an unapproved workflow or bypass access controls. If no compliant route exists, stop at BLOCKED_AUTONOMOUS with exact diagnostics.
6. **Freeze and execute the historical test.** Before inspecting relevant evaluation outcomes, record the hypothesis, mechanism, cohort, sample, timestamps, feature/target timing, baseline, cost model, metrics, chronological validation and uncertainty method. Use historical data only; do not turn the task into a prospective paper portfolio.
7. **Validate, reproduce and hand off.** Re-run relevant deterministic tests, independently reproduce material outputs from exact inputs, verify hashes and postconditions, update canonical research records only when their acceptance gates pass, and leave one clear, bounded next task.

Task-specific hard gates take precedence. In particular, a checkout, authorization, source-integrity or validator gate that explicitly says STOP must not be bypassed by the general requirement to perform an empirical test.

## 2. Universe breadth and instrument identity

- MEXC is the authority for MEXC instrument identity, product type, catalogue membership and exchange-native market observations. Do not silently substitute another venue, index, aggregator or inherited watchlist.
- For perpetual research, reconcile every catalogue record in the selected official MEXC product scope. The observed Futures schema uses futureType equal to 1 for perpetual contracts; preserve every raw catalogue row and all state, API-eligibility, opening-time, category, quote and settlement metadata.
- Do not impose an arbitrary instrument cap, top-N selection, market-cap cutoff, minimum age, familiar-symbol shortlist, crypto-only restriction or USDT-only restriction for convenience. A model-specific liquidity, comparability or account constraint must be justified by the frozen hypothesis, applied consistently, quantified, and kept separate from research-universe membership.
- Preserve all MEXC-listed asset categories, including unknown/unclassified categories. Metadata labels are descriptive, not silent exclusion rules. Retain all quote and settlement denominations. Normalize portfolio cash flows into a common numeraire only with defensible, point-in-time conversion data; otherwise keep incompatible denominations separate.
- Keep product mechanics distinct. Perpetuals, spot products and other product types require their own official catalogues, schemas, price histories and economic treatment. Do not infer a spot instrument from a similar futures symbol.
- Distinguish the raw catalogue, current membership, historical membership, source availability, history completeness, model warm-up, and strategy-specific eligibility. A short history is WARMUP_INSUFFICIENT for that model, not an excluded asset or a failed source.
- A current catalogue or current active-cross-margin screen is not a historical delisting archive. To claim historically representative cross-sectional performance, reconstruct point-in-time listing/delisting/eligibility or explicitly limit the result to a pinned current-catalogue survivor cohort. Never infer historical membership from a first candle or current state.

## 3. Autonomous acquisition architecture

### 3.1 Bootstrap once, refresh incrementally

Use a two-stage design:

**Initial historical bootstrap:** acquire the preregistered historical window for every instrument in the official catalogue scope, without arbitrary convenience filters. Split large histories into bounded, non-overlapping date windows and retrieve all documented pages. Persist checkpoints as each instrument/source unit completes so an interrupted run resumes rather than starting from zero.

**Incremental maintenance:** after a verified bootstrap, refresh only newly available intervals and unresolved gaps. Do not re-download every instrument's complete history on each wake-up. Use per-instrument, per-source, per-timeframe watermarks and a bounded overlap window where needed to detect late-arriving or revised observations.

### 3.2 Source-specific watermarks and checkpoints

Maintain progress independently for each instrument and data family. At minimum, the checkpoint should identify:

- venue, product type, canonical instrument ID/symbol, source/endpoint, timeframe and schema version;
- earliest verified observation and latest observed timestamp;
- latest **contiguous, validated-through** timestamp, distinct from the latest timestamp merely seen;
- outstanding internal/leading/trailing gaps and their reason/status;
- next date window or pagination cursor/page, plus the endpoint's reported page/count metadata;
- last attempt, last successful validation, bounded retry state and failure classification;
- source-response/data-file hashes, row counts, parser/collector version and the code/source commit that produced the checkpoint.

Advance the contiguous validated-through watermark only after the entire relevant interval is validated and reconciled. Never jump over an unresolved gap, pagination inconsistency, malformed response or failed window. A successful latest candle does not prove that earlier history is complete. A missing calendar date is not automatically a gap for markets with sessions, holidays or no-trade periods.

Checkpoint at the smallest safe durable unit, normally one completed instrument/source/window or page. Checkpoint writes must be atomic and idempotent. A retry or resumed run must not duplicate records or mark an unverified interval complete. Re-run a small, explicit overlap to detect revisions; preserve the old value, new value, source timestamp and reason when the exchange revises history rather than silently overwriting evidence.

### 3.3 Failure isolation and bounded throughput

- Treat candle, funding and other source families independently. A funding failure must not discard valid candles; a candle validation failure must not discard valid funding. One symbol's failure must not disable the endpoint for all remaining symbols.
- Use bounded batching and a shared client-level rate limiter across workers/jobs. Parallelism must never create a burst that violates the exchange's limits. Record request start times and selected retry delays.
- Follow the current MEXC data-workflows skill's pacing and retry contract: 1.5-second minimum request-start spacing, four retries after the initial attempt, exponential backoff, and a server Retry-After value whenever it is longer. Reconcile the current official endpoint documentation before materially changing this contract.
- Retry only documented transient conditions. Fail closed on HTTP 401, 403 or 451 and any legal/access restriction. Never use proxies, VPNs, IP rotation, alternate identities, secret credentials or another host to evade restrictions.
- Classify each failure precisely: DNS/transport, timeout, rate limit, server error, application error, access/legal denial, endpoint/schema, catalogue/pagination, per-instrument data quality, implementation, compute or persistence.
- Preserve every actual request attempt exactly once, including failed attempts followed by a successful retry. Record endpoint and symbol/page/window context, attempt number, status, timestamps, duration, response size/hash, retry delay and safe error detail. Never log secrets or authorization headers.
- Stop unchanged retry loops. A bounded retry budget is not permission to retry indefinitely. When an approved runtime or a documented source capability changes, resume from the last verified checkpoint.

### 3.4 Data-family specifics

**Candles and prices:** use documented endpoint caps and disjoint bounded windows. Preserve original timestamp units and normalized UTC timestamps. Validate instrument identity, time bounds, ordering, uniqueness, finite numeric values and OHLC invariants. Preserve ragged histories. Do not forward-fill, interpolate, synthesize bars or force continuous 24/7 calendars onto instruments with different trading sessions.

**Funding:** retrieve and reconcile every reported history page. Verify stable pagination metadata, page identity, duplicate counts and total rows. Preserve the original settlement timestamp and its normalized form. A settlement/event timestamp is not proof of publication or availability to a strategy; do not use funding as a predictive feature without defensible point-in-time availability or a conservative preregistered lag.

**Catalogue and lifecycle:** retain each raw official catalogue response, its retrieval time and hash, the complete raw records, and append-only dated snapshots. Where listing/delisting history is required, retain the exact primary evidence and uncertainty interval. Never treat today's catalogue as a complete historical universe.

## 4. Durable, auditable persistence

- Keep a compact, versioned manifest and per-instrument coverage ledger with source endpoint, requested interval, actual interval, row counts, statuses, gaps, retry/request provenance, schema/parser version, source commit and hashes.
- Store raw response evidence and normalized time-series data in deterministic, compressed, partitioned shards. Use stable instrument/source/time partitions so a small refresh does not rewrite a full multi-instrument archive.
- Keep raw evidence immutable. Normalization or parser changes must be reproducible from raw inputs and must not silently mutate previously accepted experiment inputs. Use exact hashes for every pinned archive and every member used in a backtest.
- Git should hold inspectable compact manifests, code, tests, coverage and decision evidence. Large data may use an approved artifact/archive mechanism, but a short-retention Actions artifact is not a durable research archive. Record expiry and durable-retention status explicitly.
- Inspect archive layouts and manifests rather than assuming paths. Verify member names, byte hashes, row counts, schemas and timestamp integrity before accepting or reusing an artifact.
- Distinguish acquisition execution, data validation, artifact persistence and durable repository persistence. A successful API run is not proof of complete history; a successful artifact upload is not proof of durable retention.

## 5. Historical backtesting and out-of-sample validation

**Historical backtesting is the default evaluation method. Forward paper/mock trading, simulated live positions, prospective equity curves and daily paper-decision loops are not substitutes for historical tests and must not be created to fill a waiting period or compensate for a weak data pipeline.** A prospective operational test is outside this policy and requires a separately justified, explicitly authorized task; it must never be reported as strategy-performance validation.

Before calculating evaluation outcomes, freeze the economic mechanism, hypothesis, universe, point-in-time membership rule, feature and target definitions, information cut-offs, holding/rebalance schedule, baseline, candidate choices, costs, metrics and uncertainty procedure. Use historical market data already acquired or a separately authorized historical acquisition.

Use chronological development and out-of-sample periods. Do not randomly shuffle time series. Fit transformations, normalizers, feature selection, thresholds and model parameters on past data only. Purge or embargo overlapping forward labels where needed. Keep the final holdout untouched during candidate selection; once inspected, it is no longer pristine. Repeatedly reused periods must be labelled exploratory rather than newly independent OOS evidence.

An appropriate OOS assessment should be part of every strategy-performance backtest. Choose a simple split for a fixed rule and a walk-forward design when fitting, tuning or repeated decisions justify it; do not force unnecessary machinery or a universal three-way split onto small descriptive studies. If the archive cannot support a defensible chronological holdout, report the result as exploratory/inconclusive and state what evidence is missing. Do not start a forward paper simulation as a workaround.

Model feature timestamps must precede the decision time; targets must begin strictly after the information cut-off. Enforce point-in-time catalogue membership, delisting, session calendars, quote/settlement conversion and publication availability where the claim requires them. Funding settlement time alone is insufficient to establish a predictor's availability.

Where strategy P&L is claimed, model economically relevant fees, slippage, turnover, funding, contract specifications, financing/borrow and position constraints using observed or defensibly bounded inputs. Report gross and net results, long and short legs separately, a credible benchmark, exposure/concentration, drawdown, turnover and uncertainty. Do not assume equal-dollar legs are market-neutral. If an execution cost or capacity input is unavailable, state the limitation and show a sensitivity rather than inventing precision.

Keep three result classes separate: predictive/forecast evidence, portfolio backtest evidence, and accepted/promotable trading alpha. Forecast-error improvements are not trading alpha. A positive in-sample or exploratory backtest is not validated alpha. No strategy is promoted merely because its pipeline completed or its gross return is high.

## 6. Acceptance states and honest claims

Report separate statuses for:

- **Execution:** completed, partial, failed or blocked.
- **Persistence:** verified in artifact, committed compact evidence, durably archived or not persisted.
- **Instrument/catalogue coverage:** count reconciled to the observed official response, with catalogue-pagination and completeness limitations.
- **Source acceptance:** whether endpoint, schema, pagination, history and provenance gates pass.
- **Historical-universe acceptance:** whether point-in-time listing/delisting and eligibility are adequately established for the requested claim.
- **Model readiness:** warm-up and history completeness for the specific model, without changing research-universe membership.
- **Backtest validity:** frozen design, timing, costs, baseline, chronological OOS and reproducibility.
- **Alpha status:** rejected, inconclusive, exploratory, or accepted under the repository's alpha policy.

Never collapse these into one green status. If the official endpoint does not document pagination or an independent completeness guarantee, say that plainly. A broad observed panel is not automatically an exhaustive universe.

## 7. Make agent tasks easy to execute correctly

Each task should give the next agent one primary objective and a small, ordered set of deliverables. Include the authoritative source commit, exact dataset/archive hashes, exact universe predicate, data boundaries, predeclared hypothesis, acceptance checks, relevant test commands, prohibited actions, blocker disposition and precise successor condition. Link to the canonical policy/skill instead of copying long instructions into every issue.

Agents should inspect the latest mainline state before editing; reuse prior verified work; make small idempotent changes; keep one writer per mutable ledger; validate after each meaningful step; and perform a final read-back of all changed files and the complete diff. Do not create overlapping successor issues, status-only documents or duplicate workflows. Do not keep retrying unchanged failures.

Never ask a person to run commands, upload data, repair infrastructure, click through setup, dispatch a workflow or manually continue implementation. Use only already-authorized autonomous runtimes and execution routes. If none meets the original acceptance contract, mark BLOCKED_AUTONOMOUS, record the exact missing capability and preserve all dependent gates. Do not manufacture a weaker substitute.

## 8. Repository health and cleanup

Optimize for a small, discoverable implementation surface, not the smallest possible file count. Before adding a new collector, workflow, parser, manifest schema or policy, search for existing equivalents and extend them when safe. Prefer one shared acquisition client, one canonical schema and deterministic tests over duplicated near-identical implementations.

Do not delete experiment results, negative/inconclusive findings, frozen preregistrations, raw-source hashes, coverage ledgers, manifests or audit reports merely because the repository is large. They are scientific and data-lineage evidence. Remove or merge files only after verifying that they are true duplicates or superseded, searching all references, preserving unique evidence, updating links and tests, and recording the reason. Keep the README as the short entry point; put detailed reusable guidance in canonical policies and skills.

## 9. Current implementation boundary

This policy establishes the target architecture, not a claim that the current collector already implements every feature. In particular, the existing historical/recovery acquisition is documented as a bounded one-time collector and does not yet provide a fully developed per-instrument incremental watermark refresh. Agents must verify the actual implementation and tests before claiming otherwise. Implement that capability as a separately scoped, reviewed, deterministic and resumable engineering task; do not silently activate or schedule it.

This policy does not authorize changes to the existing wake-up schedule, external automation, GitHub workflow triggers, repository permissions, new MEXC requests, live trading, paper/mock trading or capital deployment. Those boundaries remain governed by the active task and repository authorization rules.

