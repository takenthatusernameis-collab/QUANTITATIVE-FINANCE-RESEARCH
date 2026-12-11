#!/usr/bin/env python3
"""Independent reproduction using csv.reader, statistics.median and pinv."""
import argparse,csv,datetime as dt,gzip,hashlib,io,json,math,statistics,zipfile
from collections import defaultdict
from pathlib import Path
import numpy as np

ZIP_SHA="eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de"
DAY=86400
NORM=0.6744897501960817
TR_END=dt.date(2023,12,26)
TE_START=dt.date(2024,1,1)
TE_END=dt.date(2026,12,3)

def sha(b): return hashlib.sha256(b).hexdigest()
def eligible(x):
    try:
        return (int(x.get("futureType",0))==1 and int(x.get("positionOpenType",0)) in (2,3)
                and int(x.get("state",0))==0 and x.get("apiAllowed") is not False
                and bool(str(x.get("symbol","")).strip()))
    except (TypeError,ValueError): return False

def decode(zf,c):
    member=c["candle_file"]; blob=zf.read(member)
    if sha(blob)!=c["candle_file_sha256"]: raise ValueError("candle hash mismatch "+member)
    if c["candle_validation_status"]=="PARTIAL_ROW_QUARANTINE":
        q=c["candle_quarantine_file"]
        if sha(zf.read(q))!=c["candle_quarantine_file_sha256"]: raise ValueError("quarantine hash mismatch "+q)
    rd=csv.reader(io.StringIO(gzip.decompress(blob).decode("utf-8")))
    h=next(rd); p={k:h.index(k) for k in ("time","open","high","low","close","vol","amount")}
    dates=[]; closes=[]; last=None
    for row in rd:
        t=int(row[p["time"]]); o,hi,lo,cl,v,a=(float(row[p[k]]) for k in ("open","high","low","close","vol","amount"))
        if t%DAY or (last is not None and t<=last): raise ValueError("invalid timestamps "+member)
        if not all(map(math.isfinite,(o,hi,lo,cl,v,a))) or min(o,hi,lo,cl)<=0 or min(v,a)<0: raise ValueError("invalid values "+member)
        if hi<max(o,cl,lo) or lo>min(o,cl,hi): raise ValueError("invalid OHLC "+member)
        dates.append(dt.datetime.fromtimestamp(t,dt.timezone.utc).date()); closes.append(cl); last=t
    if len(dates)!=int(c["candle_rows"]): raise ValueError("coverage row count mismatch "+member)
    if dates and (dates[0].isoformat()+"T00:00:00Z"!=c["candle_first_utc"] or dates[-1].isoformat()+"T00:00:00Z"!=c["candle_last_utc"]):
        raise ValueError("coverage boundaries mismatch "+member)
    return dates,closes

def observations(dates,closes):
    out=[]; rr=[]; labels=[]
    def flush():
        for j in range(79,len(rr)-5):
            ref=statistics.median(abs(float(v)) for v in rr[j-79:j-19])/NORM
            sig=rr[j-19:j+1]; future=rr[j+1:j+6]
            rv20=sum(v*v for v in sig)/20.0; rv5=sum(v*v for v in future)
            if ref<=0 or not math.isfinite(ref) or rv20<=0 or rv5<=0: continue
            n=sum(abs(v)>2.5*ref for v in sig); d=labels[j]
            if d<=TR_END or TE_START<=d<=TE_END: out.append((d,math.log(rv20),math.log1p(n),math.log(rv5)))
    for k in range(1,len(dates)):
        if (dates[k]-dates[k-1]).days==1:
            rr.append(math.log(closes[k]/closes[k-1])); labels.append(dates[k])
        else:
            flush(); rr=[]; labels=[]
    flush()
    return out

