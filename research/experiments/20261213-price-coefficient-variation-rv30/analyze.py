#!/usr/bin/env python3
"""Reproduce the frozen MEXC priceCoefficientVariation/RV30 diagnostic.
Requires pandas, numpy, statsmodels, scipy. No network access.
"""
import csv, gzip, hashlib, io, json, zipfile, math, sys
import pandas as pd
import numpy as np
import statsmodels.formula.api as smf

ARCHIVE = sys.argv[1]
EXPECTED = "eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de"
assert hashlib.sha256(open(ARCHIVE,"rb").read()).hexdigest() == EXPECTED
z=zipfile.ZipFile(ARCHIVE); assert z.testzip() is None
catalogue=json.loads(z.read("raw/contract_detail.json"))["data"]
eligible=[c for c in catalogue if c.get("futureType")==1 and c.get("positionOpenType") in (2,3) and c.get("state")==0 and c.get("apiAllowed") is not False and c.get("symbol")]
assert len(eligible)==1167
coverage={r["symbol"]:r for r in csv.DictReader(io.StringIO(z.read("coverage.csv").decode()))}
start=int(pd.Timestamp("2026-11-07",tz="UTC").timestamp())
end=int(pd.Timestamp("2026-12-07",tz="UTC").timestamp())
rows=[]
for c in eligible:
    s=c["symbol"]; rec=coverage[s]; member="candles/"+s+".csv.gz"
    if not rec.get("candle_file_sha256"): continue
    raw=z.read(member); assert hashlib.sha256(raw).hexdigest()==rec["candle_file_sha256"]
    d=pd.read_csv(io.BytesIO(gzip.decompress(raw)))
    d=d[(d.time>=start)&(d.time<=end)].sort_values("time")
    if d.time.astype("int64").tolist()!=list(range(start,end+1,86400)): continue
    r=np.diff(np.log(d.close.to_numpy(float)))
    pcv=float(c["priceCoefficientVariation"])
    rows.append(dict(y=math.log(np.mean(r*r)),x=math.log(pcv),typeLabel=str(c.get("typeLabel","MISSING")),quoteCoin=str(c.get("quoteCoin","MISSING")),maxLev=math.log1p(float(c.get("maxLeverage") or 0))))
df=pd.DataFrame(rows); assert len(df)==1100
base=smf.ols("y ~ C(typeLabel)+C(quoteCoin)+maxLev",df).fit()
aug=smf.ols("y ~ C(typeLabel)+C(quoteCoin)+maxLev+x",df).fit()
assert abs(aug.params.x-0.5612745230853743)<1e-10
print({"n":len(df),"baseline_adj_r2":base.rsquared_adj,"augmented_adj_r2":aug.rsquared_adj,"coefficient":aug.params.x,"max_leverage":aug.get_influence().hat_matrix_diag.max()})
print("Full-sample HC3 is non-estimable due the singleton typeLabel=3 cell (h=1).")
