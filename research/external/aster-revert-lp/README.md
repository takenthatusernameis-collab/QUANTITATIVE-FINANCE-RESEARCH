# Aster × concentrated-liquidity pool research

Read-only research module. No wallet access, signing, transactions, orders, or capital deployment. Existing repository MEXC research remains unchanged.

## Phase 1 candidate index
`aster_revert_scan.py` retrieves Aster's live perpetual catalogue and an indexed yield candidate list. It does not claim exhaustive coverage or verified returns.

## Phase 2: multi-chain factory discovery
Run from this directory:

```bash
python multichain_pipeline.py
python -m unittest -v
```

Factory `PoolCreated` logs are the discovery authority for configured Uniswap v3-compatible deployments. The scanner verifies the RPC chain ID, scans from each configured deployment block (currently zero, avoiding silent historical truncation), adapts log chunk sizes, and records the latest block and scanned range. Subgraphs are optional independent indexes; pagination uses `id_gt` cursors rather than `skip`.

Configured Revert-supported v3 and v4 deployments:
- Uniswap v3: Ethereum, Arbitrum, Optimism, Polygon, BNB Smart Chain, Base, Unichain and Robinhood Chain.
- PancakeSwap v3: BNB Smart Chain, Arbitrum and Base.
- Uniswap v4: Ethereum, Arbitrum, Base, Unichain and Robinhood Chain.

This scope follows Revert's current integration coverage; unsupported protocol/chain combinations are excluded rather than inferred from factory deployment alone. Aerodrome, Uniswap v4 and other supported protocol families require separate adapters.

