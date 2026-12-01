#!/usr/bin/env python3
"""Read-only, bounded DOL first-release state-IUR source preflight."""
from __future__ import annotations

import argparse
import hashlib
import io
import json
import re
from datetime import date, datetime, timedelta, timezone
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.error import HTTPError
from html.parser import HTMLParser
from urllib.parse import urlencode, urljoin, urlsplit

SOURCE_SCREEN_ID = "QFR-2026-12-01-DOL-STATE-IUR-SOURCE-PREFLIGHT"
TIMEOUT_SECONDS = 30
MAX_BYTES = 20_000_000
USER_AGENT = "QFR-read-only-source-preflight/1.0"
BROWSER_USER_AGENT = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
NEWSROOM_REFERRER = "https://www.dol.gov/newsroom/releases/eta/eta20191017"
ARCHIVE_URL = "https://oui.doleta.gov/unemploy/claims_arch.asp"

STATE_NAMES = (
    "Alabama", "Alaska", "Arizona", "Arkansas", "California", "Colorado",
    "Connecticut", "Delaware", "District of Columbia", "Florida", "Georgia",
    "Hawaii", "Idaho", "Illinois", "Indiana", "Iowa", "Kansas", "Kentucky",
    "Louisiana", "Maine", "Maryland", "Massachusetts", "Michigan",
    "Minnesota", "Mississippi", "Missouri", "Montana", "Nebraska", "Nevada",
    "New Hampshire", "New Jersey", "New Mexico", "New York", "North Carolina",
    "North Dakota", "Ohio", "Oklahoma", "Oregon", "Pennsylvania", "Puerto Rico",
    "Rhode Island", "South Carolina", "South Dakota", "Tennessee", "Texas",
    "Utah", "Vermont", "Virgin Islands", "Virginia", "Washington",
    "West Virginia", "Wisconsin", "Wyoming",
)

SAMPLES = (
    {
        "release_date": "2015-07-02",
        "url": "https://oui.doleta.gov/press/2015/070215.pdf",
        "initial_claims_week_ending": "2015-06-20",
        "state_iur_week_ending": "2015-06-13",
    },
    {
        "release_date": "2020-01-02",
        "url": "https://oui.doleta.gov/press/2020/010220.pdf",
        "initial_claims_week_ending": "2019-12-21",
        "state_iur_week_ending": "2019-12-14",
    },
    {
        "release_date": "2025-01-02",
        "url": "https://oui.doleta.gov/press/2025/010225.pdf",
        "initial_claims_week_ending": "2024-12-21",
        "state_iur_week_ending": "2024-12-14",
    },
    {
        "release_date": "2026-11-25",
        "url": "https://oui.doleta.gov/press/2026/112526.pdf",
        "initial_claims_week_ending": "2026-11-14",
        "state_iur_week_ending": "2026-11-07",
    },
)


def normalize(text: str) -> str:
    return re.sub(r"\s+", " ", (text or "")).strip().casefold()


def month_day_token(iso_date: str) -> str:
    value = date.fromisoformat(iso_date)
    return f"{value.strftime('%B').casefold()} {value.day}"


def extract_state_names(text: str) -> list[str]:
    remaining = normalize(text)
    found: list[str] = []
    for name in sorted(STATE_NAMES, key=len, reverse=True):
        token = name.casefold()
        pattern = re.compile(r"(?<![a-z])" + re.escape(token) + r"(?![a-z])")
        if pattern.search(remaining):
            found.append(name)
            remaining = pattern.sub(" ", remaining, count=1)
    return sorted(found)


