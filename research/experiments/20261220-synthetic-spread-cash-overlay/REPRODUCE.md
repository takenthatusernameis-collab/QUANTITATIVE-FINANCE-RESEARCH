# Reproduction

The accompanying research bundle contains the exact Python experiment script, requirements, full baseline and overlay panels, reports and QA manifest.

Input archive: GitHub Actions artifact 16212166674 from acquisition run 48133793141. The script verifies the pinned SHA-256 before reading any data.

Run with Python 3.11+ and NumPy:

    python -m pip install -r requirements.txt
    QFR_ARCHIVE=/path/to/mexc-historical-acquisition-48133793141.zip QFR_OUT=/path/to/output python run_cash_overlay.py

The experiment runs offline and makes no exchange requests.