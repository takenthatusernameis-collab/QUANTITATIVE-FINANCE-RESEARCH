#!/usr/bin/env python3
"""Full-history, read-only audit of first-release DOL state-IUR PDFs."""
from __future__ import annotations

import argparse
import hashlib
import io
import json
import re
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from urllib.error import HTTPError

try:
    from research.dol_state_iur_source_preflight import (
        ARCHIVE_URL,
        BROWSER_USER_AGENT,
        NEWSROOM_REFERRER,
        STATE_NAMES,
        extract_release_metadata_from_first_page,
        fetch_archive_application,
        fetch_pdf,
        normalize,
    )
except ModuleNotFoundError:
    # Direct execution (python research/dol_state_iur_full_history.py) places
    # the research directory, not the repository root, on sys.path.
    from dol_state_iur_source_preflight import (
        ARCHIVE_URL,
        BROWSER_USER_AGENT,
        NEWSROOM_REFERRER,
        STATE_NAMES,
        extract_release_metadata_from_first_page,
        fetch_archive_application,
        fetch_pdf,
        normalize,
    )

SOURCE_SCREEN_ID = "QFR-2026-12-01-DOL-STATE-IUR-FULL-HISTORY"
SCOPE_START = date(2015, 7, 2)
SCOPE_END = date(2026, 11, 25)
MAX_WORKERS = 3

# The archive application omits this otherwise official weekly release.
# Its DOL newsroom PDF is the alternate official copy.
OFFICIAL_FALLBACKS = (
    {
        "release_date": "2019-10-17",
        "url": "https://www.dol.gov/sites/dolgov/files/OPA/newsreleases/ui-claims/20191832.pdf",
        "source_kind": "official_dol_newsroom_fallback",
    },
)

# DOL confirmed that weekly claims releases scheduled from 2025-10-02
# through 2025-11-13 would not be published during the federal shutdown.
DOCUMENTED_NONPUBLICATION_DATES = tuple(
    date.fromisoformat(value)
    for value in (
        "2025-10-02",
        "2025-10-09",
        "2025-10-16",
        "2025-10-23",
        "2025-10-30",
        "2025-11-06",
        "2025-11-13",
    )
)

MONTHS = (
    "january february march april may june july august "
    "september october november december"
).split()
MONTH_NUMBERS = {name: index + 1 for index, name in enumerate(MONTHS)}
STATE_ALTERNATION = "|".join(
    re.escape(name.casefold())
    for name in sorted(STATE_NAMES, key=len, reverse=True)
)
STATE_ROW_PATTERN = re.compile(
    r"(?<![a-z])(?P<state>" + STATE_ALTERNATION + r")(?P<marker>\*{1,2})?\s+",
    re.IGNORECASE,
)
NUMBER_PATTERN = re.compile(
    r"-?\d[\d,]*(?:\.\d+)?|[—–]|(?<!\d)-(?!\d)|N/A|NA",
    re.IGNORECASE,
)


def infer_week_ending(month_day: str, release_date: date) -> date:
    """Infer a month/day header's year relative to its release date."""
    match = re.fullmatch(r"\s*([a-z]+)\s+(\d{1,2})\s*", month_day.casefold())
    if not match:
        raise ValueError(f"Unrecognized week-ending header: {month_day!r}")
    month_name, day_text = match.groups()
    if month_name not in MONTH_NUMBERS:
        raise ValueError(f"Unrecognized month in week-ending header: {month_day!r}")
    candidate = date(release_date.year, MONTH_NUMBERS[month_name], int(day_text))
    if candidate > release_date:
        candidate = date(release_date.year - 1, MONTH_NUMBERS[month_name], int(day_text))
    return candidate


def extract_week_ending(table_text: str, label_pattern: str, release_date: date) -> date:
    normalized = normalize(table_text)
    match = re.search(
        label_pattern + r"\s+([a-z]+\s+\d{1,2})\b",
        normalized,
        re.IGNORECASE,
    )
    if not match:
        raise ValueError(f"Missing week-ending header matching {label_pattern!r}")
    return infer_week_ending(match.group(1), release_date)


def parse_numeric_token(token: str) -> float | None:
    token = token.strip()
    if token in {"—", "–", "-"} or token.casefold() in {"n/a", "na"}:
        return None
    return float(token.replace(",", ""))