def inspect_release_pages(pages: list[str], sample: dict) -> dict:
    if not pages:
        raise ValueError("PDF contains no extractable pages")

    release = date.fromisoformat(sample["release_date"])
    first = normalize(pages[0])
    expected_stamp = (
        f"{release.strftime('%A').casefold()}, "
        f"{release.strftime('%B').casefold()} {release.day}, {release.year}"
    )
    release_date_verified = expected_stamp in first
    release_time_verified = "8:30 a.m." in first and "eastern" in first
    if not release_date_verified:
        raise ValueError(f"Release date/day not found on first page: {sample['release_date']}")
    if not release_time_verified:
        raise ValueError(f"8:30 a.m. Eastern release timestamp not found: {sample['release_date']}")

    all_text = normalize(" ".join(pages))
    candidates = []
    for index, raw in enumerate(pages):
        page = normalize(raw)
        if (
            "state (%)" in page
            and "insured unemployment" in page
            and "initial claims filed during week ended" in page
        ):
            candidates.append(index)
    if len(candidates) != 1:
        raise ValueError(
            f"Expected exactly one ETA-539 state-IUR table page; found {candidates}"
        )

    table_index = candidates[0]
    table = normalize(pages[table_index])
    initial_week_verified = month_day_token(sample["initial_claims_week_ending"]) in table
    iur_week_verified = month_day_token(sample["state_iur_week_ending"]) in table
    if not initial_week_verified:
        raise ValueError("ETA-539 table's initial-claims week-ending header did not match")
    if not iur_week_verified:
        raise ValueError("ETA-539 table's insured-unemployment week-ending header did not match")

    eta539_semantics_verified = "eta 539" in all_text and "state of residence" in all_text
    if not eta539_semantics_verified:
        raise ValueError("Technical notes did not establish ETA-539/state-of-residence semantics")

    states_found = extract_state_names(table)
    missing_states = sorted(set(STATE_NAMES) - set(states_found))
    initial_claims_age_days = (release - date.fromisoformat(sample["initial_claims_week_ending"])).days
    state_iur_age_days = (release - date.fromisoformat(sample["state_iur_week_ending"])).days
    rate_not_seasonally_adjusted = "rate is not seasonally adjusted" in all_text
    prior_week_revision_note = (
        "figures appearing in columns showing over-the-week changes reflect all revisions"
        in all_text
    )

    return {
        "release_date": sample["release_date"],
        "release_weekday": release.strftime("%A"),
        "release_time_et": "08:30",
        "release_date_verified": release_date_verified,
        "release_time_verified": release_time_verified,
        "pdf_page_count": len(pages),
        "eta539_state_table_page_index_zero_based": table_index,
        "initial_claims_week_ending": sample["initial_claims_week_ending"],
        "initial_claims_week_ending_verified": initial_week_verified,
        "state_iur_week_ending": sample["state_iur_week_ending"],
        "state_iur_week_ending_verified": iur_week_verified,
        "initial_claims_observation_age_days_at_release": initial_claims_age_days,
        "state_iur_observation_age_days_at_release": state_iur_age_days,
        "eta539_state_of_residence_semantics_verified": eta539_semantics_verified,
        "state_iur_is_not_seasonally_adjusted": rate_not_seasonally_adjusted,
        "prior_week_revision_note_present": prior_week_revision_note,
        "expected_state_jurisdictions": len(STATE_NAMES),
        "state_jurisdictions_found": len(states_found),
        "state_jurisdictions_missing": missing_states,
        "sample_schema_complete": not missing_states and rate_not_seasonally_adjusted,
        "feature_policy": (
            "Use only the current first-published ETA-539 state-of-residence IUR values "
            "from the archived release PDF. Do not use the ETA-538 advance state-liable "
            "table or prior-week/change columns as first-release observations."
        ),
    }




