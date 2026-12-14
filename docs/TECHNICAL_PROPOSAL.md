# Technical Proposal — AI Operations Intelligence Platform

## Problem
A cross-border e-commerce operation runs on manual, experience-driven
workflows: slow listing production, weekly-lagging ad analysis, decisions
from memory, and platform-rule rework. Data is scattered across exports
and spreadsheets.

## Solution
An agent-orchestrated AI platform deployed into the operation:
intent detection → role-agent planning (Product Research / Listing /
Advertising / Reporting) → MCP tool execution → validation gates →
auditable responses with execution traces.

## Architecture
```
Operations / Marketing / Product users
        │  natural-language requests
Agent layer: intent detection → planning → tool selection → validation
        │
Tool layer (13 MCP tools): screening · listing generation · image QC ·
  ACOS analysis · keyword optimization · ops reporting · report ingestion ·
  LLM copy/insight · RAG case search · agent runner
        │
Data layer: product fact cards · Amazon report exports (CSV adapters) ·
  SOP knowledge base (RAG)
        │
Infrastructure: Python/FastMCP · Docker · GitHub Actions CI · eval tests
```

## Implementation plan (as executed)
1. Fact-card discipline + listing production with code-enforced platform limits.
2. Pixel-level image QC (spec-equal thresholds) after a real near-white miss.
3. Ad/keyword rule engines with documented thresholds; human confirmation
   for spend actions.
4. Real-export ingestion adapters (Ads search-term + Business Reports).
5. Guarded LLM module (fact-card-only prompts, output validation, labelled mock fallback).
6. RAG over operations SOPs with citation-required answers and refusal.
7. Agent orchestration layer with traces and unknown-intent refusal.

## Expected impact (measured where possible)
- Listing production: full 40-SKU asset pack produced and verified in-house
  (8 main images pixel-verified, 12 A+ modules, compliant copy) — designer
  dependency removed for this workflow.
- Ad review: per-keyword SCALE/PAUSE/REWRITE calls computed from the report
  in seconds, each with ACOS/CTR/CVR evidence.
- Reliability: 24 automated tests incl. regression tests replaying real
  incidents (249-corner image, stale title rule, MCP registration order).
- Time savings: quantified by the operator (see README demo); figures are
  operator-reported, not system-measured.
