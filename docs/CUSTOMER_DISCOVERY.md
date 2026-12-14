# Customer Discovery — Cross-Border E-Commerce Operations

> Deployment context (stated plainly): the first deployment site is the
> builder's own Amazon UK store operation. The operator and the deployer
> are the same person, which made pain points directly observable and
> outcomes directly owned. The discovery below records what a Forward
> Deployed Engineer would have elicited on site.

## The ask

"We want AI to improve operations efficiency."

## Discovery questions and findings

**What is the current workflow?**
Product research in spreadsheets → manual listing copywriting → designer
round-trips for images/A+ → Seller Central manual upload → weekly manual
ad-report review in Excel → keyword tweaks from memory.

**Where is the biggest bottleneck?**
Two: (1) listing-asset production (40 SKUs × images/A+/copy, repeated
designer cycles, platform-rule rework); (2) ad analysis cadence — weekly
manual review means wasteful keywords burn budget for days before action.

**What are the data sources?**
Product fact data (seller-held), Amazon Ads search-term reports, Business
Reports by SKU, search-term data. No SP-API access initially → file-export
ingestion first, API later.

**What does success look like?**
- Listing assets produced in-house without designer dependency, zero
  platform-rule rejections.
- Ad actions (scale/pause/rewrite) surfaced with evidence at every review,
  not from memory.
- Every AI output verifiable: figures computed from data, images measured,
  copy checked against platform limits before upload.

**Constraints discovered**
- Unknown product specs (fabric, care, weight) must never be invented by
  the system — a hard compliance constraint, not a preference.
- Budget-affecting actions require human confirmation.
- Platform rules change (title limits tightened mid-project) — the system
  must enforce current limits in code, not in prompts.
