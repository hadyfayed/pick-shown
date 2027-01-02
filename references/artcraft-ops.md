# ArtCraft ops (VC/PC cost wrappers)

One quiet call per job, compact stdout, no catalogue dumps.
and per-size `convert` calls landing in agent context. Tools:
`tools/vc_ops.py`, `tools/pc_ops.py` (shared helpers in vc_ops).
Cheatsheets: `references/vc-commands.md`, `references/pc-commands.md`
(generated; id + label only, grouped — never dump the raw catalogue).

## Decide first: optional = agent-decided (hady)

VectorCraft/PhotoCraft are **optional, not human-picked**: the kit
provides everything they need and the agent decides per job whether
to use them. Optional only means not in a default install profile.
Provided: pinned fetch (below), `artcraft-production` skill + fetched
gokalpgecekusu rules, `tools/vc_ops.py`/`pc_ops.py`, command
cheatsheets, `plugins-vcpc/` source + `build.sh` (build-required,
GUI UNVERIFIED), fallbacks (below), doctor/census evidence
(`tools/agent_doctor.py`, `tools/skill_census.py`).

```bash
python3 tools/artcraft_decide.py <job> [--json] [--offline] \
    [--layered] [--exact] [--input FILE] [--count N]
python3 tools/artcraft_decide.py list       # criteria table
python3 tools/artcraft_decide.py --fixtures # self-test, no app
```

Jobs: trace, vector-illustration, pathfinder, svg-cleanup →
VectorCraft; layered-raster, psd, masks, photo-retouch → PhotoCraft;
exact-recolour, flat composite, batch-raster, mark → fallback primary
(exact PIL/code, parametric marks), composite/batch upgrading to
PhotoCraft with `--layered` or PSD/PSB/`.pcraft` input. Output:
use=vectorcraft/photocraft/fallback, why, availability
(env/apps//PATH, `--version` pin-checked), fetch command when the
chosen app is missing, fallback tool, plugin status, provided-kit
inventory. Missing chosen app + online: **agent runs the pinned
fetch without asking**, then re-decides. Offline or present-but-
unpinned: labelled degraded fallback, fail-closed. Record job/use/
why/availability/fetch-or-fallback/evidence in project `ROUTING.md`
(artcraft-production row). Human decides design picks from shown
options + budget/licence acceptance only.

## Pins/fallbacks

- Pins: VectorCraft **0.27.0** (1740 commands), PhotoCraft **0.25.0**
  (command catalogue still 0.24.6: 1040 commands, regeneration
  pending — KIT-136), pinned fetch `tools/fetch-artcraft-apps.sh
  --apps=vectorcraft,photocraft` (or `./install.sh
  --artcraft=vectorcraft,photocraft`) into `apps/` (gitignored),
  SHA-256 verified per platform.
- CLI discovery: `--cli`, `$VECTORCRAFT_CLI`/`$PHOTOCRAFT_CLI`, kit
  `apps/**/<app>-cli`, PATH. Before any app call the wrapper checks
  `--version` contains the pin; mismatch = fail-closed unless
  `--allow-unpinned` (labelled UNPINNED in output/manifest). The
  wrappers never download or execute unpinned upstream code.
- No app: SVG census/outline/find/palette/recolour and stdlib
  simplify-cleanup still work; raster export degrades to labelled
  scaled-SVG copies (cairosvg used only if the host already has it);
  trace falls back to labelled `vtracer` if on PATH, else exits 2
  writing nothing; PSD census reports composite-only with
  `layers=UNVERIFIED`; PSD flatten/recolour refuses. Every degraded
  path says so in stdout and the manifest `engine` field.
- Exactness: recolour is exact-hex only (SVG text / PIL pixels, counts
  reported, `ABSENT` when a map colour matches nothing) — never hue
  replace for brand colours. PIL/code stays primary for exact pixel
  work; PhotoCraft is used for layered/PSD truth.

## Shared contract

- `--summary` one line; `--force` bypasses cache; `--manifest FILE`
  overrides manifest location.
- Batch ops write `ops-manifest.json` (op, engine, inputs+sha256,
  params, outputs, ms, cache hit/miss) and `.ops-cache.json` in the
  out-dir. Cache key = op + params + input hashes; unchanged inputs
  with existing outputs skip (`cache-hit` in stdout).
- `fixtures` subcommand on both tools passes with **no app installed**
  (vc 8/8, pc 9/9 at build time; pc needs PIL, labelled skip without).

## vc_ops.py

```bash
python3 tools/vc_ops.py census|palette FILE...        # stdlib, no app
python3 tools/vc_ops.py outline FILE [--max 120]
python3 tools/vc_ops.py find FILE QUERY
python3 tools/vc_ops.py recolour IN... --map '#0B0F13=#FFFFFF' --out-dir DIR
python3 tools/vc_ops.py simplify IN --out OUT [--level 50] [--no-app]
  # one VC run: select.all + object.path.cleanUp + object.path.simplify
python3 tools/vc_ops.py trace IN... --out-dir DIR \
    [--presets 'Flat Logo,Auto Color'] [--simplify 50]
  # preset matrix; one VC run per input×preset:
  # select.all + imageTrace.makeAndExpand + simplify + export
python3 tools/vc_ops.py export IN --out-dir DIR \
    [--sizes 16,32,128,512] [--favicon]   # VC convert per size, internal
python3 tools/vc_ops.py ladder IN --out-dir DIR [--sizes 16,32,64,128,256]
  # sized PNGs + checker contact sheet ladder.png, size-labelled
python3 tools/vc_ops.py diff A B [--size 256]
  # mask IoU (dominant colour = ground, so a dark plate can't inflate
  # it) + exact-colour share; DEGRADED+exit 2 without a raster engine
python3 tools/vc_ops.py commands [--filter trace|--id imageTrace.makeAndExpand
    |--out references/vc-commands.md]     # refuses a full dump
python3 tools/vc_ops.py fixtures
```

## pc_ops.py

```bash
python3 tools/pc_ops.py census FILE...   # PSD layers via pinned info
python3 tools/pc_ops.py recolour IN... --map '#A=#B' --out-dir DIR  # PIL exact
python3 tools/pc_ops.py composite --bg IMG --fg IMG --out OUT \
    [--size 1200x630] [--fit cover|contain] [--fg-scale 0.6] [--pos 0.5,0.5]
python3 tools/pc_ops.py fit IN... --out-dir DIR --size 1200x630 \
    [--mode crop|contain|stretch] [--bg '#0B0F13']
python3 tools/pc_ops.py export IN... --out-dir DIR \
    [--formats png,jpg,webp] [--sizes 1200,600]
python3 tools/pc_ops.py diff A B [--expect '#0B0F13']  # pixel-diff QA
python3 tools/pc_ops.py sheet IN... --out OUT [--cols 4] [--thumb 256]
python3 tools/pc_ops.py commands [--filter X|--id ID
    |--out references/pc-commands.md]
python3 tools/pc_ops.py fixtures
```

PSD/PSB/`.pcraft` inputs to raster ops are flattened through the
pinned CLI `convert` first; without it they fail closed (labelled).

## Measured (2026-12-21, this VM, pinned AppImage-extracted CLIs)

AppImages present in the test download dir; SHA-256 of both matched
the hashes pinned in `tools/fetch-artcraft-apps.sh` before use.
PIL 10.2.0 present; cairosvg and vtracer absent (fallbacks exercised
only via fixtures/`--no-app`). Assets: cobra-1.svg, mantis
f1-traced-side-512.png/.svg, banners-vcpc banner SVG/PNGs + PSD.

**VectorCraft job** — census+palette of cobra+banner SVG, cobra
export 16/32/128/512+favicon, mark ladder, mantis trace 2 presets
(+simplify), banner simplify, trace-vs-reference diff:

| route | agent calls | stdout to agent | wall |
|---|---|---|---|
| naive (catalogue dump, `cat` 2 SVGs, `info`×2, `convert`×5, trace run×2 + separate simplify run×2, banner simplify run) | 15 | 1,422,516 B | 3.54 s |
| `vc_ops.py` (census, palette, export, ladder, trace, simplify, diff) | 7 | 1,530 B | 2.20 s |
| cached rerun (export+trace+simplify, unchanged) | 3 | 199 B | 0.18 s |

Honest split: 1,400,637 B of the naive total is the one catalogue
dump; without it naive is 21,879 B / 14 calls vs ops 1,530 B / 7 —
still ~14× fewer bytes and half the calls, and the catalogue is
exactly what an agent dumps when it doesn't know command IDs (the
cheatsheet + `--filter`/`--id` replaces it: cheatsheet file 79,004 B
on disk, read by section, not into context whole).

