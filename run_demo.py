"""End-to-end demo on the bundled SAMPLE data (not real store data).

Runs the full chain: screening -> listing generation -> ad analysis ->
keyword optimization -> ops report, and writes outputs to output/.
"""
import json, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "src"))
import scoring, acos, listing, keywords, report as report_mod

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
