#!/usr/bin/env python3
"""Full historical reconstruction and correction audit for the Federal Reserve H.10 FX archive."""
from __future__ import annotations

import calendar
import csv
import gzip
import hashlib
import io
import json
import re
import time
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import date, datetime, timedelta
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin

from research.fed_h10_fx_target_source_preflight import (
    ANNOUNCEMENTS_URL,
    H10_BASE,
    fetch_bytes,
    parse_h10_release,
    page_text,
    run_preflight,
)

SOURCE_SCREEN_ID = "QFR-SOURCE-FED-H10-FX-TARGET-PANEL-2026-12-02"
MONTHLY_CALENDAR_BASE = "https://www.federalreserve.gov/newsevents/"
CALENDAR_ARCHIVE_INDEX_URL = MONTHLY_CALENDAR_BASE + "calendar-archive.htm"
START_MONDAY = date(2018, 11, 26)
END_MONDAY = date(2026, 11, 30)
MAX_WEEKS = 500
MAX_WORKERS = 4
PRIMARY_MIN_CURRENCIES = 18
MONTH_PATTERN = (
    r"(?:January|February|March|April|May|June|July|August|September|October|November|December)"
    r"\s+\d{1,2},\s+\d{4}"
)


class AnnouncementTextParser(HTMLParser):
    """Preserve block boundaries in the official H.10 announcement feed."""

    BLOCK_TAGS = {
        "address", "article", "br", "dd", "div", "dl", "dt", "h1", "h2",
        "h3", "h4", "h5", "h6", "hr", "li", "ol", "p", "section", "td",
        "th", "tr", "ul",
    }

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts = []

    def handle_starttag(self, tag, attrs):
        if tag.lower() in self.BLOCK_TAGS:
            self.parts.append("\n")

    def handle_endtag(self, tag):
        if tag.lower() in self.BLOCK_TAGS:
            self.parts.append("\n")

    def handle_data(self, data):
        self.parts.append(data)


class ReleaseCalendarParser(HTMLParser):
    """Extract actual release dates from the official H.10 release-date index."""

    HEADING_TAGS = {"h1", "h2", "h3", "h4", "h5", "h6"}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.current_year = None
        self.heading_parts = None
        self.row_cells = None
        self.cell_parts = None
        self.dates = set()

    def handle_starttag(self, tag, attrs):
        tag = tag.lower()
        if tag in self.HEADING_TAGS:
            self.heading_parts = []
        elif tag == "tr":
            self.row_cells = []
        elif tag in {"td", "th"} and self.row_cells is not None:
            self.cell_parts = []

    def handle_data(self, data):
        if self.heading_parts is not None:
            self.heading_parts.append(data)
        if self.cell_parts is not None:
            self.cell_parts.append(data)

    def handle_endtag(self, tag):
        tag = tag.lower()
        if tag in {"td", "th"} and self.cell_parts is not None:
            self.row_cells.append(" ".join("".join(self.cell_parts).split()))
            self.cell_parts = None
        elif tag == "tr" and self.row_cells is not None:
            self._consume_row(self.row_cells)
            self.row_cells = None
        elif tag in self.HEADING_TAGS and self.heading_parts is not None:
            heading = " ".join("".join(self.heading_parts).split())
            if re.fullmatch(r"20\d{2}", heading):
                self.current_year = int(heading)
            self.heading_parts = None

    def _consume_row(self, cells):
        if not cells:
            return
        if len(cells) == 1 and re.fullmatch(r"20\d{2}", cells[0]):
            self.current_year = int(cells[0])
            return
        month_name = cells[0].strip().capitalize()
        month = next(
            (index for index, name in enumerate(calendar.month_name) if name == month_name),
            None,
        )
        if month is None or self.current_year is None:
            return
        for cell in cells[1:]:
            match = re.match(r"^\s*(\d{1,2})\s*\*?\s*$", cell)
            if not match:
                continue
            day = int(match.group(1))
            try:
                self.dates.add(date(self.current_year, month, day))
            except ValueError:
                continue


def _parse_release_calendar_fallback(raw):
    text = page_text(raw)
    marker = text.find("On Mondays at 4:15 p.m.")
    if marker < 0:
        marker = text.find("Release Dates")
    if marker >= 0:
        text = text[marker:]
    tokens = re.findall(r"[A-Za-z]+|\d{1,4}\*?", text)
    dates = set()
    current_year = None
    current_month = None
    started = False
    month_map = {
        name: index for index, name in enumerate(calendar.month_name) if name
    }
    for token in tokens:
        if re.fullmatch(r"20\d{2}", token):
            current_year = int(token)
            started = True
            current_month = None
            continue
        if not started:
            continue
        if token in month_map:
            current_month = month_map[token]
            continue
        if current_year is None or current_month is None:
            continue
        match = re.fullmatch(r"(\d{1,2})\*?", token)
        if not match:
            continue
        try:
            dates.add(date(current_year, current_month, int(match.group(1))))
        except ValueError:
            continue
    return dates


def iter_calendar_months(start, end):
    """Yield every calendar month intersecting the inclusive date range."""
    current = date(start.year, start.month, 1)
    final = date(end.year, end.month, 1)
    while current <= final:
        yield current.year, current.month
        if current.month == 12:
            current = date(current.year + 1, 1, 1)
        else:
            current = date(current.year, current.month + 1, 1)


