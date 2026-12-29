# Hady's FigCraft plugin pack (2026-12-18)

Six plugins, built and verified headless on FigCraft 0.21.0. No network
access in any of them; permissions are minimal and declared in each manifest.

| Plugin | Origin | What it does | Permissions |
| --- | --- | --- | --- |
| **Tidy names** 1.0.0 | Official example (storytold, MIT OR Apache-2.0) | Cleans layer names: extra spaces, duplicate "copy" suffixes, optional case, recursively | write; `node.get`, `object.rename` only |
| **Swatch grid** 1.2.0 | Official example | Palette panel + labelled swatch grids from built-in palettes or hex lists | write; `view.get`, `shape.rectangle`, `text.create`, `select.set` |
| **Design lint** 1.0.1 | Ours (`dev.hady.design-lint`) | Read-only Floor/Reflex/Finish audit of selection or current page: WCAG contrast via host `inspect.contrast` (with nearest passing colour), placeholder/vanity/generic copy, purple-to-blue gradients, <44pt touch targets on mobile frames, default/"copy" layer names, tiny text, tracked all-caps eyebrows. Panel + saveable report | read; `page.list`, `node.get`, `inspect.contrast`, saveFile |
| **Design to code** 3.2.0 shipped wasm (source 3.3.0) | Ours (`dev.hady.design2code`) | Selected frame → single file (Target select in the command panel): React TSX (Vite/Next/React Router), HTML+CSS, React + Tailwind CSS v4, Astro, Vue SFC, Svelte, server templates (Jinja/Twig/Tera/Askama/Nunjucks/Blade/Liquid/Go templ), SwiftUI, Manifest JSON (layer tree + tokens for diffing exports) — saved via host dialog with the right extension. Source 3.3.0 adds the **Alpine.js (CSP build)** target (x-data component, x-for/x-text rows, no x-html, Alpine.data registration); shipped wasm is still 3.2.0 without it — wasm rebuild build-required (upstream SDK clone + cargo, build.sh), never claimed shipped until rebuilt. Tokens emitted **with definitions** (CSS variables / Tailwind `@theme` / SwiftUI `Color` extensions) and referenced by exact value-match (works even when layers aren't variable-bound), semantic tags from layer names (nav/header/section/button/h1…), `data-layer` names preserved (trailing comments in SwiftUI), mobile-first fluid shell on web targets. Also registers a "React TSX (design2code)" Developer Mode codegen language | read; `page.list`, `node.get`, `variable.export`, `variable.list`, saveFile |

| **Token binder** 1.1.0 | Ours (`dev.hady.token-binder`) | Bulk-binds hard-coded fills, strokes, text colour, corner radii, auto-layout gap/padding, font size, line height and letter spacing to existing variables by **exact** value match (host `variable.suggest` + `variable.bind`). Dry-run report first — bindable / ambiguous (two variables share a value, never guessed) / near-only / style-only / unmatched values grouped by value — then apply as one undo step. Scope: auto (selection, else page), selection, page or file. Panel with Bind/Save-report buttons | write; `page.list`, `node.get`, `variable.list`, `variable.suggest`, `variable.bind`, saveFile |
| **Redraw** 1.0.0 | Ours (`dev.hady.redraw`) | Palette-true image→vector tracing: brand/variables/custom/auto palette, small saturated areas survive (rings keep exact hexes where built-in `image.vectorize` merges them), one named vector layer per colour, QA diff/MAE report in panel. PNG only, 1024px trace cap (fuel), photo PNGs exceed sandbox — host VTracer for those | write; `node.get`, `node.create`, `image.data`, `variable.list`, `edit.delete`, `select.set`, saveFile |

## Install in your own FigCraft GUI

For each plugin folder here (or unzip the `.zip`): **Plugins ▸ Development ▸
Import plugin from manifest…** and pick its `figcraft-plugin.json`. They then
appear in the Plugins menu. Design lint: select a frame (or nothing, for the
whole page) → *Audit selection or page* / *Audit panel…*. Design to code:
select a frame → *Export frame as code…*, pick the **Target** (React TSX /
HTML + CSS / React + Tailwind CSS v4 / Vue SFC / Svelte / SwiftUI), and choose
where the file goes. Tailwind output carries an `@theme static { … }` block in
a header comment — paste it into your CSS entry (the file with
`@import "tailwindcss";`) so `bg-pine` / `text-ink` utilities resolve.

Headless note: CLI sessions don't persist plugin imports — import and run in
the same command script (see `~/workspace/figcraft/README.md`).

## Verified (on copies; originals untouched)

- Redraw (2026-12-20): fuel spike + head-to-head in `redraw-test/REPORT.md`.
  Banner brand palette @1024 cap: 923M/1e9 fuel, rendered diff 3.92% vs
  built-in best 5.70% (VTracer host full-res 3.07%); all six ring colours
  exact and named. Logo monochrome: built-in still wins (2.40% vs 3.18%).
  B1 photo PNG fails at decode (fuel) — documented limit.

- `plugin.list` shows all four installed/loaded in one session.
- Tidy names: renamed a deliberately messed "greeting  copy 2" back to
  "greeting" (1 rename) inside the fixture v2 mobile frame.
- Swatch grid: inserted a 3-swatch labelled grid (6 layers) from hex colours.
- Design lint on fixture **v2**: 145 layers, **0 Floor / 0 Reflex / 0 Finish**
  (48 text contrast-checked, 24 unchecked where backdrop is gradient/mixed).
  On fixture **v1**: 2 Floor (34pt nav pill, "4.9/5" vanity stat) + 7 Reflex
  (6 purple-to-blue gradients, generic copy). Sample reports beside this file.
- Design to code on the v2 mobile frame: `fixture-mobile-figcraft.tsx`
  (114 lines, 18.4 KB, 50 `var(--color-…)` references, token definitions
  included, balanced JSX). Codegen language verified via
  `inspect.code {language:"plugin:dev.hady.design2code"}`.
- Design to code 2.0.0 multi-target (2026-12-18): same frame exported in all
  six targets to `samples/` — React TSX 114 lines / 18.4 KB (**byte-identical**
  to the 1.0.0 output; regression-checked), HTML+CSS 120 / 17.3 KB,
  React+Tailwind v4 116 / 14.1 KB, Vue SFC 112 / 17.2 KB, Svelte 110 / 16.9 KB,
  SwiftUI 118 / 15.7 KB. Every target: 7 token definitions, 50 token
  references, no token hex leaking as a literal (5 untokenised hexes remain:
  white + 4 tints), balanced tags/braces/parens. Architecture: frame lowered
  once to a small IR (semantic tag, layer, geometry, token-aware fill/stroke,
  text style); web targets share one markup walker, only attribute rendering
  differs (style objects / `style="…"` / Tailwind utilities). Tailwind is
  React+Tailwind rather than HTML+Tailwind: it's the pairing people actually
  ship, reuses the JSX semantics, and `@theme` tokens become real utilities
  (`bg-pine`) instead of arbitrary values. Compose/Flutter not added — their
  theme/layout idioms diverge enough that a faithful emitter is its own job;
  SwiftUI was cheap from the IR (ZStack + centre-based `.position`).

- Token binder on a copy of fixture **v2** (file scope, 211 layers, 7 colour
  variables, 0 already bound): 478 hard-coded properties scanned (34 opacity-0 placeholder fills skipped — binding would make them opaque, see fix log), **155
  bindable and applied** (139 fills + 16 strokes; ink x55, muted x34, pine
  x17, line x12 fill + x16 stroke, brass x11, paper x5, positive x5),
  **0 ambiguous, 0 near-only, 323 unmatched** (38 fill colours with no token
  — #FFFFFF x22, #E3EFE8 x7, three x3 tints — plus 63 corner
  radii, 108 font sizes, 108 line heights, 6 letter spacings: the file has
  no number variables to bind them to). Re-report after apply: 0 bindable,
  155 already bound. One `edit.undo` reverted all 155. Report:
  `token-binder-fixture-v2-report.txt`.
- Restyle proof: bound copy renders pixel-identical to before (0/329,160 px
  differ, same PNG sha). Setting `color/pine` #0B3D2E → #6D28D9 on the bound
  copy changed 65,309 px (19.84%) of the mobile frame; the same variable edit
  on an unbound control copy changed 0 px (`token-binder-restyle-before.png`
  / `-after.png`).
- Codegen after binding: host `inspect.code` react on the mobile frame went
  from 0 token references (878 lines, unbound) to **50 `var(--color-…)`**
  references with token definitions (887 lines, bound) — real bindings now
  feed host codegen, closing the mirrored-not-bound gap. Our design2code
  output was byte-identical bound vs unbound (115 lines, 50 refs either way)
  because it value-matches; it does not yet read `boundVariables`.
- Token binder synthetic check (duplicate-value colour + number variables):
  9 applied (gap, 4x padding, cornerRadius, fontSize, 2 unique fills),
  1 ambiguous left unbound (`#112233` = color/brand and color/brand-alt),
  2 unmatched. Gradient stops are counted/reported but not bound
  (`variable.suggest` does not offer them); fixture v2 has none.

### Design2code vs DeSigma output (same frame)

DeSigma: 1,018 lines / 24.1 KB, 61 token references from real bindings, but
**no token definitions in the file**, no layer names, fixed 390×844 root
without `position:relative`, div/p only. Ours: 114 lines, 50 token
references (value-matched, since FigCraft layers were unbound), definitions
included, semantic tags + `data-layer` names, fluid mobile shell. Neither
infers flow layout (both absolute-positioned, because the source has no
auto-layout) and ours doesn't yet dedupe repeated rows into data arrays —
that's the v2 gap. Raw FigCraft `inspect.code` react was 878 lines with
69 hex literals and 0 token references on this file, which is the gap this
plugin closes.

## Rebuild

```sh
~/workspace/figcraft/plugins/build.sh   # Rust 1.95 + wasm32-unknown-unknown
```
Source: `~/workspace/figcraft/plugins/src/` (ours) and
`~/workspace/figcraft/plugins/upstream/` (official clone at v0.21.0, SDK +
examples). Unit tests: `cargo +1.95 test` in `src/`.

## Token/call efficiency layer

- `bin/fcbuild.py` in the figcraft_design skill: compact builder helpers
  (frame/text/button/card/list_row/bottom_nav/status_bar, DESIGN.md token
  parsing, one-script `build()`). Proof: fixture mobile+web in **43 lines /
  ~700 tokens** of builder (73 nodes, rendered and eyeballed) vs the
  hand-rolled v2 builder's 307 lines / ~4,300 tokens (which also built the
  design-system page — not identical scope, stated honestly). One CLI `run`
  call either way; the saving is context, not calls.
