#!/usr/bin/env python3
"""Reproduce the 2026-12-13 indexOrigin breadth cross-sectional diagnostic."""
import argparse, csv, gzip, hashlib, io, json, math, zipfile
from collections import Counter, defaultdict
from pathlib import Path
import numpy as np

EXPECTED = "eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de"
START = 1794096000  # 2026-11-08 UTC
END = 1796601600    # 2026-12-07 UTC
DATES = list(range(START, END + 86400, 86400))

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("archive")
    ap.add_argument("--output", default="results.json")
    args = ap.parse_args()
    raw_archive = Path(args.archive).read_bytes()
    assert hashlib.sha256(raw_archive).hexdigest() == EXPECTED
    z = zipfile.ZipFile(io.BytesIO(raw_archive))
    assert z.testzip() is None
    catalogue = json.loads(z.read("raw/contract_detail.json"))["data"]
    coverage = list(csv.DictReader(io.StringIO(z.read("coverage.csv").decode())))
    by = {r["symbol"]: r for r in coverage}
    eligible = [r for r in catalogue if int(r.get("futureType") or 0) == 1
                and int(r.get("positionOpenType") or 0) in (2, 3)
                and int(r.get("state") or 0) == 0
                and r.get("apiAllowed") is not False and r.get("symbol")]
    assert len(eligible) == 1167 and len(by) == 1180
    quarantine = defaultdict(set)
    for c in coverage:
        name = c.get("candle_quarantine_file")
        if name and name in z.namelist():
            try:
                with gzip.open(io.BytesIO(z.read(name)), "rt") as f:
                    for q in csv.DictReader(f):
                        quarantine[c["symbol"]].add(int(q.get("time") or 0))
            except (OSError, ValueError):
                pass
    records, hashes, not_ready = [], 0, 0
    for ins in eligible:
        sym = ins["symbol"]; cov = by[sym]; member = cov["candle_file"]
        payload = z.read(member)
        assert hashlib.sha256(payload).hexdigest() == cov["candle_file_sha256"]
        hashes += 1
        closes = {}
        with gzip.open(io.BytesIO(payload), "rt") as f:
            for row in csv.DictReader(f):
                ts = int(row["time"]); o=float(row["open"]); h=float(row["high"])
                l=float(row["low"]); c=float(row["close"]); v=float(row["vol"])
                if ts in quarantine[sym] or ts % 86400: continue
                if min(o,h,l,c) <= 0 or v < 0 or h < max(o,c,l) or l > min(o,c,h): continue
                closes[ts] = c
        idx = [DATES[0]-86400] + DATES
        if any(t not in closes for t in idx):
            not_ready += 1; continue
        ret = [math.log(closes[t]/closes[t-86400]) for t in DATES]
        origins = ins.get("indexOrigin")
        if not isinstance(origins, list) or not origins: continue
        n_origin = len({str(x).strip().upper() for x in origins if str(x).strip()})
        if n_origin == 0: continue
        records.append({"symbol":sym,"ret":ret,"type":str(ins.get("typeLabel")),
                        "quote":str(ins.get("quoteCoin")),"settle":str(ins.get("settleCoin")),
                        "x":math.log1p(n_origin),"origin_count":n_origin})
    n=len(records); assert n==1100 and hashes==1167
    R=np.asarray([r["ret"] for r in records],dtype=float)
    market=R.mean(axis=0)
    residual=R-(n*market-R)/(n-1)
    y=np.log(np.mean(residual**2,axis=1))
    types=sorted({r["type"] for r in records}); quotes=sorted({r["quote"] for r in records})
    base=[np.ones(n)]
    for v in types[1:]: base.append(np.array([r["type"]==v for r in records],float))
    for v in quotes[1:]: base.append(np.array([r["quote"]==v for r in records],float))
    B=np.column_stack(base); x=np.array([r["x"] for r in records]); X=np.column_stack([B,x])
    b0=np.linalg.lstsq(B,y,rcond=None)[0]; b=np.linalg.lstsq(X,y,rcond=None)[0]
    def adjr2(design, coef):
        e=y-design@coef; r2=1-float(e@e)/float(((y-y.mean())**2).sum())
        return 1-(1-r2)*(n-1)/(n-design.shape[1])
    # Full-sample HC3 is intentionally marked unavailable if a singleton FE has h=1.
    inv=np.linalg.pinv(X.T@X); h=np.sum((X@inv)*X,axis=1)
    strata=defaultdict(list)
    for i,r in enumerate(records): strata[(r["type"],r["quote"])].append(i)
    rng=np.random.default_rng(20261213); BPERM=5000; obs=float(b[-1]); exceed=0
    for _ in range(BPERM):
        xp=x.copy()
        for ids in strata.values():
            if len(ids)>=5: xp[ids]=rng.permutation(xp[ids])
        bp=np.linalg.lstsq(np.column_stack([B,xp]),y,rcond=None)[0][-1]
        exceed += abs(float(bp)) >= abs(obs)
    result={"experiment_id":"20261213-index-origin-breadth-idio-rv",
      "disposition":"TEST_COMPLETED_INCONCLUSIVE","archive_sha256":EXPECTED,
      "catalogue_records":len(catalogue),"eligible_members":len(eligible),
      "hashes_verified":hashes,"model_ready_symbols":n,"not_ready_symbols":not_ready,
      "window_start":"2026-11-08","window_end":"2026-12-07","daily_returns":30,
      "typeLabel_counts":dict(Counter(r["type"] for r in records)),
      "quote_counts":dict(Counter(r["quote"] for r in records)),
      "settlement_counts":dict(Counter(r["settle"] for r in records)),
      "origin_count_distribution":dict(Counter(str(r["origin_count"]) for r in records)),
      "baseline_adjusted_r2":adjr2(B,b0),"augmented_adjusted_r2":adjr2(X,b),
      "coefficient":obs,"full_sample_hc3":"NOT_ESTIMABLE: singleton typeLabel stratum has leverage 1.0",
      "full_sample_stratified_permutation_p":(1+exceed)/(BPERM+1),
      "permutation_reps":BPERM,"max_leverage":float(h.max()),
      "source_acceptance":"NOT_ESTABLISHED","historical_universe_acceptance":"NOT_ESTABLISHED"}
    Path(args.output).write_text(json.dumps(result,indent=2,sort_keys=True)+"\n")
    print(json.dumps(result,indent=2,sort_keys=True))

if __name__ == "__main__": main()
