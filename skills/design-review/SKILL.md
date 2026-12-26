---
name: design-review
description: "Critique/polish screens/UI by discipline, one ranked report. Use when reviewing design. Use figcraft-design for new designs."
allowed-tools: Read, Grep, Glob, Write, Edit, Bash
---

> **Pick Shown router** — needs kit helpers/tools/fetched rules; full kit: https://github.com/hadyfayed/pick-shown. Missing pieces? Say so, don't improvise.

# Design Review


Polish-by-discipline companion to `figcraft_design` (the builder for new
canvas designs). This skill reviews/refines existing screens or code;
never start from scratch here, never override DESIGN.md tokens — report
where work breaks its own system.

## Fetched rules (direct use, fetch-on-install)

Discipline rules fetch at install (kit rule: fetched, never committed;
`./install.sh` if `vendor/` missing) from Jakub Krehel's skills (MIT,
pin `f8457b0`, github.com/jakubkrehel/skills), rules-only, no scripts.
Read the vendored file before reviewing; never paraphrase from memory.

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
- Pin bumps: fetch script + `LICENSES.md` together. Never edit fetched
  files; adaptations live in this wrapper.

Gap-depth rules (Owl-Listener/designer-skills, MIT `42241ae`,
`vendor/designer-skills/`): read only the one needed — research,
strategy, interaction, evaluation, delivery, data-viz, localization
(register: references/designer-skills-adoption.md). Templates, not
evidence: kit tags, human picks, EN/AR gates win. Own-code
`tools/interaction_check.py` runs regardless.

## Impeccable playbooks (fetch-on-install)

pbakaus/impeccable (Apache-2.0 v4.13.20, pin `bf2be0d`) verb
playbooks fetch rules-only into `vendor/impeccable/reference/`
(design/marketing-site/all, not core; register:
references/impeccable-adoption.md). One playbook per verb, never
the tree: critique(+rubric), audit, polish, bolder, quieter,
distill, typeset, layout, colorize, shape, extract, document,
craft-floor (pre-edit). Kit owners win their lane: animate ->
motion-design, clarify -> copywriting-voice, harden/adapt ->
quality-gates+i18n-qa (EN/AR RTL; upstream has no Arabic depth),
new-work -> figcraft-design. Upstream rule ids may label
findings; kit detector `slop.*` decides readiness. Detector
engine, hooks, live server, launcher binary, npx route: never
fetched/run. Live = method only: numbered options shown
(proof_sheet/kit_ui), user picks, bake via design2code. Census
first: existing standalone impeccable = use-existing, no vendor
duplicate (fetch enforces). Selection/consultation-first + EN/AR
beat every playbook; attribution travels, marks stay upstream's;
no Pro upsell/usage/update flow.

## Opt-in plugin87 rules (direct use, `--extras=uxui` only)

plugin87 (MIT v3.1.1, `d0ee2fa`), no default profile: only
human-picked `--extras=uxui` fetches critique/design-qa/a11y-audit/
design-doctrine + `taste/` rules-only into `vendor/plugin87/`
(references/uxui-adoption.md). Jakub stays primary; plugin87 is a
second adversarial pass, doctrine never first. Own-code
`tools/design_qa_check.py` runs regardless.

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
