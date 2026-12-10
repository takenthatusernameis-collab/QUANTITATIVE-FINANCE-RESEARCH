#!/usr/bin/env python3
"""Reproduce the frozen MEXC month-end event study from its pinned acquisition ZIP."""
import argparse,csv,datetime as dt,gzip,hashlib,io,json,math,random,zipfile,collections
from pathlib import Path
import numpy as np
ZIP_SHA="eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de"
def classify(r):
    vals=[r.get(k) for k in ("underlyingType","underlyingSubType","category","conceptPlate","assetClass","displayNameEn","baseCoinName")]
    t=" ".join(str(x).lower() for v in vals if v is not None for x in (v if isinstance(v,list) else [v]))
    rules=(("crypto",("crypto","digital asset","digital_asset","trade-zone-mainly","layer1","layer 1","layer2","layer 2","pow","proof of work","defi","meme","nft","web3","gaming","depin","infrastructure","0fees")),("equity",("equity","stock","share","etf")),("index",("index","indices")),("commodity",("commodity","commodities","energy","oil","gas")),("precious_metal",("precious metal","gold","silver","copper")),("fx",("forex","foreign exchange","fx")))
    for name,markers in rules:
        if any(m in t for m in markers): return name
    return "unclassified"
def ends(a,b):
    d=a
    while d<=b:
        if (d+dt.timedelta(days=1)).month!=d.month: yield d
        d+=dt.timedelta(days=1)
def main():
    ap=argparse.ArgumentParser(); ap.add_argument("--zip",required=True); ap.add_argument("--out",required=True); a=ap.parse_args()
    p=Path(a.zip); h=hashlib.sha256(p.read_bytes()).hexdigest()
    if h!=ZIP_SHA: raise ValueError(f"archive SHA mismatch: {h}")
    z=zipfile.ZipFile(p)
    if z.testzip(): raise ValueError("ZIP CRC failure")
    man=json.loads(z.read("manifest.json")); env=json.loads(z.read("raw/contract_detail.json"))
    if man.get("execution_status")!="COMPLETED" or env.get("success") is not True: raise ValueError("source manifest/catalogue failure")
    raw=env["data"]
    if len(raw)!=1180: raise ValueError("unexpected raw catalogue size")
    cat=[r for r in raw if r.get("futureType")==1 and r.get("positionOpenType") in (2,3) and r.get("state")==0 and r.get("apiAllowed") is not False and r.get("symbol")]
    if len(cat)!=1167: raise ValueError("Trend Quality cohort mismatch")
    syms={r["symbol"]:r for r in cat}; ev=list(ends(dt.date(2021,1,1),dt.date(2026,11,30))); rows=[]
    for s,r in syms.items():
        try: txt=gzip.decompress(z.read("candles/"+s+".csv.gz")).decode()
        except KeyError: continue
        bars={dt.datetime.fromtimestamp(int(x["time"]),dt.timezone.utc).date():float(x["close"]) for x in csv.DictReader(io.StringIO(txt)) if float(x["close"])>0}
        for e in ev:
            need=[e-dt.timedelta(days=i) for i in range(6)]+[e+dt.timedelta(days=i) for i in range(1,6)]
            if any(d not in bars for d in need): continue
            rows.append((s,e.isoformat(),bars[e]/bars[e-dt.timedelta(days=1)]-1,bars[e]/bars[e-dt.timedelta(days=5)]-1,bars[e+dt.timedelta(days=5)]/bars[e]-1,classify(r)))
    tr=[x for x in rows if x[1]<="2024-12-31"]; oo=[x for x in rows if "2025-01-01"<=x[1]<="2026-11-30"]
    tc=collections.Counter(x[0] for x in tr); oc=collections.Counter(x[0] for x in oo); ready={s for s in syms if tc[s]>=18 and oc[s]>=6}
    tr=[x for x in tr if x[0] in ready]; oo=[x for x in oo if x[0] in ready]
    def fit(data,add):
        g=collections.defaultdict(list)
        for x in data:g[x[0]].append(x)
        X=[];Y=[]; means={}
        for s,v in g.items():
            m5=sum(x[3] for x in v)/len(v); md=sum(x[2] for x in v)/len(v); my=sum(x[4] for x in v)/len(v); means[s]=(m5,md,my)
            for x in v:X.append([x[3]-m5]+([x[2]-md] if add else []));Y.append(x[4]-my)
        return np.linalg.lstsq(np.asarray(X),np.asarray(Y),rcond=None)[0],means
    def score(model,data,add):
        b,m=model; out={}
        for x in data:
            m5,md,my=m[x[0]]; pred=my+b[0]*(x[3]-m5)+(b[1]*(x[2]-md) if add else 0)
            out[(x[1],x[0])]=(x[4]-pred)**2
        return out
    b0=fit(tr,False); b1=fit(tr,True); s0=score(b0,oo,False); s1=score(b1,oo,True)
    daily=collections.defaultdict(list)
    for k in s0: daily[k[0]].append(s1[k]-s0[k])
    dates=sorted(daily); d=[sum(daily[x])/len(daily[x]) for x in dates]; delta=sum(d)/len(d)
    rng=random.Random(20261210); boot=[]
    for _ in range(5000):
        v=[]
        while len(v)<len(d):
            st=rng.randrange(len(d)); v.extend(d[(st+j)%len(d)] for j in range(3))
        boot.append(sum(v[:len(d)])/len(d))
    boot.sort(); lo=boot[int(.025*4999)]; hi=boot[int(.975*4999)]
    slope=float(b1[0][1]); disp="TEST_COMPLETED_ADVANCE" if slope<0 and delta<0 and hi<0 else ("TEST_COMPLETED_REJECT" if slope>=0 or lo>0 else "TEST_COMPLETED_INCONCLUSIVE")
    catcounts=collections.Counter(classify(r) for r in cat); readycats=collections.Counter(classify(next(r for r in cat if r["symbol"]==s)) for s in ready)
    result={"experiment":"20261210-month-end-flow-reversal","disposition":disp,"archive_sha256":h,"cohort":{"catalogue_records":len(raw),"trend_quality_rule_selected":len(syms),"symbols_ready":len(ready),"training_observations":len(tr),"oos_observations":len(oo),"oos_month_end_dates":len(dates),"selected_category_counts":dict(catcounts),"ready_category_counts":dict(readycats)},"model":{"baseline":"next-five-bar return ~ symbol fixed effects + preceding-five-day return","augmented":"baseline + final UTC calendar-day return","training_final_day_slope":slope,"baseline_oos_date_first_mse":sum(sum(s0[(x[1],x[0])] for x in oo if x[1]==day)/len(daily[day]) for day in dates)/len(dates),"augmented_oos_date_first_mse":sum(sum(s1[(x[1],x[0])] for x in oo if x[1]==day)/len(daily[day]) for day in dates)/len(dates),"delta_augmented_minus_baseline_mse":delta,"moving_block_ci95":[lo,hi],"bootstrap":{"replicates":5000,"block_months":3,"seed":20261210}},"limitations":["Current-catalogue survivor cohort, not historical point-in-time universe.","UTC month-end is not verified to be local session close for every product.","No direct flow data; rebalancing is a proposed mechanism, not observed.","No trading costs or execution simulation.","Source and historical-universe acceptance remain NOT_ESTABLISHED."]}
    Path(a.out).write_text(json.dumps(result,indent=2,sort_keys=True)+"\n"); print(json.dumps(result,indent=2,sort_keys=True))
if __name__=="__main__": main()
