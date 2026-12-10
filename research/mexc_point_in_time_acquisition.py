#!/usr/bin/env python3
"""Read-only MEXC perpetual catalogue snapshots and historical data acquisition."""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import gzip
import hashlib
import json
import math
import os
import pathlib
import re
import shutil
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from email.utils import parsedate_to_datetime
from typing import Any

BASE_URL = "https://api.mexc.com"
USER_AGENT = "QFR-MEXC-Point-In-Time-Acquisition/1.0"
REQUEST_TIMEOUT_SECONDS = 20
MAX_RESPONSE_BYTES = 24 * 1024 * 1024
MAX_ATTEMPTS = 5  # Initial request plus four bounded retries.
MIN_REQUEST_INTERVAL_SECONDS = 1.5
KLINE_CHUNK_DAYS = 1800
KLINE_MAX_ROWS = 2000
FUNDING_PAGE_SIZE = 1000
MAX_FUNDING_PAGES_PER_SYMBOL = 500
MAX_ERROR_BODY_BYTES = 4096
MAX_FAILURE_CAPTURE_BYTES = 262144
STATE_LABELS = {0: "ENABLED", 1: "DELIVERY", 2: "COMPLETED", 3: "OFFLINE", 4: "PAUSE"}
FUTURE_TYPE_LABELS = {1: "PERPETUAL", 2: "DAILY"}
POSITION_OPEN_TYPE_LABELS = {1: "ISOLATED_ONLY", 2: "CROSS_ONLY", 3: "CROSS_AND_ISOLATED"}
KLINE_COLUMNS = ["time", "open", "high", "low", "close", "vol", "amount"]


class AcquisitionError(RuntimeError):
    """A source, schema, pagination or reconciliation invariant failed."""


class FatalAccessError(AcquisitionError):
    """Access/legal restriction: stop all requests and do not attempt a bypass."""


class RouteDisabledError(AcquisitionError):
    """An endpoint route exhausted bounded retries and has been disabled."""


def utc_now() -> dt.datetime:
    return dt.datetime.now(dt.timezone.utc).replace(microsecond=0)


