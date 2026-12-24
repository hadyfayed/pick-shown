# Component cycle audit: design system -> FigCraft -> design2code -> partial

2026-12-24, after partials/registry/SEO/plugins (PR #19). Question:
we design in FigCraft, design2code gets the code — what improves?

## What the cycle actually was
Hand HTML everywhere. Pages partials hand-authored; registry claimed
34 components mapped design->FigCraft->code, but 26 layout partials
did not exist, no site .figcraft existed, no design2code output was
in the repo, and components.py check passed anyway (only site-partial
existence checked). Tokens were category names, states/variants were
identical boilerplate on every entry, motion/SEO absent from schema.
Registry was a spec dressed as sync. That is the bypass to close.

## Proof run (nav)
components/proof/nav/: fcbuild -> nav.figcraft -> design2code
plugin.run HTML+CSS -> generated.html -> nav.partial.html, hash in
registry. Survived: tokens, flex, button+focus. Lost: nav/a semantics
(div/p), aria/current, RTL logical props, motion, variants/states,
responsive. inspect.code returned empty div — plugin.run is the path.
Full list: components/proof/nav/PROOF.md.

## Implemented now
- Registry truth: status shipped|planned, provenance required.
  Shipped = partial exists + canvas/design2code/output_sha256
  (drift floors) or explicit waiver. Planned = waiver stating spec
  only. 9 shipped (8 site partials waivered hand-authored migration
  queue + nav proven), 25 planned.
- Schema: motion + seo fields required per component.
- Detector components.provenance floor.

## Next improvements, ranked
1. Migrate waivered site partials one by one through canvas ->
   design2code -> semantic/RTL/motion hand layer -> hash. Nav first
   (replace docs nav only after generated+hand layer diffs clean).
2. design2code semantic inference: nav/header/footer/a from layer
   names + href props; logical properties (margin-inline-start) when
   direction=rtl; emit data-component selector from registry id.
3. Canvas component library file (PS/* components with real variants
   en/ar/dark + states) generated from registry, versioned in repo;
   figcraft script today emits names only, not buildable components.
4. Token values, not categories: registry tokens -> DTCG file ->
   FigCraft variables + CSS vars, one hash across all three.
5. Roundtrip diff tool: regenerate partial, diff vs shipped, list
   hand-layer additions; CI floors unlisted hand edits (hash does
   the floor today; diff explains it).
6. Motion/state contracts in canvas: variant frames per state,
   motion spec (duration/easing/reduced) as component props emitted
   to CSS; today motion is hand CSS with no canvas source.
7. Assembled-page gates after partial swap: SEO/a11y/RTL/motion
   rechecked on built pages, not partials alone (seo_check exists;
   add axe + RTL screenshot diff to the same gate).
