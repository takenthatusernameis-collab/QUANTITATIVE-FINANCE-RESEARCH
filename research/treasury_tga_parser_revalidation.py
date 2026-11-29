#!/usr/bin/env python3
"""Offline, artifact-pinned revalidation of repaired Treasury PDF parser cases."""
from __future__ import annotations

import argparse
from collections import defaultdict
from datetime import datetime, timezone
import hashlib
import io
import json
from pathlib import Path
import re
import zipfile

import treasury_tga_pdf_vintage_pilot as pilot
import treasury_tga_source_preflight as base

PARSER_DATES = (
    "2008-03-12",
    "2023-10-02",
    "2024-09-30",
    "2025-09-30",
    "2026-09-30",
)
DISCREPANCY_DATES = ("2015-02-17", "2016-02-08")
TARGET_DATES = tuple(sorted((*PARSER_DATES, *DISCREPANCY_DATES)))

EXPECTED_ARTIFACT_RUN_ID = 46230863808
EXPECTED_ARTIFACT_ID = 15300296520
EXPECTED_ARTIFACT_SHA256 = "e506f9e8716a3ba89ef517dbe7ef32e39453396c0b1e050d0ff321febbcd78ea"
EXPECTED_MANIFEST_SHA256 = "00d52c3a56fcad18f866fb8eabaa2c8cb6e0adb1765aee964e390b8692276c48"
EXPECTED_SOURCE_COMMIT_SHA = "a1c725b91ccf2b1fd94836f2f988c8339ddb8d46"
EXPECTED_STATEMENT_COUNT = 5312
MAX_ARTIFACT_BYTES = 1_000_000_000


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def parse_pdf_table_ii_totals(*texts: str) -> dict:
    """Extract today's published excluding-transfers totals from Table II."""
    normalized = re.sub(r"\s+", " ", "\n".join(texts))
    result = {}
    for kind, label in (
        ("deposits", "Total Deposits (excluding transfers)"),
        ("withdrawals", "Total Withdrawals (excluding transfers)"),
    ):
        match = re.search(
            re.escape(label) + r"\s*\$?\s*([0-9][0-9,]*)",
            normalized,
            flags=re.IGNORECASE,
        )
        result[kind] = base.parse_money(match.group(1)) if match else None
    return result


def pdf_discloses_detail_nonadditivity(*texts: str) -> bool:
    """Detect the Treasury PDF's explicit warning that rounded detail may not add to totals."""
    normalized = re.sub(r"\s+", " ", "\n".join(texts))
    return bool(re.search(
        r"detail,?\s*rounded in millions,?\s*may not add to totals",
        normalized,
        flags=re.IGNORECASE,
    ))


def summarize_api_category_rows(rows: list[dict]) -> dict:
    """Summarize current API detail rows using the legacy pilot's inclusion rules."""
    totals = {"deposits": 0.0, "withdrawals": 0.0}
    counts = {"deposits": 0, "withdrawals": 0}
    categories: dict[tuple[str, str], dict] = {}
    invalid_rows = 0

    for row in rows:
        account = str(row.get("account_type", "")).strip()
        account_lower = account.lower()
        if not account_lower or "total" in account_lower or "subtotal" in account_lower:
            continue
        kind_raw = str(row.get("transaction_type", "")).lower()
        kind = "deposits" if "deposit" in kind_raw else "withdrawals" if "withdraw" in kind_raw else None
        if not kind:
            continue
        category = str(row.get("transaction_catg", row.get("transaction_category", ""))).strip()
        category_lower = category.lower()
        if "total" in category_lower or "subtotal" in category_lower:
            continue
        amount = base.parse_money(row.get("transaction_today_amt"))
        if amount is None:
            invalid_rows += 1
            continue
        totals[kind] += amount
        counts[kind] += 1
        key = (kind, category)
        item = categories.setdefault(key, {"transaction_type": kind, "category": category, "amount_usd_millions": 0.0, "row_count": 0})
        item["amount_usd_millions"] += amount
        item["row_count"] += 1

    return {
        "source_row_count": len(rows),
        "valid_detail_row_count": sum(counts.values()),
        "invalid_detail_row_count": invalid_rows,
        "totals_usd_millions": totals,
        "detail_row_counts": counts,
        "categories": sorted(categories.values(), key=lambda item: (item["transaction_type"], item["category"])),
        "rows": [
            {
                "src_line_nbr": row.get("src_line_nbr"),
                "account_type": row.get("account_type"),
                "transaction_type": row.get("transaction_type"),
                "transaction_catg": row.get("transaction_catg", row.get("transaction_category")),
                "transaction_today_amt": row.get("transaction_today_amt"),
            }
            for row in sorted(rows, key=lambda item: (str(item.get("transaction_type", "")), int(item.get("src_line_nbr") or 0)))
        ],
    }


