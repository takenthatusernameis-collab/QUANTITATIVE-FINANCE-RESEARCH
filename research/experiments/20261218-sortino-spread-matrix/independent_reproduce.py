#!/usr/bin/env python3
"""Independent pandas/numpy reconstruction for the winning configurations.

This checker intentionally does not import the primary backtest module. It loads
raw per-contract CSV members, uses date-by-date window calculations (rather than
the primary vectorized prefix-sum implementation), and simulates each selected
holding block with a scalar loop.
"""
from __future__ import annotations
import argparse, csv, gzip, hashlib, io, json, math, zipfile
from pathlib import Path
from datetime import datetime, timezone
from collections import Counter
import numpy as np

EXPECTED = "eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de"
DAY = 86400
FIRST = 366


def load_raw(archive: Path):
    if hashlib.sha256(archive.read_bytes()).hexdigest() != EXPECTED:
        raise ValueError("archive SHA mismatch")
    with zipfile.ZipFile(archive) as z:
        assert z.testzip() is None
        manifest = json.loads(z.read("manifest.json"))
        cat = json.loads(z.read("raw/contract_detail.json"))["data"]
        coverage = {r["symbol"]:r for r in csv.DictReader(io.StringIO(z.read("coverage.csv").decode()))}
        instruments = sorted([r for r in cat if int(r.get("futureType") or 0)==1 and str(r.get("symbol") or "").strip()], key=lambda x:x["symbol"])
        assert len(instruments)==1180 and len(set(x["symbol"] for x in instruments))==1180
        first, last = 1609459200, 1796688000
        n = (last-first)//DAY+1
        symbols=[x["symbol"] for x in instruments]
        opens=np.full((len(symbols),n),np.nan); closes=np.full_like(opens,np.nan)
        inverse=np.zeros(len(symbols),dtype=bool)
        # Independent row-by-row extraction and provenance checks.
        for i,ins in enumerate(instruments):
            s=ins["symbol"]; cov=coverage[s]
            member=f"candles/{s}.csv.gz"
            raw=z.read(member)
            if hashlib.sha256(raw).hexdigest()!=cov["candle_file_sha256"]:
                raise ValueError(f"candle hash mismatch: {s}")
            rows=list(csv.DictReader(io.StringIO(gzip.decompress(raw).decode())))
            if len(rows)!=int(cov["candle_rows"]): raise ValueError(f"row count {s}")
            last_ts=-1
            for row in rows:
                ts=int(row["time"])
                if ts<=last_ts or ts%DAY: raise ValueError(f"timestamp order/alignment {s}")
                last_ts=ts
                j=(ts-first)//DAY
                o,h,l,c=[float(row[k]) for k in ("open","high","low","close")]
                if not all(math.isfinite(v) and v>0 for v in (o,h,l,c)) or l>min(o,c) or h<max(o,c) or l>h:
                    raise ValueError(f"OHLC invalid {s} {ts}")
                opens[i,j]=o; closes[i,j]=c
            inverse[i]=(ins.get("settleCoin")==ins.get("baseCoin") and ins.get("settleCoin") not in ("USDT","USDC","USD1"))
        return symbols,instruments,opens,closes,inverse,manifest


