#!/usr/bin/env python3
"""Bounded, metadata-only preflight of dated Federal Reserve H.4.1 releases."""
from __future__ import annotations

import argparse
import hashlib
import io
import json
import re
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
from html.parser import HTMLParser
from pathlib import Path
from typing import Callable
from urllib.error import HTTPError, URLError
from urllib.parse import urljoin, urlparse
from urllib.request import Request, urlopen

CANDIDATE_ID = "QFR-2026-11-30-H41-RESERVE-SUPPLY-SOFR-TAIL-01"
BASE_URL = "https://www.federalreserve.gov/releases/h41"
ALFRED_CALENDAR_URL = "https://alfred.stlouisfed.org/releases/calendar"
SAMPLE_RELEASE_DATES = (
    "2018-01-04",
    "2019-09-19",
    "2020-03-26",
    "2022-01-06",
    "2024-07-05",
    "2026-11-27",
)
USER_AGENT = (
    "QFR-public-source-preflight/1.0 "
    "(https://github.com/takenthatusernameis-collab/QUANTITATIVE-FINANCE-RESEARCH)"
)
EXPECTED_CONTROL_PR = "15"
EXPECTED_ACTOR = "takenthatusernameis-collab"

FIELD_PATTERNS = {
    "reserve_bank_credit": (r"Reserve Bank credit", False),
    "primary_credit": (r"Primary credit", False),
    "reverse_repurchase_agreements": (r"Reverse repurchase agreements", True),
    "tga": (r"U\.S\. Treasury, General Account", False),
    "total_factors_supplying_reserve_funds": (
        r"Total factors supplying reserve funds",
        False,
    ),
    "reserve_balances": (r"Reserve balances with Federal Reserve Banks", False),
}


@dataclass(frozen=True)
class FetchResult:
    body: bytes
    status: int
    headers: dict[str, str]
    final_url: str


class SourceSchemaError(ValueError):
    """Raised when a dated release cannot be parsed without guessing."""


class VisibleTextParser(HTMLParser):
    """Extract page text while omitting scripts, styles and superscript footnotes."""

    BLOCK_TAGS = {
        "br", "p", "div", "pre", "tr", "td", "th", "li",
        "h1", "h2", "h3", "table", "section",
    }

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.parts: list[str] = []
        self.skip_depth = 0
        self.sup_depth = 0

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag in {"script", "style"}:
            self.skip_depth += 1
        if tag == "sup":
            self.sup_depth += 1
        if tag in self.BLOCK_TAGS and self.skip_depth == 0 and self.sup_depth == 0:
            self.parts.append("\n")

    def handle_endtag(self, tag: str) -> None:
        if tag in self.BLOCK_TAGS and self.skip_depth == 0 and self.sup_depth == 0:
            self.parts.append("\n")
        if tag == "sup" and self.sup_depth:
            self.sup_depth -= 1
        if tag in {"script", "style"} and self.skip_depth:
            self.skip_depth -= 1

    def handle_data(self, data: str) -> None:
        if self.skip_depth == 0 and self.sup_depth == 0:
            self.parts.append(data)


def html_to_text(payload: bytes) -> str:
    parser = VisibleTextParser()
    parser.feed(payload.decode("utf-8", errors="replace"))
    return re.sub(r"\s+", " ", "".join(parser.parts)).replace("\xa0", " ").strip()


class ReleaseIndexLinkParser(HTMLParser):
    """Collect release-page links from the official H.4.1 date index."""

    def __init__(self) -> None:
        super().__init__()
        self.hrefs: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag.lower() == "a":
            href = dict(attrs).get("href")
            if href:
                self.hrefs.append(href)


def parse_release_index(
    payload: bytes,
    start_date: str = "2018-01-01",
) -> dict[str, object]:
    """Parse dated H.4.1 release links without inferring dates from cadence."""
    start = date.fromisoformat(start_date)
    parser = ReleaseIndexLinkParser()
    parser.feed(payload.decode("utf-8", errors="replace"))
    index_url = f"{BASE_URL}/default.htm"
    candidates: list[date] = []
    for href in parser.hrefs:
        resolved = urljoin(index_url, href)
        parsed = urlparse(resolved)
        if parsed.netloc.lower() not in {"www.federalreserve.gov", "federalreserve.gov"}:
            continue
        match = re.search(r"/releases/h41/(\d{8})(?:/|$)", parsed.path, flags=re.IGNORECASE)
        if not match:
            continue
        try:
            release_date = datetime.strptime(match.group(1), "%Y%m%d").date()
        except ValueError as exc:
            raise SourceSchemaError(f"invalid dated release link: {href!r}") from exc
        if release_date >= start:
            candidates.append(release_date)

    text = html_to_text(payload)
    update_match = re.search(
        r"Last Update:\s*([A-Za-z]+\s+\d{1,2},\s+\d{4})",
        text,
        flags=re.IGNORECASE,
    )
    if not update_match:
        raise SourceSchemaError("release index Last Update date not found")
    last_update = _parse_month_date(update_match.group(1))
    unique_dates = sorted(set(candidates))
    if not unique_dates:
        raise SourceSchemaError(
            f"no dated H.4.1 release links found on or after {start.isoformat()}"
        )
    if unique_dates[-1] > last_update:
        raise SourceSchemaError(
            "latest linked release date is later than the index Last Update date"
        )
    return {
        "release_dates": [item.isoformat() for item in unique_dates],
        "link_count": len(candidates),
        "duplicate_link_count": len(candidates) - len(unique_dates),
        "last_update": last_update.isoformat(),
        "index_url": index_url,
    }



