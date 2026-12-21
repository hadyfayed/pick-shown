---
name: copywriting-voice
description: "Positioning, tone, copywriting/editing in client voice. Use before design when words/offer undecided. Use figcraft-design for canvas."
---

# Copywriting & Voice

Words before pixels: positioning, tone, page/product copy, editing —
approved in a doc before frames. Microcopy polish alone:
`design-review`; arguing/persuading/defining voice: here.

## Fetched rules (direct use, pinned, rules-only, fetch-on-install)

Fetched at install, never committed (`./install.sh` if `vendor/`
missing). Read before working; never edit fetched files or paraphrase
them from memory — adaptations here; pin bumps: LICENSES.md.

- `vendor/marketingskills/` — Corey Haines' marketingskills (MIT, see
  `vendor/marketingskills/LICENSE`), pinned at commit
  `90606af73c0848bc7d86e011a2e305c83961e0b3` of
  https://github.com/coreyhaines31/marketingskills. Only three skills
  fetched (evals/scripts excluded by the fetch script):
  - `product-marketing/SKILL.md` (+ `references/brand-voice.md`) — the
    shared context doc (product, ICP/audience, positioning, competitors,
    customer language, voice) every other skill reads first. **Start here
    on any new project or when audience/offer changes.** No copy or design
    before this context exists or its unknowns are labelled as unknowns.
  - `copywriting/SKILL.md` (+ references: ai-tells, copy-frameworks,
    natural-transitions) — new page/manifesto/product copy. It diagnoses
    the input first (blank brief / real voice present / point edit) and
    changes only what the diagnosis calls for.
  - `copy-editing/SKILL.md` (+ references: checklist, content-refresh,
    plain-english-alternatives) — editing existing copy without rewriting
    it; hunts AI tells. A request to fix one line gets a point edit.
- `vendor/samber/copywriting-tone-of-voice-creator/` — Samuel Berthe's
  cc-skills (MIT, see `vendor/samber/LICENSE`), pinned at commit
  `e5d716ee487337a59875121469094e8fa0e84fbe` of
  https://github.com/samber/cc-skills. Builds a machine-readable `TONE.md`
  (NN/g voice dimensions, "X but never Y" attributes, lexicon, banned
  words, tone matrix; template in `assets/TONE-template.md`). Use when
  defining or refreshing a voice system, not for one-off copy.

## Order of work

1. **Context first**: product-marketing context (audience ranked, offer,
   proof that is actually true, competitors, customer language). Unknowns
   stay labelled unknown; never invent metrics, clients, or status.
2. **Voice second**: TONE.md from real samples of the client's writing
   (liked and hated), not from adjectives invented in the session.
3. **Copy third**: copywriting for new text, copy-editing for existing
   text. Approve words in a doc (COPY.md) before design starts.
4. **Edit pass last**: checklist + read-aloud; every claim traceable
   to the context doc or flagged unproven.

## Our rules on top (from the E-Segments failure, 2026-12-18)

- **Voice erasure is the cardinal sin.** A client/founder voice —
  even awkward, engineer-written — is edited lightly, never sanded
  into slogans or upgraded. Diagnose "real voice present" first.
- **Kit surfaces are founder voice too.** `README.md`, `AGENTS.md`,
  `llms.txt`, `NOTICE`: light edit for facts/URLs/paths only. Never
  rewrite them to sound “friendly,” “GitHub-ready,” or “clearer for
  strangers” — that is product voice erasure (dogfood loss
  2026-12-22: agent replaced the kit README with “Show options.
  You pick. Then ship.”). Density is not a defect when it is the
  real voice. `tools/copy_check.py` floors short declarative
  fragment stacks.
- **Banned cadences** (AI-manifesto tells): short declarative fragment
  stacks ("One tool. One job. Sharpened to a point."), antithesis pairs
  ("it's not X, it's Y", "no X, no Y, no Z"), noun-phrase drama
  ("Six predators. No platform."), and the "[document genre], not
  [startup thing]" identity template. One may survive only if it is the
  client's own line, kept verbatim.
- **No proof theatre**: numbered sections, status labels, and index rows
  do not make unverified claims honest. If products/proof are
  placeholders, the copy says so plainly or waits for facts.
- **Anti-self-repetition applies to voice too**: check cadence
  against recent projects in
  `the `figcraft-design` skill's `projects-register.md``;
  `bin/repetition-check.py` there flags shared voice patterns in
  DESIGN.md briefs, but read the register entry yourself for copy docs.
- Checker passes (copy-editing checklist, design-lint) are a floor, not
  evidence the copy is good. A lint-clean slogan is still a slogan.
- **Arabic authored, not translated** (`references/arabic.md`,
  `templates/LANGUAGE-BRIEF.md`): own voice/register, never MT or
  image text; missing = `[مؤقت: … — بانتظار مراجعة عربية أصيلة]`;
  ships only after native-reviewer sign-off.

## Websites

- [coreyhaines31/marketingskills](https://github.com/coreyhaines31/marketingskills)
  — upstream updates; growth/SEO bulk not vendored.
- [samber/cc-skills](https://github.com/samber/cc-skills) — other
  copywriting-* skills if a gap appears.
AI-slop: references/ai-slop.md, detector `slop.*`.

Thin brief: brief_upscale.py first; no meta copy.

Copy: component budget (layout_plan).
