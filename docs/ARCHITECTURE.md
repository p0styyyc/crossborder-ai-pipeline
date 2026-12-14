# Architecture

## Layers

| Layer | Responsibility | Modules |
|---|---|---|
| Data | Sample CSVs today; SP-API / sourcing connectors on the roadmap | `data/` |
| Decision | Screening scores, advertising action rules, keyword candidates | `scoring.py`, `acos.py`, `keywords.py` |
| Production | Listing flat-file generation with platform limits enforced; image QC gate | `listing.py`, `image_qc.py` |
| Review | Merged sales+ads operations report with next-step plan | `report.py` |
| Knowledge | RAG Q&A over store SOPs/policy docs: chunk → retrieve → cited answer or refusal | `rag.py` |
| Interface | MCP tools (FastMCP) so any MCP client/agent can drive the pipeline | `mcp_server.py` |
| Orchestration | Intent detection → role-agent planning → tool execution → validation gates → traced response; unknown intents refuse, spend actions flagged for human confirmation | `agent.py` |

## Key decisions

### Fact card as single source of truth
All listing output derives from one JSON fact card per product. Fields the seller has not supplied (e.g. fabric composition) remain empty strings in the generated flat file — enforced by a test (`test_unknown_specs_stay_blank`). A language model may draft copy, but it cannot introduce product facts.

### Platform limits enforced in code
Amazon's current limits (title ≤ 75 chars, item highlights ≤ 125 chars, backend terms ≤ 249 bytes) are constants checked at generation time; over-limit input raises instead of silently truncating. When Amazon changed the title rule, the fix was one constant plus regenerated copy — this is why limits live in code, not in a prompt.

### QC threshold = spec
The main-image gate measures corner pixels and requires exactly (255, 255, 255). This came from a real failure: AI-generated "white" backgrounds measured 247–254 and an earlier check with a 245 threshold passed them. The regression test `test_image_qc_rejects_near_white` keeps that failure mode permanently covered.

### Human-gated money actions
`acos.py` and `keywords.py` emit recommendations (SCALE / PAUSE / REWRITE, negative-keyword candidates) with the metrics behind each call. Nothing writes back to an ad account. The intended rollout is: recommend → human approves → execute → measure → widen automation only where the measured error rate justifies it.

### Screening is ranking, not prediction
`scoring.py` weights five signals (margin 30, demand 20, competition 20, review moat 15, trend 15). The output is a shortlist with verdicts, not a bestseller forecast. Weights are explicit constants so they can be backtested and recalibrated against realized sales — an uncalibrated score is a hypothesis, and the docs say so.

### RAG: retrieval with a refusal gate
`rag.py` chunks SOP/policy docs (90-word chunks, 25-word overlap), indexes them with TF-IDF (pure stdlib, deterministic in CI; Chinese indexed as character bigrams), and answers only from retrieved chunks with citations attached. Below the confidence threshold it refuses instead of generating — the same never-invent-facts rule as the listing stage, applied to knowledge. A labelled eval set (`data/knowledge_base/eval_qa.json`) measures hit@3 = 1.0, so retrieval quality is a number that can regress visibly. Swapping TF-IDF for embeddings later changes the index class, not the `search`/`answer` interface or the MCP tools.

## Failure modes this design defends against

1. **Invented product facts** → fact-card constraint + blank-stays-blank test.
2. **Stale platform rules** → limits as code constants, checked on every generation.
3. **"Verified" without measuring** → pixel-level measurement, threshold equals spec, regression test.
4. **Runaway ad automation** → recommendation-only outputs, human approval gate.
5. **Overconfident screening** → ranking framing, documented weights, calibration roadmap.
6. **RAG hallucination** → citation-required answers, confidence-threshold refusal, hit@k eval set.
7. **Tools silently unregistered** → `mcp.run()` kept at file end; a test asserts all 13 tools list (an earlier layout put the blocking `run()` call mid-file, hiding 4 tools).
