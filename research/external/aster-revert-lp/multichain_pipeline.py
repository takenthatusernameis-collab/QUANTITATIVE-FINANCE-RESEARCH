#!/usr/bin/env python3
"""Read-only multi-chain v3 CLP factory discovery and RPC reconciliation."""
from __future__ import annotations
import argparse, csv, datetime as dt, json, os, re, sys, time, urllib.error, urllib.request
from decimal import Decimal
from pathlib import Path
from typing import Any

POOL_CREATED_TOPIC="0x783cca1c0412dd0d695e784568c96da2e9c22ff989357a2e8b1d9b2b4e6b7118"
SWAP_TOPIC="0xc42079f94a6350d7e6235f29174924f928cc2ac818eb64fed8004e115fbcca67"
V4_INITIALIZE_TOPIC="0xdd466e674ea557f56295e2d0218a125ea4b4f0f6f3307b95f85e6110838d6438"
FEE_DENOMINATOR=1_000_000

PUBLIC_RPC_BY_CHAIN={
    "ethereum":"https://eth.drpc.org",
    "arbitrum":"https://arb1.arbitrum.io/rpc",
    "optimism":"https://mainnet.optimism.io",
    "polygon":"https://polygon-bor-rpc.publicnode.com",
    "base":"https://base-rpc.publicnode.com",
    "bsc":"https://bsc-rpc.blockreq.com/v1/rpc/public",
    "linea":"https://linea.drpc.org",
    "opbnb":"https://opbnb-rpc.publicnode.com",
    "unichain":"https://mainnet.unichain.org",
    "robinhood":"https://rpc.mainnet.chain.robinhood.com",
}

PLATFORM_BY_CHAIN={
    "ethereum":(1,"ethereum"),"arbitrum":(42161,"arbitrum-one"),
    "optimism":(10,"optimistic-ethereum"),"polygon":(137,"polygon-pos"),
    "base":(8453,"base"),"bsc":(56,"binance-smart-chain"),
    "linea":(59144,"linea"),"opbnb":(204,"opbnb"),"unichain":(130,"unichain"),"robinhood":(4663,"robinhood-chain")
}

def identity_candidate_rows(aster_bases,coins):
    """Symbol-only suggestions from CoinGecko; never promoted to approved mappings."""
    by_symbol={str(s).upper() for s in aster_bases}; rows=[]; seen=set()
    for coin in coins:
        symbol=str(coin.get("symbol","")).upper()
        if symbol not in by_symbol: continue
        platforms=coin.get("platforms") or {}
        for chain,(chain_id,platform_id) in PLATFORM_BY_CHAIN.items():
            token=str(platforms.get(platform_id) or "").lower()
            if not token or token in ("0x","0x"+"0"*40): continue
            try: token=addr(token)
            except ValueError: continue
            key=(symbol,chain_id,token,str(coin.get("id","")))
            if key in seen: continue
            seen.add(key)
            coin_id=str(coin.get("id",""))
            rows.append({"aster_base_asset":symbol,"chain":chain,"chain_id":chain_id,
                "token_address":token,"canonical_asset_id_candidate":coin_id,
                "candidate_name":str(coin.get("name","")),"candidate_symbol":symbol,
                "source_url":f"https://www.coingecko.com/en/coins/{coin_id}",
                "status":"REVIEW_REQUIRED_SYMBOL_ONLY_CANDIDATE",
                "approved_for_matching":False})
    return sorted(rows,key=lambda x:(x["aster_base_asset"],x["chain"],x["candidate_name"],x["token_address"]))


def candidate_pool_intersections(pools,candidates):
    """Expose address-level candidate pool hits without promoting symbol suggestions to identity approval."""
    by_address={}
    for c in candidates:
        key=(int(c["chain_id"]),addr(str(c["token_address"])))
        by_address.setdefault(key,[]).append(c)
    rows=[]
    for p in pools:
        for side in ("token0","token1"):
            for c in by_address.get((int(p["chain_id"]),addr(p[side])),[]):
                rows.append({**p,"matched_token_side":side,"matched_token_address":p[side],
                    "candidate_aster_base_asset":c["aster_base_asset"],
                    "candidate_symbol":c.get("candidate_symbol",""),
                    "candidate_name":c.get("candidate_name",""),
                    "candidate_canonical_asset_id":c.get("canonical_asset_id_candidate",""),
                    "candidate_source_url":c.get("source_url",""),
                    "identity_approval_status":"UNAPPROVED_SYMBOL_ONLY_CANDIDATE",
                    "approved_for_matching":False})
    return sorted(rows,key=lambda x:(x["chain_id"],x["protocol"],x["pool_address"],x["candidate_aster_base_asset"]))

def now():
    return dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat()

def request_json(url,payload=None,headers=None,timeout=60,attempts=5):
    body=None if payload is None else json.dumps(payload).encode()
    h={"User-Agent":"QFR-Aster-Multichain-Research/2.3","Accept":"application/json"}
    if body is not None: h["Content-Type"]="application/json"
    h.update(headers or {})
    last_error=None
    for attempt in range(1,attempts+1):
        req=urllib.request.Request(url,data=body,headers=h)
        try:
            with urllib.request.urlopen(req,timeout=timeout) as response:
                return json.loads(response.read().decode())
        except urllib.error.HTTPError as e:
            last_error=e
            if e.code not in (408,425,429,500,502,503,504) or attempt==attempts: raise
            retry=e.headers.get("Retry-After","")
            delay=min(float(retry),30.0) if retry.isdigit() else min(2**(attempt-1),16)
        except (urllib.error.URLError,TimeoutError,json.JSONDecodeError) as e:
            last_error=e
            if attempt==attempts: raise
            delay=min(2**(attempt-1),16)
        time.sleep(delay)
    raise RuntimeError(f"request failed after {attempts} attempts: {last_error}")

def resolve_rpc(d,allow_public=False):
    configured=os.getenv(d["rpc_env"],"").strip()
    if configured: return configured,"repository_secret"
    if allow_public and d["chain"] in PUBLIC_RPC_BY_CHAIN:
        return PUBLIC_RPC_BY_CHAIN[d["chain"]],"public_shared_fallback"
    return "","unavailable"

