import sys, os, json
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
import scoring, acos, listing

DATA = os.path.join(os.path.dirname(__file__), "..", "data")

def test_screening_ranks_and_verdicts():
    rows = scoring.screen(os.path.join(DATA, "candidates.csv"))
    assert rows[0]["score"] >= rows[-1]["score"]
    assert all(r["verdict"] in ("PURSUE", "WATCH", "PASS") for r in rows)

def test_acos_actions():
    rows = acos.analyze(os.path.join(DATA, "ad_report.csv"))
    by_kw = {r["keyword"]: r for r in rows}
    assert by_kw["cheap sequin top"]["action"] == "PAUSE"   # ACOS 102%
    assert by_kw["sequin top women"]["action"] == "SCALE"   # ACOS 25%, 96 orders

def test_listing_limits_enforced():
    card = json.load(open(os.path.join(DATA, "fact_card.json"), encoding="utf-8"))
    rows = listing.build_rows(card)
    assert len(rows) == 40  # 8 colours x 5 sizes
    bad = dict(card, title="x" * 76)
    try:
        listing.build_rows(bad)
        raise AssertionError("over-limit title must be rejected")
    except ValueError:
        pass

def test_unknown_specs_stay_blank():
    card = json.load(open(os.path.join(DATA, "fact_card.json"), encoding="utf-8"))
    rows = listing.build_rows(card)
    assert all(r["fabric"] == "" for r in rows)  # never invented
