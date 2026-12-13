#!/usr/bin/env python3
"""Replay the frozen MEXC volatility-state/funding-sign-reversal event study.

Requires pandas, numpy, scikit-learn. Uses only the exact pinned Actions ZIP;
no network requests are made.
"""
from __future__ import annotations
import argparse, hashlib, io, json, zipfile
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.pipeline import make_pipeline
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import brier_score_loss, log_loss, roc_auc_score

EXPECTED_SHA = "eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de"
EXPECTED_RUN = "48133793141"
EXPECTED_ARTIFACT = 16212166674
CANDLE_FIELDS = ["time","open","high","low","close","vol","amount"]

def sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()

def eligible(r):
    try:
        return (int(r.get("futureType",0)) == 1 and int(r.get("positionOpenType",0)) in {2,3}
                and int(r.get("state",0)) == 0 and r.get("apiAllowed") is not False
                and bool(str(r.get("symbol","")).strip()))
    except (TypeError, ValueError):
        return False

def asset_class(r):
    parts=[]
    for k in ("typeLabel","conceptPlate","conceptPlateId","displayNameEn","baseCoinName","quoteCoinName"):
        v=r.get(k)
        if v is not None: parts.append(str(v).lower())
    s=" ".join(parts)
    rules=(
      ("crypto",("crypto","digital asset","digital_asset","trade-zone-mainly","layer1","layer 1","layer2","layer 2","pow","proof of work","defi","meme","nft","web3","gaming","depin","infrastructure","0fees")),
      ("equity",("equity","stock","share","etf")),("index",("index","indices")),
      ("commodity",("commodity","commodities","energy","oil","gas")),
      ("precious_metal",("precious metal","gold","silver","copper")),
      ("fx",("forex","foreign exchange","fx")))
    for name,markers in rules:
        if any(m in s for m in markers): return name
    return "unclassified"

def read_csv(zf, name):
    return pd.read_csv(io.BytesIO(zf.read(name)))

def build_events(zf, eligible_rows, coverage):
    events=[]
    for row in eligible_rows:
        sym=row["symbol"]; cov=coverage.loc[sym]
        cm, fm=cov["candle_file"], cov["funding_file"]
        cb, fb=zf.read(cm), zf.read(fm)
        if sha(cb) != cov["candle_file_sha256"] or sha(fb) != cov["funding_file_sha256"]:
            raise ValueError(f"member hash mismatch: {sym}")
        c=pd.read_csv(io.BytesIO(cb), compression="gzip").sort_values("time").copy()
        f=pd.read_csv(io.BytesIO(fb), compression="gzip").sort_values("settle_time_ms").drop_duplicates("settle_time_ms").copy()
        if len(f)<30 or len(c)<37: continue
        f["t"]=pd.to_datetime(f["settle_time_ms"],unit="ms",utc=True)
        fs=f.set_index("t")["funding_rate"].abs()
        f["q90"]=fs.rolling("90D",min_periods=30,closed="left").quantile(.90).reindex(f["t"]).to_numpy()
        c["end"]=pd.to_datetime(c["time"]+86400,unit="s",utc=True)
        c["ret"]=np.log(c["close"]).diff()
        c["rv7"]=c["ret"].pow(2).rolling(7,min_periods=7).sum().pow(.5)
        med=c.set_index("end")["rv7"].rolling("180D",min_periods=30,closed="left").median()
        c["rvmed"]=med.reindex(c["end"]).to_numpy()
        ends=c["end"].astype("int64").to_numpy()/1e9
        ts=f["t"].astype("int64").to_numpy()/1e9
        ix=np.searchsorted(ends,ts,side="right")-1
        rv=np.full(len(f),np.nan); rvmed=np.full(len(f),np.nan)
        ok=ix>=0
        rv[ok]=c["rv7"].to_numpy()[ix[ok]]; rvmed[ok]=c["rvmed"].to_numpy()[ix[ok]]
        f["rv7"],f["rvmed"]=rv,rvmed
        prev_abs=f["funding_rate"].abs().shift(1); prev_q=f["q90"].shift(1)
        trigger=(f["funding_rate"].abs()>0)&(f["funding_rate"].abs()>=f["q90"])&(f["q90"]>0)&(prev_abs<prev_q)&(prev_q>0)&f["rv7"].notna()&f["rvmed"].notna()
        rates=f["funding_rate"].to_numpy()
        m=row
        group=asset_class(row)+"|"+str(row.get("quoteCoin"))+"|"+str(row.get("settleCoin"))
        for i in np.flatnonzero(trigger.to_numpy()):
            lo=np.searchsorted(ts,ts[i]+20*3600,side="left")
            hi=np.searchsorted(ts,ts[i]+24*3600,side="right")
            if hi<=lo or ts[hi-1] < ts[i]+20*3600: continue
            prior_gap=np.diff(ts[max(0,i-90):i+1])
            cadence=np.median(prior_gap) if len(prior_gap) else np.nan
            fut_ts=ts[i+1:hi]
            if not np.isfinite(cadence) or cadence<=0: continue
            if len(fut_ts) and np.max(np.diff(np.r_[ts[i],fut_ts]))>1.5*cadence: continue
            fut=rates[i+1:hi]
            if not len(fut): continue
            events.append({"symbol":sym,"time":f["t"].iloc[i],"group":group,
              "asset_class":asset_class(row),"quoteCoin":row.get("quoteCoin"),"settleCoin":row.get("settleCoin"),
              "rate":rates[i],"q90":f["q90"].iloc[i],"extreme_ratio":abs(rates[i])/f["q90"].iloc[i],
              "high_vol":int(f["rv7"].iloc[i]>f["rvmed"].iloc[i]),
              "signflip24":int(np.any(np.sign(fut)!=np.sign(rates[i])))})
    return pd.DataFrame(events)

