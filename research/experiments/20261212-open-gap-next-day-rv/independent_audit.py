#!/usr/bin/env python3
"""Independent NumPy least-squares and circular date-block reproduction.
Run analyze.py first; it deterministically creates paired_panel.csv from the
exact pinned archive. This independent path does not import the primary model.
"""
import json,numpy as np,pandas as pd
d=pd.read_csv("paired_panel.csv",parse_dates=["date"])
cut=pd.Timestamp("2025-02-28",tz="UTC")
tr=d[d.date<cut-pd.Timedelta(days=1)]
te=d[d.date>=cut]
xb=np.log(tr.base.to_numpy()); xa=np.column_stack([xb,np.log1p(tr.gap.to_numpy())]); y=np.log(tr.target.to_numpy())
Db=np.column_stack([np.ones(len(xb)),xb]); Da=np.column_stack([np.ones(len(xa)),xa])
bb=np.linalg.lstsq(Db,y,rcond=None)[0]; ba=np.linalg.lstsq(Da,y,rcond=None)[0]
sb=np.exp(y-Db@bb).mean(); sa=np.exp(y-Da@ba).mean()
xtb=np.log(te.base.to_numpy()); xta=np.column_stack([xtb,np.log1p(te.gap.to_numpy())])
pb=np.exp(np.column_stack([np.ones(len(te)),xtb])@bb)*sb
pa=np.exp(np.column_stack([np.ones(len(te)),xta])@ba)
qb=np.log(pb)+te.target.to_numpy()/pb; qa=np.log(pa)+te.target.to_numpy()/pa
z=pd.DataFrame({"date":te.date.to_numpy(),"b":qb,"a":qa}).groupby("date").mean(); v=(z.a-z.b).to_numpy()
rng=np.random.default_rng(20261212); boot=[]
for _ in range(5000):
 st=rng.integers(0,len(v),size=int(np.ceil(len(v)/7)))
 ix=np.concatenate([(x+np.arange(7))%len(v) for x in st])[:len(v)]
 boot.append(v[ix].mean())
res={"baseline_coef":bb.tolist(),"augmented_coef":ba.tolist(),"smearing":[float(sb),float(sa)],"baseline_qlike":float(z.b.mean()),"augmented_qlike":float(z.a.mean()),"delta":float(v.mean()),"ci95":np.quantile(boot,[.025,.975]).tolist(),"train_rows":len(tr),"oos_rows":len(te),"oos_dates":len(v),"train_nonzero_gaps":int((tr.gap!=0).sum()),"oos_nonzero_gaps":int((te.gap!=0).sum())}
print(json.dumps(res,indent=2))
