"""Web console tests: the FastAPI layer must stay a thin, honest shell
over the pipeline modules — same flags, same refusals, same limits."""
import io
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from fastapi.testclient import TestClient
from PIL import Image

from web.app import app

client = TestClient(app)


def test_index_serves_dashboard():
    r = client.get("/")
    assert r.status_code == 200
    assert "CrossBorder AI Operations Platform" in r.text


def test_meta_reports_aligned_numbers():
    d = client.get("/api/meta").json()
    assert d["stages"] == 9
    assert d["mcp_tools"] == 13
    assert "sample" in d["data_label"]


def test_agent_run_ads_keeps_human_confirmation_flag():
    d = client.post("/api/agent/run", json={"request": "帮我分析广告 ACOS"}).json()
    assert d["status"] == "ok"
    assert d["trace"]["intent"] == "analyze_ads"
    assert d["validation"]["flag"] == "REQUIRES_HUMAN_CONFIRMATION"


def test_agent_refuses_unknown_intent():
    d = client.post("/api/agent/run", json={"request": "帮我写一首诗"}).json()
    assert d["status"] == "refused"
    assert len(d["capabilities"]) >= 6


def test_screening_rows_have_verdicts():
    rows = client.get("/api/screening").json()["rows"]
    assert rows
    assert all(r["verdict"] in {"PURSUE", "WATCH", "PASS"} for r in rows)


def test_listing_respects_platform_limits():
    d = client.get("/api/listing").json()
    assert d["title_len"] <= d["title_limit"] == 75
    assert d["highlights_len"] <= d["highlights_limit"] == 125
    assert d["backend_bytes"] <= d["backend_limit"] == 249
    assert d["sku_rows"] == 40


def _png_bytes(corner=(255, 255, 255), size=(200, 200)):
    img = Image.new("RGB", size, (255, 255, 255))
    img.putpixel((0, size[1] - 1), corner)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def test_image_qc_passes_pure_white():
    r = client.post("/api/image-qc", files={"file": ("ok.png", _png_bytes(), "image/png")})
    d = r.json()
    assert d["pass"] is True
    assert d["corners"]["bottom_left"] == [255, 255, 255]


def test_image_qc_rejects_near_white_249():
    r = client.post("/api/image-qc", files={"file": ("bad.png", _png_bytes((249, 249, 249)), "image/png")})
    d = r.json()
    assert d["pass"] is False
    assert d["pure_white"] is False
    assert d["corners"]["bottom_left"] == [249, 249, 249]


def test_rag_ask_cites_and_refuses():
    hit = client.post("/api/rag/ask", json={"question": "主图背景 249 可以吗？"}).json()
    assert hit["citations"], "expected a cited answer"
    miss = client.post("/api/rag/ask", json={"question": "量子计算机的退相干时间是多少"}).json()
    assert miss["citations"] == []


def test_rag_eval_hit_at_3():
    d = client.get("/api/rag/eval").json()
    assert d["cases"] == 9
    assert d["hit_at_k"] == 1.0


def test_report_markdown_present():
    md = client.get("/api/report").json()["markdown"]
    assert "ACOS" in md
