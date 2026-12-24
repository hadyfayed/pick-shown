# Nav cycle proof: FigCraft -> design2code -> partial

Built 2026-12-24 headless FigCraft 0.21.0 (`build.py`, fcbuild) ->
`nav.figcraft` (frame `nav`, variables color/coal|paper|red) ->
design2code plugin.run export target "HTML + CSS" -> `generated.html`
-> body+style extracted mechanically -> `nav.partial.html`
(sha256 recorded in components/registry.json provenance; gate verifies).

## What survived
Tokens as CSS variables (value-matched), flex flow, button element +
focus-visible/hover/active, text, colours, radius.

## What codegen lost (hand layer must restore, never silently)
- Semantics: `nav` frame -> `<div>`, links -> `<p>` (no href invented),
  no aria-label/current state. Layer naming alone did not emit nav/a.
- RTL: physical `margin-left`, no logical properties / dir handling.
- Motion: none (no transition/reveal/reduced-motion in canvas or code).
- States/variants: hover/focus only on button; en/ar/dark variants and
  disabled/empty/error states in registry are not in canvas or code.
- Responsive: fixed 1200 shell, no breakpoint behaviour.
- SEO: n/a for a partial; head/SEO belongs to the head partial, but
  heading order/alt/internal-link truth must be checked after assembly.
- inspect.code plugin language returned an empty `<div>` for this frame;
  plugin.run export is the working path. Do not use inspect.code as proof.

Verdict: design2code output is a starting partial, not the shipped
partial. Shipped partial = generated skeleton + semantic/RTL/motion/
state layer, with every hand addition listed here or in registry waiver.