def iso_utc(value: dt.datetime) -> str:
    return value.astimezone(dt.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def parse_utc(value: str, *, midnight_required: bool = False) -> dt.datetime:
    try:
        parsed = dt.datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise AcquisitionError(f"invalid ISO-8601 UTC timestamp: {value!r}") from exc
    if parsed.tzinfo is None or parsed.utcoffset() != dt.timedelta(0):
        raise AcquisitionError(f"timestamp must include an explicit UTC timezone: {value!r}")
    parsed = parsed.astimezone(dt.timezone.utc)
    if midnight_required and (parsed.hour or parsed.minute or parsed.second or parsed.microsecond):
        raise AcquisitionError(f"daily candle boundaries must be at 00:00:00 UTC: {value!r}")
    return parsed


def day_floor(value: dt.datetime) -> dt.datetime:
    value = value.astimezone(dt.timezone.utc)
    return value.replace(hour=0, minute=0, second=0, microsecond=0)


def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def file_sha256(path: pathlib.Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def write_json(path: pathlib.Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, sort_keys=True, ensure_ascii=False) + "\n", encoding="utf-8")


def as_int(value: Any, field: str) -> int:
    if isinstance(value, bool):
        raise AcquisitionError(f"{field}: boolean is not a valid integer")
    try:
        parsed = int(value)
    except (TypeError, ValueError, OverflowError) as exc:
        raise AcquisitionError(f"{field}: expected integer, got {value!r}") from exc
    return parsed


def as_finite_float(value: Any, field: str) -> float:
    if isinstance(value, bool):
        raise AcquisitionError(f"{field}: boolean is not a valid numeric value")
    try:
        parsed = float(value)
    except (TypeError, ValueError, OverflowError) as exc:
        raise AcquisitionError(f"{field}: expected numeric value, got {value!r}") from exc
    if not math.isfinite(parsed):
        raise AcquisitionError(f"{field}: value must be finite")
    return parsed


def opening_time_info(row: dict[str, Any]) -> tuple[int | None, str | None]:
    raw = row.get("openingTime")
    if raw in (None, ""):
        return None, None
    try:
        timestamp_ms = as_int(raw, "openingTime")
        if timestamp_ms <= 0:
            return None, None
        timestamp = dt.datetime.fromtimestamp(timestamp_ms / 1000, tz=dt.timezone.utc)
        return timestamp_ms, iso_utc(timestamp)
    except (AcquisitionError, OverflowError, OSError, ValueError):
        return None, None


def normalize_instrument(row: dict[str, Any]) -> dict[str, Any]:
    symbol = str(row["symbol"]).strip()
    future_type: int | None
    try:
        future_type = as_int(row.get("futureType"), "futureType") if row.get("futureType") is not None else None
    except AcquisitionError:
        future_type = None
    try:
        state = as_int(row.get("state"), "state")
    except AcquisitionError:
        state = -1
    try:
        position_open_type = as_int(row.get("positionOpenType"), "positionOpenType") if row.get("positionOpenType") is not None else None
    except AcquisitionError:
        position_open_type = None
    opening_ms, opening_utc = opening_time_info(row)
    return {
        "symbol": symbol,
        "future_type": future_type,
        "future_type_label": FUTURE_TYPE_LABELS.get(future_type, "UNKNOWN"),
        "state": state,
        "state_label": STATE_LABELS.get(state, "UNKNOWN"),
        "position_open_type": position_open_type,
        "position_open_type_label": POSITION_OPEN_TYPE_LABELS.get(position_open_type, "UNKNOWN"),
        "base_coin": row.get("baseCoin"),
        "quote_coin": row.get("quoteCoin"),
        "settle_coin": row.get("settleCoin"),
        "display_name_en": row.get("displayNameEn"),
        "opening_time_ms": opening_ms,
        "opening_time_utc": opening_utc,
        "is_hidden": row.get("isHidden"),
        "api_allowed": row.get("apiAllowed"),
        "contract_size": row.get("contractSize"),
        "min_volume": row.get("minVol"),
        "max_volume": row.get("maxVol"),
        "maker_fee_rate": row.get("makerFeeRate"),
        "taker_fee_rate": row.get("takerFeeRate"),
        "raw_fields": row,
    }


def write_snapshot_jsonl(path: pathlib.Path, snapshot: dict[str, Any]) -> None:
    """Write deterministic gzip-compressed JSONL including the original contract records."""
    path.parent.mkdir(parents=True, exist_ok=True)
    header = {key: value for key, value in snapshot.items() if key != "instruments"}
    ordered = sorted(snapshot["instruments"], key=lambda item: item["symbol"])
    lines = [
        json.dumps(
            {"record_type": "snapshot_header", **header},
            sort_keys=True, separators=(",", ":"), ensure_ascii=False,
        )
    ]
    for instrument in ordered:
        lines.append(json.dumps(
            {"record_type": "instrument", **instrument},
            sort_keys=True, separators=(",", ":"), ensure_ascii=False,
        ))
    compressed = gzip.compress(("\n".join(lines) + "\n").encode("utf-8"), compresslevel=6, mtime=0)
    path.write_bytes(compressed)


def extract_catalogue(payload: Any) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    if not isinstance(payload, dict) or payload.get("success") is not True:
        raise AcquisitionError("contract catalogue did not return success=true")
    if payload.get("code") not in (0, "0", None):
        raise AcquisitionError(f"contract catalogue returned unexpected code {payload.get('code')!r}")
    rows = payload.get("data")
    if not isinstance(rows, list) or not rows:
        raise AcquisitionError("contract catalogue data must be a non-empty list")
    if any(not isinstance(row, dict) for row in rows):
        raise AcquisitionError("contract catalogue contains a non-object record")
    symbols = [row.get("symbol") for row in rows]
    if any(not isinstance(symbol, str) or not symbol.strip() for symbol in symbols):
        raise AcquisitionError("contract catalogue contains a missing or invalid symbol")
    duplicates = sorted({symbol for symbol in symbols if symbols.count(symbol) > 1})
    if duplicates:
        raise AcquisitionError(f"duplicate instrument symbols: {duplicates[:20]}")
    for row in rows:
        missing = [field for field in ("baseCoin", "quoteCoin", "settleCoin", "state") if row.get(field) is None]
        if missing:
            raise AcquisitionError(f"{row.get('symbol')}: missing required identity/status fields {missing}")
        state = as_int(row.get("state"), f"{row.get('symbol')}.state")
        if state not in STATE_LABELS:
            raise AcquisitionError(f"{row.get('symbol')}: unknown state code {state}")
    normalized = [normalize_instrument(row) for row in rows]
    future_unknown = sum(item["future_type"] not in FUTURE_TYPE_LABELS for item in normalized)
    state_counts: dict[str, int] = {}
    future_type_counts: dict[str, int] = {}
    perpetual_margin_type_counts: dict[str, int] = {}
    perpetual_rows = [item for item in normalized if item["future_type"] == 1]
    for item in perpetual_rows:
        label = item["position_open_type_label"]
        perpetual_margin_type_counts[label] = perpetual_margin_type_counts.get(label, 0) + 1
    perpetual_api_allowed_counts = {
        "true": sum(item["api_allowed"] is True for item in perpetual_rows),
        "false": sum(item["api_allowed"] is False for item in perpetual_rows),
        "unknown": sum(item["api_allowed"] is not True and item["api_allowed"] is not False for item in perpetual_rows),
    }
    for item in normalized:
        state_counts[item["state_label"]] = state_counts.get(item["state_label"], 0) + 1
        future_type_counts[item["future_type_label"]] = future_type_counts.get(item["future_type_label"], 0) + 1
    summary = {
        "catalogue_records": len(rows),
        "unique_symbols": len(set(symbols)),
        "perpetual_records": sum(item["future_type"] == 1 for item in normalized),
        "daily_contract_records": sum(item["future_type"] == 2 for item in normalized),
        "future_type_unknown_records": future_unknown,
        "opening_time_present_records": sum(item["opening_time_ms"] is not None for item in normalized),
        "opening_time_missing_records": sum(item["opening_time_ms"] is None for item in normalized),
        "state_counts": state_counts,
        "future_type_counts": future_type_counts,
        "active_perpetual_research_candidates": sum(item["state"] == 0 for item in perpetual_rows),
        "perpetual_position_open_type_counts": perpetual_margin_type_counts,
        "perpetual_api_allowed_counts": perpetual_api_allowed_counts,
        "perpetual_research_membership_rule": "futureType == 1; do not filter by state, positionOpenType or apiAllowed",
        "catalogue_pagination": "NOT_DOCUMENTED; SINGLE_LIST_RESPONSE",
        "independent_catalogue_exhaustiveness": "NOT_ESTABLISHED_BY_ENDPOINT_RESPONSE_ALONE",
    }
    return normalized, summary


def retry_after_seconds(value: str | None, *, now: dt.datetime | None = None) -> float | None:
    """Parse Retry-After as either delay seconds or an HTTP date."""
    if value is None:
        return None
    raw = str(value).strip()
    if not raw:
        return None
    try:
        seconds = float(raw)
        return max(0.0, seconds) if math.isfinite(seconds) else None
    except ValueError:
        pass
    try:
        retry_at = parsedate_to_datetime(raw)
        if retry_at.tzinfo is None:
            retry_at = retry_at.replace(tzinfo=dt.timezone.utc)
        reference = now or utc_now()
        return max(0.0, (retry_at.astimezone(dt.timezone.utc) - reference).total_seconds())
    except (TypeError, ValueError, OverflowError):
        return None


def retry_backoff_seconds(status: int, attempt: int, retry_after: str | None = None) -> float:
    """Bounded exponential backoff; a server-provided Retry-After is never shortened."""
    if status == 429:
        base = 60.0
    else:
        base = 3.0
    server_delay = retry_after_seconds(retry_after)
    # Match the proven Trend Quality policy: exponential base delays and never
    # shorten a server-provided Retry-After value.
    return max(base * (2 ** max(0, attempt - 1)), server_delay or 0.0)


class MEXCClient:
    def __init__(self) -> None:
        self.last_request_started = 0.0
        self._rate_lock = threading.Lock()
        self.request_log: list[dict[str, Any]] = []
        self.failed_routes: dict[str, str] = {}

    def _throttle(self) -> None:
        """Serialize request starts across concurrent callers on this client."""
        with self._rate_lock:
            wait = MIN_REQUEST_INTERVAL_SECONDS - (time.monotonic() - self.last_request_started)
            if wait > 0:
                time.sleep(wait)
            self.last_request_started = time.monotonic()

    @staticmethod
    def route_key(path: str) -> str:
        if path.startswith("/api/v1/contract/kline/"):
            return "/api/v1/contract/kline"
        if path == "/api/v1/contract/funding_rate/history":
            return path
        return path

    def get_json(self, path: str, params: dict[str, Any] | None = None) -> tuple[Any, bytes, dict[str, Any]]:
        """Request one public endpoint; record each attempt without disabling the route globally."""
        route = self.route_key(path)
        query = urllib.parse.urlencode(params or {})
        url = f"{BASE_URL}{path}" + (f"?{query}" if query else "")
        last_error: Exception | None = None

        for attempt in range(1, MAX_ATTEMPTS + 1):
            self._throttle()
            started_monotonic = time.monotonic()
            started_utc = iso_utc(utc_now())
            request = urllib.request.Request(
                url,
                headers={"Accept": "application/json", "User-Agent": USER_AGENT},
                method="GET",
            )
            try:
                with urllib.request.urlopen(request, timeout=REQUEST_TIMEOUT_SECONDS) as response:
                    effective_url = response.geturl()
                    requested_host = urllib.parse.urlparse(url).hostname
                    effective_host = urllib.parse.urlparse(effective_url).hostname
                    if effective_host != requested_host:
                        raise AcquisitionError(
                            f"unexpected endpoint redirect host {effective_host!r}; expected {requested_host!r}"
                        )
                    raw = response.read(MAX_RESPONSE_BYTES + 1)
                    meta = {
                        "event": "request_attempt",
                        "outcome": "SUCCESS",
                        "url": url,
                        "effective_url": effective_url,
                        "route": route,
                        "http_status": response.status,
                        "content_type": response.headers.get("Content-Type"),
                        "server_date": response.headers.get("Date"),
                        "request_started_utc": started_utc,
                        "response_received_utc": iso_utc(utc_now()),
                        "duration_ms": round((time.monotonic() - started_monotonic) * 1000, 2),
                        "response_bytes": len(raw),
                        "response_sha256": sha256_hex(raw),
                        "attempt": attempt,
                        "retry_after": None,
                        "error_class": None,
                        "error_excerpt": None,
                    }
                    if len(raw) > MAX_RESPONSE_BYTES:
                        meta.update({"outcome": "FAILED", "error_class": "AcquisitionError",
                                     "error_excerpt": f"response exceeded {MAX_RESPONSE_BYTES} bytes"})
                        self.request_log.append(meta)
                        raise AcquisitionError(f"{path}: response exceeded {MAX_RESPONSE_BYTES} bytes")
                    try:
                        payload = json.loads(raw.decode("utf-8-sig"))
                    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
                        meta.update({"outcome": "FAILED", "error_class": type(exc).__name__,
                                     "error_excerpt": f"response was not valid UTF-8 JSON: {exc}"[:500]})
                        self.request_log.append(meta)
                        raise AcquisitionError(f"{path}: response was not valid UTF-8 JSON") from exc
                    # Trend Quality also treats MEXC application code 510 as a
                    # transient rate-limit condition even when HTTP status is 200.
                    if (
                        isinstance(payload, dict)
                        and payload.get("success") is not True
                        and str(payload.get("code")) == "510"
                    ):
                        delay = retry_backoff_seconds(429, attempt)
                        meta.update({
                            "outcome": "FAILED",
                            "error_class": "MEXC_RATE_LIMIT_RESPONSE",
                            "error_excerpt": "MEXC application response code 510",
                            "mexc_response_code": "510",
                            "retry_delay_seconds": delay if attempt < MAX_ATTEMPTS else None,
                        })
                        self.request_log.append(meta)
                        if attempt < MAX_ATTEMPTS:
                            time.sleep(delay)
                            continue
                        raise AcquisitionError(
                            f"{path}: MEXC application rate-limit code 510 after {attempt} attempts"
                        )
                    self.request_log.append(meta)
                    return payload, raw, meta

            except urllib.error.HTTPError as exc:
                last_error = exc
                body = exc.read(MAX_ERROR_BODY_BYTES + 1) if exc.fp else b""
                captured_body = body[:MAX_ERROR_BODY_BYTES]
                retry_after = exc.headers.get("Retry-After") if exc.headers else None
                meta = {
                    "event": "request_attempt",
                    "outcome": "FAILED",
                    "url": url,
                    "effective_url": url,
                    "route": route,
                    "http_status": exc.code,
                    "content_type": exc.headers.get("Content-Type") if exc.headers else None,
                    "server_date": exc.headers.get("Date") if exc.headers else None,
                    "request_started_utc": started_utc,
                    "response_received_utc": iso_utc(utc_now()),
                    "duration_ms": round((time.monotonic() - started_monotonic) * 1000, 2),
                    "response_bytes_captured": len(captured_body),
                    "response_body_sha256": sha256_hex(captured_body),
                    "response_body_truncated": len(body) > MAX_ERROR_BODY_BYTES,
                    "attempt": attempt,
                    "retry_after": retry_after,
                    "error_class": "HTTPError",
                    "error_excerpt": captured_body.decode("utf-8", errors="replace")[:500],
                }
                if exc.code in (401, 403, 451):
                    self.request_log.append(meta)
                    raise FatalAccessError(
                        f"{path}: access/legal restriction HTTP {exc.code}; no bypass attempted"
                    ) from exc
                if (exc.code == 429 or exc.code >= 500) and attempt < MAX_ATTEMPTS:
                    delay = retry_backoff_seconds(exc.code, attempt, retry_after)
                    meta["retry_delay_seconds"] = delay
                    self.request_log.append(meta)
                    time.sleep(delay)
                    continue
                self.request_log.append(meta)
                raise AcquisitionError(
                    f"{path}: HTTP {exc.code} after {attempt} bounded attempt(s); "
                    f"retry_after={retry_after!r}; {meta['error_excerpt'][:200]!r}"
                ) from exc

            except (urllib.error.URLError, TimeoutError, OSError) as exc:
                last_error = exc
                meta = {
                    "event": "request_attempt",
                    "outcome": "FAILED",
                    "url": url,
                    "effective_url": None,
                    "route": route,
                    "http_status": None,
                    "content_type": None,
                    "server_date": None,
                    "request_started_utc": started_utc,
                    "response_received_utc": iso_utc(utc_now()),
                    "duration_ms": round((time.monotonic() - started_monotonic) * 1000, 2),
                    "response_bytes_captured": 0,
                    "response_body_sha256": sha256_hex(b""),
                    "response_body_truncated": False,
                    "attempt": attempt,
                    "retry_after": None,
                    "error_class": type(exc).__name__,
                    "error_excerpt": str(exc)[:500],
                }
                if attempt < MAX_ATTEMPTS:
                    delay = retry_backoff_seconds(0, attempt)
                    meta["retry_delay_seconds"] = delay
                    self.request_log.append(meta)
                    time.sleep(delay)
                    continue
                self.request_log.append(meta)
                break

        message = f"{path}: bounded request attempts exhausted: {last_error}"
        raise AcquisitionError(message) from last_error

    def catalogue(self) -> tuple[list[dict[str, Any]], bytes, dict[str, Any], dict[str, Any]]:
        payload, raw, meta = self.get_json("/api/v1/contract/detail")
        instruments, summary = extract_catalogue(payload)
        return instruments, raw, meta, summary


def save_snapshot(
    client: MEXCClient,
    output_dir: pathlib.Path,
    source_commit_sha: str | None,
) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    ping, ping_raw, ping_meta = client.get_json("/api/v1/contract/ping")
    if not isinstance(ping, dict) or ping.get("success") is not True:
        raise AcquisitionError("MEXC server-time endpoint did not return success=true")
    server_time_ms = as_int(ping.get("data"), "server-time data")
    server_time_utc = iso_utc(dt.datetime.fromtimestamp(server_time_ms / 1000, tz=dt.timezone.utc))

    instruments, raw_catalogue, catalogue_meta, summary = client.catalogue()
    raw_dir = output_dir / "raw"
    raw_dir.mkdir(parents=True, exist_ok=True)
    ping_raw_path = raw_dir / "server_time.json"
    catalogue_raw_path = raw_dir / "contract_detail.json"
    ping_raw_path.write_bytes(ping_raw)
    catalogue_raw_path.write_bytes(raw_catalogue)

    snapshot_observed_at = catalogue_meta["response_received_utc"]
    snapshot_id = snapshot_observed_at.replace(":", "").replace("-", "")
    snapshot = {
        "schema_version": 1,
        "snapshot_id": snapshot_id,
        "observed_at_utc": snapshot_observed_at,
        "server_time_utc": server_time_utc,
        "source": "MEXC official public Futures REST API",
        "base_url": BASE_URL,
        "catalogue_endpoint": catalogue_meta["url"],
        "catalogue_response_sha256": catalogue_meta["response_sha256"],
        "source_commit_sha": source_commit_sha,
        "membership_semantics": "OBSERVED_AT_SNAPSHOT_ONLY",
        "historical_eligibility_before_first_snapshot": "UNKNOWN_UNLESS_SEPARATELY_EVIDENCED",
        "summary": summary,
        "instruments": instruments,
    }
    snapshot_path = output_dir / "catalogue_snapshot.jsonl.gz"
    write_snapshot_jsonl(snapshot_path, snapshot)

    classification_complete = summary["future_type_unknown_records"] == 0
    manifest = {
        "schema_version": 1,
        "task": "MEXC point-in-time perpetual universe snapshot",
        "snapshot_id": snapshot_id,
        "observed_at_utc": snapshot_observed_at,
        "server_time_utc": server_time_utc,
        "source_commit_sha": source_commit_sha,
        "base_url": BASE_URL,
        "execution_status": "COMPLETED",
        "catalogue_integrity": "PASS",
        "perpetual_classification": "PASS" if classification_complete else "INCOMPLETE",
        "historical_universe_acceptance": "NOT_ESTABLISHED",
        "source_acceptance": "NOT_ESTABLISHED",
        "historical_membership_limitation": (
            "The REST catalogue is a current observation, not a complete historical listing/delisting archive. "
            "Snapshots establish forward observations only; historical gaps remain unknown."
        ),
        "opening_time_coverage": {
            "present": summary["opening_time_present_records"],
            "missing_or_invalid": summary["opening_time_missing_records"],
            "field_source": "MEXC official contract-data specification; REST presence validated empirically per snapshot",
        },
        "requests": [ping_meta, catalogue_meta],
        "raw_files": {
            "server_time": {"path": "raw/server_time.json", "sha256": sha256_hex(ping_raw)},
            "contract_detail": {"path": "raw/contract_detail.json", "sha256": sha256_hex(raw_catalogue)},
        },
        "snapshot_file": {
            "path": snapshot_path.name,
            "sha256": file_sha256(snapshot_path),
            "bytes": snapshot_path.stat().st_size,
        },
        "catalogue_summary": summary,
    }
    write_json(output_dir / "manifest.json", manifest)
    write_json(output_dir / "coverage.json", {
        "catalogue_records": summary["catalogue_records"],
        "perpetual_records": summary["perpetual_records"],
        "future_type_unknown_records": summary["future_type_unknown_records"],
        "opening_time_missing_records": summary["opening_time_missing_records"],
        "state_counts": summary["state_counts"],
        "future_type_counts": summary["future_type_counts"],
        "active_perpetual_research_candidates": summary["active_perpetual_research_candidates"],
        "perpetual_position_open_type_counts": summary["perpetual_position_open_type_counts"],
        "perpetual_api_allowed_counts": summary["perpetual_api_allowed_counts"],
        "perpetual_research_membership_rule": summary["perpetual_research_membership_rule"],
        "historical_universe_acceptance": "NOT_ESTABLISHED",
    })
    return snapshot, instruments


def validate_kline_payload(
    payload: Any,
    symbol: str,
    start_epoch: int,
    end_epoch: int,
    *,
    quarantined_rows: list[dict[str, Any]] | None = None,
) -> list[dict[str, Any]]:
    """Validate a daily K-line envelope; optionally quarantine isolated OHLCV rows.

    Structural and temporal defects remain fatal. With quarantined_rows supplied,
    only row-local numeric/OHLCV invariant failures are isolated; values are never
    repaired, interpolated or silently coerced.
    """
    if not isinstance(payload, dict) or payload.get("success") is not True or payload.get("code") not in (0, "0", None):
        raise AcquisitionError(f"{symbol}: K-line API envelope unsuccessful")
    data = payload.get("data")
    if not isinstance(data, dict):
        raise AcquisitionError(f"{symbol}: K-line data must be an object")
    required = ("time", "open", "high", "low", "close", "vol")
    arrays = {field: data.get(field) for field in required}
    if any(not isinstance(value, list) for value in arrays.values()):
        raise AcquisitionError(f"{symbol}: missing required K-line arrays")
    lengths = {len(value) for value in arrays.values()}
    if len(lengths) != 1:
        raise AcquisitionError(f"{symbol}: misaligned K-line arrays")
    if not lengths or next(iter(lengths)) > KLINE_MAX_ROWS:
        raise AcquisitionError(f"{symbol}: K-line response exceeds the documented 2,000-row cap")
    if "amount" in data and data["amount"] is not None:
        if not isinstance(data["amount"], list) or len(data["amount"]) != len(data["time"]):
            raise AcquisitionError(f"{symbol}: amount array is not aligned")
    rows: list[dict[str, Any]] = []
    previous_time: int | None = None
    for index, timestamp_value in enumerate(data["time"]):
        timestamp = as_int(timestamp_value, f"{symbol}.time[{index}]")
        if timestamp < start_epoch or timestamp >= end_epoch:
            raise AcquisitionError(f"{symbol}: candle timestamp outside requested window")
        if timestamp % 86400 != 0:
            raise AcquisitionError(f"{symbol}: daily candle timestamp is not UTC-midnight aligned: {timestamp}")
        if previous_time is not None and timestamp <= previous_time:
            raise AcquisitionError(f"{symbol}: K-line timestamps are not strictly increasing")
        previous_time = timestamp
        raw_values = {field: arrays[field][index] for field in ("open", "high", "low", "close", "vol")}
        try:
            values = {
                field: as_finite_float(raw_values[field], f"{symbol}.{field}[{index}]")
                for field in ("open", "high", "low", "close", "vol")
            }
        except AcquisitionError as exc:
            if quarantined_rows is None:
                raise
            quarantined_rows.append({
                "symbol": symbol,
                "time": timestamp,
                "row_index": index,
                "reason": "INVALID_NUMERIC_OHLCV",
                "raw_ohlcv": raw_values,
                "validation_error": str(exc)[:300],
            })
            continue

        reason = None
        if min(values["open"], values["high"], values["low"], values["close"]) <= 0 or values["vol"] < 0:
            reason = "NON_POSITIVE_OHLC_OR_NEGATIVE_VOLUME"
        elif values["high"] < max(values["open"], values["close"], values["low"]):
            reason = "HIGH_BELOW_OPEN_CLOSE_OR_LOW"
        elif values["low"] > min(values["open"], values["close"], values["high"]):
            reason = "LOW_ABOVE_OPEN_CLOSE_OR_HIGH"
        if reason:
            if quarantined_rows is None:
                if reason == "HIGH_BELOW_OPEN_CLOSE_OR_LOW":
                    raise AcquisitionError(f"{symbol}: inconsistent candle high")
                if reason == "LOW_ABOVE_OPEN_CLOSE_OR_HIGH":
                    raise AcquisitionError(f"{symbol}: inconsistent candle low")
                raise AcquisitionError(f"{symbol}: non-positive OHLC or negative volume")
            quarantined_rows.append({
                "symbol": symbol,
                "time": timestamp,
                "row_index": index,
                "reason": reason,
                "raw_ohlcv": raw_values,
            })
            continue

        amount = None
        if isinstance(data.get("amount"), list):
            amount = as_finite_float(data["amount"][index], f"{symbol}.amount[{index}]")
        rows.append({"time": timestamp, **values, "amount": amount})
    return rows

def validate_funding_page(payload: Any, symbol: str, expected_page: int) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    if not isinstance(payload, dict) or payload.get("success") is not True or payload.get("code") not in (0, "0", None):
        raise AcquisitionError(f"{symbol}: funding-history API envelope unsuccessful on page {expected_page}")
    data = payload.get("data")
    if not isinstance(data, dict):
        raise AcquisitionError(f"{symbol}: funding data must be an object")
    rows = data.get("resultList")
    if not isinstance(rows, list):
        raise AcquisitionError(f"{symbol}: funding resultList must be an array")
    meta = {
        "page_size": as_int(data.get("pageSize", FUNDING_PAGE_SIZE), f"{symbol}.pageSize"),
        "total_count": as_int(data.get("totalCount"), f"{symbol}.totalCount"),
        "total_pages": as_int(data.get("totalPage"), f"{symbol}.totalPage"),
        "current_page": as_int(data.get("currentPage"), f"{symbol}.currentPage"),
    }
    if meta["current_page"] != expected_page:
        raise AcquisitionError(f"{symbol}: expected funding page {expected_page}, received {meta['current_page']}")
    if meta["total_count"] < 0 or meta["total_pages"] < 0 or meta["total_pages"] > MAX_FUNDING_PAGES_PER_SYMBOL:
        raise AcquisitionError(f"{symbol}: invalid or excessive funding pagination metadata {meta}")
    if meta["page_size"] > FUNDING_PAGE_SIZE:
        raise AcquisitionError(f"{symbol}: API returned page_size greater than documented maximum")
    parsed_rows: list[dict[str, Any]] = []
    for index, row in enumerate(rows):
        if not isinstance(row, dict) or row.get("symbol") != symbol:
            raise AcquisitionError(f"{symbol}: funding page contains wrong symbol or non-object record")
        settle_time = as_int(row.get("settleTime"), f"{symbol}.settleTime[{index}]")
        rate = as_finite_float(row.get("fundingRate"), f"{symbol}.fundingRate[{index}]")
        parsed_rows.append({"symbol": symbol, "settle_time_ms": settle_time, "funding_rate": rate})
    return meta, parsed_rows


def symbol_filename(symbol: str) -> str:
    clean = re.sub(r"[^A-Za-z0-9._-]+", "_", symbol)
    if not clean or clean in (".", ".."):
        raise AcquisitionError(f"unsafe symbol for filename: {symbol!r}")
    return clean


def write_gzip_csv(path: pathlib.Path, columns: list[str], rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with gzip.open(path, "wt", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=columns, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def request_json_with_provenance(
    client: MEXCClient,
    path: str,
    params: dict[str, Any],
    provenance_stream: Any,
    context: dict[str, Any],
) -> tuple[Any, bytes, dict[str, Any]]:
    """Persist every attempt, including failed HTTP/network attempts, immediately."""
    request_log = getattr(client, "request_log", None)
    if not isinstance(request_log, list):
        request_log = None
    before = len(request_log) if request_log is not None else 0
    try:
        payload, raw, meta = client.get_json(path, params)
    except Exception as exc:
        attempts = request_log[before:] if request_log is not None else []
        if attempts:
            for attempt_meta in attempts:
                provenance_stream.write(json.dumps({**attempt_meta, **context}, sort_keys=True) + "\n")
        else:
            provenance_stream.write(json.dumps({
                "event": "request_failure", **context,
                "error_class": type(exc).__name__, "error_excerpt": str(exc)[:500],
            }, sort_keys=True) + "\n")
        raise
    attempts = request_log[before:] if request_log is not None else []
    if attempts:
        # The request log already contains every retry, including the returned
        # success. Write each once; do not append the final metadata a second time.
        for attempt_meta in attempts:
            provenance_stream.write(json.dumps({**attempt_meta, **context}, sort_keys=True) + "\n")
    else:
        # Support simple test clients/transports that return metadata but do not
        # expose a per-attempt request log.
        provenance_stream.write(json.dumps({**meta, **context}, sort_keys=True) + "\n")
    enriched = {**meta, **context}
    return payload, raw, enriched


def funding_reconciliation_summary(
    coverage: list[dict[str, Any]],
    *,
    output_dir: pathlib.Path | None = None,
) -> dict[str, Any]:
    """Reconcile each funding source independently of candle status.

    When an output directory is supplied, independently verify file path, SHA-256,
    schema, symbol identity, monotonic settlement timestamps, row count and
    reported page totals before accepting that symbol's funding history.
    """
    failed_symbols: list[str] = []
    failure_reasons: dict[str, list[str]] = {}
    reconciled_count = 0
    verified_files = 0
    for row in coverage:
        symbol = str(row.get("symbol", "UNKNOWN"))
        reasons: list[str] = []
        if row.get("funding_source_status") not in ("COMPLETED", "REUSED_VALIDATED"):
            reasons.append("SOURCE_STATUS_NOT_COMPLETE")
        if not row.get("funding_file"):
            reasons.append("FUNDING_FILE_PATH_MISSING")
        if row.get("funding_count_reconciliation") != "PASS":
            reasons.append("SOURCE_PAGE_RECONCILIATION_NOT_PASS")
        try:
            if as_int(row.get("funding_duplicate_rows", 0), f"{symbol}.funding_duplicate_rows") != 0:
                reasons.append("DUPLICATE_SETTLEMENT_ROWS_REPORTED")
        except AcquisitionError:
            reasons.append("INVALID_DUPLICATE_COUNT")
        if output_dir is not None and not reasons:
            relative = str(row.get("funding_file") or "")
            try:
                if not relative.startswith("funding/"):
                    raise AcquisitionError("funding file is outside funding/")
                path = _artifact_file(output_dir, relative)
                expected_hash = str(row.get("funding_file_sha256") or "").lower()
                if not path.is_file():
                    raise AcquisitionError("funding file is missing")
                if not re.fullmatch(r"[0-9a-f]{64}", expected_hash) or file_sha256(path) != expected_hash:
                    raise AcquisitionError("funding file SHA-256 mismatch")
                expected_rows = as_int(row.get("funding_rows"), f"{symbol}.funding_rows")
                expected_total = as_int(
                    row.get("funding_total_count_reported"),
                    f"{symbol}.funding_total_count_reported",
                )
                expected_pages = as_int(
                    row.get("funding_total_pages_reported"),
                    f"{symbol}.funding_total_pages_reported",
                )
                if expected_rows != expected_total:
                    raise AcquisitionError("funding row count differs from source totalCount")
                required_pages = math.ceil(expected_total / FUNDING_PAGE_SIZE) if expected_total else 0
                if expected_pages != required_pages:
                    raise AcquisitionError("funding totalPage does not match totalCount and page size")
                if expected_rows < 0:
                    raise AcquisitionError("funding row count is negative")
                previous_timestamp: int | None = None
                first_timestamp: int | None = None
                actual_rows = 0
                with gzip.open(path, "rt", encoding="utf-8", newline="") as stream:
                    reader = csv.DictReader(stream)
                    expected_columns = ["symbol", "settle_time_ms", "settle_time_utc", "funding_rate"]
                    if reader.fieldnames != expected_columns:
                        raise AcquisitionError("funding CSV schema mismatch")
                    for index, record in enumerate(reader):
                        if record.get("symbol") != symbol:
                            raise AcquisitionError(f"funding row {index} symbol mismatch")
                        timestamp = as_int(record.get("settle_time_ms"), f"{symbol}.funding[{index}].settle_time_ms")
                        timestamp_utc = iso_utc(
                            dt.datetime.fromtimestamp(timestamp / 1000, tz=dt.timezone.utc)
                        )
                        if record.get("settle_time_utc") != timestamp_utc:
                            raise AcquisitionError(f"funding row {index} settlement UTC text mismatch")
                        if previous_timestamp is not None and timestamp <= previous_timestamp:
                            raise AcquisitionError("funding timestamps are duplicate or out of order")
                        as_finite_float(record.get("funding_rate"), f"{symbol}.funding[{index}].funding_rate")
                        if first_timestamp is None:
                            first_timestamp = timestamp
                        previous_timestamp = timestamp
                        actual_rows += 1
                if actual_rows != expected_rows:
                    raise AcquisitionError("funding file row count differs from coverage")
                expected_first = (
                    iso_utc(dt.datetime.fromtimestamp(first_timestamp / 1000, tz=dt.timezone.utc))
                    if first_timestamp is not None else None
                )
                expected_last = (
                    iso_utc(dt.datetime.fromtimestamp(previous_timestamp / 1000, tz=dt.timezone.utc))
                    if previous_timestamp is not None else None
                )
                if row.get("funding_first_settle_utc") != expected_first:
                    raise AcquisitionError("funding first settlement timestamp differs from coverage")
                if row.get("funding_last_settle_utc") != expected_last:
                    raise AcquisitionError("funding last settlement timestamp differs from coverage")
                verified_files += 1
            except (OSError, EOFError, ValueError, KeyError, AcquisitionError) as exc:
                reasons.append(f"ARTIFACT_VALIDATION_FAILED:{type(exc).__name__}:{str(exc)[:180]}")
        if reasons:
            failed_symbols.append(symbol)
            failure_reasons[symbol] = reasons
        else:
            reconciled_count += 1
    return {
        "funding_history_all_pages_reconciled": bool(coverage) and not failed_symbols,
        "funding_symbols_with_all_pages_reconciled": reconciled_count,
        "funding_reconciliation_failure_symbols": failed_symbols,
        "funding_reconciliation_failure_reasons": failure_reasons,
        "funding_artifact_files_verified": verified_files if output_dir is not None else None,
    }


def capture_validation_failure(
    output_dir: pathlib.Path,
    provenance_stream: Any,
    raw: bytes,
    context: dict[str, Any],
    error: Exception,
    *,
    details: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Retain a bounded raw sample plus hashes when a successful response fails validation."""
    safe = symbol_filename(str(context["symbol"]))
    identity = re.sub(r"[^A-Za-z0-9._-]+", "_", str(context.get("page") or context.get("window_start_epoch") or "response"))
    relative = pathlib.Path("raw") / "validation_failures" / f"{safe}.{context['data_type']}.{identity}.bin"
    stored = raw[:MAX_FAILURE_CAPTURE_BYTES]
    target = output_dir / relative
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(stored)
    record = {
        "event": "validation_failure",
        **context,
        "error_class": type(error).__name__,
        "error_excerpt": str(error)[:500],
        "raw_response_bytes": len(raw),
        "raw_response_sha256": sha256_hex(raw),
        "capture_path": relative.as_posix(),
        "capture_bytes": len(stored),
        "capture_sha256": sha256_hex(stored),
        "capture_truncated": len(stored) < len(raw),
    }
    if details:
        record.update(details)
    provenance_stream.write(json.dumps(record, sort_keys=True) + "\n")
    return record


def acquire_candle_source(
    client: MEXCClient,
    instrument: dict[str, Any],
    start_epoch: int,
    end_epoch: int,
    output_dir: pathlib.Path,
    provenance_stream: Any,
) -> dict[str, Any]:
    symbol = instrument["symbol"]
    safe = symbol_filename(symbol)
    opening_ms = instrument.get("opening_time_ms")
    opening_known = isinstance(opening_ms, int) and opening_ms > 0
    partial_opening_day_excluded = False
    effective_start = start_epoch
    if opening_known:
        opening_day = (opening_ms // 1000 // 86400) * 86400
        if opening_ms // 1000 != opening_day:
            partial_opening_day_excluded = True
            opening_day += 86400
        effective_start = max(effective_start, opening_day)

    candle_by_time: dict[int, dict[str, Any]] = {}
    quarantined_rows: list[dict[str, Any]] = []
    raw_validation_captures: list[dict[str, Any]] = []
    candle_requests = 0
    expected_days = max(0, (end_epoch - effective_start) // 86400)

    def persist_quarantine() -> dict[str, Any]:
        if not quarantined_rows:
            return {
                "candle_quarantined_rows": 0,
                "candle_quarantine_file": "",
                "candle_quarantine_file_sha256": "",
                "candle_quarantine_reason_counts": "{}",
                "candle_raw_validation_captures": "[]",
            }
        quarantine_path = output_dir / "quarantine" / f"{safe}.daily_kline.jsonl"
        quarantine_path.parent.mkdir(parents=True, exist_ok=True)
        lines = []
        reason_counts: dict[str, int] = {}
        for row in quarantined_rows:
            reason = str(row.get("reason") or "UNKNOWN")
            reason_counts[reason] = reason_counts.get(reason, 0) + 1
            timestamp = int(row["time"])
            stored_row = {
                **row,
                "time_utc": iso_utc(dt.datetime.fromtimestamp(timestamp, tz=dt.timezone.utc)),
            }
            lines.append(json.dumps(stored_row, sort_keys=True, ensure_ascii=False))
        quarantine_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
        return {
            "candle_quarantined_rows": len(quarantined_rows),
            "candle_quarantine_file": str(quarantine_path.relative_to(output_dir)),
            "candle_quarantine_file_sha256": file_sha256(quarantine_path),
            "candle_quarantine_reason_counts": json.dumps(reason_counts, sort_keys=True),
            "candle_raw_validation_captures": json.dumps(raw_validation_captures, sort_keys=True),
        }

    try:
        cursor = effective_start
        while cursor < end_epoch:
            window_end = min(cursor + KLINE_CHUNK_DAYS * 86400, end_epoch)
            encoded = urllib.parse.quote(symbol, safe="_")
            context = {
                "data_type": "daily_kline",
                "symbol": symbol,
                "window_start_epoch": cursor,
                "window_end_exclusive_epoch": window_end,
            }
            payload, raw, _ = request_json_with_provenance(
                client,
                f"/api/v1/contract/kline/{encoded}",
                {"interval": "Day1", "start": cursor, "end": window_end - 1},
                provenance_stream,
                context,
            )
            page_quarantine: list[dict[str, Any]] = []
            try:
                rows = validate_kline_payload(
                    payload, symbol, cursor, window_end, quarantined_rows=page_quarantine
                )
                if len(rows) + len(page_quarantine) >= KLINE_MAX_ROWS:
                    raise AcquisitionError(
                        f"{symbol}: response reached the documented candle cap; reduce window size"
                    )
            except Exception as exc:
                capture_validation_failure(output_dir, provenance_stream, raw, context, exc)
                raise

            if page_quarantine:
                reason_counts: dict[str, int] = {}
                for row in page_quarantine:
                    reason = str(row.get("reason") or "UNKNOWN")
                    reason_counts[reason] = reason_counts.get(reason, 0) + 1
                capture = capture_validation_failure(
                    output_dir,
                    provenance_stream,
                    raw,
                    context,
                    AcquisitionError(
                        f"{symbol}: quarantined {len(page_quarantine)} row-level OHLCV validation failure(s)"
                    ),
                    details={
                        "validation_severity": "ROW_LEVEL_QUARANTINE",
                        "quarantined_row_count": len(page_quarantine),
                        "quarantined_reason_counts": reason_counts,
                    },
                )
                raw_validation_captures.append({
                    "capture_path": capture["capture_path"],
                    "raw_response_sha256": capture["raw_response_sha256"],
                    "capture_sha256": capture["capture_sha256"],
                    "raw_response_bytes": capture["raw_response_bytes"],
                    "capture_truncated": capture["capture_truncated"],
                    "quarantined_row_count": len(page_quarantine),
                    "quarantined_reason_counts": reason_counts,
                })
                quarantined_rows.extend(page_quarantine)

            candle_requests += 1
            for row in rows:
                timestamp = row["time"]
                prior = candle_by_time.get(timestamp)
                if prior is not None and prior != row:
                    raise AcquisitionError(f"{symbol}: conflicting duplicate candle timestamp {timestamp}")
                candle_by_time[timestamp] = row
            cursor = window_end

        candle_rows = [candle_by_time[key] for key in sorted(candle_by_time)]
        if not candle_rows and quarantined_rows:
            raise AcquisitionError(
                f"{symbol}: all returned daily candle rows were quarantined; no valid candle history remains"
            )
        missing_internal_days = 0
        leading_days_before_first_bar = 0
        trailing_days_after_last_bar = expected_days
        if candle_rows:
            first_time, last_time = candle_rows[0]["time"], candle_rows[-1]["time"]
            leading_days_before_first_bar = max(0, (first_time - effective_start) // 86400)
            trailing_days_after_last_bar = max(0, (end_epoch - (last_time + 86400)) // 86400)
            expected_inside = (last_time - first_time) // 86400 + 1
            missing_internal_days = max(0, expected_inside - len(candle_rows))
        else:
            first_time = last_time = None
        if not candle_rows:
            candle_status = "NO_ROWS_RETURNED"
        elif missing_internal_days:
            candle_status = "INTERNAL_GAPS_DETECTED"
        elif opening_known and leading_days_before_first_bar:
            candle_status = "LEADING_GAP_AFTER_KNOWN_OPENING"
        elif opening_known:
            candle_status = "CONTIGUOUS_FROM_KNOWN_START; TRAILING_STATUS_UNKNOWN"
        else:
            candle_status = "CONTIGUOUS_RETURNED_RANGE; REQUEST_BOUNDARIES_UNCLASSIFIED"
        candle_path = output_dir / "candles" / f"{safe}.csv.gz"
        write_gzip_csv(candle_path, KLINE_COLUMNS, candle_rows)
        quarantine_meta = persist_quarantine()
        return {
            "candle_source_status": "COMPLETED",
            "candle_validation_status": (
                "PARTIAL_ROW_QUARANTINE" if quarantined_rows else "PASS"
            ),
            "candle_error_class": "",
            "candle_error": "",
            "effective_start_utc": iso_utc(dt.datetime.fromtimestamp(effective_start, tz=dt.timezone.utc)),
            "opening_time_known": opening_known,
            "partial_opening_day_excluded": partial_opening_day_excluded,
            "candle_rows": len(candle_rows),
            "candle_first_utc": iso_utc(dt.datetime.fromtimestamp(first_time, tz=dt.timezone.utc)) if first_time is not None else None,
            "candle_last_utc": iso_utc(dt.datetime.fromtimestamp(last_time, tz=dt.timezone.utc)) if last_time is not None else None,
            "candle_requested_days": expected_days,
            "candle_missing_leading_days_before_first_bar": leading_days_before_first_bar,
            "candle_missing_internal_days": missing_internal_days,
            "candle_unobserved_trailing_days_after_last_bar": trailing_days_after_last_bar,
            "candle_trailing_boundary_interpretation": "UNKNOWN; CURRENT STATE IS NOT A DELISTING TIMESTAMP",
            "candle_coverage_status": candle_status,
            "candle_requests": candle_requests,
            "candle_file": str(candle_path.relative_to(output_dir)),
            "candle_file_sha256": file_sha256(candle_path),
            **quarantine_meta,
            "fatal_access_restriction": False,
        }
    except FatalAccessError as exc:
        quarantine_meta = persist_quarantine()
        return {
            "candle_source_status": "FAILED_FATAL_ACCESS_RESTRICTION",
            "candle_validation_status": "INCOMPLETE",
            "candle_error_class": type(exc).__name__,
            "candle_error": str(exc),
            "effective_start_utc": iso_utc(dt.datetime.fromtimestamp(effective_start, tz=dt.timezone.utc)),
            "opening_time_known": opening_known,
            "partial_opening_day_excluded": partial_opening_day_excluded,
            "candle_rows": 0, "candle_first_utc": None, "candle_last_utc": None,
            "candle_requested_days": expected_days,
            "candle_missing_leading_days_before_first_bar": 0,
            "candle_missing_internal_days": 0,
            "candle_unobserved_trailing_days_after_last_bar": expected_days,
            "candle_trailing_boundary_interpretation": "UNKNOWN; CURRENT STATE IS NOT A DELISTING TIMESTAMP",
            "candle_coverage_status": "FAILED_INCOMPLETE_REQUEST",
            "candle_requests": candle_requests, "candle_file": "", "candle_file_sha256": "",
            **quarantine_meta,
            "fatal_access_restriction": True,
        }
    except Exception as exc:
        quarantine_meta = persist_quarantine()
        return {
            "candle_source_status": "FAILED",
            "candle_validation_status": (
                "ALL_ROWS_QUARANTINED" if quarantined_rows and not candle_by_time
                else "PARTIAL_ROW_QUARANTINE_AND_STRUCTURAL_FAILURE"
                if quarantined_rows else "FAILED"
            ),
            "candle_error_class": type(exc).__name__,
            "candle_error": str(exc)[:1000],
            "effective_start_utc": iso_utc(dt.datetime.fromtimestamp(effective_start, tz=dt.timezone.utc)),
            "opening_time_known": opening_known,
            "partial_opening_day_excluded": partial_opening_day_excluded,
            "candle_rows": 0, "candle_first_utc": None, "candle_last_utc": None,
            "candle_requested_days": expected_days,
            "candle_missing_leading_days_before_first_bar": 0,
            "candle_missing_internal_days": 0,
            "candle_unobserved_trailing_days_after_last_bar": expected_days,
            "candle_trailing_boundary_interpretation": "UNKNOWN; CURRENT STATE IS NOT A DELISTING TIMESTAMP",
            "candle_coverage_status": (
                "ALL_ROWS_QUARANTINED" if quarantined_rows and not candle_by_time
                else "FAILED_INCOMPLETE_REQUEST"
            ),
            "candle_requests": candle_requests, "candle_file": "", "candle_file_sha256": "",
            **quarantine_meta,
            "fatal_access_restriction": False,
        }


def acquire_funding_source(
    client: MEXCClient,
    instrument: dict[str, Any],
    output_dir: pathlib.Path,
    provenance_stream: Any,
) -> dict[str, Any]:
    symbol = instrument["symbol"]
    safe = symbol_filename(symbol)
    funding_requests = 0
    try:
        context = {"data_type": "funding_history", "symbol": symbol, "page": 1}
        funding_payload, funding_raw, _ = request_json_with_provenance(
            client,
            "/api/v1/contract/funding_rate/history",
            {"symbol": symbol, "page_num": 1, "page_size": FUNDING_PAGE_SIZE},
            provenance_stream,
            context,
        )
        try:
            first_meta, first_rows = validate_funding_page(funding_payload, symbol, 1)
        except Exception as exc:
            capture_validation_failure(output_dir, provenance_stream, funding_raw, context, exc)
            raise
        funding_requests = 1
        all_funding_rows = list(first_rows)
        expected_pages = first_meta["total_pages"]
        if expected_pages == 0 and first_meta["total_count"] != 0:
            raise AcquisitionError(f"{symbol}: total_pages=0 but total_count is non-zero")
        if expected_pages > 0 and expected_pages < 1:
            raise AcquisitionError(f"{symbol}: invalid funding total_pages={expected_pages}")
        for page in range(2, expected_pages + 1):
            context = {"data_type": "funding_history", "symbol": symbol, "page": page}
            payload, raw, _ = request_json_with_provenance(
                client,
                "/api/v1/contract/funding_rate/history",
                {"symbol": symbol, "page_num": page, "page_size": FUNDING_PAGE_SIZE},
                provenance_stream,
                context,
            )
            try:
                page_meta, page_rows = validate_funding_page(payload, symbol, page)
                if page_meta["total_count"] != first_meta["total_count"] or page_meta["total_pages"] != expected_pages:
                    raise AcquisitionError(f"{symbol}: funding pagination metadata changed during retrieval")
            except Exception as exc:
                capture_validation_failure(output_dir, provenance_stream, raw, context, exc)
                raise
            all_funding_rows.extend(page_rows)
            funding_requests += 1
        if len(all_funding_rows) != first_meta["total_count"]:
            raise AcquisitionError(
                f"{symbol}: funding row-count mismatch: collected {len(all_funding_rows)}, expected {first_meta['total_count']}"
            )
        funding_by_time: dict[int, dict[str, Any]] = {}
        duplicate_funding = 0
        for row in all_funding_rows:
            ts = row["settle_time_ms"]
            previous = funding_by_time.get(ts)
            if previous is not None:
                if previous["funding_rate"] != row["funding_rate"]:
                    raise AcquisitionError(f"{symbol}: conflicting duplicate funding timestamp {ts}")
                duplicate_funding += 1
            else:
                funding_by_time[ts] = row
        if duplicate_funding:
            raise AcquisitionError(f"{symbol}: {duplicate_funding} duplicate funding settlement timestamps")
        funding_rows = [funding_by_time[key] for key in sorted(funding_by_time)]
        for row in funding_rows:
            row["settle_time_utc"] = iso_utc(dt.datetime.fromtimestamp(row["settle_time_ms"] / 1000, tz=dt.timezone.utc))
        funding_path = output_dir / "funding" / f"{safe}.csv.gz"
        write_gzip_csv(funding_path, ["symbol", "settle_time_ms", "settle_time_utc", "funding_rate"], funding_rows)
        return {
            "funding_source_status": "COMPLETED",
            "funding_error_class": "",
            "funding_error": "",
            "funding_rows": len(funding_rows),
            "funding_total_count_reported": first_meta["total_count"],
            "funding_total_pages_reported": expected_pages,
            "funding_first_settle_utc": funding_rows[0]["settle_time_utc"] if funding_rows else None,
            "funding_last_settle_utc": funding_rows[-1]["settle_time_utc"] if funding_rows else None,
            "funding_requests": funding_requests,
            "funding_duplicate_rows": duplicate_funding,
            "funding_count_reconciliation": "PASS",
            "funding_file": str(funding_path.relative_to(output_dir)),
            "funding_file_sha256": file_sha256(funding_path),
            "funding_availability_time": "NOT_PROVIDED_BY_ENDPOINT",
            "fatal_access_restriction": False,
        }
    except FatalAccessError as exc:
        return {
            "funding_source_status": "FAILED_FATAL_ACCESS_RESTRICTION",
            "funding_error_class": type(exc).__name__,
            "funding_error": str(exc),
            "funding_rows": 0, "funding_total_count_reported": None, "funding_total_pages_reported": None,
            "funding_first_settle_utc": None, "funding_last_settle_utc": None,
            "funding_requests": funding_requests, "funding_duplicate_rows": 0,
            "funding_count_reconciliation": "NOT_ESTABLISHED",
            "funding_file": "", "funding_file_sha256": "",
            "funding_availability_time": "NOT_PROVIDED_BY_ENDPOINT",
            "fatal_access_restriction": True,
        }
    except Exception as exc:
        return {
            "funding_source_status": "FAILED",
            "funding_error_class": type(exc).__name__,
            "funding_error": str(exc)[:1000],
            "funding_rows": 0, "funding_total_count_reported": None, "funding_total_pages_reported": None,
            "funding_first_settle_utc": None, "funding_last_settle_utc": None,
            "funding_requests": funding_requests, "funding_duplicate_rows": 0,
            "funding_count_reconciliation": "NOT_ESTABLISHED",
            "funding_file": "", "funding_file_sha256": "",
            "funding_availability_time": "NOT_PROVIDED_BY_ENDPOINT",
            "fatal_access_restriction": False,
        }


def acquisition_for_symbol(
    client: MEXCClient,
    instrument: dict[str, Any],
    start_epoch: int,
    end_epoch: int,
    output_dir: pathlib.Path,
    provenance_stream: Any,
    prior_candle: dict[str, Any] | None = None,
    prior_funding: dict[str, Any] | None = None,
) -> dict[str, Any]:
    symbol = instrument["symbol"]
    if instrument["future_type"] != 1:
        raise AcquisitionError(f"{symbol}: refusing to acquire a non-perpetual contract as a perpetual")

    candle = prior_candle if prior_candle is not None else acquire_candle_source(
        client, instrument, start_epoch, end_epoch, output_dir, provenance_stream
    )
    fatal_access = bool(candle.get("fatal_access_restriction"))
    if fatal_access:
        funding = {
            "funding_source_status": "NOT_ATTEMPTED_FATAL_ACCESS_RESTRICTION",
            "funding_error_class": "",
            "funding_error": "",
            "funding_rows": 0, "funding_total_count_reported": None, "funding_total_pages_reported": None,
            "funding_first_settle_utc": None, "funding_last_settle_utc": None,
            "funding_requests": 0, "funding_duplicate_rows": 0,
            "funding_count_reconciliation": "NOT_ESTABLISHED",
            "funding_file": "", "funding_file_sha256": "",
            "funding_availability_time": "NOT_PROVIDED_BY_ENDPOINT",
            "fatal_access_restriction": True,
        }
    else:
        funding = prior_funding if prior_funding is not None else acquire_funding_source(
            client, instrument, output_dir, provenance_stream
        )
        fatal_access = bool(funding.get("fatal_access_restriction"))

    candle_ok = candle.get("candle_source_status") in ("COMPLETED", "REUSED_VALIDATED")
    funding_ok = funding.get("funding_source_status") in ("COMPLETED", "REUSED_VALIDATED")
    if candle_ok and funding_ok:
        instrument_status = "COMPLETED"
    elif fatal_access:
        instrument_status = "FAILED_FATAL_ACCESS_RESTRICTION"
    else:
        instrument_status = "PARTIAL_SOURCE_FAILURE"

    return {
        "symbol": symbol,
        "future_type": instrument["future_type"],
        "state_at_catalogue_snapshot": instrument["state"],
        "state_label_at_catalogue_snapshot": instrument["state_label"],
        "opening_time_utc": instrument["opening_time_utc"],
        "requested_start_utc": iso_utc(dt.datetime.fromtimestamp(start_epoch, tz=dt.timezone.utc)),
        "end_exclusive_utc": iso_utc(dt.datetime.fromtimestamp(end_epoch, tz=dt.timezone.utc)),
        **candle,
        **funding,
        "instrument_execution_status": instrument_status,
        "fatal_access_restriction": fatal_access,
        "historical_eligibility": "OPENING_TIME_AND_CURRENT_STATUS_ONLY; DELISTING_HISTORY_UNRESOLVED",
    }

def run_snapshot(args: argparse.Namespace) -> int:
    output_dir = pathlib.Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    client = MEXCClient()
    snapshot, _ = save_snapshot(client, output_dir, os.getenv("GITHUB_SHA"))
    manifest = json.loads((output_dir / "manifest.json").read_text(encoding="utf-8"))
    print(json.dumps(manifest, indent=2, sort_keys=True))
    return 0 if manifest["catalogue_integrity"] == "PASS" else 1


def _artifact_file(root: pathlib.Path, relative: str) -> pathlib.Path:
    candidate = pathlib.PurePosixPath(relative)
    if candidate.is_absolute() or ".." in candidate.parts or not candidate.parts:
        raise AcquisitionError(f"unsafe prior-artifact path: {relative!r}")
    path = root.joinpath(*candidate.parts)
    try:
        path.resolve().relative_to(root.resolve())
    except ValueError as exc:
        raise AcquisitionError(f"prior-artifact path escapes its root: {relative!r}") from exc
    return path


def _verify_manifest_file(root: pathlib.Path, descriptor: dict[str, Any], label: str) -> pathlib.Path:
    if not isinstance(descriptor, dict):
        raise AcquisitionError(f"prior manifest is missing {label} file metadata")
    path = _artifact_file(root, str(descriptor.get("path", "")))
    if not path.is_file():
        raise AcquisitionError(f"prior artifact is missing {label}: {descriptor.get('path')!r}")
    if path.stat().st_size != as_int(descriptor.get("bytes"), f"{label}.bytes"):
        raise AcquisitionError(f"prior {label} byte count mismatch")
    expected = str(descriptor.get("sha256", "")).lower()
    if not re.fullmatch(r"[0-9a-f]{64}", expected) or file_sha256(path) != expected:
        raise AcquisitionError(f"prior {label} SHA-256 mismatch")
    return path


def load_resume_state(
    prior_dir: pathlib.Path,
    expected_run_id: str,
    expected_source_commit: str,
    expected_script_sha256: str,
    expected_artifact_sha256: str,
    start_epoch: int,
    end_epoch: int,
) -> tuple[dict[str, Any], list[dict[str, Any]], dict[str, dict[str, Any]], dict[str, Any]]:
    """Validate the prior run and pin recovery to its exact point-in-time catalogue."""
    manifest_path = prior_dir / "manifest.json"
    if not manifest_path.is_file():
        raise AcquisitionError("prior artifact is missing manifest.json")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if str(manifest.get("run_id")) != str(expected_run_id):
        raise AcquisitionError("prior run ID does not match the explicitly requested recovery parent")
    if manifest.get("source_commit_sha") != expected_source_commit:
        raise AcquisitionError("prior source commit does not match the explicitly requested recovery parent")
    if manifest.get("script_sha256") != expected_script_sha256:
        raise AcquisitionError("prior acquisition script SHA-256 does not match the expected source version")
    if manifest.get("requested_start_utc") != iso_utc(dt.datetime.fromtimestamp(start_epoch, tz=dt.timezone.utc)):
        raise AcquisitionError("prior candle start does not match the recovery request")
    if manifest.get("requested_end_exclusive_utc") != iso_utc(dt.datetime.fromtimestamp(end_epoch, tz=dt.timezone.utc)):
        raise AcquisitionError("prior candle end does not match the recovery request")
    artifact_hash = str(expected_artifact_sha256).lower()
    if not re.fullmatch(r"[0-9a-f]{64}", artifact_hash):
        raise AcquisitionError("expected prior artifact SHA-256 must be a 64-character hexadecimal digest")

    _verify_manifest_file(prior_dir, manifest.get("coverage_file"), "coverage.csv")
    _verify_manifest_file(prior_dir, manifest.get("source_requests_file"), "source_requests.jsonl")
    snapshot_manifest_path = prior_dir / "catalogue_snapshot_manifest.json"
    if not snapshot_manifest_path.is_file():
        raise AcquisitionError("prior artifact is missing catalogue_snapshot_manifest.json")
    snapshot_manifest = json.loads(snapshot_manifest_path.read_text(encoding="utf-8"))
    expected_snapshot_source_commit = manifest.get("catalogue_snapshot_source_commit_sha") or expected_source_commit
    if snapshot_manifest.get("source_commit_sha") != expected_snapshot_source_commit:
        raise AcquisitionError("prior catalogue snapshot source commit does not match the manifest's pinned catalogue lineage")
    snapshot_file = _verify_manifest_file(prior_dir, snapshot_manifest.get("snapshot_file"), "catalogue snapshot")

    snapshot_header: dict[str, Any] | None = None
    instruments: list[dict[str, Any]] = []
    with gzip.open(snapshot_file, "rt", encoding="utf-8") as stream:
        for line_number, line in enumerate(stream, start=1):
            if not line.strip():
                continue
            record = json.loads(line)
            if line_number == 1:
                if record.get("record_type") != "snapshot_header":
                    raise AcquisitionError("prior catalogue snapshot does not begin with a snapshot header")
                snapshot_header = record
            elif record.get("record_type") == "instrument":
                instruments.append(record)
            else:
                raise AcquisitionError(f"unexpected prior catalogue record at line {line_number}")
    if snapshot_header is None:
        raise AcquisitionError("prior catalogue snapshot is empty")
    if snapshot_header.get("snapshot_id") != manifest.get("catalogue_snapshot_id"):
        raise AcquisitionError("prior acquisition manifest and catalogue snapshot IDs do not match")
    summary = snapshot_header.get("summary", {})
    if summary.get("future_type_unknown_records") != 0:
        raise AcquisitionError("prior catalogue contains unclassified contract types")
    perpetuals = [row for row in instruments if row.get("future_type") == 1]
    symbols = [str(row.get("symbol", "")) for row in perpetuals]
    if not symbols or len(symbols) != len(set(symbols)) or len(perpetuals) != summary.get("perpetual_records"):
        raise AcquisitionError("prior catalogue perpetual rows are empty, duplicated or inconsistent")

    coverage_path = prior_dir / "coverage.csv"
    with coverage_path.open("r", encoding="utf-8", newline="") as stream:
        coverage_rows = list(csv.DictReader(stream))
    coverage_symbols = [str(row.get("symbol", "")) for row in coverage_rows]
    if len(coverage_rows) != len(perpetuals) or len(coverage_symbols) != len(set(coverage_symbols)):
        raise AcquisitionError("prior coverage does not contain exactly one unique row per perpetual")
    if set(coverage_symbols) != set(symbols):
        raise AcquisitionError("prior coverage symbols do not reconcile exactly to the pinned perpetual catalogue")
    coverage_by_symbol = {row["symbol"]: row for row in coverage_rows}
    prior_info = {
        "run_id": str(expected_run_id),
        "source_commit_sha": expected_source_commit,
        "script_sha256": expected_script_sha256,
        "artifact_sha256": artifact_hash,
        "manifest_sha256": file_sha256(manifest_path),
        "catalogue_snapshot_id": snapshot_header["snapshot_id"],
        "perpetual_count": len(perpetuals),
        "reused_candle_sources": 0,
        "reused_funding_sources": 0,
        "rejected_candle_sources": 0,
        "rejected_funding_sources": 0,
    }
    return snapshot_header, perpetuals, coverage_by_symbol, prior_info


def reuse_prior_source(
    prior_dir: pathlib.Path,
    output_dir: pathlib.Path,
    prior_row: dict[str, Any],
    instrument: dict[str, Any],
    prefix: str,
    start_epoch: int,
    end_epoch: int,
) -> tuple[dict[str, Any] | None, str]:
    """Reuse only a fully completed source with a valid hash and independently parsed contents."""
    symbol = instrument["symbol"]
    source_status = prior_row.get(f"{prefix}_source_status")
    if not source_status and prior_row.get("instrument_execution_status") == "COMPLETED":
        source_status = "COMPLETED"
    if source_status not in ("COMPLETED", "REUSED_VALIDATED"):
        return None, f"NOT_REUSABLE_PRIOR_STATUS:{source_status or prior_row.get('instrument_execution_status') or 'UNKNOWN'}"

    relative = str(prior_row.get(f"{prefix}_file") or "")
    expected_hash = str(prior_row.get(f"{prefix}_file_sha256") or "").lower()
    expected_folder = "candles" if prefix == "candle" else "funding"
    try:
        path = _artifact_file(prior_dir, relative)
        if not relative.startswith(expected_folder + "/") or not path.is_file():
            raise AcquisitionError("prior source file missing or stored outside its expected directory")
        if not re.fullmatch(r"[0-9a-f]{64}", expected_hash) or file_sha256(path) != expected_hash:
            raise AcquisitionError("prior source file SHA-256 mismatch")
        if prefix == "candle":
            effective_start = parse_utc(
                str(prior_row.get("effective_start_utc") or prior_row.get("requested_start_utc")),
                midnight_required=True,
            )
            previous_times: list[int] = []
            rows_count = 0
            with gzip.open(path, "rt", encoding="utf-8", newline="") as stream:
                reader = csv.DictReader(stream)
                if reader.fieldnames != KLINE_COLUMNS:
                    raise AcquisitionError("prior candle file has an unexpected schema")
                for row in reader:
                    timestamp = as_int(row.get("time"), f"{symbol}.prior.time")
                    if timestamp < int(effective_start.timestamp()) or timestamp >= end_epoch or timestamp % 86400:
                        raise AcquisitionError("prior candle timestamp is outside the recovery window or not UTC-midnight aligned")
                    if previous_times and timestamp <= previous_times[-1]:
                        raise AcquisitionError("prior candle timestamps are duplicate or out of order")
                    values = {key: as_finite_float(row.get(key), f"{symbol}.prior.{key}") for key in ("open", "high", "low", "close", "vol")}
                    if min(values["open"], values["high"], values["low"], values["close"]) <= 0 or values["vol"] < 0:
                        raise AcquisitionError("prior candle contains non-positive OHLC or negative volume")
                    if values["high"] < max(values["open"], values["close"], values["low"]):
                        raise AcquisitionError("prior candle violates the strict high invariant")
                    if values["low"] > min(values["open"], values["close"], values["high"]):
                        raise AcquisitionError("prior candle violates the strict low invariant")
                    if row.get("amount") not in (None, ""):
                        as_finite_float(row["amount"], f"{symbol}.prior.amount")
                    previous_times.append(timestamp)
                    rows_count += 1
            if rows_count != as_int(prior_row.get("candle_rows"), f"{symbol}.prior.candle_rows"):
                raise AcquisitionError("prior candle file row count does not match coverage")
            expected_first = prior_row.get("candle_first_utc") or ""
            expected_last = prior_row.get("candle_last_utc") or ""
            actual_first = iso_utc(dt.datetime.fromtimestamp(previous_times[0], tz=dt.timezone.utc)) if previous_times else ""
            actual_last = iso_utc(dt.datetime.fromtimestamp(previous_times[-1], tz=dt.timezone.utc)) if previous_times else ""
            if actual_first != expected_first or actual_last != expected_last:
                raise AcquisitionError("prior candle first/last timestamps do not match coverage")
            destination = output_dir / "candles" / f"{symbol_filename(symbol)}.csv.gz"
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(path, destination)

            quarantine_count = as_int(
                prior_row.get("candle_quarantined_rows", 0),
                f"{symbol}.prior.candle_quarantined_rows",
            )
            quarantine_metadata: dict[str, Any] = {
                "candle_validation_status": prior_row.get("candle_validation_status") or "PASS",
                "candle_quarantined_rows": quarantine_count,
                "candle_quarantine_file": "",
                "candle_quarantine_file_sha256": "",
                "candle_quarantine_reason_counts": prior_row.get("candle_quarantine_reason_counts") or "{}",
                "candle_raw_validation_captures": prior_row.get("candle_raw_validation_captures") or "[]",
            }
            if quarantine_count:
                quarantine_relative = str(prior_row.get("candle_quarantine_file") or "")
                quarantine_hash = str(prior_row.get("candle_quarantine_file_sha256") or "").lower()
                if not quarantine_relative.startswith("quarantine/"):
                    raise AcquisitionError("prior candle quarantine file is missing or stored outside quarantine/")
                quarantine_source = _artifact_file(prior_dir, quarantine_relative)
                if (
                    not quarantine_source.is_file()
                    or not re.fullmatch(r"[0-9a-f]{64}", quarantine_hash)
                    or file_sha256(quarantine_source) != quarantine_hash
                ):
                    raise AcquisitionError("prior candle quarantine file is missing or its SHA-256 does not match")
                quarantined_records = []
                with quarantine_source.open("r", encoding="utf-8") as stream:
                    for line_number, line in enumerate(stream, start=1):
                        if not line.strip():
                            continue
                        record = json.loads(line)
                        if not isinstance(record, dict) or record.get("symbol") != symbol:
                            raise AcquisitionError("prior candle quarantine contains an invalid or mismatched symbol")
                        timestamp = as_int(record.get("time"), f"{symbol}.prior.quarantine.time[{line_number}]")
                        if timestamp < int(effective_start.timestamp()) or timestamp >= end_epoch or timestamp % 86400:
                            raise AcquisitionError("prior quarantined candle timestamp is outside the recovery window")
                        if not record.get("reason") or not isinstance(record.get("raw_ohlcv"), dict):
                            raise AcquisitionError("prior candle quarantine record is missing reason-coded raw OHLCV evidence")
                        quarantined_records.append(record)
                if len(quarantined_records) != quarantine_count:
                    raise AcquisitionError("prior candle quarantine row count does not match coverage")
                reason_counts = json.loads(str(quarantine_metadata["candle_quarantine_reason_counts"]))
                if not isinstance(reason_counts, dict) or sum(as_int(value, "quarantine.reason_count") for value in reason_counts.values()) != quarantine_count:
                    raise AcquisitionError("prior candle quarantine reason counts do not reconcile")

                raw_captures = json.loads(str(quarantine_metadata["candle_raw_validation_captures"]))
                if not isinstance(raw_captures, list) or not raw_captures:
                    raise AcquisitionError("prior candle quarantine is missing raw-response capture references")
                captured_rows = 0
                for capture in raw_captures:
                    if not isinstance(capture, dict):
                        raise AcquisitionError("prior raw-validation capture reference is malformed")
                    capture_relative = str(capture.get("capture_path") or "")
                    capture_hash = str(capture.get("capture_sha256") or "").lower()
                    if not capture_relative.startswith("raw/validation_failures/"):
                        raise AcquisitionError("prior raw-validation capture is stored outside the validation-failure directory")
                    capture_source = _artifact_file(prior_dir, capture_relative)
                    if (
                        not capture_source.is_file()
                        or not re.fullmatch(r"[0-9a-f]{64}", capture_hash)
                        or file_sha256(capture_source) != capture_hash
                    ):
                        raise AcquisitionError("prior raw-validation capture is missing or its SHA-256 does not match")
                    capture_destination = output_dir / capture_relative
                    capture_destination.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copyfile(capture_source, capture_destination)
                    if file_sha256(capture_destination) != capture_hash:
                        raise AcquisitionError("copied raw-validation capture failed its SHA-256 check")
                    captured_rows += as_int(capture.get("quarantined_row_count"), "capture.quarantined_row_count")
                if captured_rows != quarantine_count:
                    raise AcquisitionError("prior raw-response captures do not reconcile to quarantined candle rows")

                quarantine_destination = output_dir / quarantine_relative
                quarantine_destination.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(quarantine_source, quarantine_destination)
                quarantine_metadata.update({
                    "candle_quarantine_file": str(quarantine_destination.relative_to(output_dir)),
                    "candle_quarantine_file_sha256": file_sha256(quarantine_destination),
                    "candle_raw_validation_captures": json.dumps(raw_captures, sort_keys=True),
                })

            keys = (
                "effective_start_utc", "opening_time_known", "partial_opening_day_excluded",
                "candle_rows", "candle_first_utc", "candle_last_utc", "candle_requested_days",
                "candle_missing_leading_days_before_first_bar", "candle_missing_internal_days",
                "candle_unobserved_trailing_days_after_last_bar", "candle_trailing_boundary_interpretation",
                "candle_coverage_status", "candle_requests",
            )
            result = {key: prior_row.get(key) for key in keys}
            result.update(quarantine_metadata)
            for boolean_key in ("opening_time_known", "partial_opening_day_excluded"):
                value = result.get(boolean_key)
                if isinstance(value, str):
                    result[boolean_key] = value.strip().lower() == "true"
            result.update({
                "candle_source_status": "REUSED_VALIDATED",
                "candle_error_class": "",
                "candle_error": "",
                "candle_file": str(destination.relative_to(output_dir)),
                "candle_file_sha256": file_sha256(destination),
                "fatal_access_restriction": False,
            })
            return result, "REUSED_VALIDATED"

        if prior_row.get("funding_count_reconciliation") != "PASS" or as_int(
            prior_row.get("funding_duplicate_rows", 0), f"{symbol}.prior.funding_duplicate_rows"
        ) != 0:
            raise AcquisitionError("prior funding pagination or duplicate-row reconciliation did not pass")
        total_count = as_int(prior_row.get("funding_total_count_reported"), f"{symbol}.prior.funding_total_count_reported")
        total_pages = as_int(prior_row.get("funding_total_pages_reported"), f"{symbol}.prior.funding_total_pages_reported")
        if total_count < 0 or total_pages != (math.ceil(total_count / FUNDING_PAGE_SIZE) if total_count else 0):
            raise AcquisitionError("prior funding page totals are inconsistent with the documented page size")
        previous_times: list[int] = []
        rows_count = 0
        with gzip.open(path, "rt", encoding="utf-8", newline="") as stream:
            reader = csv.DictReader(stream)
            expected_columns = ["symbol", "settle_time_ms", "settle_time_utc", "funding_rate"]
            if reader.fieldnames != expected_columns:
                raise AcquisitionError("prior funding file has an unexpected schema")
            for row in reader:
                if row.get("symbol") != symbol:
                    raise AcquisitionError("prior funding file contains a different symbol")
                timestamp = as_int(row.get("settle_time_ms"), f"{symbol}.prior.settle_time_ms")
                timestamp_utc = iso_utc(dt.datetime.fromtimestamp(timestamp / 1000, tz=dt.timezone.utc))
                if row.get("settle_time_utc") != timestamp_utc:
                    raise AcquisitionError("prior funding settlement timestamp and UTC text disagree")
                if previous_times and timestamp <= previous_times[-1]:
                    raise AcquisitionError("prior funding timestamps are duplicate or out of order")
                as_finite_float(row.get("funding_rate"), f"{symbol}.prior.funding_rate")
                previous_times.append(timestamp)
                rows_count += 1
        if rows_count != total_count or rows_count != as_int(prior_row.get("funding_rows"), f"{symbol}.prior.funding_rows"):
            raise AcquisitionError("prior funding file row count does not match pagination metadata")
        actual_first = iso_utc(dt.datetime.fromtimestamp(previous_times[0] / 1000, tz=dt.timezone.utc)) if previous_times else None
        actual_last = iso_utc(dt.datetime.fromtimestamp(previous_times[-1] / 1000, tz=dt.timezone.utc)) if previous_times else None
        if actual_first != prior_row.get("funding_first_settle_utc") or actual_last != prior_row.get("funding_last_settle_utc"):
            raise AcquisitionError("prior funding first/last settlements do not match coverage")
        destination = output_dir / "funding" / f"{symbol_filename(symbol)}.csv.gz"
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(path, destination)
        keys = (
            "funding_rows", "funding_total_count_reported", "funding_total_pages_reported",
            "funding_first_settle_utc", "funding_last_settle_utc", "funding_requests",
            "funding_duplicate_rows", "funding_count_reconciliation", "funding_availability_time",
        )
        result = {key: prior_row.get(key) for key in keys}
        result.update({
            "funding_source_status": "REUSED_VALIDATED",
            "funding_error_class": "",
            "funding_error": "",
            "funding_file": str(destination.relative_to(output_dir)),
            "funding_file_sha256": file_sha256(destination),
            "fatal_access_restriction": False,
        })
        return result, "REUSED_VALIDATED"
    except (OSError, EOFError, ValueError, AcquisitionError, KeyError) as exc:
        return None, f"REJECTED_PRIOR_SOURCE:{type(exc).__name__}:{str(exc)[:300]}"


def run_historical(args: argparse.Namespace) -> int:
    output_dir = pathlib.Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    if any(output_dir.iterdir()):
        raise AcquisitionError(f"output directory must be empty to prevent mixed or duplicate recovery outputs: {output_dir}")
    start = parse_utc(args.start_utc, midnight_required=True)
    end = parse_utc(args.end_utc, midnight_required=True) if args.end_utc else day_floor(utc_now())
    if start >= end:
        raise AcquisitionError("start_utc must be earlier than the exclusive end_utc")
    start_epoch, end_epoch = int(start.timestamp()), int(end.timestamp())

    client = MEXCClient()
    prior_coverage: dict[str, dict[str, Any]] = {}
    resume_info: dict[str, Any] | None = None
    if args.resume_from:
        required = (args.resume_run_id, args.resume_source_commit, args.resume_script_sha256, args.resume_artifact_sha256)
        if any(not value for value in required):
            raise AcquisitionError("resumption requires exact prior run ID, source commit, script SHA-256 and artifact SHA-256")
        prior_dir = pathlib.Path(args.resume_from)
        snapshot, instruments, prior_coverage, resume_info = load_resume_state(
            prior_dir,
            str(args.resume_run_id),
            str(args.resume_source_commit),
            str(args.resume_script_sha256),
            str(args.resume_artifact_sha256),
            start_epoch,
            end_epoch,
        )
        shutil.copy2(prior_dir / "catalogue_snapshot.jsonl.gz", output_dir / "catalogue_snapshot.jsonl.gz")
        shutil.copy2(prior_dir / "catalogue_snapshot_manifest.json", output_dir / "catalogue_snapshot_manifest.json")
        raw_dir = prior_dir / "raw"
        if raw_dir.is_dir():
            shutil.copytree(raw_dir, output_dir / "raw", dirs_exist_ok=True)
        perpetuals = instruments
    else:
        snapshot, instruments = save_snapshot(client, output_dir, os.getenv("GITHUB_SHA"))
        catalogue_manifest_path = output_dir / "manifest.json"
        (output_dir / "catalogue_snapshot_manifest.json").write_text(
            catalogue_manifest_path.read_text(encoding="utf-8"), encoding="utf-8"
        )
        perpetuals = [item for item in instruments if item["future_type"] == 1]
        unclassified_items = [item for item in instruments if item["future_type"] not in FUTURE_TYPE_LABELS]
        if unclassified_items or not perpetuals:
            rows = [{
                "symbol": item["symbol"],
                "future_type": item["future_type"],
                "state_at_catalogue_snapshot": item["state"],
                "state_label_at_catalogue_snapshot": item["state_label"],
                "opening_time_utc": item["opening_time_utc"],
                "instrument_execution_status": "NOT_ATTEMPTED_UNCLASSIFIED_CATALOGUE",
                "candle_source_status": "NOT_ATTEMPTED_UNCLASSIFIED_CATALOGUE",
                "funding_source_status": "NOT_ATTEMPTED_UNCLASSIFIED_CATALOGUE",
                "error": "Perpetual eligibility cannot be determined without valid futureType classification for every catalogue row.",
            } for item in instruments]
            coverage_path = output_dir / "coverage.csv"
            fields = sorted({key for row in rows for key in row})
            with coverage_path.open("w", encoding="utf-8", newline="") as stream:
                writer = csv.DictWriter(stream, fieldnames=fields, extrasaction="ignore")
                writer.writeheader()
                writer.writerows(rows)
            write_json(output_dir / "coverage.json", rows)
            manifest = {
                "schema_version": 1,
                "task": "MEXC historical perpetual candles and funding acquisition",
                "run_id": os.getenv("GITHUB_RUN_ID"),
                "source_commit_sha": os.getenv("GITHUB_SHA"),
                "retrieved_at_utc": iso_utc(utc_now()),
                "base_url": BASE_URL,
                "execution_status": "FAILED_CATALOGUE_CLASSIFICATION",
                "source_acceptance": "NOT_ESTABLISHED",
                "historical_universe_acceptance": "NOT_ESTABLISHED",
                "perpetual_catalogue_count": len(perpetuals),
                "unclassified_catalogue_symbols": [item["symbol"] for item in unclassified_items],
                "catalogue_summary": snapshot["summary"],
                "coverage_file": {"path": "coverage.csv", "sha256": file_sha256(coverage_path)},
                "limitations": [
                    "No historical market-data request was attempted because catalogue futureType classification was incomplete.",
                    "The full catalogue snapshot and all unclassified rows were retained; no symbols were silently dropped.",
                    "Historical eligibility before the first retained catalogue snapshot remains unknown.",
                ],
            }
            write_json(output_dir / "manifest.json", manifest)
            print(json.dumps(manifest, indent=2, sort_keys=True))
            return 1

    if not perpetuals or any(item.get("future_type") != 1 for item in perpetuals):
        raise AcquisitionError("recovery catalogue includes no perpetuals or an unclassified/non-perpetual row")
    safe_names = [symbol_filename(item["symbol"]) for item in perpetuals]
    if len(safe_names) != len(set(safe_names)):
        raise AcquisitionError("symbol-to-filename normalization produced collisions")

    provenance_path = output_dir / "source_requests.jsonl"
    provenance_path.parent.mkdir(parents=True, exist_ok=True)
    coverage: list[dict[str, Any]] = []
    with provenance_path.open("w", encoding="utf-8") as provenance:
        for index, instrument in enumerate(perpetuals, start=1):
            symbol = instrument["symbol"]
            prior_row = prior_coverage.get(symbol, {})
            if resume_info is not None and not prior_row:
                raise AcquisitionError(f"prior coverage is missing pinned catalogue symbol {symbol}")
            if resume_info is not None:
                prior_candle, candle_disposition = reuse_prior_source(
                    pathlib.Path(args.resume_from), output_dir, prior_row, instrument, "candle", start_epoch, end_epoch
                )
                prior_funding, funding_disposition = reuse_prior_source(
                    pathlib.Path(args.resume_from), output_dir, prior_row, instrument, "funding", start_epoch, end_epoch
                )
                resume_info["reused_candle_sources"] += prior_candle is not None
                resume_info["reused_funding_sources"] += prior_funding is not None
                resume_info["rejected_candle_sources"] += candle_disposition.startswith("REJECTED_PRIOR_SOURCE:")
                resume_info["rejected_funding_sources"] += funding_disposition.startswith("REJECTED_PRIOR_SOURCE:")
            else:
                prior_candle = prior_funding = None
                candle_disposition = funding_disposition = "NOT_APPLICABLE"
            item_coverage = acquisition_for_symbol(
                client, instrument, start_epoch, end_epoch, output_dir, provenance,
                prior_candle=prior_candle, prior_funding=prior_funding,
            )
            item_coverage["candle_resume_disposition"] = candle_disposition
            item_coverage["funding_resume_disposition"] = funding_disposition
            coverage.append(item_coverage)
            print(json.dumps({
                "progress": f"{index}/{len(perpetuals)}",
                "symbol": symbol,
                "status": item_coverage["instrument_execution_status"],
                "candle_source": item_coverage.get("candle_source_status"),
                "funding_source": item_coverage.get("funding_source_status"),
            }, sort_keys=True), flush=True)
            if item_coverage.get("fatal_access_restriction"):
                for remaining in perpetuals[index:]:
                    coverage.append({
                        "symbol": remaining["symbol"],
                        "future_type": remaining["future_type"],
                        "state_at_catalogue_snapshot": remaining["state"],
                        "state_label_at_catalogue_snapshot": remaining["state_label"],
                        "opening_time_utc": remaining["opening_time_utc"],
                        "instrument_execution_status": "NOT_ATTEMPTED_AFTER_FATAL_ACCESS_RESTRICTION",
                        "candle_source_status": "NOT_ATTEMPTED_AFTER_FATAL_ACCESS_RESTRICTION",
                        "funding_source_status": "NOT_ATTEMPTED_AFTER_FATAL_ACCESS_RESTRICTION",
                        "candle_resume_disposition": "NOT_ATTEMPTED",
                        "funding_resume_disposition": "NOT_ATTEMPTED",
                    })
                break

    if len(coverage) != len(perpetuals) or len({row["symbol"] for row in coverage}) != len(perpetuals):
        raise AcquisitionError("final coverage does not contain exactly one row for every pinned perpetual")

    coverage_path = output_dir / "coverage.csv"
    fieldnames = sorted({key for row in coverage for key in row})
    with coverage_path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(coverage)
    write_json(output_dir / "coverage.json", coverage)

    successful = [
        row for row in coverage
        if row.get("candle_source_status") in ("COMPLETED", "REUSED_VALIDATED")
        and row.get("funding_source_status") in ("COMPLETED", "REUSED_VALIDATED")
    ]
    failed = [row for row in coverage if row not in successful]
    manifest = {
        "schema_version": 2,
        "task": "MEXC historical perpetual candles and funding acquisition",
        "run_id": os.getenv("GITHUB_RUN_ID"),
        "source_commit_sha": os.getenv("GITHUB_SHA"),
        "retrieved_at_utc": iso_utc(utc_now()),
        "base_url": BASE_URL,
        "requested_start_utc": iso_utc(start),
        "requested_end_exclusive_utc": iso_utc(end),
        "perpetual_catalogue_count": len(perpetuals),
        "perpetuals_completed": len(successful),
        "perpetuals_failed": len(failed),
        "perpetuals_with_candle_source_complete": sum(row.get("candle_source_status") in ("COMPLETED", "REUSED_VALIDATED") for row in coverage),
        "perpetuals_with_funding_source_complete": sum(row.get("funding_source_status") in ("COMPLETED", "REUSED_VALIDATED") for row in coverage),
        "candle_rows_total": sum(int(row.get("candle_rows") or 0) for row in coverage),
        "candle_rows_quarantined_total": sum(int(row.get("candle_quarantined_rows") or 0) for row in coverage),
        "candle_symbols_with_row_quarantine": sum(int(row.get("candle_quarantined_rows") or 0) > 0 for row in coverage),
        "candle_quarantine_reason_counts": {
            reason: sum(
                int(json.loads(row.get("candle_quarantine_reason_counts") or "{}").get(reason, 0))
                for row in coverage
            )
            for reason in sorted({
                reason
                for row in coverage
                for reason in json.loads(row.get("candle_quarantine_reason_counts") or "{}")
            })
        },
        "funding_rows_total": sum(int(row.get("funding_rows") or 0) for row in coverage),
        **funding_reconciliation_summary(coverage, output_dir=output_dir),
        "opening_time_known_count": sum(bool(row.get("opening_time_known")) for row in coverage),
        "historical_delisting_history": "NOT_ESTABLISHED_BY_CURRENT_REST_CATALOGUE",
        "historical_universe_acceptance": "NOT_ESTABLISHED",
        "source_acceptance": "NOT_ESTABLISHED",
        "execution_status": "COMPLETED" if not failed else "PARTIAL_OR_FAILED",
        "failure_symbols": [row["symbol"] for row in failed],
        "limitations": [
            "The REST contract catalogue is a current observation and is not a historical delisting archive.",
            "Daily catalogue snapshots begin when the ledger workflow is first run; pre-ledger eligibility is left-censored.",
            "Opening time is retained only when returned in the REST record and does not establish a delisting timestamp.",
            "Funding settleTime is an event timestamp; the endpoint does not expose publication/availability time.",
            "Internal candle gaps, gaps after a known opening time, and trailing unobserved days are reported separately; trailing days cannot be labelled delisted without dated primary-source status evidence.",
            "The current contract catalogue may not enumerate every previously delisted contract; older symbols require dated MEXC primary-source evidence.",
            "The raw time-series files are distributed as a bounded-retention GitHub Actions artifact; only compact manifests and coverage reports are committed.",
            "A completed source retrieval can still contain explicitly reported missing candle dates; this is not proof of complete historical market coverage.",
            "OHLCV rows that violate row-local invariants are preserved in a reason-coded quarantine with raw-response hashes; no price is repaired or interpolated.",
            "Expected market-session gaps are not inferred without authoritative instrument/session metadata; unclassified gaps remain unresolved.",
        ],
        "catalogue_snapshot_id": snapshot["snapshot_id"],
        "catalogue_snapshot_source_commit_sha": json.loads(
            (output_dir / "catalogue_snapshot_manifest.json").read_text(encoding="utf-8")
        ).get("source_commit_sha"),
        "requests_logged": len(client.request_log),
        "source_requests_file": {
            "path": "source_requests.jsonl",
            "sha256": file_sha256(provenance_path),
            "bytes": provenance_path.stat().st_size,
        },
        "coverage_file": {
            "path": "coverage.csv",
            "sha256": file_sha256(coverage_path),
            "bytes": coverage_path.stat().st_size,
        },
        "catalogue_summary": snapshot["summary"],
        "coverage_summary": {
            "perpetuals_total": len(perpetuals),
            "completed": len(successful),
            "failed_or_partial": len(failed),
            "candle_sources_complete": sum(row.get("candle_source_status") in ("COMPLETED", "REUSED_VALIDATED") for row in coverage),
            "funding_sources_complete": sum(row.get("funding_source_status") in ("COMPLETED", "REUSED_VALIDATED") for row in coverage),
            "candle_rows": sum(int(row.get("candle_rows") or 0) for row in coverage),
            "candle_rows_quarantined": sum(int(row.get("candle_quarantined_rows") or 0) for row in coverage),
            "candle_symbols_with_row_quarantine": sum(int(row.get("candle_quarantined_rows") or 0) > 0 for row in coverage),
            "funding_rows": sum(int(row.get("funding_rows") or 0) for row in coverage),
            "candle_symbols_with_internal_gaps": sum(row.get("candle_coverage_status") == "INTERNAL_GAPS_DETECTED" for row in coverage),
            "candle_symbols_with_leading_gaps_after_known_opening": sum(row.get("candle_coverage_status") == "LEADING_GAP_AFTER_KNOWN_OPENING" for row in coverage),
            "candle_symbols_without_rows": sum(row.get("candle_coverage_status") == "NO_ROWS_RETURNED" for row in coverage),
            "candle_symbols_with_source_failure": sum(row.get("candle_source_status") not in ("COMPLETED", "REUSED_VALIDATED") for row in coverage),
            "funding_symbols_with_source_failure": sum(row.get("funding_source_status") not in ("COMPLETED", "REUSED_VALIDATED") for row in coverage),
        },
        "script_sha256": file_sha256(pathlib.Path(__file__)),
    }
    if resume_info is not None:
        manifest["parent_run_id"] = resume_info["run_id"]
        manifest["parent_source_commit_sha"] = resume_info["source_commit_sha"]
        manifest["parent_artifact_sha256"] = resume_info["artifact_sha256"]
        manifest["parent_manifest_sha256"] = resume_info["manifest_sha256"]
        manifest["resume_summary"] = resume_info
    write_json(output_dir / "manifest.json", manifest)
    print(json.dumps(manifest, indent=2, sort_keys=True))
    return 0 if not failed else 1

def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    subparsers = parser.add_subparsers(dest="command", required=True)
    snapshot = subparsers.add_parser("snapshot", help="capture the current complete MEXC contract catalogue")
    snapshot.add_argument("--output-dir", default="artifacts/mexc-universe-snapshot")
    snapshot.set_defaults(func=run_snapshot)

    historical = subparsers.add_parser("historical", help="retrieve daily candles and every funding page")
    historical.add_argument("--start-utc", required=True, help="inclusive UTC midnight, ISO-8601")
    historical.add_argument("--end-utc", default=None, help="exclusive UTC midnight; defaults to current UTC day start")
    historical.add_argument("--output-dir", default="artifacts/mexc-historical-acquisition")
    historical.add_argument("--resume-from", default=None, help="prior extracted Actions artifact directory; requires all expected-parent flags")
    historical.add_argument("--resume-run-id", default=None, help="exact source Actions run ID")
    historical.add_argument("--resume-source-commit", default=None, help="exact source commit recorded by the prior manifest")
    historical.add_argument("--resume-script-sha256", default=None, help="expected SHA-256 of the prior collector script")
    historical.add_argument("--resume-artifact-sha256", default=None, help="SHA-256 of the prior downloaded ZIP, verified by the workflow")
    historical.set_defaults(func=run_historical)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        return int(args.func(args))
    except AcquisitionError as exc:
        failure = {
            "schema_version": 1,
            "task": (
                "MEXC point-in-time perpetual universe snapshot"
                if args.command == "snapshot"
                else "MEXC historical perpetual candles and funding acquisition"
            ),
            "retrieved_at_utc": iso_utc(utc_now()),
            "source_commit_sha": os.getenv("GITHUB_SHA"),
            "run_id": os.getenv("GITHUB_RUN_ID"),
            "base_url": BASE_URL,
            "execution_status": "FAILED_BEFORE_COMPLETION",
            "source_acceptance": "NOT_ESTABLISHED",
            "historical_universe_acceptance": "NOT_ESTABLISHED",
            "error_class": type(exc).__name__,
            "error": str(exc),
        }
        try:
            output_dir = pathlib.Path(args.output_dir)
            output_dir.mkdir(parents=True, exist_ok=True)
            write_json(output_dir / "manifest.json", failure)
        except OSError as write_error:
            failure["failure_manifest_write_error"] = str(write_error)
        print(json.dumps(failure, indent=2, sort_keys=True))
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
