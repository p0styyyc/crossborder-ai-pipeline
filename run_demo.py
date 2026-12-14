"""End-to-end demo on the bundled SAMPLE data (not real store data).

Runs the full chain: screening -> listing generation -> ad analysis ->
keyword optimization -> ops report, and writes outputs to output/.
"""
import json, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "src"))
import scoring, acos, listing, keywords, ingest, llm_copy, rag, report as report_mod

BASE = os.path.dirname(__file__)
D = lambda p: os.path.join(BASE, "data", p)
O = lambda p: os.path.join(BASE, "output", p)
os.makedirs(O(""), exist_ok=True)

print("== 1. Product screening (sample candidates) ==")
for r in scoring.screen(D("candidates.csv")):
    print(f"  {r['score']:>5}  {r['verdict']:<7} margin {r['margin_pct']:>5}%  {r['product']}")

print("\n== 2. Listing flat-file generation ==")
card = json.load(open(D("fact_card.json"), encoding="utf-8"))
rows = listing.build_rows(card)
import csv
with open(O("listing_flatfile.csv"), "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0].keys())); w.writeheader(); w.writerows(rows)
print(f"  {len(rows)} SKU rows -> output/listing_flatfile.csv (limits enforced, unknown specs blank)")

print("\n== 3. Advertising analysis ==")
ads = acos.analyze(D("ad_report.csv"))
for r in ads:
    print(f"  {r['action']:<8} ACOS {r['acos']:>5}%  CTR {r['ctr']:>4}%  CVR {r['cvr']:>4}%  {r['keyword']}")
print(" ", acos.summary(ads))

print("\n== 4. Keyword optimization (recommendations, human approves) ==")
copy = card["title"] + " " + card["highlights"] + " " + card["backend_terms"]
cands = keywords.backend_candidates(D("search_terms.csv"), copy)
print("  backend-term candidates:", cands or "none missing — copy already covers converting terms")
print("  negative candidates:", keywords.negative_candidates(D("search_terms.csv")))

print("\n== 5. Store operations report ==")
md = report_mod.build_report(D("sales_report.csv"), D("ad_report.csv"))
open(O("ops_report.md"), "w", encoding="utf-8").write(md)
print(md)

print("\n== 6. Real-export ingestion (Amazon report formats) ==")
ads_real = ingest.ingest_search_term_report(D("real/search_term_report_sample.csv"))
ingest.write_csv(ads_real, O("ads_normalized.csv"))
print(f"  search-term export -> {len(ads_real)} normalized rows (currency/commas handled)")
sales_real = ingest.ingest_business_report(D("real/business_report_sample.csv"))
ingest.write_csv(sales_real, O("sales_normalized.csv"))
print(f"  business report -> {len(sales_real)} normalized rows")

print("\n== 7. LLM copy generation (fact-card disciplined) ==")
copy_out = llm_copy.generate_copy(card)
print(f"  title ({len(copy_out['title'])}/75): {copy_out['title']}")
print(f"  source: {copy_out['source']}")
print("\n== 8. LLM report interpretation ==")
print(" ", llm_copy.interpret_report(md)[:220])

print("\n== 9. RAG knowledge base (store SOPs, cited answers) ==")
kb = rag.KnowledgeBase(D("knowledge_base"))
for q in ["主图背景 249 可以吗？", "ACOS 多高应该暂停？", "量子计算机的退相干时间是多少"]:
    r = rag.answer(kb, q)
    cite = r["citations"][0]["source"] if r["citations"] else "refused (no evidence)"
    print(f"  Q: {q}\n     -> [{cite}] {r['answer'][:90]}...")
print("  retrieval eval:", rag.evaluate(kb, D("knowledge_base/eval_qa.json")))