def main():
    a=argparse.ArgumentParser(); a.add_argument("archive",type=Path); a.add_argument("--primary",type=Path,required=True); a.add_argument("--output",type=Path,required=True); x=a.parse_args()
    raw=x.archive.read_bytes()
    if sha(raw)!=ZIP_SHA: raise ValueError("pinned ZIP SHA mismatch")
    with zipfile.ZipFile(x.archive) as z:
        if z.testzip(): raise ValueError("ZIP CRC failure")
        m=json.loads(z.read("manifest.json"))
        if str(m["run_id"])!="48133793141": raise ValueError("wrong run")
        cat=json.loads(z.read("raw/contract_detail.json"))["data"]
        cb=z.read("coverage.csv")
        if sha(cb)!=m["coverage_file"]["sha256"]: raise ValueError("coverage hash mismatch")
        coverage={r["symbol"]:r for r in csv.DictReader(io.StringIO(cb.decode()))}
        syms=sorted(str(r["symbol"]) for r in cat if eligible(r))
        if len(cat)!=1180 or len(syms)!=1167 or len(coverage)!=1180: raise ValueError("universe reconciliation failure")
        data={}
        for s in syms:
            c=coverage[s]
            if c["candle_source_status"] not in ("COMPLETED","REUSED_VALIDATED"): raise ValueError("bad source state "+s)
            data[s]=observations(*decode(z,c))
    daily=defaultdict(list); ntr=noos=ready=0
    for s,rows in data.items():
        tr=[r for r in rows if r[0]<=TR_END]; te=[r for r in rows if TE_START<=r[0]<=TE_END]
        if len(tr)<100 or len(te)<20: continue
        ready+=1; ntr+=len(tr); noos+=len(te)
        xb=np.asarray([[1,r[1]] for r in tr]); xa=np.asarray([[1,r[1],r[2]] for r in tr]); y=np.asarray([r[3] for r in tr])
        bb=np.linalg.pinv(xb,rcond=1e-15)@y; ba=np.linalg.pinv(xa,rcond=1e-15)@y
        for d,rv,tail,targetlog in te:
            pb=float(np.clip(bb[0]+bb[1]*rv,-700,700)); pa=float(np.clip(ba[0]+ba[1]*rv+ba[2]*tail,-700,700))
            target=math.exp(targetlog); f0=math.exp(pb); f1=math.exp(pa)
            daily[d].append((math.log(f0)+target/f0,math.log(f1)+target/f1,(targetlog-pb)**2,(targetlog-pa)**2))
    dr=[]
    for d,vals in sorted(daily.items()):
        dr.append((d.isoformat(),len(vals),float(np.mean([v[0] for v in vals])),float(np.mean([v[1] for v in vals])),
          float(np.mean([v[0]-v[1] for v in vals])),float(math.sqrt(np.mean([v[2] for v in vals]))),float(math.sqrt(np.mean([v[3] for v in vals])))))
    gains=np.asarray([r[4] for r in dr]); rng=np.random.default_rng(20261211); reps=np.empty(5000); blocks=math.ceil(len(gains)/7); offs=np.arange(7)
    for i in range(5000):
        starts=rng.integers(0,len(gains),size=blocks); idx=((starts[:,None]+offs[None,:])%len(gains)).reshape(-1)[:len(gains)]
        reps[i]=np.mean(gains[idx])
    ci=[float(v) for v in np.quantile(reps,[.025,.975])]
    metrics={
      "baseline_qlike":float(np.mean([r[2] for r in dr])),
      "augmented_qlike":float(np.mean([r[3] for r in dr])),
      "improvement_baseline_minus_augmented":float(np.mean(gains)),
      "bootstrap_ci_95":ci,
      "baseline_date_first_log_rmse":float(np.mean([r[5] for r in dr])),
      "augmented_date_first_log_rmse":float(np.mean([r[6] for r in dr])),
      "train_observations":ntr,"oos_observations":noos,"model_ready_symbols":ready,"oos_dates":len(dr),
      "min_symbols_per_date":min(r[1] for r in dr),"max_symbols_per_date":max(r[1] for r in dr),
      "eligible_symbol_sha256":sha(("\n".join(syms)+"\n").encode())
    }
    primary=json.loads(x.primary.read_text()); pm=primary["primary_metric"]; sm=primary["secondary_metric"]; sp=primary["sample"]
    checks={
      "eligible_count":len(syms)==primary["source"]["eligible_contracts"],
      "eligible_digest":metrics["eligible_symbol_sha256"]==primary["source"]["eligible_symbol_sha256"],
      "ready_symbols":ready==sp["model_ready_symbols"],
      "train_observations":ntr==sp["train_observations_total"],
      "oos_observations":noos==sp["oos_symbol_date_observations"],
      "oos_dates":len(dr)==sp["oos_dates"],
      "baseline_qlike":math.isclose(metrics["baseline_qlike"],pm["baseline"],rel_tol=1e-10,abs_tol=1e-10),
      "augmented_qlike":math.isclose(metrics["augmented_qlike"],pm["augmented"],rel_tol=1e-10,abs_tol=1e-10),
      "improvement":math.isclose(metrics["improvement_baseline_minus_augmented"],pm["improvement_baseline_minus_augmented"],rel_tol=1e-10,abs_tol=1e-10),
      "bootstrap":all(math.isclose(a,b,rel_tol=1e-9,abs_tol=1e-9) for a,b in zip(ci,pm["circular_7_date_block_bootstrap_95pct_ci"])),
      "baseline_rmse":math.isclose(metrics["baseline_date_first_log_rmse"],sm["baseline"],rel_tol=1e-10,abs_tol=1e-10),
      "augmented_rmse":math.isclose(metrics["augmented_date_first_log_rmse"],sm["augmented"],rel_tol=1e-10,abs_tol=1e-10),
      "date_coverage":metrics["min_symbols_per_date"]==metrics["max_symbols_per_date"]==sp["oos_date_min_symbols"]
    }
    out={"method":"independent csv.reader/statistics.median/numpy.linalg.pinv reconstruction","checks":checks,"all_checks_pass":all(checks.values()),"metrics":metrics}
    x.output.write_text(json.dumps(out,indent=2,sort_keys=True)+"\n")
    print(json.dumps(out,indent=2))
    if not out["all_checks_pass"]: raise SystemExit(1)
if __name__=="__main__": main()
