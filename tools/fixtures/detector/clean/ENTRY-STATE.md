# ENTRY-STATE — clean

state: code-no-content
tags: repo-no-tests-docs, code-no-content
entry-stage: copy
depth: deep (default; human may override here)
first-artefact: CONTENT-INVENTORY.md (every string/route, placeholder-flagged)
scan-source: folder:tools/fixtures/detector/clean
scan-date: 2026-12-22
fingerprint: 7f2fa6c2096b8258
human-confirm: waiting-human: confirm reuse/redo + skipped-stage candidates + depth before build

Scan-first intake (references/entry-states.md): existing work is reused or redone for a recorded reason, never restarted/overwritten by default.

## Signals (observed)
- brand: 1 — logo.svg
- copy_ar: 1 — ar/index.html
- copy_en: 2 — index.html, ar/index.html
- frontend: 2 — index.html, ar/index.html
- live: 2 — sitemap.xml, index.html
- tokens: 1 — assets/tokens.css
- todo/fixme: 0 · placeholder signals: 1 · files scanned: 13

## Reuse vs redo (human confirms)
- brand: **reuse-with-audit** — verify vector master + licence; raster-only = redraw [logo.svg]
- tokens: **reuse-with-audit** — validate contrast/type/licence, then single source [assets/tokens.css]
- frontend: **reuse-with-audit** — no tests: characterization first [index.html, ar/index.html]
- live: **reuse-with-audit** — keep URLs/SEO equity; stale claims re-verified, redirects mapped [sitemap.xml, index.html]

## Skipped-stage candidates (evidence; none auto-skipped)
- identity: candidate — human confirm required, never auto-skipped [logo.svg]

## Gap artefacts
- BRIEF-UPSCALED.md via tools/brief_upscale.py (labelled assumptions, draft copy EN+AR)
- COPY.md EN+AR
- TONE.md
- STRATEGY.md (if absent)

## Plan (ordered)
1. Extract all user-facing strings; flag lorem/placeholder/fake data
2. Strategy + voice, then real copy approved before restyle
3. Wire copy, re-check routes/forms with real text lengths

## Gates
- copy_check.py
- gate.py --stage copy
- detector.py . --only entry-state --summary

## Licence / provenance
- Record per-asset source/licence in ASSET-LICENCES.md; unknown provenance = quarantine, never ship. Reference/competitor material is reference-only. Fonts/stock/AI-generated assets need licence + model recorded before shipping.

## Never
- Do not polish layout around placeholder text
- Do not ship invented stats/testimonials to fill slots
- Never delete/overwrite existing artefacts during intake; superseded work moves to archive/ with human confirm.