def parse_alfred_calendar_page(payload: bytes) -> dict[str, object]:
    """Parse one paginated ALFRED H.4.1 release-calendar page as a date index."""
    text = html_to_text(payload)
    if "H.4.1 Factors Affecting Reserve Balances" not in text:
        raise SourceSchemaError("ALFRED calendar page does not identify the H.4.1 release")
    range_match = re.search(
        r"Releases\s+(\d+)\s*[-–]\s*(\d+)\s+of\s+(\d+)",
        text,
        flags=re.IGNORECASE,
    )
    if not range_match:
        raise SourceSchemaError("ALFRED calendar page range/count marker not found")
    page_start, page_end, total = (int(value) for value in range_match.groups())
    if page_start < 1 or page_end < page_start or total < page_end:
        raise SourceSchemaError("ALFRED calendar page range is internally inconsistent")
    sort_marker = text.find("Sort By:")
    if sort_marker < 0:
        raise SourceSchemaError("ALFRED calendar event-list boundary not found")
    event_section = text[sort_marker:range_match.start()]
    raw_dates = re.findall(
        r"\b(?:Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday)\s+"
        r"([A-Za-z]+\s+\d{1,2},\s+\d{4})",
        event_section,
        flags=re.IGNORECASE,
    )
    if len(raw_dates) != page_end - page_start + 1:
        raise SourceSchemaError(
            "ALFRED calendar event count does not match its page range: "
            f"parsed={len(raw_dates)} expected={page_end - page_start + 1}"
        )
    dates = [_parse_month_date(value).isoformat() for value in raw_dates]
    if dates != sorted(dates):
        raise SourceSchemaError("ALFRED calendar release dates are not ascending within page")
    return {
        "page_start": page_start,
        "page_end": page_end,
        "total": total,
        "release_dates": dates,
    }


def fetch_alfred_release_dates(
    *,
    start_date: str,
    end_date: str,
    fetcher: Callable[[str, int], FetchResult] | None = None,
    max_pages: int = 20,
) -> dict[str, object]:
    """Use ALFRED only as a year-partitioned secondary date-discovery index.

    ALFRED's historical release calendar supports an explicit year selector
    (y=YYYY) and paginated 50-row results. Query each calendar year, paginate
    until the reported total is exhausted, reject events outside the selected
    year, then apply the requested partial-year bounds locally.
    """
    fetcher = fetcher or fetch_url
    start = date.fromisoformat(start_date)
    end = date.fromisoformat(end_date)
    if end < start:
        raise ValueError("ALFRED calendar end_date precedes start_date")

    release_dates: list[str] = []
    page_records: list[dict[str, object]] = []
    year_windows: list[dict[str, object]] = []
    window_start = start
    while window_start <= end:
        window_end = min(date(window_start.year, 12, 31), end)
        window_dates: list[str] = []
        expected_total: int | None = None
        page_count = 0

        for page_number in range(1, max_pages + 1):
            url = (
                f"{ALFRED_CALENDAR_URL}?ob=rd&od=asc&pageID={page_number}&rid=20"
                f"&y={window_start.year}"
            )
            response = fetcher(url, 25)
            if response.status != 200 or not response.body:
                raise RuntimeError(
                    f"ALFRED calendar page {page_number} for "
                    f"{window_start.year} returned HTTP {response.status} or empty body"
                )
            parsed = parse_alfred_calendar_page(response.body)
            if parsed["page_start"] != len(window_dates) + 1:
                raise SourceSchemaError(
                    f"ALFRED calendar pagination gap in {window_start.year}: "
                    f"page {page_number} starts at {parsed['page_start']} "
                    f"after {len(window_dates)} accumulated events"
                )
            if expected_total is None:
                expected_total = int(parsed["total"])
            elif int(parsed["total"]) != expected_total:
                raise SourceSchemaError(
                    f"ALFRED calendar total changed during {window_start.year} pagination"
                )

            page_dates = list(parsed["release_dates"])
            wrong_year = [
                item for item in page_dates
                if not item.startswith(f"{window_start.year:04d}-")
            ]
            if wrong_year:
                raise SourceSchemaError(
                    f"ALFRED calendar ignored the {window_start.year} year selector; "
                    f"out_of_year={wrong_year[:5]}"
                )
            window_dates.extend(page_dates)
            page_count += 1
            page_records.append({
                **parsed,
                "calendar_year": window_start.year,
                "requested_window_start": window_start.isoformat(),
                "requested_window_end": window_end.isoformat(),
                "url": url,
                "sha256": hashlib.sha256(response.body).hexdigest(),
                "bytes": len(response.body),
                "headers": _header_subset(response.headers),
                "final_url": response.final_url,
            })
            if int(parsed["page_end"]) >= expected_total:
                break
        else:
            raise SourceSchemaError(
                f"ALFRED calendar exceeded the bounded {max_pages}-page limit "
                f"for {window_start.year}"
            )

        if expected_total is None or len(window_dates) != expected_total:
            raise SourceSchemaError(
                f"ALFRED calendar pagination incomplete for {window_start.year}: "
                f"parsed={len(window_dates)} expected={expected_total}"
            )
        if not window_dates:
            raise SourceSchemaError(
                f"ALFRED calendar returned no H.4.1 events for {window_start.year}"
            )
        if len(set(window_dates)) != len(window_dates):
            raise SourceSchemaError(
                f"ALFRED calendar contains duplicate dates in {window_start.year}"
            )
        if window_dates != sorted(window_dates):
            raise SourceSchemaError(
                f"ALFRED calendar dates are not ascending in {window_start.year}"
            )

        included_dates = [
            item for item in window_dates
            if window_start.isoformat() <= item <= window_end.isoformat()
        ]
        year_windows.append({
            "year": window_start.year,
            "calendar_year_start": date(window_start.year, 1, 1).isoformat(),
            "calendar_year_end": date(window_start.year, 12, 31).isoformat(),
            "requested_start_date": window_start.isoformat(),
            "requested_end_date": window_end.isoformat(),
            "total_events": expected_total,
            "parsed_events": len(window_dates),
            "included_events": len(included_dates),
            "page_count": page_count,
        })
        release_dates.extend(included_dates)
        window_start = window_end + timedelta(days=1)

    if not release_dates:
        raise SourceSchemaError("ALFRED calendar returned no H.4.1 events within the requested date window")
    if len(set(release_dates)) != len(release_dates):
        raise SourceSchemaError("ALFRED calendar contains duplicate dates across year windows")
    if release_dates != sorted(release_dates):
        raise SourceSchemaError("ALFRED calendar dates are not globally ascending")
    return {
        "source": "ALFRED_RELEASE_CALENDAR_YEAR_PARTITIONED_SECONDARY_INDEX",
        "start_date": start.isoformat(),
        "end_date": end.isoformat(),
        "total_events": len(release_dates),
        "parsed_events": len(release_dates),
        "page_count": len(page_records),
        "year_window_count": len(year_windows),
        "year_windows": year_windows,
        "release_dates": release_dates,
        "pages": page_records,
        "availability_caveat": (
            "ALFRED calendar dates are secondary date-discovery events, not assumed "
            "Federal Reserve archive release dates or first-publication timestamps. "
            "Every event must be reconciled to an official dated Federal Reserve page."
        ),
    }