def _page_number(name: str) -> int:
    match = re.search(r"_page_(\d+)\.json$", name)
    return int(match.group(1)) if match else 0


def read_target_api_rows(archive: zipfile.ZipFile, prefix: str) -> dict[str, list[dict]]:
    rows = {day: [] for day in TARGET_DATES}
    names = sorted(
        (
            name for name in archive.namelist()
            if name.startswith(prefix) and name.endswith(".json")
        ),
        key=_page_number,
    )
    if not names:
        raise ValueError(f"No API pages found for {prefix}")
    for name in names:
        payload = json.loads(archive.read(name))
        if not isinstance(payload.get("data"), list):
            raise ValueError(f"Invalid API page schema: {name}")
        for row in payload["data"]:
            day = str(row.get("record_date", ""))[:10]
            if day in rows:
                rows[day].append(row)
    missing = [day for day, items in rows.items() if not items]
    if missing:
        raise ValueError(f"API pages do not contain target dates for {prefix}: {missing}")
    return rows


def _parse_pdf_body(day: str, body: bytes) -> tuple[dict, str, str, str]:
    from pypdf import PdfReader

    reader = PdfReader(io.BytesIO(body))
    layout_text = "\n".join(page.extract_text(extraction_mode="layout") or "" for page in reader.pages)
    plain_text = "\n".join(page.extract_text() or "" for page in reader.pages)
    parsed, mode = pilot.parse_pdf_text_best_effort(layout_text, plain_text)
    footnote = pilot.has_publication_footnote(layout_text, plain_text)
    parsed["following_business_day_4pm_footnote_present"] = footnote
    return parsed, mode, layout_text, plain_text


