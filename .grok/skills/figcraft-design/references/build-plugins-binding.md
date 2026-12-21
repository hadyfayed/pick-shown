# FigCraft build — plugin pack + variable binding

Loaded on demand from `figcraft-design` SKILL.md when running
plugins or binding tokens as FigCraft variables.

## Plugin pack (single calls)

- Use our plugin pack for multi-step operations as single calls: `plugin.run` design-lint (whole-page Floor/Reflex/Finish audit in one call instead of per-text contrast queries), token-binder 1.1.0 (dry-run report, then bulk-bind layers to variables by exact value as one undo step; ambiguous matches reported, never guessed; opt-in create-variables mode for unmatched values, off by default — run it after building with mirrored variables so restyling and host codegen use real bindings), and design2code 3.0.0 (frame to flow-layout, semantic, full-palette-tokenised code reading real boundVariables; targets React TSX, HTML+CSS, React+Tailwind v4, Vue SFC, Svelte, SwiftUI — pick via its Target parameter), redraw 1.0.0 (palette-true image→vector tracing for flat/brand art where built-in `image.vectorize` merges small saturated colours; PNG only, 1024px cap, photo PNGs exceed plugin fuel — host VTracer for those; monochrome logos still trace best with built-in at c32/d1.0), plus official Tidy names and Swatch grid. Plugins live in `figcraft-plugins/` in this repo; headless sessions do not persist imports, so import and run in the same script.


## Variable binding (verified shape, 0.21.0)

- Mirror the brief tokens as FigCraft variables and bind them where the build structure allows. Create the collection and variables first, build each token bearing node as its own named step, then bind with `variable.bind`. This exact shape was verified on 0.21.0.

```json
[
  {"command": "variable.createCollection", "as": "tokens", "params": {"name": "Tokens"}},
  {"command": "variable.create", "params": {"collection": "Tokens", "name": "color/primary", "type": "color", "value": "#0B3D2E"}},
  {"command": "node.create", "as": "card", "params": {"type": "frame", "name": "Card", "props": {"x": 0, "y": 0, "width": 200, "height": 120, "fills": ["#0B3D2E"]}}},
  {"command": "variable.bind", "params": {"ids": [{"$ref": "card"}], "field": "fills/0/color", "variable": "color/primary"}}
]
```

- Know the binding limit. Nested children created inside one `node.create` get no individual `$ref`, so they cannot be bound in the same script. For deep trees, either create the important token bearing nodes as separate named steps so they can be bound, or follow the builder tokens convention: the builder script holds the token constants as the source of truth, variables in the file mirror them for reference, and the critique or handoff says plainly that layers are not bound yet. Never claim variables restyle the screens unless bindings were actually created and verified.

## Batching for token/call efficiency

One `run` script per build, never one call per node: nested `children` under a single `node.create` per frame, named steps with `$ref` for later binding, components/instances for repeats, variables/styles instead of repeating raw values. Write builders with `tools/fcbuild.py` helpers (same file as this skill's `bin/fcbuild.py`) (frame/text/button/card/list_row/bottom_nav/status_bar, tokens parsed from DESIGN.md) so a screen is tens of lines of Python, not hundreds of lines of JSON. Measured: a test mobile+web build in 43 lines / ~700 tokens of builder vs 307 lines / ~4,300 tokens for the hand-rolled v2 builder, and 1 CLI call either way. Avoid full document dumps: use `info`, `diff`, `node.find`, and `node.get` with `depth`/`fields`/`outline` targeted at what you need. For edits to an existing file use `tools/fc_patch.py` (outline/find/census/patch: replace-text, recolor, set, delete as one CLI call) instead of rebuilding — measured on the 615-node recreate: depth-1 outline 302B vs 365KB document.json; headline+82-layer recolor in 1 call vs 22.8KB builder rerun. Batch export/render per page, not per frame, when an overview suffices. In MCP sessions use the consolidated `batch` tool (all-or-nothing, one undo, `as`/`$ref` step references, `onError:"continue"` for bulk ops) and `list_commands {brief}` plus per-command docs instead of the full catalog; pass `fields`/`outline` on writes so replies stay small.
