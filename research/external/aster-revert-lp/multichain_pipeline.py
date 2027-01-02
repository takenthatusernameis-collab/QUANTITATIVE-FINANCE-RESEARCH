#!/usr/bin/env python3
"""Multi-chain v3 CLP discovery, exact identity mapping, and independent RPC reconciliation.

Read-only. No wallet access, signing, transactions, or trading. Factory PoolCreated
logs are the discovery authority; subgraphs are independently compared indexes.
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import hashlib
import json
import math
import os
import re
import sys
import time
import urllib.error
import urllib.request
from collections import defaultdict
from decimal import Decimal
from pathlib import Path
from typing import Any

POOL_CREATED_TOPIC = "0x" + hashlib.sha3_256(b"PoolCreated(address,address,uint24,int24,address)").hexdigest()
# Ethereum Keccak-256 differs from NIST SHA3-256; fixed canonical event topic:
POOL_CREATED_TOPIC = "0x783cca1c0412dd0d695e784568c96c2d" + "0" * 32
SWAP_TOPIC = "0xc42079f94a6350d7e6235f29174924f928cc2ac818eb64fed8004e115fbcca67"
Q128 = 1 << 128
FEE_DENOMINATOR = 1_000_000
USER_AGENT = "QFR-Aster-Multichain-Research/2.0"

def utc_now() -> str:
    return dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat()

def request_json(url: str, payload: dict[str, Any] | None = None,
                 headers: dict[str, str] | None = None, timeout: int = 45) -> Any:
    body = None if payload is None else json.dumps(payload).encode()
    h = {"User-Agent": USER_AGENT, "Accept": "application/json"}
    if body is not None:
        h["Content-Type"] = "application/json"
    h.update(headers or {})
    req = urllib.request.Request(url, data=body, headers=h)
    with urllib.request.urlopen(req, timeout=timeout) as response:
        raw = response.read()
        return json.loads(raw.decode("utf-8"))

def rpc(url: str, method: str, params: list[Any]) -> Any:
    result = request_json(url, {"jsonrpc":"2.0","id":1,"method":method,"params":params})
    if "error" in result:
        raise RuntimeError(f"RPC {method}: {result['error']}")
    return result.get("result")

def hexint(value: str | int) -> int:
    return int(value, 16) if isinstance(value, str) and value.startswith("0x") else int(value)

def word(data: str, index: int = 0) -> int:
    raw = data[2:] if data.startswith("0x") else data
    start = index * 64
    if len(raw) < start + 64:
        raise ValueError("ABI data shorter than expected")
    return int(raw[start:start+64], 16)

def topic_address(topic: str) -> str:
    return "0x" + topic[-40:].lower()

def checksumless_address(value: str) -> str:
    value = value.lower()
    if not re.fullmatch(r"0x[0-9a-f]{40}", value):
        raise ValueError(f"invalid EVM address: {value}")
    return value

def rpc_call(url: str, address: str, selector: str, args: str = "") -> str:
    data = selector + args
    result = rpc(url, "eth_call", [{"to":address,"data":data},"latest"])
    if not isinstance(result, str) or not result.startswith("0x"):
        raise RuntimeError(f"invalid eth_call response for {address} {selector}")
    return result

def decode_string(raw: str) -> str:
    data = raw[2:]
    if len(data) == 64:
        try:
            return bytes.fromhex(data).rstrip(b"\0").decode("utf-8", "replace")
        except ValueError:
            return ""
    try:
        offset = int(data[:64], 16) * 2
        length = int(data[offset:offset+64], 16)
        return bytes.fromhex(data[offset+64:offset+64+length*2]).decode("utf-8", "replace")
    except (ValueError, IndexError):
        return ""

def token_metadata(url: str, address: str) -> dict[str, Any]:
    code = rpc(url, "eth_getCode", [address, "latest"])
    if not code or code == "0x":
        raise ValueError(f"token address has no contract bytecode: {address}")
    symbol = decode_string(rpc_call(url, address, "0x95d89b41"))
    decimals = word(rpc_call(url, address, "0x313ce567"))
    return {"symbol":symbol, "decimals":decimals, "code_present":True}

def load_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))

def write_json(path: Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n", encoding="utf-8")

def write_csv(path: Path, rows: list[dict[str, Any]], fields: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer=csv.DictWriter(handle, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)

def validate_identity_registry(payload: Any) -> list[dict[str, Any]]:
    if not isinstance(payload, dict) or payload.get("version") != 1 or not isinstance(payload.get("mappings"), list):
        raise ValueError("asset_identity_registry.json requires version=1 and mappings[]")
    rows=[]; seen=set()
    for item in payload["mappings"]:
        chain=str(item.get("chain","")).lower()
        base=str(item.get("aster_base_asset","")).upper()
        address=checksumless_address(str(item.get("token_address","")))
        chain_id=int(item.get("chain_id",0))
        decimals=int(item.get("expected_decimals",-1))
        if not chain or not base or chain_id <= 0 or not 0 <= decimals <= 36:
            raise ValueError(f"invalid identity mapping fields: {item}")
        if item.get("identity_approved") is not True:
            raise ValueError(f"mapping {chain}/{base} is not explicitly identity_approved")
        if not str(item.get("canonical_asset_id","")).strip():
            raise ValueError("approved mappings require canonical_asset_id")
        if not str(item.get("source_url","")).startswith("https://"):
            raise ValueError("approved mappings require HTTPS provenance")
        if not str(item.get("verified_at","")).strip() or not str(item.get("reviewed_by","")).strip():
            raise ValueError("approved mappings require verified_at and reviewed_by")
        key=(chain_id,base)
        if key in seen: raise ValueError(f"duplicate mapping for chain/base asset: {key}")
        seen.add(key)
        rows.append({**item,"chain":chain,"aster_base_asset":base,"token_address":address,
                     "chain_id":chain_id,"expected_decimals":decimals})
    return rows

def validate_deployments(payload: Any) -> list[dict[str, Any]]:
    if not isinstance(payload, dict) or payload.get("version") != 1 or not isinstance(payload.get("deployments"), list):
        raise ValueError("deployments.json requires version=1 and deployments[]")
    rows=[]
    for d in payload["deployments"]:
        if d.get("kind") != "uniswap_v3_factory":
            raise ValueError(f"unsupported deployment kind {d.get('kind')}")
        address=checksumless_address(d["factory"])
        rows.append({**d,"factory":address,"chain_id":int(d["chain_id"]),
                     "deployment_block":int(d.get("deployment_block",0)),
                     "max_log_range":int(d.get("max_log_range",5000))})
    return rows

def gql(url: str, query: str, variables: dict[str, Any] | None = None) -> Any:
    payload=request_json(url,{"query":query,"variables":variables or {}},
                         {"Content-Type":"application/json"})
    if payload.get("errors"):
        raise RuntimeError("GraphQL errors: "+json.dumps(payload["errors"])[:1200])
    return payload.get("data",{})

def fetch_subgraph_pools(endpoint: str) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    query="""query Pools($lastID: ID!) {
      pools(first: 1000, orderBy: id, orderDirection: asc, where: {id_gt: $lastID}) {
        id feeTier liquidity sqrtPrice tick
        token0 { id symbol decimals } token1 { id symbol decimals }
        totalValueLockedToken0 totalValueLockedToken1 totalValueLockedUSD
        volumeUSD txCount
      }
    }"""
    all_rows=[]; cursor=""; pages=0
    while True:
        data=gql(endpoint,query,{"lastID":cursor})
        page=data.get("pools")
        if not isinstance(page,list): raise ValueError("subgraph schema missing pools[]")
        if not page: break
        all_rows.extend(page); pages+=1
        new_cursor=str(page[-1].get("id",""))
        if not new_cursor or new_cursor == cursor: raise RuntimeError("subgraph pagination cursor did not advance")
        cursor=new_cursor
        if len(page)<1000: break
    return all_rows,{"pages":pages,"pool_rows":len(all_rows),"endpoint_host":urllib.request.urlparse(endpoint).netloc if hasattr(urllib.request,"urlparse") else endpoint.split("/")[2]}

def discover_factory_pools(url: str, deployment: dict[str, Any]) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    actual_chain=hexint(rpc(url,"eth_chainId",[]))
    if actual_chain != deployment["chain_id"]:
        raise RuntimeError(f"RPC chain mismatch: expected {deployment['chain_id']}, got {actual_chain}")
    latest=hexint(rpc(url,"eth_blockNumber",[]))
    start=deployment["deployment_block"]
    chunk=deployment["max_log_range"]
    pools=[]; blocks_scanned=0; cursor=start
    while cursor <= latest:
        end=min(cursor+chunk-1,latest)
        filt={"fromBlock":hex(cursor),"toBlock":hex(end),"address":deployment["factory"],
              "topics":[POOL_CREATED_TOPIC]}
        try:
            logs=rpc(url,"eth_getLogs",[filt])
        except Exception as exc:
            if chunk <= 64: raise RuntimeError(f"getLogs failed at {cursor}-{end}: {exc}") from exc
            chunk=max(64,chunk//2)
            continue
        for log in logs:
            topics=log.get("topics",[])
            if len(topics)<3: continue
            data=log.get("data","0x")
            try:
                fee=word(data,0); spacing=word(data,1)
                pool="0x"+data[2+128+24:2+128+64] if len(data)>=2+192 else ""
                if not pool or len(pool)!=42:
                    pool="0x"+data[-40:]
                pools.append({
                    "chain":deployment["chain"],"chain_id":deployment["chain_id"],
                    "protocol":deployment["protocol"],"version":"v3",
                    "factory":deployment["factory"],"pool_address":pool.lower(),
                    "token0":topic_address(topics[1]),"token1":topic_address(topics[2]),
                    "fee_tier":fee,"tick_spacing":spacing,
                    "created_block":hexint(log["blockNumber"]),
                    "created_tx":log.get("transactionHash",""),
                    "source":"factory_PoolCreated_eth_getLogs",
                })
            except Exception as exc:
                raise RuntimeError(f"cannot decode PoolCreated log: {log}") from exc
        blocks_scanned += end-cursor+1
        cursor=end+1
    return pools,{"latest_block":latest,"start_block":start,"blocks_scanned":blocks_scanned,
                  "pool_created_logs":len(pools),"final_chunk_size":chunk}

def fee_and_swap_summary(url: str, pool: dict[str, Any], latest: int,
                         start_block: int, max_range: int) -> dict[str, Any]:
    address=pool["pool_address"]
    fee=word(rpc_call(url,address,"0xddca3f43"))
    token0="0x"+rpc_call(url,address,"0x0dfe1681")[-40:]
    token1="0x"+rpc_call(url,address,"0xd21220a7")[-40:]
    liquidity=word(rpc_call(url,address,"0x1a686502"))
    slot0=rpc_call(url,address,"0x3850c7bd")
    sqrt_price=word(slot0,0); tick=word(slot0,1)
    if tick >= 2**23: tick -= 2**24
    fee_protocol=word(slot0,5) & 0xff
    fg0=word(rpc_call(url,address,"0xf3058399"))
    fg1=word(rpc_call(url,address,"0x46141319"))
    # v3 Swap(address,address,int256,int256,uint160,uint128,int24)
    total0=0; total1=0; swaps=0; chunks=0; cursor=max(start_block,int(pool.get("created_block",start_block)))
    while cursor <= latest:
        end=min(cursor+max_range-1,latest)
        logs=rpc(url,"eth_getLogs",[{"fromBlock":hex(cursor),"toBlock":hex(end),
             "address":address,"topics":[SWAP_TOPIC]}])
        for log in logs:
            data=log["data"]
            a0=word(data,0); a1=word(data,1)
            if a0 >= 2**255: a0-=2**256
            if a1 >= 2**255: a1-=2**256
            # The positive event delta is the input paid by the trader.
            if a0>0:
                gross_fee=(a0*fee + FEE_DENOMINATOR-1)//FEE_DENOMINATOR
                divisor=fee_protocol & 0x0f
                lp_fee=gross_fee-(gross_fee//divisor if divisor else 0)
                total0+=lp_fee
            elif a1>0:
                gross_fee=(a1*fee + FEE_DENOMINATOR-1)//FEE_DENOMINATOR
                divisor=(fee_protocol >> 4) & 0x0f
                lp_fee=gross_fee-(gross_fee//divisor if divisor else 0)
                total1+=lp_fee
            swaps+=1
        chunks+=1; cursor=end+1
    return {
        "rpc_token0":token0.lower(),"rpc_token1":token1.lower(),
        "rpc_fee_tier":fee,"rpc_active_liquidity":str(liquidity),
        "rpc_sqrt_price_x96":str(sqrt_price),"rpc_tick":tick,
        "rpc_fee_protocol_packed":fee_protocol,
        "rpc_fee_growth_global0_x128":str(fg0),"rpc_fee_growth_global1_x128":str(fg1),
        "onchain_swap_count":swaps,"onchain_lp_fee_token0_raw":str(total0),
        "onchain_lp_fee_token1_raw":str(total1),"swap_log_chunks":chunks,
        "fee_method":"Pool Swap event input deltas × pool fee tier; protocol share removed using slot0 feeProtocol nibble",
        "fee_usd":"", "fee_apr_verified_pct":"",
        "fee_reconciliation_status":"TOKEN_UNIT_EVENT_RECONCILIATION_ONLY_USD_PRICE_HISTORY_REQUIRED",
    }

def main() -> int:
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config",type=Path,default=Path("deployments.json"))
    parser.add_argument("--identity-registry",type=Path,default=Path("asset_identity_registry.json"))
    parser.add_argument("--output",type=Path,default=Path("output/multichain"))
    parser.add_argument("--strict",action="store_true")
    parser.add_argument("--max-pools-per-deployment",type=int,default=0,
                        help="0 means no cap; nonzero is test-only and disables exhaustive status")
    args=parser.parse_args()
    try:
        deployments=validate_deployments(load_json(args.config))
        registry=validate_identity_registry(load_json(args.identity_registry))
        aster_payload=request_json("https://fapi.asterdex.com/fapi/v3/exchangeInfo")
        aster_bases={str(x.get("baseAsset","")).upper() for x in aster_payload.get("symbols",[])
                     if x.get("status")=="TRADING" and x.get("contractType")=="PERPETUAL"}
        mapping_by_chain_address={(m["chain_id"],m["token_address"]):m for m in registry}
        mapping_by_chain_base={(m["chain_id"],m["aster_base_asset"]):m for m in registry}
        all_pools=[]; coverage=[]; candidates=[]; reconciled=[]
        missing=[]
        for d in deployments:
            rpc_url=os.getenv(d["rpc_env"],"").strip()
            if not rpc_url:
                missing.append(d["rpc_env"])
                coverage.append({"chain":d["chain"],"protocol":d["protocol"],"status":"RPC_NOT_CONFIGURED"})
                continue
            pools,meta=discover_factory_pools(rpc_url,d)
            if args.max_pools_per_deployment:
                pools=pools[:args.max_pools_per_deployment]
            subgraph_env=d.get("subgraph_env","")
            subgraph_rows=[]; subgraph_meta={"status":"NOT_CONFIGURED"}
            endpoint=os.getenv(subgraph_env,"").strip() if subgraph_env else ""
            if endpoint:
                try:
                    subgraph_rows,sm=fetch_subgraph_pools(endpoint)
                    subgraph_meta={"status":"OK",**sm}
                except Exception as exc:
                    subgraph_meta={"status":"ERROR","error":str(exc)}
            subgraph_by_id={str(x.get("id","")).lower():x for x in subgraph_rows}
            for p in pools:
                sg=subgraph_by_id.get(p["pool_address"])
                if sg:
                    p["subgraph_match"]=True
                    p["subgraph_liquidity"]=str(sg.get("liquidity",""))
                    p["subgraph_tvl_usd"]=str(sg.get("totalValueLockedUSD",""))
                    p["subgraph_token0"]=str((sg.get("token0") or {}).get("id","")).lower()
                    p["subgraph_token1"]=str((sg.get("token1") or {}).get("id","")).lower()
                    p["subgraph_fee_tier"]=str(sg.get("feeTier",""))
                else:
                    p["subgraph_match"]=False
                all_pools.append(p)
                for token_key in ("token0","token1"):
                    mapping=mapping_by_chain_address.get((d["chain_id"],p[token_key]))
                    if mapping and mapping["aster_base_asset"] in aster_bases:
                        candidates.append({**p,"matched_aster_base_asset":mapping["aster_base_asset"],
                                           "matched_token_address":p[token_key],
                                           "identity_source_url":mapping["source_url"],
                                           "identity_verified_at":mapping["verified_at"]})
            coverage.append({"chain":d["chain"],"chain_id":d["chain_id"],"protocol":d["protocol"],
                             "status":"RPC_FACTORY_SCAN_COMPLETE" if not args.max_pools_per_deployment else "TEST_CAPPED",
                             **meta,"subgraph":subgraph_meta})
            # Reconcile only exact-address Aster intersections, not every pool.
            for p in {x["pool_address"]:x for x in candidates if x["chain_id"]==d["chain_id"] and x["protocol"]==d["protocol"]}.values():
                try:
                    state=fee_and_swap_summary(rpc_url,p,meta["latest_block"],d["deployment_block"],d["max_log_range"])
                    if state["rpc_token0"]!=p["token0"] or state["rpc_token1"]!=p["token1"]:
                        raise ValueError("factory event token addresses disagree with pool contract")
                    if state["rpc_fee_tier"]!=int(p["fee_tier"]):
                        raise ValueError("factory event fee tier disagrees with pool contract")
                    if p.get("subgraph_match"):
                        sgliq=p.get("subgraph_liquidity","")
                        state["subgraph_liquidity"]=sgliq
                        state["subgraph_liquidity_matches_rpc"]=(str(sgliq)==state["rpc_active_liquidity"])
                        state["subgraph_token_order_matches_rpc"]=(p.get("subgraph_token0")==state["rpc_token0"] and p.get("subgraph_token1")==state["rpc_token1"])
                    else:
                        state["subgraph_liquidity_matches_rpc"]=""
                        state["subgraph_token_order_matches_rpc"]=""
                    state["pool_address"]=p["pool_address"]; state["chain"]=p["chain"]; state["protocol"]=p["protocol"]
                    state["reconciliation_status"]="RPC_CONTRACT_VERIFIED"
                    reconciled.append(state)
                except Exception as exc:
                    reconciled.append({"pool_address":p["pool_address"],"chain":p["chain"],
                                       "protocol":p["protocol"],"reconciliation_status":"FAILED",
                                       "error":str(exc)})
        args.output.mkdir(parents=True,exist_ok=True)
        write_json(args.output/"factory_pools.json",all_pools)
        write_json(args.output/"pool_reconciliation.json",reconciled)
        write_json(args.output/"deployment_coverage.json",coverage)
        candidate_fields=["chain","chain_id","protocol","factory","pool_address","token0","token1","fee_tier",
                          "tick_spacing","created_block","matched_aster_base_asset","matched_token_address",
                          "identity_source_url","identity_verified_at","subgraph_match"]
        write_csv(args.output/"aster_pool_intersections.csv",candidates,candidate_fields)
        summary={
            "generated_at":utc_now(),"read_only":True,
            "aster_live_unique_base_assets":len(aster_bases),
            "identity_registry_entries":len(registry),
            "identity_registry_approved_assets_present_in_aster":sorted({m["aster_base_asset"] for m in registry}&aster_bases),
            "unmapped_aster_assets":sorted(aster_bases-{m["aster_base_asset"] for m in registry}),
            "deployments_configured":len(deployments),"deployments_rpc_scanned":sum(1 for x in coverage if x["status"] in ("RPC_FACTORY_SCAN_COMPLETE","TEST_CAPPED")),
            "factory_pools_discovered":len(all_pools),"exact_address_aster_pool_intersections":len(candidates),
            "pool_reconciliations_attempted":len(reconciled),
            "pool_reconciliations_passed":sum(1 for x in reconciled if x.get("reconciliation_status")=="RPC_CONTRACT_VERIFIED"),
            "pool_reconciliations_failed":sum(1 for x in reconciled if x.get("reconciliation_status")=="FAILED"),
            "missing_rpc_environment_variables":sorted(set(missing)),
            "coverage_status":"PARTIAL_NOT_EXHAUSTIVE" if missing or args.max_pools_per_deployment else "FACTORY_LOG_SCAN_COMPLETE_FOR_CONFIGURED_DEPLOYMENTS",
            "fee_status":"ONCHAIN_TOKEN_UNIT_FEE_ESTIMATES_ONLY_NOT_USD_APR",
            "limitations":[
                "Only configured Uniswap v3-compatible factories are scanned; v4 PoolManager, Algebra variants and non-v3 event schemas require separate adapters.",
                "Factory log coverage is complete only from each configured deployment_block to the sampled latest block, on deployments with configured RPCs.",
                "Subgraph results are optional indexed cross-checks, never the source of factory completeness.",
                "Token identity is accepted only from manually approved chain/address mappings with provenance; symbol candidates are not auto-approved.",
                "Swap-event fee token units are derived from event input deltas and fee tier, net of slot0 protocol-fee divisor. Historical USD prices are not yet applied.",
                "Active liquidity is independently read from pool liquidity(); subgraph liquidity equality is reported when configured. TVL balances/prices and historical time-weighted liquidity remain separate validation tasks.",
                "Uniswap v3 fee protocol settings are read from slot0 at the latest block; historical protocol-fee setting changes are not replayed in this first implementation."
            ]
        }
        write_json(args.output/"pipeline_manifest.json",{"summary":summary,"deployment_coverage":coverage})
        print(json.dumps(summary,indent=2,sort_keys=True))
        if args.strict and summary["coverage_status"]!="FACTORY_LOG_SCAN_COMPLETE_FOR_CONFIGURED_DEPLOYMENTS"]:
            return 2
        return 0
    except Exception as exc:
        print(f"MULTICHAIN_SCAN_FAILED: {exc}",file=sys.stderr)
        return 1

if __name__=="__main__":
    raise SystemExit(main())
