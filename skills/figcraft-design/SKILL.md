---
name: figcraft-design
description: "Design web/mobile screens in FigCraft: DESIGN.md to PNG proof. Use when asked for design/mockup/app screen. Use design-review for critique."
allowed-tools: Read, Grep, Glob, Write, Edit, Bash
---

> **Pick Shown router** — needs kit helpers/tools/fetched rules; full kit: https://github.com/hadyfayed/pick-shown. Missing pieces? Say so, don't improvise.

# FigCraft Design

> **Helpers:** logo/mark/icon/favicon/SVG → load `svg-icon-logo` +
> `logo-design` alongside, never improvise geometry. Selection rule:
> numbered options, user picks; treatments are recommendations.


## Start with a design brief
- Write DESIGN.md brief before canvas; save beside design file for reuse.
- YAML front matter: machine-readable color/typography/radius/spacing/component tokens.
- Prose sections (overview/colors/typography/layout/elevation/shapes): why each value exists, how to apply.
- Ground in subject: product, audience, primary job; real content, no lorem ipsum.
- Brief wins: user-pinned palette/font/era/look followed exactly; spend only free choices on originality.
- Refinement preserves identity/copy; redesign replaces visual world, earns fresh brief.
- Lint brief before building + delivering (contrast/claims/sections/placeholder copy/tells). Fix Floors; Reflex needs recorded reason.

```text
python3 tools/design-lint.py DESIGN.md
```
- Direction open: 2-3 distinct directions, render side by side, user picks. Brief pins direction: build it.
- **Option rounds:** A=directions pre-schema-lock, vary >=2 axes; B=refinements of locked skeleton. Record in OPTIONS.md.
- **Font contract:** Inter (FigCraft-shipped) + host Arabic named in DESIGN.md default; Plex opt-in install only (README Fonts), never silent.
- **Options gate (Floor):** consult colors/schemas/type/imagery/nav/footer inline, then numbered images; OPTIONS.md + options_check. Names ≠ shown.
- Selection rule (AGENTS.md) applies to variants + treatments.

## Anti-self-repetition gate (Floor)

Check recent work: `projects-register.md` palette/type/skeleton/metaphor/voice incl. rejected. Diff DESIGN.md vs register; record:

```text
python3 tools/repetition-check.py DESIGN.md <register DESIGN.md paths...>
```
- Overlap in ≥2 of {palette, skeleton, metaphor, voice} = Floor unless brief justifies from client assets. Checker is narrow; read register yourself.
- Variants differ in ≥2 structural axes, not palette alone.
- A design that passes every lint gate but could be swapped with a recent project by changing the logo has failed. Checker pass ≠ quality.
- Add every presented project (accepted or rejected) to the register with its DESIGN.md path before starting the next one.

## Companion skills (words and identity before canvas)

`copywriting-voice` when audience/offer/proof/voice undecided — approve
words before frames. `brand-identity` concept gate before layout: one
sentence a stranger can repeat; deleting decoration must not leave a
headline on empty ground.

## Choose the surface mode

Persuade (landing/marketing/pricing: bold POV) · Operate (apps/
dashboards: scanability, familiar patterns) · Read (docs: comprehension)
· Experience (portfolio/gallery: work leads). Ambition scales with mode.

## Build in FigCraft headless
- Host install: `figcraft-cli` on PATH or `$FIGCRAFT_CLI`; read its docs when a command/gotcha is unclear.
- `figcraft-cli --version` first; installed build beats any doc (early alpha; gotchas verified 0.21.0).
- Commands: cached `COMMANDS.md` cheatsheet here (34 used, ~6KB), never dump `commands --json` (~300KB); regenerate after FigCraft upgrade.
- Batch for token/call efficiency: one `run` script per build, never
  one call per node; `tools/fcbuild.py` builders, `tools/fc_patch.py`
  for edits, targeted `info`/`diff`/`node.find` (no document dumps).
