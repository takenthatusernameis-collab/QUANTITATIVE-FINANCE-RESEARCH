#!/usr/bin/env python3
"""Read-only Aster perpetual / concentrated-liquidity candidate scanner.

Uses exact contract-address intersections. It deliberately does not infer token
identity from symbols and never signs transactions or interacts with wallets.
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import hashlib
import json
import os
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

ASTER_EXCHANGE_INFO = "https://fapi.asterdex.com/fapi/v3/exchangeInfo"
DEFILLAMA_FREE_POOLS = "https://yields.llama.fi/pools"
DEFILLAMA_PRO_POOLS = "https://pro-api.llama.fi/yields/v1/pools"
USER_AGENT = "QFR-Aster-Revert-Research/1.0"


def utc_now() -> str:
    return dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat()


def fetch_json(url: str, *, headers: dict[str, str] | None = None,
               timeout: int = 30, attempts: int = 4) -> tuple[Any, dict[str, Any]]:
    """Fetch JSON with bounded retries; return payload and transport metadata."""
    request_headers = {"User-Agent": USER_AGENT, "Accept": "application/json"}
    request_headers.update(headers or {})
    last_error: Exception | None = None
    for attempt in range(1, attempts + 1):
        request = urllib.request.Request(url, headers=request_headers)
        try:
            with urllib.request.urlopen(request, timeout=timeout) as response:
                raw = response.read()
                payload = json.loads(raw.decode("utf-8"))
                return payload, {
                    "url": url, "http_status": response.status,
                    "retrieved_at": utc_now(),
                    "sha256": hashlib.sha256(raw).hexdigest(),
                    "bytes": len(raw), "attempt": attempt,
                }
        except urllib.error.HTTPError as exc:
            last_error = exc
            if exc.code not in (408, 425, 429, 500, 502, 503, 504) or attempt == attempts:
                raise RuntimeError(f"HTTP {exc.code} fetching {url}") from exc
            retry_after = exc.headers.get("Retry-After")
            delay = min(float(retry_after), 30.0) if retry_after and retry_after.isdigit() else min(2 ** (attempt - 1), 8)
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError) as exc:
            last_error = exc
            if attempt == attempts:
                break
            delay = min(2 ** (attempt - 1), 8)
        time.sleep(delay)
    raise RuntimeError(f"Failed to fetch {url} after {attempts} attempts: {last_error}")


def load_json(path: Path) -> Any:
    with path.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def parse_aster_contracts(payload: Any) -> list[dict[str, Any]]:
    if not isinstance(payload, dict) or not isinstance(payload.get("symbols"), list):
        raise ValueError("Aster exchangeInfo response missing symbols[]")
    contracts = []
    for item in payload["symbols"]:
        if not isinstance(item, dict):
            continue
        symbol = str(item.get("symbol", ""))
        if not symbol or symbol.upper().startswith("TEST"):
            continue
        if item.get("status") != "TRADING" or item.get("contractType") != "PERPETUAL":
            continue
        base = str(item.get("baseAsset", "")).upper()
        quote = str(item.get("quoteAsset", "")).upper()
        if not base:
            continue
        contracts.append({
            "symbol": symbol, "base_asset": base, "quote_asset": quote,
            "contract_type": item.get("contractType"), "status": item.get("status"),
            "onboard_date": item.get("onboardDate"),
            "delivery_date": item.get("deliveryDate"),
        })
    return sorted(contracts, key=lambda row: row["symbol"])


def validate_mappings(payload: Any) -> list[dict[str, str]]:
    if not isinstance(payload, dict) or payload.get("version") != 1 or not isinstance(payload.get("mappings"), list):
        raise ValueError("token mapping file must have version=1 and mappings[]")
    result = []
    seen: set[tuple[str, str]] = set()
    for row in payload["mappings"]:
        if not isinstance(row, dict):
            raise ValueError("mapping rows must be objects")
        base = str(row.get("base_asset", "")).upper()
        chain = str(row.get("chain", "")).lower()
        address = str(row.get("token_address", "")).lower()
        source_url = str(row.get("source_url", ""))
        verified_at = str(row.get("verified_at", ""))
        chain_id = str(row.get("chain_id", ""))
        decimals = row.get("decimals")
        if not base or not chain or not address.startswith("0x") or len(address) != 42:
            raise ValueError(f"invalid token mapping: {row}")
        if (not source_url.startswith("https://") or not verified_at or
                not chain_id.isdigit() or not isinstance(decimals, int) or not 0 <= decimals <= 36):
            raise ValueError(f"mapping {base}/{chain} needs chain_id, decimals, https source_url and verified_at")
        key = (base, chain)
        if key in seen:
            raise ValueError(f"duplicate mapping for {base} on {chain}")
        seen.add(key)
        result.append({
            "base_asset": base, "chain": chain, "chain_id": chain_id,
            "token_address": address, "decimals": str(decimals),
            "source_url": source_url, "verified_at": verified_at,
        })
    return result


def extract_yield_rows(payload: Any) -> list[dict[str, Any]]:
    if not isinstance(payload, dict) or not isinstance(payload.get("data"), list):
        raise ValueError("DefiLlama yields response missing data[]")
    return [row for row in payload["data"] if isinstance(row, dict)]


def intersect_pools(contracts: list[dict[str, Any]], pools: list[dict[str, Any]],
                    mappings: list[dict[str, str]], allowed_projects: set[str]) -> list[dict[str, Any]]:
    contract_by_base: dict[str, list[dict[str, Any]]] = {}
    for contract in contracts:
        contract_by_base.setdefault(contract["base_asset"], []).append(contract)
    mapping_by_address: dict[str, list[dict[str, str]]] = {}
    for mapping in mappings:
        mapping_by_address.setdefault(mapping["token_address"], []).append(mapping)

    matches: list[dict[str, Any]] = []
    seen: set[tuple[str, str, str]] = set()
    for pool in pools:
        project = str(pool.get("project", "")).lower()
        if project not in allowed_projects:
            continue
        underlying = pool.get("underlyingTokens") or []
        if not isinstance(underlying, list):
            continue
        matched_mappings = []
        for address in underlying:
            if isinstance(address, str):
                matched_mappings.extend(mapping_by_address.get(address.lower(), []))
        for mapping in matched_mappings:
            for contract in contract_by_base.get(mapping["base_asset"], []):
                pool_id = str(pool.get("pool", ""))
                if not pool_id:
                    continue
                identity = (pool_id, contract["symbol"], mapping["chain"])
                if identity in seen:
                    continue
                seen.add(identity)
                pool_address = pool_id.split("-", 1)[0].lower() if pool_id.lower().startswith("0x") and len(pool_id.split("-", 1)[0]) == 42 else ""
                matches.append({
                    "aster_symbol": contract["symbol"],
                    "aster_base_asset": contract["base_asset"],
                    "aster_quote_asset": contract["quote_asset"],
                    "chain": mapping["chain"], "chain_id": mapping["chain_id"],
                    "token_address": mapping["token_address"],
                    "token_decimals": mapping["decimals"],
                    "pool_id": pool_id, "pool_address": pool_address,
                    "protocol": project, "pool_symbol": pool.get("symbol", ""),
                    "pool_meta": pool.get("poolMeta", ""),
                    "tvl_usd": pool.get("tvlUsd"),
                    "reported_base_apy_pct": pool.get("apyBase"),
                    "reported_reward_apy_pct": pool.get("apyReward"),
                    "reported_total_apy_pct": pool.get("apy"),
                    "fee_apr_verified_pct": "",
                    "estimated_net_yield_pct": "",
                    "yield_status": "INDICATIVE_ONLY_NOT_INDEPENDENTLY_VERIFIED",
                    "pool_source": "DefiLlama yields API",
                    "token_mapping_source": mapping["source_url"],
                    "token_mapping_verified_at": mapping["verified_at"],
                })

    def sort_key(row: dict[str, Any]) -> tuple[float, float]:
        try:
            apy = float(row["reported_base_apy_pct"])
        except (TypeError, ValueError):
            apy = float("-inf")
        try:
            tvl = float(row["tvl_usd"])
        except (TypeError, ValueError):
            tvl = float("-inf")
        return apy, tvl
    return sorted(matches, key=sort_key, reverse=True)


def write_csv(path: Path, rows: list[dict[str, Any]], fields: list[str]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def run(output: Path, mapping_path: Path, project_path: Path) -> dict[str, Any]:
    mappings = validate_mappings(load_json(mapping_path))
    project_config = load_json(project_path)
    projects = {str(value).lower() for value in project_config.get("clp_project_slugs", [])}
    if not projects:
        raise ValueError("clp_project_slugs must not be empty")

    aster_payload, aster_meta = fetch_json(ASTER_EXCHANGE_INFO)
    contracts = parse_aster_contracts(aster_payload)
    api_key = os.getenv("DEFILLAMA_API_KEY", "").strip()
    if api_key:
        llama_url, llama_headers, llama_mode = DEFILLAMA_PRO_POOLS, {"x-api-key": api_key}, "pro_api"
    else:
        llama_url, llama_headers, llama_mode = DEFILLAMA_FREE_POOLS, {}, "free_deprecated_endpoint"
    llama_payload, llama_meta = fetch_json(llama_url, headers=llama_headers)
    pools = extract_yield_rows(llama_payload)
    matches = intersect_pools(contracts, pools, mappings, projects)

    output.mkdir(parents=True, exist_ok=True)
    contract_fields = ["symbol", "base_asset", "quote_asset", "contract_type", "status", "onboard_date", "delivery_date"]
    pool_fields = [
        "aster_symbol", "aster_base_asset", "aster_quote_asset", "chain", "chain_id",
        "token_address", "token_decimals", "pool_id", "pool_address", "protocol",
        "pool_symbol", "pool_meta", "tvl_usd", "reported_base_apy_pct",
        "reported_reward_apy_pct", "reported_total_apy_pct", "fee_apr_verified_pct",
        "estimated_net_yield_pct", "yield_status", "pool_source",
        "token_mapping_source", "token_mapping_verified_at",
    ]
    write_csv(output / "aster_live_contracts.csv", contracts, contract_fields)
    write_csv(output / "pool_candidates.csv", matches, pool_fields)
    mapped_assets = sorted({m["base_asset"] for m in mappings})
    contract_assets = sorted({c["base_asset"] for c in contracts})
    manifest = {
        "generated_at": utc_now(),
        "scope": "Aster live perpetual contracts intersected with configured exact-address token mappings and DefiLlama-indexed candidate CLP pools",
        "read_only": True,
        "aster_contract_count": len(contracts),
        "aster_unique_base_assets": len(contract_assets),
        "mapped_aster_assets_present": sorted(set(mapped_assets) & set(contract_assets)),
        "unmapped_aster_assets": sorted(set(contract_assets) - set(mapped_assets)),
        "mapping_count": len(mappings),
        "defillama_pool_rows_received": len(pools),
        "configured_clp_project_slugs": sorted(projects),
        "candidate_match_rows": len(matches),
        "defillama_access_mode": llama_mode,
        "sources": {"aster_exchange_info": aster_meta, "defillama_yields": llama_meta},
        "coverage_status": "PARTIAL_CANDIDATE_DISCOVERY_NOT_EXHAUSTIVE",
        "fee_yield_status": "REPORTED_BASE_APY_IS_NOT_INDEPENDENTLY_VERIFIED_FEE_APR",
        "net_yield_status": "NOT_CALCULATED_REQUIRES_HEDGE_IL_GAS_AND_EXECUTION_COST_MODEL",
        "limitations": [
            "DefiLlama yields is an indexed subset, not an exhaustive registry of every CLP pool.",
            "Only manually verified exact token-address mappings are matched; symbol-only matching is prohibited.",
            "Reported apyBase is an indicative source metric, not independently reconciled realized fee APR.",
            "No estimated net yield is published until hedge costs, IL, gas, rebalancing and execution assumptions are independently modelled.",
            "No direct RPC/event-level reconciliation or Revert Auto-Exit capability check is performed in this phase.",
        ],
    }
    (output / "source_manifest.json").write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return manifest


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path("output"))
    parser.add_argument("--mappings", type=Path, default=Path("token_mappings.json"))
    parser.add_argument("--projects", type=Path, default=Path("source_config.json"))
    args = parser.parse_args()
    try:
        manifest = run(args.output, args.mappings, args.projects)
    except Exception as exc:
        print(f"SCAN_FAILED: {exc}", file=sys.stderr)
        return 1
    print(json.dumps(manifest, indent=2, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
