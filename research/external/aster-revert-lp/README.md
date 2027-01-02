# Aster × concentrated-liquidity pool research

This is an isolated **external-venue research module**. It does not change the repository's canonical MEXC-only research universe, MEXC validators, existing workflows, or MEXC conclusions. It is read-only and has no wallet, signing, order-placement, or capital-deployment functionality.

## Phase 1: candidate discovery

The scanner retrieves:

- Aster's public Futures v3 `exchangeInfo` endpoint (`https://fapi.asterdex.com/fapi/v3/exchangeInfo`). It retains live `TRADING` perpetual contracts and excludes test symbols.
- DefiLlama's yield-pool catalogue, filtered to the configured concentrated-liquidity protocol project slugs.
- Exact token-address intersections from `token_mappings.json`.

**Token identity is address-based, never symbol-based.** Aster contract symbols do not establish token contract addresses. Populate mappings only after independently verifying chain, token address, decimals, chain ID, and provenance. The initial mapping file is intentionally empty, so the first run can inventory Aster contracts but will return zero matched pools until verified mappings are added.

`source_config.json` contains a candidate protocol allowlist. It is not proof that each project currently publishes CLP data or that every supported pool is represented. Audit slugs against live source metadata and retain unknowns as unresolved.

## Data outputs

- `output/aster_live_contracts.csv`: filtered Aster contract catalogue.
- `output/pool_candidates.csv`: exact-address candidate intersections ranked by reported base APY, then TVL.
- `output/source_manifest.json`: retrieval timestamps, payload SHA-256 hashes, counts, access mode, and explicit coverage limitations.

The scanner deliberately labels DefiLlama `apyBase` as **reported base APY**, not realized fee APR. No fee APR is considered independently verified and no net-yield estimate is emitted in Phase 1. DefiLlama's API documentation marks its free `/pools` route deprecated; configure `DEFILLAMA_API_KEY` in GitHub Actions secrets to use the Pro route. Do not place API keys in files or commit history.

## Reproducible local run

```bash
cd research/external/aster-revert-lp
python aster_revert_scan.py --output output
python -m unittest -v test_aster_revert_scan.py
```

Python 3.11+; standard library only.

## Acceptance gates before calling the catalogue exhaustive

1. Reconcile all live Aster contracts, pagination/contract-type semantics, and snapshot hashes.
2. Verify each token mapping against authoritative token contracts and chain explorers; record address, decimals, chain ID, source URL and verification timestamp.
3. Enumerate pools from each supported protocol's factory/deployment contracts or maintained subgraph, with cursor pagination and deployment/chain coverage ledgers. DefiLlama yields is a candidate index, not an exhaustive pool registry.
4. Fetch historical pool-level volume, fees, and active liquidity; calculate realized fee APR over fixed 1d/7d/30d/90d windows with time-weighted liquidity and explicit fee-tier mechanics.
5. Independently reconcile a stratified sample against on-chain Swap events, fee growth, pool state and token balances via independent RPC providers.
6. Estimate net yield only after explicit IL/divergence, hedge funding/borrow, rebalance, gas, slippage and downtime models. Keep reward APY separate from fee yield.
7. Verify Revert Auto-Exit support separately for each chain/protocol/position type. This scanner does not assert that capability.

## Status semantics

`PARTIAL_CANDIDATE_DISCOVERY_NOT_EXHAUSTIVE` is the only permitted current coverage label. Empty matches are not evidence that no matching pool exists: they may mean missing token mappings or missing source coverage. A successful API response is not an exhaustive-universe acceptance result.