def get_signals_for_config(lookback, returns, symbols):
    ns, nd=returns.shape
    longs=np.full(nd,-1,dtype=int); shorts=np.full(nd,-1,dtype=int)
    lvol=np.full(nd,np.nan); svol=np.full(nd,np.nan)
    lscore=np.full(nd,np.nan); sscore=np.full(nd,np.nan)
    for t in range(FIRST,nd):
        w=returns[:,t-lookback+1:t+1]
        good=np.isfinite(w).all(axis=1)
        if good.sum()<2: continue
        mean=w.mean(axis=1)
        downside=np.sqrt(np.minimum(w,0.0).__pow__(2).sum(axis=1)/lookback)
        score=np.full(ns,np.nan)
        pos=good & (downside==0) & (mean>0)
        zero=good & (downside==0) & (mean==0)
        regular=good & (downside>0)
        score[pos]=np.inf; score[zero]=0.0
        score[regular]=mean[regular]/downside[regular]*math.sqrt(365)
        eligible=np.flatnonzero(np.isfinite(score) | np.isinf(score))
        if len(eligible)<2: continue
        # symbols are already alphabetically sorted; np.argmax/argmin retain first ties.
        li=int(eligible[np.argmax(score[eligible])])
        rem=eligible[eligible!=li]
        si=int(rem[np.argmin(score[rem])])
        vol=np.abs(mean) if lookback==1 else w.std(axis=1,ddof=1)
        if not (math.isfinite(vol[li]) and math.isfinite(vol[si]) and vol[li]>0 and vol[si]>0):
            longs[t]=li; shorts[t]=si; lscore[t]=score[li]; sscore[t]=score[si]
            continue
        longs[t]=li; shorts[t]=si; lvol[t]=vol[li]; svol[t]=vol[si]
        lscore[t]=score[li]; sscore[t]=score[si]
    return longs,shorts,lvol,svol,lscore,sscore


def simulate(holding, lookback, opens, returns, symbols, inverse):
    longs,shorts,lvol,svol,lscore,sscore=get_signals_for_config(lookback,returns,symbols)
    nd=opens.shape[1]
    daily=np.full(nd,np.nan)
    ledger=[]
    t=FIRST
    stopped=False
    while t+2<nd and not stopped:
        j=t; entry=t+1; end=min(t+holding+1,nd-1)
        li=int(longs[j]); si=int(shorts[j])
        base={"signal_date_index":int(t),"entry_date_index":int(entry),"exit_or_mark_date_index":int(end),"holding_days_planned":int(holding),"holding_days_observed":int(end-entry)}
        if li<0 or si<0:
            daily[entry+1:end+1]=0.0; ledger.append({**base,"status":"NO_TWO_ELIGIBLE_CONTRACTS_CASH"}); t+=holding; continue
        vl,vs=float(lvol[j]),float(svol[j])
        if not (math.isfinite(vl) and math.isfinite(vs) and vl>0 and vs>0):
            daily[entry+1:end+1]=0.0; ledger.append({**base,"status":"ZERO_OR_INVALID_SELECTED_VOLATILITY_CASH","long_symbol":symbols[li],"short_symbol":symbols[si]}); t+=holding; continue
        ep_l,ep_s=float(opens[li,entry]),float(opens[si,entry])
        if not (math.isfinite(ep_l) and math.isfinite(ep_s) and ep_l>0 and ep_s>0):
            daily[entry+1:end+1]=0.0; ledger.append({**base,"status":"ENTRY_PRICE_MISSING_CASH_NO_REPLACEMENT","long_symbol":symbols[li],"short_symbol":symbols[si]}); t+=holding; continue
        il,is_=1/vl,1/vs; denom=il+is_; wl,ws=il/denom,is_/denom
        path_l=opens[li,entry:end+1]; path_s=opens[si,entry:end+1]
        good=np.isfinite(path_l)&np.isfinite(path_s)&(path_l>0)&(path_s>0)
        bad=np.flatnonzero(~good); gap=bool(len(bad)); fb=int(bad[0]) if gap else None
        if gap:
            curr_l=path_l[1:fb]; curr_s=path_s[1:fb]; dates=np.arange(entry+1,entry+fb,dtype=int)
        else:
            curr_l=path_l[1:]; curr_s=path_s[1:]; dates=np.arange(entry+1,end+1,dtype=int)
        exhausted=False; block_end_factor=1.0; exit_idx=end; status="OPEN_AT_SAMPLE_END" if end==nd-1 and end<t+holding+1 else "COMPLETE"
        gross_marks=[1.0]; net_marks=[wl-ws]; gross_to_nav=[1.0]
        if len(dates):
            prev_eq=1.0
            for k,day in enumerate(dates):
                cum_l=float(curr_l[k]/ep_l-1); cum_s=float(curr_s[k]/ep_s-1)
                eq=1+wl*cum_l-ws*cum_s
                ratio_l=float(curr_l[k]/ep_l); ratio_s=float(curr_s[k]/ep_s)
                gross_mark=wl*(1.0 if inverse[li] else ratio_l)+ws*(1.0 if inverse[si] else ratio_s)
                net_mark=wl*(1.0 if inverse[li] else ratio_l)-ws*(1.0 if inverse[si] else ratio_s)
                gross_marks.append(gross_mark); net_marks.append(net_mark)
                if eq>0: gross_to_nav.append(gross_mark/eq)
                dret=eq/prev_eq-1.0
                daily[day]=dret
                if eq<=0:
                    daily[day]=-1.0; daily[day+1:]=0.0; exit_idx=int(day); status="NAV_EXHAUSTED"; exhausted=True; stopped=True; block_end_factor=eq; break
                prev_eq=eq; block_end_factor=eq
            if not exhausted and gap:
                status="STOPPED_AT_FIRST_UNMEASURABLE_PRICE_GAP"; exit_idx=int(entry+fb-1); stopped=True
        elif gap:
            status="STOPPED_AT_FIRST_UNMEASURABLE_PRICE_GAP"; exit_idx=int(entry+fb-1); stopped=True
        if not stopped or exhausted:
            # Note: an ended incomplete holding block remains explicitly marked-to-last-open.
            pass
        ledger.append({**base,"exit_or_mark_date_index":exit_idx,"holding_days_observed":max(0,exit_idx-entry),"status":status,
                       "long_symbol":symbols[li],"short_symbol":symbols[si],"long_sortino":float(lscore[j]),"short_sortino":float(sscore[j]),
                       "long_volatility":vl,"short_volatility":vs,"long_weight_at_entry":wl,"short_weight_at_entry":ws,
                       "entry_gross_exposure":wl+ws,"end_equity_factor_within_block":float(block_end_factor),
                       "end_gross_exposure_to_entry_equity":float(gross_marks[-1]),
                       "end_gross_exposure_to_current_equity":float(gross_marks[-1]/block_end_factor) if block_end_factor>0 else None,
                       "end_net_exposure_to_entry_equity":float(net_marks[-1]),
                       "end_net_exposure_to_current_equity":float(net_marks[-1]/block_end_factor) if block_end_factor>0 else None,
                       "max_gross_exposure_to_current_equity":float(max(gross_to_nav))})
        if not stopped: t+=holding
    return daily,ledger


