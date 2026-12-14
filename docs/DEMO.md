# Demo walkthrough (3 minutes)

One command runs the whole chain on bundled sample data:

```bash
python run_demo.py
```

| Stage | What happens | Interview talking point |
|---|---|---|
| 1. Screening | 8 candidates scored on margin/demand/competition/moat/trend | "Scoring ranks; it does not promise a viral product" |
| 2. Listing | 40 SKU flat-file, Amazon limits enforced in code | "Unknown specs stay blank — the system never invents" |
| 3. Ads | Per-keyword ACOS/CTR/CVR with SCALE/PAUSE/REWRITE calls | "Rules are documented and tunable, not black-box" |
| 4. Keywords | Backend-term + negative candidates | "Recommendations only — a human approves spend changes" |
| 5. Ops report | Sales + ads merged into actions | "The report ends with next steps, not just charts" |
| 6. Ingestion | Real Amazon export formats normalized | "Drop Seller Central exports in data/real/, pipeline unchanged" |
| 7. LLM copy | Model writes copy from the fact card only | "Output rejected if the model invents a spec" |
| 8. LLM insight | Model interprets the ops report | "Set LLM_API_KEY for live calls; mock is labelled" |
| 9. RAG Q&A | SOP knowledge base answers with citations, refuses off-topic questions | "No evidence, no answer — hit@3 measured at 1.0 on the eval set" |

Docker: `docker build -t crossborder-ai-pipeline . && docker run --rm crossborder-ai-pipeline`
(build + demo verified in CI on every push).
