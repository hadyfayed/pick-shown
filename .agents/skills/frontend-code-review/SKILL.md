---
name: frontend-code-review
description: "Review frontend code: semantics, a11y, responsive, tokens, codegen failures. Use when reviewing UI code. Use design-review for polish."
allowed-tools: Read, Grep, Glob, Write, Edit, Bash
---

> **Pick Shown router** — needs kit helpers/tools/fetched rules; full kit: https://github.com/hadyfayed/pick-shown. Missing pieces? Say so, don't improvise.

# Frontend Code Review


Review generated/hand-written frontend code (React/TSX, Vue, Svelte,
HTML/CSS): keyboard/AT use, resize/zoom/long content, token fidelity,
maintainability. Code-side companion to `design-review` (visual polish)
and `figcraft-design` (canvas/design2code); framework choice/theming is
`css-frameworks`. Depth: design-review's vendored `better-*` rules
(accessibility/colors/layout/typography/motion) — don't duplicate them;
this skill adds code structure, source token fidelity, codegen failure
modes, and a deterministic checker.

## Run the checker first

```text
python3 tools/frontend-lint.py FILE... [--markdown|--json] [--strict]
```

Stdlib-only. Scans tsx/jsx/ts/js/html/vue/svelte/css/scss for magic
hex/px, undefined/unused CSS vars, div-soup, absolute count, inline
styles, missing alt/labels, positive tabindex, outline removal, div
click handlers, zero `<button>`/`<a>`, invalid `<ul>` children, heading
outline, missing focus, Tailwind arbitrary values, `!important`.
`--strict` exits 1 on blocking findings (CI/codegen gate).

The checker is a floor, not a verdict. It cannot judge contrast pairs,
reading/focus order, component APIs, or whether absolute positioning is a
legitimate overlay. Every checker finding still gets a human sentence:
evidence, rule broken, concrete fix in the project's own tokens.

## Review order

1. **Semantics & landmarks.** One `<main>`, header/nav/footer where they
   exist, headings in order with one `<h1>`, lists as `<ul>/<li>`, tables
   for tabular data. A `<section>` is only a landmark when accessibly
   named. Prefer native elements over ARIA roles; ARIA that restates the
   native semantics is noise, wrong ARIA is worse than none.
2. **Interactivity.** Every action is a `<button>`, every navigation an
   `<a href>`. Clickable divs, `<p>` "buttons", and icon-only controls
   without an accessible name are blocking. Check visible
   `:focus-visible`, hover/active/disabled states, hit area ≥ 24px
   (WCAG 2.2 AA minimum; 44px preferred on touch), and that focus order
   matches visual order — absolute positioning and CSS order tricks break
   this silently.
3. **Forms.** Every control has a programmatic label (`<label for>`,
   wrapping label, or aria-label as last resort — placeholder is not a
   label), errors are text associated with the field, autocomplete/input
   types are set, and required state is not colour-only.
4. **Images & media.** Informative images have alt text, decorative ones
   `alt=""`, dimensions/aspect-ratio reserved (no layout shift),
   responsive `srcset`/sizes where the image actually varies.
5. **Token fidelity.** Colours, spacing, radii, type sizes come from the
   DESIGN.md / theme tokens, not literals. Magic hex that duplicates a
   token value is drift waiting to happen; a token var used but never
   defined renders as nothing and is blocking. In Tailwind, arbitrary
   values (`w-[342px]`, `bg-[#0B3D2E]`) are the same smell — see
   `css_frameworks` for the `@theme` mapping. Exceptions that are fine:
   0/1px hairlines, token definition files themselves, one-off optical
   nudges with a comment.
6. **Responsive & zoom.** Layout in flow (flex/grid), not coordinates.
   Fixed pixel widths/heights on containers, `100vh` without `dvh`
   fallback, text that clips at 200% zoom or with longer strings (Arabic
   names, larger amounts, RTL), and hover-only affordances are findings.
   Relative units for text; breakpoints where content breaks, not at
   device names. Mobile: safe areas, no hover dependence.
7. **Component structure & props.** One component, one job; repeated rows
   are one component mapped over data, not copy-pasted subtrees. Props are
   typed, minimal, and named for meaning (`amount`, `currency`), not
   presentation (`top`, `left`); no prop drilling through layers that do
   not use the value; state lives at the lowest common owner; keys are
   stable ids, not array indexes for reorderable lists. Generated code
   with zero props and hard-coded copy is a screenshot, not a component —
   say so and name the extraction.
8. **CSS architecture.** One styling system per project (utilities,
   modules, or plain CSS with tokens — not all three). Specificity stays
   flat, `!important` is justified or removed, global element selectors
   do not leak, cascade layers order resets/tokens/components/utilities,
   dark mode and `prefers-reduced-motion` are handled where the design
   has them. Inline `style={{}}` everywhere means no states, no media
   queries, no reuse — flag it as architecture, not taste.
9. **Performance basics.** No layout thrash, images sized and lazy below
   the fold, fonts with `font-display: swap` and subsetting, route-level
   code splitting, no giant component libraries imported whole, lists
   virtualised only when actually long. Measure before optimising;
   report the metric (LCP/INP/CLS), not a vibe.

## Generated code / fidelity (conditional)

Reviewing generated code (design2code/DeSigma/inspect) or judging
design-to-code fidelity: read
[references/codegen-and-fidelity.md](references/codegen-and-fidelity.md)
first — codegen checklist, verdict scales (ship / ship as static
export only / rework), evidence ledger, fidelity contract, 10-minute
checklist, sources. Hand-written code review needs only Review order
above + checker.

## Report format

Ranked findings, blocking first, each: evidence (file/line or checker
metric), rule, fix in project tokens. Then the checker table, then what
was *not* checked (no browser run, no screen reader, contrast pairs not
measured) — never imply a check that did not happen. Fix only what was
asked; a review request gets a report.

Engineering: review vs references/engineering-principles.md (library-first, Big-O/N+1, SOLID/DRY/CLEAN by context); `tools/engineering_check.py` signals.