def _parse_month_date(value: str) -> date:
    for fmt in ("%B %d, %Y", "%b %d, %Y"):
        try:
            return datetime.strptime(value.strip(), fmt).date()
        except ValueError:
            pass
    raise SourceSchemaError(f"unrecognized English date: {value!r}")


def _table_one(text: str) -> str:
    flat = re.sub(r"\s+", " ", text)
    lower = flat.lower()
    start = lower.find("1. factors affecting reserve balances of depository institutions")
    if start < 0:
        raise SourceSchemaError("Table 1 heading not found")
    ends = [
        i for i in (
            lower.find("1a. memorandum items", start),
            lower.find("2. maturity distribution", start),
        ) if i > start
    ]
    end = min(ends) if ends else min(len(flat), start + 12000)
    return flat[start:end]


def _first_value(table: str, label_pattern: str, allow_footnote: bool = False) -> int:
    footnote = r"(?:\s*(?:\(\s*\d{1,2}\s*\)|\d{1,2}))?" if allow_footnote else ""
    pattern = re.compile(
        label_pattern + footnote + r"\s+([+-]?\s*[\d,]+)",
        flags=re.IGNORECASE,
    )
    match = pattern.search(table)
    if not match:
        raise SourceSchemaError(f"Table 1 field not found: {label_pattern}")
    raw = re.sub(r"[,\s+]", "", match.group(1))
    try:
        return int(raw)
    except ValueError as exc:
        raise SourceSchemaError(
            f"Table 1 field is not an integer: {label_pattern}={match.group(1)!r}"
        ) from exc


def parse_table_one(text: str) -> dict[str, object]:
    table = _table_one(text)
    week_match = re.search(
        r"Week ended\s+([A-Za-z]{3,9}\s+\d{1,2},\s+\d{4})",
        table,
        flags=re.IGNORECASE,
    )
    if not week_match:
        raise SourceSchemaError("Table 1 week-ended date not found")
    week_ended = _parse_month_date(week_match.group(1))
    fields: dict[str, int] = {}
    for key, (label_pattern, allow_footnote) in FIELD_PATTERNS.items():
        fields[key] = _first_value(table, label_pattern, allow_footnote)
    return {"week_ended": week_ended.isoformat(), "fields": fields}


