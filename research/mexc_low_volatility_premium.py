#!/usr/bin/env python3
"""Frozen MEXC 30-return low-volatility replication on the pinned 256-symbol cohort."""
import os, math, hashlib, json
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.stats import norm

ROOT = Path(__file__).resolve().parents[1]
DATA = Path(os.environ.get("MEXC_LOWVOL_DATA_DIR", ROOT / "data/mexc/strategy_inputs/20261207-data-eligible-crypto-usdt-perps"))
OUT = Path(os.environ.get("MEXC_LOWVOL_OUT_DIR", ROOT / "research/experiments/20261210-low-volatility-premium"))
OUT.mkdir(parents=True, exist_ok=True)
EXPECTED = {
    "candles_panel.csv.gz": "82e7b3f7599b90bcf178a72d66e098a03105c21ea1ffabfa5baff8adab0f9f24",
    "funding_panel.csv.gz": "f9c5319a769870b6f6efe150bf21a9d96f84733acd9c6ec682720b52bc6c62ed",
}
FEE = 0.0008
CACHE, DAILY = {}, {}

def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()

for name, expected in EXPECTED.items():
    if digest(DATA / name) != expected:
        raise SystemExit(f"pinned panel hash mismatch: {name}")

candles = pd.read_csv(DATA / "candles_panel.csv.gz")
symbols = sorted(candles.symbol.unique())
if len(symbols) != 256 or hashlib.sha256(("\n".join(symbols) + "\n").encode()).hexdigest() != "79cf56bd20e48e99a48d34aa091769205cc78d4f531b975edb1740bf6c0ae9f0":
    raise SystemExit("fixed 256-symbol cohort mismatch")
# Outcomes use only the common 584-bar prefix. The final 147 bars are excluded before pivots/signals.
candles = candles[(candles.time >= int(pd.Timestamp("2024-12-07", tz="UTC").timestamp())) &
                  (candles.time < int(pd.Timestamp("2026-07-14", tz="UTC").timestamp()))]
dates = sorted(candles.time.unique())
if len(dates) != 584 or pd.to_datetime(dates[-1], unit="s", utc=True).strftime("%Y-%m-%d") != "2026-07-13":
    raise SystemExit("outcome prefix boundary mismatch")
opens = candles.pivot(index="symbol", columns="time", values="open").loc[symbols, dates].to_numpy(float)
closes = candles.pivot(index="symbol", columns="time", values="close").loc[symbols, dates].to_numpy(float)
if not np.isfinite(opens).all() or not np.isfinite(closes).all():
    raise SystemExit("non-finite OHLC input")
fund = pd.read_csv(DATA / "funding_panel.csv.gz")
fund["ts"] = fund.settle_time_ms // 1000
funding = {s: (g.ts.to_numpy(np.int64), g.funding_rate.to_numpy(float)) for s, g in fund.groupby("symbol", sort=False)}
all_t = list(range(30, 576, 7))
development = [t for t in all_t if t + 8 <= 437]
validation = [t for t in all_t if t >= 438 and t + 8 <= 583]
common_funding = int(pd.Timestamp("2025-06-16T16:00:00Z").timestamp())
funded_development = [t for t in development if dates[t+1] >= common_funding]
if (len(development), len(funded_development), len(validation)) != (58, 35, 19):
    raise SystemExit("frozen interval count mismatch")

def ranks(t):
    r = np.log(closes[:, t-29:t+1] / closes[:, t-30:t])
    v = np.std(r, axis=1, ddof=1)
    if not np.isfinite(v).all():
        raise ValueError("invalid signal")
    order = sorted(range(256), key=lambda i: (v[i], symbols[i]))
    w = np.zeros(256)
    w[order[:64]] = 1/64
    w[order[-64:]] = -1/64
    return w, v, order

