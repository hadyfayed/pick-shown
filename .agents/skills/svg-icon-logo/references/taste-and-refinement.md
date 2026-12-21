## Taste gates (added 2026-12-20, after scorpion-db round 1 failed)

Round 1 passed every checker and hady called all three "very bad" —
metaphors, execution, AND family language. Checker-clean ≠ good is
now enforced, not just noted:

1. **Family audit before family-first.** Render all siblings large +
   32px; name each one's genre/construction/weight. If siblings span
   multiple genres, there is no family to join — propose a system
   (shared DNA from the studio/parent mark) and show the full row.
   One mark cannot fix a broken family.
2. **Metaphor ranking before drawing.** List 4–5 metaphors tied to
   what the product does/refuses, kill-test each ("reads as X before
   Y"), pick by argument. Drawing-ease is not an argument.
3. **Variant count + user pick.** 12+ thumbnails minimum, contact
   sheet, fair-test all strong variants, numbered options, user picks
   (Selection rule above). Agent kills only technical failures.
   Three concepts presented = three unfiltered guesses.
4. **Row test.** Judge in the family row at 32px and alone at 512px.
   If it needs its caption, it failed.
5. **Cliché accounting.** Name the universal cliché in the mark
   (cylinder = database) and what element differentiates it; if the
   differentiator is the smallest element, say so in the critique.
6. **Honest ceiling.** State what the output is (competent system vs
   final art) and what a designer pass would still need to do.
   Overselling parametric tidiness as design is the failure mode.

## No-reference route (prompt only, proven 2026-12-20 mantis-colony)

No reference from user ≠ no reference. Manufacture it:
1. Metaphor ranking tied to product refusal (mantis: unconnected colony
   dots = no orchestrator hub — encode the refusal, kill hub clichés).
2. Find references yourself (SVG Repo etc.), licence-record, extract
   anatomy rules.
3. Generate exploration rasters (host image model, or local Qwen via ComfyUI — any harness): 3x3 flat
   silhouette contact sheet, one colour; fair-test every strong cell
   at 32px and present numbered options for the user to pick.
4. Trace own exploration winner (VTracer fixed palette, simplify sweep
   until svg-lint passes; mantis F1: simplify 4, IoU 0.954, 395 cmds).
   Own generated source = ownable; traced stock never is.
5. Family fit (frame/ring/palette/ladder/mono) + honest ceiling:
   traced organic paths need designer redraw as named shapes to match
   parametric siblings; say so.

## Refinement pass (after a winner is loved)
Don't redesign a loved mark; refine it measured. (1) Sweep 8-12 variants
changing one weakness at a time (antennae, dots, weight, balance), contact
sheet with 16/32px, self-kill in writing. (2) Run two routes in parallel:
parametric named-shape redraw (editability, small-size boldness) and
trace-cleanup sweep (speckle/corner thresholds) on own exploration
(fidelity). Measure both: IoU vs winner, path commands, bytes, ink area,
small-size pixel survival. (3) Expect parametric IoU to plateau ~0.5 on
organic silhouettes — it wins structure, loses character; traced-clean
often wins the mark itself at a fraction of commands. Recommend by
measure, keep both: traced for shipping, parametric as editable source.
Worked example: mantis-colony v2 (F1 395 cmds -> R3 119 cmds IoU 0.959;
R1 parametric 25 cmds IoU 0.470, bolder @16px, grasshopper-leaning).

## Folded from kaankiziltug/logo-design-skill (MIT, evaluated 2026-12-20)

Upstream now: 1,432-logo classified reference library (trademarks of
owners, study-only, MIT does not cover them — TRADEMARKS.md), 14
references, Python audit/test-sheet/presentation/export tools. We did
NOT vendor it: 24MB mostly trademarked logos we must not redistribute
as ours, and its scripts were not run/copied (execution-risk flag on
the clone; text read only). Folded in our words + own code below.
Revisit direct vendoring only with hady's explicit go-ahead.
Pinned evaluated commit: 9e92d677c1c4b971c13f492d62d81a3de7d27442.

**Checkpoint = hady's selection rule, upstream-validated.** Their
workflow pauses after concepts: overview image + one line each +
labelled recommendation, STOP, user picks, only then build the kit
(palette/lockups/favicon/board/guidelines). Same as our Selection
rule — kit-building before the pick is wasted work on an unapproved
direction. Greyscale concepts first (colour triggers taste debates
before form is judged); colour hint only on the recommendation.

**Mark-type spread.** Concepts must span >=2 mark types (wordmark,
monogram, letterform, pictorial, abstract, emblem, mascot,
combination) — 8-12 one-sentence concepts, each with an ownable
twist; a sentence that could describe a competitor is not a concept.
Word map first: name/offering/adjectives/promise -> nouns, metaphors,
opposites; circle intersections. Category cliche audit before drawing.

**Library-calibrated complexity.** Real square symbols: median ~53
anchors, p75 ~96, p90 ~194; median 2 colours, ~75% <=3; ~47% of
standalone icons single-colour; gradients ~19%. Blue ~22% in tech =
camouflage. Hexagon base = 8% overall, 10% dev/cloud/data — a
category cliche: our segment hexagon must earn its keep via the
roster/vertex system, not shape alone. Containment 32% and negative
space 20% are the commonest techniques; negative space + hidden
meaning cluster in exemplary marks.

**Production audit** (`bin/logo-audit.py`, own code): live text /
raster / foreignObject = FAIL; filters, masks, gradients, >4 colours,
>3 stroke widths, elements <1/48 canvas, near-miss angles (0.3-3deg
off clean) = WARN; path commands judged vs library percentiles.
Run beside svg-lint.py before presenting and on final artwork.
Proof 2026-12-20: mantis R3 PASS (119 cmds, p75-p90 traced-organic);
cobra B PASS with warns (5 stroke widths, 7 sub-1/48 elements).

**Extended test battery** (beyond ladder/mono/family): squint-blur
(silhouette alone distinctive?), mirror (proportion errors you
adapted to), rotate 90/180 + unintended readings, familiarity test
(feels familiar + not yours = someone else's), peer test (beside 3-4
exemplary marks same size, equally resolved?), shelf vs competitors,
letter test (custom letter still reads as that letter), junction
zoom (notches/slivers/ink traps), greyscale value separation,
reversed version thinned ~3% if irradiation makes it heavier,
documented minimum size, circular-crop avatar, embroidery/cutter
(no hairlines, gaps >=1mm at chest size). Record what was adjusted
when presenting, not just pass/fail.

**After the pick — delivery kit checklist:** refined geometry +
small-size cut + thinned reversed; colour HEX/RGB/CMYK/spot;
horizontal/stacked/symbol/wordmark lockups; favicon.ico + PNG icon
set + webmanifest + head snippet (simplified favicon source if the
mark mushes at 16px); presentation board with industry-true mockups
(dev tool = README/terminal, not cup/bag); one-page guidelines
(clearspace from a mark element, min sizes, misuse). Honesty: no
trademark clearance guarantee — recommend professional search +
reverse image search; state font licences and whether outlines are
constructed or still owed.

**What we have that upstream lacks** (keep, don't trade away):
generation exploration + tracing OWN exploration (ownable), redraw/
VTracer pipeline with IoU measurement, family/segment system,
licence routing per reference, numbered all-variants user pick
(upstream pre-selects 3 — hady's rule is stronger), anti-self-
repetition. Upstream is parametric-only and pre-filters by agent
score; that is exactly the selection failure hady corrected.
