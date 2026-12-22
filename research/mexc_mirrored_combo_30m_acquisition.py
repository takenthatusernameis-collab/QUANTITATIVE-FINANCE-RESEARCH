#!/usr/bin/env python3
"""Acquire only MEXC-native 30m bars needed by the frozen daily-extreme combo study."""
from __future__ import annotations
import argparse, csv, datetime as dt, gzip, hashlib, json, math, pathlib, time, urllib.error, urllib.parse, urllib.request
from email.utils import parsedate_to_datetime

BASE_URL = "https://contract.mexc.com"
ENDPOINT = "/api/v1/contract/kline/"
INTERVAL = "Min30"
STEP = 1800
MAX_ROWS = 2000
MIN_REQUEST_SPACING = 1.5
MAX_ATTEMPTS = 5
USER_AGENT = "QFR-MEXC-Mirrored-Combo-30m/1.0"

class FatalAccessError(RuntimeError):
    pass

DAILY_PATH = pathlib.Path("data/mexc/research_universes/20261208-active-cross-margin-all-categories/candles_panel.csv.gz")

def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()

def iso(ts: int) -> str:
    return dt.datetime.fromtimestamp(ts, dt.timezone.utc).isoformat().replace("+00:00", "Z")

def utc_epoch(value: str) -> int:
    parsed = dt.datetime.fromisoformat(value.replace("Z", "+00:00"))
    if parsed.tzinfo is None or parsed.utcoffset() != dt.timedelta(0):
        raise ValueError("timestamps must be explicit UTC")
    return int(parsed.timestamp())

def read_signals(path: pathlib.Path, start: int, end: int):
    closes: dict[str, dict[int, float]] = {}
    with gzip.open(path, "rt", encoding="utf-8", newline="") as stream:
        reader = csv.DictReader(stream)
        base_schema = ["symbol", "time", "open", "high", "low", "close"]
        supported_schemas = (base_schema, base_schema + ["vol", "amount"])
        if reader.fieldnames not in supported_schemas:
            raise ValueError(f"daily panel schema mismatch: {reader.fieldnames}")
        for row in reader:
            symbol, ts = row["symbol"], int(row["time"])
            close = float(row["close"])
            if not math.isfinite(close) or close <= 0 or ts % 86400:
                raise ValueError(f"invalid daily row: {symbol} {ts}")
            closes.setdefault(symbol, {})[ts] = close
    by_close: dict[int, list[tuple[str, float]]] = {}
    for symbol, series in closes.items():
        for ts, close in series.items():
            prev = series.get(ts - 86400)
            signal_close = ts + 86400
            if prev is None or not start <= signal_close < end:
                continue
            ret = close / prev - 1.0
            if math.isfinite(ret):
                by_close.setdefault(signal_close, []).append((symbol, ret))
    signals = []
    selected: dict[str, set[int]] = {}
    for signal_close, values in sorted(by_close.items()):
        values.sort(key=lambda x: (x[1], x[0]))
        if len(values) < 2:
            signals.append({"signal_close": signal_close, "eligible_count": len(values),
                            "status": "INSUFFICIENT_CROSS_SECTION"})
            continue
        loser, gainer = values[0], values[-1]
        if loser[0] == gainer[0]:
            raise ValueError("top gainer and loser unexpectedly identical")
        execution_day = signal_close
        signals.append({
            "signal_close": signal_close, "execution_day": execution_day,
            "eligible_count": len(values), "gainer_symbol": gainer[0],
            "gainer_return": gainer[1], "loser_symbol": loser[0],
            "loser_return": loser[1], "status": "SELECTED",
        })
        selected.setdefault(gainer[0], set()).add(execution_day)
        selected.setdefault(loser[0], set()).add(execution_day)
    return signals, selected, len(closes)

def merge_ranges(days: set[int]):
    ordered = sorted(days)
    if not ordered:
        return []
    ranges, first, last = [], ordered[0], ordered[0]
    for day in ordered[1:]:
        # At most 40 elapsed days -> at most 1,969 half-hour boundary marks.
        if day - last <= 40 * 86400:
            last = day
        else:
            ranges.append((first, last + 86400))
            first = last = day
    ranges.append((first, last + 86400))
    return ranges

