# Codegen review test — fixture mobile home (re-run after fix-all pass, 2026-12-18)

Checker: this kit's `../tools/frontend-lint.py --markdown` (see the `frontend-code-review` skill).
Ours = design2code **3.0.0** samples in `samples/` (six targets; SwiftUI
not covered by the checker). DeSigma = the DeSigma export of the same frame (comparison file not vendored in this kit);
raw = FigCraft `inspect.code` react (`fixture-mobile-raw-inspect.tsx`).
No browser/screen-reader run (no usable browser on the build VM); fidelity was
verified by geometry audit of generated HTML/CSS vs design bounds — all
structural boxes exact. Evidence ledger: geometry/tokens/copy observed
from the FigCraft file; semantics, states, responsive behaviour inferred.

| Metric | React | HTML | Tailwind | Vue | Svelte | DeSigma | Raw |
|---|---|---|---|---|---|---|---|
| Lines | 197 | 214 | 152 | 191 | 195 | 1019 | 877 |
| div/span | 27 | 32 | 27 | 27 | 27 | 37 | 43 |
| Semantic | 24 | 28 | 24 | 24 | 24 | 0 | 0 |
| `<button>` | 10 | 10 | 10 | 10 | 10 | 0 | 0 |
| absolute | 2 | 2 | 0 | 2 | 2 | 72 | 77 |
| Inline styles | 1 | 0 | 1 | 1 | 0 | 73 | 0 |
| Magic hex | 0 | 0 | 0 | 0 | 0 | 2 | 69 |
| Magic sizes >2 | 176 | 176 | 15 | 176 | 176 | 336 | 322 |
| Vars defined | 12 | 12 | 28 | 12 | 12 | 0 | 0 |
| Vars used | 12 | 12 | 1* | 12 | 12 | 12 | 0 |
| aria-* | 27 | 32 | 27 | 27 | 27 | 0 | 0 |
| Undefined vars | 0 | 0 | 0 | 0 | 0 | 12 | 0 |

\* Tailwind tokens are consumed as utilities (`bg-pine`), not `var()`
references, so the checker's var-used count under-reads that target —
checker limitation, not output defect.

## Findings

**Ours (all five web targets):** only [minor] findings remain — 176 magic
px literals in CSS-class targets (design spacing values in classes, not
tokenised; Tailwind maps them to the spacing scale, hence 15) and 5
Tailwind arbitrary values with no v4 equivalent (`ring-[1.5px]`×3, inset
shadow, `min-h-[max(100dvh,844px)]`). Resolved since v2: absolute 77→2
(flow layout), div soup 40/5 → 27/24 semantic, buttons 0→10 with
focus-visible/hover/active, invalid `<ul>` → 3 valid lists, magic hex
19→0 (full-palette tokens, 12 definitions), Tailwind arbitrary 391→5,
rows deduped to data arrays (React/Tailwind/Vue/Svelte), real
`boundVariables` preferred over value-matching.

**DeSigma:** unchanged — [blocking] 12 undefined token vars, 72 absolute,
zero semantics/buttons/headings. Verdict: **rework**.

**Raw inspect.code:** unchanged — 77 absolute, zero semantics/buttons,
69 magic hex, no focus states. Verdict: **ship as static export only**.

## Verdicts

| | Ours 3.0.0 | DeSigma | Raw |
|---|---|---|---|
| Codegen verdict | Ship as static export, close to production shape | Rework (blocking) | Static export only |
| Readiness | READY WITH SUBSTITUTIONS (palette token names, invented hover/active defaults, nav as buttons until routes exist) | NOT READY | UNVERIFIED as UI |
| Remaining gaps | Hard-coded copy/data (rows are arrays now, still baked in), no empty/loading/error/dark states, single-line `nowrap` labels, spacing px in non-Tailwind targets, SwiftUI/Tailwind not compiler-verified | Undefined tokens, inert, fixed canvas | No tokens, inert, fixed canvas |

Before/after (React): lines 114→197, bytes 18.4→15.3 KB, absolute 77→2,
buttons 0→10, magic hex 19→0, semantic 5→24, aria 0→27, findings
8 (5 major) → 1 minor.
