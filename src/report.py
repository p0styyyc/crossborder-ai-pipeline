"""Ops report: merge sales + advertising analysis into an action plan (Markdown)."""
import csv
from acos import analyze, summary

def load_sales(path):
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))

def build_report(sales_path, ads_path):
    sales = load_sales(sales_path)
    ads = analyze(ads_path)
    s = summary(ads)
    total_units = sum(int(r["units"]) for r in sales)
    total_rev = sum(float(r["revenue_gbp"]) for r in sales)
    top = max(sales, key=lambda r: float(r["revenue_gbp"]))
    worst_refund = max(sales, key=lambda r: float(r["refund_rate_pct"]))
    scale = [r["keyword"] for r in ads if r["action"] == "SCALE"]
    pause = [r["keyword"] for r in ads if r["action"] == "PAUSE"]
    rewrite = [r["keyword"] for r in ads if r["action"] == "REWRITE"]

    lines = [
        "# Store Operations Report", "",
        f"- Units sold: **{total_units}**, revenue **£{total_rev:,.2f}**",
        f"- Ad spend £{s['spend']:,.2f} -> ad sales £{s['sales']:,.2f}, blended ACOS **{s['acos']}%**",
        f"- Top SKU: **{top['sku']}** (£{float(top['revenue_gbp']):,.2f})",
        f"- Highest refund rate: **{worst_refund['sku']}** ({worst_refund['refund_rate_pct']}%) — check sizing/fit content",
        "", "## Advertising actions", "",
        f"- **SCALE** (raise budget): {', '.join(scale) or 'none'}",
        f"- **PAUSE** (stop waste): {', '.join(pause) or 'none'}",
        f"- **REWRITE** (listing relevance): {', '.join(rewrite) or 'none'}",
        "", "## Next steps", "",
        "1. Shift paused keywords' budget to SCALE terms; recheck ACOS in 7 days.",
        "2. Add fit/size guidance for the highest-refund SKU; monitor refund rate.",
        "3. Expand the top SKU's colour range in the next replenishment.",
    ]
    return "\n".join(lines)

if __name__ == "__main__":
    import sys
    print(build_report(
        sys.argv[1] if len(sys.argv) > 1 else "data/sales_report.csv",
        sys.argv[2] if len(sys.argv) > 2 else "data/ad_report.csv"))