def funding_cash(i, qty, entry, exit_):
    ts, rates = funding[symbols[i]]
    lo = np.searchsorted(ts, entry, side="right")
    hi = np.searchsorted(ts, exit_, side="left")
    cash = 0.0
    for et, rate in zip(ts[lo:hi], rates[lo:hi]):
        day = int(et // 86400 * 86400)
        j = np.searchsorted(dates, day)
        if j < len(dates) and dates[j] == day:
            cash -= qty * opens[i, j] * rate
    return cash, hi-lo

def interval(t, w, slip, turnover):
    key = (t, tuple(np.flatnonzero(w)), tuple(w[np.flatnonzero(w)]))
    if key not in CACHE:
        ei, xi = t+1, t+8
        entry, exit_ = dates[ei], dates[xi]
        p = f = lp = sp = lf = sf = 0.0
        count = 0
        for i in np.flatnonzero(w):
            q = w[i] / opens[i, ei]
            price = q * (opens[i, xi] - opens[i, ei])
            cash, n = funding_cash(i, q, entry, exit_)
            p += price; f += cash; count += n
            if w[i] > 0: lp += price; lf += cash
            else: sp += price; sf += cash
        CACHE[key] = dict(price=p, funding=f, long_price=lp, short_price=sp,
                          long_funding=lf, short_funding=sf, funding_events=count)
    b = CACHE[key]
    return {**b, "fees": turnover*FEE, "slippage": turnover*slip,
            "net": b["price"]+b["funding"]-turnover*(FEE+slip), "turnover": turnover}

def ls_rows(ts, slip, use_funding=True):
    out = []
    for k, t in enumerate(ts):
        w, v, order = ranks(t)
        r = interval(t, w, slip, 2.0 if k == 0 else 4.0)
        if not use_funding:
            r["net"] = r["price"]-r["fees"]-r["slippage"]
            r["funding"] = r["long_funding"] = r["short_funding"] = 0.0
        r.update(signal_index=t, entry_index=t+1, exit_index=t+8,
                 signal_utc=pd.to_datetime(dates[t], unit="s", utc=True).isoformat(),
                 entry_utc=pd.to_datetime(dates[t+1], unit="s", utc=True).isoformat(),
                 exit_utc=pd.to_datetime(dates[t+8], unit="s", utc=True).isoformat(),
                 low_vol_median=float(np.median(v[order[:64]])),
                 high_vol_median=float(np.median(v[order[-64:]])))
        out.append(r)
    if out:
        out[-1]["turnover"] += 2.0
        out[-1]["fees"] += 2*FEE
        out[-1]["slippage"] += 2*slip
        out[-1]["net"] -= 2*(FEE+slip)
    return out

def one_leg(ts, which, slip, use_funding=True):
    out = []
    for k, t in enumerate(ts):
        _, _, order = ranks(t)
        w = np.zeros(256)
        if which == "low_long": w[order[:64]] = 1/64
        else: w[order[-64:]] = -1/64
        r = interval(t, w, slip, 1.0 if k == 0 else 2.0)
        if not use_funding:
            r["net"] = r["price"]-r["fees"]-r["slippage"]
            r["funding"] = 0.0
        out.append(r)
    if out:
        out[-1]["turnover"] += 1.0
        out[-1]["fees"] += FEE
        out[-1]["slippage"] += slip
        out[-1]["net"] -= FEE+slip
    return out

def equal_weight_daily(ts, slip, use_funding=True):
    out = []
    for t in ts:
        p = f = 0.0
        for d in range(t+1, t+8):
            if d not in DAILY:
                dp = float(np.mean(opens[:, d+1]/opens[:, d]-1))
                df = 0.0
                for i, s in enumerate(symbols):
                    ev, rr = funding[s]
                    lo = np.searchsorted(ev, dates[d], side="right")
                    hi = np.searchsorted(ev, dates[d+1], side="left")
                    if hi > lo: df -= float(np.sum(rr[lo:hi]))/256
                DAILY[d] = (dp, df)
            dp, df = DAILY[d]
            p += dp
            if use_funding: f += df
        turnover = 14.0
        out.append(dict(price=p, funding=f, fees=turnover*FEE, slippage=turnover*slip,
                        net=p+f-turnover*(FEE+slip), turnover=turnover))
    return out

def metrics(rows):
    x = np.array([r["net"] for r in rows]); n = len(x)
    mean, sd = float(x.mean()), float(x.std(ddof=1))
    nav = 1 + np.cumsum(x); peak = np.maximum.accumulate(np.r_[1, nav])[1:]
    y = x-mean; var = float(np.dot(y,y)/n)
    for lag in (1,2): var += 2*(1-lag/3)*float(np.dot(y[lag:],y[:-lag])/n)
    se = math.sqrt(max(var,0)/n); t = mean/se if se else 0
    rng = np.random.default_rng(20261210); boot = []
    for _ in range(5000):
        idx = []
        while len(idx) < n:
            start = int(rng.integers(0,n)); idx.extend([(start+j)%n for j in range(2)])
        boot.append(float(x[idx[:n]].mean()))
    ci = np.quantile(boot,[.025,.975]); periods = 365.25/7
    z = dict(n=n, net_total=float(x.sum()), mean_weekly=mean,
             annualized_arithmetic_mean=mean*periods, annualized_volatility=sd*math.sqrt(periods),
             sharpe=mean/sd*math.sqrt(periods) if sd else None,
             max_drawdown_additive=float(np.min(nav/peak-1)), win_rate=float(np.mean(x>0)),
             hac_lag2_t=t, hac_lag2_p_two_sided=float(2*norm.sf(abs(t))),
             bootstrap_95_ci_mean_weekly=[float(ci[0]),float(ci[1])],
             price=float(sum(r["price"] for r in rows)), funding=float(sum(r["funding"] for r in rows)),
             fees=float(sum(r["fees"] for r in rows)), slippage=float(sum(r["slippage"] for r in rows)),
             mean_turnover=float(np.mean([r["turnover"] for r in rows])))
    if "long_price" in rows[0]:
        z.update(long_price=float(sum(r["long_price"] for r in rows)),
                 short_price=float(sum(r["short_price"] for r in rows)),
                 long_funding=float(sum(r["long_funding"] for r in rows)),
                 short_funding=float(sum(r["short_funding"] for r in rows)),
                 long_net=float(sum(r["long_price"]+r["long_funding"] for r in rows) -
                                sum(r["fees"]+r["slippage"] for r in rows)/2),
                 short_net=float(sum(r["short_price"]+r["short_funding"] for r in rows) -
                                 sum(r["fees"]+r["slippage"] for r in rows)/2))
    return z

results = dict(task_id="MEXC-LOW-VOLATILITY-PREMIUM-2026-12-10",
               source_acceptance="NOT_ESTABLISHED", historical_universe_acceptance="NOT_ESTABLISHED",
               cohort_sha256="79cf56bd20e48e99a48d34aa091769205cc78d4f531b975edb1740bf6c0ae9f0",
               development_intervals=58, fully_funded_development_intervals=35, validation_intervals=19,
               final_segment_read_by_outcome_engine=False, windows={})
for name, ts, use_funding in (("development",development,False),
                              ("fully_funded_development",funded_development,True),
                              ("validation",validation,True)):
    win = results["windows"][name] = {}
    for bps in (0,2.5,5,10):
        win[f"ls_{bps}bp"] = metrics(ls_rows(ts,bps/10000,use_funding))
    slip=.0005
    ls = ls_rows(ts,slip,use_funding)
    low, high, benchmark = one_leg(ts,"low_long",slip,use_funding), one_leg(ts,"high_short",slip,use_funding), equal_weight_daily(ts,slip,use_funding)
    win["low_long"] = metrics(low); win["high_short"] = metrics(high); win["equal_weight_daily"] = metrics(benchmark)
    start,end=ts[0]+1,ts[-1]+8
    win["passive_equal_weight_price_only_hodl"] = {"return":float(np.mean(opens[:,end]/opens[:,start]-1)),"start_index":start,"end_index":end}
    win["cohort_proxy_beta"] = float(np.cov([r["net"] for r in ls],[r["net"] for r in benchmark],ddof=1)[0,1]/np.var([r["net"] for r in benchmark],ddof=1))
    win["cohort_proxy_correlation"] = float(np.corrcoef([r["net"] for r in ls],[r["net"] for r in benchmark])[0,1])
    if name == "validation":
        pd.DataFrame(ls).to_csv(OUT/"WEEKLY_RESULTS.csv",index=False,float_format="%.12g")
(OUT/"RESULTS.json").write_text(json.dumps(results,indent=2,sort_keys=True)+"\n")
print(json.dumps(results["windows"]["validation"]["ls_5bp"],indent=2))