def parse_release_page(
    html_payload: bytes,
    expected_release_date: str | None,
) -> dict[str, object]:
    text = html_to_text(html_payload)
    release_match = re.search(
        r"Release Date:\s*(?:(?:Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday),?\s*)?"
        r"([A-Za-z]+\s+\d{1,2},\s+\d{4})",
        text,
        flags=re.IGNORECASE,
    )
    if not release_match:
        raise SourceSchemaError("explicit Release Date field not found")
    page_header_release_date = _parse_month_date(release_match.group(1))
    for_release_match = re.search(
        r"For Release at\s+(\d{1,2}:\d{2}\s*[AP]\.?M\.?)\s+"
        r"(Eastern time|Eastern|EDT|EST)(?:\s+([A-Za-z]+\s+\d{1,2},\s+\d{4}))?",
        text,
        flags=re.IGNORECASE,
    )
    explicit_release_date = (
        _parse_month_date(for_release_match.group(3))
        if for_release_match and for_release_match.group(3)
        else None
    )
    revision_note_match = re.search(
        r"\brevised on\s+([A-Za-z]+\s+\d{1,2},\s+\d{4})",
        text,
        flags=re.IGNORECASE,
    )
    page_revision_date = (
        _parse_month_date(revision_note_match.group(1))
        if revision_note_match
        else None
    )
    if (
        explicit_release_date is not None
        and explicit_release_date != page_header_release_date
        and page_revision_date != page_header_release_date
    ):
        raise SourceSchemaError(
            "Release Date header differs from explicit For Release at date "
            "without a matching revision note"
        )
    release_date = explicit_release_date or page_header_release_date
    if expected_release_date is not None:
        expected = date.fromisoformat(expected_release_date)
        if release_date != expected:
            raise SourceSchemaError(
                f"release-date mismatch: expected {expected.isoformat()}, "
                f"page reports {release_date.isoformat()}"
            )
    if "millions of dollars" not in text.lower():
        raise SourceSchemaError("Table 1 units 'Millions of dollars' not found")
    if "averages of daily figures" not in text.lower():
        raise SourceSchemaError("Table 1 measurement basis 'Averages of daily figures' not found")
    table = parse_table_one(text)
    week_ended = date.fromisoformat(str(table["week_ended"]))
    if not (0 < (release_date - week_ended).days <= 7):
        raise SourceSchemaError(
            f"week-ended date {week_ended} is not before release date {release_date}"
        )
    return {
        "release_date": release_date.isoformat(),
        "release_date_source": "FOR_RELEASE_AT" if explicit_release_date else "RELEASE_DATE_HEADER",
        "page_header_release_date": page_header_release_date.isoformat(),
        "page_revision_date": page_revision_date.isoformat() if page_revision_date else None,
        "header_date_differs_from_for_release_at": (
            explicit_release_date is not None
            and explicit_release_date != page_header_release_date
        ),
        "explicit_release_date": explicit_release_date.isoformat() if explicit_release_date else None,
        "week_ended": table["week_ended"],
        "explicit_release_time": for_release_match.group(1) if for_release_match else None,
        "explicit_release_timezone": for_release_match.group(2) if for_release_match else None,
        "time_precision": "EXPLICIT_ON_RELEASE_PAGE" if for_release_match else "NOT_EXPLICIT_ON_SAMPLED_PAGE",
        "measurement_basis": "weekly average of daily figures",
        "units": "millions of dollars",
        "fields": table["fields"],
    }


def extract_pdf_text(pdf_payload: bytes) -> str:
    try:
        from pypdf import PdfReader
    except ImportError as exc:
        raise RuntimeError("pypdf is required by the hosted preflight workflow") from exc
    reader = PdfReader(io.BytesIO(pdf_payload))
    if not reader.pages:
        raise SourceSchemaError("archived PDF has no pages")
    return " ".join(page.extract_text() or "" for page in reader.pages)


def validate_pdf_crosscheck(
    pdf_text: str,
    html_record: dict[str, object],
) -> dict[str, object]:
    pdf_table = parse_table_one(pdf_text)
    if pdf_table["week_ended"] != html_record["week_ended"]:
        raise SourceSchemaError("HTML/PDF week-ended dates disagree")
    html_fields = html_record["fields"]
    pdf_fields = pdf_table["fields"]
    mismatches = {
        key: {"html": html_fields[key], "pdf": pdf_fields[key]}
        for key in html_fields
        if html_fields[key] != pdf_fields[key]
    }
    if mismatches:
        raise SourceSchemaError(f"HTML/PDF Table 1 values disagree: {mismatches}")
    return {"matched_fields": len(html_fields), "mismatches": mismatches}


def fetch_url(url: str, timeout: int = 25) -> FetchResult:
    request = Request(
        url,
        headers={
            "User-Agent": USER_AGENT,
            "Accept": "text/html,application/pdf,*/*",
        },
    )
    last_error: Exception | None = None
    for attempt in range(3):
        try:
            with urlopen(request, timeout=timeout) as response:
                return FetchResult(
                    body=response.read(),
                    status=int(response.status),
                    headers={k.lower(): v for k, v in response.headers.items()},
                    final_url=response.geturl(),
                )
        except HTTPError as exc:
            last_error = exc
            if exc.code not in {429, 500, 502, 503, 504} or attempt == 2:
                raise
        except URLError as exc:
            last_error = exc
            if attempt == 2:
                raise
        time.sleep(attempt + 1)
    raise RuntimeError(f"bounded fetch retries exhausted: {last_error}")


def validate_provenance(
    source_comment_id: str,
    source_control_pr: str,
    source_actor: str,
    source_sha: str,
    github_sha: str,
) -> None:
    if not source_comment_id.isdigit():
        raise ValueError("source_comment_id must be a numeric GitHub comment ID")
    if source_control_pr != EXPECTED_CONTROL_PR:
        raise ValueError("source_control_pr is not the fixed control PR #15")
    if source_actor != EXPECTED_ACTOR:
        raise ValueError("source_actor is not the exact authorized owner")
    if not re.fullmatch(r"[0-9a-f]{40}", source_sha):
        raise ValueError("source_sha must be a full lowercase Git commit SHA")
    if source_sha != github_sha:
        raise ValueError("source_sha does not match the target workflow GITHUB_SHA")


def _header_subset(headers: dict[str, str]) -> dict[str, str | None]:
    return {
        key: headers.get(key)
        for key in ("content-type", "content-length", "last-modified", "etag", "date")
    }


