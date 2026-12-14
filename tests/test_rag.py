import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
import rag

KB_DIR = os.path.join(os.path.dirname(__file__), "..", "data", "knowledge_base")
kb = rag.KnowledgeBase(KB_DIR)

def test_retrieval_hits_expected_source():
    hits = kb.search("主图背景像素 249 可以吗", k=3)
    assert hits and hits[0]["source"] == "main_image_sop.md"

def test_answer_carries_citations():
    r = rag.answer(kb, "ACOS 多高应该暂停关键词？")
    assert r["citations"], "every answer must cite its source chunk"
    assert r["citations"][0]["source"] == "ads_sop.md"

def test_refuses_without_evidence():
    r = rag.answer(kb, "量子计算机的退相干时间是多少")
    assert r["citations"] == []
    assert "refusal" in r["source"]

def test_chunk_overlap_keeps_boundary_facts():
    text = " ".join(f"w{i}" for i in range(200))
    chunks = rag.chunk_text(text, size=90, overlap=25)
    assert len(chunks) >= 3
    # last word of chunk 0 reappears inside chunk 1 (overlap window)
    assert chunks[0].split()[-1] in chunks[1].split()

def test_eval_hit_at_k():
    result = rag.evaluate(kb, os.path.join(KB_DIR, "eval_qa.json"), k=3)
    assert result["cases"] == 9
    assert result["hit_at_k"] == 1.0
