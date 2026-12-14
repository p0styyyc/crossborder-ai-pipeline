"""MCP server: expose the pipeline as tools any MCP client (Claude, Cursor,
agent frameworks) can call. Built on FastMCP.

Tools:
- screen_products(csv_path)      -> ranked candidates with verdicts
- analyze_ads(csv_path)          -> per-keyword ACOS actions + summary
- generate_listing(card_path)    -> flat-file CSV path + row count
- ops_report(sales_csv, ads_csv) -> markdown operations report
- optimize_keywords(terms_csv, current_copy) -> backend-term + negative candidates
- check_main_image(image_path)   -> pure-white / square QC verdict
"""
import sys, os
sys.path.insert(0, os.path.dirname(__file__))
from fastmcp import FastMCP
import scoring, acos, listing, keywords, image_qc, ingest, llm_copy, rag, report as report_mod

mcp = FastMCP("crossborder-ai-pipeline")

@mcp.tool()
def screen_products(csv_path: str) -> list[dict]:
    """Score and rank candidate products for cross-border potential."""
    return [{k: r[k] for k in ("product", "score", "margin_pct", "verdict")}
            for r in scoring.screen(csv_path)]

@mcp.tool()
def analyze_ads(csv_path: str) -> dict:
    """Analyze an Amazon Ads report: ACOS/CTR/CVR + SCALE/PAUSE/REWRITE calls."""
    rows = acos.analyze(csv_path)
    return {"summary": acos.summary(rows),
            "keywords": [{k: r[k] for k in ("keyword", "acos", "ctr", "cvr", "action")} for r in rows]}

@mcp.tool()
def generate_listing(fact_card_path: str, out_path: str = "output/listing_flatfile.csv") -> dict:
    """Generate an Amazon flat-file CSV from a product fact card (limits enforced)."""
    import json, csv
    card = json.load(open(fact_card_path, encoding="utf-8"))
    rows = listing.build_rows(card)
    os.makedirs(os.path.dirname(out_path) or ".", exist_ok=True)
    with open(out_path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader(); w.writerows(rows)
    return {"rows": len(rows), "path": out_path}

@mcp.tool()
def ops_report(sales_csv: str, ads_csv: str) -> str:
    """Build a store operations report with advertising actions and next steps."""
    return report_mod.build_report(sales_csv, ads_csv)

@mcp.tool()
def optimize_keywords(search_terms_csv: str, current_copy: str) -> dict:
    """Recommend backend terms + negative keywords from a search-term report.
    Recommendations only — a human approves before anything changes."""
    cands = keywords.backend_candidates(search_terms_csv, current_copy)
    return {"backend_terms_packed": keywords.pack_backend_terms(cands),
            "candidates": cands,
            "negative_candidates": keywords.negative_candidates(search_terms_csv)}

@mcp.tool()
def check_main_image(image_path: str) -> dict:
    """QC gate: main image must be square with pure-white (255) corners."""
    r = image_qc.check_main_image(image_path)
    return {"pass": r["pass"], "square": r["square"], "pure_white": r["pure_white"],
            "corners": {k: list(v) for k, v in r["corners"].items()}}

@mcp.tool()
def ingest_amazon_ads(raw_csv: str, out_csv: str = "output/ads_normalized.csv") -> dict:
    """Normalize a real Sponsored Products search-term export into pipeline schema."""
    rows = ingest.ingest_search_term_report(raw_csv)
    ingest.write_csv(rows, out_csv)
    return {"rows": len(rows), "path": out_csv}

@mcp.tool()
def ingest_amazon_sales(raw_csv: str, out_csv: str = "output/sales_normalized.csv") -> dict:
    """Normalize a real Business Reports by-SKU export into pipeline schema."""
    rows = ingest.ingest_business_report(raw_csv)
    ingest.write_csv(rows, out_csv)
    return {"rows": len(rows), "path": out_csv}

@mcp.tool()
def generate_copy(fact_card_path: str) -> dict:
    """LLM-generate listing title/highlights from a fact card (limits + no-invention enforced)."""
    import json
    card = json.load(open(fact_card_path, encoding="utf-8"))
    return llm_copy.generate_copy(card)

@mcp.tool()
def interpret_report(report_markdown: str) -> str:
    """LLM-interpret an ops report: top findings + single most important next action."""
    return llm_copy.interpret_report(report_markdown)

_KB_CACHE = {}

def _kb(docs_dir: str):
    if docs_dir not in _KB_CACHE:
        _KB_CACHE[docs_dir] = rag.KnowledgeBase(docs_dir)
    return _KB_CACHE[docs_dir]

@mcp.tool()
def rag_search(question: str, docs_dir: str = "data/knowledge_base", k: int = 3) -> list[dict]:
    """Search the store SOP/policy knowledge base; returns ranked chunks with scores."""
    return [{k_: h[k_] for k_ in ("source", "chunk_id", "score", "text")}
            for h in _kb(docs_dir).search(question, k=k)]

@mcp.tool()
def rag_answer(question: str, docs_dir: str = "data/knowledge_base") -> dict:
    """Answer from the knowledge base with citations; refuses when evidence is weak."""
    r = rag.answer(_kb(docs_dir), question)
    return {"answer": r["answer"], "citations": r["citations"], "source": r["source"]}

if __name__ == "__main__":
    # Keep this at the very end: mcp.run() blocks, so any tool defined after
    # it would never register. (Regression: ingest/LLM tools once sat below
    # this block and were unreachable when the server was run directly.)
    mcp.run()

import agent as agent_mod

@mcp.tool()
def run_agent(request: str) -> dict:
    """Run the orchestrated agent layer: intent detection -> plan -> tools -> validation."""
    return agent_mod.run(request)
