"""Keyword optimization from an Amazon search-term report.

Two outputs, both conservative by design:
1. Backend-term candidates: converting search terms not already in the
   listing copy, packed under Amazon's 249-byte backend limit.
2. Negative-keyword candidates: terms with real spend and zero orders.

Nothing here auto-applies changes. Output is a recommendation list for a
human to approve — advertising spend changes stay human-gated.
"""
import csv

BACKEND_LIMIT_BYTES = 249


def _terms(text):
    return set(text.lower().split())


def backend_candidates(search_terms_path, current_copy, min_orders=1):
    """Converting terms missing from current copy, best converters first."""
    known = _terms(current_copy)
    with open(search_terms_path, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    cands = []
    for r in rows:
        if int(float(r["orders"])) < min_orders:
            continue
        missing = [w for w in r["search_term"].lower().split() if w not in known]
        if missing:
            cands.append({"search_term": r["search_term"], "missing_words": missing,
                          "orders": int(float(r["orders"]))})
    return sorted(cands, key=lambda c: -c["orders"])


def pack_backend_terms(candidates, limit=BACKEND_LIMIT_BYTES):
    """Greedily pack unique missing words under the byte limit."""
    packed, seen = [], set()
    for c in candidates:
        for w in c["missing_words"]:
            if w in seen:
                continue
            trial = " ".join(packed + [w])
            if len(trial.encode("utf-8")) > limit:
                return " ".join(packed)
            packed.append(w)
            seen.add(w)
    return " ".join(packed)


def negative_candidates(search_terms_path, min_spend_gbp=10.0):
    """Terms that spent real money with zero orders — pause candidates."""
    with open(search_terms_path, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    out = []
    for r in rows:
        spend = float(r["spend_gbp"])
        if spend >= min_spend_gbp and int(float(r["orders"])) == 0:
            out.append({"search_term": r["search_term"], "spend_gbp": spend,
                        "clicks": int(float(r["clicks"])), "action": "NEGATIVE_CANDIDATE"})
    return sorted(out, key=lambda c: -c["spend_gbp"])
