#!/usr/bin/env python3
"""Read the public MEXC announcement index and preserve futures-related article candidates."""
from __future__ import annotations

import argparse
import base64
import datetime as dt
import gzip
import hashlib
import json
import os
import pathlib
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from typing import Any

API_BASE_URL = "https://api.mexc.com"
ANNOUNCEMENTS_PATH = "/api/v3/announcements"
API_DOCUMENTATION_URL = "https://www.mexc.io/api-docs/spot-v3/mexc-platform/get-announcements"
USER_AGENT = "QFR-MEXC-Announcement-Archive/1.0"
REQUEST_TIMEOUT_SECONDS = 20
MAX_RESPONSE_BYTES = 12 * 1024 * 1024
MAX_ATTEMPTS = 2
MIN_REQUEST_INTERVAL_SECONDS = 0.45  # documented public limit: 5 requests per 2 seconds
DEFAULT_PAGE_SIZE = 100
MAX_PAGES = 2000

FUTURES_TERMS = re.compile(
    r"\b(futures?|perpetual|perp|usdt\s*[-–]?\s*m|usd1\s*[-–]?\s*m|coin\s*[-–]?\s*m|contract\s+trading)\b",
    re.IGNORECASE,
)
DELIST_TERMS = re.compile(r"\b(delisting|delist|remove|removal|suspend(?:ed|sion)?)\b", re.IGNORECASE)
LIST_TERMS = re.compile(r"\b(listing|listed|list|launch|launching|launches)\b", re.IGNORECASE)


class ArchiveError(RuntimeError):
    """The announcement API, pagination or provenance contract failed."""


class FatalAccessError(ArchiveError):
    """An access/legal restriction must stop the collection without bypass."""


def utc_now() -> dt.datetime:
    return dt.datetime.now(dt.timezone.utc).replace(microsecond=0)


def iso_utc(value: dt.datetime) -> str:
    return value.astimezone(dt.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def utc_from_millis(value: Any, field: str) -> str:
    if isinstance(value, bool):
        raise ArchiveError(f"{field}: boolean timestamp is invalid")
    try:
        milliseconds = int(value)
        if milliseconds <= 0:
            raise ValueError("must be positive")
        stamp = dt.datetime.fromtimestamp(milliseconds / 1000, tz=dt.timezone.utc)
    except (TypeError, ValueError, OverflowError, OSError) as exc:
        raise ArchiveError(f"{field}: invalid Unix-millisecond timestamp {value!r}") from exc
    return iso_utc(stamp)


def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def write_json(path: pathlib.Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, sort_keys=True, ensure_ascii=False) + "\n", encoding="utf-8")


