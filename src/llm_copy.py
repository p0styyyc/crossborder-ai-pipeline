"""LLM module: generate listing copy + interpret ops reports with a large model.

Discipline (the point of this module):
- The prompt contains ONLY facts from the product fact card.
- Output is validated against Amazon limits (title 75 / highlights 125).
- If the model invents a spec that is not in the card (e.g. a fabric claim
  when the card has none), the output is rejected, not shipped.

Provider: any OpenAI-compatible endpoint via env LLM_API_KEY / LLM_BASE_URL /
LLM_MODEL. Without a key, a deterministic mock runs so tests and CI stay green;
mock output is always labelled as such.
"""
import json, os, re, urllib.request

LIMITS = {"title": 75, "highlights": 125}
SPEC_WORDS = ["cotton", "polyester", "silk", "wool", "linen", "spandex",
              "machine wash", "hand wash", "dry clean"]

def _mock_copy(card):
    return {
        "title": card["title"],
        "highlights": card["highlights"],
        "source": "mock (no LLM_API_KEY set)",
    }

def _call_llm(prompt):
    key = os.environ.get("LLM_API_KEY")
    if not key:
        return None
    base = os.environ.get("LLM_BASE_URL", "https://api.openai.com/v1")
    model = os.environ.get("LLM_MODEL", "gpt-4o-mini")
    body = json.dumps({
        "model": model,
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0.4,
    }).encode()
    req = urllib.request.Request(
        f"{base}/chat/completions", data=body,
        headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as r:
        data = json.load(r)
    return data["choices"][0]["message"]["content"]

def _validate(copy, card):
    for field, limit in LIMITS.items():
        if len(copy[field]) > limit:
            raise ValueError(f"{field} is {len(copy[field])} chars, limit {limit}")
    text = (copy["title"] + " " + copy["highlights"]).lower()
    if not card.get("fabric"):
        invented = [w for w in SPEC_WORDS if w in text]
        if invented:
            raise ValueError(f"model invented spec(s) not in fact card: {invented}")
    return copy

def generate_copy(card):
    prompt = (
        "Write Amazon listing copy from ONLY these product facts. "
        "Never invent materials, care instructions, or specs not listed.\n"
        f"Facts: {json.dumps({k: card[k] for k in ('title','highlights','colours','sizes','price_gbp') if k in card}, ensure_ascii=False)}\n"
        "Reply as JSON: {\"title\": \"<=75 chars\", \"highlights\": \"<=125 chars\"}"
    )
    raw = _call_llm(prompt)
    if raw is None:
        return _validate(_mock_copy(card), card)
    copy = json.loads(re.search(r"\{.*\}", raw, re.S).group())
    copy["source"] = "llm"
    return _validate(copy, card)

def interpret_report(report_md):
    prompt = ("You are an e-commerce ops analyst. In <=150 words, explain this "
              "report's top 3 findings and the single most important next action:\n\n" + report_md)
    raw = _call_llm(prompt)
    if raw is None:
        return "[mock interpretation — set LLM_API_KEY for live analysis] " + \
               "Blended ACOS and refund concentration are the two signals to act on first."
    return raw.strip()

if __name__ == "__main__":
    import sys
    card = json.load(open(sys.argv[1] if len(sys.argv) > 1 else "data/fact_card.json", encoding="utf-8"))
    print(json.dumps(generate_copy(card), ensure_ascii=False, indent=2))
