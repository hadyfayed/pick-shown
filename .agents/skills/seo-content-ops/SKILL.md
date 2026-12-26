---
name: seo-content-ops
description: "Use when planning SEO/content operations. Use launch for launch SEO wiring."
disable-model-invocation: true
allowed-tools: Read, Grep, Glob, Write, Edit, Bash, WebSearch, WebFetch
---

> **Pick Shown router** — needs kit helpers/tools/fetched rules; full kit: https://github.com/hadyfayed/pick-shown. Missing pieces? Say so, don't improvise.

# seo-content-ops (thin router)

Trigger: keyword/topic plan, content calendar, programmatic pages, internal linking, search performance.
Structures decision + evidence; does not invent metrics, users, or
provider facts — observed cite source/date, assumptions labelled.

## Human decisions (stop and ask)
Audience questions worth owning; markets/languages (EN/AR search behaviour differs — authored, not translated); publishing cadence owner can sustain; what we refuse to publish. Topic options with effort trade-off; human picks.

## Artefact: `SEO-CONTENT.md`
- Topic map: intent, page type, owner, evidence/source, internal links, update cadence
- Technical contract: indexable URLs, canonical/hreflang both ways, sitemap, structured data truthful only
- Authored AR pages with own queries; no machine-translated filler, no doorway pages
- Measurement via analytics/Search Console: queries, impressions, decay review; prune/merge rules
- Evidence ledger + verdict; placeholders labelled in artefact.

## Gates / floors
Floor: invented search volumes; fake reviews/ratings schema; keyword-stuffed or spun content; EN/AR hreflang mismatch. Rankings never promised.
Verdict `READY` only with human pick + verified evidence;
labelled gaps = `READY WITH SUBSTITUTIONS`, invented data = `NOT READY`.
EN/AR both considered; no Arabic reviewer = AR `UNVERIFIED`.
