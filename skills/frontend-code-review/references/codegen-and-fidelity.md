# Frontend review — codegen checklist + design-to-code fidelity

Loaded on demand from `frontend-code-review` SKILL.md when the code
is generated or fidelity to a design source is being judged.

## Codegen-review checklist (FigCraft design2code, DeSigma, inspect.code)

Generated code fails in predictable ways. Check each explicitly:

- **Div soup / inert actions** — buttons, tabs, nav rendered as div/p
  with no handler, no focus, no accessible name.
- **Absolute-positioning abuse** — every layer at canvas coordinates;
  the "layout" is the frame size. Fine for a static export, blocking
  for anything that must resize, zoom, localise, or take real data.
- **Fixed canvas** — root locked to 390×844 (or similar), overflow
  hidden clipping content instead of scrolling/reflowing.
- **Token theatre** — vars referenced but never defined (renders
  unstyled), or defined but bypassed by literal hex for half the palette
  (white, on-dark tints are the usual escapees), or token values
  duplicated as literals.
- **Missing states** — no hover/focus/active/disabled, no empty/loading/
  error states, no dark mode. A design file shows one state; production
  needs the rest, and the review must name them.
- **Hard-coded content** — copy, amounts, and names baked in; repeated
  rows unrolled; no props, no data mapping, no i18n/RTL path.
- **Decorative layers as DOM** — status bars, phone chrome, background
  rectangles, and glyph "icons" shipped as elements; screen readers
  announce noise. Mark decorative `aria-hidden`, drop chrome entirely.
- **Invalid nesting** — `<div>` inside `<ul>`, interactive inside
  interactive, headings used for size.
- **Size honesty** — line count and inline-style count vs the same screen
  hand-written; 1,000 lines for one mobile screen is a maintenance
  finding even when it renders correctly.

Verdict scale: **ship** (blocking-free, states present), **ship as static
export only** (pixel-faithful but inert/fixed — fine for a mock or
screenshot, not production), **rework** (undefined tokens, inert actions
presented as UI, or structure that must be rewritten before use).

## Design-to-code fidelity (ledger, contract, verdict)

Adapted from Atharv Jadav's MIT design-to-code skill (via Setproduct's
guide; paraphrased, nothing copied or installed):

- **Evidence ledger.** Label every design decision in the implementation
  *observed* (read directly from source), *inferred* (deduced: spacing
  rhythm, hover state, breakpoint behaviour), or *substituted* (source
  asset/font/icon unavailable, replacement chosen). Reviewers check the
  ledger, not vibes: an inferred value presented as observed is a
  finding. With a FigCraft file as source, geometry/tokens/copy are
  observed; states, responsive behaviour, and semantics are inferred.
  With a screenshot as source, almost everything except copy/layout is
  inferred or substituted — say so up front.
- **Source mode first.** Record one mode before code; it decides
  what counts as truth: *reconstruction* (source wins, taste drift
  is a defect), *greenfield art direction* (brief wins),
  *hybrid expansion* (source system, new surfaces), *variant
  exploration* (options, human picks), *retrofit/repair* (existing
  code wins except the named defect), *semantic scaffold* (structure
  only, styling deferred). One screenshot is one sampled route,
  viewport, theme, state, scroll position — everything outside the
  sample is inferred, and the ledger says so.
- **Reference manifest.** Per source: route, viewport, theme, state,
  authority (which source wins conflicts). Unknown values recorded
  unknown; code acting certain about unshown values is a finding.
  Embedded product screenshots/dashboards inside a page are media
  unless explicitly in scope.
- **Font plan is geometry.** Identify family, check licence, closest
  legal match for commercial faces; never copy font files off a live
  site unlicensed. Verify wrap points at the reference viewport —
  headline breaking after a different word means the plan is wrong;
  a forced `<br>` hides it (detector `design-qa.forced-break`).
- **Fidelity contract before code.** Agree what must match exactly
  (layout, type scale, colour, copy), what may adapt (responsive
  reflow, states), and what the source never showed: one-sentence
  visual thesis, canonical copy, grid/breakpoints, type/spacing
  scales, asset inventory with rights, per-section transform.
  No contract, no fidelity argument later.
- **Build macro to micro.** Shell/landmarks/section geometry →
  first viewport + primary action → fonts/wrapping → components +
  states → assets → borders/focus/hover. Banned shortcuts:
  screenshot as background (detector
  `design-qa.screenshot-background`), giant SVG trace of the page,
  canvas bitmap, absolute-position pile.
