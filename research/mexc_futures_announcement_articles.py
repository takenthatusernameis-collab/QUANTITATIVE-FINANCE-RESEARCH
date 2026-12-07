#!/usr/bin/env python3
"""Fetch and conservatively parse MEXC Futures listing/delisting announcement articles."""
from __future__ import annotations

import argparse
import base64
import csv
import datetime as dt
import gzip
import hashlib
import html
import json
import os
import pathlib
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from html.parser import HTMLParser
from typing import Any

API_BASE_URL = "https://api.mexc.com"
ARTICLE_USER_AGENT = "QFR-MEXC-Announcement-Article-Audit/1.0"
REQUEST_TIMEOUT_SECONDS = 20
MAX_RESPONSE_BYTES = 8 * 1024 * 1024
MAX_ATTEMPTS = 2
MIN_REQUEST_INTERVAL_SECONDS = 0.45
MAX_ARTICLES_SAFETY_BOUND = 5000

FUTURES_TAG_RE = re.compile(r"#\s*futures\b", re.IGNORECASE)
STOCKS_TAG_RE = re.compile(r"#\s*stocks\b", re.IGNORECASE)
STOCK_PRODUCT_RE = re.compile(r"\bstock\s+futures?\b|\bstocks?\s+futures?\b", re.IGNORECASE)
PERPETUAL_RE = re.compile(
    r"\bperpetual\s+futures?\b|\b(?:USDT|USDC|USD1|BTC|ETH)\s*[-–]?\s*M\s+futures?\b",
    re.IGNORECASE,
)
MONTH_DATE_RE = re.compile(
    r"\b(?P<month>Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|Jun(?:e)?|Jul(?:y)?|Aug(?:ust)?|Sep(?:t(?:ember)?)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)"
    r"\s+(?P<day>\d{1,2}),?\s+(?P<year>20\d{2})"
    r"(?:,\s*(?P<hour>\d{1,2}):(?P<minute>\d{2}))?\s*(?:\(\s*UTC\s*\)|UTC)?",
    re.IGNORECASE,
)
ISO_DATE_RE = re.compile(
    r"\b(?P<year>20\d{2})-(?P<month>\d{2})-(?P<day>\d{2})"
    r"(?:[ T](?P<hour>\d{2}):(?P<minute>\d{2})(?::\d{2})?(?:\s*(?:Z|UTC))?)?\b",
    re.IGNORECASE,
)
PAIR_SUFFIXES = ("USDT", "USDC", "USD1", "BTC", "ETH", "USD")
TICKER_RE = re.compile(r"^[A-Z0-9\u3400-\u9fff]{1,40}$", re.IGNORECASE)


class ArticleError(RuntimeError):
    """An article request, parsing or evidence invariant failed."""


class FatalAccessError(ArticleError):
    """An access/legal restriction must stop the collection without bypass."""