def parse_calendar_archive_index(raw):
    """Map archived month labels to the exact official Federal Reserve calendar URLs."""
    html_text = raw.decode("utf-8", errors="replace")
    mapping = {}
    anchor_pattern = re.compile(
        r"<a\b[^>]*href\s*=\s*['\"]([^'\"]+)['\"][^>]*>(.*?)</a>",
        flags=re.IGNORECASE | re.DOTALL,
    )
    for href, label_html in anchor_pattern.findall(html_text):
        label = clean_text(re.sub(r"<[^>]+>", " ", label_html))
        match = re.fullmatch(
            r"(January|February|March|April|May|June|July|August|September|October|November|December)\s+(\d{4})",
            label,
            flags=re.IGNORECASE,
        )
        if not match:
            continue
        month_name, year_text = match.groups()
        month = list(calendar.month_name).index(month_name.title())
        key = (int(year_text), month)
        resolved_url = urljoin(CALENDAR_ARCHIVE_INDEX_URL, html.unescape(href))
        if key in mapping and mapping[key] != resolved_url:
            raise ValueError(f"Federal Reserve calendar archive has conflicting URLs for {key[0]}-{key[1]:02d}")
        mapping[key] = resolved_url
    if not mapping:
        raise ValueError("official Federal Reserve calendar archive index yielded no month links")
    return mapping


def calendar_url_candidates(year, month):
    """Return bounded direct-name fallbacks after consulting the official archive index."""
    current = date(year, month, 1)
    following = date(year + 1, 1, 1) if month == 12 else date(year, month + 1, 1)
    candidates = []
    for item in (current, following):
        name = calendar.month_name[item.month]
        for spelling in (name.lower(), name):
            url = f"{MONTHLY_CALENDAR_BASE}{item.year}-{spelling}.htm"
            if url not in candidates:
                candidates.append(url)
    return candidates


def parse_monthly_h10_calendar(raw, year, month):
    """Read H.10 release dates from the Board's dated monthly event calendar."""
    text = page_text(raw)
    expected_heading = f"{calendar.month_name[month]} {year}".lower()
    if expected_heading not in text.lower():
        raise ValueError(f"Federal Reserve monthly calendar does not identify {expected_heading}")

    match = re.search(
        r"H\.10\s*[-–]\s*Foreign Exchange Rates\s+((?:\d{1,2}\s*,\s*)*\d{1,2})\b",
        text,
        flags=re.IGNORECASE,
    )
    if not match:
        raise ValueError(f"monthly Federal Reserve calendar has no H.10 release dates for {expected_heading}")
    days = [int(token) for token in re.findall(r"\d{1,2}", match.group(1))]
    if not days or len(days) != len(set(days)):
        raise ValueError("H.10 monthly release dates are empty or duplicated")
    dates = []
    for day in days:
        try:
            release_date = date(year, month, day)
        except ValueError as exc:
            raise ValueError(f"invalid H.10 release day {day} for {expected_heading}") from exc
        if release_date.weekday() >= 5:
            raise ValueError(f"H.10 calendar lists a weekend release date: {release_date.isoformat()}")
        dates.append(release_date)
    return sorted(dates)


def _parse_month_day_year(value):
    try:
        return datetime.strptime(value, "%B %d, %Y").date()
    except ValueError:
        return None


def parse_announcement_entries(raw):
    parser = AnnouncementTextParser()
    parser.feed(raw.decode("utf-8", errors="replace"))
    lines = [" ".join(line.split()) for line in "".join(parser.parts).splitlines()]
    lines = [line for line in lines if line]
    entries = []
    index = 0
    while index < len(lines):
        announcement_date = _parse_month_day_year(lines[index])
        if announcement_date is None:
            index += 1
            continue
        title = lines[index + 1] if index + 1 < len(lines) else ""
        body = []
        cursor = index + 2
        while cursor < len(lines):
            if lines[cursor] == "* * *":
                break
            if _parse_month_day_year(lines[cursor]) is not None:
                break
            body.append(lines[cursor])
            cursor += 1
        entries.append({
            "announcement_date": announcement_date.isoformat(),
            "title": title,
            "body": " ".join(body),
        })
        index = cursor + 1 if cursor < len(lines) and lines[cursor] == "* * *" else cursor
    return entries


def _correction_date(text, fallback):
    patterns = (
        rf"(?:corrected|revised|updated)\s+(?:on|as of)\s+({MONTH_PATTERN})",
        rf"(?:correction|revision)\s+(?:was\s+)?(?:made|issued)\s+(?:on|as of)\s+({MONTH_PATTERN})",
    )
    for pattern in patterns:
        match = re.search(pattern, text, flags=re.IGNORECASE)
        if match:
            parsed = _parse_month_day_year(match.group(1))
            if parsed:
                return parsed.isoformat()
    return fallback


def classify_h10_notices(entries):
    notices = []
    for entry in entries:
        combined = (entry["title"] + " " + entry["body"]).strip()
        low = combined.lower()
        mentions_h10 = bool(re.search(r"\bh\s*[.]?\s*10\b|\bh10\b", low)) or (
            "foreign exchange rates" in low and ("h.10" in low or "h10" in low)
        )
        is_data_correction = any(word in low for word in (
            "correct", "revision", "revised", "incorrect", "missing data",
        ))
        is_delay = any(word in low for word in (
            "publishing delay", "delayed", "temporarily unavailable",
        ))
        if not mentions_h10 or not (is_data_correction or is_delay):
            continue

        if is_delay and not is_data_correction and (
            "data download program" in low or "ddp" in low
        ):
            scope = "DDP_ONLY"
            relevance = "NOT_ARCHIVED_H10_PAGE"
        elif is_delay and not is_data_correction:
            scope = "PUBLISHING_DELAY"
            relevance = "SCHEDULE_ONLY"
        elif (
            "all currencies" in low
            and any(term in low for term in (
                "h.10 release included incorrect data",
                "data in the h.10 release",
                "in the h.10 table",
            ))
        ) or (
            "all currency series" in low
            and "data download program" not in low
            and "ddp" not in low
        ):
            scope = "ALL_CURRENCIES"
            relevance = "PRIMARY_PANEL_RELEVANT"
        elif "venezuela" in low or "bolivar" in low:
            scope = "VEF_ONLY"
            relevance = "EXCLUDED_VEF_DIAGNOSTIC"
        elif any(term in low for term in (
            "broad index", "afe", "eme", "dollar index", "goods only",
            "major index", "oitp", "nominal/real indexes",
            "nominal and real indexes", "nominal indexes", "real indexes",
        )) and "all currencies" not in low:
            scope = "DOLLAR_INDEX_ONLY"
            relevance = "EXCLUDED_INDEX"
        elif "data download program" in low and (
            "corrected in the data download program" in low
            or "corrected in the ddp" in low
            or "were missing in the data download program" in low
            or "were missing in the ddp" in low
            or "in the data download program to include" in low
            or "h.10 data download program" in low
        ):
            scope = "DDP_ONLY"
            relevance = "NOT_ARCHIVED_H10_PAGE"
        else:
            scope = "H10_SCOPE_UNSPECIFIED"
            relevance = "UNRESOLVED_PRIMARY_PANEL"

        correction_date = _correction_date(combined, entry["announcement_date"])
        notices.append({
            **entry,
            "correction_date": correction_date,
            "scope": scope,
            "target_panel_relevance": relevance,
            "text_sha256": hashlib.sha256(combined.encode("utf-8")).hexdigest(),
        })
    return notices