def write_deterministic_gzip_jsonl(path: pathlib.Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = "".join(
        json.dumps(row, sort_keys=True, separators=(",", ":"), ensure_ascii=False) + "\n"
        for row in rows
    ).encode("utf-8")
    compressed = gzip.compress(payload, compresslevel=6, mtime=0)
    path.write_bytes(compressed)


def validate_article_record(record: Any, page: int, index: int) -> dict[str, Any]:
    if not isinstance(record, dict):
        raise ArchiveError(f"page {page} record {index}: expected an object")
    title = record.get("title")
    url = record.get("url")
    published_ms = record.get("postTime")
    language = record.get("language")
    if not isinstance(title, str) or not title.strip():
        raise ArchiveError(f"page {page} record {index}: missing title")
    if not isinstance(url, str) or not url.strip():
        raise ArchiveError(f"page {page} record {index}: missing article URL")
    parsed_url = urllib.parse.urlparse(url)
    host = (parsed_url.hostname or "").lower()
    if parsed_url.scheme != "https" or not (host == "mexc.com" or host.endswith(".mexc.com")):
        raise ArchiveError(f"page {page} record {index}: non-MEXC or non-HTTPS article URL {url!r}")
    if parsed_url.username or parsed_url.password:
        raise ArchiveError(f"page {page} record {index}: URL must not contain embedded credentials")
    published_utc = utc_from_millis(published_ms, f"page {page} record {index}.postTime")
    if not isinstance(language, str) or not language.strip():
        raise ArchiveError(f"page {page} record {index}: missing language")
    return {
        "title": title.strip(),
        "url": url,
        "post_time_ms": int(published_ms),
        "post_time_utc": published_utc,
        "language": language,
        "original_record": record,
    }


def classify_futures_announcement(article: dict[str, Any]) -> str | None:
    title = article["title"]
    if not FUTURES_TERMS.search(title):
        return None
    if DELIST_TERMS.search(title):
        return "POSSIBLE_FUTURES_DELISTING"
    if LIST_TERMS.search(title):
        return "POSSIBLE_FUTURES_LISTING"
    return "FUTURES_RELATED_REVIEW_REQUIRED"


def extract_page(payload: Any, requested_page: int) -> tuple[list[dict[str, Any]], int]:
    if not isinstance(payload, dict):
        raise ArchiveError(f"page {requested_page}: response root must be an object")
    if payload.get("code") not in (0, "0"):
        raise ArchiveError(f"page {requested_page}: unexpected API code {payload.get('code')!r}")
    data = payload.get("data")
    if not isinstance(data, list) or len(data) != 1 or not isinstance(data[0], dict):
        raise ArchiveError(f"page {requested_page}: expected data=[{{details,totalPage}}]")
    envelope = data[0]
    details = envelope.get("details")
    if not isinstance(details, list):
        raise ArchiveError(f"page {requested_page}: details must be an array")
    try:
        total_pages = int(envelope.get("totalPage"))
    except (TypeError, ValueError, OverflowError) as exc:
        raise ArchiveError(f"page {requested_page}: invalid totalPage") from exc
    if total_pages < 0 or total_pages > MAX_PAGES:
        raise ArchiveError(f"page {requested_page}: totalPage outside safety bound: {total_pages}")
    return [validate_article_record(item, requested_page, i) for i, item in enumerate(details)], total_pages


class MEXCAnnouncementClient:
    def __init__(self) -> None:
        self.last_request_started = 0.0
        self.request_log: list[dict[str, Any]] = []

    def get_page(self, page: int, language: str, page_size: int) -> tuple[Any, bytes, dict[str, Any]]:
        query = urllib.parse.urlencode({"language": language, "page": page, "limit": page_size})
        url = f"{API_BASE_URL}{ANNOUNCEMENTS_PATH}?{query}"
        last_error: Exception | None = None
        for attempt in range(1, MAX_ATTEMPTS + 1):
            wait = MIN_REQUEST_INTERVAL_SECONDS - (time.monotonic() - self.last_request_started)
            if wait > 0:
                time.sleep(wait)
            started = time.monotonic()
            request_started_utc = iso_utc(utc_now())
            self.last_request_started = started
            request = urllib.request.Request(
                url,
                headers={"Accept": "application/json", "User-Agent": USER_AGENT},
                method="GET",
            )
            try:
                with urllib.request.urlopen(request, timeout=REQUEST_TIMEOUT_SECONDS) as response:
                    effective_url = response.geturl()
                    expected_host = urllib.parse.urlparse(API_BASE_URL).hostname
                    effective_host = urllib.parse.urlparse(effective_url).hostname
                    if effective_host != expected_host:
                        raise ArchiveError(
                            f"unexpected API redirect host {effective_host!r}; expected {expected_host!r}"
                        )
                    raw = response.read(MAX_RESPONSE_BYTES + 1)
                    if len(raw) > MAX_RESPONSE_BYTES:
                        raise ArchiveError(f"page {page}: response exceeds {MAX_RESPONSE_BYTES} bytes")
                    try:
                        payload = json.loads(raw.decode("utf-8-sig"))
                    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
                        raise ArchiveError(f"page {page}: invalid UTF-8 JSON") from exc
                    meta = {
                        "page": page,
                        "language": language,
                        "page_size": page_size,
                        "url": url,
                        "effective_url": effective_url,
                        "http_status": response.status,
                        "content_type": response.headers.get("Content-Type"),
                        "server_date": response.headers.get("Date"),
                        "request_started_utc": request_started_utc,
                        "response_received_utc": iso_utc(utc_now()),
                        "duration_ms": round((time.monotonic() - started) * 1000, 2),
                        "response_bytes": len(raw),
                        "response_sha256": sha256_hex(raw),
                        "attempt": attempt,
                    }
                    self.request_log.append(meta)
                    return payload, raw, meta
            except urllib.error.HTTPError as exc:
                last_error = exc
                if exc.code in (401, 403, 451):
                    raise FatalAccessError(
                        f"announcement API page {page}: access/legal restriction HTTP {exc.code}; no bypass attempted"
                    ) from exc
                if exc.code == 429 or exc.code >= 500:
                    if attempt < MAX_ATTEMPTS:
                        retry_after = exc.headers.get("Retry-After") if exc.headers else None
                        try:
                            delay = min(max(float(retry_after), 1.0), 30.0) if retry_after else 3.0
                        except ValueError:
                            delay = 3.0
                        time.sleep(delay)
                        continue
                    raise ArchiveError(
                        f"announcement API page {page}: HTTP {exc.code} persisted after bounded retries"
                    ) from exc
                body = exc.read(1000).decode("utf-8", errors="replace") if exc.fp else ""
                raise ArchiveError(f"announcement API page {page}: HTTP {exc.code}; {body[:500]!r}") from exc
            except (urllib.error.URLError, TimeoutError, OSError) as exc:
                last_error = exc
                if attempt < MAX_ATTEMPTS:
                    time.sleep(2)
                    continue
                break
        raise ArchiveError(f"announcement API page {page}: bounded request attempts exhausted: {last_error}")


def run_index(args: argparse.Namespace) -> int:
    if args.page_size < 5 or args.page_size > 100 or args.page_size % 5 != 0:
        raise ArchiveError("page_size must be a multiple of 5 between 5 and 100")
    if args.max_pages is not None and args.max_pages < 1:
        raise ArchiveError("max_pages must be at least one")
    output_dir = pathlib.Path(args.output_dir)
    raw_dir = output_dir / "raw"
    raw_dir.mkdir(parents=True, exist_ok=True)

    client = MEXCAnnouncementClient()
    index_by_url: dict[str, dict[str, Any]] = {}
    raw_page_rows: list[dict[str, Any]] = []
    first_page_records, first_page_raw, first_page_meta = client.get_page(1, args.language, args.page_size)
    first_records, total_pages = extract_page(first_page_records, 1)
    if total_pages == 0:
        if first_records:
            raise ArchiveError("page 1 returned records while reporting totalPage=0")
        pages_to_fetch = 1
        reported_empty_archive = True
    else:
        pages_to_fetch = total_pages if args.max_pages is None else min(total_pages, args.max_pages)
        reported_empty_archive = False
    if pages_to_fetch < 1:
        raise ArchiveError("no announcement pages selected")

    def add_page(page: int, records: list[dict[str, Any]], raw: bytes, meta: dict[str, Any]) -> None:
        for record in records:
            previous = index_by_url.get(record["url"])
            if previous is not None and previous != record:
                raise ArchiveError(f"conflicting duplicate announcement URL across pages: {record['url']}")
            index_by_url[record["url"]] = record
        raw_page_rows.append({
            "page": page,
            "request": meta,
            "raw_response_base64": base64.b64encode(raw).decode("ascii"),
            "raw_response_sha256": sha256_hex(raw),
        })

    add_page(1, first_records, first_page_raw, first_page_meta)
    for page in range(2, pages_to_fetch + 1):
        payload, raw, meta = client.get_page(page, args.language, args.page_size)
        records, page_total = extract_page(payload, page)
        if page_total != total_pages:
            raise ArchiveError(
                f"announcement page-count metadata changed during retrieval: page 1={total_pages}, page {page}={page_total}"
            )
        add_page(page, records, raw, meta)
        print(json.dumps({"progress": f"{page}/{pages_to_fetch}", "records_in_page": len(records)}, sort_keys=True), flush=True)

    articles = sorted(index_by_url.values(), key=lambda item: (-item["post_time_ms"], item["url"]))
    candidates: list[dict[str, Any]] = []
    for article in articles:
        candidate_type = classify_futures_announcement(article)
        if candidate_type:
            candidates.append({**article, "candidate_type": candidate_type})

    raw_path = output_dir / "raw_api_pages.jsonl.gz"
    index_path = output_dir / "announcement_index.jsonl.gz"
    candidates_path = output_dir / "futures_announcement_candidates.jsonl.gz"
    write_deterministic_gzip_jsonl(raw_path, raw_page_rows)
    header = {
        "record_type": "index_header",
        "source": "MEXC official public platform announcement API",
        "documentation_url": API_DOCUMENTATION_URL,
        "base_url": API_BASE_URL,
        "endpoint": ANNOUNCEMENTS_PATH,
        "language": args.language,
        "page_size": args.page_size,
        "reported_total_pages": total_pages,
        "pages_retrieved": pages_to_fetch,
        "complete_reported_pagination": pages_to_fetch == total_pages,
        "membership_semantics": "ANNOUNCEMENT_INDEX_METADATA_ONLY",
        "event_acceptance": "NOT_ESTABLISHED",
    }
    write_deterministic_gzip_jsonl(
        index_path,
        [header, *({"record_type": "announcement", **item} for item in articles)],
    )
    write_deterministic_gzip_jsonl(
        candidates_path,
        [{"record_type": "candidate", **item} for item in candidates],
    )
    publication_times = [item["post_time_ms"] for item in articles]
    language_counts: dict[str, int] = {}
    candidate_type_counts: dict[str, int] = {}
    for item in articles:
        language_counts[item["language"]] = language_counts.get(item["language"], 0) + 1
    for item in candidates:
        candidate_type_counts[item["candidate_type"]] = candidate_type_counts.get(item["candidate_type"], 0) + 1
    report = {
        "schema_version": 1,
        "task": "MEXC public futures-related announcement index acquisition",
        "retrieved_at_utc": iso_utc(utc_now()),
        "source_commit_sha": os.getenv("GITHUB_SHA"),
        "workflow_run_id": os.getenv("GITHUB_RUN_ID"),
        "source": "MEXC official public platform announcement API",
        "documentation_url": API_DOCUMENTATION_URL,
        "base_url": API_BASE_URL,
        "endpoint": ANNOUNCEMENTS_PATH,
        "language_requested": args.language,
        "page_size": args.page_size,
        "reported_total_pages": total_pages,
        "pages_retrieved": pages_to_fetch,
        "complete_reported_pagination": pages_to_fetch == total_pages,
        "records_unique_by_url": len(articles),
        "futures_related_title_candidates": len(candidates),
        "candidate_type_counts": candidate_type_counts,
        "language_counts": language_counts,
        "oldest_announcement_posted_at_utc": (
            utc_from_millis(min(publication_times), "oldest postTime") if publication_times else None
        ),
        "newest_announcement_posted_at_utc": (
            utc_from_millis(max(publication_times), "newest postTime") if publication_times else None
        ),
        "request_count": len(client.request_log),
        "request_provenance": client.request_log,
        "raw_pages_archive": {
            "path": raw_path.name,
            "bytes": raw_path.stat().st_size,
            "sha256": sha256_hex(raw_path.read_bytes()),
        },
        "index_archive": {
            "path": index_path.name,
            "bytes": index_path.stat().st_size,
            "sha256": sha256_hex(index_path.read_bytes()),
        },
        "futures_candidates_archive": {
            "path": candidates_path.name,
            "bytes": candidates_path.stat().st_size,
            "sha256": sha256_hex(candidates_path.read_bytes()),
        },
        "reported_empty_archive": reported_empty_archive,
        "candidate_semantics": (
            "Broad title keyword candidates only. Each URL requires article-level content review; "
            "no listing/delisting event date or historical contract eligibility is asserted here."
        ),
        "archive_coverage_limitations": [
            "The API reports a finite announcement index, not a formal guarantee that all historical announcements remain archived.",
            "The index contains title, publication timestamp, URL and language; it does not expose article body content or market-category tags.",
            "A postTime is publication time, not the exchange listing/delisting event time.",
            "A futures-related title may refer to a fee, leverage, funding or other adjustment rather than a contract listing/delisting.",
            "Only article-level, primary-source evidence can establish exact instrument identity and event time.",
            "An absent delisting announcement is not proof that a contract was never delisted.",
        ],
        "index_acceptance": (
            "ALL_REPORTED_PAGES_RETRIEVED" if pages_to_fetch == total_pages else "PARTIAL_BY_REQUEST"
        ),
        "event_history_acceptance": "NOT_ESTABLISHED",
        "historical_universe_acceptance": "NOT_ESTABLISHED",
        "execution_status": "COMPLETED" if pages_to_fetch == total_pages else "PARTIAL_BY_REQUEST",
    }
    write_json(output_dir / "manifest.json", report)
    print(json.dumps(report, indent=2, sort_keys=True))
    return 0 if pages_to_fetch == total_pages else 2


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", default="artifacts/mexc-announcement-archive")
    parser.add_argument("--language", default="en-US")
    parser.add_argument("--page-size", type=int, default=DEFAULT_PAGE_SIZE)
    parser.add_argument("--max-pages", type=int, default=None, help="bounded smoke test; partial runs are never marked complete")
    parser.set_defaults(func=run_index)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        return int(args.func(args))
    except ArchiveError as exc:
        failure = {
            "schema_version": 1,
            "task": "MEXC public futures-related announcement index acquisition",
            "retrieved_at_utc": iso_utc(utc_now()),
            "source_commit_sha": os.getenv("GITHUB_SHA"),
            "workflow_run_id": os.getenv("GITHUB_RUN_ID"),
            "base_url": API_BASE_URL,
            "endpoint": ANNOUNCEMENTS_PATH,
            "execution_status": "FAILED_BEFORE_COMPLETION",
            "index_acceptance": "NOT_ESTABLISHED",
            "event_history_acceptance": "NOT_ESTABLISHED",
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