def compare_curve(path, daily, first=FIRST):
    got=list(csv.DictReader(open(path,newline="",encoding="utf-8")))
    expected=[]
    for idx in range(first+2,len(daily)):
        x=daily[idx]
        if math.isfinite(x): expected.append((idx,x))
    actual=[]
    for row in got:
        if row["daily_spread_return"]!="":
            date=datetime.strptime(row["date_utc"],"%Y-%m-%d").replace(tzinfo=timezone.utc)
            idx=int(date.timestamp()-1609459200)//DAY
            actual.append((idx,float(row["daily_spread_return"])))
    if len(actual)!=len(expected): raise AssertionError(f"curve count mismatch {len(actual)} {len(expected)}")
    differences=[abs(a[1]-e[1]) for a,e in zip(actual,expected)]
    maxdiff=max(differences,default=0.0)
    max_relative=max((d/max(1.0,abs(e[1])) for d,e in zip(differences,expected)),default=0.0)
    if any(a[0]!=e[0] for a,e in zip(actual,expected)): raise AssertionError("curve dates mismatch")
    # Near-zero within-block NAV makes the next daily percentage return highly
    # ill-conditioned: tiny independent floating-point differences in the
    # preceding NAV are amplified by division. Use a scale-aware tolerance,
    # while still reporting the absolute discrepancy for transparency.
    if max_relative>1e-10: raise AssertionError(f"relative daily return mismatch {max_relative} (absolute {maxdiff})")
    return {"observations":len(expected),"max_abs_daily_return_difference":maxdiff,
            "max_relative_daily_return_difference":max_relative,
            "comparison_tolerance":"relative error <= 1e-10 after scaling by max(1, abs(expected return))"}


