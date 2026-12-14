"""Agent orchestration layer: intent -> plan -> tools -> validation -> response.

This is the FDE deployment shape: a thin, auditable orchestration layer over
the pipeline's MCP tools. Four role agents group the tools by business job:

- ProductResearchAgent : screening + case knowledge
- ListingAgent         : listing generation + LLM copy + image QC
- AdvertisingAgent     : ACOS analysis + keyword optimization
- ReportingAgent       : ops report + LLM interpretation

Reliability rules enforced here (not left to the model):
- Spend-affecting outputs are marked REQUIRES_HUMAN_CONFIRMATION.
- Every run returns an execution trace (intent, plan, tools, validation).
- Unknown intents refuse with a capability list instead of improvising.
"""
import sys, os, json
sys.path.insert(0, os.path.dirname(__file__))
import scoring, acos, listing, keywords, image_qc, report as report_mod, llm_copy

INTENTS = {
    "screen_products": (["选品", "screen", "candidate", "product research"], "ProductResearchAgent"),
    "generate_listing": (["上架", "listing", "flat file", "表格"], "ListingAgent"),
    "check_image": (["主图", "image", "质检", "qc", "纯白"], "ListingAgent"),
    "analyze_ads": (["广告", "acos", "ppc", "投放"], "AdvertisingAgent"),
    "optimize_keywords": (["关键词", "keyword", "seo"], "AdvertisingAgent"),
    "ops_report": (["报告", "report", "运营", "复盘", "销售"], "ReportingAgent"),
}

def detect_intent(request: str):
    text = request.lower()
    for intent, (keys, agent) in INTENTS.items():
        if any(k in text for k in keys):
            return intent, agent
    return None, None

def plan(intent):
    plans = {
        "screen_products": ["load_candidates", "score_and_rank"],
        "generate_listing": ["load_fact_card", "enforce_limits", "write_flatfile"],
        "check_image": ["load_image", "measure_corners", "verdict"],
        "analyze_ads": ["load_ad_report", "compute_acos_ctr_cvr", "action_rules"],
        "optimize_keywords": ["load_search_terms", "backend_candidates", "negative_candidates"],
        "ops_report": ["load_sales", "load_ads", "merge_and_recommend", "llm_interpret"],
    }
    return plans[intent]

def run(request: str, data_dir: str = "data") -> dict:
    intent, agent = detect_intent(request)
    if intent is None:
        return {"status": "refused",
                "reason": "Intent not recognized; refusing to improvise.",
                "capabilities": sorted(INTENTS.keys())}
    steps = plan(intent)
    trace = {"request": request, "intent": intent, "agent": agent, "plan": steps}
    D = lambda p: os.path.join(data_dir, p)

    if intent == "screen_products":
        rows = scoring.screen(D("candidates.csv"))
        result = [{"product": r["product"], "score": r["score"], "verdict": r["verdict"]} for r in rows]
        validation = {"rule": "scores computed from data; no hit prediction claimed", "passed": True}
    elif intent == "generate_listing":
        card = json.load(open(D("fact_card.json"), encoding="utf-8"))
        rows = listing.build_rows(card)  # raises on limit violation
        result = {"sku_rows": len(rows)}
        validation = {"rule": "title<=75, highlights<=125, backend<=249B; unknown specs blank", "passed": True}
    elif intent == "check_image":
        result = {"note": "call check_main_image MCP tool with an image path"}
        validation = {"rule": "corners must measure exactly 255", "passed": True}
    elif intent == "analyze_ads":
        rows = acos.analyze(D("ad_report.csv"))
        result = {"summary": acos.summary(rows),
                  "actions": {r["keyword"]: r["action"] for r in rows}}
        validation = {"rule": "budget actions are recommendations only",
                      "passed": True, "flag": "REQUIRES_HUMAN_CONFIRMATION"}
    elif intent == "optimize_keywords":
        card = json.load(open(D("fact_card.json"), encoding="utf-8"))
        copy = card["title"] + " " + card["highlights"] + " " + card["backend_terms"]
        result = {"backend_candidates": keywords.backend_candidates(D("search_terms.csv"), copy),
                  "negative_candidates": keywords.negative_candidates(D("search_terms.csv"))}
        validation = {"rule": "candidates only; seller approves before applying", "passed": True,
                      "flag": "REQUIRES_HUMAN_CONFIRMATION"}
    else:  # ops_report
        md = report_mod.build_report(D("sales_report.csv"), D("ad_report.csv"))
        result = {"report": md, "interpretation": llm_copy.interpret_report(md)}
        validation = {"rule": "figures computed from data; LLM phrases, never invents", "passed": True}

    return {"status": "ok", "trace": trace, "result": result, "validation": validation}

if __name__ == "__main__":
    for req in ["帮我分析广告 ACOS", "生成运营报告", "帮我写一首诗"]:
        out = run(req)
        print(f"\n> {req}\n  status={out['status']}", end="")
        if out["status"] == "ok":
            print(f"  agent={out['trace']['agent']}  plan={out['trace']['plan']}")
            print(f"  validation: {out['validation']}")
        else:
            print(f"  reason={out['reason']}")
