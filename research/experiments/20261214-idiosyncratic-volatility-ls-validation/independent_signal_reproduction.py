#!/usr/bin/env python3
"""Independent standard-library raw-to-signal-to-portfolio reproduction.

Usage:
  python independent_signal_reproduction.py --archive mexc-pinned.zip --out portfolio_rebuilt.json

Uses only the exact pinned MEXC archive. No network access.
"""
import argparse, zipfile, hashlib, json, csv, io, gzip, math, statistics, collections, datetime

p = argparse.ArgumentParser()
p.add_argument("--archive", required=True)
p.add_argument("--out", required=True)
a = p.parse_args()
z = zipfile.ZipFile(a.archive)
raw = open(a.archive, "rb").read()
sha = hashlib.sha256(raw).hexdigest()
expected = "eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de"
assert sha == expected and z.testzip() is None
manifest = json.loads(z.read("manifest.json"))
assert manifest["funding_history_all_pages_reconciled"]
coverage = {r["symbol"]: r for r in csv.DictReader(io.StringIO(z.read("coverage.csv").decode()))}
catalogue = json.loads(z.read("raw/contract_detail.json"))["data"]
eligible = [x for x in catalogue if x.get("futureType") == 1 and
            x.get("positionOpenType") in (2, 3) and x.get("state") == 0 and
            x.get("apiAllowed") is not False and x.get("symbol")]
assert len(catalogue) == 1180 and len(eligible) == 1167
meta = {x["symbol"]: x for x in eligible}
opens, closes, returns, funding = {}, {}, {}, {}
candle_hashes = funding_hashes = valid_rows = 0

for c in eligible:
    s, cv = c["symbol"], coverage[c["symbol"]]
    if cv.get("candle_file"):
        b = z.read(cv["candle_file"])
        assert hashlib.sha256(b).hexdigest() == cv["candle_file_sha256"]
        candle_hashes += 1
        od, cd = {}, {}
        for x in csv.DictReader(io.StringIO(gzip.decompress(b).decode())):
            t, o, h, lo, cl = int(x["time"]), float(x["open"]), float(x["high"]), float(x["low"]), float(x["close"])
            if o > 0 and cl > 0 and h >= max(o, cl, lo) and lo <= min(o, cl, h):
                od[t], cd[t] = o, cl
                valid_rows += 1
        opens[s], closes[s] = od, cd
        rr = {}
        for t, cl in cd.items():
            if t - 86400 in cd:
                rr[t] = math.log(cl / cd[t - 86400])
        returns[s] = rr
    else:
        opens[s], closes[s], returns[s] = {}, {}, {}
    if cv.get("funding_file"):
        b = z.read(cv["funding_file"])
        assert hashlib.sha256(b).hexdigest() == cv["funding_file_sha256"]
        funding_hashes += 1
        funding[s] = [(int(x["settle_time_ms"]), float(x["funding_rate"]))
                      for x in csv.DictReader(io.StringIO(gzip.decompress(b).decode()))]
    else:
        funding[s] = []

assert candle_hashes == funding_hashes == 1167 and valid_rows == 619271

# Contemporaneous leave-one-out peer residuals within raw typeLabel x quoteCoin.
groups = collections.defaultdict(list)
for s in returns:
    groups[(str(meta[s].get("typeLabel", "")), meta[s].get("quoteCoin", ""))].append(s)
residual = {}
for group, symbols in groups.items():
    by_date = collections.defaultdict(list)
    for s in symbols:
        for t, value in returns[s].items():
            by_date[t].append((s, value))
    for t, items in by_date.items():
        if len(items) < 10:  # at least nine peers for each name
            continue
        total, n = sum(v for _, v in items), len(items)
        for s, value in items:
            residual.setdefault(s, {})[t] = value - (total - value) / (n - 1)

# Exactly 60 consecutive residual observations; sample standard deviation (ddof=1).
signals = {}
for s, rr in residual.items():
    ts = sorted(rr)
    values = [rr[t] for t in ts]
    prefix, prefix2 = [0.0], [0.0]
    for value in values:
        prefix.append(prefix[-1] + value)
        prefix2.append(prefix2[-1] + value * value)
    out = {}
    for i in range(59, len(ts)):
        if ts[i] - ts[i - 59] != 59 * 86400:
            continue
        if any(ts[j] - ts[j - 1] != 86400 for j in range(i - 58, i + 1)):
            continue
        sm = prefix[i + 1] - prefix[i - 59]
        ss = prefix2[i + 1] - prefix2[i - 59]
        sd = math.sqrt(max(0.0, (ss - sm * sm / 60) / 59))
        if sd > 0:
            out[ts[i]] = math.log(sd)
    signals[s] = out

