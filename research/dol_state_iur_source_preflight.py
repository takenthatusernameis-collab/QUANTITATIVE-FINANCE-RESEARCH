#!/usr/bin/env python3
"""Read-only, bounded DOL first-release state-IUR source preflight."""
from __future__ import annotations

import argparse
import hashlib
import io
import json
import re
from datetime import date, datetime, timezone
from pathlib import Path
from urllib.request import Request, urlopen
from html.parser import HTMLParser
from urllib.parse import urlencode, urljoin, urlsplit

SOURCE_SCREEN_ID = "QFR-2026-12-01-DOL-STATE-IUR-SOURCE-PREFLIGHT"
TIMEOUT_SECONDS = 30
MAX_BYTES = 20_000_000
USER_AGENT = "QFR-read-only-source-preflight/1.0"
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

    year_listing_samples = []
    for year in (2015, 2020, 2025, 2026):
        try:
            year_listing_samples.append(fetch_archive_year_listing(year))
        except Exception as exc:
            year_listing_samples.append({
                "requested_year": year,
                "probe_status": "ERROR",
                "error": f"{type(exc).__name__}: {exc}",
            })

    expected_sample_urls = {item["url"] for item in SAMPLES}
    observed_urls = {
        link["url"]
        for listing in year_listing_samples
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
        "year_listing_samples": year_listing_samples,
        "expected_sample_pdfs_found_in_archive_listings": sorted(expected_sample_urls & observed_urls),
        "expected_sample_pdfs_missing_from_archive_listings": sorted(expected_sample_urls - observed_urls),
    }


def fetch_pdf(url: str) -> dict:
    request = Request(
        url,
        headers={
            "User-Agent": USER_AGENT,
            "Accept": "application/pdf",
        },
    )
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
        "The DOL archive application page, its year-selector script and four historical year listings were screened. "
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