class ArticleHTMLParser(HTMLParser):
    """Extract visible article text, category links and table cells without external dependencies."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.text_parts: list[str] = []
        self.anchor_text: list[str] = []
        self.anchors: list[dict[str, str]] = []
        self.table_rows: list[list[str]] = []
        self.current_row: list[str] | None = None
        self.current_cell: list[str] | None = None
        self.current_anchor: dict[str, str] | None = None
        self.skip_depth = 0
        self.capture_title_depth = 0
        self.h1_parts: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attrs_dict = {key.lower(): (value or "") for key, value in attrs}
        if tag.lower() in ("script", "style", "noscript", "svg"):
            self.skip_depth += 1
            return
        if self.skip_depth:
            return
        if tag.lower() == "tr":
            self.current_row = []
        elif tag.lower() in ("td", "th"):
            self.current_cell = []
        elif tag.lower() == "a":
            self.current_anchor = {"href": attrs_dict.get("href", ""), "text": ""}

    def handle_endtag(self, tag: str) -> None:
        tag = tag.lower()
        if tag in ("script", "style", "noscript", "svg") and self.skip_depth:
            self.skip_depth -= 1
            return
        if self.skip_depth:
            return
        if tag == "a" and self.current_anchor is not None:
            self.current_anchor["text"] = " ".join(self.current_anchor["text"].split())
            self.anchors.append(self.current_anchor)
            self.current_anchor = None
        elif tag in ("td", "th") and self.current_cell is not None:
            cell = " ".join(" ".join(self.current_cell).split())
            if self.current_row is not None:
                self.current_row.append(cell)
            self.current_cell = None
        elif tag == "tr" and self.current_row is not None:
            if self.current_row:
                self.table_rows.append(self.current_row)
            self.current_row = None

    def handle_data(self, data: str) -> None:
        if self.skip_depth:
            return
        value = " ".join(data.split())
        if not value:
            return
        self.text_parts.append(value)
        if self.current_cell is not None:
            self.current_cell.append(value)
        if self.current_anchor is not None:
            self.current_anchor["text"] += " " + value

    @property
    def text(self) -> str:
        return " ".join(" ".join(self.text_parts).split())


def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def iso_utc(value: dt.datetime) -> str:
    return value.astimezone(dt.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def write_json(path: pathlib.Path, value: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, sort_keys=True, ensure_ascii=False) + "\n", encoding="utf-8")


def write_gzip_jsonl(path: pathlib.Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    raw = "".join(
        json.dumps(row, sort_keys=True, separators=(",", ":"), ensure_ascii=False) + "\n"
        for row in rows
    ).encode("utf-8")
    path.write_bytes(gzip.compress(raw, compresslevel=6, mtime=0))


def month_number(value: str) -> int:
    return dt.datetime.strptime(value[:3].title(), "%b").month


def parse_event_timestamp(value: str) -> tuple[str | None, str | None]:
    """Parse only explicit UTC event-time text; date-only timestamps remain lower precision."""
    match = MONTH_DATE_RE.search(value)
    if match:
        month = month_number(match.group("month"))
        day, year = int(match.group("day")), int(match.group("year"))
        hour = match.group("hour")
        minute = match.group("minute")
        precision = "MINUTE" if hour is not None else "DATE"
        try:
            event = dt.datetime(
                year, month, day,
                int(hour or 0), int(minute or 0),
                tzinfo=dt.timezone.utc,
            )
        except ValueError as exc:
            raise ArticleError(f"invalid event date in article: {match.group(0)!r}") from exc
        return iso_utc(event), precision
    match = ISO_DATE_RE.search(value)
    if match:
        year, month, day = int(match.group("year")), int(match.group("month")), int(match.group("day"))
        hour, minute = match.group("hour"), match.group("minute")
        precision = "MINUTE" if hour is not None else "DATE"
        try:
            event = dt.datetime(
                year, month, day,
                int(hour or 0), int(minute or 0),
                tzinfo=dt.timezone.utc,
            )
        except ValueError as exc:
            raise ArticleError(f"invalid ISO event date in article: {match.group(0)!r}") from exc
        return iso_utc(event), precision
    return None, None


def normalize_pair(pair_text: str) -> dict[str, str | None]:
    """Preserve the published pair string and derive an explicitly labelled candidate MEXC symbol."""
    cleaned = re.sub(r"\s+", "", html.unescape(pair_text)).strip(" ,;:")
    cleaned = cleaned.replace("/", "_")
    if not cleaned:
        return {"pair_as_published": pair_text, "base_asset": None, "quote_asset": None, "candidate_mexc_symbol": None}
    if "_" in cleaned:
        parts = cleaned.split("_")
        if len(parts) == 2 and all(parts):
            return {
                "pair_as_published": cleaned,
                "base_asset": parts[0],
                "quote_asset": parts[1],
                "candidate_mexc_symbol": cleaned,
            }
    upper = cleaned.upper()
    for quote in PAIR_SUFFIXES:
        if upper.endswith(quote) and len(cleaned) > len(quote):
            base = cleaned[:-len(quote)]
            return {
                "pair_as_published": cleaned,
                "base_asset": base,
                "quote_asset": quote,
                "candidate_mexc_symbol": f"{base}_{quote}",
            }
    return {"pair_as_published": cleaned, "base_asset": None, "quote_asset": None, "candidate_mexc_symbol": None}


def table_event_rows(parser: ArticleHTMLParser, event_type: str) -> tuple[list[dict[str, Any]], list[str]]:
    parsed_rows: list[dict[str, Any]] = []
    warnings: list[str] = []
    for row_index, row in enumerate(parser.table_rows):
        headers = [re.sub(r"\s+", " ", cell).strip().lower() for cell in row]
        pair_cols = [i for i, cell in enumerate(headers) if any(x in cell for x in ("futures pair", "trading pair", "perpetual pair"))]
        time_cols = [i for i, cell in enumerate(headers) if any(x in cell for x in ("listing time", "launch time", "delisting time", "delisting date", "removal time"))]
        if not pair_cols:
            continue
        if row_index + 1 >= len(parser.table_rows):
            continue
        for data_row in parser.table_rows[row_index + 1:]:
            if data_row is row or not data_row:
                continue
            if len(data_row) <= max(pair_cols):
                continue
            pair_value = data_row[pair_cols[0]].strip()
            if not pair_value or pair_value.lower() in headers:
                continue
            if not TICKER_RE.match(re.sub(r"[\s/_-]", "", pair_value)):
                continue
            event_time = None
            precision = None
            if time_cols and len(data_row) > time_cols[0]:
                event_time, precision = parse_event_timestamp(data_row[time_cols[0]])
            parsed_rows.append({
                **normalize_pair(pair_value),
                "event_time_utc": event_time,
                "event_time_precision": precision,
                "event_time_source": "EXPLICIT_TABLE_COLUMN" if event_time else None,
            })
        if parsed_rows:
            return parsed_rows, warnings
    return parsed_rows, warnings


def pairs_from_delisting_title(title: str) -> list[dict[str, Any]]:
    """Extract exact single pairs, or bases plus an explicit margin currency from delisting titles."""
    explicit_pair_re = re.compile(
        r"\b([A-Z0-9\u3400-\u9fff]{1,40}(?:USDT|USDC|USD1))\s+Perpetual\s+Futures?\s+Pair\b",
        re.IGNORECASE,
    )
    direct = [match.group(1) for match in explicit_pair_re.finditer(title)]
    if direct:
        return [{**normalize_pair(pair), "pair_extraction_source": "EXPLICIT_PAIR_IN_TITLE"} for pair in direct]

    suffix_match = re.search(r"\b(USDT|USDC|USD1)\s*[-–]\s*M\s+Perpetual\s+Futures?\s+Pairs?\b", title, re.IGNORECASE)
    if suffix_match:
        quote = suffix_match.group(1).upper()
        prefix_match = re.search(r"Delisting of\s+(.+?)\s+" + re.escape(suffix_match.group(0)), title, re.IGNORECASE)
        if prefix_match:
            base_list = re.sub(r"\band\b", ",", prefix_match.group(1), flags=re.IGNORECASE)
            bases = [re.sub(r"[^A-Za-z0-9\u3400-\u9fff]", "", part) for part in base_list.split(",")]
            results: list[dict[str, Any]] = []
            for base in bases:
                if not base:
                    continue
                published = f"{base}{quote}"
                results.append({
                    **normalize_pair(published),
                    "pair_extraction_source": "BASE_TICKER_PLUS_EXPLICIT_MARGIN_SUFFIX",
                })
            if results:
                return results
    # Fall back to an individually named pair in a delisting title.
    fallback = re.findall(r"\b([A-Z0-9\u3400-\u9fff]{2,40}(?:USDT|USDC|USD1))\b", title, re.IGNORECASE)
    return [
        {**normalize_pair(pair), "pair_extraction_source": "EXPLICIT_QUOTE_SUFFIX_IN_TITLE"}
        for pair in dict.fromkeys(fallback)
    ]


def extract_event_type(candidate: dict[str, Any]) -> str | None:
    candidate_type = candidate.get("candidate_type")
    if candidate_type == "POSSIBLE_FUTURES_LISTING":
        return "LISTING"
    if candidate_type == "POSSIBLE_FUTURES_DELISTING":
        return "DELISTING"
    title = candidate.get("title", "")
    if re.search(r"\bdelist(?:ing|ed)?\b", title, re.IGNORECASE):
        return "DELISTING"
    if re.search(r"\b(?:to\s+list|listing\s+of|will\s+list)\b", title, re.IGNORECASE):
        return "LISTING"
    return None


def select_event_timestamp(article_text: str, title: str, table_rows: list[dict[str, Any]], event_type: str) -> tuple[str | None, str | None, str | None]:
    table_times = [
        row for row in table_rows
        if row.get("event_time_utc") and row.get("event_time_precision") == "MINUTE"
    ]
    if table_times:
        distinct = sorted({row["event_time_utc"] for row in table_times})
        if len(distinct) == 1:
            return distinct[0], "MINUTE", "EXPLICIT_TABLE_COLUMN"
        return None, None, "CONFLICTING_TABLE_EVENT_TIMES"
    # The event timestamp in the title is explicit; don't substitute the index postTime.
    if title:
        match = MONTH_DATE_RE.search(title) or ISO_DATE_RE.search(title)
        if match and (match.groupdict().get("hour") is not None):
            event, precision = parse_event_timestamp(match.group(0))
            return event, precision, "EXPLICIT_TITLE_EVENT_TIME"
    # Require nearby event-action text, not an unrelated date in the footer.
    patterns = [
        re.compile(
            r"(?:listing|launch|launching|delisting|delist(?:ed|ing)?)"
            r"[^.]{0,240}?\b(?:on|at)\s+(" + MONTH_DATE_RE.pattern + r")",
            re.IGNORECASE,
        ),
    ]
    for pattern in patterns:
        match = pattern.search(article_text)
        if match:
            event, precision = parse_event_timestamp(match.group(1))
            if event:
                return event, precision, "EXPLICIT_EVENT_SENTENCE"
    if event_type == "LISTING":
        # A table labelled Launch Time/Listing Time is explicit; this catches rows with
        # non-minute/invalid values separately rather than using publication time.
        for marker in ("listing time", "launch time"):
            index = article_text.lower().find(marker)
            if index >= 0:
                event, precision = parse_event_timestamp(article_text[index:index + 160])
                if event:
                    return event, precision, "EXPLICIT_LABELLED_TEXT"
    return None, None, None


def parse_article_html(
    article_html: bytes,
    candidate: dict[str, Any],
) -> dict[str, Any]:
    try:
        text = article_html.decode("utf-8", errors="replace")
    except Exception as exc:
        raise ArticleError("article body could not be decoded") from exc
    parser = ArticleHTMLParser()
    parser.feed(text)
    title = candidate["title"]
    article_text = parser.text
    # The MEXC article category labels are rendered as visible #Futures / #Stocks text.
    has_futures_tag = bool(FUTURES_TAG_RE.search(article_text))
    has_stocks_tag = bool(STOCKS_TAG_RE.search(article_text))
    stock_product = bool(STOCK_PRODUCT_RE.search(title + " " + article_text))
    event_type = extract_event_type(candidate)
    perpetual_product = bool(PERPETUAL_RE.search(title + " " + article_text))
    table_rows, table_warnings = table_event_rows(parser, event_type or "")
    event_time, event_precision, event_time_source = select_event_timestamp(
        article_text, title, table_rows, event_type or ""
    )

    if event_type == "DELISTING":
        pairs = pairs_from_delisting_title(title)
        pair_source = "DELISTING_TITLE_OR_SUFFIX"
    else:
        pairs = []
        pair_source = "EXPLICIT_ARTICLE_TABLE"
    if not pairs and table_rows:
        pairs = [
            {key: value for key, value in row.items() if key != "event_time_utc" and key != "event_time_precision" and key != "event_time_source"}
            for row in table_rows
        ]
    if not pairs:
        # A single pair can be stated in the body without a table, but it must be
        # adjacent to an explicit Futures listing/delisting phrase.
        body_pair = re.search(
            r"\b([A-Z0-9\u3400-\u9fff]{2,40}(?:USDT|USDC|USD1))\b",
            title + " " + article_text,
            re.IGNORECASE,
        )
        if body_pair and event_type:
            pairs = [{**normalize_pair(body_pair.group(1)), "pair_extraction_source": "EXPLICIT_PAIR_TEXT"}]
            pair_source = "EXPLICIT_ARTICLE_TEXT"

    reasons: list[str] = []
    if not has_futures_tag:
        reasons.append("FUTURES_CATEGORY_TAG_MISSING")
    if has_stocks_tag or stock_product:
        reasons.append("STOCK_FUTURES_EXCLUDED")
    if not perpetual_product:
        reasons.append("PERPETUAL_OR_MARGIN_PRODUCT_NOT_EXPLICIT")
    if event_type not in ("LISTING", "DELISTING"):
        reasons.append("LISTING_OR_DELISTING_EVENT_NOT_EXPLICIT")
    if not pairs:
        reasons.append("INSTRUMENT_IDENTITY_NOT_EXTRACTED")
    if not event_time:
        reasons.append("EXPLICIT_EVENT_TIME_NOT_EXTRACTED")
    if event_precision != "MINUTE":
        reasons.append("EVENT_TIME_PRECISION_NOT_MINUTE")

    if "STOCK_FUTURES_EXCLUDED" in reasons:
        status = "EXCLUDED_STOCK_FUTURES"
    elif reasons:
        status = "REVIEW_REQUIRED"
    else:
        status = "PRIMARY_SOURCE_EVENT_PARSED"

    pair_records = []
    for pair in pairs:
        pair_records.append({
            **pair,
            "event_type": event_type,
            "event_time_utc": event_time,
            "event_time_precision": event_precision,
            "event_time_source": event_time_source,
            "event_status": status,
        })
    return {
        "article_url": candidate["url"],
        "article_title_from_index": title,
        "article_published_at_utc": candidate.get("post_time_utc"),
        "candidate_type_from_index": candidate.get("candidate_type"),
        "article_category_futures_tag": has_futures_tag,
        "article_category_stocks_tag": has_stocks_tag,
        "stock_product_mentioned": stock_product,
        "explicit_perpetual_or_margin_product": perpetual_product,
        "event_type": event_type,
        "event_time_utc": event_time,
        "event_time_precision": event_precision,
        "event_time_source": event_time_source,
        "pair_extraction_source": pair_source,
        "pairs": pair_records,
        "review_status": status,
        "review_reasons": reasons,
        "table_rows_extracted": len(parser.table_rows),
        "parser_warnings": table_warnings,
        "article_text_sha256": sha256_hex(article_html),
        "article_body_excerpt": article_text[:1200],
    }


class ArticleClient:
    def __init__(self) -> None:
        self.last_request_started = 0.0
        self.request_log: list[dict[str, Any]] = []
        self.failed = False

    def fetch(self, url: str) -> tuple[bytes, dict[str, Any]]:
        parsed = urllib.parse.urlparse(url)
        if parsed.scheme != "https" or (parsed.hostname or "").lower() not in ("mexc.com", "www.mexc.com"):
            raise ArticleError(f"refusing non-MEXC article URL: {url!r}")
        if self.failed:
            raise ArticleError("article route disabled after previous access or transport failure")
        wait = MIN_REQUEST_INTERVAL_SECONDS - (time.monotonic() - self.last_request_started)
        if wait > 0:
            time.sleep(wait)
        request_started = iso_utc(dt.datetime.now(dt.timezone.utc))
        self.last_request_started = time.monotonic()
        path = urllib.parse.quote(parsed.path, safe="/%:@-._~")
        query = urllib.parse.quote(parsed.query, safe="=&;%/:@+-._~")
        request_url = urllib.parse.urlunparse((parsed.scheme, parsed.netloc, path, parsed.params, query, ""))
        request = urllib.request.Request(
            request_url,
            headers={
                "Accept": "text/html,application/xhtml+xml",
                "Accept-Encoding": "identity",
                "User-Agent": ARTICLE_USER_AGENT,
            },
            method="GET",
        )
        last_error: Exception | None = None
        for attempt in range(1, MAX_ATTEMPTS + 1):
            try:
                with urllib.request.urlopen(request, timeout=REQUEST_TIMEOUT_SECONDS) as response:
                    final_url = response.geturl()
                    final_host = (urllib.parse.urlparse(final_url).hostname or "").lower()
                    if final_host not in ("mexc.com", "www.mexc.com"):
                        raise ArticleError(f"article redirected to non-MEXC host {final_host!r}")
                    raw = response.read(MAX_RESPONSE_BYTES + 1)
                    if len(raw) > MAX_RESPONSE_BYTES:
                        raise ArticleError(f"article exceeded {MAX_RESPONSE_BYTES} bytes")
                    if response.status != 200:
                        raise ArticleError(f"article returned HTTP {response.status}")
                    meta = {
                        "url": url,
                        "effective_url": final_url,
                        "http_status": response.status,
                        "content_type": response.headers.get("Content-Type"),
                        "server_date": response.headers.get("Date"),
                        "request_started_utc": request_started,
                        "response_received_utc": iso_utc(dt.datetime.now(dt.timezone.utc)),
                        "response_bytes": len(raw),
                        "response_sha256": sha256_hex(raw),
                        "attempt": attempt,
                    }
                    self.request_log.append(meta)
                    return raw, meta
            except urllib.error.HTTPError as exc:
                last_error = exc
                if exc.code in (401, 403, 451):
                    self.failed = True
                    raise FatalAccessError(
                        f"article access/legal restriction HTTP {exc.code}; no bypass attempted"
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
                    self.failed = True
                    raise ArticleError(f"article HTTP {exc.code} persisted after bounded retry") from exc
                raise ArticleError(f"article HTTP {exc.code}") from exc
            except (urllib.error.URLError, TimeoutError, OSError) as exc:
                last_error = exc
                if attempt < MAX_ATTEMPTS:
                    time.sleep(2)
                    continue
                self.failed = True
                break
        raise ArticleError(f"article request attempts exhausted: {last_error}")


def load_candidates(path: pathlib.Path) -> list[dict[str, Any]]:
    try:
        with gzip.open(path, "rt", encoding="utf-8") as stream:
            rows = [json.loads(line) for line in stream if line.strip()]
    except (OSError, EOFError, json.JSONDecodeError) as exc:
        raise ArticleError(f"cannot read candidate archive {path}: {exc}") from exc
    selected = [
        row for row in rows
        if row.get("record_type") == "candidate"
        and row.get("candidate_type") in ("POSSIBLE_FUTURES_LISTING", "POSSIBLE_FUTURES_DELISTING")
    ]
    if not selected:
        raise ArticleError("candidate archive has no listing/delisting candidates")
    deduped: dict[str, dict[str, Any]] = {}
    for row in selected:
        deduped.setdefault(row["url"], row)
    return sorted(
        deduped.values(),
        key=lambda row: (-row.get("post_time_ms", 0), row["url"]),
    )


def run_articles(args: argparse.Namespace) -> int:
    if args.max_articles < 1 or args.max_articles > MAX_ARTICLES_SAFETY_BOUND:
        raise ArticleError(f"max_articles must be between 1 and {MAX_ARTICLES_SAFETY_BOUND}")
    candidates_path = pathlib.Path(args.candidates)
    candidates = load_candidates(candidates_path)
    selected = candidates[:args.max_articles]
    output_dir = pathlib.Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    client = ArticleClient()
    parsed_rows: list[dict[str, Any]] = []
    raw_rows: list[dict[str, Any]] = []
    failures: list[dict[str, Any]] = []

    for index, candidate in enumerate(selected, start=1):
        try:
            raw, meta = client.fetch(candidate["url"])
            parsed = parse_article_html(raw, candidate)
            parsed_rows.append(parsed)
            raw_rows.append({
                "url": candidate["url"],
                "response_sha256": meta["response_sha256"],
                "response_bytes": meta["response_bytes"],
                "request": meta,
                "raw_html_base64": base64.b64encode(raw).decode("ascii"),
            })
            status = parsed["review_status"]
        except FatalAccessError as exc:
            failures.append({
                "url": candidate["url"],
                "title": candidate["title"],
                "failure_status": "FATAL_ACCESS_RESTRICTION",
                "error": str(exc),
            })
            failures.extend({
                "url": remaining["url"],
                "title": remaining["title"],
                "failure_status": "NOT_ATTEMPTED_AFTER_FATAL_ACCESS_RESTRICTION",
            } for remaining in selected[index:])
            break
        except Exception as exc:
            failures.append({
                "url": candidate["url"],
                "title": candidate["title"],
                "failure_status": "FAILED",
                "error_class": type(exc).__name__,
                "error": str(exc),
            })
            status = "FAILED"
        if index % 10 == 0 or index == len(selected):
            print(json.dumps({
                "progress": f"{index}/{len(selected)}",
                "article": candidate["title"][:90],
                "status": status,
            }, sort_keys=True), flush=True)

    raw_path = output_dir / "raw_articles.jsonl.gz"
    parsed_path = output_dir / "parsed_events.jsonl.gz"
    coverage_path = output_dir / "article_coverage.csv"
    write_gzip_jsonl(raw_path, raw_rows)
    write_gzip_jsonl(parsed_path, parsed_rows)
    all_rows = [
        {
            "url": row["article_url"],
            "title": row["article_title_from_index"],
            "candidate_type": row["candidate_type_from_index"],
            "review_status": row["review_status"],
            "event_type": row["event_type"],
            "event_time_utc": row["event_time_utc"],
            "pair_count": len(row["pairs"]),
            "review_reasons": ";".join(row["review_reasons"]),
        }
        for row in parsed_rows
    ] + [
        {
            "url": row["url"],
            "title": row["title"],
            "candidate_type": None,
            "review_status": row["failure_status"],
            "event_type": None,
            "event_time_utc": None,
            "pair_count": 0,
            "review_reasons": row.get("error", row["failure_status"]),
        }
        for row in failures
    ]
    with coverage_path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(
            stream,
            fieldnames=["url", "title", "candidate_type", "review_status", "event_type", "event_time_utc", "pair_count", "review_reasons"],
        )
        writer.writeheader()
        writer.writerows(all_rows)

    accepted = [row for row in parsed_rows if row["review_status"] == "PRIMARY_SOURCE_EVENT_PARSED"]
    stocks = [row for row in parsed_rows if row["review_status"] == "EXCLUDED_STOCK_FUTURES"]
    reviewed = [row for row in parsed_rows if row["review_status"] == "REVIEW_REQUIRED"]
    report = {
        "schema_version": 1,
        "task": "MEXC Futures announcement article-level event extraction",
        "retrieved_at_utc": iso_utc(dt.datetime.now(dt.timezone.utc)),
        "source_commit_sha": os.getenv("GITHUB_SHA"),
        "workflow_run_id": os.getenv("GITHUB_RUN_ID"),
        "candidate_archive_path": str(candidates_path),
        "candidate_archive_sha256": sha256_hex(candidates_path.read_bytes()),
        "candidate_listing_delisting_available": len(candidates),
        "articles_requested": len(selected),
        "articles_fetched_and_parsed": len(parsed_rows),
        "articles_failed": len(failures),
        "confirmed_event_articles": len(accepted),
        "stock_futures_excluded": len(stocks),
        "review_required_articles": len(reviewed),
        "confirmed_pair_event_records": sum(len(row["pairs"]) for row in accepted),
        "event_types_confirmed": {
            event: sum(row["event_type"] == event for row in accepted)
            for event in ("LISTING", "DELISTING")
        },
        "parser_acceptance": "ARTICLE_LEVEL_ONLY; NOT_FULL_HISTORY_ACCEPTANCE",
        "historical_universe_acceptance": "NOT_ESTABLISHED",
        "source_acceptance": "NOT_ESTABLISHED",
        "limitations": [
            "The API index is an article index and its totalPage does not prove a complete historical event archive.",
            "Only the bounded first max_articles listing/delisting candidates are processed by this run.",
            "An event is parsed only where a Futures category tag, non-stock product classification, event type, explicit event time and pair identity are independently present.",
            "Stock Futures articles are excluded from the crypto perpetual universe.",
            "A candidate contract symbol derived by appending an explicit margin quote to a published base ticker is only a reconciliation candidate, not an observed API instrument.",
            "Announcement article availability/publication time is not the event time.",
            "A missing announcement cannot prove that a perpetual never existed or was never delisted.",
            "Historical intervals before the first archived observation remain unknown unless supported by these dated primary-source events or earlier official records.",
        ],
        "article_request_count": len(client.request_log),
        "article_request_provenance": client.request_log,
        "raw_article_archive": {
            "path": raw_path.name,
            "bytes": raw_path.stat().st_size,
            "sha256": sha256_hex(raw_path.read_bytes()),
        },
        "parsed_events_archive": {
            "path": parsed_path.name,
            "bytes": parsed_path.stat().st_size,
            "sha256": sha256_hex(parsed_path.read_bytes()),
        },
        "coverage_csv": {
            "path": coverage_path.name,
            "bytes": coverage_path.stat().st_size,
            "sha256": sha256_hex(coverage_path.read_bytes()),
        },
        "failure_count": len(failures),
        "execution_status": "COMPLETED" if not failures else "PARTIAL_OR_FAILED",
    }
    write_json(output_dir / "manifest.json", report)
    print(json.dumps(report, indent=2, sort_keys=True))
    return 0 if not failures else 1


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    articles = sub.add_parser("articles", help="fetch and parse listing/delisting article candidates")
    articles.add_argument("--candidates", required=True, help="path to futures_announcement_candidates.jsonl.gz")
    articles.add_argument("--max-articles", type=int, default=50)
    articles.add_argument("--output-dir", default="artifacts/mexc-announcement-articles")
    articles.set_defaults(func=run_articles)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        return int(args.func(args))
    except ArticleError as exc:
        failure = {
            "schema_version": 1,
            "task": "MEXC Futures announcement article-level event extraction",
            "retrieved_at_utc": iso_utc(dt.datetime.now(dt.timezone.utc)),
            "source_commit_sha": os.getenv("GITHUB_SHA"),
            "workflow_run_id": os.getenv("GITHUB_RUN_ID"),
            "execution_status": "FAILED_BEFORE_COMPLETION",
            "historical_universe_acceptance": "NOT_ESTABLISHED",
            "source_acceptance": "NOT_ESTABLISHED",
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
()*+,-._~")
        request_url = urllib.parse.urlunparse((parsed.scheme, parsed.netloc, path, parsed.params, query, ""))
        request = urllib.request.Request(
            request_url,
            headers={
                "Accept": "text/html,application/xhtml+xml",
                "Accept-Encoding": "identity",
                "User-Agent": ARTICLE_USER_AGENT,
            },
            method="GET",
        )
        last_error: Exception | None = None
        for attempt in range(1, MAX_ATTEMPTS + 1):
            try:
                with urllib.request.urlopen(request, timeout=REQUEST_TIMEOUT_SECONDS) as response:
                    final_url = response.geturl()
                    final_host = (urllib.parse.urlparse(final_url).hostname or "").lower()
                    if final_host not in ("mexc.com", "www.mexc.com"):
                        raise ArticleError(f"article redirected to non-MEXC host {final_host!r}")
                    raw = response.read(MAX_RESPONSE_BYTES + 1)
                    if len(raw) > MAX_RESPONSE_BYTES:
                        raise ArticleError(f"article exceeded {MAX_RESPONSE_BYTES} bytes")
                    if response.status != 200:
                        raise ArticleError(f"article returned HTTP {response.status}")
                    meta = {
                        "url": url,
                        "effective_url": final_url,
                        "http_status": response.status,
                        "content_type": response.headers.get("Content-Type"),
                        "server_date": response.headers.get("Date"),
                        "request_started_utc": request_started,
                        "response_received_utc": iso_utc(dt.datetime.now(dt.timezone.utc)),
                        "response_bytes": len(raw),
                        "response_sha256": sha256_hex(raw),
                        "attempt": attempt,
                    }
                    self.request_log.append(meta)
                    return raw, meta
            except urllib.error.HTTPError as exc:
                last_error = exc
                if exc.code in (401, 403, 451):
                    self.failed = True
                    raise FatalAccessError(
                        f"article access/legal restriction HTTP {exc.code}; no bypass attempted"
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
                    self.failed = True
                    raise ArticleError(f"article HTTP {exc.code} persisted after bounded retry") from exc
                raise ArticleError(f"article HTTP {exc.code}") from exc
            except (urllib.error.URLError, TimeoutError, OSError) as exc:
                last_error = exc
                if attempt < MAX_ATTEMPTS:
                    time.sleep(2)
                    continue
                self.failed = True
                break
        raise ArticleError(f"article request attempts exhausted: {last_error}")


def load_candidates(path: pathlib.Path) -> list[dict[str, Any]]:
    try:
        with gzip.open(path, "rt", encoding="utf-8") as stream:
            rows = [json.loads(line) for line in stream if line.strip()]
    except (OSError, EOFError, json.JSONDecodeError) as exc:
        raise ArticleError(f"cannot read candidate archive {path}: {exc}") from exc
    selected = [
        row for row in rows
        if row.get("record_type") == "candidate"
        and row.get("candidate_type") in ("POSSIBLE_FUTURES_LISTING", "POSSIBLE_FUTURES_DELISTING")
    ]
    if not selected:
        raise ArticleError("candidate archive has no listing/delisting candidates")
    deduped: dict[str, dict[str, Any]] = {}
    for row in selected:
        deduped.setdefault(row["url"], row)
    return sorted(
        deduped.values(),
        key=lambda row: (row.get("post_time_ms", 0), row["url"]),
    )


def run_articles(args: argparse.Namespace) -> int:
    if args.max_articles < 1 or args.max_articles > MAX_ARTICLES_SAFETY_BOUND:
        raise ArticleError(f"max_articles must be between 1 and {MAX_ARTICLES_SAFETY_BOUND}")
    candidates_path = pathlib.Path(args.candidates)
    candidates = load_candidates(candidates_path)
    selected = candidates[:args.max_articles]
    output_dir = pathlib.Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    client = ArticleClient()
    parsed_rows: list[dict[str, Any]] = []
    raw_rows: list[dict[str, Any]] = []
    failures: list[dict[str, Any]] = []

    for index, candidate in enumerate(selected, start=1):
        try:
            raw, meta = client.fetch(candidate["url"])
            parsed = parse_article_html(raw, candidate)
            parsed_rows.append(parsed)
            raw_rows.append({
                "url": candidate["url"],
                "response_sha256": meta["response_sha256"],
                "response_bytes": meta["response_bytes"],
                "request": meta,
                "raw_html_base64": base64.b64encode(raw).decode("ascii"),
            })
            status = parsed["review_status"]
        except FatalAccessError as exc:
            failures.append({
                "url": candidate["url"],
                "title": candidate["title"],
                "failure_status": "FATAL_ACCESS_RESTRICTION",
                "error": str(exc),
            })
            failures.extend({
                "url": remaining["url"],
                "title": remaining["title"],
                "failure_status": "NOT_ATTEMPTED_AFTER_FATAL_ACCESS_RESTRICTION",
            } for remaining in selected[index:])
            break
        except Exception as exc:
            failures.append({
                "url": candidate["url"],
                "title": candidate["title"],
                "failure_status": "FAILED",
                "error_class": type(exc).__name__,
                "error": str(exc),
            })
            status = "FAILED"
        if index % 10 == 0 or index == len(selected):
            print(json.dumps({
                "progress": f"{index}/{len(selected)}",
                "article": candidate["title"][:90],
                "status": status,
            }, sort_keys=True), flush=True)

    raw_path = output_dir / "raw_articles.jsonl.gz"
    parsed_path = output_dir / "parsed_events.jsonl.gz"
    coverage_path = output_dir / "article_coverage.csv"
    write_gzip_jsonl(raw_path, raw_rows)
    write_gzip_jsonl(parsed_path, parsed_rows)
    all_rows = [
        {
            "url": row["article_url"],
            "title": row["article_title_from_index"],
            "candidate_type": row["candidate_type_from_index"],
            "review_status": row["review_status"],
            "event_type": row["event_type"],
            "event_time_utc": row["event_time_utc"],
            "pair_count": len(row["pairs"]),
            "review_reasons": ";".join(row["review_reasons"]),
        }
        for row in parsed_rows
    ] + [
        {
            "url": row["url"],
            "title": row["title"],
            "candidate_type": None,
            "review_status": row["failure_status"],
            "event_type": None,
            "event_time_utc": None,
            "pair_count": 0,
            "review_reasons": row.get("error", row["failure_status"]),
        }
        for row in failures
    ]
    with coverage_path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(
            stream,
            fieldnames=["url", "title", "candidate_type", "review_status", "event_type", "event_time_utc", "pair_count", "review_reasons"],
        )
        writer.writeheader()
        writer.writerows(all_rows)

    accepted = [row for row in parsed_rows if row["review_status"] == "PRIMARY_SOURCE_EVENT_PARSED"]
    stocks = [row for row in parsed_rows if row["review_status"] == "EXCLUDED_STOCK_FUTURES"]
    reviewed = [row for row in parsed_rows if row["review_status"] == "REVIEW_REQUIRED"]
    report = {
        "schema_version": 1,
        "task": "MEXC Futures announcement article-level event extraction",
        "retrieved_at_utc": iso_utc(dt.datetime.now(dt.timezone.utc)),
        "source_commit_sha": os.getenv("GITHUB_SHA"),
        "workflow_run_id": os.getenv("GITHUB_RUN_ID"),
        "candidate_archive_path": str(candidates_path),
        "candidate_archive_sha256": sha256_hex(candidates_path.read_bytes()),
        "candidate_listing_delisting_available": len(candidates),
        "articles_requested": len(selected),
        "articles_fetched_and_parsed": len(parsed_rows),
        "articles_failed": len(failures),
        "confirmed_event_articles": len(accepted),
        "stock_futures_excluded": len(stocks),
        "review_required_articles": len(reviewed),
        "confirmed_pair_event_records": sum(len(row["pairs"]) for row in accepted),
        "event_types_confirmed": {
            event: sum(row["event_type"] == event for row in accepted)
            for event in ("LISTING", "DELISTING")
        },
        "parser_acceptance": "ARTICLE_LEVEL_ONLY; NOT_FULL_HISTORY_ACCEPTANCE",
        "historical_universe_acceptance": "NOT_ESTABLISHED",
        "source_acceptance": "NOT_ESTABLISHED",
        "limitations": [
            "The API index is an article index and its totalPage does not prove a complete historical event archive.",
            "Only the bounded first max_articles listing/delisting candidates are processed by this run.",
            "An event is parsed only where a Futures category tag, non-stock product classification, event type, explicit event time and pair identity are independently present.",
            "Stock Futures articles are excluded from the crypto perpetual universe.",
            "A candidate contract symbol derived by appending an explicit margin quote to a published base ticker is only a reconciliation candidate, not an observed API instrument.",
            "Announcement article availability/publication time is not the event time.",
            "A missing announcement cannot prove that a perpetual never existed or was never delisted.",
            "Historical intervals before the first archived observation remain unknown unless supported by these dated primary-source events or earlier official records.",
        ],
        "article_request_count": len(client.request_log),
        "article_request_provenance": client.request_log,
        "raw_article_archive": {
            "path": raw_path.name,
            "bytes": raw_path.stat().st_size,
            "sha256": sha256_hex(raw_path.read_bytes()),
        },
        "parsed_events_archive": {
            "path": parsed_path.name,
            "bytes": parsed_path.stat().st_size,
            "sha256": sha256_hex(parsed_path.read_bytes()),
        },
        "coverage_csv": {
            "path": coverage_path.name,
            "bytes": coverage_path.stat().st_size,
            "sha256": sha256_hex(coverage_path.read_bytes()),
        },
        "failure_count": len(failures),
        "execution_status": "COMPLETED" if not failures else "PARTIAL_OR_FAILED",
    }
    write_json(output_dir / "manifest.json", report)
    print(json.dumps(report, indent=2, sort_keys=True))
    return 0 if not failures else 1


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    articles = sub.add_parser("articles", help="fetch and parse listing/delisting article candidates")
    articles.add_argument("--candidates", required=True, help="path to futures_announcement_candidates.jsonl.gz")
    articles.add_argument("--max-articles", type=int, default=50)
    articles.add_argument("--output-dir", default="artifacts/mexc-announcement-articles")
    articles.set_defaults(func=run_articles)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        return int(args.func(args))
    except ArticleError as exc:
        failure = {
            "schema_version": 1,
            "task": "MEXC Futures announcement article-level event extraction",
            "retrieved_at_utc": iso_utc(dt.datetime.now(dt.timezone.utc)),
            "source_commit_sha": os.getenv("GITHUB_SHA"),
            "workflow_run_id": os.getenv("GITHUB_RUN_ID"),
            "execution_status": "FAILED_BEFORE_COMPLETION",
            "historical_universe_acceptance": "NOT_ESTABLISHED",
            "source_acceptance": "NOT_ESTABLISHED",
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