def _last_update_has_only_excluded_scope_notices(last_update, notices):
    """A later page update is explained only when every same-date notice is non-panel."""
    allowed_scopes = {"DDP_ONLY", "VEF_ONLY", "DOLLAR_INDEX_ONLY"}
    matching = [
        notice for notice in notices
        if notice["correction_date"] == last_update
    ]
    return bool(matching) and all(notice["scope"] in allowed_scopes for notice in matching)


def parse_last_update(raw):
    text = page_text(raw)
    match = re.search(r"Last Update:\s*(" + MONTH_PATTERN + r")", text, flags=re.IGNORECASE)
    if not match:
        return None
    parsed = _parse_month_day_year(match.group(1))
    return parsed.isoformat() if parsed else None


def iter_mondays(start=START_MONDAY, end=END_MONDAY):
    current = start
    while current <= end:
        if current.weekday() != 0:
            raise ValueError("archive schedule start/end must be Mondays")
        yield current
        current += timedelta(days=7)


def _nth_weekday(year, month, weekday, occurrence):
    first = date(year, month, 1)
    offset = (weekday - first.weekday()) % 7
    return first + timedelta(days=offset + 7 * (occurrence - 1))


def _last_weekday(year, month, weekday):
    if month == 12:
        last = date(year, 12, 31)
    else:
        last = date(year, month + 1, 1) - timedelta(days=1)
    return last - timedelta(days=(last.weekday() - weekday) % 7)


def _observed_fixed(year, month, day):
    actual = date(year, month, day)
    if actual.weekday() == 5:
        return actual - timedelta(days=1)
    if actual.weekday() == 6:
        return actual + timedelta(days=1)
    return actual


def federal_holidays(year):
    holidays = {
        _observed_fixed(year, 1, 1),
        _nth_weekday(year, 1, 0, 3),
        _nth_weekday(year, 2, 0, 3),
        _last_weekday(year, 5, 0),
        _observed_fixed(year, 7, 4),
        _nth_weekday(year, 9, 0, 1),
        _nth_weekday(year, 10, 0, 2),
        _observed_fixed(year, 11, 11),
        _nth_weekday(year, 11, 3, 4),
        _observed_fixed(year, 12, 25),
    }
    if year >= 2021:
        holidays.add(_observed_fixed(year, 6, 19))
    return holidays


def is_federal_holiday(day):
    # New Year’s Day observed on December 31 belongs to the following calendar year.
    return day in federal_holidays(day.year) or day in federal_holidays(day.year + 1)


def _fetch_url_with_bounded_retry(url, fetcher):
    for attempt in range(3):
        status, raw, final_url = fetcher(url)
        if status in {200, 404}:
            return status, raw, final_url
        if status == 429 or status >= 500:
            if attempt < 2:
                time.sleep(2 ** attempt)
                continue
        raise RuntimeError(f"HTTP {status} while retrieving {url}")
    raise RuntimeError(f"bounded retries exhausted for {url}")


def _fetch_with_bounded_retry(release_date, fetcher):
    url = H10_BASE + release_date.strftime("%Y%m%d") + "/"
    status, raw, final_url = _fetch_url_with_bounded_retry(url, fetcher)
    return status, raw, final_url, url


def fetch_release_page(release_date, fetcher=fetch_bytes):
    status, raw, final_url, url = _fetch_with_bounded_retry(release_date, fetcher)
    if status == 404:
        return {
            "release_date": release_date.isoformat(),
            "found": False,
            "url": url,
            "final_url": final_url,
            "reason": "OFFICIAL_CALENDAR_PAGE_NOT_FOUND",
        }
    parsed = parse_h10_release(raw, release_date.isoformat())
    return {
        "release_date": release_date.isoformat(),
        "found": True,
        "url": url,
        "final_url": final_url,
        "last_update": parse_last_update(raw),
        "parsed": parsed,
        "is_weekly": False,
    }


def _page_metadata(page):
    parsed = page["parsed"]
    return {
        "release_date": page["release_date"],
        "scheduled_monday": page.get("scheduled_monday"),
        "is_weekly": page["is_weekly"],
        "shift_days": page.get("shift_days"),
        "shift_reason": page.get("shift_reason"),
        "url": page["url"],
        "final_url": page["final_url"],
        "last_update": page.get("last_update"),
        "attempts": page.get("attempts", []),
        "last_update_after_release": bool(
            page.get("last_update")
            and page["last_update"] > page["release_date"]
        ),
        "reporting_dates": parsed["reporting_dates"],
        "currency_count": parsed["currency_count"],
        "eligible_currency_count": parsed["eligible_currency_count_excluding_vef"],
        "eligible_currency_codes": parsed["eligible_currency_codes"],
        "complete_eligible_currency_count": parsed["complete_eligible_currency_count"],
        "all_currency_missing_dates": parsed["all_currency_missing_dates"],
        "daily_currency_coverage": parsed["daily_currency_coverage"],
        "unknown_country_rows": parsed["unknown_country_rows"],
        "non_currency_rows": parsed.get("non_currency_rows", []),
        "page_sha256": parsed["page_sha256"],
    }