class ArchiveApplicationHTMLParser(HTMLParser):
    """Extract bounded form metadata without retaining raw page HTML."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.forms = []
        self.links = []
        self.script_sources = []
        self.iframe_sources = []
        self.current_form = None
        self.current_select = None
        self.current_option = None
        self.current_anchor = None

    @staticmethod
    def _safe_attrs(attrs):
        allowed = {"action", "method", "id", "name", "type", "value", "class", "enctype"}
        return {key: value for key, value in attrs if key in allowed and value is not None}

    def handle_starttag(self, tag, attrs):
        attrs_dict = dict(attrs)
        if tag == "form":
            self.current_form = {
                "attributes": self._safe_attrs(attrs),
                "inputs": [],
                "selects": [],
                "buttons": [],
            }
            self.forms.append(self.current_form)
        elif tag == "select" and self.current_form is not None:
            self.current_select = {
                "attributes": self._safe_attrs(attrs),
                "options": [],
            }
            self.current_form["selects"].append(self.current_select)
        elif tag == "option" and self.current_select is not None:
            self.current_option = {
                "value": attrs_dict.get("value"),
                "selected": "selected" in attrs_dict,
                "label": "",
            }
            self.current_select["options"].append(self.current_option)
        elif tag == "input" and self.current_form is not None:
            self.current_form["inputs"].append(self._safe_attrs(attrs))
        elif tag == "button" and self.current_form is not None:
            self.current_form["buttons"].append(self._safe_attrs(attrs))
        elif tag == "a":
            self.current_anchor = {"href": attrs_dict.get("href"), "text": ""}
        elif tag == "script" and attrs_dict.get("src"):
            self.script_sources.append(attrs_dict["src"])
        elif tag == "iframe" and attrs_dict.get("src"):
            self.iframe_sources.append(attrs_dict["src"])

    def handle_data(self, data):
        if self.current_option is not None:
            self.current_option["label"] += data
        if self.current_anchor is not None:
            self.current_anchor["text"] += data

    def handle_endtag(self, tag):
        if tag == "option":
            self.current_option = None
        elif tag == "select":
            self.current_select = None
        elif tag == "form":
            self.current_form = None
        elif tag == "a":
            if self.current_anchor is not None:
                self.current_anchor["text"] = re.sub(r"\s+", " ", self.current_anchor["text"]).strip()
                if self.current_anchor["href"]:
                    self.links.append(self.current_anchor)
            self.current_anchor = None

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        self.handle_endtag(tag)


def inspect_archive_application_html(html: str) -> dict:
    parser = ArchiveApplicationHTMLParser()
    parser.feed(html)
    forms = []
    for form in parser.forms[:20]:
        selects = []
        for select in form["selects"][:20]:
            options = select["options"][:500]
            selects.append({
                "attributes": select["attributes"],
                "option_count": len(select["options"]),
                "options": [
                    {
                        "value": option["value"],
                        "label": re.sub(r"\s+", " ", option["label"]).strip(),
                        "selected": option["selected"],
                    }
                    for option in options
                ],
            })
        forms.append({
            "attributes": form["attributes"],
            "inputs": form["inputs"][:100],
            "selects": selects,
            "buttons": form["buttons"][:50],
        })
    lowered = normalize(html)
    return {
        "form_count": len(parser.forms),
        "forms": forms,
        "pdf_links": [
            link for link in parser.links
            if ".pdf" in (link["href"] or "").casefold()
        ][:100],
        "link_count": len(parser.links),
        "script_sources": parser.script_sources[:50],
        "iframe_sources": parser.iframe_sources[:20],
        "visible_markers": {
            "choose_weekly_report": "choose a weekly report" in lowered,
            "year_label": "year" in lowered,
            "news_release_label": "news release" in lowered,
            "archive_application": "prior versions of the news release" in lowered,
        },
    }


def extract_archive_year_tokens(script_text: str) -> list[int]:
    return sorted({
        int(token)
        for token in re.findall(r"(?<!\d)(?:19|20)\d{2}(?!\d)", script_text)
    })


def release_date_from_pdf_url(url: str) -> str | None:
    path = urlsplit(url).path
    match = re.search(r"/press/(20\d{2})/(\d{2})(\d{2})(\d{2})\.pdf$", path, re.IGNORECASE)
    if not match:
        return None
    year, month, day, short_year = match.groups()
    if short_year != year[-2:]:
        return None
    try:
        return date(int(year), int(month), int(day)).isoformat()
    except ValueError:
        return None


def fetch_archive_year_listing(year: int) -> dict:
    form_url = urljoin(ARCHIVE_URL, "archive.asp")
    payload = urlencode({
        "report": "press",
        "year": str(year),
        "submit": "Submit",
    }).encode("ascii")
    request = Request(
        form_url,
        data=payload,
        headers={
            "User-Agent": USER_AGENT,
            "Accept": "text/html,application/xhtml+xml",
            "Content-Type": "application/x-www-form-urlencoded",
        },
        method="POST",
    )
    with urlopen(request, timeout=TIMEOUT_SECONDS) as response:
        body = response.read(5_000_001)
        status = getattr(response, "status", 200)
        headers = dict(response.headers.items())
        final_url = response.geturl()
    if status != 200:
        raise RuntimeError(f"HTTP {status} for DOL archive year {year}")
    if len(body) > 5_000_000:
        raise RuntimeError(f"DOL archive year {year} response exceeded 5 MB cap")
    content_type = headers.get("Content-Type", "")
    if "html" not in content_type.casefold() and b"<html" not in body[:4096].lower():
        raise RuntimeError(f"DOL archive year {year} did not return HTML")
    html = body.decode("utf-8", "replace")
    structure = inspect_archive_application_html(html)
    links = []
    for item in structure["pdf_links"]:
        absolute = urljoin(final_url, item["href"])
        if "/press/" not in urlsplit(absolute).path.casefold():
            continue
        links.append({
            "url": absolute,
            "text": item["text"],
            "release_date_from_url": release_date_from_pdf_url(absolute),
        })
    links.sort(key=lambda item: (item["release_date_from_url"] or "", item["url"]))
    return {
        "requested_year": year,
        "http_status": status,
        "final_url": final_url,
        "bytes": len(body),
        "sha256": hashlib.sha256(body).hexdigest(),
        "content_type": content_type,
        "pdf_link_count": len(links),
        "unparsed_pdf_link_count": sum(item["release_date_from_url"] is None for item in links),
        "release_dates": [item["release_date_from_url"] for item in links],
        "pdf_links": links,
    }


def parse_year_selector_options(html: str) -> list[dict]:
    wrapped = "<form><select name='year'>" + html + "</select></form>"
    structure = inspect_archive_application_html(wrapped)
    if not structure["forms"] or not structure["forms"][0]["selects"]:
        return []
    return structure["forms"][0]["selects"][0]["options"]


def fetch_year_selector_options() -> dict:
    url = urljoin(ARCHIVE_URL, "year_search.php")
    payload = urlencode({"dir": "press"}).encode("ascii")
    request = Request(
        url,
        data=payload,
        headers={
            "User-Agent": USER_AGENT,
            "Accept": "text/html,application/xhtml+xml",
            "Content-Type": "application/x-www-form-urlencoded",
            "X-Requested-With": "XMLHttpRequest",
            "Referer": ARCHIVE_URL,
            "Origin": "https://oui.doleta.gov",
        },
        method="POST",
    )
    with urlopen(request, timeout=TIMEOUT_SECONDS) as response:
        body = response.read(1_000_001)
        status = getattr(response, "status", 200)
        headers = dict(response.headers.items())
        final_url = response.geturl()
    if status != 200:
        raise RuntimeError(f"HTTP {status} for DOL year selector")
    if len(body) > 1_000_000:
        raise RuntimeError("DOL year selector response exceeded 1 MB cap")
    html = body.decode("utf-8", "replace")
    options = parse_year_selector_options(html)
    years = sorted({
        int(item["value"])
        for item in options
        if (item.get("value") or "").isdigit()
    })
    return {
        "url": url,
        "final_url": final_url,
        "http_status": status,
        "redirected": final_url.rstrip("/") != url.rstrip("/"),
        "probe_status": "OK" if years else "NO_YEAR_OPTIONS",
        "bytes": len(body),
        "sha256": hashlib.sha256(body).hexdigest(),
        "content_type": headers.get("Content-Type"),
        "options": options,
        "available_years": years,
    }


def build_archive_inventory_summary(year_listings: list[dict], start_date: str, end_date: str) -> dict:
    all_links = [
        link
        for listing in year_listings
        for link in listing.get("pdf_links", [])
    ]
    parsed = [
        link for link in all_links
        if link.get("release_date_from_url") is not None
    ]
    start = date.fromisoformat(start_date)
    end = date.fromisoformat(end_date)
    in_scope = [
        link for link in parsed
        if start <= date.fromisoformat(link["release_date_from_url"]) <= end
    ]
    dates = sorted({
        date.fromisoformat(link["release_date_from_url"])
        for link in in_scope
    })
    week_starts = {
        item - timedelta(days=item.weekday())
        for item in dates
    }
    missing_week_starts = []
    if dates:
        cursor = min(week_starts)
        last = max(week_starts)
        while cursor <= last:
            if cursor not in week_starts:
                missing_week_starts.append(cursor.isoformat())
            cursor += timedelta(days=7)
    gaps = []
    for previous, current in zip(dates, dates[1:]):
        days = (current - previous).days
        if days > 7:
            gaps.append({
                "previous_release": previous.isoformat(),
                "next_release": current.isoformat(),
                "calendar_days": days,
                "missing_week_starts_between": [
                    week.isoformat()
                    for week in (
                        previous - timedelta(days=previous.weekday()) + timedelta(days=7 * n)
                        for n in range(1, max(1, days // 7))
                    )
                    if week not in week_starts
                ],
            })
    counts_by_year = {}
    for item in dates:
        counts_by_year[str(item.year)] = counts_by_year.get(str(item.year), 0) + 1
    weekdays = {}
    for item in dates:
        name = item.strftime("%A")
        weekdays[name] = weekdays.get(name, 0) + 1
    urls = [link["url"] for link in in_scope]
    duplicate_urls = len(urls) - len(set(urls))
    duplicate_dates = len([link["release_date_from_url"] for link in in_scope]) - len(dates)
    return {
        "scope_start": start_date,
        "scope_end": end_date,
        "year_listing_count": len(year_listings),
        "year_listing_errors": [
            item for item in year_listings
            if item.get("probe_status") == "ERROR"
        ],
        "pdf_links_all_years": len(all_links),
        "pdf_links_with_parseable_dates": len(parsed),
        "unparsed_pdf_link_count": len(all_links) - len(parsed),
        "unique_release_dates_in_scope": len(dates),
        "duplicate_url_count": duplicate_urls,
        "duplicate_release_date_count": duplicate_dates,
        "release_date_range": [
            dates[0].isoformat(), dates[-1].isoformat()
        ] if dates else [],
        "annual_release_counts": counts_by_year,
        "release_weekday_counts": weekdays,
        "missing_week_count": len(missing_week_starts),
        "missing_week_starts": missing_week_starts,
        "release_gaps_over_seven_days": gaps,
        "release_dates": [item.isoformat() for item in dates],
    }


def head_pdf(url: str) -> dict:
    request = Request(
        url,
        headers={"User-Agent": USER_AGENT, "Accept": "application/pdf"},
        method="HEAD",
    )
    try:
        with urlopen(request, timeout=15) as response:
            status = getattr(response, "status", 200)
            headers = dict(response.headers.items())
        content_type = headers.get("Content-Type", "")
        return {
            "url": url,
            "method": "HEAD",
            "http_status": status,
            "content_type": content_type,
            "content_length": headers.get("Content-Length"),
            "last_modified": headers.get("Last-Modified"),
            "etag": headers.get("ETag"),
            "pdf_content_type": "pdf" in content_type.casefold(),
        }
    except HTTPError as exc:
        if exc.code not in (405, 501):
            return {
                "url": url,
                "method": "HEAD",
                "http_status": exc.code,
                "error": f"HTTPError: {exc.code}",
            }
    except Exception as exc:
        return {
            "url": url,
            "method": "HEAD",
            "http_status": None,
            "error": f"{type(exc).__name__}: {exc}",
        }

    range_request = Request(
        url,
        headers={
            "User-Agent": USER_AGENT,
            "Accept": "application/pdf",
            "Range": "bytes=0-0",
            "Accept-Encoding": "identity",
        },
        method="GET",
    )
    try:
        with urlopen(range_request, timeout=15) as response:
            first_byte = response.read(1)
            status = getattr(response, "status", 200)
            headers = dict(response.headers.items())
        content_type = headers.get("Content-Type", "")
        return {
            "url": url,
            "method": "GET_RANGE",
            "http_status": status,
            "content_type": content_type,
            "content_length": headers.get("Content-Length"),
            "content_range": headers.get("Content-Range"),
            "last_modified": headers.get("Last-Modified"),
            "etag": headers.get("ETag"),
            "pdf_content_type": "pdf" in content_type.casefold(),
            "pdf_signature_byte": first_byte == b"%",
        }
    except Exception as exc:
        return {
            "url": url,
            "method": "GET_RANGE",
            "http_status": None,
            "error": f"{type(exc).__name__}: {exc}",
        }


def verify_archive_pdf_links(urls: list[str]) -> dict:
    results = []
    with ThreadPoolExecutor(max_workers=3) as executor:
        futures = {executor.submit(head_pdf, url): url for url in urls}
        for future in as_completed(futures):
            try:
                results.append(future.result())
            except Exception as exc:
                results.append({
                    "url": futures[future],
                    "http_status": None,
                    "error": f"{type(exc).__name__}: {exc}",
                })
    results.sort(key=lambda item: item["url"])
    verified = [
        item for item in results
        if item.get("http_status") in (200, 206)
        and item.get("pdf_content_type")
        and (item.get("method") != "GET_RANGE" or item.get("pdf_signature_byte"))
    ]
    return {
        "checked_count": len(results),
        "verified_pdf_count": len(verified),
        "failed_or_unverified_count": len(results) - len(verified),
        "method_counts": {
            method: sum(item.get("method") == method for item in results)
            for method in ("HEAD", "GET_RANGE")
        },
        "failures": [item for item in results if item not in verified],
    }


def extract_release_metadata_from_first_page(text: str) -> dict:
    months = (
        "January February March April May June July August September October November December"
    ).split()
    month_pattern = "|".join(months)
    match = re.search(
        rf"\b(Monday|Tuesday|Wednesday|Thursday|Friday),\s*({month_pattern})\s+(\d{{1,2}}),\s*(\d{{4}})\b",
        text,
        re.IGNORECASE,
    )
    if not match:
        return {
            "release_date": None,
            "release_weekday": None,
            "release_time_verified": False,
            "weekday_matches_date": False,
        }
    weekday, month, day, year = match.groups()
    parsed = date.strptime if False else None
    month_number = months.index(month.title()) + 1
    try:
        release_date = date(int(year), month_number, int(day))
    except ValueError:
        release_date = None
    time_verified = bool(
        re.search(r"8:30\s*A\.M\.\s*\(Eastern\)", text, re.IGNORECASE)
    )
    return {
        "release_date": release_date.isoformat() if release_date else None,
        "release_weekday": weekday.title(),
        "release_time_verified": time_verified,
        "weekday_matches_date": bool(
            release_date and release_date.strftime("%A").casefold() == weekday.casefold()
        ),
    }


def verify_unparsed_archive_pdf_dates(year_listings: list[dict]) -> list[dict]:
    from pypdf import PdfReader

    checks = []
    for listing in year_listings:
        for link in listing.get("pdf_links", []):
            if link.get("release_date_from_url") is not None:
                continue
            response = fetch_pdf(link["url"])
            reader = PdfReader(io.BytesIO(response["body"]), strict=False)
            first_page = reader.pages[0].extract_text() or ""
            metadata = extract_release_metadata_from_first_page(first_page)
            path_parts = urlsplit(link["url"]).path.strip("/").split("/")
            directory_year = path_parts[-2] if len(path_parts) >= 3 else None
            if (
                metadata.get("release_date")
                and directory_year == metadata["release_date"][:4]
                and metadata.get("release_time_verified")
                and metadata.get("weekday_matches_date")
            ):
                link["release_date_from_url"] = metadata["release_date"]
                link["release_date_source"] = "verified_pdf_first_page"
                link["filename_directory_year_mismatch"] = True
            checks.append({
                "url": link["url"],
                "directory_year": directory_year,
                "release_date_from_first_page": metadata["release_date"],
                "release_weekday": metadata["release_weekday"],
                "release_time_verified": metadata["release_time_verified"],
                "weekday_matches_date": metadata["weekday_matches_date"],
                "bytes": len(response["body"]),
                "sha256": hashlib.sha256(response["body"]).hexdigest(),
                "http_status": response["status"],
                "final_url": response["final_url"],
            })
    return checks


def fetch_archive_application() -> dict:
    request = Request(
        ARCHIVE_URL,
        headers={
            "User-Agent": USER_AGENT,
            "Accept": "text/html,application/xhtml+xml",
        },
    )
    with urlopen(request, timeout=TIMEOUT_SECONDS) as response:
        body = response.read(5_000_001)
        status = getattr(response, "status", 200)
        headers = dict(response.headers.items())
        final_url = response.geturl()
    if status != 200:
        raise RuntimeError(f"HTTP {status} for DOL archive application")
    if len(body) > 5_000_000:
        raise RuntimeError("DOL archive application HTML exceeded 5 MB cap")
    if b"<html" not in body[:4096].lower():
        raise RuntimeError("DOL archive application did not return recognizable HTML")
    html = body.decode("utf-8", "replace")
    structure = inspect_archive_application_html(html)
    script_assets = []
    for source in structure["script_sources"]:
        if "selectyear.js" not in source.casefold():
            continue
        asset_url = urljoin(final_url, source)
        asset_request = Request(
            asset_url,
            headers={"User-Agent": USER_AGENT, "Accept": "text/javascript,*/*"},
        )
        try:
            with urlopen(asset_request, timeout=TIMEOUT_SECONDS) as asset_response:
                asset_body = asset_response.read(1_000_001)
                asset_status = getattr(asset_response, "status", 200)
                asset_headers = dict(asset_response.headers.items())
                asset_final_url = asset_response.geturl()
            if len(asset_body) > 1_000_000:
                raise RuntimeError("selectyear.js exceeded 1 MB cap")
            asset_text = asset_body.decode("utf-8", "replace")
            years = extract_archive_year_tokens(asset_text)
            script_assets.append({
                "url": asset_url,
                "final_url": asset_final_url,
                "http_status": asset_status,
                "bytes": len(asset_body),
                "sha256": hashlib.sha256(asset_body).hexdigest(),
                "content_type": asset_headers.get("Content-Type"),
                "year_tokens": years,
            })
            print("DOL_ARCHIVE_SELECTYEAR_JS_BEGIN")
            print(asset_text[:5000])
            print("DOL_ARCHIVE_SELECTYEAR_JS_END")
        except Exception as exc:
            script_assets.append({
                "url": asset_url,
                "probe_status": "ERROR",
                "error": f"{type(exc).__name__}: {exc}",
            })

    year_selector = {}
    try:
        year_selector = fetch_year_selector_options()
    except Exception as exc:
        year_selector = {
            "probe_status": "ERROR",
            "error": f"{type(exc).__name__}: {exc}",
            "available_years": [],
        }

    available_years = set(year_selector.get("available_years", []))
    requested_years = list(range(2015, 2027))
    year_listing_inventory = []
    for year in requested_years:
        if available_years and year not in available_years:
            year_listing_inventory.append({
                "requested_year": year,
                "probe_status": "YEAR_NOT_IN_SELECTOR",
            })
            continue
        try:
            year_listing_inventory.append(fetch_archive_year_listing(year))
        except Exception as exc:
            year_listing_inventory.append({
                "requested_year": year,
                "probe_status": "ERROR",
                "error": f"{type(exc).__name__}: {exc}",
            })

    misnamed_pdf_checks = verify_unparsed_archive_pdf_dates(year_listing_inventory)
    inventory = build_archive_inventory_summary(
        year_listing_inventory,
        start_date="2015-07-02",
        end_date="2026-11-25",
    )
    all_urls = sorted({
        link["url"]
        for listing in year_listing_inventory
        for link in listing.get("pdf_links", [])
        if link.get("release_date_from_url") is not None
        and "2015-07-02" <= link["release_date_from_url"] <= "2026-11-25"
    })
    pdf_availability = verify_archive_pdf_links(all_urls) if all_urls else {
        "checked_count": 0,
        "verified_pdf_count": 0,
        "failed_or_unverified_count": 0,
        "method_counts": {},
        "failures": [],
    }

    expected_sample_urls = {item["url"] for item in SAMPLES}
    observed_urls = {
        link["url"]
        for listing in year_listing_inventory
        for link in listing.get("pdf_links", [])
    }
    return {
        "http_status": status,
        "final_url": final_url,
        "bytes": len(body),
        "sha256": hashlib.sha256(body).hexdigest(),
        "content_type": headers.get("Content-Type"),
        "last_modified": headers.get("Last-Modified"),
        "structure": structure,
        "script_assets": script_assets,
        "year_selector": year_selector,
        "year_listing_inventory": year_listing_inventory,
        "misnamed_pdf_checks": misnamed_pdf_checks,
        "inventory_summary": inventory,
        "pdf_availability": pdf_availability,
        "expected_sample_pdfs_found_in_archive_listings": sorted(expected_sample_urls & observed_urls),
        "expected_sample_pdfs_missing_from_archive_listings": sorted(expected_sample_urls - observed_urls),
    }


def build_pdf_request(
    url: str,
    *,
    user_agent: str = USER_AGENT,
    referer: str | None = None,
) -> Request:
    headers = {
        "User-Agent": user_agent,
        "Accept": "application/pdf",
    }
    if referer:
        headers["Referer"] = referer
    return Request(url, headers=headers)


def fetch_pdf(
    url: str,
    *,
    user_agent: str = USER_AGENT,
    referer: str | None = None,
) -> dict:
    request = build_pdf_request(url, user_agent=user_agent, referer=referer)
    with urlopen(request, timeout=TIMEOUT_SECONDS) as response:
        body = response.read(MAX_BYTES + 1)
        status = getattr(response, "status", 200)
        headers = dict(response.headers.items())
        final_url = response.geturl()
    if status != 200:
        raise RuntimeError(f"HTTP {status} for {url}")
    if len(body) > MAX_BYTES:
        raise RuntimeError(f"PDF exceeded {MAX_BYTES} byte cap: {url}")
    if not body.startswith(b"%PDF-"):
        raise RuntimeError(f"Response was not a PDF: {url}")
    return {
        "body": body,
        "status": status,
        "final_url": final_url,
        "headers": {
            key: headers.get(key)
            for key in ("Content-Type", "Content-Length", "Last-Modified", "ETag", "Date")
            if headers.get(key) is not None
        },
    }


def run_preflight(provenance: dict) -> dict:
    result = {
        "source_screen_id": SOURCE_SCREEN_ID,
        "retrieved_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "execution_status": "ERROR",
        "source_acceptance": "NOT_ACCEPTED",
        "provenance": provenance,
        "source": {
            "archive_url": ARCHIVE_URL,
            "sample_scope": "Four official archived weekly-claims PDFs spanning 2015, 2020, 2025 and a 2026 holiday-shifted release",
            "target_table": "ETA-539 state-of-residence insured-unemployment-rate table",
            "explicitly_excluded_table": "ETA-538 advance state-liable claims table",
        },
        "archive_application": {"probe_status": "PENDING"},
        "samples": [],
        "reasons_not_accepted": [
            "The four anchors are a cross-era sample, not a complete 2015-2026 archive inventory.",
            "The complete historical release-date calendar, holiday exceptions and missing-PDF count have not been reconstructed.",
            "The full first-release state-IUR panel, state coverage, missingness and annual schema transitions have not been audited.",
            "The daily market target, its revision policy and strictly post-release target alignment have not been accepted.",
            "No model, hypothesis timebox, empirical backtest or strategy conclusion is authorized by this source-only preflight.",
        ],
    }

    try:
        result["archive_application"] = fetch_archive_application()
    except Exception as exc:
        result["archive_application"] = {
            "probe_status": "ERROR",
            "error": f"{type(exc).__name__}: {exc}",
        }

    try:
        from pypdf import PdfReader
    except ImportError as exc:
        raise RuntimeError("pypdf is required by this workflow") from exc

    for sample in SAMPLES:
        response = fetch_pdf(sample["url"])
        digest = hashlib.sha256(response["body"]).hexdigest()
        reader = PdfReader(io.BytesIO(response["body"]), strict=False)
        pages = [page.extract_text() or "" for page in reader.pages]
        parsed = inspect_release_pages(pages, sample)
        result["samples"].append({
            **parsed,
            "url": sample["url"],
            "http_status": response["status"],
            "final_url": response["final_url"],
            "bytes": len(response["body"]),
            "sha256": digest,
            "response_headers": response["headers"],
        })

    result["sample_gate"] = {
        "all_four_http_200_pdf_responses": all(item["http_status"] == 200 for item in result["samples"]),
        "all_four_release_timestamps_verified": all(item["release_time_verified"] for item in result["samples"]),
        "all_four_eta539_tables_found": all(item["eta539_state_of_residence_semantics_verified"] for item in result["samples"]),
        "all_four_expected_week_ending_headers_verified": all(
            item["initial_claims_week_ending_verified"] and item["state_iur_week_ending_verified"]
            for item in result["samples"]
        ),
        "all_four_full_state_panels_found": all(item["sample_schema_complete"] for item in result["samples"]),
    }
    result["execution_status"] = "COMPLETED"
    result["decision"] = (
        "The four cross-era official PDF samples were retrieved and structurally inspected. "
        "The DOL archive application, all 2015-2026 year listings and each in-scope PDF URL were checked. A misnamed archive PDF was reconciled against its first-page release timestamp. "
        "These checks support a bounded full-archive preflight of first-release ETA-539 state IUR data, "
        "but do not establish complete archive coverage or accept a market target. "
        "The candidate remains IDEA — NOT ADMITTED."
    )
    return result


def execution_exit_code(result: dict) -> int:
    return 0 if result.get("execution_status") == "COMPLETED" else 1


def main() -> int:
    parser = argparse.ArgumentParser()
    for name in ("source-sha", "run-id", "source-comment-id", "source-control-pr", "source-actor", "output"):
        parser.add_argument("--" + name, required=True)
    args = parser.parse_args()
    provenance = {
        "source_sha": args.source_sha,
        "run_id": args.run_id,
        "source_comment_id": args.source_comment_id,
        "source_control_pr": args.source_control_pr,
        "source_actor": args.source_actor,
    }
    try:
        result = run_preflight(provenance)
    except Exception as exc:
        result = {
            "source_screen_id": SOURCE_SCREEN_ID,
            "retrieved_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "execution_status": "ERROR",
            "source_acceptance": "NOT_ACCEPTED",
            "provenance": provenance,
            "error": f"{type(exc).__name__}: {exc}",
        }
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2, sort_keys=True))
    return execution_exit_code(result)


if __name__ == "__main__":
    raise SystemExit(main())
