# Concept gate & kill test (folded, in our words)

Adapted from the brand-design skill in langchain-ai/design-agent
(https://github.com/langchain-ai/design-agent, Apache-2.0, pinned at
commit `b9661f5bd5fc688dcd9bed37aca62002877d4e0f` when read). Folded
rather than vendored because the upstream skill is wired to its own brand
pack and lint tooling; the judgment below is what we keep.

## The gate (before any layout)

Name the concept in one sentence a stranger could repeat. It must be one
of:

- **a real thing shown** — the actual product screen, real output, real
  data, the real workflow;
- **a specific idea** — a concrete visual metaphor or twist only this
  piece/brand could make, grounded in observed facts about the client;
- **bold type** — the message itself, set large and exact, nothing
  competing.

Brand shapes arranged on a canvas are not a concept, and invented
atmosphere (a cabinet, a datasheet, an OS) chosen to fill the gap where
strategy should be is not a specific idea.

## The kill test

Delete every decorative node, line, dot, glow, and gradient. If what is
left still says the thing, the concept is real. If it is a headline on an
empty ground, it was wallpaper. Abstract dot/node/network fields used as
texture are never the answer.

## Weak pass = reject

A piece that passes every lint/checker gate and still reads as generic
AI marketing — or could be swapped with a recent project by changing the
logo — has failed. Shipping it costs more than shipping nothing. This
gate outranks every "fill the frame" instinct and every checker score;
gates are the floor, this is the bar.

## Supporting decisions (after the gate)

- **Ground**: chosen for this piece/surface from what the brand allows;
  leave real empty space — a third-empty frame reads confident, a full
  one reads nervous.
- **One accent**: one element per frame carries it (the key number, the
  active step, the new thing). A second competing bright colour, a
  decorative gradient, or accent-as-ornament is a defect. Category/state
  colours are used for meaning only.
- **Type roles**: display for headlines, text for everything else, mono
  only for literal values (code, data, file names, commands) — never as
  atmosphere. Author casing as written; don't fake it with transforms.
- **Difference is the design**: variants/items must differ in structure,
  not just recolour one template (see the anti-self-repetition gate in
  `figcraft_design`).
- **Brand facts come from the source of truth** (DESIGN.md / TONE.md /
  strategy doc), never from memory or invention; if it doesn't cover a
  case, use its closest rule, say what was chosen, and ask for the
  missing asset rather than inventing one.
