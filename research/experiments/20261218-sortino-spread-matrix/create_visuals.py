#!/usr/bin/env python3
"""Create display-only figures from committed matrix and equity-curve CSVs."""
from __future__ import annotations
import argparse, csv, json
from pathlib import Path
import numpy as np
import matplotlib.pyplot as plt


def main() -> None:
    ap=argparse.ArgumentParser()
    ap.add_argument('--results-dir',type=Path,required=True)
    root=ap.parse_args().results_dir
    summary=json.loads((root/'RESULTS.json').read_text(encoding='utf-8'))
    best=summary['best']
    raw=summary['top_all_defined_sortino']
    raw_eligible=raw.get('status') in ('COMPUTED','COMPUTED_PARTIAL','NAV_EXHAUSTED')

    # Display-only clipping protects color contrast; numeric source matrix is untouched.
    with (root/'SORTINO_MATRIX.csv').open(newline='',encoding='utf-8') as f:
        rd=csv.reader(f); next(rd); matrix=[]
        for row in rd:
            vals=[]
            for v in row[1:]:
                if not v: vals.append(np.nan)
                elif v.lower() in ('infinity','inf'): vals.append(np.inf)
                elif v.lower() in ('-infinity','-inf'): vals.append(-np.inf)
                else: vals.append(float(v))
            matrix.append(vals)
    a=np.asarray(matrix,dtype=float)
    finite=a[np.isfinite(a)]
    lo=float(np.nanpercentile(finite,1)); hi=float(np.nanquantile(finite,0.995))
    plot=np.where(np.isfinite(a),np.clip(a,lo,hi),np.nan)
    fig,ax=plt.subplots(figsize=(12,9))
    im=ax.imshow(plot,origin='lower',aspect='auto',extent=(0.5,366.5,0.5,366.5),vmin=lo,vmax=hi)
    ax.set_xlabel('Holding period (days)')
    ax.set_ylabel('Sortino lookback (days)')
    ax.set_title('MEXC inverse-volatility Sortino spread matrix\nDisplay clipped at 1st–99.5th percentiles; full values in CSV')
    fig.colorbar(im,ax=ax,label='Annualized Sortino')
    fig.tight_layout(); fig.savefig(root/'SORTINO_MATRIX_HEATMAP.png',dpi=180); plt.close(fig)

    def draw_curve(csv_name:str,png_name:str,title:str,subtitle:str)->None:
        rows=list(csv.DictReader((root/csv_name).open(newline='',encoding='utf-8')))
        observed=[r for r in rows if r['equity_index']!='']
        x=np.arange(len(observed)); dates=[r['date_utc'] for r in observed]
        equity=np.array([float(r['equity_index']) for r in observed])
        fig,ax=plt.subplots(figsize=(12,5))
        ax.plot(x,equity)
        ax.set_title(title+'\n'+subtitle)
        ax.set_xlabel('Observed daily return index')
        ax.set_ylabel('Equity index (initial = 1.0)')
        ax.grid(True)
        if len(dates):
            ticks=np.linspace(0,len(dates)-1,min(9,len(dates)),dtype=int)
            ax.set_xticks(ticks); ax.set_xticklabels([dates[i] for i in ticks],rotation=30,ha='right')
        fig.tight_layout(); fig.savefig(root/png_name,dpi=180); plt.close(fig)

    best_title=f"Best evidence-eligible Sortino — {best['lookback_days']}d lookback / {best['holding_period_days']}d hold"
    diag=summary['best_position_diagnostics']
    best_subtitle=(f"1.0× initial gross; fixed quantities; {diag['selected_position_blocks']} full scheduled blocks; "
                   f"max gross/current NAV {diag['maximum_gross_exposure_to_current_equity_observed']:,.1f}×")
    draw_curve('BEST_EQUITY_CURVE.csv','BEST_EQUITY_CURVE.png',best_title,best_subtitle)

    same_as_best=(int(raw['lookback_days'])==int(best['lookback_days']) and int(raw['holding_period_days'])==int(best['holding_period_days']))
    raw_state='evidence-eligible' if raw_eligible else 'evidence-ineligible'
    raw_title=f"Raw all-defined Sortino winner — {raw['lookback_days']}d lookback / {raw['holding_period_days']}d hold ({raw_state})"
    raw_subtitle=("Same parameter pair as the best evidence-eligible result" if same_as_best
                  else f"{raw['valid_daily_observations']} observations; {raw['calendar_daily_coverage']:.2%} coverage")
    draw_curve('BEST_RAW_SORTINO_EQUITY_CURVE.csv','BEST_RAW_SORTINO_EQUITY_CURVE.png',raw_title,raw_subtitle)

if __name__=='__main__': main()
