"""Listing generator: product fact card (JSON) -> Amazon flat-file rows (CSV).

Enforces current Amazon limits programmatically:
- title <= 75 chars, item highlights <= 125 chars, backend terms <= 249 bytes.
Unknown specs stay blank: the generator never invents product facts.
"""
import csv, json, sys

TITLE_LIMIT, HIGHLIGHT_LIMIT, BACKEND_LIMIT = 75, 125, 249

def check(text, limit, unit="chars"):
    n = len(text.encode("utf-8")) if unit == "bytes" else len(text)
    return n, n <= limit

def build_rows(card):
    title = card["title"]
    highlights = card["highlights"]
    backend = card["backend_terms"]
    for name, text, limit, unit in [
        ("title", title, TITLE_LIMIT, "chars"),
        ("highlights", highlights, HIGHLIGHT_LIMIT, "chars"),
        ("backend_terms", backend, BACKEND_LIMIT, "bytes"),
    ]:
        n, ok = check(text, limit, unit)
        if not ok:
            raise ValueError(f"{name} is {n} {unit}, limit is {limit}: {text!r}")
    rows = []
    for colour in card["colours"]:
        for size in card["sizes"]:
            sku = f"{card['sku_prefix']}-{colour['code']}-{size['code']}"
            rows.append({
                "sku": sku, "title": title, "highlights": highlights,
                "backend_terms": backend, "colour": colour["name"],
                "size": size["name"], "price_gbp": card["price_gbp"],
                "fabric": card.get("fabric", ""),  # blank unless supplied by seller
            })
    return rows

if __name__ == "__main__":
    card = json.load(open(sys.argv[1] if len(sys.argv) > 1 else "data/fact_card.json", encoding="utf-8"))
    rows = build_rows(card)
    out = sys.argv[2] if len(sys.argv) > 2 else "output/listing_flatfile.csv"
    with open(out, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader(); w.writerows(rows)
    print(f"{len(rows)} SKU rows -> {out}")
