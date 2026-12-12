"""Deterministic integrity and result-regression checks."""
import hashlib, json, zipfile, pathlib
def test_pinned_archive_sha_and_crc():
    p=pathlib.Path("mexc-archive-48133793141.zip")
    assert hashlib.sha256(p.read_bytes()).hexdigest()=="eb205261bbfae43945414a1a264e729cee93ceeb6dc6830fff6f794ab1d9d9de"
    with zipfile.ZipFile(p) as z: assert z.testzip() is None
def test_cohort_and_scope():
    with zipfile.ZipFile("mexc-archive-48133793141.zip") as z:
        cat=json.loads(z.read("raw/contract_detail.json"))["data"]
    rows=[r for r in cat if r.get("futureType")==1 and r.get("positionOpenType") in (2,3) and r.get("state")==0 and r.get("apiAllowed") is not False and r.get("symbol")]
    assert len(rows)==1167
def test_frozen_disposition_and_uncertainty():
    r=json.load(open("RESULTS.json"))
    assert r["disposition"]=="TEST_COMPLETED_REJECT"
    assert r["augmented_minus_baseline"]>0
    assert r["block_bootstrap"]["ci95"][0]>0
    assert r["protected_256_panel_indices_584_730_accessed"] is False
def test_gap_feature_is_sparse_and_shifted():
    r=json.load(open("RESULTS.json"))
    assert r["development_nonzero_gap_rows"]==14
    assert r["oos_nonzero_gap_rows"]==1037
    assert r["oos_gap_prevalence"]>20*r["development_gap_prevalence"]
