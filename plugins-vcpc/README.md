# E-Segments VectorCraft / PhotoCraft plug-ins

Real plug-in support exists in both pinned apps (evidence:
`../references/artcraft-plugins.md`). This pack is ours, MIT
(`LICENSE`), built on the documented sandboxed WebAssembly ABI v1 —
no imports, no file/network/clock access, one `.wasm` per plug-in
for macOS/Windows/Linux/web.

| Plug-in | App / kind | Job | In-app? |
| --- | --- | --- | --- |
| `dist/vc-mark-tools.wasm` (`dev.esegments.mark-tools`) | VectorCraft 0.26.0 object filter, API 2, commands `trace_qa` + `mark_ladder` | **Trace QA**: objects/anchors/subpaths/open/tiny-path count + exact colour census as a notice, full report kept in document data. **Mark ladder**: copies of the selection scaled to 16/32/64/128 pt (longer side) in a row below it, named `<name>-ladder-<size>`, stroke widths scaled | yes |
| `dist/vc-mark-report.wasm` (`dev.esegments.mark-report`) | VectorCraft exporter, `.markmd` | **Export**: Markdown census (object kinds, exact RGB paint colours; swatch library excluded) written by the host via File › Export › Export As or `document.export` | yes |
| `dist/pc-exact-recolour.wasm` (`dev.esegments.exact-recolour`) | PhotoCraft 0.24.6 filter, ABI v1 | **Exact recolour**: replace exact 8-bit RGB colours on the active layer (two pairs, e.g. plate+ink swap; tolerance 0 = exact; alpha and transparent pixels untouched; non-RGB modes pass through) | yes |
| `pc_jobs.py og-batch` | external, delegates to `tools/pc_ops.py fit` | **OG batch**: fit images to 1200×630 | **no** — a PC filter sees one layer's pixels, no files/other documents |
| `pc_jobs.py pixel-diff` | external, delegates to `tools/pc_ops.py diff` | **Pixel-diff QA** | **no** — same reason; needs a second image |

Honest limits: VectorCraft tracing itself stays a host command
(`imageTrace.*`, driven by `tools/vc_ops.py trace`); the plug-in QA's
the traced result. The in-document ladder is vector copies for
eyeballing at size — PNG ladders/contact sheets stay
`tools/vc_ops.py ladder`. PhotoCraft ABI v1 params are
number/int/bool/choice only, so recolour colours are 0–255 ints, not
a colour picker. Plug-ins never touch files: the exporter returns
bytes and the host writes them.

## Install (GUI)

- **VectorCraft**: Object › Plug-ins › Install Plug-in… → pick
  `vc-mark-tools.wasm`, then again for `vc-mark-report.wasm`. They
  list no permissions beyond their kind's defaults, so no approval
  dialog. Mark Tools appears under Object › Plug-ins (submenu with
  Trace QA / Mark Ladder); Mark Report appears as a format in
  File › Export › Export As. Or set Edit › Preferences › Plug-ins &
  Scratch Disks › Additional Plug-ins Folder to this `dist/` folder
  (desktop only; note that also loads the PhotoCraft `.wasm`, which
  VectorCraft will report as failed/skipped — keep app folders
  separate if that noise matters).
- **PhotoCraft**: Filter › Plug-ins › Install Plug-in… → pick
  `pc-exact-recolour.wasm`; it appears under Filter › Plug-ins with a
  generated dialog. Or Edit › Preferences › Plug-ins › Additional
  Plug-ins Folder (with *Use Additional Plug-ins Folder* on).

## Install + run (headless)

```bash
# VectorCraft: install is per process in CLI sessions; do it in the
# same run as the work. VECTORCRAFT_NO_PREFS=1 keeps it out of your
# real plug-in store.
vectorcraft-cli run --in mark.svg \
  --cmd plugin.install --params '{"path":"plugins-vcpc/dist/vc-mark-tools.wasm"}' \
  --cmd select.all \
  --cmd plugin.dev.esegments.mark-tools.trace_qa --params '{"params":{"minArea":4}}' \
  --cmd plugin.dev.esegments.mark-tools.mark_ladder \
  --params '{"params":{"sizes":[16,32,64,128],"gap":16}}' \
  --export mark-ladder.vectorcraft

vectorcraft-cli run --in mark.svg \
  --cmd plugin.install --params '{"path":"plugins-vcpc/dist/vc-mark-report.wasm"}' \
  --cmd document.export \
  --params '{"format":"plugin.dev.esegments.mark-report","path":"mark.markmd"}'

# PhotoCraft
photocraft-cli run banner.png \
  --cmd plugin.install --params '{"path":"plugins-vcpc/dist/pc-exact-recolour.wasm"}' \
  --cmd plugin.run --params '{"id":"dev.esegments.exact-recolour","params":
    {"fromR":11,"fromG":15,"fromB":19,"toR":255,"toG":255,"toB":255,"tolerance":0}}' \
  --out banner-light.png

# External jobs (labelled, not in-app plug-ins)
python3 plugins-vcpc/pc_jobs.py og-batch banner.png --out-dir og/ --size 1200x630
python3 plugins-vcpc/pc_jobs.py pixel-diff a.png b.png --expect '#0B0F13'
```

The same `plugin.*` commands are reachable over each app's MCP
server (`vectorcraft-cli mcp`, `photocraft-cli mcp`) via its
command-run tool; VectorCraft refuses permission grants over MCP
unless the session was started with `--allow-plugin-grants` — our
plug-ins need no grants, so plain install works.

## Build / test

```bash
./build.sh            # Rust + wasm32-unknown-unknown; refreshes dist/
VECTORCRAFT_CLI=... PHOTOCRAFT_CLI=... python3 test_headless.py
```

Prebuilt `dist/*.wasm` are committed so installing needs no
toolchain. SHA-256 (1.0.0): vc-mark-tools
`7f098958647682d991dc450c23f7a21d368acb455c41a21de6451eb7bee5b1f6`,
vc-mark-report
`303127600546cdc63b0c45d0b10a35cbc0c0bc7eb29c2ad593f2554de2df6393`,
pc-exact-recolour
`23d574371725f67df996634598dd237fb0754b1acdde09180d4ad60ae61d6b8a`.
Verified 2026-12-21 against the pinned AppImage CLIs
(VectorCraft 0.26.0, PhotoCraft 0.24.6): 10/10 headless checks —
install/inspect, trace-QA notice exact
(`3 objects, 12 anchors, 3 subpaths (0 open), 1 tiny, 2 colours`),
ladder copies in the exported document, exporter report with brand
colours only, exact recolour pixel-for-pixel, OG batch 1200×630,
pixel-diff identical. GUI install/dialogs are UNVERIFIED (no GUI in
the test VM); they follow the upstream docs cited in
`../references/artcraft-plugins.md`.
