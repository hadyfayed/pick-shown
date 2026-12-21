# SVG icon/logo — reference library + tool pipeline

Loaded on demand from `svg-icon-logo` SKILL.md for animal/object
marks and any trace/recreate route.

## Reference library (study anatomy, never ship stock)

Parametric primitives alone produce tidy, characterless marks — the
scorpion round-1 failure. Before drawing an animal/object mark, study
how existing icons simplify the anatomy:

1. **Collect references** (8–12, contact sheet at 32 + 128px): hood/
   silhouette proportions, where the mass sits, what survives at 32px,
   negative-space cuts, stroke-vs-fill language. Sources: SVG Repo
   (mixed licences — check per icon), Lucide/Feather (ISC/MIT, UI
   icons), game-icons.net (CC BY), OpenMoji (CC BY-SA). Record
   per-reference: id/URL, author, licence.
2. **Extract rules, not paths.** Write the anatomy lessons as numbers
   ("hood widest at 35% height, head ≤15% of mark width, coil = flat
   base mass ≥40% width") and build own geometry from primitives.
   Never copy, trace, or lightly edit a stock path into a logo.
3. **Licence ≠ logo rights.** CC BY requires attribution (absurd on a
   product mark); "SVG Repo License" needs no attribution but grants
   no trademark rights and the same icon is available to everyone —
   a stock icon cannot function as a distinctive logo even when the
   licence permits use. References are for learning simplification;
   the shipped mark must be own geometry. Keep the licence record
   with the project files.
4. **Judge references harshly too.** Most stock animal icons are
   cartoon clip-art (eyes, fangs, gradients) that dies at 32px; the
   useful minority teach silhouette economy. Name which references
   taught what in the report; if none beat your parametric attempt
   at 32px, say so.

Worked example: `cobra-logo/REPORT.md` (E-Segments) — 13 SVG Repo
cobras, 3 CC BY / 10 SVG Repo License, side-profile S-neck + flat
coil base was the transferable lesson; front-hood faces were not.

## Tool orchestration (the smart pipeline)

Success = great SVG from a prompt/request, using whatever tools help.
Tool abstinence is not a virtue; measured quality is. Route by intent:

**VectorCraft route (optional, when fetched — `--artcraft=vectorcraft`):**
VectorCraft 0.26.0 live trace is first try for trace-own-exploration
and recreate tasks when installed. Bake-off 2026-12-20 vs VTracer:
mantis IoU 0.987 vs 0.960, cobra 0.996 vs 0.953, banner 0.951 with
all six ring hexes exact (VTracer 0.911). Use Flat Logo / Auto Color
presets + simplify ~50, keep trace live (re-preset after save/reopen)
until expand by-colour; then cleanup (drop bg/seam fills, round
coords) — raw SVG is 3–4× VTracer bytes until simplified. Flat Logo
downsamples >768px (warns). Fallbacks always: VTracer lightweight
default, redraw in-FigCraft palette-true. Alpha: pin+checksum.

**"Recreate this icon" (fidelity target exists):**
render reference large (1024px) → VectorCraft if fetched, else VTracer/redraw trace with fixed
palette → simplify sweep (pick IoU vs node-count sweet spot, usually
simplify≈1) → cleanup: drop background path, round coords with a
proper number parser (implicit decimals `.5.5` corrupt naive regex;
keep native viewBox), title/desc + attribution → QA: overlay IoU
(target ≥0.95), node count, svg-lint, small-size ladder.
Benchmark 2026-12-20 (cobra 322062): trace+cleanup IoU 0.972,
145 commands, 3.6KB vs parametric-from-landmarks plateau 0.79.

**"Make a logo like this / for X" (ownable mark needed):**
reference library for anatomy → own parametric geometry (this skill)
→ trace tools only on own raster exploration (Qwen/redraw) →
primitive-fit traced blobs into named shapes → family row + ladder +
checker. Traced stock is never the deliverable: licence-to-use ≠
trademark-ownable, CC BY attribution on a logo is absurd.

**Reference reconstruction (learning/benchmark):** landmark
measurement from raster (bbox, row/column runs, widest points) →
parametric construction → overlay-diff iteration with IoU logged per
round. Expect ≈0.75–0.80 IoU plateau for organic marks; flowing
tapered bands resist hand Béziers. Use it to learn anatomy, then
decide trace vs parametric by ownership need, not pride.

