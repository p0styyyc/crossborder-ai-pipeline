import sys, os, json
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
import ingest, llm_copy

DATA = os.path.join(os.path.dirname(__file__), "..", "data")

def test_search_term_ingest_handles_currency_and_commas():
    rows = ingest.ingest_search_term_report(os.path.join(DATA, "real", "search_term_report_sample.csv"))
    assert rows[0]["keyword"] == "sequin top women"
    assert rows[0]["impressions"] == 45200
    assert rows[0]["sales_gbp"] == 1919.04

def test_business_report_ingest():
    rows = ingest.ingest_business_report(os.path.join(DATA, "real", "business_report_sample.csv"))
    assert rows[0]["sku"] == "SEQ-EME-M" and rows[0]["units"] == 142
    assert rows[0]["revenue_gbp"] == 2838.58

def test_llm_copy_mock_is_labelled_and_valid():
    card = json.load(open(os.path.join(DATA, "fact_card.json"), encoding="utf-8"))
    copy = llm_copy.generate_copy(card)
    assert "mock" in copy["source"]
    assert len(copy["title"]) <= 75 and len(copy["highlights"]) <= 125

def test_llm_copy_rejects_invented_specs():
    card = json.load(open(os.path.join(DATA, "fact_card.json"), encoding="utf-8"))
    bad = {"title": "Women's Cotton Sequin Top", "highlights": "Machine wash cold"}
    try:
        llm_copy._validate(bad, card)
        raise AssertionError("invented fabric/care specs must be rejected")
    except ValueError:
        pass

def test_interpret_report_mock():
    out = llm_copy.interpret_report("# Store Operations Report\n- ACOS 31.9%")
    assert "mock" in out