- Site options: do not hand-build frames or bookkeeping.
  `tools/site_frames.py --design DESIGN.md --copy COPY.md
  --options-file projects/<name>/OPTIONS.md --out script.json`
  emits EN+AR x web1440+mobile390 frames in the consulted/picked
  schema only (`--directions` only pre-lock Round A; refuses
  recommendation-only), RTL-mirrored, computed contrast;
  build it quiet with `tools/fc_build.py script.json --out
  design.figcraft` (per-step JSON to checks/fc-run.json, not
  context), then `tools/proof_sheet.py` for the numbered sheet
  shown inline. Mark options: `tools/mark_sheet.py` (32px sheet
  before presenting). Stage verdict before any pick/delivery:
  `tools/gate.py projects/<name> --stage design` (or `mark`/`axes`);
  WAITING-HUMAN means stop for the pick, never proceed on the
  recommendation.
  Measured routes + MCP `batch` rules: read
  [references/build-plugins-binding.md](references/build-plugins-binding.md)
  §Batching before a large build/edit.
- Plugins (design-lint/token-binder/design2code/redraw/Tidy/Swatch)
  and token variable binding: read
  [references/build-plugins-binding.md](references/build-plugins-binding.md)
  before using either; never claim bindings restyle screens unless
  created + verified.
- Headless CLI for scripted builds, stdio MCP interactive, GUI never for agent work.
- Command script = JSON array of command/params, named steps, nested `node.create` children:

```text
figcraft-cli run design-script.json --out design.figcraft
figcraft-cli export design.figcraft --page "01 · Screens" -o exports --scale 2
figcraft-cli render design.figcraft --page "01 · Screens" -o overview.png
figcraft-cli info design.figcraft
```
- Always `--page` on export/render (default = first page = design system, silently wrong).
- `--no-system-fonts` on run/export/render for cross-machine match (built-in fonts only).
- Gotchas: gradients `props.fills` stop array; shadows 8-digit hex alpha; child coords parent-relative; text width + `props.textAlign`, Inter built in.
- Design system first page `00 · Design System` (palette/type/spacing/components); screens on flow-named pages.
- Build from brief tokens + existing components, not hardcoded values; say plainly when a raw value was needed.
- Editable layers, real text/hierarchy; flattened screenshot = reference only, never the design.
- Assemble section by section; inspect sizes/fills/layout/text after each major step.

## Principles + frames (on demand)

Type/icon/structure principles, anti-default list, contrast maths,
web/mobile frame sizes, worst-content stress: read
[references/principles-and-frames.md](references/principles-and-frames.md)
before building frames — not for brief/QA-only work. Non-negotiables
stay here: type carries personality, line length ≤~80 chars, contrast
computed numerically (AA 4.5:1 / 3:1 large) and recorded, one spacing
rhythm + small radius scale, mobile 390×844 / web 1440 unless brief
says otherwise, touch targets ≥44pt, no hover-dependent mobile
affordances.

## Run visual QA before delivering
- Three gate tiers: Floor never ships (contrast <AA, placeholder/
  invented copy, clipped/overlapping text, broken glyphs/mobile frame,
  missing brief sections); Reflex (AI-default tells) ships only with
  reason recorded; Finish never blocks alone.
- `tools/design-lint.py DESIGN.md`: fix every Floor. Checker reads the
  brief, not canvas — complements visual inspection; pass ≠ good.
  `tools/gate.py projects/<name> --stage design` is the one quiet
  checkpoint verdict (options/copy/findings/stage registers);
  detector PASS alone is not project READY.
- Export PNG of every frame @2x; read images yourself before calling it done.
- Inspect: overlap/clipped text, broken glyphs, floating elements, uneven spacing, blank renders.
- Critique vs brief + surface mode; rank blocking→polish; iterate until blocking/major gone.
- Reopen final file (`info` + render `--page` screens); confirm dimensions — delivered file = verified file.
- State FigCraft limits plainly (early alpha, experimental `.fig`); never promise Figma parity.

## Deliver and present
- `projects/<project>/`: editable `.figcraft`, PNG/frame, overview
  (`01 · Screens`, reading order, mobile first, 80pt gaps, neutral
  bg), DESIGN.md/CRITIQUE.md, builder scripts (reproducible).
- Show overview in reply; link each file own line; offer next step.

## More (progressive disclosure)

Research/alternatives: Read [references/research-and-alternatives.md](references/research-and-alternatives.md) when that stage applies — not by default.
Prototyping: [references/prototype-and-motion.md](references/prototype-and-motion.md) when wiring interactions.
AI-slop: references/ai-slop.md, detector `slop.*`.

Layout: layout_plan sections/pages/nav/footer; >=4 types EN+AR.
