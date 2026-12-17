"""Web console for the CrossBorder AI Operations Platform.

A thin FastAPI layer over the same modules the MCP tools and the CLI demo
use — no business logic lives here. It serves a single-page dashboard
(static/index.html) plus JSON endpoints for the agent console, the pipeline
panels, main-image QC upload and the RAG knowledge base.

Honest scope (same as the README): the bundled data/ files are sample data
for demonstration and tests, not real store data. The listing-production
stage was validated on a real product (8 colours x 5 sizes = 40 SKUs);
spend-affecting outputs keep their REQUIRES_HUMAN_CONFIRMATION flags, and
unknown agent intents refuse instead of improvising.

Run:  uvicorn web.app:app --reload   (from the repository root)
"""
import json
import os
import sys
import tempfile

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(BASE, "src"))

from fastapi import FastAPI, UploadFile
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

import acos
import agent as agent_mod
import image_qc
import listing
import rag
import report as report_mod
import scoring

DATA = os.path.join(BASE, "data")
STATIC = os.path.join(BASE, "web", "static")
D = lambda p: os.path.join(DATA, p)

KB = rag.KnowledgeBase(D("knowledge_base"))

app = FastAPI(title="CrossBorder AI Operations Platform — Web Console")
app.mount("/static", StaticFiles(directory=STATIC), name="static")


@app.get("/")
def index():
    return FileResponse(os.path.join(STATIC, "index.html"))


@app.get("/api/meta")
def meta():
    return {
        "stages": 9,
        "mcp_tools": 13,
        "agents": sorted({a for _, a in agent_mod.INTENTS.values()}),
        "intents": sorted(agent_mod.INTENTS.keys()),
        "data_label": "Bundled sample data; listing stage validated on a real 40-SKU product",
    }


class AgentRequest(BaseModel):
    request: str


@app.post("/api/agent/run")
def agent_run(body: AgentRequest):
    """Run one request through the orchestration layer (trace included)."""
    return agent_mod.run(body.request, data_dir=DATA)


@app.get("/api/screening")
def screening():
    return {"rows": scoring.screen(D("candidates.csv"))}


@app.get("/api/ads")
def ads():
    rows = acos.analyze(D("ad_report.csv"))
    return {"summary": acos.summary(rows), "rows": rows}


@app.get("/api/listing")
def listing_panel():
    card = json.load(open(D("fact_card.json"), encoding="utf-8"))
    rows = listing.build_rows(card)  # raises if a platform limit is violated
    return {
        "title": card["title"],
        "title_len": len(card["title"]),
        "title_limit": 75,
        "highlights": card["highlights"],
        "highlights_len": len(card["highlights"]),
        "highlights_limit": 125,
        "backend_bytes": len(card["backend_terms"].encode("utf-8")),
        "backend_limit": 249,
        "sku_rows": len(rows),
        "sample_rows": rows[:5],
    }


@app.post("/api/image-qc")
async def image_qc_endpoint(file: UploadFile):
    """Measure the four corner pixels of an uploaded main image (spec: 255)."""
    suffix = os.path.splitext(file.filename or "image.png")[1] or ".png"
    with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
        tmp.write(await file.read())
        path = tmp.name
    try:
        r = image_qc.check_main_image(path)
    finally:
        os.unlink(path)
    return {
        "size": list(r["size"]),
        "square": r["square"],
        "corners": {k: list(v) for k, v in r["corners"].items()},
        "pure_white": r["pure_white"],
        "pass": r["pass"],
    }


class RagRequest(BaseModel):
    question: str


@app.post("/api/rag/ask")
def rag_ask(body: RagRequest):
    r = rag.answer(KB, body.question)
    return {"answer": r["answer"], "citations": r["citations"], "source": r["source"]}


@app.get("/api/rag/eval")
def rag_eval():
    return rag.evaluate(KB, D("knowledge_base/eval_qa.json"))


@app.get("/api/report")
def ops_report():
    return {"markdown": report_mod.build_report(D("sales_report.csv"), D("ad_report.csv"))}