def run_revalidation(artifact_zip: Path, source_commit_sha: str, workflow_run_id: int) -> dict:
    if artifact_zip.stat().st_size <= 0 or artifact_zip.stat().st_size > MAX_ARTIFACT_BYTES:
        raise ValueError("Pinned artifact ZIP is empty or exceeds the 1 GB bound")
    artifact_sha256 = sha256_file(artifact_zip)
    if artifact_sha256 != EXPECTED_ARTIFACT_SHA256:
        raise ValueError(f"Artifact SHA-256 mismatch: {artifact_sha256}")

    with zipfile.ZipFile(artifact_zip) as archive:
        manifest_bytes = archive.read("manifest.json")
        manifest_sha256 = hashlib.sha256(manifest_bytes).hexdigest()
        if manifest_sha256 != EXPECTED_MANIFEST_SHA256:
            raise ValueError(f"Full-history manifest SHA-256 mismatch: {manifest_sha256}")
        manifest = json.loads(manifest_bytes)
        if manifest.get("workflow_run_id") != EXPECTED_ARTIFACT_RUN_ID:
            raise ValueError("Pinned manifest workflow run ID does not match")
        if manifest.get("source_commit_sha") != EXPECTED_SOURCE_COMMIT_SHA:
            raise ValueError("Pinned manifest source commit does not match")
        if len(manifest.get("records", [])) != EXPECTED_STATEMENT_COUNT:
            raise ValueError("Pinned manifest statement count does not match")
        if manifest.get("execution_status") != "COMPLETED":
            raise ValueError("Pinned full-history source run did not complete")
        if manifest.get("source_acceptance") != "NOT_ACCEPTED":
            raise ValueError("Unexpected source-acceptance state in pinned historical manifest")

        manifest_records = {
            item["requested_statement_date"]: item
            for item in manifest.get("records", [])
        }
        missing_records = sorted(set(TARGET_DATES) - set(manifest_records))
        if missing_records:
            raise ValueError(f"Pinned manifest is missing target records: {missing_records}")

        ocb_by_date = read_target_api_rows(archive, "sources/api/ocb_page_")
        dw_by_date = read_target_api_rows(archive, "sources/api/dw_page_")
        ocb_rows = [row for day in TARGET_DATES for row in ocb_by_date[day]]
        dw_rows = [row for day in TARGET_DATES for row in dw_by_date[day]]

        balance_info = base.inspect_balance_rows(ocb_rows)
        balance_summaries = {
            row["record_date"]: row for row in balance_info["summaries"]
        }
        if set(balance_summaries) != set(TARGET_DATES):
            raise ValueError("Target API balance summaries are incomplete")
        reconciliation_rows = pilot.reconcile_sampled_table_i_ii(
            [balance_summaries[day] for day in TARGET_DATES],
            ocb_rows,
            dw_rows,
        )
        reconciliations = {row["record_date"]: row for row in reconciliation_rows}
        legacy_balances = pilot.inspect_legacy_total_operating_balance(ocb_rows)

        parsed_records = {}
        parser_results = {}
        discrepancy_results = {}

        for day in TARGET_DATES:
            member = f"sources/pdfs/DailyTreasuryStatement_{day.replace('-', '')}.pdf"
            body = archive.read(member)
            archived_record = manifest_records[day]
            pdf_sha256 = hashlib.sha256(body).hexdigest()
            if pdf_sha256 != archived_record.get("sha256"):
                raise ValueError(f"PDF body hash differs from pinned manifest for {day}")

            parsed, mode, layout_text, plain_text = _parse_pdf_body(day, body)
            record = {
                "requested_statement_date": day,
                "statement_date": parsed.get("statement_date"),
                "table_i_values_usd_millions": parsed.get("table_i_values_usd_millions", {}),
                "table_i_balance_values_complete": parsed.get("table_i_balance_values_complete"),
                "table_i_flow_values_complete": parsed.get("table_i_flow_values_complete"),
                "table_ii_present": parsed.get("table_ii_present"),
                "following_business_day_4pm_footnote_present": parsed.get("following_business_day_4pm_footnote_present"),
            }
            parsed_records[day] = record
            reconciliation = reconciliations[day]

            if day < base.CLOSE_SCHEMA_CUTOFF.isoformat():
                api_balance = legacy_balances.get(day)
                if not api_balance:
                    raise ValueError(f"Legacy aggregate API balance is missing for {day}")
                values = record["table_i_values_usd_millions"]
                balance_differences = {
                    "opening_usd_millions": values.get("opening_usd_millions") - api_balance["opening_usd_millions"],
                    "closing_usd_millions": values.get("closing_usd_millions") - api_balance["closing_usd_millions"],
                }
                balance_comparison = {
                    "comparable": True,
                    "basis": "PDF Total Operating Balance vs sum of legacy API operating-account balances",
                    "pdf_minus_api_usd_millions": balance_differences,
                    "all_values_within_1m": all(abs(value) <= 1.0 for value in balance_differences.values()),
                    "api_opening_usd_millions": api_balance["opening_usd_millions"],
                    "api_closing_usd_millions": api_balance["closing_usd_millions"],
                }
            else:
                balance_comparison = pilot.compare_pdf_to_api(
                    record, balance_summaries.get(day)
                )
                balance_comparison["basis"] = "PDF Table I vs current API Table I balance summary"

            checks = {
                "pdf_sha256_matches_pinned_manifest": pdf_sha256 == archived_record.get("sha256"),
                "statement_date_matches_filename": parsed.get("statement_date") == day,
                "table_i_balance_values_complete": bool(parsed.get("table_i_balance_values_complete")),
                "table_ii_present": bool(parsed.get("table_ii_present")),
                "following_business_day_4pm_footnote_present": bool(parsed.get("following_business_day_4pm_footnote_present")),
                "pdf_api_balance_values_within_1m": bool(balance_comparison.get("all_values_within_1m")),
                "api_table_i_table_ii_reconciliation_passes": bool(reconciliation.get("reconciles")),
            }
            result = {
                "pdf_sha256": pdf_sha256,
                "extraction_mode": mode,
                "parsed": record,
                "balance_comparison": balance_comparison,
                "api_table_i_table_ii_reconciliation": reconciliation,
                "checks": checks,
                "passed": all(checks.values()),
            }
            if day in PARSER_DATES:
                parser_results[day] = result

            if day in DISCREPANCY_DATES:
                pdf_totals = parse_pdf_table_ii_totals(layout_text, plain_text)
                api_detail = summarize_api_category_rows(dw_by_date[day])
                api_totals = api_detail["totals_usd_millions"]
                differences = {
                    kind: (
                        api_totals[kind] - pdf_totals[kind]
                        if pdf_totals.get(kind) is not None
                        else None
                    )
                    for kind in ("deposits", "withdrawals")
                }
                discrepancy_results[day] = {
                    "pdf_table_ii_today_totals_usd_millions": pdf_totals,
                    "api_detail_today_totals_usd_millions": api_totals,
                    "api_minus_pdf_usd_millions": differences,
                    "api_detail": api_detail,
                    "api_table_i_table_ii_reconciliation": reconciliation,
                    "pdf_discloses_detail_nonadditivity": pdf_discloses_detail_nonadditivity(layout_text, plain_text),
                    "interpretation": (
                        "Current API category-detail sums differ from the published PDF Table II aggregate totals. "
                        "The PDF itself warns that rounded detail may not add to totals; this is a plausible explanation, "
                        "not proof of the exact cause. No tolerance was widened and no source vintage is inferred."
                    ),
                }

        parser_pass = all(item["passed"] for item in parser_results.values())
        if set(parser_results) != set(PARSER_DATES):
            raise ValueError("Not all five parser-affected dates were revalidated")

        return {
            "task": "Offline revalidation of Treasury TGA parser fixes against pinned full-history source artifact",
            "source_commit_sha": source_commit_sha,
            "workflow_run_id": workflow_run_id,
            "retrieved_at_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "execution_status": "COMPLETED",
            "source_acceptance": "NOT_ACCEPTED",
            "source_acceptance_reason": (
                "This replay verifies selected parser and accounting checks against the pinned current archive snapshot only. "
                "It cannot establish first-release status, complete revision history or a defensible historical publication-time policy."
            ),
            "source_artifact": {
                "workflow_run_id": EXPECTED_ARTIFACT_RUN_ID,
                "artifact_id": EXPECTED_ARTIFACT_ID,
                "artifact_sha256": artifact_sha256,
                "manifest_sha256": manifest_sha256,
                "source_commit_sha": EXPECTED_SOURCE_COMMIT_SHA,
                "statement_count": EXPECTED_STATEMENT_COUNT,
            },
            "parser_runtime": {
                "pypdf_version": __import__("pypdf").__version__,
                "required_pypdf_version": "6.1.3",
            },
            "parser_revalidation": {
                "status": "PASSED" if parser_pass else "FAILED",
                "dates": parser_results,
            },
            "legacy_api_detail_vs_pdf_published_totals": discrepancy_results,
            "unchanged_source_acceptance_gates": [
                "No authoritative archive-wide first-release or revision-history contract has been established.",
                "Five historical PDFs lack the following-business-day 4 p.m. availability note: 2011-12-23, 2011-12-27, 2012-01-30, 2012-01-31 and 2012-04-27.",
                "The exact timezone for the Treasury-stated 4:00 p.m. following-business-day availability note is unspecified.",
                "The 2015-02-17 and 2016-02-08 current API detail totals differ from the published PDF Table II totals.",
            ],
            "next_action": (
                "Keep the TGA candidate unadmitted. Preserve the parser revalidation as a bounded technical result; "
                "continue source-vintage investigation only if an authoritative first-release/revision route is found."
            ),
        }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--artifact-zip", required=True, type=Path)
    parser.add_argument("--source-commit-sha", required=True)
    parser.add_argument("--workflow-run-id", required=True, type=int)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    result = run_revalidation(args.artifact_zip, args.source_commit_sha, args.workflow_run_id)
    if result["parser_runtime"]["pypdf_version"] != "6.1.3":
        raise RuntimeError(
            f"Expected pypdf 6.1.3, got {result['parser_runtime']['pypdf_version']}"
        )
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print("execution_status=" + result["execution_status"])
    print("source_acceptance=" + result["source_acceptance"])
    print("parser_revalidation=" + result["parser_revalidation"]["status"])
    for day, item in result["parser_revalidation"]["dates"].items():
        print(f"{day}: passed={item['passed']} extraction_mode={item['extraction_mode']}")
    for day, item in result["legacy_api_detail_vs_pdf_published_totals"].items():
        print(
            f"{day}: PDF={item['pdf_table_ii_today_totals_usd_millions']} "
            f"API={item['api_detail_today_totals_usd_millions']} "
            f"API-minus-PDF={item['api_minus_pdf_usd_millions']}"
        )
    return 0 if result["parser_revalidation"]["status"] == "PASSED" else 1


if __name__ == "__main__":
    raise SystemExit(main())
