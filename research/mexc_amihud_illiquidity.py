from __future__ import annotations

import hashlib
import json
import os
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd

ART = Path(os.environ.get("MEXC_ARTIFACT_ZIP", "/mnt/data/mexc-recovery-16097339015.zip"))
ROOT = Path(os.environ.get("MEXC_RECOVERY_DIR", "/tmp/mexc-amihud"))
OUT = Path(os.environ.get("MEXC_OUTPUT_DIR", "/tmp/amihud-output"))
EXPECTED_ART = "901008ea4d4e35297e21903bb3d958c39d0269be9aa21f72300cba685d152ef6"
EXPECTED_COV = "e797a7f7fc9771ead9ab5e5cb99683d51f6cfa4af153da2c25b6f3cffbe2664f"
EXPECTED_SYMBOL = "79cf56bd20e48e99a48d34aa091769205cc78d4f531b975edb1740bf6c0ae9f0"
EXPECTED_CATALOGUE_MANIFEST = "343faa6e4f5cc1f534f2bcf686ed3f4bbed4e380fa0c0c4a12aaa4b7ef26fae0"
EXPECTED_RAW_CONTRACT = "53ad457038f46ef703fd1dbcb0f327ac342645cd59233d839ae688c29b257f51"
EXPECTED_CATALOGUE_SNAPSHOT = "8b6aee4664dcf624119e179942233de3975dad40b55e62af5b0784a22c17ac50"
START = pd.Timestamp("2024-12-07", tz="UTC")
CAL = pd.date_range(START, periods=731, freq="D")
DEV, VAL = 438, 584
FEE = 8.0