def run_preflight(
    *,
    output_path: str | Path,
    run_id: str,
    source_sha: str,
    source_comment_id: str,
    source_control_pr: str,
    source_actor: str,
    github_sha: str,
    sample_dates: tuple[str, ...] = SAMPLE_RELEASE_DATES,
    fetcher: Callable[[str, int], FetchResult] = fetch_url,
    pdf_text_extractor: Callable[[bytes], str] = extract_pdf_text,
    now: datetime | None = None,
) -> dict[str, object]:
    retrieved_at = (now or datetime.now(timezone.utc)).astimezone(timezone.utc)
    samples: list[dict[str, object]] = []
    errors: list[dict[str, str]] = []
    try:
        validate_provenance(
            source_comment_id,
            source_control_pr,
            source_actor,
            source_sha,
            github_sha,
        )
    except ValueError as exc:
        errors.append({"stage": "provenance", "error": str(exc)})

    if not errors:
        for release_date in sample_dates:
            slug = release_date.replace("-", "")
            html_url = f"{BASE_URL}/{slug}/"
            pdf_url = f"{BASE_URL}/{slug}/h41.pdf"
            try:
                html_response = fetcher(html_url, 25)
                if html_response.status != 200 or not html_response.body:
                    raise RuntimeError(f"HTML request returned HTTP {html_response.status} or empty body")
                html_record = parse_release_page(html_response.body, release_date)

                pdf_response = fetcher(pdf_url, 25)
                if pdf_response.status != 200 or not pdf_response.body.startswith(b"%PDF-"):
                    raise RuntimeError(f"PDF request returned HTTP {pdf_response.status} or invalid PDF body")
                pdf_record = validate_pdf_crosscheck(
                    pdf_text_extractor(pdf_response.body),
                    html_record,
                )
                samples.append({
                    **html_record,
                    "archive_html_url": html_url,
                    "archive_pdf_url": pdf_url,
                    "html_sha256": hashlib.sha256(html_response.body).hexdigest(),
                    "pdf_sha256": hashlib.sha256(pdf_response.body).hexdigest(),
                    "html_bytes": len(html_response.body),
                    "pdf_bytes": len(pdf_response.body),
                    "html_headers": _header_subset(html_response.headers),
                    "pdf_headers": _header_subset(pdf_response.headers),
                    "html_final_url": html_response.final_url,
                    "pdf_final_url": pdf_response.final_url,
                    "pdf_crosscheck": pdf_record,
                })
            except Exception as exc:
                errors.append({"release_date": release_date, "error": f"{type(exc).__name__}: {exc}"})

    execution_status = (
        "COMPLETED"
        if len(samples) == len(sample_dates) and not errors
        else "ERROR"
    )
    result: dict[str, object] = {
        "candidate_id": CANDIDATE_ID,
        "run_id": str(run_id),
        "source_commit_sha": source_sha,
        "source_comment_id": source_comment_id,
        "source_control_pr": source_control_pr,
        "source_actor": source_actor,
        "github_sha": github_sha,
        "retrieved_at_utc": retrieved_at.isoformat().replace("+00:00", "Z"),
        "execution_status": execution_status,
        "source_acceptance": "NOT_ACCEPTED",
        "source_acceptance_reasons": [
            "This is a six-release structural sample, not a complete enumeration or extraction of the 2018-present archive.",
            "Historical release pages do not all print an explicit clock time; use a strictly forward, next-business-session availability rule until the full release calendar is reconciled.",
            "H.4.1 Table 1 reports weekly averages of daily figures, not end-of-week point-in-time balances.",
            "The complete historical revision/vintage policy and all release-date gaps remain to be audited.",
            "SOFR target-vintage, calendar alignment and incremental forecasting novelty remain separate gates.",
        ],
        "sample_summary": {
            "requested_releases": len(sample_dates),
            "parsed_releases": len(samples),
            "html_pdf_field_matches": sum(
                int(sample["pdf_crosscheck"]["matched_fields"]) for sample in samples
            ),
            "required_field_count_per_release": len(FIELD_PATTERNS),
            "release_dates": [sample["release_date"] for sample in samples],
            "week_ended_dates": [sample["week_ended"] for sample in samples],
        },
        "samples": samples,
        "errors": errors,
        "source_urls": {
            "release_schedule": "https://www.federalreserve.gov/releases/h41/",
            "historical_release_pattern": "https://www.federalreserve.gov/releases/h41/YYYYMMDD/",
            "historical_pdf_pattern": "https://www.federalreserve.gov/releases/h41/YYYYMMDD/h41.pdf",
        },
        "limitations": [
            "No raw source HTML or PDF bytes are persisted; only hashes, response metadata and parsed Table 1 fields are recorded.",
            "A successful sample does not prove every weekly release exists or that the parser is valid across every historical schema change.",
            "Dated release pages are treated as snapshots for this screen; archive immutability and later correction behavior are not yet independently proven.",
        ],
    }
    destination = Path(output_path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return result



def run_full_history_preflight(
    *,
    output_path: str | Path,
    run_id: str,
    source_sha: str,
    source_comment_id: str,
    source_control_pr: str,
    source_actor: str,
    github_sha: str,
    start_date: str = "2018-01-01",
    max_releases: int = 600,
    workers: int = 4,
    fetcher: Callable[[str, int], FetchResult] = fetch_url,
    pdf_text_extractor: Callable[[bytes], str] = extract_pdf_text,
    now: datetime | None = None,
) -> dict[str, object]:
    """Enumerate and parse every dated release since start_date, using a secondary index if needed.

    PDF crosschecks are bounded to the first and last release in each year plus
    the existing historical/schema-transition anchors. Current archive pages
    are not treated as first-publication vintages.
    """
    retrieved_at = (now or datetime.now(timezone.utc)).astimezone(timezone.utc)
    errors: list[dict[str, str]] = []
    release_pages: list[dict[str, object]] = []
    pdf_crosschecks: list[dict[str, object]] = []
    index_record: dict[str, object] | None = None
    index_response: FetchResult | None = None
    release_dates: list[str] = []

    try:
        validate_provenance(
            source_comment_id,
            source_control_pr,
            source_actor,
            source_sha,
            github_sha,
        )
    except ValueError as exc:
        errors.append({"stage": "provenance", "error": str(exc)})

    index_method: str | None = None
    if not errors:
        try:
            index_url = f"{BASE_URL}/default.htm"
            index_response = fetcher(index_url, 25)
            if index_response.status != 200 or not index_response.body:
                raise RuntimeError(
                    f"official release index returned HTTP {index_response.status} or empty body"
                )
            official_text = html_to_text(index_response.body)
            update_match = re.search(
                r"Last Update:\s*([A-Za-z]+\s+\d{1,2},\s+\d{4})",
                official_text,
                flags=re.IGNORECASE,
            )
            official_last_update = (
                _parse_month_date(update_match.group(1)).isoformat()
                if update_match
                else None
            )
            try:
                index_record = parse_release_index(index_response.body, start_date)
                release_dates = list(index_record["release_dates"])
                index_method = "OFFICIAL_FED_RELEASE_LINKS"
            except SourceSchemaError as exc:
                if "no dated H.4.1 release links found" not in str(exc):
                    raise
                calendar_end_date = retrieved_at.date().isoformat()
                alfred_index = fetch_alfred_release_dates(
                    start_date=start_date,
                    end_date=calendar_end_date,
                    fetcher=fetcher,
                )
                release_dates = list(alfred_index["release_dates"])
                index_method = "ALFRED_YEAR_PARTITIONED_OFFICIAL_PAGE_RECONCILIATION"
                index_record = {
                    "index_method": index_method,
                    "official_release_index_url": index_url,
                    "official_release_index_last_update": official_last_update,
                    "alfred_calendar": alfred_index,
                }
            if len(release_dates) > max_releases:
                raise SourceSchemaError(
                    f"release index returned {len(release_dates)} dates, above safety cap {max_releases}"
                )
        except Exception as exc:
            errors.append({"stage": "release_index", "error": f"{type(exc).__name__}: {exc}"})

    def fetch_release_page(indexed_date: str) -> dict[str, object]:
        calendar_date = date.fromisoformat(indexed_date)
        reconcile_calendar = index_method == "ALFRED_YEAR_PARTITIONED_OFFICIAL_PAGE_RECONCILIATION"
        candidate_specs: list[tuple[date, str]] = [(calendar_date, "EXACT")]
        if reconcile_calendar:
            candidate_specs.append((calendar_date - timedelta(days=1), "PREVIOUS_URL_DATE"))
            cursor = calendar_date
            following_business_days = 0
            while following_business_days < 5:
                cursor += timedelta(days=1)
                if cursor.weekday() < 5:
                    candidate_specs.append((cursor, "FORWARD"))
                    following_business_days += 1

        attempted_urls: list[str] = []
        date_mismatches: list[str] = []
        for candidate_date, candidate_kind in candidate_specs:
            archive_url_date = candidate_date.isoformat()
            slug = candidate_date.strftime("%Y%m%d")
            html_url = f"{BASE_URL}/{slug}/"
            attempted_urls.append(html_url)
            try:
                response = fetcher(html_url, 25)
            except HTTPError as exc:
                if reconcile_calendar and exc.code == 404:
                    continue
                raise
            if reconcile_calendar and response.status == 404:
                continue
            if response.status != 200 or not response.body:
                raise RuntimeError(
                    f"release page returned HTTP {response.status} or empty body "
                    f"for indexed date {indexed_date}"
                )

            if not reconcile_calendar:
                expected_page_date = None
            elif candidate_kind in {"EXACT", "PREVIOUS_URL_DATE"}:
                expected_page_date = indexed_date
            else:
                expected_page_date = archive_url_date
            try:
                record = parse_release_page(response.body, expected_page_date)
            except SourceSchemaError as exc:
                if reconcile_calendar and "release-date mismatch" in str(exc):
                    date_mismatches.append(f"{archive_url_date}: {exc}")
                    continue
                raise

            actual_release_date = date.fromisoformat(str(record["release_date"]))
            release_shift_days = (
                (actual_release_date - calendar_date).days
                if reconcile_calendar
                else 0
            )
            archive_url_offset_days = (
                (candidate_date - calendar_date).days
                if reconcile_calendar
                else 0
            )
            if not reconcile_calendar:
                resolution_method = "OFFICIAL_RELEASE_INDEX_DATE"
            elif candidate_kind == "EXACT":
                resolution_method = "EXACT_OFFICIAL_PAGE_DATE"
            elif candidate_kind == "PREVIOUS_URL_DATE":
                resolution_method = "PREVIOUS_ARCHIVE_URL_DATE_MATCHES_CALENDAR_EVENT"
            else:
                resolution_method = "FORWARD_OFFICIAL_PAGE_AFTER_CALENDAR_DATE_404"
            return {
                **record,
                "calendar_event_date": indexed_date if reconcile_calendar else None,
                "calendar_to_release_shift_days": release_shift_days,
                "archive_url_date": archive_url_date,
                "archive_url_date_offset_days": archive_url_offset_days,
                "archive_url_to_release_date_offset_days": (
                    candidate_date - actual_release_date
                ).days,
                "calendar_resolution_method": resolution_method,
                "archive_html_url": html_url,
                "html_sha256": hashlib.sha256(response.body).hexdigest(),
                "html_bytes": len(response.body),
                "html_headers": _header_subset(response.headers),
                "html_final_url": response.final_url,
            }

        raise SourceSchemaError(
            f"ALFRED calendar event {indexed_date} did not resolve to a matching official "
            f"H.4.1 page using its date, previous-day URL, or five subsequent business days; "
            f"attempted={attempted_urls}; date_mismatches={date_mismatches}"
        )




    if release_dates and not errors:
        with ThreadPoolExecutor(max_workers=max(1, min(int(workers), 4))) as executor:
            future_dates = {
                executor.submit(fetch_release_page, release_date): release_date
                for release_date in release_dates
            }
            for future in as_completed(future_dates):
                release_date = future_dates[future]
                try:
                    release_pages.append(future.result())
                except Exception as exc:
                    errors.append({
                        "stage": "release_page",
                        "release_date": release_date,
                        "error": f"{type(exc).__name__}: {exc}",
                    })

    release_pages.sort(key=lambda item: str(item["release_date"]))
    official_release_dates = [str(item["release_date"]) for item in release_pages]
    if len(set(official_release_dates)) != len(official_release_dates):
        errors.append({
            "stage": "calendar_reconciliation",
            "error": "multiple calendar events resolved to the same official release date",
        })
    if official_release_dates != sorted(official_release_dates):
        errors.append({
            "stage": "calendar_reconciliation",
            "error": "official release dates are not strictly ascending after calendar reconciliation",
        })
    week_dates = [
        date.fromisoformat(str(item["week_ended"]))
        for item in release_pages
    ]
    for previous, current in zip(week_dates, week_dates[1:]):
        if current <= previous:
            errors.append({
                "stage": "chronology",
                "error": (
                    "week-ended dates are not strictly increasing: "
                    f"{previous.isoformat()} then {current.isoformat()}"
                ),
            })
            break

    page_by_date = {
        str(item["release_date"]): item
        for item in release_pages
    }
    dates_by_year: dict[str, list[str]] = {}
    for release_date in sorted(page_by_date):
        dates_by_year.setdefault(release_date[:4], []).append(release_date)
    pdf_dates: set[str] = set()
    for year_dates in dates_by_year.values():
        pdf_dates.add(year_dates[0])
        pdf_dates.add(year_dates[-1])
    pdf_dates.update(item for item in SAMPLE_RELEASE_DATES if item in page_by_date)
    pdf_dates.update(
        str(item["release_date"])
        for item in release_pages
        if int(item.get("archive_url_to_release_date_offset_days", 0)) != 0
        or bool(item.get("header_date_differs_from_for_release_at"))
    )

    for release_date in sorted(pdf_dates):
        page_record = page_by_date[release_date]
        archive_url_date = str(page_record.get("archive_url_date") or release_date)
        slug = archive_url_date.replace("-", "")
        pdf_url = f"{BASE_URL}/{slug}/h41.pdf"
        try:
            pdf_response = fetcher(pdf_url, 25)
            if pdf_response.status != 200 or not pdf_response.body.startswith(b"%PDF-"):
                raise RuntimeError(
                    f"PDF request returned HTTP {pdf_response.status} or invalid PDF body"
                )
            crosscheck = validate_pdf_crosscheck(
                pdf_text_extractor(pdf_response.body),
                page_record,
            )
            pdf_crosschecks.append({
                "release_date": release_date,
                "archive_url_date": archive_url_date,
                "archive_pdf_url": pdf_url,
                "pdf_sha256": hashlib.sha256(pdf_response.body).hexdigest(),
                "pdf_bytes": len(pdf_response.body),
                "pdf_headers": _header_subset(pdf_response.headers),
                "pdf_final_url": pdf_response.final_url,
                "pdf_crosscheck": crosscheck,
            })
        except Exception as exc:
            errors.append({
                "stage": "pdf_crosscheck",
                "release_date": release_date,
                "error": f"{type(exc).__name__}: {exc}",
            })

    per_year_counts = {
        year: len(year_dates)
        for year, year_dates in sorted(dates_by_year.items())
    }
    sorted_page_dates = sorted(page_by_date)
    release_gap_days = [
        (date.fromisoformat(right) - date.fromisoformat(left)).days
        for left, right in zip(sorted_page_dates, sorted_page_dates[1:])
    ]
    execution_status = (
        "COMPLETED"
        if release_dates
        and len(release_pages) == len(release_dates)
        and len(pdf_crosschecks) == len(pdf_dates)
        and not errors
        else "ERROR"
    )
    result: dict[str, object] = {
        "candidate_id": CANDIDATE_ID,
        "run_id": str(run_id),
        "source_commit_sha": source_sha,
        "source_comment_id": source_comment_id,
        "source_control_pr": source_control_pr,
        "source_actor": source_actor,
        "github_sha": github_sha,
        "retrieved_at_utc": retrieved_at.isoformat().replace("+00:00", "Z"),
        "execution_status": execution_status,
        "source_acceptance": "NOT_ACCEPTED",
        "source_acceptance_reasons": [
            "When the Federal Reserve archive index exposes no machine-readable release links, the ALFRED historical release calendar is queried with its explicit y=YYYY selector and paginated through every reported 50-row page. Each calendar year is checked for out-of-year dates, and partial-year bounds are applied locally. ALFRED dates remain a secondary index. Reconciliation separates the calendar event date, archive URL slug, effective release date and any later page-header revision date; it tests a previous-day archive slug before forward-delay candidates and uses the actual archive slug for PDF crosschecks. This establishes current archive-page coverage only, not immutable first-publication vintages or a historical revision log.",
            "H.4.1 Table 1 values are weekly averages of daily figures, not end-of-week point-in-time balances.",
            "Most historical release pages do not print an explicit clock time; a conservative next-business-session rule still needs a complete market-calendar and availability review.",
            "SOFR target-vintage, calendar alignment and incremental forecasting novelty remain separate acceptance gates.",
        ],
        "release_index": (
            {
                "index_method": index_method,
                **index_record,
                "sha256": hashlib.sha256(index_response.body).hexdigest(),
                "bytes": len(index_response.body),
                "headers": _header_subset(index_response.headers),
                "final_url": index_response.final_url,
            }
            if index_record is not None and index_response is not None
            else None
        ),
        "release_summary": {
            "index_method": index_method,
            "requested_releases": len(release_dates),
            "parsed_releases": len(release_pages),
            "failed_release_pages": sum(
                1 for error in errors if error.get("stage") == "release_page"
            ),
            "first_release_date": min(page_by_date) if page_by_date else None,
            "last_release_date": max(page_by_date) if page_by_date else None,
            "per_year_counts": per_year_counts,
            "first_week_ended": str(release_pages[0]["week_ended"]) if release_pages else None,
            "last_week_ended": str(release_pages[-1]["week_ended"]) if release_pages else None,
            "explicit_release_clock_times": sum(
                1 for item in release_pages if item["explicit_release_time"] is not None
            ),
            "max_gap_between_release_dates_days": max(release_gap_days) if release_gap_days else None,
            "calendar_mapping_count": sum(1 for item in release_pages if item.get("calendar_event_date")),
            "calendar_shifted_release_count": sum(
                1 for item in release_pages if int(item.get("calendar_to_release_shift_days", 0)) > 0
            ),
            "max_calendar_to_release_shift_days": max(
                (int(item.get("calendar_to_release_shift_days", 0)) for item in release_pages),
                default=0,
            ),
            "calendar_archive_url_offset_count": sum(
                1 for item in release_pages if item.get("calendar_event_date")
                and int(item.get("archive_url_date_offset_days", 0)) != 0
            ),
            "max_abs_calendar_to_archive_url_offset_days": max(
                (abs(int(item.get("archive_url_date_offset_days", 0))) for item in release_pages if item.get("calendar_event_date")),
                default=0,
            ),
            "calendar_date_mappings": [
                {
                    "calendar_event_date": item["calendar_event_date"],
                    "official_release_date": item["release_date"],
                    "archive_url_date": item["archive_url_date"],
                    "release_shift_days": item["calendar_to_release_shift_days"],
                    "archive_url_date_offset_days": item["archive_url_date_offset_days"],
                    "archive_url_to_release_date_offset_days": item["archive_url_to_release_date_offset_days"],
                    "resolution_method": item["calendar_resolution_method"],
                }
                for item in release_pages if item.get("calendar_event_date")
            ],
            "pdf_crosscheck_count": len(pdf_crosschecks),
            "pdf_crosscheck_dates": [item["release_date"] for item in pdf_crosschecks],
            "pdf_crosscheck_field_matches": sum(
                int(item["pdf_crosscheck"]["matched_fields"])
                for item in pdf_crosschecks
            ),
        },
        "release_pages": release_pages,
        "pdf_crosschecks": pdf_crosschecks,
        "errors": errors,
        "source_urls": {
            "release_index": f"{BASE_URL}/default.htm",
            "secondary_date_index": f"{ALFRED_CALENDAR_URL}?rid=20",
            "release_schedule": f"{BASE_URL}/",
            "historical_release_pattern": f"{BASE_URL}/YYYYMMDD/",
            "historical_pdf_pattern": f"{BASE_URL}/YYYYMMDD/h41.pdf",
        },
        "limitations": [
            "Only parsed fields, hashes and response metadata are persisted; raw source HTML and PDF bytes are not committed.",
            "PDF crosschecks cover the first and last dated release in each year plus the existing historical/schema-transition anchors, not every PDF.",
            "Current archive objects and their hashes do not establish when each historical release first became publicly available or whether it was later revised.",
            "ALFRED calendar requests are partitioned by calendar year and each response is checked against its selected year. The audit separately records the calendar event date, archive URL slug, effective release date and any later page-header revision date; previous-day archive slugs are tested before forward-delay candidates, and PDF crosschecks use the actual archive URL slug. This still does not establish first-publication availability.",
            "Successful full-history parsing does not by itself establish the feature's point-in-time availability or the target series' vintage.",
        ],
    }
    destination = Path(output_path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(
        json.dumps(result, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    return result



def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--source-sha", required=True)
    parser.add_argument("--source-comment-id", required=True)
    parser.add_argument("--source-control-pr", required=True)
    parser.add_argument("--source-actor", required=True)
    parser.add_argument("--github-sha", required=True)
    parser.add_argument(
        "--full-history",
        action="store_true",
        help="enumerate and parse every dated release since 2018-01-01",
    )
    args = parser.parse_args()
    runner = run_full_history_preflight if args.full_history else run_preflight
    result = runner(
        output_path=args.output,
        run_id=args.run_id,
        source_sha=args.source_sha,
        source_comment_id=args.source_comment_id,
        source_control_pr=args.source_control_pr,
        source_actor=args.source_actor,
        github_sha=args.github_sha,
    )
    print(json.dumps({
        "candidate_id": result["candidate_id"],
        "execution_status": result["execution_status"],
        "source_acceptance": result["source_acceptance"],
        "summary": result.get("release_summary", result.get("sample_summary")),
        "errors": result["errors"],
    }, indent=2))
    return 0 if result["execution_status"] == "COMPLETED" else 1


if __name__ == "__main__":
    raise SystemExit(main())
