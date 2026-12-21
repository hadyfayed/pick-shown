# Anti-convergence: dealing distinct directions

Options generated one at a time converge: each new variant is
the previous one with a swapped accent, and the "choice" is
fake. Fix: **deal** directions like hands — assign each option
a combination of axis values *before* generating anything, so
distinctness is structural, not hoped for. Applies to design
directions, marks/glyphs, banners, copy angles, treatments.

## Axes to vary

Pick 3–5 axes per round; every option gets a value on each.

| Axis | Example values (invent per brief, from inventory) |
|---|---|
| Metaphor / genre | roster, workshop, field guide, stage… |
| Skeleton / composition | rows, grid, single column, split, full-bleed |
| Palette logic | monochrome+one, duotone, colour-as-data, dark plate |
| Type register | grotesque, serif editorial, mono-led, display |
| Voice cadence | plain-spoken, terse fragments, warm narrative |
| Density / rhythm | sparse, dense datasheet, airy with one dense zone |
| Imagery medium | vector geometry, photo, diagram, type-only |
| Motion / interaction | static, scroll-reveal, hover-reveal, configurator |

Values come from the client's real assets/audience (inventory),
not from the banned-defaults list in AGENTS.md — a dealt hand
containing a banned default is re-dealt, or justified in
writing from observed evidence + sign-off.

## Dealing combinations

1. Write the deal table first: rows = options (numbered),
   columns = chosen axes, cells = assigned values. No two
   options may share values on **2 or more** axes — sharing 0–1
   is a real alternative; sharing ≥2 is a reskin.
2. Include at least one hand the agent would not reflexively
   pick (the anti-reflex hand); convergence hides in taste.
3. Generate each option to its dealt hand, equal treatment:
   same fidelity, same content, neutral order. An option that
   drifts onto another's axes is regenerated or relabelled —
   never quietly presented as distinct.
4. Record the deal table with the options (project dir), so
   the human sees *what* differs, not just that it looks
   different.

## Repetition-check tie-in

Dealing prevents convergence *within* a round;
`tools/repetition-check.py` catches convergence *across*
projects: a brief overlapping a recent project on ≥2 of
{palette, skeleton, metaphor, voice} is Floor. Run it on each
dealt direction's brief against the recent-projects register
before presenting; a Floor hand is re-dealt on the overlapping
axes, not argued through. Pass ≠ original — the checker only
proves its deterministic signals did not fire; the deal table
is the human-readable evidence of distinctness.

## User-pick rule preserved

Dealing is preparation, not selection. All strong dealt
options are presented numbered, fairly tested, recommendation
labelled recommendation only; kill only technical failures
(broken render, Floor gate, licence), never taste. Treatments
(frame/ring/plate/colour) are dealt as their own round after
bare forms, per AGENTS.md selection rule. The human's pick —
including "none, re-deal" — goes in `templates/DECISION-LOG.md`.

## Slop cluster + provenance (2026-12-21)

Dealt hands must also pass references/ai-slop.md: count default
tells per option (gradient/glass/badge/centered/3-cards/fade-up/
hype/Inter-default/cream-terracotta); >=5 together floors in
tools/slop_check.py. Each major choice records provenance —
subject/audience/language/content — or it is an unchosen default.
Anti-slop recipes are second-order tells, not distinctness.
