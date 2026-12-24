# Page-archetype proof: FigCraft -> design2code

Built 2026-12-24 headless figcraft-cli 0.21.0 (`build.py`, fcbuild, same pattern as
`components/proof/nav/build.py`) -> `page-archetypes.figcraft`, one page
"Page archetypes", 9 frames in a 3x3 grid, mix identity variables
color/coal `#101114` / color/paper `#F2EDE1` / color/red `#E63B2E` /
color/amber `#E8A33D` (values from `docs/assets/site.css` :root) ->
per frame: `node.find` + `select.set` + `plugin.import`
(figcraft-plugins/design2code) + `plugin.run` export target
"HTML + CSS" -> the nine verbatim outputs concatenated with markers in
`generated.html` (proof artefact, not a valid single page, never
shipped) -> `canvas.png` whole-page render at 0.5x.

| frame | design2code bytes | buttons | absolute |
|---|---|---|---|
| flows-journey-map | 11128 | 0 | 14 |
| catalog-ledger-rail | 11989 | 0 | 3 |
| skills-router-board | 8486 | 0 | 0 |
| tools-terminal-belt | 8246 | 0 | 0 |
| search-command-center | 11092 | 1 | 0 |
| gallery-wall | 9220 | 0 | 0 |
| proof-exhibit | 8116 | 0 | 0 |
| plugins-pack-shelf | 9700 | 0 | 0 |
| pulled-library-shelves | 10952 | 0 | 0 |

## sha256

| file | sha256 |
|---|---|
| `components/proof/page-archetypes/build.py` | `9017be3cd4c85b7c054a37803290d41ccfabd76687f600ce1d29ce4426a2a9f0` |
| `components/proof/page-archetypes/page-archetypes.figcraft` | `73ad06e7d05120693ed1c8c87e8f56e3e2abd18bb0730096e2a313eed3da2fe6` |
| `components/proof/page-archetypes/generated.html` | `e2bcb61657e5b8bfcaf8f38967b94ee0f87f1239788afaec2931212a82844189` |
| `components/proof/page-archetypes/canvas.png` | `fd925f05f112bd5a84dbae382b540ff4c0e37caa1f1e21f5483a779d5a79b46b` |

(PROOF.md itself excluded; regenerate with `build.py` from repo root.
build.py/generated.html/canvas.png are byte-stable across reruns;
the .figcraft binary is not — its hash changes per build, so PROOF.md
must be regenerated with it, never copied across builds.)

## What survived (measured in generated.html)

Element counts across the nine exports: {'div': 116, 'p': 147, 'h1': 9, 'h2': 0, 'button': 1, 'nav': 0, 'header': 9, 'section': 27, 'a': 0, 'ul': 3, 'li': 7}.
Other markers: {'physical margin-left/right': 0, 'logical margin-inline': 111, 'href attributes': 0, 'aria- attributes': 60, 'data-layer attributes': 283, 'TODO(agent) markers': 9, 'prefers-reduced-motion': 9, '@media blocks': 9}.
Tokens as CSS variables (value-matched to the four mix variables),
text, colours, radii, button elements with focus/hover/active, and
whatever semantics layer naming earned (see counts above — compare
nav proof, where naming alone earned none).

## What codegen lost (hand layer must restore, never silently)

- Semantics/landmarks and real links: no href is invented by design;
  interactive-looking chips/filters/tiles stayed div/p — only the one
  layer named button-* became a <button>, and no <nav>/<a> was emitted
  (h1/header/section naming did survive: see counts).
  heading order, nav/header/section truth and aria state must be
  checked against the counts above after assembly, per page.
- RTL/Arabic: check the physical-vs-logical counts above; Arabic copy,
  dir handling and native review are not in canvas or code (UNVERIFIED).
- Motion: canvas is static; transitions/reveal/reduced-motion beyond
  any generated guard are hand-layer work.
- States/variants: hover/focus only where generated; en/ar/dark
  variants and disabled/empty/error/loading states are not in canvas.
- Responsive: frames are fixed 1200x760 archetypes; breakpoint
  behaviour, overflow at 320/390 and text scaling must be proven in
  the shipped pages, not assumed from fluid shell code.
- Data truth: canvas labels are archetype specimens (real page/skill/
  plugin names, no invented counts); shipped pages must derive counts
  and lists from source data, never copy specimen text as fact.
- Search/forms/interaction wiring, SEO/head, internal-link truth:
  assembled-page responsibilities, absent here.

Verdict: design2code output is a starting skeleton per archetype, not
the shipped page. Shipped page = generated skeleton + semantic/RTL/
motion/state/data layer, with every hand addition listed here or in a
registry waiver. inspect.code is not used as proof (empty on nav).
