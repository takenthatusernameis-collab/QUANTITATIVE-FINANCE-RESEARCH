# Session report — DOL state-IUR first-release source screen

- **Timestamp:** 2026-12-01T13:25:06Z
- **Starting main:** 5288928736cb53d88b082b9b6927fddd65f1944d
- **Task:** Discover a materially distinct, source-feasible research candidate after the previous bounded workstreams closed.
- **Research status:** Source screen only; no hypothesis admitted, no model fitted, no backtest run.
- **Daily empirical-backtest KPI:** Already met by the distinct H.4.1 run #46545607461. Its backtest and persist-evidence jobs completed successfully; the result manifest records a completed real-data backtest and a frozen-specification rejection. This source-only work is not counted as another backtest.

## 1. Candidate discovered

**IDEA — NOT ADMITTED:** Cross-state dispersion in first-release state insured-unemployment rates (IUR) may add information about the next five sessions' realized equity–Treasury correlation beyond recent realized correlation and aggregate labor-market conditions.

Candidate ID: **QFR-2026-12-01-DOL-STATE-IUR-DISPERSION-EQUITY-BOND-CORR-01**.

The proposed information mechanism is geographic heterogeneity in insured unemployment, not the cross-industry layoffs-and-quits spread in the existing unadmitted JOLTS idea. The candidate also proposes a different outcome—equity–Treasury co-movement rather than broad-market realized variance. This is a material source and target distinction, but it does not establish novelty or predictive value.

## 2. Source semantics found

The official [DOL weekly claims archive](https://oui.doleta.gov/unemploy/claims_arch.asp) states that prior weekly news releases are available through its archive tool and that releases are normally published Thursday at 8:30 a.m. Eastern, with federal-holiday exceptions.

Four cross-era official PDF anchors were located:

| Release date | Official PDF | State-IUR observation week |
|---|---|---|
| 2015-07-02 | [2015-07-02 release](https://oui.doleta.gov/press/2015/070215.pdf) | 2015-06-13 |
| 2020-01-02 | [2020-01-02 release](https://oui.doleta.gov/press/2020/010220.pdf) | 2019-12-14 |
| 2025-01-02 | [2025-01-02 release](https://oui.doleta.gov/press/2025/010225.pdf) | 2024-12-14 |
| 2026-11-25 | [2026-11-25 release](https://oui.doleta.gov/press/2026/112526.pdf) | 2026-11-07 |

The 2026 sample is a Wednesday release shifted for Thanksgiving. Its first page explicitly records 8:30 a.m. Eastern on November 25, 2026.

The state-IUR observation is **18–19 calendar days old at release** across the four anchors (the accompanying initial-claims week is 11–12 days old). DOL technical notes state that continued claims are not a leading indicator: they roughly coincide with economic cycles at peaks and lag at troughs. This is a material weakness for a five-session market-correlation forecast. The candidate is therefore a slow-moving spatial-stress hypothesis, not a timely labor-market shock signal, and may be closed if the lag undermines the mechanism.

The relevant state-IUR table is the later ETA-539/state-of-residence table in the release PDF, not the earlier ETA-538 advance state-claims table. DOL's technical notes explain that ETA-538 reports by the state liable for payment before interstate sorting, while ETA-539 is the following-week report reflecting claimants by state of residence. The table's STATE (%) field is an insured-unemployment rate and is documented as not seasonally adjusted.

The PDF also warns that over-the-week change columns reflect revisions to prior-week state submissions. A point-in-time panel must therefore use the current first-published value from each archived PDF and must not treat the later revision columns as first-release data.

Official reference points:
- [DOL archive and publication schedule](https://oui.doleta.gov/unemploy/claims_arch.asp)
- [2015 release introducing the advance state-level table](https://oui.doleta.gov/press/2015/070215.pdf)
- [2020 archived release and ETA-539 state table](https://oui.doleta.gov/press/2020/010220.pdf)
- [2025 archived release and ETA-539 state table](https://oui.doleta.gov/press/2025/010225.pdf)
- [2026 holiday-shifted archived release](https://oui.doleta.gov/press/2026/112526.pdf)

## 3. Novelty and limitations

Adjacent literature establishes that geography matters in labor-market dynamics and asset pricing, but does not establish the proposed weekly first-release state-IUR-to-equity–Treasury-correlation forecast:
- Korniotis and Kumar (2013), [State-Level Business Cycles and Local Return Predictability](https://doi.org/10.1111/jofi.12017).
- Fogli, Hill and Perri (2013), [The Geography of the Great Recession](https://doi.org/10.1086/669195).
- Kilic and Wachter (2018), [Risk, Unemployment, and the Stock Market](https://doi.org/10.1093/rfs/hhy008).

The candidate is related to the existing JOLTS labor-dispersion idea, so the preregistration must explicitly test whether the geography/state-IUR information adds something materially different from industry-level layoffs and quits. It must not be presented as automatically novel.

The four PDFs are only sample anchors. They do not prove complete weekly archive coverage, stable state panels, missingness, first-release immutability, full holiday-adjusted publication history or market-target feasibility. No target data were downloaded or accepted in this session.

## 4. Bounded source-preflight task

Created DOL-STATE-IUR-ARCHIVE-PREFLIGHT as a LOW-difficulty, two-cycle source-only task:

- Start: 2026-12-01T13:25:06Z
- Implementation deadline: 2026-12-02T13:25:06Z
- Final source-feasibility conclusion: 2026-12-03T13:25:06Z

The first workflow samples the four PDFs, verifies release timestamps and ETA-539 table semantics, records PDF hashes and persists only a metadata manifest. Full archive coverage and the market target remain separate acceptance gates. If they cannot be established by the hard deadline, close INCONCLUSIVE/INFEASIBLE; do not infer a performance NO-GO.

## 5. Final disposition

- Candidate: IDEA — NOT ADMITTED.
- Source: SAMPLE_ONLY pending the four-PDF runner preflight and full-history audit.
- Target: UNKNOWN / NOT ACCEPTED.
- Hypothesis timebox: not started; admission is prohibited until source and target acceptance.
- Model/backtest: not authorized.
- Daily KPI: already met by H.4.1 run #46545607461.
- Live trading or capital deployment: none.