class Client:
    def __init__(self):
        self.last_start = 0.0
        self.requests = []
    def get(self, symbol, start, end):
        params = urllib.parse.urlencode({"interval": INTERVAL, "start": start, "end": end})
        url = f"{BASE_URL}{ENDPOINT}{urllib.parse.quote(symbol, safe='_')}?{params}"
        last_error = None
        for attempt in range(1, MAX_ATTEMPTS + 1):
            wait = MIN_REQUEST_SPACING - (time.monotonic() - self.last_start)
            if wait > 0: time.sleep(wait)
            self.last_start = time.monotonic()
            began = dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00","Z")
            request = urllib.request.Request(url, headers={"Accept":"application/json","User-Agent":USER_AGENT})
            try:
                with urllib.request.urlopen(request, timeout=30) as response:
                    raw = response.read(24 * 1024 * 1024 + 1)
                    if len(raw) > 24 * 1024 * 1024: raise ValueError("response too large")
                    payload = json.loads(raw.decode("utf-8-sig"))
                    record = {"symbol":symbol,"start":start,"end":end,"url":url,"attempt":attempt,
                              "http_status":response.status,"request_started_utc":began,
                              "response_received_utc":dt.datetime.now(dt.timezone.utc).isoformat(),
                              "response_bytes":len(raw),"response_sha256":sha(raw),"outcome":"SUCCESS"}
                    if not isinstance(payload,dict) or payload.get("success") is not True or payload.get("code") not in (0,"0",None):
                        record.update({"outcome":"FAILED","error_class":"MEXC_APPLICATION_ERROR",
                                       "error":json.dumps(payload,sort_keys=True)[:400]})
                        self.requests.append(record)
                        raise ValueError(f"MEXC application response: {payload!r}")
                    self.requests.append(record)
                    return payload, raw
            except urllib.error.HTTPError as exc:
                body = exc.read(4096) if exc.fp else b""
                rec = {"symbol":symbol,"start":start,"end":end,"url":url,"attempt":attempt,
                       "http_status":exc.code,"request_started_utc":began,"outcome":"FAILED",
                       "response_body_sha256":sha(body),"error":body.decode("utf-8","replace")[:400]}
                self.requests.append(rec)
                if exc.code in (401,403,451): raise FatalAccessError(f"access/legal restriction HTTP {exc.code}; stopped")
                if exc.code != 429 and exc.code < 500: raise
                retry_after = (exc.headers.get("Retry-After") or "").strip()
                try:
                    server_delay = max(0.0, float(retry_after))
                except ValueError:
                    try:
                        retry_at = parsedate_to_datetime(retry_after)
                        if retry_at.tzinfo is None: retry_at = retry_at.replace(tzinfo=dt.timezone.utc)
                        server_delay = max(0.0, (retry_at - dt.datetime.now(dt.timezone.utc)).total_seconds())
                    except (TypeError, ValueError, OverflowError):
                        server_delay = 0.0
                delay = max(60.0 if exc.code == 429 else 3.0, server_delay)
                if attempt == MAX_ATTEMPTS: raise
                time.sleep(delay)
                last_error = exc
            except (urllib.error.URLError, TimeoutError, OSError) as exc:
                self.requests.append({"symbol":symbol,"start":start,"end":end,"url":url,"attempt":attempt,
                    "request_started_utc":began,"outcome":"FAILED","error":str(exc)[:400]})
                if attempt == MAX_ATTEMPTS: raise
                time.sleep(3.0 * (2 ** (attempt-1)))
                last_error = exc
        raise RuntimeError(str(last_error))

def parse_rows(payload, symbol, start, end):
    data = payload.get("data")
    if not isinstance(data, dict): raise ValueError(f"{symbol}: missing data object")
    fields = ("time","open","high","low","close","vol")
    arrays = {f:data.get(f) for f in fields}
    if any(not isinstance(v,list) for v in arrays.values()) or len({len(v) for v in arrays.values()}) != 1:
        raise ValueError(f"{symbol}: malformed or misaligned K-line arrays")
    n = len(arrays["time"])
    if n > MAX_ROWS: raise ValueError(f"{symbol}: response exceeds 2,000-row API cap")
    amounts = data.get("amount")
    if amounts is not None and (not isinstance(amounts,list) or len(amounts) != n):
        raise ValueError(f"{symbol}: amount array misaligned")
    rows, prev = [], None
    for i in range(n):
        ts = int(arrays["time"][i])
        if ts < start or ts > end or ts % STEP or (prev is not None and ts <= prev):
            raise ValueError(f"{symbol}: invalid timestamp/order {ts}")
        prev = ts
        vals = {f:float(arrays[f][i]) for f in ("open","high","low","close","vol")}
        if any(not math.isfinite(v) for v in vals.values()): raise ValueError(f"{symbol}: non-finite OHLCV")
        if min(vals[k] for k in ("open","high","low","close")) <= 0 or vals["vol"] < 0:
            raise ValueError(f"{symbol}: non-positive OHLC or negative volume")
        if vals["high"] < max(vals["open"],vals["close"],vals["low"]) or vals["low"] > min(vals["open"],vals["close"],vals["high"]):
            raise ValueError(f"{symbol}: inconsistent OHLC")
        amount = float(amounts[i]) if amounts is not None else ""
        if amount != "" and not math.isfinite(amount): raise ValueError(f"{symbol}: non-finite amount")
        rows.append({"symbol":symbol,"time":ts,**vals,"amount":amount})
    return rows

