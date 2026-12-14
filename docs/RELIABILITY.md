# Reliability Design

FDE deployments fail on trust, not on model quality. This platform treats
reliability as architecture:

## Hallucination prevention
- Listing copy is generated only from the product fact card; unknown specs
  stay blank. Output containing specs absent from the card is rejected.
- Report figures are computed from data; the LLM phrases findings, it
  cannot introduce numbers.
- RAG answers require citations and refuse below an evidence threshold.

## Output validation
- Platform limits enforced in code (title ≤75 chars, highlights ≤125,
  backend terms ≤249 bytes) — violations raise errors, never silent-truncate.
- Image QC measures pixels against the exact spec (255), after a real
  incident where a 245 threshold false-passed 249-corner images.
- Agent layer returns an execution trace (intent, plan, tools, validation)
  for every run; unknown intents refuse instead of improvising.

## Human-in-the-loop
- Spend-affecting outputs (ad budget actions, keyword changes) are flagged
  REQUIRES_HUMAN_CONFIRMATION.
- AI-generated images keep a human fidelity checkpoint against the real
  product before upload.
- Screening outputs are rankings with stated limits ("shortlist, not
  hit prediction"); weights require calibration against real sales.

## Error handling & evaluation
- Real-export adapters handle currency symbols, thousands separators,
  percentages and quoted fields from actual Amazon exports.
- Regression tests replay production incidents permanently in CI.
- RAG quality measured on a 9-case eval set (hit@3 = 1.0 on the bundled set).
