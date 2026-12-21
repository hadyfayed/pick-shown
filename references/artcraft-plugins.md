# ArtCraft plug-ins — verdict: VectorCraft + PhotoCraft both support them

Checked 2026-12-21 against the pinned builds (VectorCraft **0.26.0**,
1719 commands; PhotoCraft **0.24.6**, 1040 commands — AppImage-extracted
CLIs, hashes as pinned in `tools/fetch-artcraft-apps.sh`), upstream
`docs/plugins.md` for both repos, and the command catalogues
(`references/vc-commands.md`, `references/pc-commands.md`).
**Both have real, documented, sandboxed WebAssembly plug-in APIs.**
We built on them: `plugins-vcpc/` (MIT, prebuilt `.wasm` + source +
headless tests, 10/10 on the pinned CLIs). Gap proposal (not filed):
`references/artcraft-plugin-api-proposal.md`.

## VectorCraft 0.26.0 — yes, the richest of the three apps

- **20 `plugin.*` commands**: install/inspect/list/info/run/remove/
  reload/retry, generate/editGenerated (generators), panelEvent +
  `window.pluginPanel` (panels), safeMode/setEnabled, clearCache,
  applyLastFilter/lastFilter, cancelRuns/hideRuns.
- **Kinds**: object filter, live effect, exporter, importer,
  generator, panel. ABI v1 core WASM (`memory`, `vc_abi_version`=1,
  `vc_manifest`, `vc_alloc`, `vc_run` JSON in/out), API levels 1–5 in
  the pinned binary (2 = host imports: progress/log/settings/cache/
  command calls; 3 = document context + richer writes; 4 = richer
  importer output). Also **JavaScript plug-ins** (`.vcplugin` manifest
  with `"runtime":"js"` + a `.js` file, or one JSON object via
  `dataBase64`+`source`) — present in the 0.26.0 binary's command
  docs; we did not build on it (WASM is the documented, portable
  contract and matches PhotoCraft/FigCraft).
- **Manifest** is embedded in the module (`vc_manifest`), not a
  sidecar: id/name/version/kind/author/description, typed params
  (number/int/bool/choice/string/numberList/color, labels/groups/
  help/visibleWhen, ≤256), own menu `commands`, `permissions`,
  `commandAllowlist`, `inputs`/`writes`/`context`, `events`,
  translations. Install is hash-pinned: permissions/heavy budget need
  a person's approval (recorded in `grants.json`); headless grants
  only with `vectorcraft-cli --allow-plugin-grants`; `--safe-mode`
  loads none. Sandbox: wasmi, no WASI/files/network/clock, 32 MiB
  module, 512 MiB memory, fuel + wall-clock budgets.
- **Scripting/actions/presets also exist**: 13 `script.*` commands
  (JS `.js`/`.mjs`/`.jsx` via `script.run`, Illustrator-style DOM,
  file grants), `action.batch` + `actionSet.read`, brush/export/
  document presets, 112 built-in `addon.*` commands. MCP:
  `vectorcraft-cli mcp` exposes the command registry, so `plugin.*`
  is agent-reachable (grants refused without the flag above).
- Upstream: plug-ins landed as #121 (object filters + live effects,
  porting PhotoCraft's host); 0.26.0 release notes include plug-in
  manifest translations (#9108) and live-preview fixes (#10252).
  `gh` is unauthenticated in this VM (`gh auth login` required), so
  open-PR enumeration was via web search only — no open plug-in PR
  surfaced; treat that as UNVERIFIED, not "none exist".

## PhotoCraft 0.24.6 — yes, filter-only ABI v1

- **5 `plugin.*` commands**: install/list/run/remove/reload
  (Filter › Plug-ins; preference folder loads `*.wasm` at startup).
- **One kind**: pixel filter. ABI v1 (`memory`, `pc_abi_version`=1,
  `pc_manifest`, `pc_alloc`, `pc_filter`): interleaved normalised
  `f32` bands of the active layer/channel/smart object, fresh
  instance per band, selection blending by the host, one undo step.
  No host imports at all. Params: number/int/bool/choice only — no
  colour, text, labels/groups (that gap is upstream issue
  storytold/photocraft#11842, custom plug-in UI for ABI v2, open).
  Not in v1 (upstream's own list): panels/UI, reading other
  layers/documents, host callbacks, plug-in file formats, Last
  Filter repeat. Native Photoshop plug-ins (.8BF/CEP/UXP) are
  explicitly not hosted.
- **Actions/presets/scripts**: 31 `actions.*` (record/play/load/save,
  `.atn`-style sets, droplets + `photocraft-cli batch`), brush/
  curves/document/export/gradient/pattern/shape/style/tool presets
  (incl. `.abr`/`.grd`/`.csh`/`.asl` import), `file.scripts.*`
  built-ins (no general user scripting surface in the catalogue).
  MCP: `photocraft-cli mcp` (`command_run` etc.), automation roots
  confine file access; plug-in install by path is refused under
  automation roots (ambient-path rule, `control-protocol.md`).

## vs FigCraft WASM plug-ins (`figcraft-plugins/`)

Same family idea, different shapes. FigCraft: sidecar
`figcraft-plugin.json` + `.wasm`, manifest-declared command allowlist
+ `saveFile`, panel UI, codegen languages; plug-ins call host
commands. VectorCraft: manifest inside the module, richer kinds
(effect/exporter/importer/generator/panel) and params, command calls
only via allowlist+permission, exporter returns bytes (host writes),
no `saveFile` equivalent for filters. PhotoCraft: manifest inside,
pixels-only, no callbacks — the narrowest, and the only one whose
params can't express a colour. All three: sandboxed, no network,
hash/permission-gated install, no public catalogue.

## What we built, and what stays external

In-app (`plugins-vcpc/dist/`): VC trace-QA + mark-ladder filter,
VC mark-report exporter (`.markmd`), PC exact-recolour filter —
see `plugins-vcpc/README.md` for install (GUI + headless), limits,
hashes, and the 10/10 test record. External by API necessity,
labelled as such in the pack: PC OG-batch + pixel-diff
(`plugins-vcpc/pc_jobs.py` → `tools/pc_ops.py`), VC tracing itself
and PNG ladders (`tools/vc_ops.py`). Routing rule unchanged:
wrappers first for file jobs; plug-ins for in-document work a human
runs from the menus.
