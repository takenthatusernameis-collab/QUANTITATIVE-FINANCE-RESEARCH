# Session report — ECB BLS REST request diagnosis and vintage-history lead

**Recorded (UTC):** 2026-12-04T01:55:00Z  
**Repository:** `main`  
**Scope:** Read-only official API/documentation investigation plus durable task handoff  
**Current task:** [Fresh hypothesis discovery — ECB BLS source screen](../../../../tasks/FRESH-HYPOTHESIS-DISCOVERY-2026-12-02.md)  
**Candidate status:** IDEA — NOT ADMITTED

## Current state reconciled

The active queue still contains one task: ECB BLS country-level credit-standard dispersion versus subsequent sovereign-spread realized variance. Its two permitted exact-SHA target runs are exhausted:

- [#47182460825](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/47182460825)
- [#47183208097](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/47183208097)

Both passed their provenance/admission checks but returned HTTP 400 at the ECB request. The second used the corrected empty-dimension wildcard, but still returned 400. The prior task record says the HTTP response body was discarded, so the exact server validation message is unavailable. The task explicitly prohibits a third target run; this session did not dispatch one.

## New official API-contract diagnosis

The ECB Data Portal documents the REST data endpoint as:

`/data/{flowRef}/{key}`

The flow reference and series key are separate path components. The key is the ordered sequence of dimension values. The ECB's own exchange-rate example uses `D.USD.EUR.SP00.A` as the key; it does not repeat the dataflow identifier in the key.

The failed BLS request key was recorded as:

`BLS.Q..ALL.O.E.Z.B3.ST.S.FNET`

Since the dataflow is supplied separately in `flowRef`, the leading `BLS.` appears to duplicate the flow identifier and add an extra dimension. This is a strong, actionable explanation for the HTTP 400, but it remains an **unverified diagnosis** until a separately authorized task tests the corrected request against the pinned BLS DSD.

Official references:
- [ECB API data syntax, key construction, wildcarding and includeHistory](https://data.ecb.europa.eu/help/api/data)
- [ECB metadata examples for dataflow and DSD retrieval](https://data.ecb.europa.eu/help/api/metadata-examples)
- [ECB SDMX API overview](https://data.ecb.europa.eu/help/api/overview)

## New vintage-feasibility lead

The ECB API documentation explicitly describes `includeHistory=true` as returning the current and previous versions of matching observations, including versions associated with releases, revisions and deletions. This is materially more promising than relying only on the current-vintage Data Portal response or Eurostat's latest-version-only database.

It is not yet evidence that the required BLS series have complete historical versions, that each version has sufficient release timestamps, or that those versions exactly reconstruct the first information available to market participants. A future preflight must compare the version history with dated BLS release pages/PDFs and explicitly report missing or ambiguous vintage intervals.

## Safest next task design

Do not reopen or extend the current two-cycle task. A separate, separately timeboxed source-engineering task should begin with:

1. Retrieve the official `ECB/BLS` dataflow metadata and referenced DSD; pin the response hash and version.
2. Extract dimension order, dimension count, codelists and constraints from the DSD rather than hard-coding an assumed series-key layout.
3. Build the REST key from dimension values only; keep `flowRef` separate. Add deterministic tests that reject a duplicated dataset prefix and validate the expected dimension count.
4. Preserve full HTTP status, response body, request URL (with secrets/redactions if any), and content type on every failure.
5. Perform one tightly bounded metadata/data query only after steps 1–4 pass; test `includeHistory=true` on a small known national series.
6. Reconcile returned history against the official dated release archive, and separately assess the Eurostat daily sovereign-yield target's current-vintage limitation.
7. Do not admit, model or backtest until feature comparability, point-in-time vintage coverage, target timing and country-panel stability are accepted.

## Changes and boundaries

- Updated the existing discovery task with this diagnosis and the separate follow-up requirements.
- No new task was admitted; the existing task's two-run cap and deadline remain unchanged.
- No PR #15 comment, manual dispatch, third runner execution, permission/allowlist change, PR merge, credential, model, backtest or holdout access.
- The ChatGPT scheduled automation was not changed.
- No daily backtest is claimed from this documentation work.

**Conclusion:** the two HTTP 400 responses should not be interpreted as ECB source unavailability. The API contract reveals a likely malformed key, and the documented historical-version facility creates a worthwhile new feasibility route. Both remain leads requiring a fresh authorized task and empirical verification.
