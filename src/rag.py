"""RAG knowledge base: retrieval-augmented Q&A over store SOPs and policy docs.

Design (the interview-relevant parts):
- Chunking with overlap so answers spanning a boundary are not lost.
- TF-IDF retrieval implemented in pure stdlib Python: no heavy dependency,
  deterministic, and testable in CI. The retrieval interface (search ->
  ranked chunks with scores) is the same shape an embedding/vector-DB
  backend would expose, so swapping in embeddings later changes one class,
  not the callers.
- Citation discipline: every answer must cite the chunk(s) it came from.
  If the best retrieval score is below the confidence threshold, the system
  refuses ("not in the knowledge base") instead of hallucinating — the same
  "never invent facts" rule the listing stage applies to product specs.
- Evaluation harness: a labelled Q&A set measures hit@k, so retrieval
  quality is a number, not a vibe. Tune chunk size / threshold against it.

LLM use is optional (same env pattern as llm_copy.py): with LLM_API_KEY set,
the model writes the answer from the retrieved chunks only and must keep the
citations; without a key, a labelled extractive fallback quotes the top
chunk verbatim. Mock output is always labelled.
"""
import json, math, os, re, urllib.request
from collections import Counter, defaultdict

# Below this cosine score, retrieval is treated as "no evidence" and the
# system refuses rather than guessing. Calibrated on the eval set in
# data/knowledge_base/eval_qa.json (see evaluate()).
MIN_SCORE = 0.08
CHUNK_WORDS = 90
CHUNK_OVERLAP = 25

_WORD = re.compile(r"[a-z0-9]+|[\u4e00-\u9fff]+")
_STOP = {"the", "a", "an", "is", "are", "of", "to", "in", "on", "for", "and", "or"}

def _tokens(text):
    """English words + Chinese character bigrams.

    Chinese has no word boundaries; single characters are too common to
    discriminate (的/是 appear everywhere and would make any question look
    relevant), so CJK runs are indexed as bigrams, which behave like words.
    """
    out = []
    for tok in _WORD.findall(text.lower()):
        if tok[0] >= "\u4e00":
            out.extend(tok[i:i + 2] for i in range(len(tok) - 1)) if len(tok) > 1 else out.append(tok)
        elif tok not in _STOP:
            out.append(tok)
    return out

def chunk_text(text, size=CHUNK_WORDS, overlap=CHUNK_OVERLAP):
    """Split text into overlapping word chunks (overlap keeps boundary facts)."""
    words = text.split()
    if len(words) <= size:
        return [" ".join(words)] if words else []
    step = max(1, size - overlap)
    return [" ".join(words[i:i + size]) for i in range(0, len(words), step)
            if words[i:i + size]]

class KnowledgeBase:
    """TF-IDF index over a folder of .md/.txt documents."""

    def __init__(self, docs_dir):
        self.chunks = []          # {source, chunk_id, text}
        for name in sorted(os.listdir(docs_dir)):
            if not name.endswith((".md", ".txt")):
                continue
            path = os.path.join(docs_dir, name)
            text = open(path, encoding="utf-8").read()
            for i, piece in enumerate(chunk_text(text)):
                self.chunks.append({"source": name, "chunk_id": i, "text": piece})
        if not self.chunks:
            raise ValueError(f"no .md/.txt documents found in {docs_dir}")
        self._build_index()

    def _build_index(self):
        self._tf = []
        df = Counter()
        for c in self.chunks:
            counts = Counter(_tokens(c["text"]))
            self._tf.append(counts)
            df.update(counts.keys())
        n = len(self.chunks)
        self._idf = {t: math.log((n + 1) / (d + 1)) + 1.0 for t, d in df.items()}
        self._norms = []
        for counts in self._tf:
            vec = {t: (1 + math.log(c)) * self._idf[t] for t, c in counts.items()}
            self._norms.append(math.sqrt(sum(v * v for v in vec.values())) or 1.0)

    def search(self, query, k=3):
        """Return top-k chunks with cosine scores, best first."""
        q = Counter(_tokens(query))
        if not q:
            return []
        qvec = {t: (1 + math.log(c)) * self._idf.get(t, 0.0) for t, c in q.items()}
        qnorm = math.sqrt(sum(v * v for v in qvec.values())) or 1.0
        scored = []
        for idx, counts in enumerate(self._tf):
            dot = sum(qvec[t] * (1 + math.log(counts[t])) * self._idf[t]
                      for t in qvec if t in counts)
            score = dot / (qnorm * self._norms[idx])
            if score > 0:
                scored.append({**self.chunks[idx], "score": round(score, 4)})
        return sorted(scored, key=lambda r: -r["score"])[:k]

def _call_llm(prompt):
    key = os.environ.get("LLM_API_KEY")
    if not key:
        return None
    base = os.environ.get("LLM_BASE_URL", "https://api.openai.com/v1")
    model = os.environ.get("LLM_MODEL", "gpt-4o-mini")
    body = json.dumps({"model": model,
                       "messages": [{"role": "user", "content": prompt}],
                       "temperature": 0.2}).encode()
    req = urllib.request.Request(
        f"{base}/chat/completions", data=body,
        headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)["choices"][0]["message"]["content"]

def answer(kb, question, k=3):
    """Answer from retrieved chunks only, with citations; refuse without evidence."""
    hits = kb.search(question, k=k)
    if not hits or hits[0]["score"] < MIN_SCORE:
        return {"answer": "知识库中没有找到相关信息，无法回答（不编造）。",
                "citations": [], "source": "refusal (below confidence threshold)",
                "hits": hits}
    citations = [{"source": h["source"], "chunk_id": h["chunk_id"], "score": h["score"]}
                 for h in hits]
    context = "\n\n".join(f"[{i+1}] ({h['source']}#{h['chunk_id']}) {h['text']}"
                          for i, h in enumerate(hits))
    raw = _call_llm(
        "Answer the question using ONLY the sources below. Cite sources as "
        "[1], [2]... If the sources do not contain the answer, say so.\n\n"
        f"Sources:\n{context}\n\nQuestion: {question}")
    if raw is None:
        top = hits[0]
        return {"answer": f"[mock extractive — set LLM_API_KEY for live generation] "
                          f"根据 {top['source']}：{top['text'][:280]}",
                "citations": citations, "source": "mock (no LLM_API_KEY set)",
                "hits": hits}
    if not re.search(r"\[\d+\]", raw):
        raise ValueError("LLM answer carried no citation — rejected, not shipped")
    return {"answer": raw.strip(), "citations": citations, "source": "llm", "hits": hits}

def evaluate(kb, eval_path, k=3):
    """hit@k on a labelled set: does any top-k chunk come from the expected source?"""
    cases = json.load(open(eval_path, encoding="utf-8"))
    hits = 0
    for case in cases:
        top = kb.search(case["question"], k=k)
        if any(h["source"] == case["expected_source"] for h in top):
            hits += 1
    return {"cases": len(cases), "hit_at_k": round(hits / len(cases), 3) if cases else 0.0,
            "k": k}

if __name__ == "__main__":
    import sys
    kb = KnowledgeBase(sys.argv[1] if len(sys.argv) > 1 else "data/knowledge_base")
    q = sys.argv[2] if len(sys.argv) > 2 else "主图背景有什么要求？"
    print(json.dumps(answer(kb, q), ensure_ascii=False, indent=2))
