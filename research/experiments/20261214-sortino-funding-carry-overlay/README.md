# Sortino + realized funding carry experiment

- Frozen design: PREREGISTRATION.md
- Results: RESULTS.md
- Machine-readable results: RESULTS.json
- MEXC data-pipeline architecture notes: DATA_PIPELINE_REUSE.md
- Independent reproduction: INDEPENDENT_REPRODUCTION.md
- Independent machine-readable audit: INDEPENDENT_REPRODUCTION.json

Run the primary calculation:

    python research/mexc_sortino_funding_overlay.py --archive /path/to/mexc-pinned-all-category-run-48133793141.zip --output-dir /path/to/sortino-funding-results

Run focused tests:

    pytest -q research/test_mexc_sortino_funding_overlay.py

The analysis is offline. It does not call MEXC, start a workflow or modify a simulation.
