# FigCraft prototyping + motion (on demand)

Folded own-words from FauziFerdiansyah/skill-figcraft (MIT, pin
`52d91ab`, credited in LICENSES.md; survey
references/artcraft-repos-adoption.md). Load only when wiring a
prototype or FigCraft transitions — not by default. Command ids
verified present in FigCraft 0.21.0 registry; behavioural traps
below are upstream-reported, re-verify on the installed build
before trusting them in a gate.

## Prototype wiring

- Inventory interactions first: trigger, source node, destination,
  transition, close/back path. No destination without a way back;
  walk the reachability graph and list dead ends before presenting.
- Overflow/scroll regions: viewport frame + oversized track.
  `overflow` may be write-only in inspection — verify by
  track > viewport geometry or saved `document.json`, never by
  reading the flag back.
- `changeTo` variant swaps silently no-op on non-variant targets:
  confirm the target is a variant instance before wiring, and
  verify the swap in preview, not by command success.
- Overlays: explicit close path (scrim, close control, Esc where
  supported) + focus return; an overlay with no close is a Floor.
- Form boundary: prototype states simulate typing/focus/error;
  they are not editable inputs. Label simulated states in the
  handoff so nobody mistakes them for working forms.
- Headless `proto.preview` success is NOT evidence the flow works.
  Gate = named manual click-through checks (each trigger, each
  close path, RTL mirror) recorded with the render proof.

## Motion in FigCraft

- Duration/easing per interaction kind, exits faster than
  entrances, routine UI transitions capped ~400ms; longer only
  for deliberate brand moments the user picked.
- Smart Animate pairing: same layer name, depth, and type across
  frames; duplicate-then-edit the frame instead of rebuilding, or
  pairing silently falls back to dissolve.
- `afterDelay`/`delayMs` restraint: auto-advance only where the
  real product auto-advances; never to make a demo feel alive.
- Motion direction/personality decisions belong to the
  consultation gate (motion-design skill, Emil + LottieFiles
  direction); this file is FigCraft mechanics only.

## Prototype gate (separate from visual review)

Pass/fail, no 100-point score as verdict (a score masks a Floor):
every trigger fires, every overlay closes, no dead ends, overflow
regions scroll, variant swaps visibly change, RTL flow order
mirrors, simulated-form boundary labelled. Record in the gate
report beside detector output.
