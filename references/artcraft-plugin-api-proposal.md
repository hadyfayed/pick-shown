# ArtCraft plug-in API — gap proposal (ready to file, NOT filed)

Status: draft for hady to approve before anything is filed upstream.
Context: both apps already ship sandboxed WASM plug-ins
(`references/artcraft-plugins.md`); we built and verified three
(`plugins-vcpc/`). These are the gaps that work exposed, smallest
first. Each item names the job it blocks and a concrete, sandbox-
preserving shape, so it can be filed as-is per repo.

## PhotoCraft (ABI v1 → v2)

1. **Colour and text params.** Today: number/int/bool/choice only,
   so an exact-recolour filter takes six 0–255 ints instead of two
   colour wells. Ask: `color` param (value as `{model,r,g,b}` or hex,
   as VectorCraft already does) and `string` param, plus
   label/group/help — aligning with VectorCraft's manifest schema
   and with open issue storytold/photocraft#11842 (custom plug-in
   UI). This alone makes most brand/asset filters usable by humans.
2. **Read a second image / another layer (capability-scoped).**
   Pixel-diff QA and OG compositing are impossible in-app: a filter
   sees one layer's bands, no other document, no files. Ask: an
   optional manifest-declared second input (`inputs: ["layer"]` or a
   host-picked file handed over as pixels, like VectorCraft's
   `inputs`), read-only, size-capped. Until then these jobs stay
   external scripts — fine for agents, invisible in the GUI.
3. **Exporter/importer kinds.** VectorCraft plug-ins can write a
   file format (host writes the bytes); PhotoCraft plug-ins cannot
   produce a file at all, so batch export/OG sets can't be a
   plug-in. Ask: exporter kind returning `{dataBase64, warnings}`
   as VectorCraft's, reusing its manifest fields.
4. **Notice/result channel.** A QA filter has no way to report
   counts; VectorCraft filters return a `notice` (≤200 chars) shown
   to the user and returned to `plugin.run` callers. Ask: same
   optional `notice` on `plugin.run` results (and a log import if
   host callbacks land). Our exact-recolour can't say how many
   pixels it changed today.
5. **Last Filter repeat for plug-ins** (upstream's own not-in-v1
   list) — small, high-frequency win.

## VectorCraft

6. **Document the JavaScript plug-in format** (`.vcplugin` +
   `"runtime":"js"`, script entry contract, what globals it gets,
   "makes no command calls" rule) in `docs/plugins.md` at the same
   depth as the WASM ABI, or mark it experimental in the command
   docs. It exists in 0.26.0's binary; authors can't rely on an
   undocumented surface.
7. **Trace/export from a filter, explicitly.** `commandAllowlist`
   refuses file commands (rightly), but whether `imageTrace.*` and
   asset-export commands are callable is only discoverable via
   `plugin.inspect`'s `refusedCommands`. Ask: publish the
   callable/refused command list (generated) in docs, so trace-QA
   style plug-ins can be designed without probing.
8. **Catalogue + signing** (all three Craft apps): no public
   plug-in catalogue exists; installs are file-based with hash
   grants (good) but discovery/trust is word of mouth. Ask: a
   signed index format (id, version, hash, permissions) a folder/
   URL can serve, verified against the existing grant model —
   mirroring the FigCraft signing direction.

## Filing notes

- Split per repo: items 1–5 → storytold/photocraft (1 overlaps
  #11842; file as a comment there or a scoped sub-issue), 6–7 →
  storytold/vectorcraft, 8 → whichever repo owns the suite story.
- Attach `plugins-vcpc/` as the worked example: three MIT plug-ins,
  headless test script, exact notice/pixel assertions.
- Do not file without hady's explicit go-ahead (kit rule: no
  publish/push on his accounts without it).