def bootstrap(daily, reps=5000, block=7, seed=20261213):
    x=np.asarray(daily,float); n=len(x); rng=np.random.default_rng(seed); out=np.empty(reps)
    for b in range(reps):
        starts=rng.integers(0,n,size=int(np.ceil(n/block)))
        ix=np.concatenate([(s+np.arange(block))%n for s in starts])[:n]
        out[b]=x[ix].mean()
    return [float(np.quantile(out,.025)),float(np.quantile(out,.975))]

def main():
    ap=argparse.ArgumentParser(); ap.add_argument("artifact_zip"); ap.add_argument("--out",default="signflip-replay"); a=ap.parse_args()
    import pathlib
    zpath=pathlib.Path(a.artifact_zip); raw=zpath.read_bytes()
    if sha(raw)!=EXPECTED_SHA: raise SystemExit("pinned artifact SHA-256 mismatch")
    with zipfile.ZipFile(io.BytesIO(raw)) as zf:
        manifest=json.loads(zf.read("manifest.json"))
        if str(manifest.get("run_id"))!=EXPECTED_RUN or manifest.get("funding_history_all_pages_reconciled") is not True: raise SystemExit("manifest identity/reconciliation failure")
        covraw=zf.read("coverage.csv")
        if sha(covraw)!=manifest["coverage_file"]["sha256"]: raise SystemExit("coverage SHA mismatch")
        coverage=pd.read_csv(io.BytesIO(covraw)).set_index("symbol")
        catalogue=json.loads(zf.read("raw/contract_detail.json"))["data"]
        universe=[r for r in catalogue if eligible(r)]
        if len(universe)!=1167: raise SystemExit(f"unexpected eligible universe: {len(universe)}")
        ev=build_events(zf,universe,coverage)
    ev=ev.replace([np.inf,-np.inf],np.nan).dropna(subset=["extreme_ratio","group"])
    ev=ev[ev["extreme_ratio"]>=1].copy()
    ev["log_ratio"]=np.log(ev["extreme_ratio"]); ev["sign_pos"]=(ev["rate"]>0).astype(int)
    ev["date"]=pd.to_datetime(ev["time"],utc=True).dt.floor("D").astype(str)
    cut=pd.Timestamp("2026-04-01",tz="UTC")
    tr=ev[ev["time"]<cut].copy(); te=ev[ev["time"]>=cut].copy()
    groups=set(tr["group"]); te=te[te["group"].isin(groups)].copy()
    def fit(nums):
        pre=ColumnTransformer([("group",OneHotEncoder(handle_unknown="ignore"),["group"]),("num",StandardScaler(),nums)])
        model=make_pipeline(pre,LogisticRegression(C=1.0,max_iter=500,solver="lbfgs"))
        model.fit(tr[["group"]+nums],tr["signflip24"])
        return model.predict_proba(te[["group"]+nums])[:,1]
    p0=fit(["log_ratio","sign_pos"]); p1=fit(["log_ratio","sign_pos","high_vol"])
    y=te["signflip24"].to_numpy()
    d=pd.DataFrame({"date":te["date"].to_numpy(),"delta":(y-p0)**2-(y-p1)**2}).groupby("date")["delta"].mean().sort_index()
    result={"events":len(ev),"training_events":len(tr),"oos_events":len(te),"oos_dates":len(d),
      "primary_date_first_brier_improvement":float(d.mean()),"bootstrap_ci95":bootstrap(d.to_numpy()),
      "brier_baseline":float(np.mean((y-p0)**2)),"brier_augmented":float(np.mean((y-p1)**2)),
      "logloss_baseline":float(log_loss(y,p0)),"logloss_augmented":float(log_loss(y,p1)),
      "auc_baseline":float(roc_auc_score(y,p0)),"auc_augmented":float(roc_auc_score(y,p1))}
    out=pathlib.Path(a.out); out.mkdir(parents=True,exist_ok=True)
    ev.to_csv(out/"event_panel.csv",index=False); te.assign(p_baseline=p0,p_augmented=p1).to_csv(out/"oos_predictions.csv",index=False)
    (out/"results.json").write_text(json.dumps(result,indent=2)+"\n")
    print(json.dumps(result,indent=2))
if __name__=="__main__": main()
