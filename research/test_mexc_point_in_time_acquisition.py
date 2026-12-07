import csv
import datetime as dt
import gzip
import io
import json
import pathlib
import tempfile
import unittest

from mexc_point_in_time_acquisition import (
    AcquisitionError,
    KLINE_CHUNK_DAYS,
    MEXCClient,
    acquisition_for_symbol,
    day_floor,
    extract_catalogue,
    main,
    opening_time_info,
    parse_utc,
    symbol_filename,
    validate_funding_page,
    validate_kline_payload,
    write_snapshot_jsonl,
)


class MEXCPointInTimeAcquisitionTests(unittest.TestCase):
    def contract(self, symbol, future_type=1, state=0, **extra):
        return {
            "symbol": symbol,
            "baseCoin": symbol.split("_")[0],
            "quoteCoin": "USDT",
            "settleCoin": "USDT",
            "futureType": future_type,
            "state": state,
            **extra,
        }

    def test_extracts_all_perpetual_states_without_active_only_filter(self):
        rows = [
            self.contract("A_USDT", future_type=1, state=0),
            self.contract("B_USDT", future_type=1, state=2),
            self.contract("C_USDT", future_type=2, state=0),
        ]
        instruments, summary = extract_catalogue({"success": True, "code": 0, "data": rows})
        perpetuals = [row for row in instruments if row["future_type"] == 1]
        self.assertEqual([row["symbol"] for row in perpetuals], ["A_USDT", "B_USDT"])
        self.assertEqual(summary["perpetual_records"], 2)
        self.assertEqual(summary["state_counts"]["COMPLETED"], 1)

    def test_preserves_api_allowed_false_hidden_and_zero_volume_flags(self):
        rows = [
            self.contract("A_USDT", apiAllowed=False, isHidden=True, vol24=0),
        ]
        instruments, _ = extract_catalogue({"success": True, "code": 0, "data": rows})
        self.assertEqual(instruments[0]["api_allowed"], False)
        self.assertTrue(instruments[0]["is_hidden"])

    def test_snapshot_jsonl_writes_header_then_sorted_instrument_rows(self):
        snapshot = {
            "snapshot_id": "20261207T000000Z",
            "observed_at_utc": "2026-12-07T00:00:00Z",
            "instruments": [
                {"symbol": "Z_USDT", "future_type": 1, "raw_fields": {"symbol": "Z_USDT", "maxLeverage": 10}},
                {"symbol": "A_USDT", "future_type": 1, "raw_fields": {"symbol": "A_USDT", "maxLeverage": 20}},
            ],
        }
        with tempfile.TemporaryDirectory() as temp_dir:
            path = pathlib.Path(temp_dir) / "snapshot.jsonl.gz"
            repeat_path = pathlib.Path(temp_dir) / "snapshot-repeat.jsonl.gz"
            write_snapshot_jsonl(path, snapshot)
            write_snapshot_jsonl(repeat_path, snapshot)
            with gzip.open(path, "rt", encoding="utf-8") as stream:
                lines = stream.read().splitlines()
            self.assertEqual(path.read_bytes(), repeat_path.read_bytes())
        self.assertEqual(len(lines), 3)
        header = json.loads(lines[0])
        first = json.loads(lines[1])
        second = json.loads(lines[2])
        self.assertEqual(header["record_type"], "snapshot_header")
        self.assertEqual(first["record_type"], "instrument")
        self.assertEqual([first["symbol"], second["symbol"]], ["A_USDT", "Z_USDT"])
        self.assertEqual(first["raw_fields"], {"symbol": "A_USDT", "maxLeverage": 20})

    def test_missing_future_type_is_reported_not_guessed(self):
        row = self.contract("A_USDT")
        del row["futureType"]
        instruments, summary = extract_catalogue({"success": True, "code": 0, "data": [row]})
        self.assertIsNone(instruments[0]["future_type"])
        self.assertEqual(summary["future_type_unknown_records"], 1)
        self.assertEqual(summary["perpetual_records"], 0)

    def test_duplicate_symbols_are_rejected(self):
        rows = [self.contract("A_USDT"), self.contract("A_USDT")]
        with self.assertRaises(AcquisitionError):
            extract_catalogue({"success": True, "code": 0, "data": rows})

    def test_unknown_contract_state_is_rejected(self):
        rows = [self.contract("A_USDT", state=9)]
        with self.assertRaises(AcquisitionError):
            extract_catalogue({"success": True, "code": 0, "data": rows})

    def test_required_contract_identity_fields_are_rejected_when_missing(self):
        row = self.contract("A_USDT")
        del row["settleCoin"]
        with self.assertRaises(AcquisitionError):
            extract_catalogue({"success": True, "code": 0, "data": [row]})

    def test_opening_time_is_interpreted_as_milliseconds(self):
        row = {"openingTime": 1760440200000}
        millis, timestamp = opening_time_info(row)
        self.assertEqual(millis, 1760440200000)
        self.assertEqual(timestamp, "2025-10-14T11:10:00Z")

    def test_missing_or_invalid_opening_time_is_unknown(self):
        self.assertEqual(opening_time_info({}), (None, None))
        self.assertEqual(opening_time_info({"openingTime": "not-a-time"}), (None, None))

    def test_parse_utc_requires_explicit_utc_offset(self):
        self.assertEqual(parse_utc("2026-12-01T00:00:00Z"), dt.datetime(2026, 12, 1, tzinfo=dt.timezone.utc))
        with self.assertRaises(AcquisitionError):
            parse_utc("2026-12-01T00:00:00")
        with self.assertRaises(AcquisitionError):
            parse_utc("2026-12-01T00:00:00+02:00")

    def test_daily_boundaries_require_midnight(self):
        with self.assertRaises(AcquisitionError):
            parse_utc("2026-12-01T01:00:00Z", midnight_required=True)

    def test_day_floor_is_utc_and_removes_time(self):
        value = dt.datetime(2026, 12, 1, 23, 59, tzinfo=dt.timezone.utc)
        self.assertEqual(day_floor(value), dt.datetime(2026, 12, 1, tzinfo=dt.timezone.utc))

    def valid_kline(self):
        return {
            "success": True,
            "code": 0,
            "data": {
                "time": [86400, 172800],
                "open": [10, 11],
                "high": [12, 13],
                "low": [9, 10],
                "close": [11, 12],
                "vol": [100, 120],
                "amount": [1000, 1400],
            },
        }

    def test_validates_daily_ohlcv_and_amount(self):
        rows = validate_kline_payload(self.valid_kline(), "A_USDT", 86400, 259200)
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[1]["time"], 172800)
        self.assertEqual(rows[0]["amount"], 1000)

    def test_rejects_misaligned_kline_arrays(self):
        payload = self.valid_kline()
        payload["data"]["close"] = [11]
        with self.assertRaises(AcquisitionError):
            validate_kline_payload(payload, "A_USDT", 86400, 259200)

    def test_rejects_non_utc_midnight_daily_timestamp(self):
        payload = self.valid_kline()
        payload["data"]["time"] = [86401, 172801]
        with self.assertRaises(AcquisitionError):
            validate_kline_payload(payload, "A_USDT", 86400, 259200)

    def test_rejects_conflicting_ohlc_values(self):
        payload = self.valid_kline()
        payload["data"]["high"] = [10.5, 13]
        with self.assertRaises(AcquisitionError):
            validate_kline_payload(payload, "A_USDT", 86400, 259200)

    def test_rejects_non_monotonic_or_duplicate_candle_times(self):
        payload = self.valid_kline()
        payload["data"]["time"] = [172800, 86400]
        with self.assertRaises(AcquisitionError):
            validate_kline_payload(payload, "A_USDT", 86400, 259200)

    def test_validates_funding_page_using_documented_fields(self):
        payload = {
            "success": True,
            "code": 0,
            "data": {
                "pageSize": 1000,
                "totalCount": 2,
                "totalPage": 1,
                "currentPage": 1,
                "resultList": [
                    {"symbol": "A_USDT", "fundingRate": 0.0001, "settleTime": 1000},
                    {"symbol": "A_USDT", "fundingRate": -0.0001, "settleTime": 2000},
                ],
            },
        }
        meta, rows = validate_funding_page(payload, "A_USDT", 1)
        self.assertEqual(meta["total_count"], 2)
        self.assertEqual(len(rows), 2)

    def test_rejects_funding_page_with_wrong_symbol(self):
        payload = {
            "success": True,
            "code": 0,
            "data": {
                "pageSize": 1000, "totalCount": 1, "totalPage": 1, "currentPage": 1,
                "resultList": [{"symbol": "B_USDT", "fundingRate": 0.1, "settleTime": 1000}],
            },
        }
        with self.assertRaises(AcquisitionError):
            validate_funding_page(payload, "A_USDT", 1)

    def test_rejects_unexpected_funding_page_number(self):
        payload = {
            "success": True,
            "code": 0,
            "data": {
                "pageSize": 1000, "totalCount": 0, "totalPage": 0, "currentPage": 2,
                "resultList": [],
            },
        }
        with self.assertRaises(AcquisitionError):
            validate_funding_page(payload, "A_USDT", 1)

    def test_rejects_excessive_funding_pagination(self):
        payload = {
            "success": True,
            "code": 0,
            "data": {
                "pageSize": 1000, "totalCount": 999999, "totalPage": 501, "currentPage": 1,
                "resultList": [],
            },
        }
        with self.assertRaises(AcquisitionError):
            validate_funding_page(payload, "A_USDT", 1)

    def test_endpoint_route_keys_are_stable_across_symbols(self):
        self.assertEqual(
            MEXCClient.route_key("/api/v1/contract/kline/A_USDT"),
            MEXCClient.route_key("/api/v1/contract/kline/B_USDT"),
        )
        self.assertEqual(
            MEXCClient.route_key("/api/v1/contract/funding_rate/history"),
            "/api/v1/contract/funding_rate/history",
        )

    def test_early_failure_still_persists_a_manifest(self):
        with tempfile.TemporaryDirectory() as temp_dir:
            result = main([
                "historical",
                "--start-utc", "not-a-valid-date",
                "--output-dir", temp_dir,
            ])
            manifest = json.loads((pathlib.Path(temp_dir) / "manifest.json").read_text(encoding="utf-8"))
        self.assertEqual(result, 1)
        self.assertEqual(manifest["execution_status"], "FAILED_BEFORE_COMPLETION")
        self.assertEqual(manifest["source_acceptance"], "NOT_ESTABLISHED")
        self.assertEqual(manifest["error_class"], "AcquisitionError")

    def test_full_symbol_acquisition_chunks_candles_and_pages_funding(self):
        class FakeClient:
            def __init__(self):
                self.calls = []

            def get_json(self, path, params=None):
                params = params or {}
                self.calls.append((path, dict(params)))
                if path.startswith("/api/v1/contract/kline/"):
                    timestamp = int(params["start"])
                    payload = {
                        "success": True,
                        "code": 0,
                        "data": {
                            "time": [timestamp],
                            "open": [10],
                            "high": [12],
                            "low": [9],
                            "close": [11],
                            "vol": [5],
                            "amount": [50],
                        },
                    }
                elif path == "/api/v1/contract/funding_rate/history":
                    page = int(params["page_num"])
                    start_row = 0 if page == 1 else 1000
                    end_row = 1000 if page == 1 else 1001
                    payload = {
                        "success": True,
                        "code": 0,
                        "data": {
                            "pageSize": 1000,
                            "totalCount": 1001,
                            "totalPage": 2,
                            "currentPage": page,
                            "resultList": [
                                {
                                    "symbol": "A_USDT",
                                    "fundingRate": 0.0001,
                                    "settleTime": 1000 + index,
                                }
                                for index in range(start_row, end_row)
                            ],
                        },
                    }
                else:
                    raise AssertionError(f"unexpected endpoint {path}")
                raw = json.dumps(payload, sort_keys=True).encode("utf-8")
                meta = {
                    "url": "https://api.mexc.com" + path,
                    "effective_url": "https://api.mexc.com" + path,
                    "http_status": 200,
                    "response_sha256": "test-sha256",
                    "response_bytes": len(raw),
                }
                return payload, raw, meta

        instruments, _ = extract_catalogue({
            "success": True,
            "code": 0,
            "data": [self.contract("A_USDT", future_type=1, state=2)],
        })
        client = FakeClient()
        end_epoch = (KLINE_CHUNK_DAYS * 2 + 2) * 86400
        with tempfile.TemporaryDirectory() as temp_dir:
            output_dir = pathlib.Path(temp_dir)
            provenance = io.StringIO()
            coverage = acquisition_for_symbol(
                client, instruments[0], 0, end_epoch, output_dir, provenance
            )
            with gzip.open(output_dir / coverage["candle_file"], "rt", encoding="utf-8") as stream:
                candle_rows = list(csv.DictReader(stream))
            with gzip.open(output_dir / coverage["funding_file"], "rt", encoding="utf-8") as stream:
                funding_rows = list(csv.DictReader(stream))

        kline_calls = [call for call in client.calls if call[0].startswith("/api/v1/contract/kline/")]
        funding_calls = [call for call in client.calls if call[0] == "/api/v1/contract/funding_rate/history"]
        self.assertEqual(len(kline_calls), 3)
        self.assertEqual(len(funding_calls), 2)
        self.assertEqual(coverage["candle_requests"], 3)
        self.assertEqual(coverage["candle_rows"], 3)
        self.assertEqual(coverage["candle_missing_internal_days"], (KLINE_CHUNK_DAYS * 2 + 1) - 3)
        self.assertEqual(coverage["candle_unobserved_trailing_days_after_last_bar"], 1)
        self.assertEqual(coverage["candle_coverage_status"], "INTERNAL_GAPS_DETECTED")
        self.assertEqual(coverage["funding_requests"], 2)
        self.assertEqual(coverage["funding_total_pages_reported"], 2)
        self.assertEqual(coverage["funding_rows"], 1001)
        self.assertEqual(len(candle_rows), 3)
        self.assertEqual(len(funding_rows), 1001)
        self.assertEqual(coverage["state_label_at_catalogue_snapshot"], "COMPLETED")
        self.assertEqual(len(provenance.getvalue().splitlines()), 5)


if __name__ == "__main__":
    unittest.main()
