# Classifier parity audit — pinned MEXC archive

**Source:** Actions run 48133793141 / artifact 16212166674  
**ZIP SHA-256:** `eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de`  
**Universe:** exact Trend Quality active-cross-margin predicate; 1,167 of 1,180 perpetual catalogue records.

## Literal function comparison

The two functions are not equivalent classifiers.

- `research/mexc_data_completion.py::classify_mexc_category` uses MEXC market-zone tokens (for example `mc-trade-zone-stock`, `usstocks`, `hkstocks`) and numeric `typeLabel` codes, with equity checked before crypto.
- `research/build_mexc_cross_margin_universe.py::classify_asset_class` uses broad text substrings and checks crypto first. Terms such as `mainly`, `ai`, `infrastructure`, `stock`, and `share` can therefore produce materially different assignments when present in the same descriptive metadata.

Applying both functions literally to the same 1,167 raw catalogue records produced:

| Data-completion classifier | Count |
|---|---:|
| crypto_digital_asset | 401 |
| equity_stock_etf | 552 |
| commodity_energy | 22 |
| fx | 7 |
| unclassified | 185 |

| Cross-margin builder classifier | Count |
|---|---:|
| crypto | 775 |
| equity | 162 |
| commodity | 21 |
| fx | 6 |
| unclassified | 203 |

The cross-tabulation is:

| Data-completion \ Builder | crypto | equity | commodity | fx | unclassified |
|---|---:|---:|---:|---:|---:|
| crypto_digital_asset | 383 | 0 | 0 | 0 | 18 |
| equity_stock_etf | 390 | 162 | 0 | 0 | 0 |
| commodity_energy | 1 | 0 | 21 | 0 | 0 |
| fx | 1 | 0 | 0 | 6 | 0 |
| unclassified | 0 | 0 | 0 | 0 | 185 |

**976 of 1,167 symbols (83.63%) receive different labels.** The primary source of divergence is classifier logic and precedence, not different instrument membership. The 1,167 eligible symbol set itself is identical because both analyses used the exact raw-catalogue eligibility predicate.

## Historical summary discrepancy

The previously published 776 crypto / 162 equity / 22 commodity / 6 FX / 201 unclassified summary matches neither literal function exactly: the builder function yields 775 / 162 / 21 / 6 / 203 on this archive. The one-contract crypto difference and two-contract commodity/unclassified differences from the old summary remain unexplained; do not silently rewrite old result files or infer which label was intended.

The weekend-lull test used the data-completion classifier and its 401-symbol crypto cohort. Its result remains scoped to that exact cohort. Other experiments that used the builder classifier must retain their original labels and outputs. No retrospective cohort relabeling or outcome recalculation is authorized by this audit.

## Required policy

For future category-dependent work, select one explicitly named classifier version before outcomes, preserve its symbol-level mapping and hash, and report both raw metadata and classifier-derived labels. Do not treat either function as ground truth for MEXC asset identity. Prefer retaining category as descriptive metadata unless the economic hypothesis requires category grouping. The discrepancy does not affect the category-independent volatility-of-volatility test.

Source acceptance and historical-universe acceptance remain **NOT_ESTABLISHED**.
