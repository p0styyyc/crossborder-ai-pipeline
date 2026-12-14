"""Product screening: score candidate products for cross-border potential.

Signals: margin after fees, search demand, competition density,
review moat, 3-month trend. Output: ranked list with a verdict per product.
"""
import csv

GBP_CNY = 9.2
AMAZON_FEE_RATE = 0.15  # referral fee approximation

def margin_pct(cost_cny, ship_cny, price_gbp):
    revenue_cny = price_gbp * GBP_CNY * (1 - AMAZON_FEE_RATE)
    cost = cost_cny + ship_cny
    return (revenue_cny - cost) / revenue_cny * 100

def score(row):
    m = margin_pct(float(row["cost_cny"]), float(row["ship_cny"]), float(row["price_gbp"]))
    searches = float(row["monthly_searches"])
    competitors = float(row["competitors"])
    reviews = float(row["avg_reviews"])
    trend = float(row["trend_3m_pct"])

    s_margin = min(m / 60, 1.0) * 30                      # 60%+ margin = full marks
    s_demand = min(searches / 100000, 1.0) * 20           # 100k searches = full
    s_competition = max(0.0, 1 - competitors / 1500) * 20 # fewer rivals = better
    s_moat = max(0.0, 1 - reviews / 3000) * 15            # low review wall = easier entry
    s_trend = max(0.0, min((trend + 10) / 50, 1.0)) * 15  # -10%..+40% mapped to 0..1
    total = s_margin + s_demand + s_competition + s_moat + s_trend
    verdict = "PURSUE" if total >= 65 else ("WATCH" if total >= 50 else "PASS")
    return round(total, 1), round(m, 1), verdict

def screen(path):
    with open(path, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    out = []
    for r in rows:
        total, m, verdict = score(r)
        out.append({**r, "score": total, "margin_pct": m, "verdict": verdict})
    return sorted(out, key=lambda x: x["score"], reverse=True)

if __name__ == "__main__":
    import sys
    for r in screen(sys.argv[1] if len(sys.argv) > 1 else "data/candidates.csv"):
        print(f"{r['score']:>5}  {r['verdict']:<7} margin {r['margin_pct']:>5}%  {r['product']}")
