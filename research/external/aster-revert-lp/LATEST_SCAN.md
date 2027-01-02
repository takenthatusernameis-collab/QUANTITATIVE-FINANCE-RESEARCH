# Aster × Revert v3 discovery — latest verified snapshot

**Snapshot:** 2027-01-02  
**GitHub Actions run:** [#32 — run 53247029459](https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH/actions/runs/53247029459)  
**Source commit:** `5ab6cd485c9c4686ce88e06e77e1b88c5f784def)  
**Status:** partial discovery succeeded; exact Aster identity intersection is not yet established.

## Scope and coverage

The current scanner covers the Revert-supported v3 combinations configured in the repository:

- Uniswap v3: Ethereum, Arbitrum, Optimism, Polygon, BNB Chain, Base, Unichain and Robinhood Chain.
- PancakeSwap v3: BNB Chain, Arbitrum and Base.

The Revert product currently also lists Uniswap v4 and Aero integrations. Those protocol families are not yet implemented in this v3 factory scanner and must not be counted as covered. See [Revert's current integration overview](https://revert.finance/) and [pool-discovery documentation](https://docs.revert.finance/revert/initiator).

| Measure | Result |
|---|---:|
| Aster live unique base-asset symbols sampled | 554 |
| Configured v3 chain/protocol deployments | 11 |
| Deployments scanned successfully | 11 / 11 |
| Factory pools discovered in sampled windows | 456 |
| CoinGecko token-address candidate rows | 1,041 |
| Candidate pool-address intersections | 7 |
| Candidate token contracts passing RPC metadata checks | 6 / 6 |
| Candidate pool contracts passing direct RPC reconciliation | 7 / 7 |
| Approved exact-address Aster intersections | **0** |
| Approved pool reconciliations | **0** |

All 11 deployments used shared public RPC fallbacks. Nine deployments used a 100,000-block recent factory window; BNB Chain used an 8,000-block window to stay inside the public provider's sliding 10,000-block history limit. This is explicitly **not exhaustive historical factory coverage**. The manifest is marked `PARTIAL_NOT_EXHAUSTIVE`.

## Quarantined candidate pool hits

These seven pools matched CoinGecko address candidates generated from Aster base-asset symbols. They remain unapproved identity suggestions, not verified Aster-to-token mappings. The two UNI rows are distinct pools for the same candidate token.

| Aster symbol candidate | Chain | Pool address | Current active liquidity (raw) | Swaps in recent 10,000-block fee window |
|---|---|---|---:|---:|
| SKY | Ethereum | `0x73b93415e8013964c0c99a91b478a2d87627a123` | 75140819946096220782215 | 0 |
| CC | Ethereum | `0x772867d870aaec3c344498a141dd7314faf6d609` | 100000000000000000 | 0 |
| UNI | Ethereum | `0x7f4e27ba145be53a4fa0f3f1aa6c735db343ebb6` | 0 | 0 |
| CRV | Ethereum | `0x8955877fad15e1c810a7cf3eb1889b75dc50f409` | 5000000000000000000000000 | 0 |
| UNI | Ethereum | `0x9b1ceb3e4d6147bbe2c85758296337794df41c81` | 2192825065036033086687031 | 0 |
| PROS | Ethereum | `0xb21bdd847d5d449ec99890e55710464fc5c9ccb0` | 66550203733449229 | 9 |
| BAT | Polygon | `0x3cbfe3c8d18ccaa8c19df38bdc2dc17dc7dd0a1a` | 0 | 0 |

All six candidate token contracts passed bytecode, chain, symbol and decimals checks. Three also had exact normalized name matches to the CoinGecko candidate; the others had name differences despite symbol agreement. These checks validate token metadata, **not** the relationship between an Aster perpetual's base symbol and that token's economic identity.

The candidate pool fee scan found nine swaps for PROS and none for the other six pools in the recent 10,000-block window. PROS gross fee estimates in raw token units were 1,207,593 units of token0 (6 decimals) and 25,766,410,499,015,306,941 units of token1 (18 decimals). The LP-attributable estimates were 1,006,329 and 21,472,008,749,179,422,453 raw units, respectively, using the latest observed Uniswap protocol-fee divisor. Historical fee-protocol replay is still required before treating those LP amounts as realized historical net fees.

## What these figures do and do not mean

- `rpc_active_liquidity` is the pool's point-in-time active liquidity scalar, **not USD TVL** and not time-weighted liquidity.
- Swap fees are token-unit estimates over the recorded recent 10,000-block window, **not lifetime fees**.
- USD fee values and fee APR are blank because historical token pricing and complete fee attribution have not been independently reconciled.
- Uniswap v3 LP fee estimates use the latest observed protocol-fee setting; historical `SetFeeProtocol` replay remains outstanding.
- No subgraph endpoints were configured in this run, so there is no independent subgraph catalogue/TVL/fees cross-check.
- PancakeSwap v3 fee attribution remains gross-only until its protocol fee split is validated.
- The seven candidate pool reconciliations are quarantined and are excluded from approved Aster rankings.

## Remaining completion gates

1. **Authoritative identity evidence:** Aster's public exchange metadata identifies a base asset by symbol, not by EVM contract address. A ticker plus a CoinGecko token candidate is insufficient to populate the approved registry safely. The registry therefore remains empty rather than silently accepting symbol collisions. See [Aster API terminology and exchange information](https://github.com/asterdex/api-docs/blob/master/V3%28Recommended%29/EN/aster-finance-spot-api-v3.md).
2. **Full-history discovery:** configure archival-capable RPC secrets for all chains, or qualify durable public archival providers. Current public endpoints only support bounded windows and have provider-specific limits.
3. **Subgraph reconciliation:** configure independent indexed-data endpoints for the supported chains, then compare pool catalogues, daily fees, volume and TVL against RPC.
4. **Protocol coverage:** implement and validate Uniswap v4 and Aero adapters; retain PancakeSwap v3 only on Revert-supported BNB, Arbitrum and Base deployments.
5. **Fee economics:** replay historical protocol-fee changes, validate PancakeSwap fee sharing, add historical token prices, and compute time-weighted in-range liquidity before publishing USD net fee APR.

The latest workflow run and machine-readable artifact are linked above. A green workflow means the configured scan completed; it does not mean the discovery scope is exhaustive or the identity registry is populated.
