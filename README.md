# CrossBorder AI Pipeline — AI Operations Intelligence Platform

A Forward-Deployed-Engineer-style deployment: an agent-orchestrated AI
platform built into a live cross-border e-commerce operation (the builder's
own Amazon UK store — operator and deployer are the same person, stated
plainly). It turns manual, experience-driven workflows into auditable AI
workflows: intent detection → role-agent planning → MCP tool execution →
validation gates → traced responses.

**FDE documents**: [Customer Discovery](docs/CUSTOMER_DISCOVERY.md) ·
[Technical Proposal](docs/TECHNICAL_PROPOSAL.md) ·
[Reliability Design](docs/RELIABILITY.md)

## Agent layer

Four role agents orchestrate 13 MCP tools: **ProductResearchAgent**
(screening, case knowledge), **ListingAgent** (flat-file generation, LLM
copy, image QC), **AdvertisingAgent** (ACOS analysis, keyword
optimization), **ReportingAgent** (ops reports, LLM interpretation).
Spend-affecting outputs are flagged for human confirmation; unknown
intents refuse instead of improvising; every run returns an execution
trace. Try: `python src/agent.py`.

## Pipeline (9 stages)

An end-to-end AI operations pipeline for cross-border e-commerce (Amazon UK focus): product screening → listing production → advertising analysis → keyword optimization → store operations reporting. Every stage is exposed as an MCP tool, so any MCP-compatible AI client (Claude, Cursor, agent frameworks) can drive the whole workflow.

> **Honest scope note.** The business logic in `src/` (scoring, ACOS rules, listing limits, keyword packing, image QC, reporting) is original code written for this project. Mature open-source components are integrated, not reinvented — see [docs/INTEGRATIONS.md](docs/INTEGRATIONS.md) for exactly what is integrated, how, and under which license. The bundled `data/` files are **sample data** for demonstration and tests, not real store data. The listing-production stage was validated on a real product (8 colours × 5 sizes = 40 SKUs); the screening/advertising stages run on sample data; ingestion adapters for the two downloadable Seller Central / Ads console exports are implemented and verified against format-faithful samples (drop real exports in `data/real/`), with SP-API automation as the next step.

## Pipeline

```
候选产品数据 ──► ① 选品筛选 scoring.py      毛利/需求/竞争/评价墙/趋势五维打分 → PURSUE/WATCH/PASS
产品事实卡   ──► ② 上架表生成 listing.py    标题≤75字符 / Highlights≤125 / 后端词≤249字节，代码强制校验
AI 生成图    ──► ③ 主图质检 image_qc.py     四角像素实测 =255 纯白 + 方形，近白(247–254)直接拒
广告报表     ──► ④ 广告分析 acos.py         ACOS/CTR/CVR → SCALE/PAUSE/REWRITE/HOLD 行动建议
搜索词报表   ──► ⑤ 关键词优化 keywords.py   后端词候选(249字节打包) + 否定词候选，人工确认后生效
销售+广告    ──► ⑥ 运营报告 report.py       合并分析 → 带行动项的运营报告与下一步方案
真实导出报表 ──► ⑦ 数据接入 ingest.py       卖家后台原始报表（货币/千分位/%）归一化，下游不变
事实卡+报告  ──► ⑧ LLM 模块 llm_copy.py     按事实卡生成文案、解读报告；编造规格直接拒绝
店铺 SOP/政策 ──► ⑨ RAG 知识库 rag.py        切分→TF-IDF 检索→带引用回答；无证据时拒绝回答
                     └─ 全部能力经 mcp_server.py 以 MCP 工具形式对外提供（13 个工具，含 Agent 编排入口 run_agent）
```

## Design principles