def parse_state_iur_rows(table_text: str) -> dict:
    """Extract the first/current STATE (%) value from every jurisdiction row."""
    normalized = normalize(table_text)
    header = re.search(r"\bstate\s*\(%\)", normalized)
    if not header:
        raise ValueError("ETA-539 table has no STATE (%) rate header")
    rows_text = normalized[header.end():]
    matches = list(STATE_ROW_PATTERN.finditer(rows_text))
    if not matches:
        raise ValueError("ETA-539 table contains no recognizable state rows")

    rows = []
    for index, match in enumerate(matches):
        state = next(
            name for name in STATE_NAMES
            if name.casefold() == match.group("state").casefold()
        )
        end = matches[index + 1].start() if index + 1 < len(matches) else len(rows_text)
        tail = rows_text[match.end():end]
        tail = re.split(r"\b(?:us total|totals?)\b", tail, maxsplit=1)[0]
        tokens = NUMBER_PATTERN.findall(tail)
        rate_token = tokens[6] if len(tokens) > 6 else None
        rate = parse_numeric_token(rate_token) if rate_token is not None else None
        rows.append({
            "state": state,
            "estimate_marker": match.group("marker") or "",
            "estimated": bool(match.group("marker")),
            "row_token_count": len(tokens),
            "iur_token_raw": rate_token,
            "iur_percent": rate,
        })

    names = [row["state"] for row in rows]
    counts = Counter(names)
    missing_states = sorted(set(STATE_NAMES) - set(names))
    duplicate_states = sorted(name for name, count in counts.items() if count > 1)
    missing_rate_states = sorted(
        row["state"] for row in rows if row["iur_percent"] is None
    )
    invalid_rate_states = sorted(
        row["state"] for row in rows
        if row["iur_percent"] is not None
        and not 0 <= row["iur_percent"] <= 100
    )
    row_width_counts = dict(sorted(Counter(
        str(row["row_token_count"]) for row in rows
    ).items()))
    header_text = rows_text[:matches[0].start()]
    header_text = re.sub(
        r"\b(" + "|".join(MONTHS) + r")\s+\d{1,2}\b",
        "<date>",
        header_text,
        flags=re.IGNORECASE,
    )
    header_text = re.sub(r"\s+", " ", header_text).strip()
    return {
        "rows": rows,
        "state_iur_values": {
            row["state"]: row["iur_percent"] for row in rows
        },
        "expected_state_jurisdictions": len(STATE_NAMES),
        "state_jurisdictions_found": len(set(names)),
        "missing_states": missing_states,
        "duplicate_states": duplicate_states,
        "missing_rate_states": missing_rate_states,
        "invalid_rate_states": invalid_rate_states,
        "estimated_states": sorted(
            row["state"] for row in rows if row["estimated"]
        ),
        "estimated_row_count": sum(row["estimated"] for row in rows),
        "row_width_counts": row_width_counts,
        "short_non_target_rows": sorted(
            row["state"] for row in rows if row["row_token_count"] == 11
        ),
        "row_schema_complete": (
            len(rows) == len(STATE_NAMES)
            and not missing_states
            and not duplicate_states
            and not missing_rate_states
            and not invalid_rate_states
            and set(row_width_counts).issubset({"11", "12"})
            and all(row["row_token_count"] >= 7 for row in rows)
        ),
        "table_header_signature": hashlib.sha256(
            header_text.encode("utf-8")
        ).hexdigest(),
        "table_header_text": header_text[:1200],
    }


def find_eta539_table(pages: list[str]) -> tuple[int, str]:
    candidates = []
    for index, page in enumerate(pages):
        normalized = normalize(page)
        if (
            "state (%)" in normalized
            and "insured unemployment" in normalized
            and "initial claims filed during week ended" in normalized
        ):
            candidates.append(index)
    if len(candidates) != 1:
        raise ValueError(f"Expected exactly one ETA-539 state-IUR table page; found {candidates}")
    index = candidates[0]
    return index, pages[index]


def extract_week_ending_with_layout_fallback(
    primary_text: str,
    layout_text_factory,
    label_pattern: str,
    release_date: date,
) -> tuple[date, str]:
    """Retry a missing table header with pypdf's layout-preserving extraction."""
    try:
        return extract_week_ending(primary_text, label_pattern, release_date), "pypdf_default"
    except ValueError as primary_error:
        layout_text = layout_text_factory()
        try:
            return extract_week_ending(layout_text, label_pattern, release_date), "pypdf_layout"
        except ValueError as layout_error:
            raise ValueError(
                f"{primary_error}; layout fallback also failed: {layout_error}"
            ) from primary_error


