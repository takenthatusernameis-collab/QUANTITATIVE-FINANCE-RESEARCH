from __future__ import annotations

import csv
import gzip
import hashlib
import io
import json
import pathlib
import sys
import tempfile
import unittest
import zipfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from build_mexc_cross_margin_universe import build_universe, is_trend_quality_eligible  # noqa: E402


def gz_csv(fields: list[str], rows: list[dict[str, object]]) -> bytes:
    text = io.StringIO(newline="")
    writer = csv.DictWriter(text, fieldnames=fields, lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return gzip.compress(text.getvalue().encode(), mtime=0)


class CrossMarginUniverseTests(unittest.TestCase):
    def test_trend_quality_rule_keeps_non_usdt_and_all_categories(self) -> None:
        base = {
            "symbol": "GOLD_USDC",
            "futureType": 1,
            "positionOpenType": 3,
            "state": 0,
            "apiAllowed": True,
            "quoteCoin": "USDC",
            "settleCoin": "USDC",
            "conceptPlate": ["mc-trade-zone-metals"],
        }
        self.assertTrue(is_trend_quality_eligible(base))
        self.assertFalse(is_trend_quality_eligible({**base, "positionOpenType": 1}))
        self.assertFalse(is_trend_quality_eligible({**base, "state": 4}))
        self.assertFalse(is_trend_quality_eligible({**base, "apiAllowed": False}))
        self.assertFalse(is_trend_quality_eligible({**base, "futureType": 2}))

    def test_builder_preserves_eligible_ragged_panel_and_excluded_catalogue_row(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = pathlib.Path(temporary)
            archive = root / "source.zip"
            output = root / "out"
            instruments = [
                {
                    "id": 1, "symbol": "AAA_USDT", "futureType": 1,
                    "positionOpenType": 3, "state": 0, "apiAllowed": True,
                    "baseCoin": "AAA", "quoteCoin": "USDT", "settleCoin": "USDT",
                    "conceptPlate": ["mc-trade-zone-mainly"], "displayNameEn": "AAA PERPETUAL",
                },
                {
                    "id": 2, "symbol": "GOLD_USDC", "futureType": 1,
                    "positionOpenType": 2, "state": 0, "apiAllowed": True,
                    "baseCoin": "GOLD", "quoteCoin": "USDC", "settleCoin": "USDC",
                    "conceptPlate": ["mc-trade-zone-metals"], "displayNameEn": "GOLD PERPETUAL",
                },
                {
                    "id": 3, "symbol": "ISO_USDT", "futureType": 1,
                    "positionOpenType": 1, "state": 0, "apiAllowed": True,
                    "baseCoin": "ISO", "quoteCoin": "USDT", "settleCoin": "USDT",
                    "conceptPlate": [], "displayNameEn": "ISO PERPETUAL",
                },
            ]
            candle_rows = {
                "AAA_USDT": [
                    {"time": 1_700_006_400, "open": 10, "high": 12, "low": 9, "close": 11, "vol": 5, "amount": 55},
                    {"time": 1_700_092_800, "open": 11, "high": 13, "low": 10, "close": 12, "vol": 6, "amount": 72},
                ],
                "GOLD_USDC": [],
                "ISO_USDT": [
                    {"time": 1_700_006_400, "open": 10, "high": 12, "low": 9, "close": 11, "vol": 5, "amount": 55},
                ],
            }
            funding_rows = {
                "AAA_USDT": [{"symbol": "AAA_USDT", "settle_time_ms": 1_700_006_400_000, "settle_time_utc": "2023-11-15T00:00:00Z", "funding_rate": "-0.0001"}],
                "GOLD_USDC": [{"symbol": "GOLD_USDC", "settle_time_ms": 1_700_006_400_000, "settle_time_utc": "2023-11-15T00:00:00Z", "funding_rate": "0.0002"}],
                "ISO_USDT": [{"symbol": "ISO_USDT", "settle_time_ms": 1_700_006_400_000, "settle_time_utc": "2023-11-15T00:00:00Z", "funding_rate": "0.0002"}],
            }
            coverage = []
            files: dict[str, bytes] = {}
            for instrument in instruments:
                symbol = instrument["symbol"]
                cpath = f"candles/{symbol}.csv.gz"
                fpath = f"funding/{symbol}.csv.gz"
                cbytes = gz_csv(["time", "open", "high", "low", "close", "vol", "amount"], candle_rows[symbol])
                fbytes = gz_csv(["symbol", "settle_time_ms", "settle_time_utc", "funding_rate"], funding_rows[symbol])
                files[cpath] = cbytes
                files[fpath] = fbytes
                coverage.append({
                    "symbol": symbol,
                    "candle_source_status": "COMPLETED",
                    "candle_file": cpath,
                    "candle_file_sha256": hashlib.sha256(cbytes).hexdigest(),
                    "candle_rows": len(candle_rows[symbol]),
                    "candle_first_utc": "2023-11-15T00:00:00Z" if candle_rows[symbol] else "",
                    "candle_last_utc": "2023-11-16T00:00:00Z" if len(candle_rows[symbol]) == 2 else ("2023-11-15T00:00:00Z" if candle_rows[symbol] else ""),
                    "candle_missing_leading_days_before_first_bar": 0,
                    "candle_missing_internal_days": 0,
                    "candle_quarantined_rows": 0,
                    "candle_validation_status": "PASS",
                    "funding_source_status": "COMPLETED",
                    "funding_file": fpath,
                    "funding_file_sha256": hashlib.sha256(fbytes).hexdigest(),
                    "funding_rows": len(funding_rows[symbol]),
                    "funding_total_count_reported": len(funding_rows[symbol]),
                    "funding_total_pages_reported": 1,
                    "funding_count_reconciliation": "PASS",
                    "funding_availability_time": "NOT_PROVIDED_BY_ENDPOINT",
                })
            manifest = {
                "run_id": "fixture-run",
                "execution_status": "COMPLETED",
                "source_acceptance": "NOT_ESTABLISHED",
                "historical_universe_acceptance": "NOT_ESTABLISHED",
                "base_url": "https://api.mexc.com",
                "catalogue_snapshot_id": "fixture-snapshot",
                "retrieved_at_utc": "2026-12-08T20:23:38Z",
                "source_commit_sha": "fixture-commit",
                "script_sha256": "fixture-script-hash",
                "requested_start_utc": "2023-11-15T00:00:00Z",
                "requested_end_exclusive_utc": "2023-11-17T00:00:00Z",
                "coverage_file": {"sha256": "PLACEHOLDER", "bytes": 0},
                "catalogue_summary": {
                    "catalogue_records": 3,
                    "perpetual_records": 3,
                    "future_type_unknown_records": 0,
                    "catalogue_pagination": "NOT_DOCUMENTED; SINGLE_LIST_RESPONSE",
                    "independent_catalogue_exhaustiveness": "NOT_ESTABLISHED_BY_ENDPOINT_RESPONSE_ALONE",
                },
            }
            coverage_csv = io.StringIO(newline="")
            writer = csv.DictWriter(coverage_csv, fieldnames=list(coverage[0]), lineterminator="\n")
            writer.writeheader()
            writer.writerows(coverage)
            coverage_bytes = coverage_csv.getvalue().encode()
            manifest["coverage_file"] = {
                "sha256": hashlib.sha256(coverage_bytes).hexdigest(),
                "bytes": len(coverage_bytes),
            }
            with zipfile.ZipFile(archive, "w", compression=zipfile.ZIP_DEFLATED) as zf:
                zf.writestr("manifest.json", json.dumps(manifest))
                zf.writestr("raw/contract_detail.json", json.dumps({"success": True, "code": 0, "data": instruments}))
                zf.writestr("coverage.csv", coverage_bytes)
                for name, value in files.items():
                    zf.writestr(name, value)

            archive_sha = hashlib.sha256(archive.read_bytes()).hexdigest()
            result = build_universe(
                archive,
                output,
                expected_run_id="fixture-run",
                expected_artifact_sha256=archive_sha,
                expected_artifact_id=0,
            )
            self.assertEqual(result["counts"]["catalogue_perpetuals"], 3)
            self.assertEqual(result["counts"]["active_cross_margin_perpetuals"], 2)
            self.assertEqual(result["counts"]["eligible_with_zero_candle_rows"], 1)
            self.assertEqual(result["counts"]["candle_rows"], 2)
            self.assertEqual(result["counts"]["funding_rows"], 2)
            with (output / "universe.csv").open(encoding="utf-8", newline="") as stream:
                universe = list(csv.DictReader(stream))
            self.assertEqual([x["symbol"] for x in universe], ["AAA_USDT", "GOLD_USDC"])
            self.assertEqual(universe[1]["candle_rows"], "0")
            self.assertEqual(universe[1]["usdt_account_eligible"], "False")
            with (output / "catalogue_eligibility.csv").open(encoding="utf-8", newline="") as stream:
                ledger = list(csv.DictReader(stream))
            iso = next(x for x in ledger if x["symbol"] == "ISO_USDT")
            self.assertEqual(iso["eligible_by_trend_quality_rule"], "False")
            self.assertIn("NO_CROSS_MARGIN_CAPABILITY", iso["exclusion_reasons"])
            with gzip.open(output / "funding_panel.csv.gz", "rt", newline="", encoding="utf-8") as stream:
                panel = list(csv.DictReader(stream))
            self.assertEqual(len(panel), 2)
            self.assertEqual(panel[0]["funding_rate"], "-0.0001")

    def test_rejects_wrong_artifact_hash(self) -> None:
        with tempfile.TemporaryDirectory() as temporary:
            root = pathlib.Path(temporary)
            archive = root / "empty.zip"
            with zipfile.ZipFile(archive, "w"):
                pass
            with self.assertRaisesRegex(RuntimeError, "SHA-256 mismatch"):
                build_universe(archive, root / "out", expected_run_id="x", expected_artifact_sha256="0" * 64)


if __name__ == "__main__":
    unittest.main()