1. **Facts are never invented.** Product specs come from a single "fact card"; unknown fields stay blank in generated listings instead of being filled by a model.
2. **Check thresholds equal the spec.** The image QC gate requires exactly RGB 255 — a 249 "near-white" image fails. Loose thresholds turn a gate into a rubber stamp.
3. **Automation proposes, humans dispose.** Advertising and keyword changes are generated as recommendations with reasons; budget-affecting actions require human approval before execution.
4. **Screening ranks, it does not prophesy.** Product scoring narrows 100 candidates to a shortlist; it does not claim to predict bestsellers. Weights are documented and meant to be calibrated against real sales outcomes.
5. **Integrate, don't reinvent.** MCP transport, image generation, browser automation and platform APIs come from mature open-source projects (see INTEGRATIONS.md); this repo owns the business logic and the glue.

## Demo

![demo](docs/demo.png)

Full walkthrough: [docs/DEMO.md](docs/DEMO.md). The Docker image build and the
demo run are verified in CI on every push.

## Web console

A FastAPI + vanilla-JS dashboard over the same modules the MCP tools call —
no business logic in the web layer. The agent console shows intent routing,
the role-agent plan, the validation gate and the traced result (unknown
intents refuse with a capability list); panels cover screening, ad actions,
listing limit meters, main-image QC by upload (four corner pixels measured
against the 255 spec) and cited RAG answers with the eval score.

```bash
uvicorn web.app:app --reload   # http://127.0.0.1:8000
```

## Quick start

```bash
pip install -r requirements.txt
python run_demo.py          # full chain on sample data, writes output/
python -m pytest tests/ -q  # 35 tests
python src/mcp_server.py    # serve the 13 tools over MCP (FastMCP)
uvicorn web.app:app         # web console on http://127.0.0.1:8000
```

Docker:

```bash
docker build -t crossborder-ai-pipeline .
docker run --rm crossborder-ai-pipeline            # runs the demo
docker run --rm crossborder-ai-pipeline pytest -q  # runs the tests
```

## MCP tools

| Tool | Input | Output |
|---|---|---|
| `screen_products` | candidates CSV | ranked products with score / margin / verdict |
| `generate_listing` | fact-card JSON | flat-file CSV path + SKU row count (limits enforced) |
| `check_main_image` | image path | pass/fail + measured corner pixels |
| `analyze_ads` | ad report CSV | per-keyword ACOS/CTR/CVR + SCALE/PAUSE/REWRITE calls |
| `optimize_keywords` | search-term CSV + current copy | backend-term candidates + negative-keyword candidates |
| `ops_report` | sales CSV + ad CSV | Markdown operations report with action plan |
| `ingest_amazon_ads` | raw Sponsored Products search-term export | normalized ad CSV (currency/thousands/% handled) |
| `ingest_amazon_sales` | raw Business Report by-SKU export | normalized sales CSV |
| `generate_copy` | fact-card JSON | LLM listing copy, validated — invented specs are rejected |
| `interpret_report` | operations report Markdown | LLM interpretation: top findings + next action |
| `rag_search` | question + docs dir | ranked SOP/policy chunks with retrieval scores |
| `rag_answer` | question + docs dir | cited answer from the knowledge base; refuses without evidence |
| `run_agent` | natural-language request | orchestrated run: intent → role-agent plan → tools → validation + trace |

## Repository layout

```
src/            business logic (scoring, listing, image_qc, acos, keywords, report, ingest, llm_copy, rag) + agent orchestration (agent.py) + MCP server
web/            FastAPI web console (app.py + static dashboard), thin layer over src/
data/           SAMPLE data for demo/tests (clearly not real store data)
tests/          35 pytest tests, incl. regression tests for real failure modes and web-console tests
docs/           architecture + integration map
run_demo.py     end-to-end demo
Dockerfile      containerized demo/tests
```

## Roadmap

- Live data connectors: Amazon SP-API (own-store sales/ads, seller-authorized), 1688 sourcing data
- Image generation adapter (ComfyUI via its HTTP API) feeding the `image_qc` gate, with human fidelity review
- Scoring-weight calibration loop: backtest screening scores against realized sales
- Embedding/vector-DB backend behind the existing RAG retrieval interface (TF-IDF today, interface unchanged)

## License

MIT — see [LICENSE](LICENSE). Integrated components keep their own licenses; see [docs/INTEGRATIONS.md](docs/INTEGRATIONS.md).