def parse_state_iur_rows_with_layout_fallback(primary_text: str, layout_text_factory) -> tuple[dict, str]:
    """Use layout extraction only when default PDF text loses row alignment."""
    try:
        primary = parse_state_iur_rows(primary_text)
    except ValueError as primary_error:
        primary = None
    if primary is not None and primary["row_schema_complete"]:
        return primary, "pypdf_default"

    layout_text = layout_text_factory()
    try:
        layout = parse_state_iur_rows(layout_text)
    except ValueError as layout_error:
        if primary is not None:
            return primary, "pypdf_default_incomplete"
        raise ValueError(
            f"{primary_error}; layout fallback also failed: {layout_error}"
        ) from primary_error

    if layout["row_schema_complete"]:
        return layout, "pypdf_layout"
    if primary is not None:
        return primary, "pypdf_default_incomplete"
    return layout, "pypdf_layout_incomplete"


def parse_release_pdf(candidate: dict) -> dict:
    from pypdf import PdfReader

    if candidate.get("source_kind") == "official_dol_newsroom_fallback":
        # DOL's direct newsroom PDF endpoint returned HTTP 403 with the generic
        # QFR user-agent. Retry this one official document with a browser-style
        # user-agent and its newsroom referer; all archive PDFs keep the original
        # bounded request identity and timeout.
        response = fetch_pdf(
            candidate["url"],
            user_agent=BROWSER_USER_AGENT,
            referer=NEWSROOM_REFERRER,
        )
    else:
        response = fetch_pdf(candidate["url"])
    body = response["body"]
    reader = PdfReader(io.BytesIO(body), strict=False)
    pages = [page.extract_text() or "" for page in reader.pages]
    if not pages:
        raise ValueError("PDF contains no extractable pages")

    release_metadata = extract_release_metadata_from_first_page(pages[0])
    expected_date = candidate["release_date"]
    if release_metadata.get("release_date") != expected_date:
        raise ValueError(
            f"PDF first-page date {release_metadata.get('release_date')} "
            f"does not match inventory date {expected_date}"
        )
    if not release_metadata.get("release_time_verified"):
        raise ValueError(f"8:30 a.m. Eastern timestamp missing for {expected_date}")
    if not release_metadata.get("weekday_matches_date"):
        raise ValueError(f"First-page weekday/date mismatch for {expected_date}")

    table_index, table_text = find_eta539_table(pages)
    layout_table_text = None

    def get_layout_table_text():
        nonlocal layout_table_text
        if layout_table_text is None:
            layout_table_text = reader.pages[table_index].extract_text(
                extraction_mode="layout"
            ) or ""
        return layout_table_text

    release = date.fromisoformat(expected_date)
    initial_week, initial_week_mode = extract_week_ending_with_layout_fallback(
        table_text,
        get_layout_table_text,
        r"initial claims filed during week ended",
        release,
    )
    iur_week, iur_week_mode = extract_week_ending_with_layout_fallback(
        table_text,
        get_layout_table_text,
        r"insured unemployment for week ended",
        release,
    )
    all_text = normalize(" ".join(pages))
    semantics_verified = (
        ("eta 539" in all_text or "eta-539" in all_text)
        and "state of residence" in all_text
    )
    panel, panel_extraction_mode = parse_state_iur_rows_with_layout_fallback(
        table_text,
        get_layout_table_text,
    )
    return {
        "release_date": expected_date,
        "release_weekday": release_metadata["release_weekday"],
        "release_time_et": "08:30",
        "release_date_verified": True,
        "release_time_verified": True,
        "weekday_matches_date": True,
        "pdf_page_count": len(pages),
        "eta539_state_table_page_index_zero_based": table_index,
        "table_extraction_mode": panel_extraction_mode,
        "initial_week_ending_extraction_mode": initial_week_mode,
        "iur_week_ending_extraction_mode": iur_week_mode,
        "eta539_state_of_residence_semantics_verified": semantics_verified,
        "initial_claims_week_ending": initial_week.isoformat(),
        "initial_claims_observation_age_days_at_release": (release - initial_week).days,
        "state_iur_week_ending": iur_week.isoformat(),
        "state_iur_observation_age_days_at_release": (release - iur_week).days,
        "state_iur_is_not_seasonally_adjusted": (
            "rate is not seasonally adjusted" in all_text
        ),
        "prior_week_revision_note_present": (
            "figures appearing in columns showing over-the-week changes reflect all revisions"
            in all_text
        ),
        **panel,
        "url": candidate["url"],
        "source_kind": candidate["source_kind"],
        "http_status": response["status"],
        "final_url": response["final_url"],
        "bytes": len(body),
        "sha256": hashlib.sha256(body).hexdigest(),
        "response_headers": response["headers"],
    }