Factory addresses are sourced from the official [Uniswap deployment registry](https://developers.uniswap.org/docs/protocols/v3/deployments) and [PancakeSwap v3 address reference](https://developer.pancakeswap.finance/contracts/v3/addresses). Confirm deployment status and RPC availability before interpreting coverage. Other chains and protocol families are not yet included.

## Exact Aster asset identity
`asset_identity_registry.json` is intentionally empty. Never join by symbol alone. Each mapping must be manually reviewed and contain the Aster base asset, chain ID, exact token address, canonical asset ID, source URL, expected decimals, verification timestamp, reviewer, and `identity_approved: true`.

Before a mapping is used, RPC checks chain ID, token bytecode, `symbol()`, and `decimals()`. The expected decimals are enforced; an optional `expected_symbol` is also enforced. These checks validate contract metadata, not economic identity. Human provenance approval remains mandatory. The pipeline also downloads CoinGecko's full active coin list with platform addresses and writes `identity_candidates.csv`: symbol matches are explicitly marked `REVIEW_REQUIRED_SYMBOL_ONLY_CANDIDATE`, never auto-approved or used for intersections. Multiple same-symbol candidates remain separate. Configure optional `COINGECKO_DEMO_API_KEY` to authenticate the CoinGecko request. Unmapped or ambiguous assets remain unmatched.

## Independent pool reconciliation
For every exact-address Aster intersection, the scanner:
- verifies pool bytecode, `factory()`, `token0()`, `token1()`, and `fee()` against the factory event;
- reads current active liquidity, sqrt price, tick, fee tier, packed protocol-fee setting, fee-growth globals, ERC-20 pool balances and token decimals directly from RPC;
- scans pool Swap logs from creation through the sampled latest block;
- calculates token-denominated gross fees from Swap input deltas and fee tier; only the Uniswap v3 deployment is currently configured to estimate LP net fees using the latest `slot0.feeProtocol` divisor. PancakeSwap is conservatively gross-fee-only until its historical protocol split is validated;
- compares subgraph token order, fee tier and active liquidity when an endpoint is configured;
- calculates indexed daily fee APR over 1d/7d/30d/90d windows from subgraph `poolDayDatas`, with observed-day counts and average daily TVL.

The on-chain fee sums are in raw token units. They are **not USD realized fee APR**: historical token prices and historical protocol-fee setting replay are still required. Subgraph daily fee APR remains an indexed metric, not yet reconciled to those on-chain raw fees. Active liquidity is a point-in-time in-range value, not TVL or time-weighted liquidity.

## Outputs
- `output/multichain/factory_pools.json`: decoded factory discoveries.
- `output/multichain/aster_pool_intersections.csv`: exact-address Aster matches.
- `output/multichain/pool_reconciliation.json`: direct RPC pool-state and Swap-event checks.
- `output/multichain/deployment_coverage.json`: per-deployment scan range and subgraph status.
- `output/multichain/identity_verification.json`: identity registry RPC checks.
- `output/multichain/identity_candidates.csv`: CoinGecko address candidates requiring canonical-asset review.
- `output/multichain/identity_candidate_pool_intersections.csv`: pool addresses whose tokens match unapproved CoinGecko symbol candidates; these are review leads only.
- `output/multichain/identity_candidate_rpc_checks.json`: on-chain bytecode/name/symbol/decimals checks for candidate tokens, without approving identity.
- `output/multichain/identity_candidate_pool_reconciliation.json`: pool state and token-unit fee estimates for candidate pools, quarantined from approved Aster rankings.
- `output/multichain/identity_candidate_source.json`: source status and candidate counts.
- `output/multichain/pipeline_manifest.json`: counts, coverage and limitations.

## GitHub Actions secrets
Configure archival-capable RPC endpoints:
- `RPC_ETHEREUM_URL`, `RPC_ARBITRUM_URL`, `RPC_OPTIMISM_URL`, `RPC_POLYGON_URL`, `RPC_BASE_URL`, `RPC_BSC_URL`, `RPC_UNICHAIN_URL`, `RPC_ROBINHOOD_URL`.

Optional GraphQL endpoint secrets:
- `GRAPH_UNISWAP_ETHEREUM_V3_URL`, `GRAPH_UNISWAP_ARBITRUM_V3_URL`, `GRAPH_UNISWAP_OPTIMISM_V3_URL`, `GRAPH_UNISWAP_POLYGON_V3_URL`, `GRAPH_UNISWAP_BASE_V3_URL`;
- `GRAPH_PANCAKE_ETHEREUM_V3_URL`, `GRAPH_PANCAKE_BSC_V3_URL`, `GRAPH_PANCAKE_ARBITRUM_V3_URL`, `GRAPH_PANCAKE_LINEA_V3_URL`, `GRAPH_PANCAKE_BASE_V3_URL`, `GRAPH_PANCAKE_OPBNB_V3_URL`.

Do not commit RPC credentials or Graph API keys. For exhaustive historical scans, providers must support broad `eth_getLogs` queries. Missing RPC secrets trigger a bounded 100,000-block recent-window scan against documented shared public RPC endpoints where available. Such scans are explicitly marked `RECENT_WINDOW_ONLY` and `PARTIAL_NOT_EXHAUSTIVE`; public endpoints are rate-limited and are not treated as archival providers. Configure archival-capable secrets for full-history factory discovery. Strict CI mode still requires complete configured-deployment coverage.

## Remaining protocol and research gates
- Uniswap v4 uses a singleton PoolManager and bytes32 PoolIds, not per-pool v3 factories. It needs a separate PoolCreated/Swap/StateView adapter.
- Algebra, Aerodrome Slipstream, Velodrome, Ramses and other custom factories need protocol-specific event signatures and fee accounting; they are not silently treated as v3.
- Historical feeProtocol changes must be replayed for exact historical LP fees.
- Historical token prices and daily time-weighted active liquidity are required for USD fee APR.
- Use independent RPC providers for a second reconciliation pass and compare event counts, volumes, token fee amounts, balances and subgraph aggregates.
- Do not interpret missing matches as proof of no pools: first resolve missing identity mappings and missing deployment coverage.
