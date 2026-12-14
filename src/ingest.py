"""Ingest adapters: real Amazon exports -> pipeline schemas.

Supports the two reports a seller can download today without SP-API access:
1. Sponsored Products Search Term Report (Advertising console)
2. Business Reports -> Detail Page Sales and Traffic by SKU (Seller Central)

Drop the raw exports in data/real/ and the rest of the pipeline runs unchanged.
Numbers may carry currency symbols, thousands separators and % signs.
"""
import csv, re

def _num(v):
    if v is None: return 0.0
    s = re.sub(r"[^0-9.\-]", "", str(v).replace(",", ""))
    return float(s) if s not in ("", "-", ".") else 0.0

def _pick(row, *names):
    lower = {k.strip().lower(): v for k, v in row.items() if k}
    for n in names:
        if n.lower() in lower:
            return lower[n.lower()]
    return None

def ingest_search_term_report(path):
    """Amazon Ads search-term export -> [{keyword, impressions, clicks, spend_gbp, orders, sales_gbp}]"""
    with open(path, newline="", encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    out = []
    for r in rows:
        kw = _pick(r, "Customer Search Term", "Search Term", "Keyword")
        if not kw: continue
        out.append({
            "keyword": kw.strip(),
            "impressions": int(_num(_pick(r, "Impressions"))),
            "clicks": int(_num(_pick(r, "Clicks"))),
            "spend_gbp": _num(_pick(r, "Spend")),
            "orders": int(_num(_pick(r, "7 Day Total Orders (#)", "Orders", "Purchases"))),
            "sales_gbp": _num(_pick(r, "7 Day Total Sales", "Sales")),
        })
    return out

def ingest_business_report(path):
    """Business Reports by-SKU export -> [{sku, units, revenue_gbp, sessions, conversion_pct}]"""
    with open(path, newline="", encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    out = []
    for r in rows:
        sku = _pick(r, "SKU", "(Child) ASIN")
        if not sku: continue
        out.append({
            "sku": sku.strip(),
            "units": int(_num(_pick(r, "Units Ordered", "Units"))),
            "revenue_gbp": _num(_pick(r, "Ordered Product Sales", "Revenue")),
            "sessions": int(_num(_pick(r, "Sessions - Total", "Sessions"))),
            "conversion_pct": _num(_pick(r, "Unit Session Percentage", "Conversion")),
        })
    return out

def write_csv(rows, path):
    if not rows: raise ValueError("no rows parsed — check the export format")
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader(); w.writerows(rows)
    return path

if __name__ == "__main__":
    import sys
    kind, src, dst = sys.argv[1], sys.argv[2], sys.argv[3]
    rows = ingest_search_term_report(src) if kind == "ads" else ingest_business_report(src)
    write_csv(rows, dst)
    print(f"{len(rows)} rows -> {dst}")