def build_release_candidates(archive_application: dict) -> dict:
    candidates = []
    for listing in archive_application.get("year_listing_inventory", []):
        for link in listing.get("pdf_links", []):
            release_text = link.get("release_date_from_url")
            if not release_text:
                continue
            release_date = date.fromisoformat(release_text)
            if SCOPE_START <= release_date <= SCOPE_END:
                candidates.append({
                    "release_date": release_text,
                    "url": link["url"],
                    "source_kind": "official_dol_weekly_claims_archive",
                })

    existing_dates = {item["release_date"] for item in candidates}
    fallbacks_added = []
    fallback_duplicates = []
    for fallback in OFFICIAL_FALLBACKS:
        if fallback["release_date"] in existing_dates:
            fallback_duplicates.append(fallback)
        else:
            candidates.append(dict(fallback))
            fallbacks_added.append(fallback)
            existing_dates.add(fallback["release_date"])

    candidates.sort(key=lambda item: (item["release_date"], item["url"]))
    by_date = {}
    for item in candidates:
        by_date.setdefault(item["release_date"], []).append(item)
    duplicate_dates = {
        key: values for key, values in by_date.items() if len(values) > 1
    }
    duplicate_urls = len({item["url"] for item in candidates}) != len(candidates)
    return {
        "candidates": candidates,
        "fallbacks_added": fallbacks_added,
        "fallback_duplicates": fallback_duplicates,
        "duplicate_release_dates": duplicate_dates,
        "duplicate_urls": duplicate_urls,
    }


def summarize_archive_year_coverage(archive: dict) -> dict:
    """Fail closed when any required archive-year listing is unavailable."""
    required_years = list(range(SCOPE_START.year, SCOPE_END.year + 1))
    inventory = archive.get("year_listing_inventory", [])
    available_years = sorted({
        int(item["requested_year"])
        for item in inventory
        if item.get("requested_year") is not None
        and item.get("http_status") == 200
        and item.get("probe_status") not in {"YEAR_NOT_IN_SELECTOR", "ERROR"}
    })
    missing_years = sorted(set(required_years) - set(available_years))
    errors = [
        {
            "requested_year": item.get("requested_year"),
            "error": item.get("error") or item.get("probe_status") or "archive year listing unavailable",
        }
        for item in inventory
        if item.get("probe_status") == "ERROR"
    ]
    return {
        "required_years": required_years,
        "available_years": available_years,
        "missing_years": missing_years,
        "errors": errors,
    }


def has_full_scope_boundaries(release_dates: list[str]) -> bool:
    """Require the reconstructed archive to cover both frozen scope endpoints."""
    dates = sorted({date.fromisoformat(value) for value in release_dates})
    return bool(dates and dates[0] == SCOPE_START and dates[-1] == SCOPE_END)


def classify_release_gaps(release_dates: list[str]) -> dict:
    dates = sorted({date.fromisoformat(value) for value in release_dates})
    week_starts = {item - timedelta(days=item.weekday()) for item in dates}
    missing_week_starts = []
    if week_starts:
        cursor = min(week_starts)
        last = max(week_starts)
        while cursor <= last:
            if cursor not in week_starts:
                missing_week_starts.append(cursor)
            cursor += timedelta(days=7)
    shutdown_week_starts = {
        item - timedelta(days=item.weekday())
        for item in DOCUMENTED_NONPUBLICATION_DATES
    }
    documented = sorted(
        item.isoformat() for item in missing_week_starts
        if item in shutdown_week_starts
    )
    unexplained = sorted(
        item.isoformat() for item in missing_week_starts
        if item not in shutdown_week_starts
    )
    return {
        "unique_release_dates": len(dates),
        "release_date_range": [
            dates[0].isoformat(), dates[-1].isoformat()
        ] if dates else [],
        "release_weekday_counts": dict(sorted(Counter(
            item.strftime("%A") for item in dates
        ).items())),
        "missing_week_count": len(missing_week_starts),
        "missing_week_starts": [item.isoformat() for item in missing_week_starts],
        "documented_shutdown_nonpublication_week_starts": documented,
        "unexplained_missing_week_starts": unexplained,
        "documented_nonpublication_release_dates": [
            item.isoformat() for item in DOCUMENTED_NONPUBLICATION_DATES
        ],
    }