def rpc(url,method,params):
    result=request_json(url,{"jsonrpc":"2.0","id":1,"method":method,"params":params})
    if "error" in result: raise RuntimeError(f"{method}: {result['error']}")
    return result.get("result")

def hx(v): return int(v,16) if isinstance(v,str) and v.startswith("0x") else int(v)
def word(data,i=0):
    s=data[2:] if data.startswith("0x") else data
    if len(s)<(i+1)*64: raise ValueError("short ABI data")
    return int(s[i*64:(i+1)*64],16)
def signed_word(data,i=0,bits=24):
    value=word(data,i)
    if value >= 2**255: value -= 2**256
    if not -(2**(bits-1)) <= value < 2**(bits-1):
        raise ValueError(f"ABI int{bits} out of range: {value}")
    return value

def addr(v):
    v=v.lower()
    if not re.fullmatch(r"0x[0-9a-f]{40}",v): raise ValueError(f"invalid EVM address {v}")
    return v
def topic_addr(v): return addr("0x"+v[-40:])
def rpc_call(url,a,selector,args=""):
    r=rpc(url,"eth_call",[{"to":a,"data":selector+args},"latest"])
    if not isinstance(r,str) or not r.startswith("0x"): raise RuntimeError("invalid eth_call")
    return r
def decode_string(raw):
    s=raw[2:]
    try:
        if len(s)==64: return bytes.fromhex(s).rstrip(b"\0").decode("utf-8","replace")
        off=int(s[:64],16)*2; n=int(s[off:off+64],16)
        return bytes.fromhex(s[off+64:off+64+n*2]).decode("utf-8","replace")
    except (ValueError,IndexError): return ""
def token_meta(url,a):
    code=rpc(url,"eth_getCode",[a,"latest"])
    if not code or code=="0x": raise ValueError(f"no token bytecode at {a}")
    return {"name":decode_string(rpc_call(url,a,"0x06fdde03")),"symbol":decode_string(rpc_call(url,a,"0x95d89b41")),
            "decimals":word(rpc_call(url,a,"0x313ce567"))}
def load(p): return json.loads(Path(p).read_text(encoding="utf-8"))
def dump(p,x):
    p=Path(p); p.parent.mkdir(parents=True,exist_ok=True)
    p.write_text(json.dumps(x,indent=2,sort_keys=True)+"\n",encoding="utf-8")
def csvout(p,rows,fields):
    p=Path(p); p.parent.mkdir(parents=True,exist_ok=True)
    with p.open("w",newline="",encoding="utf-8") as f:
        w=csv.DictWriter(f,fieldnames=fields,extrasaction="ignore"); w.writeheader(); w.writerows(rows)

def validate_registry(x):
    if not isinstance(x,dict) or x.get("version")!=1 or not isinstance(x.get("mappings"),list):
        raise ValueError("identity registry requires version=1 and mappings[]")
    out=[]; seen=set()
    for m in x["mappings"]:
        chain=str(m.get("chain","")).lower(); base=str(m.get("aster_base_asset","")).upper()
        a=addr(str(m.get("token_address",""))); cid=int(m.get("chain_id",0)); dec=int(m.get("expected_decimals",-1))
        if not chain or not base or cid<=0 or not 0<=dec<=36: raise ValueError(f"invalid mapping {m}")
        if m.get("identity_approved") is not True: raise ValueError(f"{chain}/{base} is not approved")
        if not m.get("canonical_asset_id") or not str(m.get("source_url","")).startswith("https://"):
            raise ValueError("approved identity needs canonical_asset_id and HTTPS source_url")
        if not m.get("verified_at") or not m.get("reviewed_by"): raise ValueError("verified_at and reviewed_by required")
        if (cid,base) in seen: raise ValueError(f"duplicate mapping {(cid,base)}")
        seen.add((cid,base)); out.append({**m,"chain":chain,"aster_base_asset":base,"token_address":a,
                                        "chain_id":cid,"expected_decimals":dec})
    return out

def validate_deployments(x):
    if not isinstance(x,dict) or x.get("version")!=1 or not isinstance(x.get("deployments"),list):
        raise ValueError("deployments config requires version=1 and deployments[]")
    out=[]
    for d in x["deployments"]:
        base={**d,"chain_id":int(d["chain_id"]),
              "deployment_block":int(d.get("deployment_block",0)),
              "max_log_range":int(d.get("max_log_range",5000))}
        if d.get("kind")=="uniswap_v3_factory":
            base["factory"]=addr(d["factory"])
        elif d.get("kind")=="uniswap_v4_pool_manager":
            base["manager"]=addr(d["manager"]); base["state_view"]=addr(d["state_view"])
        else:
            raise ValueError("unsupported factory/pool-manager event adapter")
        out.append(base)
    return out

def gql(url,q,variables=None):
    x=request_json(url,{"query":q,"variables":variables or {}},{"Content-Type":"application/json"})
    if x.get("errors"): raise RuntimeError("GraphQL: "+json.dumps(x["errors"])[:1000])
    return x.get("data",{})

def subgraph_pools(url):
    q="""query Pools($lastID: ID!) { pools(first:1000,orderBy:id,orderDirection:asc,where:{id_gt:$lastID}) {
      id feeTier liquidity token0{id symbol decimals} token1{id symbol decimals}
      totalValueLockedToken0 totalValueLockedToken1 totalValueLockedUSD volumeUSD txCount
    }}"""
    rows=[]; cursor=""; pages=0
    while True:
        page=gql(url,q,{"lastID":cursor}).get("pools")
        if not isinstance(page,list): raise ValueError("subgraph schema missing pools[]")
        if not page: break
        rows.extend(page); pages+=1; nxt=str(page[-1].get("id",""))
        if not nxt or nxt==cursor: raise RuntimeError("subgraph cursor failed to advance")
        cursor=nxt
        if len(page)<1000: break
    return rows,{"status":"OK","pages":pages,"pool_rows":len(rows),"endpoint_host":url.split("/")[2]}