def main():
    ap=argparse.ArgumentParser(); ap.add_argument("--archive",type=Path,required=True); ap.add_argument("--results-dir",type=Path,required=True); args=ap.parse_args()
    root=args.results_dir; summary=json.loads((root/"RESULTS.json").read_text())
    symbols,instruments,opens,closes,inverse,manifest=load_raw(args.archive)
    returns=np.full_like(closes,np.nan); returns[:,1:]=closes[:,1:]/closes[:,:-1]-1.0
    report={"independent_reproduction":"PASS","archive_sha256":EXPECTED,"verified_perpetuals":len(symbols),"checks":{}}
    configurations = [
        ("best", "BEST_EQUITY_CURVE.csv", "BEST_REBALANCE_LEDGER.csv", summary.get("best")),
        ("best_full_coverage", "BEST_FULL_COVERAGE_EQUITY_CURVE.csv", "BEST_FULL_COVERAGE_REBALANCE_LEDGER.csv", summary.get("best_full_coverage")),
        ("top_all_defined_sortino", "BEST_RAW_SORTINO_EQUITY_CURVE.csv", "BEST_RAW_SORTINO_REBALANCE_LEDGER.csv", summary.get("top_all_defined_sortino")),
    ]
    seen = set()
    for key,curve_file,ledger_file,cfg in configurations:
        if not cfg: continue
        identity=(int(cfg["lookback_days"]),int(cfg["holding_period_days"]))
        # Avoid redundant work when the best eligible and best full-coverage rows coincide.
        if (key,identity) in seen: continue
        seen.add((key,identity))
        daily,ledger=simulate(int(cfg["holding_period_days"]),int(cfg["lookback_days"]),opens,returns,symbols,inverse)
        curve_check=compare_curve(root/curve_file,daily)
        ledger_rows=list(csv.DictReader(open(root/ledger_file,newline="",encoding="utf-8")))
        if len(ledger_rows)!=len(ledger): raise AssertionError(f"{key} ledger row mismatch")
        for i,(a,b) in enumerate(zip(ledger_rows,ledger)):
            for k in ("signal_date_index","entry_date_index","exit_or_mark_date_index","status","long_symbol","short_symbol"):
                if str(a.get(k,""))!=str(b.get(k,"")): raise AssertionError(f"{key} ledger mismatch row {i} field {k}: {a.get(k)} vs {b.get(k)}")
            for k in ("long_weight_at_entry","short_weight_at_entry","long_sortino","short_sortino","end_equity_factor_within_block",
                      "end_gross_exposure_to_entry_equity","end_gross_exposure_to_current_equity",
                      "end_net_exposure_to_entry_equity","end_net_exposure_to_current_equity",
                      "max_gross_exposure_to_current_equity"):
                if k in a and a[k] not in ("",None):
                    delta=abs(float(a[k])-float(b[k]))
                    scale=max(1.0,abs(float(b[k])))
                    if delta>1e-10*scale:
                        raise AssertionError(f"{key} ledger numeric mismatch row {i} {k}: abs={delta}, relative={delta/scale}")
        report["checks"][key]={**curve_check,"ledger_rows":len(ledger_rows),"ledger_reproduction":"PASS",
                               "evidence_eligible": key != "top_all_defined_sortino" or cfg.get("status") != "INSUFFICIENT_HISTORY_OR_COVERAGE"}
    out=root/"INDEPENDENT_REPRODUCTION.json"; out.write_text(json.dumps(report,indent=2,sort_keys=True)+"\n")
    print(json.dumps(report,indent=2))

if __name__=="__main__": main()
