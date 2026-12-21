---
name: design-review
description: "Critique/polish screens/UI by discipline, one ranked report. Use when reviewing design. Use figcraft-design for new designs."
---

# Design Review


Polish-by-discipline companion to `figcraft_design`. That skill is the one
builder for new canvas designs; this skill reviews and refines screens or
code that already exist. Do not use it to start a design from scratch, and
do not let it override a project's DESIGN.md tokens — it respects what
exists and reports where the work breaks its own system.

## Fetched rules (direct use, fetch-on-install)

The discipline rules are fetched at install time (kit rule: third-party
skills are fetched, never committed — run `./install.sh` or
`tools/fetch-third-party-skills.sh` if `vendor/` is missing) intact from
Jakub Krehel's skills
collection (MIT, see `vendor/jakubkrehel/LICENSE`), pinned at commit
`f8457b0f6c786ae1342d20ecd85ef8e332d652a2` of
https://github.com/jakubkrehel/skills. They are rules-only markdown: no
scripts were vendored and nothing here phones home. Read the relevant
vendored file before reviewing; do not paraphrase from memory when the
file is right there.

- Start broad with `vendor/jakubkrehel/better-interface/RULES.md`, which
  routes a screen or flow across disciplines and consolidates one ranked
  report. Let its findings tell you which specialist to open next.
- Open only the specialists the review needs:
  `better-accessibility` (WCAG 2.2, keyboard, ARIA, forms, hit areas),
  `better-layout` (grouping, spacing, adaptivity),
  `better-writing` (product copy patterns),
  `better-typography` (scale, wrapping, font features),
  `better-colors` (semantic tokens, measured contrast),
  `better-ui` (surfaces, icons, optical polish),
  `better-motion` (what should animate, duration and easing values).
  Each folder's reference files sit beside its SKILL.md.
- Updating means bumping the pin in `tools/fetch-third-party-skills.sh`
  and `LICENSES.md` together. Never edit fetched files in place; local
  adaptations belong in this wrapper (see `vendor/jakubkrehel/LOCAL-OVERRIDES.md`).

Gap-depth rules fetched pinned (MIT, `42241ae`) from
Owl-Listener/designer-skills into `vendor/designer-skills/` — read only
the one the task needs, never resident: research (jobs-to-be-done,
journey-map, interview-script, survey-design, usability-test-plan,
qual-quant-triangulation), strategy (information-architecture,
service-blueprint, competitive-analysis), interaction (state-machine,
form-design, search-ux, error-handling-ux, navigation-patterns,
conversational-ux), evaluation (heuristic-evaluation,
accessibility-audit, critique-visual-hierarchy,
critique-information-density, critique-affordance), delivery
(handoff-spec, design-qa-checklist), data-visualization,
localization-design. Textbook templates, not evidence: kit evidence
tags, no-invented-users, human picks, EN/AR gates win. Register:
references/designer-skills-adoption.md. Gates: own-code
`tools/interaction_check.py` in detector (KIT-036), run regardless.

## Opt-in plugin87 rules (direct use, `--extras=uxui` only)

plugin87/ux-ui-agent-skills (MIT v3.1.1, pinned `d0ee2fa`) is in
no default profile. Only on human-picked `--extras=uxui` do
`critique`, `design-qa`, `a11y-audit`, `design-doctrine` + `taste/`
fetch sparse rules-only into `vendor/plugin87/` as RULES.md
(upstream `design-review` not fetched: name collision). Verdicts:
references/uxui-adoption.md. Jakub Krehel stays primary; plugin87
is a second adversarial pass, `taste/` reference, doctrine never
loads first. Deterministic class is own-code
`tools/design_qa_check.py` in detector — run regardless.

Overrides — this wrapper and AGENTS.md win over every fetched rule:
selection is the user's eye (numbered options, recommendation
labelled only) and consultation-first (colors/schemas/typography/
imagery) beat doctrine/taste prescriptions; EN/AR parity and
authored Arabic beat upstream examples; the upstream 2,144-system
corpus is never fetched by default and is study-only trademark
reference — never copy a measured brand system as a client's
identity or tokens; upstream gate scripts are never run.

## How to run a review

- Gather evidence first: rendered PNGs of every frame or screen, the
  DESIGN.md brief if one exists, and the code when reviewing an
  implementation. Review what is actually there, not what was intended.
- Run the deterministic brief checker when a DESIGN.md exists, and treat
  its Floor findings as blocking:
  `python3 tools/design-lint.py DESIGN.md`
- Blind critique (folded method): after gates are green, critique the
  rendered screens arguing for rejection — evidence per finding, worst
  first. Critique never substitutes for gates and never judges from
  source alone when a render exists.
- Report findings ranked by severity, each with the evidence, the rule it
  breaks, and the concrete fix in the project's own tokens or styling
  system. Separate blocking failures from polish.
- Stress data-bearing components with worst-case content (longest names,
  largest amounts, empty and error states) and report what breaks.
- For mobile surfaces, check touch targets, safe areas, hover dependence,
  and text survival at larger accessibility sizes.
- Measure, don't eyeball (taste benchmark: every route shipped
  sub-44px links): axe 0 violations, a/button/input/summary >=44px,
  invented-claims sweep. Report numbers.
- Fix only what the user asked to fix. A review request gets a report;
  a polish request gets edits plus before/after renders.

## Boundaries

- New design from scratch belongs to `figcraft_design`, including its
  DESIGN.md brief, surface modes, and checker gates.
- Motion recipes here are guidance for design intent and code handoff;
  FigCraft canvas work stays static unless the user asks for motion.
- Research references with the `exa_search` skill when a review needs
  real-world grounding, preferring primary sources.

## Websites

jakubkrehel/skills + emilkowalski/skills (GitHub): vendored-rules
upstream; reference only, never install through a CLI.
AI-slop: references/ai-slop.md, detector `slop.*`.

Layout: layout_plan audit; defaults = finding.