- `COMMANDS.md` cheatsheet in the skill folder: 34 commands we use, 5.9 KB,
  generated from the installed build — vs ~300 KB for full `commands --json`
  (809 commands). Regenerate with `bin/gen-cheatsheet.py` after upgrades.
- Batching rules documented in the figcraft_design skill: one run script per
  build, nested children, `$ref`s, components for repeats, targeted queries
  instead of document dumps, plugin.run as one-call encapsulation
  (design-lint replaces ~70 per-text contrast calls with one).

## Missing features → plugin candidates (ranked)

Full analysis: `~/workspace/figcraft/plugins/research/gaps-plugin-candidates.md`.
Note design-lint (#1) and token binder (#2) are now built; next in line:

1. ~~Canvas design-lint~~ **built** (this pack).
2. ~~**Token binder**~~ **built** (this pack) — bulk-binds by exact value via
   `variable.suggest`/`variable.bind`; host codegen now emits token refs from
   real bindings (see Verified).
3. **Icon picker + glyph replacer** — panel over `icons.*` or a shipped icon
   library; replaces glyph icons.
4. **DESIGN.md ⇄ tokens sync** — paste brief front matter → variables/styles;
   export brief/CSS via `variable.export` + saveFile.
5. **Design-system page generator** — labelled swatches/type/spacing from
   variables (extends Swatch grid).
6. **State & stress-test variants** — duplicate into empty/error/long-content
   variants (break-ui in one click).
7. **Handoff pack exporter** — code + token CSS + audit in one saveFile bundle.
8. **Overview composer** — arrange/name frames, page bg, export settings
   (partial: plugins can't render PNGs).

Plugins **cannot** fix (upstream issues): export/render `--page` default,
build-time nested variable-binding intent, glyph fallback shaping, font
embedding, codegen callback depth (one shallow layer, no commands), no public
plugin catalogue, one saveFile per run.

## Relevant upstream PRs

Surveyed 2026-12-18 via GitHub API (140 open PRs; repo velocity is extreme —
24 PRs merged after 0.21.0 already). Full survey:
`~/workspace/figcraft/plugins/research/upstream-prs.md`. No unmerged PR code
was built or run. Headlines:

- **Design2code approach upstream-confirmed:** codegen plugins (#3612, in
  0.21.0) get one shallow layer and no commands; no open PR deepens that.
  Whole-frame export belongs in a command + saveFile plugin — exactly what we
  built. Nothing upstream is building token-aware React.
- **Wait:** plugin console (#3616, member), publisher signing (#3429),
  install counts (#3410), nested variant-binding fix (#3774, clean CI),
  Arabic text + .fig fallback warnings (#3594), Hugeicons already merged
  post-0.21.0 (#3797, 6,114 icons — icon gap largely closed next release).
- **Learn only:** external plugin-store/templates pair #2019/#2322 (stale
  since Nov, overlaps member work; building on it would need hady's explicit
  approval + rebase assessment — not recommended now), portable text
  appearance (#1050).
- **Batch/token efficiency is already official:** `command.batch` with
  `as`/`$ref`/`onError` (#1003/#1409), `list_commands {brief}` (#2761),
  compact JSON (#2532), `fields`/`outline` response shaping (#2681), bounded
  `node.get` depth (#3671) — all merged in 0.21.0. No macros/includes/
  transaction API pending; our fcbuild.py convention fills that gap. Caution:
  open #3045 vendors a static command catalog already stale (716 vs 809
  commands) — our cheatsheet is regenerated from the installed build instead.
- **Distribution:** self-hosted `figcraft-server` directories exist (publish/
  install/ratings merged); no central public catalogue yet. Signing (#3429)
  is the trust step to wait for before publishing anywhere.


## Fix-all pass (2026-12-18, hady: "Fix all issues first")

- **Design lint 1.0.1:** panel rebuilt one-note-per-line (multi-line note
  labels failed headless) + label sanitising; panel verified headless on
  v1/v2, scores unchanged (v2 0/0/0, v1 2 Floor + 7 Reflex). Silent
  10k-node truncation now flagged; unknown command/control errors.
- **Token binder 1.1.0:** opt-in create-variables mode (OFF by default;
  `applyCreate` command / `createMissing` param / panel toggle). Creates
  systematic variables in a "Created tokens" collection for unmatched
  values and binds them, one undo step (undo also removes created
  variables/collection). fixture v2: default 155 applied / 323 unmatched;
  create mode +323 bound, 42 variables created, 0 still unmatched,
  pixel-identical render. Guardrails: ambiguous/near/style-only never
  created; opacity-0 paints skipped (34 in v2 — host folds paint opacity
  into variable alpha, binding would turn placeholders solid black;
  this corrects the earlier 512/357 figures to 478/323); translucent
  paints get alpha-accurate tokens; gradient stops CAN bind via
  `fills/<i>/stops/<j>/color` (suggest never offers them) and create
  mode binds them, reusing exact existing variables.
- **Design to code 3.0.0:** flow layout inferred from auto-layout props
  and geometry (absolute 77 → 3 instances: 2 dividers + nav indicator);
  real semantics (10 `<button type="button">` with focus-visible/hover/
  active, aria-labels, `aria-current`, progressbar role, decorative
  `aria-hidden`; no invented hrefs); valid `<ul>/<li>` (3 lists);
  full-palette tokens (12 definitions, **zero raw hex outside token
  definitions** in all six targets); Tailwind arbitrary values
  **391 → 5** (spacing/type/radius mapped to v4 scale + `@theme`
  tokens; remaining 5 have no v4 equivalent); repeated rows deduped to
  data arrays in React/Tailwind/Vue/Svelte; real `boundVariables` read
  before value-matching (discriminating synthetic test + bound/unbound
  fixture outputs byte-identical). Geometry audit: all structural boxes
  exact vs design (no browser screenshot available on this VM — worth
  one when tooling allows). Lines rose (React 114→197) while bytes fell
  (18.4→15.3 KB). Checker: only minor findings remain (176 magic px in
  CSS-class targets; 5 Tailwind arbitrary) — see
  `codegen-review-test.md`.
- **Compose/Flutter: still not added, deliberately.** Equal quality
  needs Material3/ThemeData token-mapping decisions and a
  kotlinc/dart toolchain to compile-check (absent here); shipping
  unverifiable emitters would be inferior. SwiftUI likewise uncompiled
  (no swiftc) — stated, not hidden.
- Remaining known limits: name+geometry heuristics (unnamed actions fall
  back to div/absolute), single-line labels `nowrap`, palette token
  names are systematic placeholders, hover/active defaults invented,
  Tailwind v4 dynamic-spacing output not compiler-verified, dedupe
  needs ≥3 identical siblings without buttons, spacing px literals in
  non-Tailwind targets, nav items are buttons until routes exist.
  Host-imposed: suggest never offers gradient stops/zero/percent
  values; paint opacity folds into variable alpha; duplicate variable
  names allowed; one saveFile per run; no public catalogue.

## Cost audit 2026-12-20 — what cuts tokens/calls, what is missing

Current pack verdict: design-lint, token-binder, design2code, redraw,
tidy-names, swatch-grid each earn their place; none is the cost centre.
The cost centre was agent workflow around them: reading whole documents
to find layers, and rebuilding whole files for small edits. Plugins
cannot fix that (sandbox: no file read/export); scripts can.

Built: `tools/fc_patch.py` — outline/find/census (compact inspect) +
patch (replace-text whitespace-tolerant, exact recolor map, set-text,
rename, set props, delete) resolved locally, emitted as ONE
`figcraft-cli run` script. Measured on Northloop recreate (615 nodes):
depth-1 outline 302B, full outline 31KB, vs document.json 365KB;
headline change (2 layers) + accent recolor (82 layers) = 84 steps,
1 CLI call, ~1.1s, vs rerunning the 22.8KB builder / 186KB design
script. Census also surfaced leftover #6C4CF1 accent x88 in canvas.

Ranked remaining candidates (build when a project proves the pain):
1. Content filler: COPY.md/JSON name->text map into fc_patch ops
   (copy-first workflow; S, script not plugin).
2. Variant generator plugin: duplicate frame -> RTL mirror / dark
   recolor-map / responsive width with constraint reflow (M; recolor
   half already covered by fc_patch, mirror/reflow is the work).
3. Component extraction: repeated subtrees -> component + instances
   (M-L; needs structural hashing, upstream variant-binding bug #3774).
4. Auto-layout fixer: absolute-positioned children -> layout+gap/padding
   inference (M; design2code quality lever).
5. A11y fixer mode in design-lint: apply nearest passing colour,
   44pt target padding, clip device frames (S-M; check->fix pattern).
6. Export batch script: frames x scales x formats + contact sheet +
   screenshot diff in one call (S; CLI-side, plugin-refused file.*).
7. Token sync DESIGN.md <-> variables (M; paste-field plugin or
   script via variable.import/export — script first, cheaper).
8. Image placeholder -> VectorCraft/PhotoCraft bridge manifest (S;
   placeholder_image.py + manifest already exist, wire to canvas names).
Upstream watch unchanged: plugin console #3616, signing #3429,
nested variant binding #3774, Arabic/.fig #3594. No public catalogue.

## Built 2026-12-20 — all eight candidates as `tools/fc_ops.py`

Sandbox limits plugins (no file read/export), so all eight are script
subcommands reusing the fc_patch pattern: resolve locally from
document.json, emit one `figcraft-cli run` script (variant/components
take a second call when ids only exist after duplicate/instance
creation). Stdlib only, never in-place without `--in-place`, compact
output. Verified on copies of the Northloop recreate (615 nodes,
document.json 365KB, full outline 31KB, single-step CLI run ~0.5s);
original untouched. Savings below are vs per-step CLI calls / reading
the document into context, extrapolated from that 0.5s single-step
measurement where stated.

1. **Content filler** `fc_ops.py fill FILE --copy COPY.md|copy.json
   --out OUT [--frame NAME] [--dry-run]` — COPY.md `## layer-name`
   sections and `name: text` lines (kept only when the key matches a
   text layer, so prose is ignored), or JSON `{name: text}`. Duplicate
   names all filled and flagged; unmatched keys and remaining
   placeholder-ish layers reported. Verified: 3 layers from COPY.md in
   Desktop frame, 1 call, 0.9s; JSON dry-run planned 5 steps, 0 calls.
   Limit: name-keyed, so unnamed/duplicate-heavy files need `--frame`
   scoping or renaming first (tidy-names).
2. **Variant generator** `variant --frame NAME --kind rtl|dark|width`
   — duplicates the frame (dx = width+100), then patches the copy.
   RTL mirrors every descendant within its parent and flips text
   alignment; dark recolours by HSL lightness inversion with `--map`
   overrides; width reflows by constraint inference (full-bleed
   stretch, centred half-shift, edge-anchored ≤96px shift, shifts
   that would overlap a sibling reverted). Verified: RTL Pricing
   39 mirrored/41 steps/2 calls/1.9s, render eyeballed (nav, cards,
   logo all mirrored, text right-aligned); dark Mobile 203 layers
   recoloured/205 steps/2 calls, render eyeballed; width 1440→1200
   4 steps. Vs ~41–205 separate calls (~20–100s extrapolated).
   Limits: RTL does not reorder text content (breadcrumb order,
   numbers, icons with inherent direction stay); Arabic copy still
   needs authoring + reviewer. Dark is an unbound snapshot (variable
   bindings replaced by hex) and lightness inversion is a starting
   point, not a designed dark theme — `--map` the brand colours, or
   use variable modes via tokens sync. Width is constraint reflow,
   not responsive redesign: shrinking clips edge content rather than
   overlapping; best for widening/small deltas, or after autolayout.
3. **Component extraction** `components [--min 3] [--min-nodes 2]
   [--apply NAME|--apply-group N] [--shape] [--out OUT]` — structural
   hashing (type/size/fills/font/radii/child offsets; strict adds
   name+text), contained duplicates suppressed. Report on Northloop:
   312B in 0.08s (vs 31KB outline / 365KB document) — Start free
   button x8 shape-only (text varies), Choose button x6 identical +
   x3 at another size, feature card x3 shape-only. Apply converts
   first copy to component, deletes the rest, instances them in place
   with z-order restored: Choose x6, 12 steps, 2 calls, 1.9s, render
   diff vs original 0.00%. Shape-only groups refuse without `--shape`
   (instance overrides would lose varying text — no text-property
   binding yet). Note node count does not drop: instances are mirror
   nodes in document.json; the saving is edit propagation. Scaled
   copies (dashboard scene at 5 sizes) hash differently and are not
   grouped. Upstream variant-binding bug #3774 still applies to
   nested variant instances.
4. **Auto-layout fixer** `autolayout [--frame NAME] [--normalize]
   [--out OUT]` — report-only without `--out`. Infers direction,
   gap (median), padding, cross-align per frame; full-size background
   children become absolute; uneven gaps/cross offsets/overlaps are
   skipped with reasons. Strict mode (gap spread ≤1.5px): 4 frames
   on Northloop (3 email pills + CTA band), 10 steps, 1 call, render
   diff 0.00% on Desktop+Mobile. `--normalize` allows ≤25% gap
   spread and redistributes spacing: 12 frames (plan/testimonial/
   feature cards). 45 frames skipped (overlap/uneven), 31 single
   flow child — scenes and absolute compositions stay manual.
   `strokesIncluded:false` is set, else the 1px card stroke shifts
   children +1px (found by render diff, fixed).
5. **A11y fixer** `a11y [--frame NAME] [--ratio 4.5] [--target 44]
   [--all-targets] [--out OUT]` — local WCAG contrast for every text
   layer (backdrop = topmost solid layer behind the text centre,
   sibling button backgrounds included), nearest passing colour by
   HSL lightness search preserving hue/saturation; interactive-named
   frames (button/nav/link/tab/chip/input/toggle/cta) under 44pt on
   mobile-width frames expanded centred, background + label moved
   with them. Northloop: 179 texts checked, 0 failing, 0 targets,
   0.15s, 0 CLI calls (vs 179 inspect.contrast steps). Fixture with
   planted failures: #AAAAAA on white 2.32→#767676, white on
   #E5ABF3 1.83→#4E4E4E, 100x32 button and 30x30 chip →44pt, 7 steps
   1 call, recheck clean. Host `inspect.contrast` agrees on ratio and
   backdrop exactly; its nearest colour differs (shifts hue, ours
   preserves it) — both pass. Limits: gradient/image backdrops use
   the nearest solid behind, so treat those rows as approximate;
   fixing a variable-bound fill unbinds it; target detection is
   name-based.
6. **Export batch** `export --out-dir DIR [--frames a,b] [--scales
   1,2] [--formats png,svg] [--contact-sheet] [--diff-against DIR]`
   — frames × scales × formats in one agent call (15 CLI exports
   internally on Northloop: 5 frames, 8.1s), slugified filenames,
   contact sheet PNG (stdlib codec, tall frames cropped to
   --thumb-h 480) + HTML sheet with captions, screenshot diff vs a
   baseline dir (1x PNGs, sampled, % px >30 + MAE). Full run with
   sheet+diff 14.3s; self-diff 0.00% on all five frames. Limits:
   PNG decode is 8-bit non-interlaced only (what figcraft-cli
   emits); diff/contact decode of tall frames costs seconds in pure
   Python despite SWAR filter fast paths; SVG ignores scale.
7. **Token sync** `tokens --design DESIGN.md [--direction
   check|import|export]` — DESIGN.md front matter `colors:` /
   `spacing:` / `radius:` / `fontSizes:` ⇄ variables
   (`color/accent-text` ⇄ `accentText`). Check on Northloop: 6 design
   tokens vs 7 variables, only file-only `color/line` differing.
   Import of an edited DESIGN.md: 1 set + 3 creates (colour +
   numbers), 4 steps, 1 call, 0.4s, recheck in sync. Export rewrites
   the `colors:` block (7 colours) preserving the rest of the file;
   refuses to overwrite DESIGN.md without explicit `--out-md`.
   Limits: export is colours only (numbers/typography stay
   DESIGN.md-side); single mode only — dark mode values are not
   synced; nested colour groups beyond one level not parsed.
8. **Placeholder bridge** `bridge [--frame NAME] [--out
   manifest.json] [--write-placeholders DIR]` — finds scene/
   placeholder/image/logo/icon/avatar/badge/video layers, groups
   placements into assets, routes VectorCraft (svg/logo/glyph/
   avatar/scene) vs PhotoCraft (photo/badge), emits manifest with
   target path, largest placement size, aspect, placements with
   frame names, placeholder_image.py command, import hint, licence
   note; copy placeholders listed separately. Northloop: 15 assets /
   28 placements / 24 copy placeholders in 0.08s, 15.4KB manifest,
   15 labelled placeholder SVGs written. Limit: name-based detection
   (unnamed image layers are missed); it produces the manifest and
   placeholders, the VectorCraft/PhotoCraft production itself is
   still the artcraft-production workflow.

## Design to code 3.1.0 — agent-fix burden (2026-12-20)

Measured on the Northloop recreate (`kit-proof-run/sofax-recreate`, Desktop
1440 frame; checker `tools/frontend-lint.py`, React target unless noted).
Before = 3.0.0 output already in the recreate; after = 3.1.0 wasm built
locally and run headless on the same frame (all 7 targets × desktop/mobile/
Arabic/pricing frames exported; TSX syntax-checked with bun).

| Metric (Desktop React) | 3.0.0 | 3.1.0 |
|---|---|---|
| Bytes / lines | 54,028 / 533 | 30,930 / 418 |
| Checker findings | 4 (2 major) | 1 minor (magic sizes) |
| div/span vs semantic | 158 / 18 | 20 / 59 |
| position:absolute | 96 | 2 |
| Magic sizes >2px | 1,023 | 105 |
| Buttons (real `<button>`) | 7 | 17 in file, 21 in design |
| `class=` in TSX (invalid idiom) | 236 | 0 (`className`) |
| Physical vs logical props | 146 / 0 | 0 / 52 |
| Components / data arrays | 1 / 0 | 13 / 3 typed |
| Tailwind arbitrary values | 38 | 7 (1.5px/1px rings, 4px) |

Mobile React: 42,499→27,918 B, findings 4→1, absolute 52→0, magic
705→93. Arabic RTL React: 17,906→8,716 B, findings 4→1, absolute 37→2,
`dir=rtl lang=ar` + logical props mapped from RTL geometry. Structured
app frames (NovaPay mobile/web) do not regress: magic sizes roughly halve,
semantics rise, bytes grow ~20% there (token definitions + components).

What changed: scene/artwork subtrees (`Scene · dashboard.svg`, shape-only
drawings ≥10 shapes) collapse to one `<figure data-asset role=img>` at the
exact box (13 assets on desktop instead of ~110 shape divs); flat page
frames wrap into header (nav list) / hero / named sections / footer and
React+Tailwind emit them as components; headings from `h1`–`h6` layer
names; nav/card-link/FAQ/tab/switch/carousel/burger labels become buttons
with `data-action`/aria state, email pill becomes form + labelled
`input[type=email]` + submit button; dedupe allows buttons inside rows,
skips identical copy (placeholder copy stays a field), and emits typed
arrays + row components with props; repeated spacing/type/radius become
rem tokens in CSS targets; logical properties everywhere (Tailwind
`ms-/ps-/start-`), fluid `clamp()` display type, wrapping card rows,
centred max-width columns instead of symmetric mega-margins, no fixed
page min-height, `nowrap` only on short labels; header TODO counts
assets/placeholders/buttons/forms; Manifest JSON target for export diffs.
Bug fixes: React `class=`→`className`, Tailwind `@theme` comment no
longer closes early (output was unparseable), "CTA band" no longer a
`<button>`, duplicate React keys on identical placeholder rows.

Remaining limits: palette token names still systematic; hover/active
still invented defaults; nav/tab/switch wiring, routes, form handlers and
breakpoints are the agent's (now marked `data-action`/TODO instead of
silent); glyph+label pairs still band as separate rows; shared identical
declarations share the first layer's class name (`nav-products` ×5);
section splitting needs 2+ direct-child h2s or nav labels + h1, so
structured app screens keep their own containers; Vue/Svelte get typed
arrays but no component split (single-file); SwiftUI still uncompiled
(no swiftc); spacing tokens are systematic (`--space-18`), not DESIGN.md
names — the plugin cannot read DESIGN.md (sandbox), variables remain the
token source of truth.
