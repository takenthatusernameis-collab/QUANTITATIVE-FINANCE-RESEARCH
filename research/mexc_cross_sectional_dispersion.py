#!/usr/bin/env python3
"""Offline MEXC cross-sectional dispersion / forward market RV3 diagnostic."""
from __future__ import annotations
import argparse, csv, datetime as dt, hashlib, json, math, random, statistics
from pathlib import Path
from typing import Any
from mexc_strategy_universe import DEFAULT_DATA, load_panels
ROOT = Path(__file__).resolve().parents[1]
STUDY_DIR = ROOT / "research/experiments/20261208-cross-sectional-dispersion-forward-market-rv3"
PREREG_PATH = STUDY_DIR / "PREREGISTRATION.json"
EXPECTED_SYMBOLS, EXPECTED_DAYS = 256, 731
FIRST_SIGNAL_INDEX, SIGNAL_STEP, TARGET_HORIZON = 66, 3, 3
PRIOR_WINDOW, STANDARDIZATION_WINDOW = 5, 60
DEVELOPMENT_FRACTION = 0.70
BOOTSTRAP_BLOCK_EVENTS, BOOTSTRAP_REPLICATIONS, BOOTSTRAP_SEED = 5, 2000, 20261211
RANK_TOLERANCE, SECONDS_PER_DAY = 1e-10, 86400

def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""): digest.update(chunk)
    return digest.hexdigest()