- **Verify by rendering.** Stabilise conditions (route, viewport,
  DPR, fonts loaded, theme, state, scroll, animation), screenshot
  own build under exactly those, compare full page + component
  crops side by side at 100%. Fix global causes first: content/
  state, geometry, typography, dominant assets, spacing, colour/
  material, details, interaction, motion. At least two correction
  passes on nontrivial reconstructions; remaining deltas written
  down, no universal pixel-diff percentage. Never claim fidelity
  from code reading alone.
- **Per-section responsive transform.** For each section name the
  transform at smaller widths: preserve, reflow, collapse, reorder,
  crop, simplify, or hide. "It wraps somehow" is not a plan.
  Breakpoints where content/composition fails; test immediately
  above and below each for overflow; one logical DOM, never
  separate desktop/mobile trees; shrunken desktop is a failure.
- **Icons are SVG, never emoji.** Emoji render differently per platform
  and read as decoration to AT; use inline SVG with `aria-hidden` or a
  labelled icon component.
- **Readiness verdict** (in addition to the codegen verdict scale):
  READY / READY WITH SUBSTITUTIONS (ledger lists them) / NOT READY /
  UNVERIFIED (not rendered/checked — the honest default when no render
  comparison happened).

**10-minute review checklist (most problems first):** verdict first
(substituted/unverified changes the review) → scan substituted rows,
each is a visible delta being signed off → font wrap at reference
width → side-by-side at 100% → resize through each breakpoint
(overflow above/below) → keyboard tab pass, visible focus →
DOM search emoji/img icons (detector gates it) → reduced-motion
toggle (empty path is a bug) → console zero new runtime/hydration
errors → dominant asset real DOM/authorised → 200% zoom/long
content → token literals grep → states named → verdict restated
with what was not checked.

**Vocabulary first.** Before inventing a control, compose named
components from the project's vocabulary (shadcn/ui, a registry, or the
design system's own set): list what exists, read usage examples and real
props, then diff = imports + props, not new markup. Accessibility and
token scale are inherited from the vocabulary; a hand-rolled control
must justify why no named component fit. (BoardUI is the worked example
of this pattern — see `css_frameworks`.)

## Sources (license-checked, paraphrased — nothing vendored)

- web.dev Learn Accessibility / responsive design (CC BY 4.0):
  https://web.dev/learn/accessibility/structure ,
  https://web.dev/articles/accessible-responsive-design
- MDN HTML/CSS references (CC BY-SA 2.5): https://developer.mozilla.org
- WCAG 2.2 (W3C, freely citable): https://www.w3.org/TR/WCAG22/
- Vue/React/Svelte official docs for props/performance patterns
  (MIT-licensed repos): https://vuejs.org/guide/best-practices/performance
- Vendored discipline depth: `design_review` skill (Jakub Krehel, MIT).

## Websites

- [web.dev](https://web.dev) for accessibility/performance guidance.
- [MDN](https://developer.mozilla.org) for element/CSS semantics.
- [WCAG 2.2](https://www.w3.org/TR/WCAG22/) for the normative criteria.

## Bounded diff, two-pass reading, blind review (2026-12-21)

Register: references/process-articles-adoption.md (own-words fold).

- **Two-pass source reading.** Pass 1: structure/semantics only —
  hierarchy, components, tokens, states; absolute x/y deliberately
  unread (the metadata trap: coordinates first = transcription).
  Pass 2: geometry against the built layout. Record which pass each
  ledger entry came from.
- **Bounded visual-diff.** Diff at matched viewport/aspect only;
  aspect mismatch = freeze, fix geometry, re-render — never diff
  through it. Budget <2% differing pixels, hard cap 3 correction
  passes, then stop and report the residual deltas in writing.
  `tools/visual_diff.py` produces the sheet; the numbers go in the
  ledger, not adjectives.
- **4-axis scorecard** (score each, never blend): layout / type /
  colour+token / interaction+state. A blended fidelity % that hides
  a broken axis is a finding.
- **Blind numeric reviewer.** Someone/something that did not build
  the screen scores cold from renders + scorecard; a diagnostician
  (may be the builder) explains each delta; rejected findings are
  recorded with the reason, not deleted.

  | Axis | Score /10 | Evidence (diff %, render) | Diagnostician note | Finding kept/rejected + why |
  |---|---|---|---|---|
  | Layout | | | | |
  | Type | | | | |
  | Colour/token | | | | |
  | Interaction/state | | | | |

- **Component-bindings coverage.** Report bound instances ÷ total
  instances per screen (design file and code). Unbound lookalikes
  (same pixels, no component/token binding) count as drift even
  when the diff is green.
