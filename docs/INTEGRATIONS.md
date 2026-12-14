# Integration map — what is integrated, what is original

Star counts verified via the GitHub API on 2026-12-14. This project integrates mature components for transport, generation and platform access, and owns the cross-border business logic itself. Nothing below is claimed as original work.

## Integrated now

| Component | Stars | License | Role here | Integration mode |
|---|---|---|---|---|
| [PrefectHQ/fastmcp](https://github.com/PrefectHQ/fastmcp) | 28,979 | Apache-2.0 | MCP server framework exposing the 13 pipeline/agent tools | Python dependency (`requirements.txt`) |
| [python-pillow/Pillow](https://github.com/python-pillow/Pillow) | — | HPND | Pixel measurement in the image QC gate | Python dependency |

## Integration targets (roadmap, adapter interfaces planned)

| Component | Stars | License | Planned role | Integration mode |
|---|---|---|---|---|
| [Comfy-Org/ComfyUI](https://github.com/Comfy-Org/ComfyUI) | 151,213 | GPL-3.0 | AI main-image / A+ generation feeding the `image_qc` gate | **HTTP API only** — GPL code is never copied into this MIT repo; generated images still pass the QC gate + human fidelity review |
| [microsoft/playwright-mcp](https://github.com/microsoft/playwright-mcp) | 40,996 | Apache-2.0 | Browser-based data collection where platform terms allow | MCP client composition (this pipeline's tools + Playwright MCP side by side) |
| [saleweaver/python-amazon-sp-api](https://github.com/saleweaver/python-amazon-sp-api) | 695 | MIT | Own-store sales/ads data via Amazon SP-API (seller-authorized) | Python dependency, seller's own credentials |
| [chroma-core/chroma](https://github.com/chroma-core/chroma) | 29,877 | Apache-2.0 | Vector store for the planned SOP/policy RAG knowledge base | Python dependency |
| [run-llama/llama_index](https://github.com/run-llama/llama_index) | 53,255 | MIT | RAG indexing/retrieval for the knowledge base | Python dependency |
| [fastapi/fastapi](https://github.com/fastapi/fastapi) | 105,369 | MIT | Optional REST front-end if a non-MCP client needs one | Python dependency |

## Original to this repo

- `scoring.py` — five-signal product screening with documented, calibratable weights
- `listing.py` — fact-card → flat-file generation with Amazon limits enforced in code
- `image_qc.py` — pure-white/square main-image gate born from a real 247-pixel failure
- `acos.py` — ACOS/CTR/CVR action rules (SCALE/PAUSE/REWRITE/HOLD)
- `keywords.py` — backend-term packing under the 249-byte limit + negative-keyword candidates
- `report.py` — merged sales/ads operations report with an action plan
- `mcp_server.py` — the MCP tool surface wiring the above together
- Tests, sample data, demo, Docker and CI

## Compliance boundaries

- Own-store data comes through SP-API with the seller's authorization. Competitor data collection must respect platform terms; this repo does not include scraping code that circumvents access controls.
- Advertising changes are recommendations until a human approves them.
- AI-generated product imagery is gated by pixel QC **and** a human fidelity check against the real product before use.