def subgraph_days(url,pool,days=90):
    start=int((dt.datetime.now(dt.timezone.utc)-dt.timedelta(days=days)).timestamp())//86400*86400
    q="""query Days($pool:String!,$start:Int!){poolDayDatas(first:1000,orderBy:date,orderDirection:asc,
      where:{pool:$pool,date_gte:$start}){date feesUSD volumeUSD tvlUSD}}"""
    rows=gql(url,q,{"pool":pool.lower(),"start":start}).get("poolDayDatas")
    if not isinstance(rows,list): raise ValueError("subgraph schema missing poolDayDatas[]")
    out={}; today=int(dt.datetime.now(dt.timezone.utc).timestamp())//86400*86400
    for n in (1,7,30,90):
        chosen=[r for r in rows if today-n*86400<=int(r.get("date",0))<today]
        fees=sum(float(r.get("feesUSD") or 0) for r in chosen)
        tvls=[float(r.get("tvlUSD") or 0) for r in chosen if float(r.get("tvlUSD") or 0)>0]
        avg=sum(tvls)/len(tvls) if tvls else 0
        out[f"subgraph_fee_usd_{n}d"]=fees
        out[f"subgraph_avg_tvl_usd_{n}d"]=avg
        out[f"subgraph_fee_apr_pct_{n}d"]=fees/avg*365/n*100 if avg and len(chosen)>=max(1,int(n*0.9)) else ""
        out[f"subgraph_observed_days_{n}d"]=len(chosen)
        out[f"subgraph_day_coverage_{n}d"]=len(chosen)/n
    return out

def decode_created(log,d):
    t=log.get("topics",[])
    if len(t)<4 or t[0].lower()!=POOL_CREATED_TOPIC: raise ValueError("invalid PoolCreated log")
    spacing=signed_word(log["data"],0,24)
    return {"chain":d["chain"],"chain_id":d["chain_id"],"protocol":d["protocol"],"version":"v3",
      "factory":d["factory"],"pool_address":addr("0x"+log["data"][-40:]),
      "token0":topic_addr(t[1]),"token1":topic_addr(t[2]),"fee_tier":hx(t[3]),
      "tick_spacing":spacing,"created_block":hx(log["blockNumber"]),
      "created_tx":log.get("transactionHash",""),"source":"factory_PoolCreated_eth_getLogs"}

