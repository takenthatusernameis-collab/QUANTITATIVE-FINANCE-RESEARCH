import io
import re
import unittest
from datetime import datetime
from pathlib import Path
from unittest.mock import patch

try:
    from openpyxl import Workbook
except ImportError:
    Workbook = None

from research import tri_party_repo_source_preflight as preflight


def workbook_bytes():
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "Margins"
    sheet.append(["Tri-Party Repo Statistics"])
    sheet.append(["As of Date", "Asset Group", "10th Percentile Margin", "Median Margin", "90th Percentile Margin"])
    sheet.append([datetime(2010, 5, 7), "U.S. Treasuries", 0.01, 0.02, 0.03])
    sheet.append([datetime(2010, 6, 7), "Corporate Securities", 0.02, 0.03, 0.04])
    sheet.append([datetime(2010, 6, 7), "Agency MBS", 0.015, 0.025, 0.035])
    stream = io.BytesIO()
    workbook.save(stream)
    return stream.getvalue()


class TriPartyRepoPreflightTests(unittest.TestCase):
    def test_parse_date_accepts_excel_datetime_and_common_text(self):
        self.assertEqual(preflight.parse_date(datetime(2020, 1, 2)), datetime(2020, 1, 2).date())
        self.assertEqual(preflight.parse_date("2020-01-02").isoformat(), "2020-01-02")
        self.assertEqual(preflight.parse_date("01/02/2020").isoformat(), "2020-01-02")
        self.assertIsNone(preflight.parse_date("not a date"))

    @unittest.skipIf(Workbook is None, "openpyxl is installed by the task-specific source-preflight workflow")
    def test_inspect_workbook_finds_header_and_date_coverage(self):
        result = preflight.inspect_workbook(workbook_bytes())
        self.assertEqual(result["sheet_count"], 1)
        sheet = result["sheets"][0]
        self.assertEqual(sheet["candidate_header_row"], 2)
        self.assertGreater(sheet["nonempty_cell_count"], 0)
        self.assertEqual(sheet["date_columns_zero_based"], [0])
        self.assertEqual(sheet["unique_date_count"], 2)
        self.assertEqual(sheet["duplicate_date_count"], 1)
        self.assertEqual(sheet["first_date"], "2010-05-07")
        self.assertEqual(sheet["latest_date"], "2010-06-07")
        self.assertIn("Median Margin", sheet["candidate_headers"])

    def test_non_xlsx_body_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "not an XLSX"):
            preflight.inspect_workbook(b"not an Excel file")


    @unittest.skipIf(Workbook is None, "openpyxl is installed by the task-specific source-preflight workflow")
    def test_blank_workbook_is_rejected(self):
        workbook = Workbook()
        stream = io.BytesIO()
        workbook.save(stream)
        with self.assertRaisesRegex(ValueError, "no non-empty worksheets"):
            preflight.inspect_workbook(stream.getvalue())

    @unittest.skipIf(Workbook is None, "openpyxl is installed by the task-specific source-preflight workflow")
    def test_preflight_never_accepts_source_without_semantic_review(self):
        raw = workbook_bytes()
        metadata = {
            "http_status": 200,
            "content_type": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            "bytes": len(raw),
            "sha256": "0" * 64,
            "etag": None,
            "last_modified": None,
            "final_url": "https://example.invalid/workbook.xlsx",
        }
        with patch.object(preflight, "download_workbook", return_value=(raw, metadata)):
            manifest = preflight.run_preflight("a" * 40, "12345", "67890", "15", "takenthatusernameis-collab")
        self.assertEqual(manifest["execution_status"], "COMPLETED")
        self.assertEqual(manifest["technical_preflight_status"], "PASSED")
        self.assertEqual(manifest["source_acceptance"], "NOT_ACCEPTED")
        self.assertEqual(manifest["source_comment_id"], "67890")
        self.assertEqual(manifest["source_control_pr"], "15")
        self.assertEqual(manifest["source_actor"], "takenthatusernameis-collab")
        self.assertEqual(set(manifest["files"]), {"pre_nov_2025", "post_nov_2025"})

    def test_invalid_source_sha_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "40-character"):
            preflight.run_preflight("not-a-sha", "12345")

    def test_workflow_is_manual_read_only_and_pinned(self):
        root = Path(__file__).resolve().parents[1]
        workflow = (root / ".github" / "workflows" / "tri-party-repo-source-preflight.yml").read_text(encoding="utf-8")
        self.assertIn("workflow_dispatch:", workflow)
        self.assertNotIn("\n  push:", workflow)
        self.assertIn("permissions: {}", workflow)
        self.assertIn("contents: read", workflow)
        self.assertNotIn("contents: write", workflow)
        self.assertIn("ref: ${{ inputs.source_sha }}", workflow)
        self.assertIn("cancel-in-progress: false", workflow)
        self.assertIn("source_comment_id", workflow)
        self.assertIn("source_control_pr", workflow)
        self.assertIn("source_actor", workflow)
        self.assertIn("source_sha", workflow)
        self.assertIn("--source-comment-id", workflow)
        self.assertIn("--source-control-pr", workflow)
        self.assertIn("--source-actor", workflow)

    def test_control_bridge_has_exact_fixed_target(self):
        root = Path(__file__).resolve().parents[1]
        bridge = (root / ".github" / "workflows" / "chatgpt-control-pr-dispatch.yml").read_text(encoding="utf-8")
        command = "/qfr-preflight-tri-party-repo-source"
        target = "tri-party-repo-source-preflight.yml"
        self.assertIn(f"github.event.comment.body == '{command}'", bridge)
        self.assertRegex(bridge, re.escape(command) + r"\s*\)")
        self.assertIn(f'workflow_id="{target}"', bridge)
        self.assertIn(f'[ "$workflow_id" = "{target}" ]', bridge)
        self.assertIn("source_sha:$source_sha", bridge)


if __name__ == "__main__":
    unittest.main()