def load_inputs():
    assert hashlib.sha256(ART.read_bytes()).hexdigest() == EXPECTED_ART
    ROOT.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(ART) as z:
        names = z.namelist()
        assert len(names) == len(set(names))
        for name in names:
            p = Path(name)
            assert not p.is_absolute() and ".." not in p.parts
        assert z.testzip() is None
        z.extractall(ROOT)

    cov_path = ROOT / "coverage.csv"
    assert hashlib.sha256(cov_path.read_bytes()).hexdigest() == EXPECTED_COV
    cov = pd.read_csv(cov_path)

    manifest_path = ROOT / "catalogue_snapshot_manifest.json"
    raw_contract_path = ROOT / "raw" / "contract_detail.json"
    snapshot_path = ROOT / "catalogue_snapshot.jsonl.gz"
    assert hashlib.sha256(manifest_path.read_bytes()).hexdigest() == EXPECTED_CATALOGUE_MANIFEST
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    assert hashlib.sha256(raw_contract_path.read_bytes()).hexdigest() == EXPECTED_RAW_CONTRACT
    assert hashlib.sha256(snapshot_path.read_bytes()).hexdigest() == EXPECTED_CATALOGUE_SNAPSHOT
    assert manifest["raw_files"]["contract_detail"]["sha256"] == EXPECTED_RAW_CONTRACT
    assert manifest["snapshot_file"]["sha256"] == EXPECTED_CATALOGUE_SNAPSHOT
    raw_contracts = json.loads(raw_contract_path.read_text(encoding="utf-8"))["data"]
    raw_map = {r["symbol"]: r for r in raw_contracts}
    assert len(raw_contracts) == 1184 and len(raw_map) == 1184
    cat = pd.read_json(snapshot_path, lines=True, compression="gzip")
    snapshot_map = {r["symbol"]: r["raw_fields"] for r in cat[cat.record_type.eq("instrument")].to_dict("records")}
    assert len(snapshot_map) == 1184
    for sym, raw_row in raw_map.items():
        snap_row = snapshot_map[sym]
        for field in ("symbol", "baseCoin", "quoteCoin", "settleCoin", "futureType"):
            assert snap_row[field] == raw_row[field], (sym, field)
        assert abs(float(snap_row["contractSize"]) - float(raw_row["contractSize"])) <= 1e-12, sym

    c = cov[(cov.symbol.str.endswith("_USDT")) & (~cov.symbol.str.contains("STOCK"))].copy()
    c = c[c.candle_source_status.isin(["COMPLETED", "REUSED_VALIDATED"])]
    c = c[(c.candle_rows >= 730) & (c.candle_missing_internal_days == 0) & (c.candle_last_utc == "2026-12-07T00:00:00Z")]
    c = c[c.funding_source_status.isin(["COMPLETED", "REUSED_VALIDATED"])]
    c = c[(c.funding_count_reconciliation == "PASS") & (c.funding_duplicate_rows == 0) & (c.funding_rows == c.funding_total_count_reported)]
    span = (pd.to_datetime(c.funding_last_settle_utc) - pd.to_datetime(c.funding_first_settle_utc)).dt.total_seconds()
    c = c[span >= 31536000]
    c = c[pd.to_datetime(c.funding_last_settle_utc) >= pd.Timestamp("2026-12-06T00:00:00Z")]
    symbols = sorted(c.symbol.tolist())
    assert len(symbols) == 256
    assert hashlib.sha256(("\n".join(symbols) + "\n").encode()).hexdigest() == EXPECTED_SYMBOL

    opens = np.empty((731, 256))
    closes = np.empty_like(opens)
    amounts = np.empty_like(opens)
    funding_events = []
    candle_rows = funding_rows = 0
    amount_vwap_ratios = []
    outlier_rows = []
    epoch = (CAL.view("int64") // 10**9).astype("int64")
    lo_epoch, hi_epoch = int(epoch[0]), int(epoch[-1])

    for j, sym in enumerate(symbols):
        rows = cat[(cat.record_type == "instrument") & cat.symbol.eq(sym)]
        assert len(rows) == 1
        raw = rows.iloc[0].raw_fields
        assert raw["symbol"] == sym and raw["futureType"] == 1
        assert raw["quoteCoin"] == "USDT" and raw["settleCoin"] == "USDT"
        size = float(raw["contractSize"])
        assert np.isfinite(size) and size > 0

        row = c.loc[c.symbol.eq(sym)].iloc[0]
        candle_path = ROOT / row.candle_file
        funding_path = ROOT / row.funding_file
        assert hashlib.sha256(candle_path.read_bytes()).hexdigest() == row.candle_file_sha256
        d = pd.read_csv(candle_path, compression="gzip")
        d = d[(d.time >= lo_epoch) & (d.time <= hi_epoch)].set_index("time").reindex(epoch)
        assert len(d) == 731
        assert d[["open", "high", "low", "close", "vol", "amount"]].notna().all().all()
        vals = d[["open", "high", "low", "close", "vol", "amount"]].to_numpy(float)
        assert np.isfinite(vals).all() and (vals > 0).all()
        assert (d.low <= d[["open", "close"]].min(axis=1)).all()
        assert (d.high >= d[["open", "close"]].max(axis=1)).all()

        implied_vwap = d.amount.to_numpy(float) / (d.vol.to_numpy(float) * size)
        assert (implied_vwap >= d.low.to_numpy(float) * (1 - 1e-8)).all()
        assert (implied_vwap <= d.high.to_numpy(float) * (1 + 1e-8)).all()
        ratio = d.amount.to_numpy(float) / (d.vol.to_numpy(float) * size * d.close.to_numpy(float))
        amount_vwap_ratios.extend(ratio.tolist())
        for k in np.flatnonzero(np.abs(ratio - 1) > 0.20):
            outlier_rows.append((sym, int(epoch[k]), float(ratio[k])))

        opens[:, j] = d.open.to_numpy(float)
        closes[:, j] = d.close.to_numpy(float)
        amounts[:, j] = d.amount.to_numpy(float)
        candle_rows += len(d)

        f = pd.read_csv(funding_path, compression="gzip")
        assert hashlib.sha256(funding_path.read_bytes()).hexdigest() == row.funding_file_sha256
        assert f.settle_time_ms.is_monotonic_increasing and f.settle_time_ms.is_unique
        assert np.isfinite(f.funding_rate.to_numpy(float)).all()
        funding_rows += len(f)
        ts = f.settle_time_ms.to_numpy("int64")
        rates = f.funding_rate.to_numpy(float)
        lo_ms = int(CAL[0].value // 10**6)
        hi_ms = int((CAL[-1] + pd.Timedelta(days=1)).value // 10**6)
        mask = (ts >= lo_ms) & (ts < hi_ms)
        funding_events.append((ts[mask], rates[mask]))

    assert candle_rows == 256 * 731
    returns = np.full_like(closes, np.nan)
    returns[1:] = closes[1:] / closes[:-1] - 1.0
    illiq = np.abs(returns) / amounts
    assert np.isfinite(illiq[1:]).all() and (amounts[1:] > 0).all()

    counts = {
        "symbols": 256,
        "bars_per_symbol": 731,
        "total_symbol_bars": candle_rows,
        "funding_rows": funding_rows,
        "contract_sizes": len({float(x.raw_fields["contractSize"]) for _, x in cat[cat.record_type.eq("instrument") & cat.symbol.isin(symbols)].iterrows()}),
        "catalogue_manifest_sha256": EXPECTED_CATALOGUE_MANIFEST,
        "raw_contract_detail_sha256": EXPECTED_RAW_CONTRACT,
        "catalogue_snapshot_sha256": EXPECTED_CATALOGUE_SNAPSHOT,
        "source_acceptance": "NOT_ESTABLISHED",
        "historical_universe_acceptance": "NOT_ESTABLISHED",
    }
    return symbols, opens, closes, amounts, illiq, funding_events, np.asarray(amount_vwap_ratios), outlier_rows, counts


def signal(illiq, t):
    x = illiq[t - 29:t + 1]
    if x.shape != (30, 256) or not np.isfinite(x).all():
        raise ValueError("signal window must contain 30 finite completed observations for all 256 symbols")
    return x.mean(axis=0)


def weights_from_signal(sig, symbols, kind):
    order = sorted(range(len(symbols)), key=lambda j: (float(sig[j]), symbols[j]))
    w = np.zeros(len(symbols))
    low, high = order[:64], order[-64:]
    if kind in ("LS", "LONG"):
        w[high] = 1 / 64
    if kind in ("LS", "SHORT"):
        w[low] = -1 / 64
    if kind == "EQ":
        w[:] = 1 / 256
    return w


def funding_pnl(w, opens, events, entry, exit_):
    lo = int(CAL[entry].value // 10**6)
    hi = int(CAL[exit_].value // 10**6)
    total = 0.0
    for j, (ts, rates) in enumerate(events):
        mask = (ts > lo) & (ts < hi)
        if np.any(mask):
            day = ((ts[mask] // 86400000) - (lo // 86400000)).astype(int) + entry
            total += float(np.sum(-w[j] * rates[mask] * opens[day, j] / opens[entry, j]))
    return total


def metrics(recs):
    x = np.asarray([r["net"] for r in recs], dtype=float)
    n = len(x)
    eq = np.r_[0.0, np.cumsum(x)]
    dd = eq - np.maximum.accumulate(eq)
    sd = x.std(ddof=1)
    import statsmodels.api as sm
    fit = sm.OLS(x, np.ones((n, 1))).fit(cov_type="HAC", cov_kwds={"maxlags": 2})
    rng = np.random.default_rng(20261210)
    starts = rng.integers(0, n, size=(5000, (n + 1) // 2))
    idx = np.empty((5000, ((n + 1) // 2) * 2), dtype=int)
    idx[:, 0::2] = starts
    idx[:, 1::2] = (starts + 1) % n
    return {
        "n": n,
        "net_cumulative": float(x.sum()),
        "annualized_arithmetic_mean": float(x.mean() * 365 / 7),
        "annualized_volatility": float(sd * np.sqrt(365 / 7)),
        "weekly_sharpe": float(x.mean() / sd * np.sqrt(365 / 7)) if sd else None,
        "max_drawdown_additive": float(dd.min()),
        "weekly_win_rate": float((x > 0).mean()),
        "hac_lag2_p_two_sided": float(fit.pvalues[0]),
        "hac_mean_ci95_weekly": fit.conf_int()[0].tolist(),
        "circular_block2_5000_seed20261210_ci95_weekly_mean": np.quantile(x[idx[:, :n]].mean(axis=1), [.025, .975]).tolist(),
        "gross_exposure_mean": float(np.mean([r["gross_exposure"] for r in recs])),
        "net_exposure_mean": float(np.mean([r["net_exposure"] for r in recs])),
        "turnover_total_incl_close": float(sum(r["turnover"] + r.get("close_turnover", 0) for r in recs)),
        "fees_total": float(sum(r["fee"] + r.get("close_fee", 0) for r in recs)),
        "slippage_total": float(sum(r["slippage"] + r.get("close_slippage", 0) for r in recs)),
        "price_total": float(sum(r.get("price_gross", 0.0) for r in recs)),
        "long_price_total": float(sum(r.get("long_price", 0.0) for r in recs)),
        "short_price_total": float(sum(r.get("short_price", 0.0) for r in recs)),
        "funding_total": float(sum(r.get("funding", 0.0) for r in recs)) if all(r.get("funding") is not None for r in recs) else None,
        "funding_long_total": float(sum(r.get("funding_long", 0.0) for r in recs)) if all(r.get("funding_long") is not None for r in recs) else None,
        "funding_short_total": float(sum(r.get("funding_short", 0.0) for r in recs)) if all(r.get("funding_short") is not None for r in recs) else None,
        "mean_long_count": float(np.mean([r.get("long_count", 0) for r in recs])),
        "mean_short_count": float(np.mean([r.get("short_count", 0) for r in recs])),
        "max_single_name_weight": float(max(max(r.get("long_weight_max", 0), r.get("short_weight_abs_max", 0)) for r in recs)),
        "long_fees_total": float(sum(r.get("fee_long", 0) + r.get("close_fee_long", 0) for r in recs)),
        "short_fees_total": float(sum(r.get("fee_short", 0) + r.get("close_fee_short", 0) for r in recs)),
        "long_slippage_total": float(sum(r.get("slippage_long", 0) + r.get("close_slippage_long", 0) for r in recs)),
        "short_slippage_total": float(sum(r.get("slippage_short", 0) + r.get("close_slippage_short", 0) for r in recs)),
    }


def run_portfolio(kind, idx, symbols, opens, illiq, events, slip, include_funding=True):
    prev = np.zeros(256)
    prev_open = None
    rec = []
    for t in idx:
        sig = signal(illiq, t)
        w = weights_from_signal(sig, symbols, kind)
        en, ex = t + 1, t + 8
        assert ex < (DEV if idx[-1] < DEV else VAL)
        drift = np.zeros(256) if prev_open is None else prev * (opens[en] / opens[prev_open])
        turnover = float(np.abs(w - drift).sum())
        long_turn = float(np.abs(np.maximum(w, 0) - np.maximum(drift, 0)).sum())
        short_turn = float(np.abs(np.minimum(w, 0) - np.minimum(drift, 0)).sum())
        fee_long, fee_short = long_turn * FEE / 10000, short_turn * FEE / 10000
        slip_long, slip_short = long_turn * slip / 10000, short_turn * slip / 10000
        fee, slippage = fee_long + fee_short, slip_long + slip_short
        ret = opens[ex] / opens[en] - 1
        long_w, short_w = np.maximum(w, 0), np.minimum(w, 0)
        long_price, short_price = float(long_w @ ret), float(short_w @ ret)
        fund_long = funding_pnl(long_w, opens, events, en, ex) if include_funding else None
        fund_short = funding_pnl(short_w, opens, events, en, ex) if include_funding else None
        funding = fund_long + fund_short if include_funding else None
        rec.append({
            "signal_date": str(CAL[t].date()), "entry_date": str(CAL[en].date()), "exit_date": str(CAL[ex].date()),
            "price_gross": long_price + short_price, "long_price": long_price, "short_price": short_price,
            "funding": funding, "funding_long": fund_long, "funding_short": fund_short,
            "funding_included": include_funding,
            "turnover": turnover, "long_turnover": long_turn, "short_turnover": short_turn,
            "fee": fee, "fee_long": fee_long, "fee_short": fee_short,
            "slippage": slippage, "slippage_long": slip_long, "slippage_short": slip_short,
            "net": long_price + short_price + (funding if funding is not None else 0.0) - fee - slippage,
            "gross_exposure": float(np.abs(w).sum()), "net_exposure": float(w.sum()),
            "long_count": int((w > 0).sum()), "short_count": int((w < 0).sum()),
            "long_weight_max": float(long_w.max()),
            "short_weight_abs_max": float(abs(short_w.min())) if (short_w < 0).any() else 0.0,
        })
        prev, prev_open = w, en

    drift = prev * (opens[idx[-1] + 8] / opens[prev_open])
    close_long = float(np.maximum(drift, 0).sum())
    close_short = float(abs(np.minimum(drift, 0)).sum())
    close_turn = close_long + close_short
    rec[-1]["close_turnover"] = close_turn
    rec[-1]["close_turnover_long"] = close_long
    rec[-1]["close_turnover_short"] = close_short
    rec[-1]["close_fee_long"] = close_long * FEE / 10000
    rec[-1]["close_fee_short"] = close_short * FEE / 10000
    rec[-1]["close_slippage_long"] = close_long * slip / 10000
    rec[-1]["close_slippage_short"] = close_short * slip / 10000
    rec[-1]["close_fee"] = rec[-1]["close_fee_long"] + rec[-1]["close_fee_short"]
    rec[-1]["close_slippage"] = rec[-1]["close_slippage_long"] + rec[-1]["close_slippage_short"]
    rec[-1]["net"] -= rec[-1]["close_fee"] + rec[-1]["close_slippage"]
    return rec


def run_hodl(opens, idx, slip):
    first, last = idx[0] + 1, idx[-1] + 8
    gross = float(np.mean(opens[last] / opens[first] - 1))
    terminal = float(np.mean(opens[last] / opens[first]))
    turnover = 1.0 + terminal
    cost = turnover * (FEE + slip) / 10000
    return {
        "period_days": int(last - first), "gross_price_return": gross, "net_return": gross - cost,
        "initial_turnover": 1.0, "terminal_turnover": terminal, "total_turnover": turnover,
        "fee": turnover * FEE / 10000, "slippage": turnover * slip / 10000, "funding": 0.0,
    }


def main():
    symbols, opens, closes, amounts, illiq, events, ratios, outliers, counts = load_inputs()
    dev = [t for t in range(30, DEV) if t + 8 < DEV and (t - 30) % 7 == 0]
    dev_funded = [t for t in dev if t >= 191]
    val = [t for t in range(30, VAL) if t >= DEV and t + 8 < VAL and (t - 30) % 7 == 0]
    assert (len(dev), len(dev_funded), len(val)) == (58, 35, 19)

    results, weekly, hodl = {}, [], {}
    for split, idx, include_funding in [
        ("development", dev, False),
        ("development_fully_funded", dev_funded, True),
        ("validation_exploratory", val, True),
    ]:
        for kind in ["LS", "LONG", "SHORT", "EQ"]:
            for slip in [0, 2.5, 5, 10]:
                rec = run_portfolio(kind, idx, symbols, opens, illiq, events, slip, include_funding=include_funding)
                if slip == 5 or (kind == "LS" and split in ("development_fully_funded", "validation_exploratory")):
                    results[f"{kind}_{split}_{slip:g}bps"] = metrics(rec)
                if slip == 5 and kind == "LS" and split == "validation_exploratory":
                    weekly.extend([{"portfolio": kind, "split": split, **r} for r in rec])
        hodl[f"{split}_5bps"] = run_hodl(opens, idx, 5)

    OUT.mkdir(parents=True, exist_ok=True)
    outlier_df = pd.DataFrame(outliers, columns=["symbol", "time_utc_seconds", "amount_over_vol_contract_size_close"])
    outlier_df["date_utc"] = pd.to_datetime(outlier_df.time_utc_seconds, unit="s", utc=True).dt.strftime("%Y-%m-%d")
    outlier_df = outlier_df[["symbol", "date_utc", "time_utc_seconds", "amount_over_vol_contract_size_close"]]
    outlier_df.to_csv(OUT / "AMOUNT_CLOSE_RATIO_OUTLIERS.csv", index=False, float_format="%.12f")
    weekly_df = pd.DataFrame(weekly)
    weekly_df.to_csv(OUT / "WEEKLY_RESULTS.csv", index=False, float_format="%.12f")

    report_keys = [
        "n", "net_cumulative", "annualized_arithmetic_mean", "annualized_volatility",
        "weekly_sharpe", "max_drawdown_additive", "weekly_win_rate", "hac_lag2_p_two_sided",
        "hac_mean_ci95_weekly", "circular_block2_5000_seed20261210_ci95_weekly_mean",
        "price_total", "long_price_total", "short_price_total", "funding_total",
        "funding_long_total", "funding_short_total", "fees_total", "slippage_total",
        "turnover_total_incl_close", "gross_exposure_mean", "net_exposure_mean",
        "mean_long_count", "mean_short_count", "max_single_name_weight",
        "long_fees_total", "short_fees_total", "long_slippage_total", "short_slippage_total",
    ]
    selected_result_keys = [
        "LS_development_5bps", "LS_development_fully_funded_5bps", "LS_validation_exploratory_5bps",
        "LONG_development_fully_funded_5bps", "SHORT_development_fully_funded_5bps",
        "LONG_validation_exploratory_5bps", "SHORT_validation_exploratory_5bps",
        "EQ_development_fully_funded_5bps", "EQ_validation_exploratory_5bps",
    ]
    reported_results = {k: {kk: vv for kk, vv in row.items() if kk in report_keys} for k, row in results.items() if k in selected_result_keys}
    reported_hodl = {"validation_exploratory_5bps": hodl["validation_exploratory_5bps"]}
    cost_sensitivity = {
        k: row["net_cumulative"] for k, row in results.items()
        if k.startswith("LS_") and ("development_fully_funded" in k or "validation_exploratory" in k)
    }
    payload = {
        "task_id": "MEXC-AMIHUD-LIQUIDITY-PREMIUM-2026-12-10",
        "input": counts,
        "source_gate": {
            "status": "PASS_WITH_DOCUMENTATION_LIMITATION",
            "artifact_sha256": EXPECTED_ART, "coverage_sha256": EXPECTED_COV, "symbol_sha256": EXPECTED_SYMBOL,
            "catalogue_manifest_sha256": EXPECTED_CATALOGUE_MANIFEST,
            "raw_contract_detail_sha256": EXPECTED_RAW_CONTRACT,
            "catalogue_snapshot_sha256": EXPECTED_CATALOGUE_SNAPSHOT,
            "amount_over_vol_contract_size_close": {
                "median": float(np.median(ratios)), "mean": float(np.mean(ratios)),
                "p01": float(np.quantile(ratios, .01)), "p99": float(np.quantile(ratios, .99)),
                "min": float(np.min(ratios)), "max": float(np.max(ratios)),
            },
            "implied_vwap_inside_ohlc_rows": len(ratios),
            "unit_inconsistent_rows": 0,
            "close_relative_outlier_rows_over_20pct": len(outliers),
            "outlier_threshold_abs_ratio_deviation": 0.20,
        },
        "method": {
            "lookback_days": 30, "signal": "mean(abs(close-to-close return)/quote amount)",
            "long": "highest ILLIQ 64", "short": "lowest ILLIQ 64",
            "entry": "next open", "exit": "open t+8", "holding_intervals": 7,
            "gross_exposure": 2, "fee_bps_per_side": 8, "slippage_bps_per_side": [0, 2.5, 5, 10],
            "funding": "settlement cashflows strictly inside holding interval; daily-open notional proxy",
            "development_signals": 58, "fully_funded_development_signals": 35,
            "funding_incomplete_development_signals": 23,
            "full_development_funding": "excluded; price-and-cost-only, not assumed zero",
            "validation_signals": 19, "validation_is_pristine_oos": False,
            "final_147_bars_used_for_outcomes": False,
            "bootstrap": {"type": "circular block", "block_length": 2, "replicates": 5000, "seed": 20261210},
            "hac_lag": 2,
        },
        "results": reported_results,\n        "cost_sensitivity_net_cumulative": cost_sensitivity,
        "passive_equal_weight_hodl_price_only": reported_hodl,
        "limitations": [
            "current-catalogue survivor cohort, not a historically accepted MEXC universe",
            "Futures REST K-line response table omits explicit amount denomination; quote-notional interpretation supported by official amount/volume semantics plus complete contractSize/OHLC dimensional reconciliation",
            "funding publication availability unknown",
            "daily-open notional funding proxy",
            "8bp fee and slippage assumptions are not observed historical fills",
            "no order-book depth, spread, market impact, borrow or short-availability data",
            "validation sample previously exposed by prior repository research; exploratory only",
            "additive initial-NAV accounting is not an executable account simulation",
        ],
        "code_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "tests_sha256": hashlib.sha256(Path(os.environ.get("MEXC_TEST_PATH", str(Path(__file__).resolve().parents[1] / "tests" / "test_mexc_amihud_illiquidity.py"))).read_bytes()).hexdigest(),
        "weekly_results_sha256": hashlib.sha256((OUT / "WEEKLY_RESULTS.csv").read_bytes()).hexdigest(),
        "outlier_csv_sha256": hashlib.sha256((OUT / "AMOUNT_CLOSE_RATIO_OUTLIERS.csv").read_bytes()).hexdigest(),
        "decision": "INCONCLUSIVE_NOT_ADVANCED",
    }
    (OUT / "RESULTS.json").write_text(json.dumps(payload, separators=(",", ":"), allow_nan=False) + "\n", encoding="utf-8")
    print(json.dumps({
        "counts": counts,
        "development": results["LS_development_5bps"],
        "development_fully_funded": results["LS_development_fully_funded_5bps"],
        "validation": results["LS_validation_exploratory_5bps"],
        "benchmark": hodl["validation_exploratory_5bps"],
    }, indent=2))


if __name__ == "__main__":
    main()
