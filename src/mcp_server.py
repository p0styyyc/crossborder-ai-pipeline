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
import scoring, acos, listing, keywords, image_qc, report as report_mod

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

if __name__ == "__main__":
    mcp.run()

import ingest, llm_copy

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