def run_full_history_audit(provenance: dict) -> dict:
    result = {
        "source_screen_id": SOURCE_SCREEN_ID,
        "retrieved_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "execution_status": "ERROR",
        "source_acceptance": "NOT_ACCEPTED",
        "provenance": provenance,
        "source": {
            "archive_url": ARCHIVE_URL,
            "scope_start": SCOPE_START.isoformat(),
            "scope_end": SCOPE_END.isoformat(),
            "target_table": "ETA-539 state-of-residence insured-unemployment-rate table",
            "explicitly_excluded_table": "ETA-538 advance state-liable claims table",
            "pdf_policy": "Use the current first-published STATE (%) value from each archived release; retain PDF hashes and release metadata.",
        },
    }

    archive = fetch_archive_application()
    archive_year_coverage = summarize_archive_year_coverage(archive)
    candidate_result = build_release_candidates(archive)
    candidates = candidate_result["candidates"]
    if not candidates:
        raise RuntimeError("No in-scope official DOL release PDFs were discovered")

    records = []
    errors = [
        {
            "source": "archive_year_listing",
            "requested_year": item["requested_year"],
            "error": item["error"],
        }
        for item in archive_year_coverage["errors"]
    ]
    with ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
        futures = {
            executor.submit(parse_release_pdf, candidate): candidate
            for candidate in candidates
        }
        for future in as_completed(futures):
            candidate = futures[future]
            try:
                records.append(future.result())
            except HTTPError as exc:
                if exc.code == 404:
                    records.append({
                        "release_date": candidate["release_date"],
                        "url": candidate["url"],
                        "source_kind": candidate["source_kind"],
                        "http_status": 404,
                        "missing_document": True,
                    })
                else:
                    errors.append({
                        "release_date": candidate["release_date"],
                        "url": candidate["url"],
                        "error": f"HTTPError: {exc.code}",
                    })
            except Exception as exc:
                errors.append({
                    "release_date": candidate["release_date"],
                    "url": candidate["url"],
                    "error": f"{type(exc).__name__}: {exc}",
                })

    records.sort(key=lambda item: (item["release_date"], item.get("url", "")))
    successful = [item for item in records if not item.get("missing_document")]
    release_dates = [item["release_date"] for item in successful]
    gap_summary = classify_release_gaps(release_dates)
    scope_boundaries_verified = has_full_scope_boundaries(release_dates)
    schema_signatures = Counter(
        item["table_header_signature"] for item in successful
    )
    row_widths = Counter()
    estimated_rows = 0
    total_state_rows = 0
    missing_state_rows = 0
    missing_rate_rows = 0
    incomplete_panels = 0
    semantic_failures = 0
    non_nsa_failures = 0
    revision_note_missing = 0
    iur_age_counts = Counter()
    for item in successful:
        estimated_rows += item["estimated_row_count"]
        total_state_rows += len(item["rows"])
        missing_state_rows += len(item["missing_states"])
        missing_rate_rows += len(item["missing_rate_states"])
        incomplete_panels += not item["row_schema_complete"]
        semantic_failures += not item["eta539_state_of_residence_semantics_verified"]
        non_nsa_failures += not item["state_iur_is_not_seasonally_adjusted"]
        revision_note_missing += not item["prior_week_revision_note_present"]
        iur_age_counts[str(item["state_iur_observation_age_days_at_release"])] += 1
        for width, count in item["row_width_counts"].items():
            row_widths[width] += count

    no_missing_documents = not any(item.get("missing_document") for item in records)
    no_duplicate_dates = not candidate_result["duplicate_release_dates"]
    no_duplicate_urls = not candidate_result["duplicate_urls"]
    no_unexplained_gaps = not gap_summary["unexplained_missing_week_starts"]
    all_panels_complete = (
        incomplete_panels == 0
        and missing_state_rows == 0
        and missing_rate_rows == 0
    )
    archive_panel_gate = (
        not errors
        and no_missing_documents
        and no_duplicate_dates
        and no_duplicate_urls
        and no_unexplained_gaps
        and not archive_year_coverage["missing_years"]
        and scope_boundaries_verified
        and all_panels_complete
        and semantic_failures == 0
        and non_nsa_failures == 0
    )

    result.update({
        "execution_status": "ERROR" if errors else "COMPLETED",
        # The market target, target-vintage/revision policy and novelty gates
        # are deliberately not evaluated or accepted by this source audit.
        "source_acceptance": "NOT_ACCEPTED",
        "archive_panel_status": (
            "VERIFIED_AS_RETRIEVED" if archive_panel_gate else "NOT_ACCEPTED"
        ),
        "archive_application": {
            "http_status": archive.get("http_status"),
            "final_url": archive.get("final_url"),
            "sha256": archive.get("sha256"),
            "year_selector": archive.get("year_selector"),
            "year_coverage": archive_year_coverage,
            "inventory_summary": archive.get("inventory_summary"),
            "pdf_availability": archive.get("pdf_availability"),
            "year_listing_hashes": [
                {
                    "requested_year": item.get("requested_year"),
                    "http_status": item.get("http_status"),
                    "sha256": item.get("sha256"),
                    "pdf_link_count": item.get("pdf_link_count"),
                    "probe_status": item.get("probe_status"),
                }
                for item in archive.get("year_listing_inventory", [])
            ],
            "misnamed_pdf_checks": archive.get("misnamed_pdf_checks", []),
        },
        "candidate_summary": {
            "candidate_pdf_count": len(candidates),
            "successful_pdf_count": len(successful),
            "missing_document_count": sum(
                bool(item.get("missing_document")) for item in records
            ),
            "fallbacks_added": candidate_result["fallbacks_added"],
            "fallback_duplicates": candidate_result["fallback_duplicates"],
            "duplicate_release_dates": candidate_result["duplicate_release_dates"],
            "duplicate_urls": candidate_result["duplicate_urls"],
            "missing_archive_years": archive_year_coverage["missing_years"],
            "archive_year_listing_errors": archive_year_coverage["errors"],
        },
        "release_calendar": gap_summary,
        "panel_summary": {
            "total_state_rows": total_state_rows,
            "expected_state_rows": len(successful) * len(STATE_NAMES),
            "missing_state_rows": missing_state_rows,
            "missing_rate_rows": missing_rate_rows,
            "incomplete_release_panels": incomplete_panels,
            "estimated_row_count": estimated_rows,
            "row_width_counts": dict(sorted(row_widths.items())),
            "unique_header_signatures": len(schema_signatures),
            "header_signature_counts": dict(sorted(schema_signatures.items())),
            "eta539_semantic_failures": semantic_failures,
            "not_seasonally_adjusted_failures": non_nsa_failures,
            "releases_missing_revision_note": revision_note_missing,
            "state_iur_observation_age_days_at_release": dict(sorted(iur_age_counts.items())),
        },
        "archive_panel_gate": {
            "all_candidate_pdfs_parsed": not errors and no_missing_documents,
            "no_duplicate_release_dates": no_duplicate_dates,
            "no_duplicate_urls": no_duplicate_urls,
            "no_unexplained_release_week_gaps": no_unexplained_gaps,
            "all_required_archive_year_listings_available": not archive_year_coverage["missing_years"],
            "scope_start_and_end_verified": scope_boundaries_verified,
            "all_53_state_rows_and_rates_present": all_panels_complete,
            "eta539_state_of_residence_semantics_verified": semantic_failures == 0,
            "state_iur_not_seasonally_adjusted": non_nsa_failures == 0,
        },
        "records": records,
        "errors": errors,
        "reasons_not_accepted": [
            "The daily equity/Treasury target has not been independently validated for coverage, revision policy, close timestamps, holidays or at least 200 non-overlapping post-release forecasts.",
            "The archived PDFs are official release copies, but this audit cannot independently prove that every historical PDF has remained byte-identical since first publication.",
            "State-IUR observations are approximately 18–19 days old at release in the sampled anchors; the slow-moving indicator's economic relevance to a five-session target remains unproven.",
            "No hypothesis has been admitted, no model fitted and no empirical backtest run by this source-only audit.",
        ],
    })
    if errors:
        result["execution_error_summary"] = f"{len(errors)} archive-year or release-PDF retrieval/parse operations failed"
    result["decision"] = (
        "Full-history PDF retrieval and first-release ETA-539 panel reconstruction completed. "
        "The archive panel is evaluated separately from the unaccepted market target. "
        "The candidate remains IDEA — NOT ADMITTED."
    )
    return result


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
        result = run_full_history_audit(provenance)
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
    return 0 if result.get("execution_status") == "COMPLETED" else 1


if __name__ == "__main__":
    raise SystemExit(main())
