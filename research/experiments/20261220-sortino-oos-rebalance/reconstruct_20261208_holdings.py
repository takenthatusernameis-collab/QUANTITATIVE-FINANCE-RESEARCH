#!/usr/bin/env python3
"""Reconstruct fixed-hold Sortino positions at a UTC cutoff from the pinned archive."""
from __future__ import annotations
import argparse, csv, json, math, sys
from datetime import datetime, timezone
from pathlib import Path
import numpy as np

HERE=Path(__file__).resolve().parent
BASE_DIR=HERE.parent/"20261218-sortino-spread-matrix"
sys.path.insert(0,str(BASE_DIR))
import sortino_spread_matrix as base

FIRST_EPOCH=1609459200
OOS_START_EPOCH=1735689600
CONFIGS=((39,306),(290,262))
DEFAULT_CUTOFF="2026-12-08"

def date_at(i):
    return datetime.fromtimestamp(FIRST_EPOCH+i*base.DAY_SECONDS,timezone.utc).date().isoformat()

def write_rows(path, rows):
    if not rows: raise ValueError(f"empty output: {path}")
    with path.open("w",newline="",encoding="utf-8") as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)

def reconstruct(archive, outdir, cutoff=DEFAULT_CUTOFF):
    dt=datetime.strptime(cutoff,"%Y-%m-%d").replace(tzinfo=timezone.utc)
    ci=int((dt.timestamp()-FIRST_EPOCH)//base.DAY_SECONDS)
    if date_at(ci)!=cutoff: raise ValueError("cutoff must be an archive UTC daily date")
    symbols,instruments,opens,closes,meta=base.load_archive(archive)
    if ci>=opens.shape[1]: raise ValueError("cutoff after archive end")
    oi=int((OOS_START_EPOCH-FIRST_EPOCH)//base.DAY_SECONDS)
    rets=base._returns(closes,meta["inverse_mask"])
    prefixes=base._prepare_prefixes(rets)
    by_symbol={x["symbol"]:x for x in instruments}
    blocks=[]; daily=[]; active=[]
    for lookback,holding in CONFIGS:
        dates,li_arr,si_arr,lv_arr,sv_arr,ls_arr,ss_arr=base._signal_for_lookback(
            lookback,rets,symbols,base.FIRST_SIGNAL_INDEX,prefixes)
        t=oi; bn=0; cfg=f"{lookback}/{holding}"
        while t+2<opens.shape[1] and t<=ci:
            bn+=1; j=t-base.FIRST_SIGNAL_INDEX
            if int(dates[j])!=t: raise AssertionError("signal index mismatch")
            entry=t+1; exit_open=min(t+holding+1,opens.shape[1]-1)
            li,si=int(li_arr[j]),int(si_arr[j])
            row={"configuration":cfg,"lookback_days":lookback,"holding_days":holding,
                 "block_number":bn,"signal_date_utc":date_at(t),"entry_date_utc":date_at(entry),
                 "scheduled_exit_reselection_open_utc":date_at(exit_open),
                 "signal_uses_close_through_utc":date_at(t)}
            if li<0 or si<0:
                row.update({"lifecycle_status":"NO_VALID_PAIR","active_at_cutoff":False})
                blocks.append(row); t+=holding; continue
            if li==si: raise AssertionError("duplicate long/short symbol")
            lv,sv=float(lv_arr[j]),float(sv_arr[j])
            lp,sp=float(opens[li,entry]),float(opens[si,entry])
            if not all(map(math.isfinite,(lv,sv,lp,sp))) or min(lv,sv,lp,sp)<=0:
                row.update({"lifecycle_status":"INVALID_SIGNAL_OR_ENTRY","active_at_cutoff":False})
                blocks.append(row); t+=holding; continue
            wl,ws=base.inverse_vol_weights(lv,sv)
            lsym,ssym=symbols[li],symbols[si]
            lm,sm=by_symbol[lsym],by_symbol[ssym]
            is_active=entry<=ci<exit_open
            state="ACTIVE_AT_CUTOFF" if is_active else ("SCHEDULED_CLOSED" if exit_open<=ci else "NOT_YET_ENTERED")
            lc,sc=float(closes[li,ci]),float(closes[si,ci])
            mark_ok=entry<=ci and math.isfinite(lc) and math.isfinite(sc) and lc>0 and sc>0
            mark_factor=1+wl*(lc/lp-1)-ws*(sc/sp-1) if mark_ok else None
            row.update({
              "long_symbol":lsym,"long_sortino_score":float(ls_arr[j]),"long_trailing_sample_volatility":lv,
              "long_entry_open":lp,"long_entry_weight":wl,"long_quote_coin":lm.get("quoteCoin"),
              "long_settle_coin":lm.get("settleCoin"),"long_contract_type":"INVERSE" if meta["inverse_mask"][li] else "LINEAR",
              "short_symbol":ssym,"short_sortino_score":float(ss_arr[j]),"short_trailing_sample_volatility":sv,
              "short_entry_open":sp,"short_entry_weight":ws,"short_quote_coin":sm.get("quoteCoin"),
              "short_settle_coin":sm.get("settleCoin"),"short_contract_type":"INVERSE" if meta["inverse_mask"][si] else "LINEAR",
              "entry_gross_weight_sum":wl+ws,"long_normalized_quantity_per_initial_nav":wl/lp,
              "short_normalized_quantity_per_initial_nav":ws/sp,"lifecycle_status":state,"active_at_cutoff":is_active,
              "cutoff_close_long":lc if mark_ok else None,"cutoff_close_short":sc if mark_ok else None,
              "cutoff_close_block_equity_factor":mark_factor,"cutoff_mark_available":mark_ok})
            blocks.append(row)
            if is_active: active.append(row)
            endmark=min(exit_open,ci); prev=1.0
            for d in range(entry,endmark+1):
                opl,ops=float(opens[li,d]),float(opens[si,d])
                if not (math.isfinite(opl) and math.isfinite(ops) and opl>0 and ops>0):
                    daily.append({"configuration":cfg,"block_number":bn,"date_utc":date_at(d),
                      "event":"DATA_GAP_CENSOR","long_symbol":lsym,"short_symbol":ssym})
                    row["lifecycle_status"]="CENSORED_DATA_GAP"; row["active_at_cutoff"]=False
                    break
                factor=1+wl*(opl/lp-1)-ws*(ops/sp-1)
                daily.append({"configuration":cfg,"block_number":bn,"date_utc":date_at(d),
                  "event":"ENTRY_OPEN" if d==entry else ("SCHEDULED_EXIT_OPEN" if d==exit_open else "HOLD_MARK"),
                  "long_symbol":lsym,"short_symbol":ssym,"long_entry_weight":wl,"short_entry_weight":ws,
                  "long_open":opl,"short_open":ops,"long_cumulative_return":opl/lp-1,
                  "short_cumulative_return":ops/sp-1,"block_equity_factor":factor,
                  "daily_strategy_return":factor/prev-1 if d>entry else 0.0})
                prev=factor
            t+=holding
    if len(active)!=len(CONFIGS): raise AssertionError(f"expected 2 active blocks, got {len(active)}")
    if any(abs(x["entry_gross_weight_sum"]-1)>1e-12 for x in active): raise AssertionError("entry weights do not sum to 1")
    if any(x["long_symbol"]==x["short_symbol"] for x in active): raise AssertionError("same contract both legs")
    outdir.mkdir(parents=True,exist_ok=True)
    write_rows(outdir/"HOLDINGS_RECONSTRUCTION_BLOCKS.csv",blocks)
    write_rows(outdir/"HOLDINGS_RECONSTRUCTION_DAILY.csv",daily)
    active_rows=[]
    for x in active:
        active_rows.append({k:x.get(k) for k in (
          "configuration","block_number","signal_date_utc","entry_date_utc","scheduled_exit_reselection_open_utc",
          "long_symbol","long_sortino_score","long_trailing_sample_volatility","long_entry_weight","long_entry_open",
          "short_symbol","short_sortino_score","short_trailing_sample_volatility","short_entry_weight","short_entry_open",
          "cutoff_close_long","cutoff_close_short","cutoff_close_block_equity_factor","cutoff_mark_available")})
    write_rows(outdir/"HOLDINGS_RECONSTRUCTION_ACTIVE.csv",active_rows)
    report={
      "validation":"PASS","cutoff_date_utc":cutoff,"cutoff_interpretation":"active at UTC daily close; strategy lifecycle returns are open-to-open",
      "archive_sha256":meta["archive_sha256"],"archive_end_utc":meta["date_end_utc"],
      "acquisition_run_id":meta.get("acquisition_run_id"),"acquisition_retrieved_at_utc":meta.get("acquisition_retrieved_at_utc"),
      "verified_perpetuals":meta["verified_candle_members"],"oos_signal_start":"2025-01-01",
      "signal_definition":"Highest/lowest per-contract annualized arithmetic zero-target Sortino from exactly L completed close-to-close returns; distinct symbols; alphabetical tie break.",
      "volatility_definition":"Sample standard deviation (ddof=1) of the same L completed close-to-close returns.",
      "sizing_definition":"1.0x initial gross exposure; leg weights proportional to inverse trailing sample volatility; fixed quantities until scheduled expiry.",
      "entry_exit_definition":"Signal at UTC close; enter next UTC open; close/reselect at open H days after entry.",
      "cutoff_mark_definition":"Cutoff daily close is a valuation-only mark, not a change to open-to-open strategy accounting.",
      "costs_funding":"Funding, fees, spread, slippage, impact, margin and liquidation unavailable in pinned OHLC archive; excluded.",
      "active_positions":active_rows,"block_count":len(blocks),"daily_mark_rows":len(daily),
      "outputs":["HOLDINGS_RECONSTRUCTION_BLOCKS.csv","HOLDINGS_RECONSTRUCTION_ACTIVE.csv","HOLDINGS_RECONSTRUCTION_DAILY.csv"]}
    (outdir/"HOLDINGS_RECONSTRUCTION_QA.json").write_text(json.dumps(report,indent=2,sort_keys=True,allow_nan=False)+"\n")
    lines=["# 8 December 2026 holdings reconstruction","",
      f"- Cutoff: {cutoff} UTC daily close; archive ends {meta['date_end_utc']}.",
      f"- Archive SHA-256: {meta['archive_sha256']}; {meta['verified_candle_members']} verified perpetual candle members.",
      "- Signal: trailing completed close-to-close returns; highest Sortino long, lowest short, distinct symbols.",
      "- Sizing: inverse sample-volatility weights; 1.0x initial gross exposure; fixed quantities until scheduled expiry.",
      "- Entry: next UTC daily open. Reselection: scheduled holding-period expiry open. Lifecycle ledger: open-to-open.",
      "- Cutoff close is a separate valuation-only mark. Funding and execution costs are unavailable and excluded.","",
      "| Config | Signal close | Entry open | Next reselection open | Long | Score | Weight | Short | Score | Weight |",
      "|---|---|---|---|---|---:|---:|---|---:|---:|"]
    for x in active_rows:
      lines.append(f"| {x['configuration']} | {x['signal_date_utc']} | {x['entry_date_utc']} | {x['scheduled_exit_reselection_open_utc']} | {x['long_symbol']} | {x['long_sortino_score']:.8g} | {x['long_entry_weight']:.6%} | {x['short_symbol']} | {x['short_sortino_score']:.8g} | {x['short_entry_weight']:.6%} |")
    lines += ["","## Files","","- HOLDINGS_RECONSTRUCTION_BLOCKS.csv: every scheduled OOS block through cutoff, with scores, volatilities, weights and lifecycle state.",
      "- HOLDINGS_RECONSTRUCTION_ACTIVE.csv: active positions at cutoff with entry and cutoff-close marks.",
      "- HOLDINGS_RECONSTRUCTION_DAILY.csv: daily open-to-open marks and strategy return factors.","",
      "## Limitations","","These are synthetic positions implied by the research contract, not exchange account holdings or proof of historical fills. The archive is a current-catalogue survivor cohort, not a historically complete MEXC universe. Fees, funding and execution frictions are excluded.",""]
    (outdir/"HOLDINGS_RECONSTRUCTION.md").write_text("\n".join(lines),encoding="utf-8")
    return report

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--archive",type=Path,required=True)
    p.add_argument("--output-dir",type=Path,default=HERE)
    p.add_argument("--cutoff",default=DEFAULT_CUTOFF)
    a=p.parse_args()
    r=reconstruct(a.archive,a.output_dir,a.cutoff)
    print(json.dumps({"validation":r["validation"],"active_positions":r["active_positions"]},indent=2,allow_nan=False))
if __name__=="__main__": main()