def utc_text(timestamp: int) -> str:
    return dt.datetime.fromtimestamp(timestamp, tz=dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

def align_common_calendar(candles, symbols):
    if len(symbols) != EXPECTED_SYMBOLS or len(set(symbols)) != EXPECTED_SYMBOLS: raise ValueError("expected exactly 256 unique cohort symbols")
    if set(candles) != set(symbols): raise ValueError("candle membership differs from frozen cohort")
    start=max(candles[s][0]["time"] for s in symbols); end=min(candles[s][-1]["time"] for s in symbols)
    calendar=list(range(start,end+SECONDS_PER_DAY,SECONDS_PER_DAY)); aligned={}
    for symbol in symbols:
        by_time={row["time"]:row for row in candles[symbol]}
        missing=[ts for ts in calendar if ts not in by_time]
        if missing: raise ValueError(f"{symbol} missing common daily bar {utc_text(missing[0])}")
        aligned[symbol]=[by_time[ts] for ts in calendar]
    if len(calendar)!=EXPECTED_DAYS: raise ValueError(f"expected 731 common daily bars, got {len(calendar)}")
    if utc_text(calendar[0])!="2024-12-07T00:00:00Z" or utc_text(calendar[-1])!="2026-12-07T00:00:00Z": raise ValueError("unexpected common daily calendar bounds")
    return calendar,aligned

def cohort_series(aligned,symbols,n):
    if len(symbols)!=EXPECTED_SYMBOLS or len(set(symbols))!=EXPECTED_SYMBOLS or set(aligned)!=set(symbols): raise ValueError("incomplete or mismatched 256-symbol cohort")
    returns={}
    for symbol in symbols:
        bars=aligned[symbol]; values=[None]
        for t in range(1,n):
            prior,current=bars[t-1]["close"],bars[t]["close"]
            if not all(math.isfinite(x) and x>0 for x in (prior,current)): raise ValueError(f"invalid close for {symbol} at index {t}")
            value=math.log(current/prior)
            if not math.isfinite(value): raise ValueError(f"non-finite return for {symbol} at index {t}")
            values.append(value)
        returns[symbol]=values
    dispersion=[None]; cohort_return=[None]
    for t in range(1,n):
        row=[returns[s][t] for s in symbols]
        if len(row)!=EXPECTED_SYMBOLS or any(v is None or not math.isfinite(v) for v in row): raise ValueError(f"incomplete cohort at index {t}")
        mean=statistics.mean(row); dispersion.append(math.sqrt(sum((v-mean)**2 for v in row)/EXPECTED_SYMBOLS)); cohort_return.append(mean)
    momentum=[None]*n; volatility=[None]*n
    for t in range(PRIOR_WINDOW,n):
        window=cohort_return[t-PRIOR_WINDOW:t]
        if any(v is None for v in window): continue
        vals=[float(v) for v in window]; momentum[t]=sum(vals); volatility[t]=math.sqrt(sum(v*v for v in vals))
    return dispersion,cohort_return,momentum,volatility

def zscore_from_prior(values,index):
    if index<STANDARDIZATION_WINDOW: raise ValueError("insufficient prior standardization history")
    history=values[index-STANDARDIZATION_WINDOW:index]
    if len(history)!=STANDARDIZATION_WINDOW or any(v is None for v in history): raise ValueError("prior standardization window unavailable")
    numeric=[float(v) for v in history]
    if not all(math.isfinite(v) for v in numeric): raise ValueError("non-finite prior standardization value")
    mean=statistics.mean(numeric); sd=math.sqrt(sum((v-mean)**2 for v in numeric)/len(numeric))
    current=values[index]
    if current is None or not math.isfinite(float(current)): raise ValueError("current predictor unavailable")
    if not math.isfinite(sd) or sd<=0: raise ValueError("prior standardization window has zero or invalid variance")
    return (float(current)-mean)/sd

def scheduled_indices(calendar_length):
    if calendar_length!=EXPECTED_DAYS: raise ValueError("unexpected calendar length")
    return list(range(FIRST_SIGNAL_INDEX,calendar_length-TARGET_HORIZON,SIGNAL_STEP))

def build_events(calendar,dispersion,cohort_return,momentum,volatility):
    events=[]
    for number,t in enumerate(scheduled_indices(len(calendar)),1):
        row={"event_number":number,"signal_index":t,"signal_day_utc":utc_text(calendar[t]),"z_dispersion":None,"z_cohort_return":None,"z_prior_momentum":None,"z_prior_volatility":None,"log_forward_market_rv3":None,"valid":False,"invalid_reason":""}
        try:
            row["z_dispersion"]=zscore_from_prior(dispersion,t); row["z_cohort_return"]=zscore_from_prior(cohort_return,t)
            row["z_prior_momentum"]=zscore_from_prior(momentum,t); row["z_prior_volatility"]=zscore_from_prior(volatility,t)
            target=cohort_return[t+1:t+TARGET_HORIZON+1]
            if len(target)!=TARGET_HORIZON or any(v is None for v in target): raise ValueError("forward target incomplete")
            value=math.sqrt(sum(float(v)**2 for v in target))
            if not math.isfinite(value): raise ValueError("forward target non-finite")
            row["log_forward_market_rv3"]=math.log1p(value); row["valid"]=True
        except ValueError as exc: row["invalid_reason"]=str(exc)
        events.append(row)
    return events

def _design(rows,include_dispersion):
    names=["intercept"]+(["beta_dispersion"] if include_dispersion else [])+["beta_cohort_return","beta_prior_momentum","beta_prior_volatility"]
    matrix=[]; target=[]
    for row in rows:
        values=[1.0]+([float(row["z_dispersion"])] if include_dispersion else [])+[float(row["z_cohort_return"]),float(row["z_prior_momentum"]),float(row["z_prior_volatility"])]
        y=float(row["log_forward_market_rv3"])
        if not all(math.isfinite(v) for v in values+[y]): raise ValueError("OLS input non-finite")
        matrix.append(values); target.append(y)
    return names,matrix,target

def ols_fit(rows,include_dispersion=True):
    if not rows: raise ValueError("OLS sample empty")
    names,matrix,target=_design(rows,include_dispersion); n,p=len(matrix),len(names)
    if n<p: raise ValueError("OLS sample smaller than design")
    columns=[[matrix[i][j] for i in range(n)] for j in range(p)]
    qcols=[]; r=[[0.0]*p for _ in range(p)]
    max_norm=max(math.sqrt(sum(v*v for v in col)) for col in columns)
    for j,original in enumerate(columns):
        vector=original[:]
        for i,q in enumerate(qcols):
            projection=sum(q[k]*vector[k] for k in range(n)); r[i][j]=projection
            vector=[vector[k]-projection*q[k] for k in range(n)]
        norm=math.sqrt(sum(v*v for v in vector))
        if not math.isfinite(norm) or norm<=RANK_TOLERANCE*max(1.0,max_norm): raise ValueError(f"rank-deficient OLS design at {names[j]}")
        r[j][j]=norm; qcols.append([v/norm for v in vector])
    qty=[sum(q[k]*target[k] for k in range(n)) for q in qcols]; coef=[0.0]*p
    for i in range(p-1,-1,-1): coef[i]=(qty[i]-sum(r[i][j]*coef[j] for j in range(i+1,p)))/r[i][i]
    if not all(math.isfinite(v) for v in coef): raise ValueError("OLS coefficients non-finite")
    return dict(zip(names,coef))

def predict(row,coef,include_dispersion):
    value=coef["intercept"]
    if include_dispersion: value+=coef["beta_dispersion"]*float(row["z_dispersion"])
    return value+coef["beta_cohort_return"]*float(row["z_cohort_return"])+coef["beta_prior_momentum"]*float(row["z_prior_momentum"])+coef["beta_prior_volatility"]*float(row["z_prior_volatility"])

def forecast_metrics(actual,predicted):
    if not actual or len(actual)!=len(predicted): raise ValueError("forecast vectors must be equal and non-empty")
    errors=[y-yhat for y,yhat in zip(actual,predicted)]
    return {"events":len(actual),"rmse":math.sqrt(statistics.mean(e*e for e in errors)),"mae":statistics.mean(abs(e) for e in errors),"mean_squared_error":statistics.mean(e*e for e in errors)}

def percentile(values,p):
    ordered=sorted(values)
    if not ordered: raise ValueError("empty percentile sample")
    pos=(len(ordered)-1)*p; lo=math.floor(pos); hi=math.ceil(pos)
    return ordered[lo] if lo==hi else ordered[lo]*(hi-pos)+ordered[hi]*(pos-lo)

def circular_indices(count,block,rng):
    out=[]
    while len(out)<count:
        start=rng.randrange(count); take=min(block,count-len(out)); out.extend((start+i)%count for i in range(take))
    return out

def coefficient_bootstrap(rows):
    rng=random.Random(BOOTSTRAP_SEED); values=[]
    for _ in range(BOOTSTRAP_REPLICATIONS):
        sample=[rows[i] for i in circular_indices(len(rows),BOOTSTRAP_BLOCK_EVENTS,rng)]
        values.append(ols_fit(sample,True)["beta_dispersion"])
    return {"method":"circular moving-block bootstrap over chronological event rows","block_length_events":BOOTSTRAP_BLOCK_EVENTS,"replications":BOOTSTRAP_REPLICATIONS,"seed":BOOTSTRAP_SEED,"successful_replications":len(values),"beta_dispersion_95_percentile_interval":[percentile(values,.025),percentile(values,.975)]}

def paired_loss_bootstrap(differences):
    if len(differences)<10: return {"status":"NOT_ESTIMATED","reason":"fewer than 10 holdout events"}
    rng=random.Random(BOOTSTRAP_SEED+1); means=[]
    for _ in range(BOOTSTRAP_REPLICATIONS):
        idx=circular_indices(len(differences),BOOTSTRAP_BLOCK_EVENTS,rng); means.append(statistics.mean(differences[i] for i in idx))
    return {"method":"paired circular five-event block bootstrap of baseline-minus-full squared error","block_length_events":BOOTSTRAP_BLOCK_EVENTS,"replications":BOOTSTRAP_REPLICATIONS,"seed":BOOTSTRAP_SEED+1,"mean_loss_improvement_95_percentile_interval":[percentile(means,.025),percentile(means,.975)]}

def descriptive_segment(rows):
    if len(rows)<5: return {"events":len(rows),"beta_dispersion":None,"status":"INSUFFICIENT_EVENTS"}
    try:
        model=ols_fit(rows,True); return {"events":len(rows),"beta_dispersion":model["beta_dispersion"],"coefficients":model,"status":"ESTIMATED"}
    except ValueError as exc: return {"events":len(rows),"beta_dispersion":None,"status":"INVALID_DESIGN","reason":str(exc)}

def write_csv(path,rows,fields):
    with path.open("w",newline="",encoding="utf-8") as handle:
        writer=csv.DictWriter(handle,fieldnames=fields,lineterminator="\n"); writer.writeheader()
        for row in rows: writer.writerow({key:row.get(key) for key in fields})

def run(output_dir=STUDY_DIR):
    prereg=json.loads(PREREG_PATH.read_text(encoding="utf-8"))
    candles,_,manifest=load_panels(DEFAULT_DATA); symbols=sorted(candles)
    if len(symbols)!=EXPECTED_SYMBOLS: raise ValueError("frozen cohort symbol count mismatch")
    if sha256_file(DEFAULT_DATA/"source_manifest.json")!=prereg["data"]["cohort_manifest_sha256"]: raise ValueError("pinned cohort manifest hash mismatch")
    if sha256_file(DEFAULT_DATA/"candles_panel.csv.gz")!=prereg["data"]["candles_panel_sha256"]: raise ValueError("pinned candle panel hash mismatch")
    calendar,aligned=align_common_calendar(candles,symbols)
    dispersion,cohort_return,momentum,volatility=cohort_series(aligned,symbols,len(calendar))
    events=build_events(calendar,dispersion,cohort_return,momentum,volatility); valid=[r for r in events if r["valid"]]
    if len(events)!=221 or len(valid)<10: raise ValueError(f"expected 221 scheduled events and at least 10 valid events; got {len(events)} scheduled and {len(valid)} valid")
    split=math.floor(DEVELOPMENT_FRACTION*len(valid)); development,holdout=valid[:split],valid[split:]
    full_dev=ols_fit(development,True); base_dev=ols_fit(development,False)
    actual=[float(r["log_forward_market_rv3"]) for r in holdout]
    full_pred=[predict(r,full_dev,True) for r in holdout]; base_pred=[predict(r,base_dev,False) for r in holdout]
    full_metrics=forecast_metrics(actual,full_pred); base_metrics=forecast_metrics(actual,base_pred)
    differences=[(y-b)**2-(y-f)**2 for y,b,f in zip(actual,base_pred,full_pred)]
    full_sample=descriptive_segment(valid); dev_desc=descriptive_segment(development); holdout_desc=descriptive_segment(holdout)
    boot=coefficient_bootstrap(valid); loss_boot=paired_loss_bootstrap(differences)
    data={"venue":"MEXC","symbols":len(symbols),"common_calendar_days":len(calendar),"calendar_start_utc":utc_text(calendar[0]),"calendar_end_utc":utc_text(calendar[-1]),"source_manifest_sha256":sha256_file(DEFAULT_DATA/"source_manifest.json"),"candles_panel_sha256":sha256_file(DEFAULT_DATA/"candles_panel.csv.gz"),"source_acceptance":"NOT_ESTABLISHED","historical_universe_acceptance":"NOT_ESTABLISHED","membership_scope":"fixed current-catalogue survivor cohort; not historically complete","prior_repository_exposure":True}
    result={"study":"MEXC cross-sectional dispersion and forward market RV3","disposition":"EXPLORATORY_AGGREGATE_MARKET_VOLATILITY_FORECAST_DIAGNOSTIC","hypothesis":prereg["hypothesis"],"data":data,
      "design":{"first_signal_index":FIRST_SIGNAL_INDEX,"signal_step_days":SIGNAL_STEP,"last_signal_index":events[-1]["signal_index"],"scheduled_events":len(events),"valid_events":len(valid),"invalid_events":len(events)-len(valid),"invalid_reasons":{reason:sum(row["invalid_reason"]==reason for row in events) for reason in sorted({row["invalid_reason"] for row in events if row["invalid_reason"]})},"development_events":len(development),"holdout_events":len(holdout),"development_fraction":DEVELOPMENT_FRACTION,"standardization_window_days":STANDARDIZATION_WINDOW,"target_horizon_days":TARGET_HORIZON,"non_overlapping_events":True,"no_parameter_search":True,"no_trading_or_portfolio_simulation":True},
      "models":{"full":"log1p(forward_market_RV3) = intercept + beta_dispersion*z_dispersion + beta_cohort_return*z_cohort_return + beta_prior_momentum*z_prior_momentum + beta_prior_volatility*z_prior_volatility","baseline":"log1p(forward_market_RV3) = intercept + beta_cohort_return*z_cohort_return + beta_prior_momentum*z_prior_momentum + beta_prior_volatility*z_prior_volatility","primary_parameter":"beta_dispersion","development_fitted_full_coefficients":full_dev,"development_fitted_baseline_coefficients":base_dev,"full_sample_descriptive":full_sample,"development_descriptive":dev_desc,"holdout_only_descriptive":holdout_desc},
      "holdout_forecast":{"full_model":full_metrics,"baseline_model":base_metrics,"mean_paired_squared_error_improvement_baseline_minus_full":statistics.mean(differences),"paired_squared_error_improvement_total":sum(differences),"paired_block_bootstrap":loss_boot},
      "uncertainty":{"full_sample_beta_dispersion":boot},
      "limitations":["256 instruments are a current-catalogue survivor cohort; historical MEXC universe acceptance is not established.","Panel has prior repository exposure; chronological holdout is hypothesis-specific exploratory validation, not pristine untouched OOS.","This is an aggregate association/forecast diagnostic, not causation, profitability or a trading strategy.","Forward market RV3 is the square-root sum of squares of the next three equal-weight cohort daily returns; it is not average constituent volatility.","No funding feature, execution costs, portfolio construction or trading simulation is included."]}
    output_dir.mkdir(parents=True,exist_ok=True)
    (output_dir/"RESULTS.json").write_text(json.dumps(result,indent=2,sort_keys=True)+"\n",encoding="utf-8")
    fields=["event_number","signal_index","signal_day_utc","z_dispersion","z_cohort_return","z_prior_momentum","z_prior_volatility","log_forward_market_rv3","valid","invalid_reason"]
    write_csv(output_dir/"EVENT_RESULTS.csv",events,fields)
    md=["# MEXC cross-sectional dispersion and forward market RV3","","**Disposition: exploratory aggregate-market forecast diagnostic; not a trading strategy or independent confirmation.**","",f"- Fixed cohort: {len(symbols)} current-catalogue survivor contracts.",f"- Common calendar: {utc_text(calendar[0])} through {utc_text(calendar[-1])} ({len(calendar)} daily bars).",f"- Scheduled / valid / invalid events: {len(events)} / {len(valid)} / {len(events)-len(valid)}.",f"- Development / holdout events: {len(development)} / {len(holdout)}.",f"- Development-fitted dispersion coefficient: {full_dev['beta_dispersion']:.10g}.",f"- Full-sample descriptive dispersion coefficient: {full_sample['beta_dispersion']:.10g}.",f"- Holdout RMSE, full / baseline: {full_metrics['rmse']:.10g} / {base_metrics['rmse']:.10g}.",f"- Holdout MAE, full / baseline: {full_metrics['mae']:.10g} / {base_metrics['mae']:.10g}.",f"- Mean paired squared-error improvement (baseline minus full): {statistics.mean(differences):.10g}.",f"- Full-sample beta dispersion block-bootstrap 95% interval: [{boot['beta_dispersion_95_percentile_interval'][0]:.10g}, {boot['beta_dispersion_95_percentile_interval'][1]:.10g}].","","## Model and interpretation","","The full model uses prior-60-day standardized population cross-sectional dispersion, same-day cohort return, prior five-day cohort momentum and prior five-day cohort volatility. The nested baseline omits dispersion. Coefficients are fitted on the first 70% of valid scheduled events; holdout predictions use fixed development coefficients. Full-sample and holdout-only coefficients are descriptive, not fitted forecast models.","","The coefficient and bootstrap interval describe association, not causation. The holdout is hypothesis-specific exploratory validation because the underlying panel has prior repository exposure.","","## Limitations","",*[f"- {x}" for x in result["limitations"]],"","Source acceptance and historical-universe acceptance remain NOT_ESTABLISHED.","","## Reproducibility","",f"- Script SHA-256: {sha256_file(Path(__file__))}.",f"- Preregistration SHA-256: {sha256_file(PREREG_PATH)}.",f"- Source manifest SHA-256: {data['source_manifest_sha256']}.",f"- Candle panel SHA-256: {data['candles_panel_sha256']}.","- Shared input loader verifies panel hashes, cohort membership, row counts, UTC timestamps, continuity and OHLC invariants before analysis.",""]
    (output_dir/"RESULTS.md").write_text("\n".join(md),encoding="utf-8")
    return result

def main():
    parser=argparse.ArgumentParser(); parser.add_argument("--output-dir",type=Path,default=STUDY_DIR); args=parser.parse_args()
    result=run(args.output_dir)
    print(json.dumps({"symbols":result["data"]["symbols"],"scheduled_events":result["design"]["scheduled_events"],"valid_events":result["design"]["valid_events"],"development_events":result["design"]["development_events"],"holdout_events":result["design"]["holdout_events"],"development_beta_dispersion":result["models"]["development_fitted_full_coefficients"]["beta_dispersion"],"holdout_rmse_full":result["holdout_forecast"]["full_model"]["rmse"],"holdout_rmse_baseline":result["holdout_forecast"]["baseline_model"]["rmse"]},indent=2))

if __name__=="__main__": main()