def _values_for_date(parsed, observation_date):
    index = parsed["reporting_dates"].index(observation_date)
    return {
        code: values["currency_units_per_usd"][index]
        for code, values in parsed["currencies"].items()
    }


def _same_value(left, right):
    if left is None or right is None:
        return left is right
    return abs(float(left) - float(right)) <= 1e-12


def _weekday_range(start, end):
    current = start
    while current <= end:
        if current.weekday() < 5:
            yield current.isoformat()
        current += timedelta(days=1)


def _write_panel(path, first_release, common_codes):
    path.parent.mkdir(parents=True, exist_ok=True)
    with gzip.open(path, "wt", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow((
            "observation_date", "first_release_date", "currency_code",
            "currency_units_per_usd", "is_nd", "first_release_page_sha256",
        ))
        for observation_date in sorted(first_release):
            record = first_release[observation_date]
            values = record["values"]
            for code in common_codes:
                value = values.get(code)
                writer.writerow((
                    observation_date,
                    record["release_date"],
                    code,
                    "" if value is None else format(float(value), ".15g"),
                    1 if value is None else 0,
                    record["page_sha256"],
                ))
    payload = path.read_bytes()
    return hashlib.sha256(payload).hexdigest(), path.stat().st_size


def _write_corrections(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with gzip.open(path, "wt", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow((
            "observation_date", "currency_code", "first_release_date",
            "correction_release_date", "first_release_value",
            "corrected_value", "first_release_page_sha256",
            "correction_page_sha256",
        ))
        for row in rows:
            writer.writerow((
                row["observation_date"], row["currency_code"],
                row["first_release_date"], row["correction_release_date"],
                "" if row["first_release_value"] is None else format(float(row["first_release_value"]), ".15g"),
                "" if row["corrected_value"] is None else format(float(row["corrected_value"]), ".15g"),
                row["first_release_page_sha256"], row["correction_page_sha256"],
            ))
    payload = path.read_bytes()
    return hashlib.sha256(payload).hexdigest(), path.stat().st_size


def run_full_archive_preflight(
    *,
    provenance,
    panel_output,
    corrections_output,
    fetcher=fetch_bytes,
    base_preflight=None,
    start_monday=START_MONDAY,
    end_monday=END_MONDAY,
    as_of_date=None,
    max_workers=MAX_WORKERS,
):
    result = {
        "task": "FED_H10_FX_TARGET_PANEL_SOURCE_PREFLIGHT",
        "execution_status": "STARTED",
        "source_acceptance": "NOT_ACCEPTED",
        "source_evidence_tier": "PROVISIONAL",
        "provenance": provenance,
        "archive_range": {
            "start_scheduled_monday": start_monday.isoformat(),
            "end_scheduled_monday": end_monday.isoformat(),
        },
        "errors": [],
    }
    try:
        if base_preflight is None:
            base_preflight = run_preflight(provenance=provenance, fetcher=fetcher)
        if base_preflight.get("execution_status") != "COMPLETED":
            result["execution_status"] = "ERROR"
            result["errors"].append("bounded H.10 sample/documentation preflight did not complete")
            result["bounded_sample_preflight"] = base_preflight
            return result
        result["release_policy"] = base_preflight.get("release_policy", {})
        result["sample_release_dates"] = base_preflight.get("sample_release_dates", [])
        result["sample_acceptance_checks"] = base_preflight.get("acceptance_checks", {})
        result["correction_pair"] = base_preflight.get("correction_pair", {})
        result["bounded_sample_preflight"] = {
            "execution_status": base_preflight.get("execution_status"),
            "source_evidence_tier": base_preflight.get("source_evidence_tier"),
            "acceptance_checks": base_preflight.get("acceptance_checks", {}),
            "sample_releases": [
                {
                    "release_date": item.get("release_date"),
                    "page_sha256": item.get("page_sha256"),
                    "currency_count": item.get("currency_count"),
                    "complete_eligible_currency_count": item.get("complete_eligible_currency_count"),
                    "reporting_dates": item.get("reporting_dates"),
                }
                for item in base_preflight.get("sample_releases", [])
            ],
        }

        as_of_date = as_of_date or date.today()
        if as_of_date < end_monday:
            raise ValueError("archive end date is later than the declared retrieval as-of date")
        release_date_lookahead_end = min(end_monday + timedelta(days=7), as_of_date)
        result["archive_range"]["release_date_lookahead_end"] = release_date_lookahead_end.isoformat()
        result["retrieval_as_of_date"] = as_of_date.isoformat()

        monday_dates = list(iter_mondays(start_monday, end_monday))
        expected_week_map = {}
        for monday in monday_dates:
            reporting_week = tuple(
                (monday - timedelta(days=7) + timedelta(days=offset)).isoformat()
                for offset in range(5)
            )
            expected_week_map[reporting_week] = monday
        expected_observation_dates = {
            (start_monday - timedelta(days=7) + timedelta(days=offset)).isoformat()
            for offset in range((end_monday - start_monday).days + 5)
            if (start_monday - timedelta(days=7) + timedelta(days=offset)).weekday() < 5
            and (start_monday - timedelta(days=7) + timedelta(days=offset)) <= (end_monday - timedelta(days=3))
        }
        first_observation_date = min(expected_observation_dates)
        last_observation_date = max(expected_observation_dates)

        index_status, index_raw, index_final = _fetch_url_with_bounded_retry(
            CALENDAR_ARCHIVE_INDEX_URL, fetcher
        )
        if index_status != 200:
            raise RuntimeError(f"official Federal Reserve calendar archive index returned HTTP {index_status}")
        archive_url_map = parse_calendar_archive_index(index_raw)
        result["release_calendar_index"] = {
            "url": CALENDAR_ARCHIVE_INDEX_URL,
            "final_url": index_final,
            "page_sha256": hashlib.sha256(index_raw).hexdigest(),
            "mapped_month_count": len(archive_url_map),
            "mapped_months": [f"{year}-{month:02d}" for year, month in sorted(archive_url_map)],
        }

        calendar_months = list(iter_calendar_months(start_monday, release_date_lookahead_end))

        def fetch_calendar_month(item):
            year, month = item
            candidate_urls = []
            indexed_url = archive_url_map.get((year, month))
            if indexed_url:
                candidate_urls.append(indexed_url)
            candidate_urls.extend(calendar_url_candidates(year, month))
            errors = []
            for url in dict.fromkeys(candidate_urls):
                status, raw, final_url = _fetch_url_with_bounded_retry(url, fetcher)
                if status != 200:
                    errors.append(f"{url}: HTTP {status}")
                    continue
                try:
                    release_dates = parse_monthly_h10_calendar(raw, year, month)
                except ValueError as exc:
                    errors.append(f"{url}: {exc}")
                    continue
                return {
                    "year": year,
                    "month": month,
                    "url": url,
                    "final_url": final_url,
                    "resolved_from_archive_index": bool(indexed_url and url == indexed_url),
                    "page_sha256": hashlib.sha256(raw).hexdigest(),
                    "h10_release_dates": [item.isoformat() for item in release_dates],
                }
            raise RuntimeError(
                f"could not resolve official Federal Reserve calendar for {year}-{month:02d}: "
                + "; ".join(errors)
            )

        calendar_pages = []
        calendar_pages = []
        with ThreadPoolExecutor(max_workers=max_workers) as pool:
            futures = {
                pool.submit(fetch_calendar_month, item): item
                for item in calendar_months
            }
            for future in as_completed(futures):
                calendar_pages.append(future.result())
        calendar_pages.sort(key=lambda item: (item["year"], item["month"]))
        archive_release_dates = sorted({
            date.fromisoformat(release_day)
            for item in calendar_pages
            for release_day in item["h10_release_dates"]
            if start_monday <= date.fromisoformat(release_day) <= release_date_lookahead_end
        })
        if not archive_release_dates:
            raise RuntimeError("official monthly Federal Reserve calendars contain no H.10 release dates in the requested archive range")
        calendar_digest_payload = json.dumps({"index_sha256": result["release_calendar_index"]["page_sha256"], "pages": calendar_pages}, sort_keys=True, separators=(",", ":")).encode("utf-8")
        result["release_calendar"] = {
            "source": "FEDERAL_RESERVE_BOARD_MONTHLY_NEWEVENTS_CALENDARS",
            "url_base": MONTHLY_CALENDAR_BASE,
            "archive_index": result["release_calendar_index"],
            "page_count": len(calendar_pages),
            "expected_page_count": len(calendar_months),
            "pages": calendar_pages,
            "page_sha256": hashlib.sha256(calendar_digest_payload).hexdigest(),
            "archive_release_date_count": len(archive_release_dates),
            "archive_release_dates": [item.isoformat() for item in archive_release_dates],
            "range_start": start_monday.isoformat(),
            "target_schedule_end": end_monday.isoformat(),
            "range_end": release_date_lookahead_end.isoformat(),
        }
        pages = []
        with ThreadPoolExecutor(max_workers=max_workers) as pool:
            futures = {
                pool.submit(fetch_release_page, release_date, fetcher): release_date
                for release_date in archive_release_dates
            }
            for future in as_completed(futures):
                release_date = futures[future]
                try:
                    pages.append(future.result())
                except Exception as exc:
                    pages.append({
                        "release_date": release_date.isoformat(),
                        "found": False,
                        "url": H10_BASE + release_date.strftime("%Y%m%d") + "/",
                        "reason": "PAGE_FETCH_OR_PARSE_ERROR",
                        "error": str(exc),
                    })
        pages.sort(key=lambda item: item["release_date"])
        missing_calendar_pages = [
            item for item in pages
            if not item["found"] and item.get("reason") == "OFFICIAL_CALENDAR_PAGE_NOT_FOUND"
        ]
        page_parse_errors = [
            item for item in pages
            if not item["found"] and item.get("reason") == "PAGE_FETCH_OR_PARSE_ERROR"
        ]
        found_pages = [item for item in pages if item["found"]]
        result["missing_release_calendar_pages"] = missing_calendar_pages
        result["page_parse_errors"] = page_parse_errors
        result["release_calendar_page_count"] = len(archive_release_dates)
        result["release_pages_fetched"] = len(found_pages)

        feed_status, feed_raw, feed_final = _fetch_url_with_bounded_retry(
            ANNOUNCEMENTS_URL, fetcher
        )
        if feed_status != 200:
            raise RuntimeError(f"H.10 announcements feed returned HTTP {feed_status}")
        entries = parse_announcement_entries(feed_raw)
        notices = classify_h10_notices(entries)
        scope_start = start_monday
        scope_end = release_date_lookahead_end
        for notice in notices:
            correction_day = date.fromisoformat(notice["correction_date"])
            notice["in_archive_scope"] = scope_start <= correction_day <= scope_end
        in_scope_notices = [notice for notice in notices if notice["in_archive_scope"]]
        result["correction_notices"] = notices
        result["announcements_feed"] = {
            "url": ANNOUNCEMENTS_URL,
            "final_url": feed_final,
            "page_sha256": hashlib.sha256(feed_raw).hexdigest(),
            "parsed_entry_count": len(entries),
            "h10_correction_or_delay_notice_count": len(notices),
            "in_archive_scope_notice_count": len(in_scope_notices),
        }

        pages_by_reporting_week = defaultdict(list)
        unmatched_release_pages = []
        out_of_scope_release_pages = []
        for page in found_pages:
            reporting_dates = page["parsed"]["reporting_dates"]
            reporting_key = tuple(reporting_dates)
            if reporting_key in expected_week_map:
                pages_by_reporting_week[reporting_key].append(page)
                continue
            if max(reporting_dates) < first_observation_date or min(reporting_dates) > last_observation_date:
                page["scope"] = "OUT_OF_SCOPE_REPORTING_WEEK"
                out_of_scope_release_pages.append(page)
            else:
                page["scope"] = "UNMATCHED_REPORTING_WEEK"
                unmatched_release_pages.append(page)

        weekly_pages = []
        correction_pages = []
        missing_week_mondays = []
        shifted_release_weeks = []
        unexplained_shifts = []
        for reporting_key, scheduled_monday in expected_week_map.items():
            group = sorted(
                pages_by_reporting_week.get(reporting_key, []),
                key=lambda item: item["release_date"],
            )
            if not group:
                missing_week_mondays.append(scheduled_monday.isoformat())
                continue
            first_page = group[0]
            first_page["is_weekly"] = True
            first_page["scheduled_monday"] = scheduled_monday.isoformat()
            first_page["shift_days"] = (
                date.fromisoformat(first_page["release_date"]) - scheduled_monday
            ).days
            delay_notice = any(
                notice["scope"] == "PUBLISHING_DELAY"
                and notice["announcement_date"] == scheduled_monday.isoformat()
                for notice in in_scope_notices
            )
            if first_page["shift_days"] == 0:
                first_page["shift_reason"] = "ON_SCHEDULE"
            elif is_federal_holiday(scheduled_monday):
                first_page["shift_reason"] = "FEDERAL_HOLIDAY"
            elif delay_notice:
                first_page["shift_reason"] = "ANNOUNCED_DELAY"
            else:
                first_page["shift_reason"] = "UNEXPLAINED_SHIFT"
            if first_page["shift_days"] != 0:
                shift = {
                    "scheduled_monday": scheduled_monday.isoformat(),
                    "release_date": first_page["release_date"],
                    "shift_days": first_page["shift_days"],
                    "reason": first_page["shift_reason"],
                }
                shifted_release_weeks.append(shift)
                if first_page["shift_reason"] == "UNEXPLAINED_SHIFT":
                    unexplained_shifts.append(shift)
            weekly_pages.append(first_page)
            for correction_page in group[1:]:
                correction_page["is_weekly"] = False
                correction_page["scheduled_monday"] = scheduled_monday.isoformat()
                correction_page["shift_days"] = None
                correction_page["shift_reason"] = "CORRECTION_OR_REPOST_FOR_EXISTING_REPORTING_WEEK"
                correction_page["correction_of_scheduled_monday"] = scheduled_monday.isoformat()
                correction_pages.append(correction_page)

        all_pages = sorted(
            weekly_pages + correction_pages,
            key=lambda item: item["release_date"],
        )
        weekly_metadata = [_page_metadata(page) for page in weekly_pages]
        correction_metadata = [_page_metadata(page) for page in correction_pages]
        unmatched_metadata = [_page_metadata(page) for page in unmatched_release_pages]
        out_of_scope_metadata = [_page_metadata(page) for page in out_of_scope_release_pages]
        result["expected_week_count"] = len(monday_dates)
        result["found_week_count"] = len(weekly_pages)
        result["missing_week_mondays"] = missing_week_mondays
        result["shifted_release_weeks"] = shifted_release_weeks
        result["weekly_pages"] = weekly_metadata
        result["special_correction_pages"] = correction_metadata
        result["unmatched_release_pages"] = unmatched_metadata
        result["out_of_scope_release_pages"] = out_of_scope_metadata
        result["unclassified_off_schedule_pages"] = unmatched_metadata

        overlaps = []
        first_release_map = {}
        for page in all_pages:
            parsed = page["parsed"]
            release_date = page["release_date"]
            for observation_date in parsed["reporting_dates"]:
                if observation_date not in expected_observation_dates:
                    continue
                values = _values_for_date(parsed, observation_date)
                if observation_date in first_release_map:
                    original = first_release_map[observation_date]
                    changed = []
                    for code in sorted(set(original["values"]) | set(values)):
                        if not _same_value(values.get(code), original["values"].get(code)):
                            changed.append(code)
                    overlaps.append({
                        "observation_date": observation_date,
                        "first_release_date": original["release_date"],
                        "later_release_date": release_date,
                        "later_page_is_weekly": bool(page["is_weekly"]),
                        "changed_currency_count": len(changed),
                        "changed_currency_codes": sorted(changed),
                    })
                else:
                    first_release_map[observation_date] = {
                        "release_date": release_date,
                        "page_sha256": parsed["page_sha256"],
                        "values": values,
                    }
        weekly_overlap_events = [
            item for item in overlaps if item["later_page_is_weekly"]
        ]
        result["overlap_events"] = overlaps
        result["weekly_overlap_events"] = weekly_overlap_events

        correction_rows = []
        page_by_release_date = {page["release_date"]: page for page in all_pages}
        preserved_primary_corrections = []
        for notice in in_scope_notices:
            if notice["target_panel_relevance"] != "PRIMARY_PANEL_RELEVANT":
                continue
            correction_date = notice["correction_date"]
            matching_pages = [
                page for page in correction_pages
                if page["release_date"] == correction_date
            ]
            related = [
                item for item in overlaps
                if item["later_release_date"] == correction_date
            ]
            changed_codes = sorted({
                code for item in related for code in item["changed_currency_codes"]
            })
            if matching_pages and related:
                preserved_primary_corrections.append({
                    "correction_date": correction_date,
                    "changed_observation_dates": sorted({
                        item["observation_date"] for item in related
                    }),
                    "changed_currency_count": len(changed_codes),
                    "changed_currency_codes": changed_codes,
                    "page_sha256": matching_pages[0]["parsed"]["page_sha256"],
                })
        for item in overlaps:
            if item["changed_currency_count"] == 0:
                continue
            original = first_release_map[item["observation_date"]]
            later_page = page_by_release_date[item["later_release_date"]]
            corrected_values = _values_for_date(later_page["parsed"], item["observation_date"])
            for code in item["changed_currency_codes"]:
                correction_rows.append({
                    "observation_date": item["observation_date"],
                    "currency_code": code,
                    "first_release_date": item["first_release_date"],
                    "correction_release_date": item["later_release_date"],
                    "first_release_value": original["values"].get(code),
                    "corrected_value": corrected_values.get(code),
                    "first_release_page_sha256": original["page_sha256"],
                    "correction_page_sha256": later_page["parsed"]["page_sha256"],
                })

        unexplained_overlaps = [
            item for item in overlaps
            if any(code != "VEF" for code in item["changed_currency_codes"])
            and not any(
                notice["correction_date"] == item["later_release_date"]
                and notice["target_panel_relevance"] in {
                    "PRIMARY_PANEL_RELEVANT", "EXCLUDED_VEF_DIAGNOSTIC",
                    "UNRESOLVED_PRIMARY_PANEL",
                }
                for notice in in_scope_notices
            )
        ]
        unclassified_vef_diagnostic_overlaps = [
            item for item in overlaps
            if item["changed_currency_codes"]
            and set(item["changed_currency_codes"]) <= {"VEF"}
            and not any(
                notice["correction_date"] == item["later_release_date"]
                and notice["target_panel_relevance"] == "EXCLUDED_VEF_DIAGNOSTIC"
                for notice in in_scope_notices
            )
        ]
        unresolved_notices = [
            notice for notice in in_scope_notices
            if notice["target_panel_relevance"] == "UNRESOLVED_PRIMARY_PANEL"
        ]
        relevant_notices = [
            notice for notice in in_scope_notices
            if notice["target_panel_relevance"] == "PRIMARY_PANEL_RELEVANT"
        ]

        last_update_after_release = [
            page["release_date"]
            for page in weekly_metadata
            if page["last_update_after_release"]
        ]
        unresolved_last_updates = [
            item for item in weekly_metadata
            if not item["last_update"] or (
                item["last_update_after_release"]
                and not _last_update_has_only_excluded_scope_notices(
                    item["last_update"], in_scope_notices
                )
            )
        ]
        unresolved_correction_page_updates = [
            page["release_date"] for page in correction_metadata
            if not page["last_update"] or page["last_update_after_release"]
        ]
        in_scope_pages = weekly_pages + correction_pages + unmatched_release_pages
        unknown_rows = sorted({
            country
            for page in in_scope_pages
            for country in page["parsed"]["unknown_country_rows"]
        })
        non_currency_rows = sorted({
            row
            for page in in_scope_pages
            for row in page["parsed"].get("non_currency_rows", [])
        })
        result["unknown_country_rows"] = unknown_rows
        result["non_currency_rows"] = non_currency_rows
        common_codes = sorted(
            set.intersection(*[
                set(page["parsed"]["eligible_currency_codes"])
                for page in weekly_pages
            ])
        ) if weekly_pages else []
        all_observation_dates = sorted(first_release_map)
        expected_weekdays = []
        cursor = start_monday - timedelta(days=7)
        final_observation_day = end_monday - timedelta(days=3)
        while cursor <= final_observation_day:
            if cursor.weekday() < 5:
                expected_weekdays.append(cursor.isoformat())
            cursor += timedelta(days=1)
        missing_observation_dates = sorted(set(expected_weekdays) - set(all_observation_dates))
        all_nd_dates = []
        below_minimum_dates = []
        daily_rows = []
        for observation_date in all_observation_dates:
            values = first_release_map[observation_date]["values"]
            available = sum(values.get(code) is not None for code in common_codes)
            all_nd = available == 0
            if all_nd:
                all_nd_dates.append(observation_date)
            elif available < PRIMARY_MIN_CURRENCIES:
                below_minimum_dates.append({
                    "observation_date": observation_date,
                    "available_eligible_currency_count": available,
                })
            daily_rows.append({
                "observation_date": observation_date,
                "available_eligible_currency_count": available,
                "all_eligible_currencies_nd": all_nd,
                "first_release_date": first_release_map[observation_date]["release_date"],
                "first_release_page_sha256": first_release_map[observation_date]["page_sha256"],
            })
        unexplained_all_nd_dates = [
            observation_date for observation_date in all_nd_dates
            if not is_federal_holiday(date.fromisoformat(observation_date))
        ]
        result["daily_coverage"] = {
            "expected_weekday_count": len(expected_weekdays),
            "observed_date_count": len(all_observation_dates),
            "missing_weekday_dates": missing_observation_dates,
            "common_eligible_currency_count": len(common_codes),
            "common_eligible_currency_codes": common_codes,
            "all_currency_nd_dates": all_nd_dates,
            "all_currency_nd_dates_not_federal_holidays": unexplained_all_nd_dates,
            "dates_below_18_available_eligible_currencies": below_minimum_dates,
            "daily_rows": daily_rows,
        }
        result["correction_reconciliation"] = {
            "h10_correction_or_delay_notice_count": len(notices),
            "in_archive_scope_notice_count": len(in_scope_notices),
            "primary_panel_relevant_notice_count": len(relevant_notices),
            "unresolved_primary_panel_notice_count": len(unresolved_notices),
            "excluded_vef_notice_count": sum(n["scope"] == "VEF_ONLY" for n in in_scope_notices),
            "excluded_index_notice_count": sum(n["scope"] == "DOLLAR_INDEX_ONLY" for n in in_scope_notices),
            "ddp_only_notice_count": sum(n["scope"] == "DDP_ONLY" for n in in_scope_notices),
            "correction_page_count": len(correction_pages),
            "changed_observation_count": len({(item["observation_date"], item["later_release_date"]) for item in overlaps if item["changed_currency_count"]}),
            "changed_currency_value_count": len(correction_rows),
            "preserved_primary_corrections": preserved_primary_corrections,
            "unexplained_changed_overlaps": unexplained_overlaps,
            "unclassified_vef_diagnostic_overlaps": unclassified_vef_diagnostic_overlaps,
            "pages_with_last_update_after_release": last_update_after_release,
            "pages_missing_last_update": [
                item["release_date"] for item in weekly_metadata if not item["last_update"]
            ],
            "unresolved_first_vintage_pages": [
                item["release_date"] for item in unresolved_last_updates
            ],
            "unresolved_correction_page_updates": unresolved_correction_page_updates,
            "unclassified_release_pages": unmatched_metadata,
        }

        panel_hash = _write_panel(panel_output, first_release_map, common_codes)
        corrections_hash = _write_corrections(corrections_output, correction_rows)
        result["panel_output"] = {
            "path": str(panel_output),
            "sha256": panel_hash,
            "row_count": len(all_observation_dates) * len(common_codes),
        }
        result["corrections_output"] = {
            "path": str(corrections_output),
            "sha256": corrections_hash,
            "row_count": len(correction_rows),
        }
        result["acceptance_checks"] = {
            "official_release_policy_verified": bool(
                base_preflight.get("release_policy", {}).get("checks")
                and all(base_preflight["release_policy"]["checks"].values())
            ),
            "bounded_sample_pages_verified": bool(
                base_preflight.get("acceptance_checks")
                and all(base_preflight["acceptance_checks"].values())
            ),
            "official_monthly_release_calendars_parsed": (
                result["release_calendar"]["page_count"] == result["release_calendar"]["expected_page_count"]
                and all(item["h10_release_dates"] for item in result["release_calendar"]["pages"])
                and result["release_calendar"]["archive_release_date_count"] > 0
            ),
            "all_calendar_listed_pages_retrieved": not missing_calendar_pages and not page_parse_errors,
            "all_expected_weekly_release_pages_found": (
                len(weekly_pages) == len(monday_dates) and not missing_week_mondays
            ),
            "weekly_release_dates_unique": (
                len({item["release_date"] for item in weekly_pages}) == len(weekly_pages)
            ),
            "weekly_release_pages_do_not_overlap": not weekly_overlap_events,
            "no_unmatched_release_pages_overlapping_target_range": not unmatched_release_pages,
            "all_shifted_releases_explained": not unexplained_shifts,
            "weekday_observation_coverage_complete": not missing_observation_dates,
            "at_least_18_common_eligible_currencies": len(common_codes) >= PRIMARY_MIN_CURRENCIES,
            "no_unmapped_country_rows": not unknown_rows,
            "all_nonholiday_days_have_at_least_18_eligible_rates": not below_minimum_dates,
            "all_currency_nd_dates_explained_as_federal_holidays": not unexplained_all_nd_dates,
            "all_primary_corrections_preserved": len(preserved_primary_corrections) == len(relevant_notices),
            "no_unresolved_primary_correction_scope": not unresolved_notices,
            "no_unexplained_page_overlaps": not unexplained_overlaps,
            "first_vintage_pages_not_modified_after_release": not unresolved_last_updates,
            "correction_pages_have_consistent_last_update": not unresolved_correction_page_updates,
        }
        result["source_acceptance"] = (
            "ACCEPTED_FOR_TARGET_CONSTRUCTION"
            if all(result["acceptance_checks"].values())
            else "NOT_ACCEPTED"
        )
        result["source_evidence_tier"] = (
            "VERIFIED_FIRST_RELEASE_ARCHIVE"
            if result["source_acceptance"] == "ACCEPTED_FOR_TARGET_CONSTRUCTION"
            else "PROVISIONAL_FIRST_RELEASE_ARCHIVE"
        )
        result["first_vintage_integrity"] = (
            "PRESERVED_WITH_SEPARATE_CORRECTION_PAGES"
            if not unresolved_last_updates and not unresolved_correction_page_updates and not unresolved_notices and not unexplained_overlaps
            else "UNRESOLVED"
        )
        result["execution_status"] = "COMPLETED"
    except Exception as exc:
        result["execution_status"] = "ERROR"
        result["errors"].append(str(exc))
    return result

def main():
    parser = __import__("argparse").ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--panel-output", type=Path, required=True)
    parser.add_argument("--corrections-output", type=Path, required=True)
    parser.add_argument("--source-sha", required=True)
    parser.add_argument("--source-comment-id", required=True)
    parser.add_argument("--source-control-pr", required=True)
    parser.add_argument("--source-actor", required=True)
    args = parser.parse_args()
    provenance = {
        "source_sha": args.source_sha,
        "source_comment_id": args.source_comment_id,
        "source_control_pr": args.source_control_pr,
        "source_actor": args.source_actor,
    }
    result = run_full_archive_preflight(
        provenance=provenance,
        panel_output=args.panel_output,
        corrections_output=args.corrections_output,
    )
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps({
        "execution_status": result["execution_status"],
        "source_acceptance": result["source_acceptance"],
        "source_evidence_tier": result["source_evidence_tier"],
        "expected_week_count": result.get("expected_week_count", 0),
        "found_week_count": result.get("found_week_count", 0),
        "missing_week_count": len(result.get("missing_week_mondays", [])),
        "observation_dates": result.get("daily_coverage", {}).get("observed_date_count"),
        "common_currency_count": len(result.get("common_eligible_currency_codes", [])),
        "correction_notice_count": len(result.get("correction_notices", [])),
        "first_vintage_integrity": result.get("first_vintage_integrity", "UNRESOLVED"),
        "errors": result["errors"],
    }, sort_keys=True))
    return 0 if result["execution_status"] == "COMPLETED" else 1


if __name__ == "__main__":
    raise SystemExit(main())
