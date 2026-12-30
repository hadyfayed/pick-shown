---
name: svg-icon-logo
description: "SVG icons/marks: primitive grid, render ladder 16-512, family/lint gates, tracing. Use when designing/cleaning a mark. Use brand-identity for strategy."
allowed-tools: Read, Grep, Glob, Write, Edit, Bash
---

> **Pick Shown router** — needs kit helpers/tools/fetched rules; full kit: https://github.com/hadyfayed/pick-shown. Missing pieces? Say so, don't improvise.

# SVG Icon & Logo

> **Role: cross-cutting helper** (with `logo-design`) to all kit
> skills: any workflow needing a mark/icon/SVG loads this alongside.


Make SVG icons/logos that don't look AI-generated. Usual failure:
blind Bézier guessing, no grid/stroke system/optical correction, never
rendered at 16px. Fix: never hand-write paths — named primitives on a
grid, code-computed coordinates, render at real sizes, checker gate.

Companions: `brand_identity` (concept gate, family/language first),
`figcraft_design` (place marks in screens), redraw plugin / VTracer
(raster exploration → trace → primitive cleanup, see Composition).

## Selection rule (hady, 2026-12-20 — overrides self-kill habits below)

"Ask the user what he prefers, not select for him" (hady). Generate
volume → fair-test ALL strong variants (same treatment, equal tiles,
neutral order) → numbered sheet → **user picks by number** → then
refine/commit. **Show the sheet:** attach rendered numbered option
images inline in chat/report + `OPTIONS.md` manifest
(`tools/options_check.py` floors unshown options). Kill only
technical failures (illegible, licence-blocked,
broken geometry); taste/metaphor/system compliance = labelled
recommendation after the sheet, never a pre-filter. Checker/IoU counts
are facts beside options, not burial tools. (Mantis lesson: pre-selection
buried better cells 5, 7, 8.)

**System treatments are user decisions, not defaults.** Never impose
frame/plate/ring/colour on an option sheet — it pre-decides the system
and contaminates the glyph decision. Sequence: (1) glyph/concept
options BARE, numbered, user picks; (2) treatments (bare/frame/
frame+ring/ring/plate/mono+accent) side by side, numbered T1…, user
picks. Recommendation separate + labelled. Only a family treatment the
user already approved may default, and the sheet must say so.

## Method (both modes)

1. **Family first.** Study sibling marks: plate, padding, colour role,
   detail level, silhouette weight. New mark belongs or it fails,
   however pretty alone. Render beside siblings before judging.
2. **One-sentence concept**, structural not decorative ("segmented tail
   curling over a data stack"). Kill literal clip-art: no cartoon
   animals, no faces, no gradient mush hiding weak geometry.
3. **Primitive inventory.** List shapes before drawing: circles, arcs,
   bars, ellipses, polygons, with centre/radius/angle parameters.
   If a shape can't be named, it can't be controlled.
4. **Generate by code.** A script emits the SVG from parameters.
   Coordinates are computed (polar placement, symmetry by construction),
   never typed from imagination. Symmetry = mirror in code, not eyeball.
5. **Render ladder.** 16/24/32/48/128/512px, mono + colour, light +
   dark, beside family. View the renders. Fix the most visible defect
   first; detail last.
6. **Checker gate** (`bin/svg-lint.py`): accessible name (`<title>`
   or aria-label; decorative = aria-hidden; optimizer title/desc
   stripping off), path/node count, closed paths, stroke-width set,
   viewBox/padding, colours vs palette, transforms.
   Checker-clean ≠ good; checker-dirty = not done.
7. **Optical correction** after geometry: junctions look heavy (thin
   3–5%), pointed terminals overshoot slightly, asymmetric marks shift
   off geometric centre until they look centred, small sizes may need a
   simplified variant — that's a variant, not a failure.

## References + pipeline (conditional)

Animal/object marks: study reference anatomy first (8–12 refs,
rules as numbers, never copy/trace stock paths; licence ≠ trademark
rights — shipped mark is own geometry). Trace/recreate/logo-like
routes: VectorCraft live-trace first when fetched, VTracer/redraw
fallback, IoU + ladder QA. Full routes, benchmarks, licence fences:
[references/library-and-pipeline.md](references/library-and-pipeline.md)
— read before drawing an animal/object mark or tracing anything.
Pure primitive icon work needs only Method + Icon mode below.

## Icon mode (UI icons)

Lucide/Feather construction rules (folded, lucide.dev specification):
24×24 canvas, ≥1px edge padding, 2px strokes, round caps/joins,
≥2px gaps between elements, corner radius 2px (≥8px elements) / 1px
(smaller), coordinates on pixel grid where possible, visual weight
matched to circle/square references, detail level matched to set.
One stroke width per set. Filled icons: same grid, silhouette first.

## Logo mode (marks)

- Grid: define unit (e.g. mark in 512 box, padding %, plate radius)
  from family/existing marks, not golden-ratio theatre. Proportional
  relationships must be stated as numbers that survive in the script.
- Black/mono first: silhouette must read in one colour at 16px before
  colour/gradient is allowed. Gradient only as family language, never
  as rescue.
- Variants: colour, mono, reversed; lockup + clearspace = x-height of
  a mark element, stated numerically.
- Shelf test: beside siblings + competitors at same size; if it reads
  as a different family, redesign, don't recolour.

## Anti-slop rules

- No path soup: >~12 paths or >~200 nodes for a mark = redraw simpler.
  Traced detail (raptor-style engraving) is a different genre; don't
  mix genres in one family.
- No transform soup, no nested groups hiding scale, no decimal spam
  (round to ≤2dp), no unused defs/gradients.
- No literal animal faces/eyes; predator = one anatomical idea
  (fang, talon, tail, claw) abstracted to primitives.
- Colours only from palette/tokens; checker enforces.

## Mark sheet + critique (required before presenting)

Generate parametric variants + contact sheet with
`python3 tools/mark_sheet.py --name <brand> --letter <L> --out DIR`
(grid primitives: bars, cut letter, monogram, square, ticks, rails;
SVG per variant + sheet at 16/32/64/256px, light+dark). **A 32px
sheet is required before presenting mark options** — options that
only read at 256px are not options. Critique every variant against
the sheet's checklist (16/32px legibility, mono silhouette, one
idea, grid/stroke consistency, family fit, no path soup, licence:
own geometry) and record pass/fail per variant beside the numbered
sheet; kills only for technical failures (selection rule above).

## Checker

`bin/svg-lint.py file.svg [--palette #DD503F,#0F1215] [--max-paths N]`
stdlib only; `--selftest` for name cases. Exit 1 on Floor (unnamed
non-decorative art, unclosed filled path, off-palette, path soup).

## More (progressive disclosure)

Taste gates, no-reference route, refinement pass, folded logo-design lessons: Read [references/taste-and-refinement.md](references/taste-and-refinement.md) when that stage applies — not by default.

## References + vc_ops
Free icons = anatomy study only (`mode=reference-only`, own
geometry, IoU ≥0.85 floors). Inspect/trace/export: `tools/vc_ops.py`.
