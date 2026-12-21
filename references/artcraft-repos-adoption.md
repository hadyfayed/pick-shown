# Five ArtCraft-adjacent repos — adoption register (2026-12-21)

Surveyed per closure rule (research ends in adoption/action,
KIT-041). No upstream code executed; rules-only fetch model
unchanged.

| Repo | Licence / shape | Verdict |
|---|---|---|
| FauziFerdiansyah/skill-figcraft | MIT, 8 markdown skills, pin `52d91ab`, 4★, targets FigCraft 0.13.1-era | **Fold selectively** — prototyping+motion gap |
| divikwu/figcraft | **No LICENSE file** (package.json MIT claim), Figma plugin+MCP bridge, name collision with ArtCraft FigCraft + kit `figcraft-design`, 13★, stale | **Steal ideas own-words; reject tool/fetch** |
| gokalpgecekusu/artcraft-skills | MIT, already adopted | **Pin bump** `5992f15` → `5ffc791` |
| mroxso/artcraft-skills | MIT, 17 apps strict subset of gokalp's 21, older versions | **Reject second vendor; steal discipline; cross-check only** |
| kpm34/vectorcraft-ai | **No LICENSE file**, Gemini web SVG editor, name collision with storytold VectorCraft, 2★ dormant | **Reject; steal decal checklist idea only** |

## FauziFerdiansyah/skill-figcraft — fold

Win: native FigCraft prototyping + motion, a real kit gap.
Folded own-words into
`skills/figcraft-design/references/prototype-and-motion.md`
(interaction inventory, overflow write-only trap, `changeTo`
non-variant no-op, overlay close/reachability, simulated-form
boundary, headless preview ≠ evidence, Smart Animate pairing,
duration caps, prototype pass/fail gate — no 100-point score).
Rejected: coordinator/builder skills (duplicate routing, no
user-pick/EN-AR), examples + MCP config, unpinned binary install
instructions, Iconify/font-download routes (native icons first;
font contract Inter + host Arabic, Plex opt-in), runtime
`list_commands` discovery as default (token tax).

## divikwu/figcraft — steal structural lint, reject the rest

Not ArtCraft FigCraft and not a fork: a Figma plugin + WebSocket
MCP bridge whose server/skill names collide with the kit's.
Licence cannot be cleanly preserved (no LICENSE file; adapted
Figma-official skills + bundled Figma typings, provenance
unclear), committed configs auto-approve arbitrary JS execution
and deletes, Figma dependency breaks headless/portable model.
Stolen own-words, implemented own-code in
`tools/design_qa_check.py` (detector): `design-qa.spacer-frame`
and `design-qa.elevation-sprawl` Reflex rules + fixtures.
Further structural rules (interactive-kind contracts,
unbounded-hug, overflow-parent, foreign-style, non-text
contrast) recorded here as candidates for the design-lint
plugin, not yet gated — node-tree truth needs the canvas, not a
source scan. Harness mechanics (verification debt, recovery
patterns, deterministic-only inference with confidence labels)
validate the kit gate approach; ambiguous/aesthetic inference
never auto-applies (user-pick). Reconsider direct-use only if a
Figma client route is explicitly wanted: opt-in, pinned,
renamed, auto-approve stripped, JS execution gated per call.

## gokalpgecekusu/artcraft-skills — pin bump

One commit since pin: designcraft retargeted DesignCraft
0.22.0 → 0.23.0 (612 engine ids; plain `designcraft-cli mcp`
refuses without both automation roots; `--headless`/
`--when-closed` flags). Other five fetched skills byte-unchanged,
still matching kit app pins (VC 0.26.0 / PC 0.24.6). Pin updated
in `skills-lock.json`, fetch script, LICENSES.md. Expect frequent
small bumps; pin-bump review applies.

## mroxso/artcraft-skills — reject vendor, steal discipline

Its 11 "extra" apps already exist fresher in the gokalp pin.
AniCraft/EffectCraft hole closed via gokalp instead:
`--extras=animotion` fetches `anicraft` + `effectcraft` from the
same pin (apps untested, motion direction stays motion-design).
Folded own-words into artcraft-production: never load a fetched
reference whole (search headings first), live/headless/bridge
session distinction, `127.0.0.1` not `localhost`,
confirm-before-overwrite, verify-by-render. Cross-check at
gokalp pin bumps (HEAD `60e0d4d` at survey), like dnviti.
Its SolidCraft script is never fetched/run.

## kpm34/vectorcraft-ai — reject

Name collision, no licence file, dormant, Gemini-regenerated SVG
violates exact-geometry/palette rules, tracer is a downgrade vs
VectorCraft live trace/VTracer/redraw, client-exposed API key
pattern. Only idea kept: 3D-decal export checklist paragraph in
artcraft-production, if a Blender route ever enters scope.