# Frozen five-day calendar cadence: signal after close, enter next open,
# exit after five holding sessions. No gaps are bridged.
start = int(datetime.datetime(2025, 6, 20, tzinfo=datetime.timezone.utc).timestamp())
last = int(datetime.datetime(2026, 11, 27, tzinfo=datetime.timezone.utc).timestamp())
sleeves = collections.defaultdict(list)
for s, m in meta.items():
    sleeves[(str(m.get("typeLabel", "")), m.get("quoteCoin", ""), m.get("settleCoin", ""))].append(s)

portfolio = collections.defaultdict(list)
for t in range(start, last + 1, 5 * 86400):
    entry, exit_ = t + 86400, t + 6 * 86400
    for sleeve, symbols in sleeves.items():
        ready = []
        for s in symbols:
            signal = signals.get(s, {}).get(t)
            if signal is None:
                continue
            if all(d in opens.get(s, {}) and opens[s][d] > 0
                   for d in range(entry, exit_ + 1, 86400)):
                ready.append((s, signal))
        if len(ready) < 40:
            continue
        ready.sort(key=lambda x: (x[1], x[0]))
        half = len(ready) // 2
        longs = [s for s, _ in ready[:half]]
        shorts = [s for s, _ in ready[-half:]]
        long_return = statistics.mean(opens[s][exit_] / opens[s][entry] - 1 for s in longs)
        short_return = statistics.mean(-(opens[s][exit_] / opens[s][entry] - 1) for s in shorts)
        entry_ms, exit_ms = entry * 1000, exit_ * 1000
        funding_cash, covered = 0.0, 0
        for s in longs:
            events = [v for ts, v in funding[s] if ts > entry_ms and ts <= exit_ms]
            if funding[s] and min(ts for ts, _ in funding[s]) <= entry_ms:
                funding_cash -= sum(events) / len(longs)
                covered += 1
        for s in shorts:
            events = [v for ts, v in funding[s] if ts > entry_ms and ts <= exit_ms]
            if funding[s] and min(ts for ts, _ in funding[s]) <= entry_ms:
                funding_cash += sum(events) / len(shorts)
                covered += 1
        gross = long_return + short_return
        cost = 0.0052  # 13 bp/side x 2.0x gross x entry and exit
        fmt = lambda v: datetime.datetime.fromtimestamp(v, datetime.timezone.utc).date().isoformat()
        portfolio["|".join(sleeve)].append({
            "date": fmt(t), "entry": fmt(entry), "exit": fmt(exit_), "n": len(ready),
            "long_syms": longs, "short_syms": shorts, "gross": gross,
            "long": long_return, "short": short_return,
            "funding_observed_complete_only": funding_cash,
            "net": gross - cost, "net_observed_funding": gross - cost + funding_cash,
            "funding_coverage": covered / (len(longs) + len(shorts))
        })

summary = {}
for sleeve, rows in portfolio.items():
    summary[sleeve] = {
        "blocks": len(rows), "first_signal": rows[0]["date"], "last_signal": rows[-1]["date"],
        "median_names": statistics.median(r["n"] for r in rows),
        "mean_gross": statistics.mean(r["gross"] for r in rows),
        "mean_long": statistics.mean(r["long"] for r in rows),
        "mean_short": statistics.mean(r["short"] for r in rows),
        "mean_net_no_funding": statistics.mean(r["net"] for r in rows),
        "mean_net_observed_funding": statistics.mean(r["net_observed_funding"] for r in rows),
        "mean_funding_coverage": statistics.mean(r["funding_coverage"] for r in rows)
    }
A = {r["date"]: r for r in portfolio["0|USDT|USDT"]}
B = {r["date"]: r for r in portfolio["2|USDT|USDT"]}
common = sorted(set(A) & set(B))
summary["combined_equal_sleeve"] = {
    "common_blocks": len(common), "first_signal": common[0], "last_signal": common[-1],
    "mean_net_no_funding": statistics.mean((A[d]["net"] + B[d]["net"]) / 2 for d in common),
    "mean_net_observed_funding": statistics.mean((A[d]["net_observed_funding"] + B[d]["net_observed_funding"]) / 2 for d in common)
}
out = {
    "source_sha256": sha, "catalogue_records": len(catalogue), "eligible_contracts": len(eligible),
    "candle_members_verified": candle_hashes, "funding_members_verified": funding_hashes,
    "valid_candle_rows": valid_rows, "signal_symbols": len(signals),
    "sleeves": summary, "portfolio": portfolio
}
with open(a.out, "w", encoding="utf-8") as f:
    json.dump(out, f, sort_keys=True, separators=(",", ":"))
print(json.dumps({k: v for k, v in out.items() if k != "portfolio"}, indent=2))
