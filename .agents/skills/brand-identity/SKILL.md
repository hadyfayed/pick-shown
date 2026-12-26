---
name: brand-identity
description: "Identity before screens: mark concept/tests, type, palette, kill gates. Use for brand/logo/type/palette. Use copywriting-voice for words."
allowed-tools: Read, Grep, Glob, Write, Edit, Bash
---

> **Pick Shown router** — needs kit helpers/tools/fetched rules; full kit: https://github.com/hadyfayed/pick-shown. Missing pieces? Say so, don't improvise.

# Brand Identity

> **Helpers:** logo/mark/icon/favicon/SVG → load `svg-icon-logo` +
> `logo-design` alongside, never improvise geometry. Selection rule:
> numbered options, user picks; treatments are recommendations.
> **Presentation+consultation (Floor):** consult colors/schemas/
> typography/imagery BEFORE identity options — swatches inline
> (hex+contrast+why), schema + type specimens (EN+AR, licence) +
> art-direction inline, human pick or labelled recommendation/
> axis (imagery N/A+reason if text-only; typography N/A almost
> never, no silent Plex default); then mark images numbered,
> pick by number; `OPTIONS.md` + sheet (`tools/options_check.py`
> floors missing consultation). All four = user decisions.


**Option rounds:** Round A directions come BEFORE schema lock and
vary >=2 axes (mark concept, palette, type, imagery/voice); Round B
after lock = labelled refinements of the one locked skeleton,
varying only still-free axes. Record round/axes-varied/schema-locked
in OPTIONS.md. **Font contract (one):** Inter (FigCraft-shipped) +
host Arabic default (named in DESIGN.md); Plex opt-in only: `brew install --cask font-ibm-plex-sans font-ibm-plex-sans-arabic` (macOS) or Google Fonts download + OS font manager; record licence/coverage in DESIGN.md.

Identity before canvas: mark process, type, palette-from-mechanism,
concept gate. Companions: `copywriting-voice` first/alongside,
`figcraft-design` builds from DESIGN.md, `design-review` polishes.
Never start from palette + metaphor noun (E-Segments A/B/C failure).

## Fetched rules (direct use, pinned, rules-only, fetch-on-install)

Fetched at install, never committed (`./install.sh` if `vendor/`
missing). Read fetched files before working; never edit them —
adaptations in this wrapper; pin bumps: fetch script + LICENSES.md. No third-party scripts fetched/run (rules-only).

- `vendor/fatihaydost/brand-identity/` — Fatih Aydost's brand-identity
  skill (MIT; `vendor/fatihaydost/LICENSE`, plus `THIRD_PARTY_NOTICES.md`
  kept intact), pinned at commit
  `4639362602153ddeed49b593dd7f286bfa9627c2` of
  https://github.com/fatihaydost/brand-identity-skill. Identity sets
  built around one mechanism producing mark + type + palette together,
  with measured gates and a reflex test. Fetched: `SKILL.md` +
  `references/` only. **Not fetched**: its scripts, templates, assets,
  and evals. The scripts were inspected (2026-12-18) and not run: they
  shell out (subprocess/uv), fetch over the network (font catalogues,
  site palettes, Google Fonts), and drive a browser — do not fetch or
  run them without the user asking. Where the vendored text says
  "measure with the script", measure with our own tools instead
  (design-lint contrast, repetition-check, manual 16px renders) or label
  the claim as judgement. Key references: `references/ai-defaults.md`
  (reflex test: "would I propose this for another brand in this
  sector?"), `discovery-brief.md`, `logo.md`, `type.md`, `color.md`,
  `cohesion.md`, `critique.md`, `accessibility.md`.
- **Excluded from this kit:** the curiositech/windags-skills
  `typography-expert` vendor previously pinned here was deliberately
  NOT copied into this portable kit. Its repository licence is
  Business Source License 1.1 (commercial production use restricted
  until its change date), so it does not travel with the kit. Do not
  re-vendor it without re-checking that licence. Typography guidance
  in this kit is our own plus the MIT material above: register before
  font (name the register the brand speaks in, then choose a face that
  speaks it), pairing and licence/glyph-coverage checks (Arabic
  pairing explicitly if EN/AR), no AI-default face without a register
  reason (see banned patterns below), `vendor/fatihaydost/brand-identity/references/type.md`,
  and the `design-review` skill's `better-typography` rules.
## Folded process (our words, attributed)

- `logo-process.md` — logo method adapted from
  kaankiziltug/logo-design-skill (MIT): category cliché audit, word map,
  8–12 one-sentence concepts → 3 builds, black-first construction,
  optical/small-size/shelf tests, checkpoint before kit. Its script/
  library bundle was not copied or run.
- `concept-gate.md` — concept gate + kill test adapted from
  langchain-ai/design-agent brand-design (Apache-2.0): one-sentence
  concept (real thing / specific idea / bold type), delete-the-decoration
  kill test, "weak pass is a reject", one accent, mono only for literal
  values.

## Order of work

1. Strategy + voice context exist (`copywriting_voice`): audience, offer,
   proof, adjectives from the client — not invented atmosphere.
2. Concept gate: one sentence a stranger can repeat, grounded in
   observed facts. If it needs a costume metaphor to sound interesting,
   stop and get facts.
3. Identity set(s) from one mechanism (vendored brand-identity), logo
   concepts via `logo-process.md`, type chosen by register with licence
   and glyph-coverage checks (Arabic pairing explicitly if EN/AR).
4. Measured gates: contrast, colour-blindness sanity, 16px logo render,
   font licences — measured with our tools or labelled judgement.
5. Reflex + repetition checks: "would I propose this for another brand
   in this sector?" and `repetition-check.py` against the projects
   register (see `figcraft_design`). Overlap on 2+ axes is Floor.
6. Only then DESIGN.md → `figcraft_design` for screens.

## Our banned patterns (from the E-Segments failure)

- Three directions differing only in palette/metaphor noun over one
  skeleton — that is one direction, not variant exploration.
- Invented atmosphere not grounded in the client (cabinet / datasheet /
  terminal OS costumes); metaphor-first, truth-later.
- Logo "evolution" by cosmetic thickening without a concept list,
  cliché audit, wordmark craft, and small-size system. Spaced-capitals
  wordmark as the whole idea is an AI-default tell.
- Inter (or any face) by default without a register reason; type
  personality claimed from scale alone project after project.
- Reporting checker passes as quality evidence. Lint-clean slop is slop;
  the kill test and reflex test outrank gates.

## Websites

- [fatihaydost/brand-identity-skill](https://github.com/fatihaydost/brand-identity-skill)
  for upstream updates; re-check licences before re-vendoring.
- [kaankiziltug/logo-design-skill](https://github.com/kaankiziltug/logo-design-skill)
  and [langchain-ai/design-agent](https://github.com/langchain-ai/design-agent)
  for the folded sources in full.
AI-slop: references/ai-slop.md, detector `slop.*`.