**PhotoCraft job** — census PSD+3 banner PNGs, export 3 banners
×{png,jpg}×{1200,600}, fit 3 to 1200×630, OG composite, contact
sheet, pixel diff:

| route | agent calls | stdout to agent | wall |
|---|---|---|---|
| naive (catalogue `--json`, `info --compact` PSD, `convert`×12) | 14 | 481,092 B | 0.68 s |
| `pc_ops.py` (census, export, fit, composite, sheet, diff) | 6 | 1,597 B | 2.72 s |
| cached rerun (export+fit, unchanged) | 2 | 192 B | 0.10 s |

Caveats, plainly: naive PC `convert` has no resize flag, so its 12
converts did **not** produce the 1200/600 widths (naive resizing
needs a `run image.imageSize` per file — more calls) and it did no
fit/composite/sheet/diff at all; its wall time is therefore not
like-for-like and ops is slower here because PIL does real resize/
composite work. The byte/call saving is the point: 479,646 B is the
catalogue dump; without it naive is 1,446 B / 13 calls for strictly
less output. Cheatsheet file: 49,758 B on disk.

**Quality spot-checks on the same run:** mantis trace Flat Logo +
simplify 50 → IoU 0.9810 vs the shipped traced SVG (Auto Color
0.9833), exact-colour share 0.994, top colours exactly
`#0B0F13/#F1F4F7/#5E9660`; cobra diff vs itself IoU 1.0000; banner
simplify anchors ~384→~220 (VC-reported 312→220 on its object model)
with bytes 14,069→13,981 (VC re-export overhead eats most of the
saving on already-clean SVG — simplify pays on raw trace output,
609→121 anchors in the mantis probe, not on hand-built banners);
PSD census: 1536×640, 1 Pixel layer, via pinned `info` in ~21 ms;
exact recolour counts verified (cobra plate `#0B0F13` ×2 in SVG,
×184,265 px in the 512 PNG).

## Routing

Vector/raster jobs: `artcraft_decide.py <job>` first (agent decides
VC/PC/fallback, record in ROUTING), then these wrappers; drop to raw CLI
commands (cheatsheet → `--id` for params) only for operations the
wrappers don't cover, and fold repeated raw sequences back into a
wrapper op. Selection/presentation rules unchanged: trace/ladder/
sheet outputs are options evidence for the user to pick from, never
a pre-selected winner.