def write_gzip_csv(path, columns, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("wb") as raw:
        with gzip.GzipFile(filename="", fileobj=raw, mode="wb", compresslevel=6, mtime=0) as zipped:
            import io
            text = io.TextIOWrapper(zipped, encoding="utf-8", newline="")
            writer = csv.DictWriter(text, fieldnames=columns, lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
            text.flush()

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output-dir", required=True)
    parser.add_argument("--start-utc", default="2021-01-01T00:00:00Z")
    parser.add_argument("--end-exclusive-utc", default="2026-12-10T00:00:00Z")
    parser.add_argument("--daily-panel", default=str(DAILY_PATH))
    args = parser.parse_args()
    start, end = utc_epoch(args.start_utc), utc_epoch(args.end_exclusive_utc)
    if start % 86400 or end % 86400 or end <= start: raise ValueError("window must be increasing UTC-midnight boundaries")
    output = pathlib.Path(args.output_dir)
    output.mkdir(parents=True, exist_ok=True)
    daily_path = pathlib.Path(args.daily_panel)
    daily_hash = sha(daily_path.read_bytes())
    signals, selected, symbol_count = read_signals(daily_path, start, end)
    client = Client()
    all_rows, coverage, raw_members = [], [], []
    raw_dir = output / "raw"
    for symbol_index, symbol in enumerate(sorted(selected), 1):
        wanted_days = selected[symbol]
        print(f"Acquiring {symbol_index}/{len(selected)}: {symbol} ({len(wanted_days)} selected days)", flush=True)
        symbol_rows, missing = {}, []
        segments = merge_ranges(wanted_days)
        for seg_index, (seg_start, seg_end) in enumerate(segments, 1):
            try:
                payload, raw = client.get(symbol, seg_start, seg_end)
                raw_path = raw_dir / f"{symbol}" / f"{seg_start}.json.gz"
                raw_path.parent.mkdir(parents=True, exist_ok=True)
                raw_path.write_bytes(gzip.compress(raw, compresslevel=6, mtime=0))
                raw_members.append({"path":raw_path.relative_to(output).as_posix(),"sha256":sha(raw_path.read_bytes()),
                                    "raw_response_sha256":sha(raw),"symbol":symbol,"start":seg_start,"end":seg_end})
                parsed = parse_rows(payload, symbol, seg_start, seg_end)
                for row in parsed:
                    if row["time"] in symbol_rows and symbol_rows[row["time"]] != row:
                        raise ValueError(f"{symbol}: conflicting duplicate timestamp")
                    symbol_rows[row["time"]] = row
            except FatalAccessError:
                raise
            except Exception as exc:
                missing.append({"start":seg_start,"end":seg_end,"reason":f"{type(exc).__name__}:{str(exc)[:250]}"})
        expected = sorted({t for day in wanted_days for t in range(day, day + 86400 + STEP, STEP)})
        missing_times = [t for t in expected if t not in symbol_rows]
        rows = [symbol_rows[t] for t in sorted(symbol_rows)]
        all_rows.extend(rows)
        coverage.append({"symbol":symbol,"selected_execution_days":len(wanted_days),"segments_requested":len(segments),
                         "expected_boundary_marks":len(expected),"observed_boundary_marks":sum(t in symbol_rows for t in expected),
                         "missing_boundary_marks":len(missing_times),"missing_examples_utc":";".join(iso(t) for t in missing_times[:20]),
                         "segment_failures":json.dumps(missing,sort_keys=True),"status":"COMPLETE" if not missing_times and not missing else "PARTIAL"})
    all_rows.sort(key=lambda r:(r["symbol"],r["time"]))
    write_gzip_csv(output/"selected_30m_bars.csv.gz",
                   ["symbol","time","open","high","low","close","vol","amount"],all_rows)
    write_gzip_csv(output/"daily_signals.csv.gz",
                   ["signal_close","execution_day","eligible_count","gainer_symbol","gainer_return","loser_symbol","loser_return","status"],
                   [{"signal_close":r.get("signal_close"),"execution_day":r.get("execution_day"),"eligible_count":r["eligible_count"],
                     "gainer_symbol":r.get("gainer_symbol"),"gainer_return":r.get("gainer_return"),
                     "loser_symbol":r.get("loser_symbol"),"loser_return":r.get("loser_return"),"status":r["status"]} for r in signals])
    write_gzip_csv(output/"coverage.csv",
                   ["symbol","selected_execution_days","segments_requested","expected_boundary_marks","observed_boundary_marks","missing_boundary_marks","missing_examples_utc","segment_failures","status"],coverage)
    with (output/"source_requests.jsonl").open("w",encoding="utf-8") as f:
        for record in client.requests: f.write(json.dumps(record,sort_keys=True)+"\n")
    manifest = {
        "schema_version":1,"task":"MEXC daily-extreme mirrored combo selected 30m execution panel",
        "execution_status":"COMPLETED" if all(r["status"]=="COMPLETE" for r in coverage) else "PARTIAL",
        "exchange":"MEXC Futures","base_url":BASE_URL,"endpoint":ENDPOINT+"{symbol}","interval":INTERVAL,
        "interval_seconds":STEP,"timestamp_semantics":"UTC candle-window start, Unix seconds; API end bound inclusive",
        "requested_start_utc":iso(start),"requested_end_exclusive_utc":iso(end),
        "daily_panel_path":str(daily_path),"daily_panel_sha256":daily_hash,
        "daily_panel_symbol_count":symbol_count,"signal_closes":len(signals),
        "selected_symbols":len(selected),"selected_symbol_days":sum(len(v) for v in selected.values()),
        "selected_30m_rows":len(all_rows),"request_attempts":len(client.requests),
        "request_successes":sum(x.get("outcome")=="SUCCESS" for x in client.requests),
        "request_failures":sum(x.get("outcome")=="FAILED" for x in client.requests),
        "coverage_complete_symbols":sum(x["status"]=="COMPLETE" for x in coverage),
        "coverage_partial_symbols":sum(x["status"]!="COMPLETE" for x in coverage),
        "data_files":{"selected_30m_bars.csv.gz":{"sha256":sha((output/"selected_30m_bars.csv.gz").read_bytes()),"bytes":(output/"selected_30m_bars.csv.gz").stat().st_size},
                      "daily_signals.csv.gz":{"sha256":sha((output/"daily_signals.csv.gz").read_bytes()),"bytes":(output/"daily_signals.csv.gz").stat().st_size},
                      "coverage.csv":{"sha256":sha((output/"coverage.csv").read_bytes()),"bytes":(output/"coverage.csv").stat().st_size}},
        "raw_response_members":raw_members,
        "source_acceptance":"NOT_ESTABLISHED_BY_SAMPLED_ENDPOINT_PROBES_ALONE",
        "historical_universe_acceptance":"NOT_ESTABLISHED_CURRENT_SURVIVOR_COHORT",
        "interpretation_limits":["Selection universe is the pinned 1,167-contract active cross-margin survivor cohort, not a proven historical complete MEXC universe.",
          "Only symbols selected by the frozen daily ranking are acquired at 30m; non-selected symbols are not represented in the execution panel.",
          "Missing 30m boundary marks remain missing; no interpolation, forward-fill or synthetic bars are used.",
          "Raw API response bodies are retained as gzip members and individually hashed."],
    }
    (output/"manifest.json").write_text(json.dumps(manifest,indent=2,sort_keys=True)+"\n",encoding="utf-8")
    print(json.dumps({k:manifest[k] for k in ("execution_status","signal_closes","selected_symbols","selected_symbol_days","selected_30m_rows","request_attempts","coverage_complete_symbols","coverage_partial_symbols")},sort_keys=True))
    return 0 if manifest["execution_status"]=="COMPLETED" else 2

if __name__ == "__main__":
    raise SystemExit(main())
