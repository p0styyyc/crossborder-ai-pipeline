import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
import keywords
from PIL import Image
import image_qc

DATA = os.path.join(os.path.dirname(__file__), "..", "data")
COPY = ("Women's Sequin Top, Short Sleeve Scoop Neck Sparkly Party Blouse "
        "Relaxed fit with soft lining, Christmas party, New Year's Eve, "
        "birthday night out, concert, 8 colours, sizes S-XXL "
        "sparkly blouse glitter top party outfit evening wear sequin shirt womens club top festive top")


def test_backend_candidates_find_missing_converting_words():
    cands = keywords.backend_candidates(os.path.join(DATA, "search_terms.csv"), COPY)
    words = {w for c in cands for w in c["missing_words"]}
    assert "disco" not in words          # zero orders -> not a candidate
    assert all(c["orders"] >= 1 for c in cands)


def test_pack_respects_249_byte_limit():
    cands = keywords.backend_candidates(os.path.join(DATA, "search_terms.csv"), COPY)
    packed = keywords.pack_backend_terms(cands)
    assert len(packed.encode("utf-8")) <= 249


def test_negative_candidates_are_spend_without_orders():
    negs = keywords.negative_candidates(os.path.join(DATA, "search_terms.csv"))
    terms = {n["search_term"] for n in negs}
    assert "cheap disco shirt" in terms
    assert "sequin top women" not in terms


def test_image_qc_rejects_near_white(tmp_path):
    img = Image.new("RGB", (100, 100), (249, 249, 249))
    p = str(tmp_path / "near_white.png")
    img.save(p)
    assert image_qc.check_main_image(p)["pass"] is False


def test_image_qc_accepts_pure_white_square(tmp_path):
    img = Image.new("RGB", (100, 100), (255, 255, 255))
    p = str(tmp_path / "pure.png")
    img.save(p)
    assert image_qc.check_main_image(p)["pass"] is True
