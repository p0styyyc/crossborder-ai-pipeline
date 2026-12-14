"""Advertising analysis: ACOS / CTR / CVR per keyword, with action calls.

Rules (documented, tunable):
- ACOS > 60% and orders < 5      -> PAUSE (burning budget)
- ACOS <= 30% and orders >= 20   -> SCALE (raise bid / budget)
- CTR < 1% and impressions > 10k -> REWRITE (listing relevance problem)
- otherwise                      -> HOLD
"""
import csv

def analyze(path):
    with open(path, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    out = []
    for r in rows:
        imp, clk = float(r["impressions"]), float(r["clicks"])
        spend, orders, sales = float(r["spend_gbp"]), float(r["orders"]), float(r["sales_gbp"])
        acos = spend / sales * 100 if sales else 999.0
        ctr = clk / imp * 100 if imp else 0.0
        cvr = orders / clk * 100 if clk else 0.0
        cpc = spend / clk if clk else 0.0
        if acos > 60 and orders < 5:
            action = "PAUSE"
        elif acos <= 30 and orders >= 20:
            action = "SCALE"
        elif ctr < 1.0 and imp > 10000:
            action = "REWRITE"
        else:
            action = "HOLD"
        out.append({**r, "acos": round(acos, 1), "ctr": round(ctr, 2),
                    "cvr": round(cvr, 1), "cpc": round(cpc, 2), "action": action})
    return out

def summary(rows):
    spend = sum(float(r["spend_gbp"]) for r in rows)
    sales = sum(float(r["sales_gbp"]) for r in rows)
    orders = sum(float(r["orders"]) for r in rows)
    return {"spend": round(spend, 2), "sales": round(sales, 2),
            "orders": int(orders), "acos": round(spend / sales * 100, 1) if sales else None}

if __name__ == "__main__":
    import sys
    rows = analyze(sys.argv[1] if len(sys.argv) > 1 else "data/ad_report.csv")
    for r in rows:
        print(f"{r['action']:<8} ACOS {r['acos']:>5}%  CTR {r['ctr']:>4}%  CVR {r['cvr']:>4}%  {r['keyword']}")
    print(summary(rows))
