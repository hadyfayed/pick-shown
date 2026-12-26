---
name: aso
description: "Use when optimising app-store listing. Use launch for web SEO."
disable-model-invocation: true
allowed-tools: Read, Grep, Glob, Write, Edit, Bash, WebSearch, WebFetch
---

> **Pick Shown router** — needs kit helpers/tools/fetched rules; full kit: https://github.com/hadyfayed/pick-shown. Missing pieces? Say so, don't improvise.

# aso (conditional router)

Trigger: app-store listing, store screenshots/preview, keyword/
metadata work, store review/rating response, or a store release
checklist. No store-distributed app = `not-applicable` in
ROUTING.md with that reason; web SEO is launch/seo-content-ops.
Store rules and limits change — verify current limits from the
store's own docs at run time, cite source/date, never from memory.

## Human decisions (stop and ask)
Stores + countries/languages in scope (EN/AR storefronts named);
positioning claim the listing must prove; screenshot story order
(feature-led vs outcome-led); review-response owner + tone;
release cadence + phased-rollout appetite. Present 2-3 numbered
listing angles with trade-offs; recommendation labelled; human
picks — design options are the user's eye, never pre-selected.

## Artefact: `ASO.md`
- Listing per store/locale: title, subtitle/short description,
  keywords, long description — each within verified current
  limits, no keyword stuffing, no competitor trademarks, no
  unverifiable superlatives or invented ratings/downloads
- Visual set: icon (svg-icon-logo family rules), screenshots at
  required sizes per device class, EN + AR sets with shaped
  Arabic text, preview video if used; brand-assets production route
- Compliance: privacy labels/data-safety form matching actual SDK
  behaviour, age rating, permissions justified, account-deletion
  path, review notes + demo account for reviewers
- Release: phased rollout plan, crash/ANR watch (observability),
  rollback/halt criteria, changelog EN/AR via copywriting-voice
- Evidence ledger + verdict; placeholders labelled in artefact

## Gates / floors
Floor: listing claims the app does not do; screenshots showing
unshipped features or fake UI; privacy label contradicting SDKs;
Arabic storefront with machine-translated listing labelled
reviewed; incentivised ratings; metadata copied from a competitor.
Keyword/ranking numbers only from a named tool with date, or
labelled assumption — never invented. Rejection response plan
named before first submission, not after.
Verdict `READY` only with human pick + verified limits/compliance
evidence; labelled gaps = `READY WITH SUBSTITUTIONS`, invented
store facts = `NOT READY`. EN/AR both considered; no Arabic
reviewer = AR `UNVERIFIED`.

Helper: `python3 tools/router_helpers.py aso listing.json` (Apple/Google length + locale parity; `--template` starts; verify limits live).

Wiring: conditional on intake app-stores=yes (references/bundles.md); artefact gated by `tools/router_check.py` when present; brand-assets produces visuals, analytics owns post-install funnel truth.
