---
name: i18n-qa
description: "Use when QA-ing locales/RTL. Use copywriting-voice for copy."
disable-model-invocation: true
---

# i18n-qa (conditional router)

Trigger: shipping more than one locale, adding a language, RTL
layout work, translation vendor/machine pipeline, or locale bug
reports. Single-locale product = `not-applicable` in ROUTING.md
with that reason. Writing the words is copywriting-voice; this
router proves every locale survives build, layout, and release.
Observed cite source/date; assumptions labelled, never invented.

## Human decisions (stop and ask)
Locale list + priority order (which locale may lag, by how much);
source-of-truth language; translation route per locale (human,
machine + post-edit, machine-only labelled); reviewer per locale
or explicit `UNVERIFIED`; fallback behaviour for missing strings
(source language, blank, key — pick one, never silent mix).
Present 2-3 numbered coverage options with cost/lag trade-offs;
recommendation labelled; human picks.

## Artefact: `I18N-QA.md`
- Locale matrix: locale, direction, script/font, number/date/
  currency format, plural rules, reviewer, status per release
- String inventory: keys extracted, no hard-coded user strings,
  placeholders/ICU plurals/gender forms tested with real values,
  length-expansion check (longest locale) on tight UI
- Layout proof: RTL mirror screenshots EN+AR (or each RTL locale)
  x viewport, logical properties only (`tools/rtl_check.py`),
  bidi cases: mixed EN/AR, numbers, URLs, phone, code spans
- Parity gate: missing/extra keys per locale = report, stale
  translations flagged when source changes, hreflang/locale
  routing parity, locale 404s, SEO metadata per locale
- Evidence ledger + verdict; placeholders labelled in artefact

## Gates / floors
Floor: machine translation shipped as reviewed; missing keys
rendering raw keys or blank UI in production; physical-direction
CSS breaking RTL; unshaped Arabic in images/SVG (shaping-safe
render only, references/arabic.md); dates/numbers/currency in
source format; a locale launched with no reviewer and no
`UNVERIFIED` label. Pseudo-localisation run before first real
translation catches hard-coding early — evidence, not assertion.
Verdict `READY` only with human pick + parity report + layout
proof per shipped locale; labelled gaps = `READY WITH
SUBSTITUTIONS`, invented coverage = `NOT READY`. No Arabic
reviewer = AR `UNVERIFIED`, however clean the screenshots look.

Helper: `python3 tools/router_helpers.py i18n en.json ar.json` (key/placeholder/bidi/plural parity gate).

Wiring: conditional on intake locales>1 (references/bundles.md); artefact gated by `tools/router_check.py` when present; quality-gates consumes parity/layout evidence, launch owns hreflang shipping.