def discover(url,d,start_override=None):
    chain=hx(rpc(url,"eth_chainId",[]))
    if chain!=d["chain_id"]: raise RuntimeError(f"RPC chain mismatch expected={d['chain_id']} actual={chain}")
    latest=hx(rpc(url,"eth_blockNumber",[])); cur=max(d["deployment_block"],int(start_override)) if start_override is not None else d["deployment_block"]
    scan_start=cur; chunk=d["max_log_range"]
    rows=[]; scanned=0
    while cur<=latest:
        end=min(cur+chunk-1,latest)
        try:
            logs=rpc(url,"eth_getLogs",[{"fromBlock":hex(cur),"toBlock":hex(end),
                 "address":d["factory"],"topics":[POOL_CREATED_TOPIC]}])
        except Exception as e:
            if chunk<=64: raise RuntimeError(f"getLogs {cur}-{end}: {e}") from e
            chunk=max(64,chunk//2); continue
        rows.extend(decode_created(x,d) for x in logs)
        scanned+=end-cur+1; cur=end+1
    return rows,{"latest_block":latest,"start_block":scan_start,
                 "blocks_scanned":scanned,"pool_created_logs":len(rows),"final_chunk_size":chunk}

def decode_v4_initialized(log,d):
    t=log.get("topics",[])
    if len(t)<4 or t[0].lower()!=V4_INITIALIZE_TOPIC: raise ValueError("invalid Uniswap v4 Initialize log")
    return {"chain":d["chain"],"chain_id":d["chain_id"],"protocol":"uniswap-v4","version":"v4",
        "manager":d["manager"],"pool_id":t[1].lower(),"token0":topic_addr(t[2]),"token1":topic_addr(t[3]),
        "fee_tier":word(log["data"],0),"tick_spacing":signed_word(log["data"],1,24),
        "hooks":addr("0x"+hex(word(log["data"],2))[2:].rjust(40,"0")[-40:]),
        "initialized_sqrt_price_x96":str(word(log["data"],3)),"initialized_tick":signed_word(log["data"],4,24),
        "created_block":hx(log["blockNumber"]),"created_tx":log.get("transactionHash",""),
        "source":"PoolManager_Initialize_eth_getLogs"}

def discover_v4(url,d,start_override=None):
    chain=hx(rpc(url,"eth_chainId",[]))
    if chain!=d["chain_id"]: raise RuntimeError(f"RPC chain mismatch expected={d['chain_id']} actual={chain}")
    latest=hx(rpc(url,"eth_blockNumber",[]))
    cur=max(d["deployment_block"],int(start_override)) if start_override is not None else d["deployment_block"]
    scan_start=cur; chunk=d["max_log_range"]; rows=[]; scanned=0
    while cur<=latest:
        end=min(cur+chunk-1,latest)
        try:
            logs=rpc(url,"eth_getLogs",[{"fromBlock":hex(cur),"toBlock":hex(end),
                "address":d["manager"],"topics":[V4_INITIALIZE_TOPIC]}])
        except Exception as e:
            if chunk<=64: raise RuntimeError(f"v4 Initialize getLogs {cur}-{end}: {e}") from e
            chunk=max(64,chunk//2); continue
        rows.extend(decode_v4_initialized(x,d) for x in logs)
        scanned+=end-cur+1; cur=end+1
    return rows,{"latest_block":latest,"start_block":scan_start,"blocks_scanned":scanned,
        "pool_initialized_logs":len(rows),"final_chunk_size":chunk}

def candidate_v4_pool_intersections(pools,candidates):
    by_address={}
    for c in candidates:
        by_address.setdefault((int(c["chain_id"]),addr(c["token_address"])),[]).append(c)
    rows=[]
    for p in pools:
        for side in ("token0","token1"):
            for c in by_address.get((int(p["chain_id"]),addr(p[side])),[]):
                rows.append({**p,"matched_token_side":side,"matched_token_address":p[side],
                    "candidate_aster_base_asset":c["aster_base_asset"],"candidate_symbol":c.get("candidate_symbol",""),
                    "candidate_name":c.get("candidate_name",""),"candidate_canonical_asset_id":c.get("canonical_asset_id_candidate",""),
                    "candidate_source_url":c.get("source_url",""),
                    "identity_approval_status":"UNAPPROVED_SYMBOL_ONLY_CANDIDATE","approved_for_matching":False})
    return sorted(rows,key=lambda x:(x["chain_id"],x["pool_id"],x["candidate_aster_base_asset"]))

def reconcile_v4_state(url,p,d):
    if rpc(url,"eth_getCode",[d["manager"],"latest"]) in ("0x",None): raise ValueError("PoolManager has no bytecode")
    if rpc(url,"eth_getCode",[d["state_view"],"latest"]) in ("0x",None): raise ValueError("StateView has no bytecode")
    arg=p["pool_id"][2:].rjust(64,"0")
    slot=rpc_call(url,d["state_view"],"0xc815641c",arg)
    liquidity=word(rpc_call(url,d["state_view"],"0xfa6793d5",arg))
    t0=p["token0"]; t1=p["token1"]
    dec0=18 if t0=="0x"+"0"*40 else word(rpc_call(url,t0,"0x313ce567"))
    dec1=18 if t1=="0x"+"0"*40 else word(rpc_call(url,t1,"0x313ce567"))
    return {"chain":p["chain"],"chain_id":p["chain_id"],"protocol":"uniswap-v4","manager":d["manager"],
        "state_view":d["state_view"],"pool_id":p["pool_id"],"token0":t0,"token1":t1,
        "fee_tier_initialized":p["fee_tier"],"tick_spacing":p["tick_spacing"],"hooks":p["hooks"],
        "rpc_sqrt_price_x96":str(word(slot,0)),"rpc_tick":signed_word(slot,1,24),
        "rpc_protocol_fee":word(slot,2),"rpc_lp_fee":word(slot,3),"rpc_active_liquidity":str(liquidity),
        "rpc_token0_decimals":dec0,"rpc_token1_decimals":dec1,
        "reconciliation_status":"RPC_V4_POOL_STATE_VERIFIED","fee_usd":"","fee_apr_verified_pct":"",
        "fee_status":"STATE_ONLY_NO_HISTORICAL_SWAP_FEE_RECONCILIATION"}

def scan_swaps(url,pool,fee,protocol_fee,start,latest,chunk,swap_topic,protocol_mode):
    gross0=gross1=lp0=lp1=count=parts=0; cur=start; active_chunk=chunk
    while cur<=latest:
        end=min(cur+active_chunk-1,latest)
        try:
            logs=rpc(url,"eth_getLogs",[{"fromBlock":hex(cur),"toBlock":hex(end),
                 "address":pool,"topics":[swap_topic]}])
        except Exception as e:
            if active_chunk<=64: raise RuntimeError(f"Swap getLogs failed at {cur}-{end}: {e}") from e
            active_chunk=max(64,active_chunk//2)
            continue
        for log in logs:
            a0=word(log["data"],0); a1=word(log["data"],1)
            if a0>=2**255: a0-=2**256
            if a1>=2**255: a1-=2**256
            if a0>0:
                gross=(a0*fee+FEE_DENOMINATOR-1)//FEE_DENOMINATOR
                gross0+=gross
                if protocol_mode=="uniswap_v3_divisor_latest":
                    div=protocol_fee&15; lp0+=gross-(gross//div if div else 0)
            elif a1>0:
                gross=(a1*fee+FEE_DENOMINATOR-1)//FEE_DENOMINATOR
                gross1+=gross
                if protocol_mode=="uniswap_v3_divisor_latest":
                    div=(protocol_fee>>4)&15; lp1+=gross-(gross//div if div else 0)
            count+=1
        parts+=1; cur=end+1
    return count,gross0,gross1,lp0,lp1,parts

def fee_window_start(deployment_start,created_block,latest,window_blocks):
    if window_blocks<=0: raise ValueError("fee window must be positive")
    return max(int(deployment_start),int(created_block),int(latest)-int(window_blocks)+1)

def reconcile(url,p,d,latest,sg,sgurl,fee_window_blocks=10000):
    a=p["pool_address"]
    if rpc(url,"eth_getCode",[a,"latest"]) in ("0x",None): raise ValueError("pool has no bytecode")
    factory="0x"+rpc_call(url,a,"0xc45a0155")[-40:].lower()
    t0="0x"+rpc_call(url,a,"0x0dfe1681")[-40:].lower()
    t1="0x"+rpc_call(url,a,"0xd21220a7")[-40:].lower()
    fee=word(rpc_call(url,a,"0xddca3f43"))
    liq=word(rpc_call(url,a,"0x1a686502"))
    slot=rpc_call(url,a,"0x3850c7bd"); sqrtp=word(slot,0); tick=signed_word(slot,1,24)
    fp=word(slot,5)&255
    fg0=word(rpc_call(url,a,"0xf3058399")); fg1=word(rpc_call(url,a,"0x46141319"))
    dec0=word(rpc_call(url,t0,"0x313ce567")); dec1=word(rpc_call(url,t1,"0x313ce567"))
    bal0=word(rpc_call(url,t0,"0x70a08231",a[2:].rjust(64,"0")))
    bal1=word(rpc_call(url,t1,"0x70a08231",a[2:].rjust(64,"0")))
    if factory!=d["factory"]: raise ValueError("pool factory() mismatch")
    if (t0,t1)!=(p["token0"],p["token1"]): raise ValueError("pool token addresses mismatch")
    if fee!=int(p["fee_tier"]): raise ValueError("pool fee tier mismatch")
    fee_start=fee_window_start(d["deployment_block"],p["created_block"],latest,fee_window_blocks)
    count,g0,g1,f0,f1,parts=scan_swaps(url,a,fee,fp,fee_start,latest,d["max_log_range"],d.get("swap_topic",SWAP_TOPIC),d.get("protocol_fee_mode","unknown"))
    out={"chain":p["chain"],"protocol":p["protocol"],"pool_address":a,"factory_verified":True,
      "rpc_token0":t0,"rpc_token1":t1,"rpc_fee_tier":fee,"rpc_active_liquidity":str(liq),
      "rpc_sqrt_price_x96":str(sqrtp),"rpc_tick":tick,"rpc_fee_protocol_packed":fp,
      "rpc_fee_growth_global0_x128":str(fg0),"rpc_fee_growth_global1_x128":str(fg1),
      "rpc_token0_decimals":dec0,"rpc_token1_decimals":dec1,
      "rpc_token0_balance_raw":str(bal0),"rpc_token1_balance_raw":str(bal1),
      "rpc_token0_balance_units":str(Decimal(bal0)/(Decimal(10)**dec0)),
      "rpc_token1_balance_units":str(Decimal(bal1)/(Decimal(10)**dec1)),
      "onchain_swap_count":count,"onchain_gross_fee_token0_raw":str(g0),"onchain_gross_fee_token1_raw":str(g1),
      "onchain_lp_fee_token0_raw":str(f0) if d.get("protocol_fee_mode")=="uniswap_v3_divisor_latest" else "",
      "onchain_lp_fee_token1_raw":str(f1) if d.get("protocol_fee_mode")=="uniswap_v3_divisor_latest" else "",
      "swap_log_chunks":parts,"swap_fee_window_start_block":fee_start,"swap_fee_window_end_block":latest,"swap_fee_window_blocks":latest-fee_start+1,"swap_fee_window_scope":"RECENT_BLOCK_WINDOW_NOT_LIFETIME","fee_usd":"","fee_apr_verified_pct":"",
      "fee_method":"Swap event input deltas × pool fee tier; LP split only when deployment protocol_fee_mode is explicitly supported",
      "fee_reconciliation_status":"GROSS_TOKEN_FEES_ONLY_PROTOCOL_SPLIT_UNVERIFIED" if d.get("protocol_fee_mode")!="uniswap_v3_divisor_latest" else "LP_FEE_ESTIMATE_USES_LATEST_PROTOCOL_SETTING_HISTORICAL_REPLAY_REQUIRED",
      "reconciliation_status":"RPC_POOL_CONTRACT_VERIFIED"}
    if sg:
        sg0=str((sg.get("token0") or {}).get("id","")).lower()
        sg1=str((sg.get("token1") or {}).get("id","")).lower()
        sl=str(sg.get("liquidity",""))
        out.update({"subgraph_match":True,"subgraph_token_order_matches_rpc":(sg0,sg1)==(t0,t1),
          "subgraph_fee_tier_matches_rpc":str(sg.get("feeTier",""))==str(fee),
          "subgraph_liquidity":sl,"subgraph_liquidity_matches_rpc":sl==str(liq),
          "subgraph_tvl_usd":sg.get("totalValueLockedUSD",""),
          "subgraph_tvl_token0":sg.get("totalValueLockedToken0",""),
          "subgraph_tvl_token1":sg.get("totalValueLockedToken1","")})
        if sgurl:
            try: out.update(subgraph_days(sgurl,a))
            except Exception as e: out["subgraph_daily_fee_error"]=str(e)
    else:
        out.update({"subgraph_match":False,"subgraph_token_order_matches_rpc":"",
          "subgraph_fee_tier_matches_rpc":"","subgraph_liquidity_matches_rpc":""})
    return out

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--config",default="deployments.json")
    ap.add_argument("--identity-registry",default="asset_identity_registry.json")
    ap.add_argument("--output",default="output/multichain")
    ap.add_argument("--strict",action="store_true")
    ap.add_argument("--max-pools-per-deployment",type=int,default=0,help="test-only cap")
    ap.add_argument("--allow-public-rpc",action="store_true",help="use documented shared public RPC endpoints only when a repository secret is absent")
    ap.add_argument("--recent-block-window",type=int,default=0,help="scan only this many most-recent blocks; always marks coverage partial")
    ap.add_argument("--fee-window-blocks",type=int,default=10000,help="maximum recent blocks used for pool swap-fee estimates; not lifetime fees")
    a=ap.parse_args()
    try:
        ds=validate_deployments(load(a.config)); registry=validate_registry(load(a.identity_registry))
        aster=request_json("https://fapi.asterdex.com/fapi/v3/exchangeInfo")
        bases={str(x.get("baseAsset","")).upper() for x in aster.get("symbols",[])
               if x.get("status")=="TRADING" and x.get("contractType")=="PERPETUAL"}
        cg_url=os.getenv("COINGECKO_COINS_LIST_URL","https://api.coingecko.com/api/v3/coins/list?include_platform=true")
        cg_key=os.getenv("COINGECKO_DEMO_API_KEY","").strip()
        try:
            cg_headers={"x-cg-demo-api-key":cg_key} if cg_key else {}
            cg_coins=request_json(cg_url,headers=cg_headers)
            if not isinstance(cg_coins,list): raise ValueError("CoinGecko coins/list response is not a list")
            identity_suggestions=identity_candidate_rows(bases,cg_coins)
            identity_source_status={"status":"OK","coin_rows":len(cg_coins),"candidate_rows":len(identity_suggestions),"url":cg_url}
        except Exception as e:
            identity_suggestions=[]
            identity_source_status={"status":"ERROR","url":cg_url,"error":str(e)}
        rpc_by_chain={}
        for d in ds:
            u,source=resolve_rpc(d,a.allow_public_rpc)
            if u: rpc_by_chain.setdefault(d["chain_id"],(u,d))
        approved=[]; checks=[]
        for m in registry:
            pair=rpc_by_chain.get(m["chain_id"])
            if not pair:
                checks.append({"chain":m["chain"],"base_asset":m["aster_base_asset"],"token_address":m["token_address"],"status":"RPC_NOT_CONFIGURED"}); continue
            u,d=pair
            try:
                if hx(rpc(u,"eth_chainId",[]))!=m["chain_id"]: raise ValueError("RPC chain ID mismatch")
                meta=token_meta(u,m["token_address"])
                if meta["decimals"]!=m["expected_decimals"]: raise ValueError("on-chain decimals mismatch")
                if m.get("expected_symbol") and meta["symbol"].upper()!=str(m["expected_symbol"]).upper():
                    raise ValueError("on-chain symbol mismatch")
                approved.append({**m,"onchain_symbol":meta["symbol"],"onchain_decimals":meta["decimals"]})
                checks.append({"chain":m["chain"],"base_asset":m["aster_base_asset"],"token_address":m["token_address"],
                               "onchain_symbol":meta["symbol"],"onchain_decimals":meta["decimals"],"status":"RPC_METADATA_VERIFIED"})
            except Exception as e:
                checks.append({"chain":m["chain"],"base_asset":m["aster_base_asset"],"token_address":m["token_address"],"status":"FAILED","error":str(e)})
        address_map={(m["chain_id"],m["token_address"]):m for m in approved}
        allp=[]; cover=[]; candidates=[]; reconciled=[]; missing=[]; scan_context={}; v4_pools=[]; v4_context={}
        for d in ds:
            u,rpc_source=resolve_rpc(d,a.allow_public_rpc)
            if not u:
                missing.append(d["rpc_env"]); cover.append({"chain":d["chain"],"protocol":d["protocol"],"status":"RPC_NOT_CONFIGURED","rpc_source":"unavailable"}); continue
            try:
                latest_hint=hx(rpc(u,"eth_blockNumber",[]))
                recent_window=int(d.get("recent_block_window",a.recent_block_window))
                start_override=max(d["deployment_block"],latest_hint-recent_window+1) if recent_window>0 else None
                if d["kind"]=="uniswap_v4_pool_manager":
                    pools,meta=discover_v4(u,d,start_override)
                    if a.max_pools_per_deployment: pools=pools[:a.max_pools_per_deployment]
                    v4_pools.extend(pools)
                    v4_context[(d["chain_id"],d["protocol"])]={"url":u,"deployment":d,"latest":meta["latest_block"]}
                    cover.append({"chain":d["chain"],"chain_id":d["chain_id"],"protocol":d["protocol"],
                        "status":("RECENT_WINDOW_ONLY" if recent_window>0 else ("RPC_V4_INITIALIZATION_SCAN_COMPLETE" if not a.max_pools_per_deployment else "TEST_CAPPED")),
                        "rpc_source":rpc_source,"requested_recent_block_window":recent_window or None,**meta})
                    continue
                pools,meta=discover(u,d,start_override)
            except Exception as e:
                cover.append({"chain":d["chain"],"chain_id":d["chain_id"],"protocol":d["protocol"],
                    "status":"RPC_SCAN_FAILED","rpc_source":rpc_source,"error":str(e),
                    "requested_recent_block_window":int(d.get("recent_block_window",a.recent_block_window)) or None})
                continue
            if a.max_pools_per_deployment: pools=pools[:a.max_pools_per_deployment]
            sgurl=os.getenv(d.get("subgraph_env",""),"").strip() if d.get("subgraph_env") else ""
            srows=[]; sstatus={"status":"NOT_CONFIGURED"}
            if sgurl:
                try: srows,sstatus=subgraph_pools(sgurl)
                except Exception as e: sstatus={"status":"ERROR","error":str(e)}
            smap={str(x.get("id","")).lower():x for x in srows}; local=[]
            scan_context[(d["chain_id"],d["protocol"])]={"url":u,"deployment":d,"latest":meta["latest_block"],"subgraph_map":smap,"subgraph_url":sgurl}
            for p in pools:
                sg=smap.get(p["pool_address"]); p["subgraph_match"]=bool(sg)
                if sg:
                    p["subgraph_liquidity"]=str(sg.get("liquidity",""))
                    p["subgraph_tvl_usd"]=str(sg.get("totalValueLockedUSD",""))
                allp.append(p)
                for side in ("token0","token1"):
                    m=address_map.get((d["chain_id"],p[side]))
                    if m and m["aster_base_asset"] in bases:
                        x={**p,"matched_aster_base_asset":m["aster_base_asset"],
                           "matched_token_address":p[side],"canonical_asset_id":m["canonical_asset_id"],
                           "identity_source_url":m["source_url"],"identity_verified_at":m["verified_at"]}
                        candidates.append(x); local.append(x)
            cover.append({"chain":d["chain"],"chain_id":d["chain_id"],"protocol":d["protocol"],
              "status":("RECENT_WINDOW_ONLY" if int(d.get("recent_block_window",a.recent_block_window))>0 else ("RPC_FACTORY_SCAN_COMPLETE" if not a.max_pools_per_deployment else "TEST_CAPPED")),
              "rpc_source":rpc_source,"requested_recent_block_window":int(d.get("recent_block_window",a.recent_block_window)) or None,
              **meta,"subgraph":sstatus})
            for p in {x["pool_address"]:x for x in local}.values():
                try: reconciled.append(reconcile(u,p,d,meta["latest_block"],smap.get(p["pool_address"]),sgurl,a.fee_window_blocks))
                except Exception as e:
                    reconciled.append({"chain":d["chain"],"protocol":d["protocol"],"pool_address":p["pool_address"],
                                       "reconciliation_status":"FAILED","error":str(e)})
        candidate_pool_rows=candidate_pool_intersections(allp,identity_suggestions)
        candidate_token_keys=sorted({(int(x["chain_id"]),x["matched_token_address"]) for x in candidate_pool_rows})
        candidate_checks=[]
        for chain_id,token_address in candidate_token_keys:
            ctx=next((v for (cid,_),v in scan_context.items() if cid==chain_id),None)
            matching=[x for x in candidate_pool_rows if int(x["chain_id"])==chain_id and x["matched_token_address"]==token_address]
            check={"chain_id":chain_id,"token_address":token_address,
                   "candidate_aster_assets":sorted({x["candidate_aster_base_asset"] for x in matching}),
                   "candidate_symbols":sorted({x["candidate_symbol"] for x in matching}),
                   "identity_approval_status":"UNAPPROVED_SYMBOL_ONLY_CANDIDATE"}
            try:
                if not ctx: raise RuntimeError("no successful RPC deployment on candidate chain")
                if hx(rpc(ctx["url"],"eth_chainId",[]))!=chain_id: raise RuntimeError("RPC chain ID mismatch")
                meta=token_meta(ctx["url"],token_address)
                expected=set(check["candidate_symbols"])
                check.update({"onchain_name":meta["name"],"onchain_symbol":meta["symbol"],"onchain_decimals":meta["decimals"],
                    "candidate_symbol_matches_onchain":meta["symbol"].upper() in expected,
                    "candidate_name_matches_onchain":meta["name"].strip().casefold() in {x.casefold() for x in {y["candidate_name"] for y in matching}},
                    "status":"RPC_METADATA_VERIFIED_CANDIDATE_ONLY"})
            except Exception as e:
                check.update({"status":"RPC_METADATA_CHECK_FAILED","error":str(e)})
            candidate_checks.append(check)
        candidate_pool_reconciliations=[]
        candidate_pool_groups={}
        for x in candidate_pool_rows:
            candidate_pool_groups.setdefault((int(x["chain_id"]),x["protocol"],x["pool_address"]),[]).append(x)
        for key,matching in candidate_pool_groups.items():
            ctx=scan_context.get((key[0],key[1]))
            if not ctx: continue
            p=next(x for x in allp if int(x["chain_id"])==key[0] and x["protocol"]==key[1] and x["pool_address"]==key[2])
            try:
                row=reconcile(ctx["url"],p,ctx["deployment"],ctx["latest"],
                    ctx["subgraph_map"].get(key[2]),ctx["subgraph_url"],a.fee_window_blocks)
                row.update({"identity_approval_status":"UNAPPROVED_SYMBOL_ONLY_CANDIDATE",
                    "candidate_aster_assets":sorted({x["candidate_aster_base_asset"] for x in matching}),
                    "candidate_canonical_asset_ids":sorted({x["candidate_canonical_asset_id"] for x in matching}),
                    "eligible_for_approved_aster_ranking":False})
            except Exception as e:
                row={"chain":p["chain"],"protocol":p["protocol"],"pool_address":p["pool_address"],
                    "reconciliation_status":"FAILED","error":str(e),
                    "identity_approval_status":"UNAPPROVED_SYMBOL_ONLY_CANDIDATE",
                    "eligible_for_approved_aster_ranking":False}
            candidate_pool_reconciliations.append(row)
        v4_candidate_rows=candidate_v4_pool_intersections(v4_pools,identity_suggestions)
        v4_candidate_token_keys=sorted({(int(x["chain_id"]),x["matched_token_address"]) for x in v4_candidate_rows})
        v4_candidate_checks=[]
        for chain_id,token_address in v4_candidate_token_keys:
            ctx=next((v for (cid,_),v in v4_context.items() if cid==chain_id),None)
            matching=[x for x in v4_candidate_rows if int(x["chain_id"])==chain_id and x["matched_token_address"]==token_address]
            check={"chain_id":chain_id,"token_address":token_address,
                "candidate_aster_assets":sorted({x["candidate_aster_base_asset"] for x in matching}),
                "candidate_symbols":sorted({x["candidate_symbol"] for x in matching}),
                "identity_approval_status":"UNAPPROVED_SYMBOL_ONLY_CANDIDATE"}
            try:
                if not ctx: raise RuntimeError("no successful v4 RPC deployment on candidate chain")
                if hx(rpc(ctx["url"],"eth_chainId",[]))!=chain_id: raise RuntimeError("RPC chain ID mismatch")
                meta=token_meta(ctx["url"],token_address)
                check.update({"onchain_name":meta["name"],"onchain_symbol":meta["symbol"],"onchain_decimals":meta["decimals"],
                    "candidate_symbol_matches_onchain":meta["symbol"].upper() in set(check["candidate_symbols"]),
                    "status":"RPC_METADATA_VERIFIED_CANDIDATE_ONLY"})
            except Exception as e: check.update({"status":"RPC_METADATA_CHECK_FAILED","error":str(e)})
            v4_candidate_checks.append(check)
        v4_candidate_state=[]
        v4_candidate_groups={}
        for x in v4_candidate_rows:
            v4_candidate_groups.setdefault((int(x["chain_id"]),x["pool_id"]),[]).append(x)
        for key,matching in v4_candidate_groups.items():
            ctx=v4_context.get((key[0],"uniswap-v4"))
            if not ctx: continue
            p=next(x for x in v4_pools if int(x["chain_id"])==key[0] and x["pool_id"]==key[1])
            try:
                row=reconcile_v4_state(ctx["url"],p,ctx["deployment"])
                row.update({"identity_approval_status":"UNAPPROVED_SYMBOL_ONLY_CANDIDATE",
                    "candidate_aster_assets":sorted({x["candidate_aster_base_asset"] for x in matching}),
                    "eligible_for_approved_aster_ranking":False})
            except Exception as e:
                row={"chain":p["chain"],"pool_id":p["pool_id"],"reconciliation_status":"FAILED","error":str(e),
                    "identity_approval_status":"UNAPPROVED_SYMBOL_ONLY_CANDIDATE","eligible_for_approved_aster_ranking":False}
            v4_candidate_state.append(row)
        out=Path(a.output); out.mkdir(parents=True,exist_ok=True)
        dump(out/"factory_pools.json",allp); dump(out/"pool_reconciliation.json",reconciled)
        dump(out/"identity_candidate_rpc_checks.json",candidate_checks)
        dump(out/"identity_candidate_pool_reconciliation.json",candidate_pool_reconciliations)
        dump(out/"uniswap_v4_pools.json",v4_pools)
        dump(out/"uniswap_v4_candidate_token_rpc_checks.json",v4_candidate_checks)
        dump(out/"uniswap_v4_candidate_pool_state.json",v4_candidate_state)
        csvout(out/"uniswap_v4_candidate_pool_intersections.csv",v4_candidate_rows,
          ["chain","chain_id","manager","pool_id","token0","token1","fee_tier","tick_spacing","hooks",
           "created_block","matched_token_side","matched_token_address","candidate_aster_base_asset",
           "candidate_symbol","candidate_name","candidate_canonical_asset_id","identity_approval_status","approved_for_matching"])
        csvout(out/"identity_candidate_pool_intersections.csv",candidate_pool_rows,
          ["chain","chain_id","protocol","factory","pool_address","token0","token1","fee_tier","tick_spacing",
           "created_block","matched_token_side","candidate_aster_base_asset","candidate_symbol","candidate_name",
           "candidate_canonical_asset_id","candidate_source_url","identity_approval_status","approved_for_matching"])
        dump(out/"deployment_coverage.json",cover); dump(out/"identity_verification.json",checks)
        dump(out/"identity_candidate_source.json",identity_source_status)
        csvout(out/"identity_candidates.csv",identity_suggestions,["aster_base_asset","chain","chain_id","token_address","canonical_asset_id_candidate","candidate_name","candidate_symbol","source_url","status","approved_for_matching"])
        fields=["chain","chain_id","protocol","factory","pool_address","token0","token1","fee_tier","tick_spacing",
          "created_block","matched_aster_base_asset","matched_token_address","canonical_asset_id","identity_source_url",
          "identity_verified_at","subgraph_match"]
        csvout(out/"aster_pool_intersections.csv",candidates,fields)
        partial=bool(missing or a.max_pools_per_deployment or any(int(d.get("recent_block_window",a.recent_block_window))>0 for d in ds) or any(x["status"] not in ("RPC_FACTORY_SCAN_COMPLETE","RPC_V4_INITIALIZATION_SCAN_COMPLETE") for x in cover))
        summary={"generated_at":now(),"read_only":True,"aster_live_unique_base_assets":len(bases),
          "identity_registry_entries":len(registry),"identity_mappings_rpc_verified":len(approved),
          "identity_candidate_suggestions":len(identity_suggestions),
          "identity_candidate_pool_intersections":len(candidate_pool_rows),
          "identity_candidate_unique_pools":len(candidate_pool_groups),
          "candidate_identity_rpc_checks_attempted":len(candidate_checks),
          "candidate_identity_rpc_checks_passed":sum(x["status"]=="RPC_METADATA_VERIFIED_CANDIDATE_ONLY" for x in candidate_checks),
          "candidate_pool_reconciliations_attempted":len(candidate_pool_reconciliations),
          "candidate_pool_reconciliations_passed":sum(x.get("reconciliation_status")=="RPC_POOL_CONTRACT_VERIFIED" for x in candidate_pool_reconciliations),"identity_candidate_source_status":identity_source_status["status"],
          "identity_mapping_failures":sum(x["status"]=="FAILED" for x in checks),
          "unmapped_aster_assets":sorted(bases-{m["aster_base_asset"] for m in approved}),
          "deployments_configured":len(ds),
          "uniswap_v4_deployments_configured":sum(d["kind"]=="uniswap_v4_pool_manager" for d in ds),
          "uniswap_v4_pools_discovered":len(v4_pools),
          "uniswap_v4_candidate_pool_intersections":len(v4_candidate_rows),
          "uniswap_v4_candidate_unique_pools":len(v4_candidate_groups),
          "uniswap_v4_candidate_token_checks_passed":sum(x["status"]=="RPC_METADATA_VERIFIED_CANDIDATE_ONLY" for x in v4_candidate_checks),
          "uniswap_v4_candidate_pool_state_reads_passed":sum(x.get("reconciliation_status")=="RPC_V4_POOL_STATE_VERIFIED" for x in v4_candidate_state),"deployments_rpc_scanned":sum(x["status"] in ("RPC_FACTORY_SCAN_COMPLETE","RPC_V4_INITIALIZATION_SCAN_COMPLETE","TEST_CAPPED","RECENT_WINDOW_ONLY") for x in cover),
          "public_rpc_fallback_deployments":sum(x.get("rpc_source")=="public_shared_fallback" for x in cover),
          "recent_block_window":a.recent_block_window or None,
          "fee_window_blocks":a.fee_window_blocks,
          "factory_pools_discovered":len(allp),"exact_address_aster_pool_intersections":len(candidates),
          "pool_reconciliations_attempted":len(reconciled),
          "pool_reconciliations_passed":sum(x.get("reconciliation_status")=="RPC_POOL_CONTRACT_VERIFIED" for x in reconciled),
          "pool_reconciliations_failed":sum(x.get("reconciliation_status")=="FAILED" for x in reconciled),
          "missing_rpc_environment_variables":sorted(set(missing)),
          "coverage_status":"PARTIAL_NOT_EXHAUSTIVE" if partial else "FACTORY_LOG_SCAN_COMPLETE_FOR_CONFIGURED_DEPLOYMENTS",
          "fee_status":"ONCHAIN_TOKEN_UNIT_FEES_PLUS_SUBGRAPH_DAILY_FEE_APR_WHERE_AVAILABLE_NOT_FULLY_RECONCILED_USD",
          "limitations":[
            "Configured Uniswap v3, PancakeSwap v3 and Uniswap v4 adapters are included; Aerodrome Slipstream and other custom protocols still need protocol-specific adapters.",
            "Coverage is only for configured deployments from configured start blocks through the sampled latest block; recent-window mode is explicitly partial.",
            "Shared public RPC endpoints are rate-limited and are not assumed to provide archival guarantees; provider errors or pruned history must remain visible.",
            "Subgraphs are optional independent indexes and must be schema/currentness checked.",
            "Asset identity requires explicit human approval; RPC verifies bytecode, chain and decimals, not economic identity.",
            "Candidate pool intersections and their metrics are quarantined review leads, never approved Aster intersections or ranking inputs.",
            "Historical on-chain fee sums use the latest feeProtocol setting; historical protocol fee changes are not replayed.",
            "Subgraph daily fee APR is not independently reconciled to historical token prices and on-chain fee units.",
            "Current active liquidity is a point-in-time state, not time-weighted liquidity or complete TVL.",
            "Uniswap v4 candidate pool state reads verify StateView slot0 and active liquidity only; v4 historical swap-fee attribution is not implemented."
          ]}
        dump(out/"pipeline_manifest.json",{"summary":summary,"deployment_coverage":cover})
        print(json.dumps(summary,indent=2,sort_keys=True))
        if a.strict and summary["coverage_status"]!="FACTORY_LOG_SCAN_COMPLETE_FOR_CONFIGURED_DEPLOYMENTS": return 2
        return 0
    except Exception as e:
        print(f"MULTICHAIN_SCAN_FAILED: {e}",file=sys.stderr); return 1

if __name__=="__main__": raise SystemExit(main())
