# Pick Shown

<p align="left"><img src="brand/logo.svg" alt="Pick Shown mark" width="72" height="72"></p>

**Vision: aid users from idea to product, end-to-end, everything
between** — discovery, naming, identity, copy EN/AR, design, code,
backend, auth, payments, deploy, mobile, launch, operate (stage map:
references/e2e.md). Backend/auth/payments/deploy/mobile capability
ships as runnable stack-router adapters + scaffolds
(`scaffolds/adapters/`, gated by `tools/adapter_check.py`, functional
smoke `test_adapters.py`: CRUD, auth flows, checkout stub, webhook);
the picked stack's own framework remains primary for production —
adapters are the verified reference implementation of the contracts
(session, webhook idempotency, healthcheck, PWA) each stack must
meet, not a production backend by themselves. Only truly
unverified items are labelled UNVERIFIED (host install, live provider
accounts, store signing, Arabic reviewer). Today strongest:
inventory → strategy → voice/copy → identity → design → code, with mechanical gates (design-lint
Floor/Reflex/Finish, anti-self-repetition, frontend-lint) and an evidence
ledger so placeholders and invented claims cannot sneak into client work.

**Multimodal, multi-harness** (hady, 2026-12-20): text/copy,
screens/canvas, SVG/vector, raster image generation/editing, motion,
decks/PDF and audio where relevant — in Grok Build, Claude Code,
Cursor, Codex, OpenCode, Gemini CLI, Muse, or any agent that can read
`AGENTS.md`, load skill folders, run Python checkers, and talk MCP to
FigCraft. No harness is primary; canonical `skills/` feeds generated
mirrors per harness (`.agents/skills` cross-client, `.claude/skills`
relay, `.grok/skills`). Nothing depends on a specific agent product,
account, or machine: clone, run `./install.sh`, open in your agent.
Modality routing + licence fences: [references/modalities.md](references/modalities.md);
harness map: [references/clients.md](references/clients.md) +
`harness.json` capability matrix; kit `VERSION` + fingerprint
(`tools/session_start.py`) detects stale sessions after updates.

**Human-in-the-loop** (hady, 2026-12-20): there is no default stack
or one-size path. A mobile app, a SaaS on Rust, a SaaS on TypeScript,
a marketing site, a desktop tool and an API product are different
routes through the kit. Work starts with an **intake checkpoint** —
product type, platform, stack preferences/constraints,
language/market, budget/hosting — where the agent presents path
options with trade-offs and the human picks. Stage gates (direction,
stack, design options, scope/cost, launch) stop for a human decision;
within the chosen path the agent tests and decides tool/skill
adoption. Install profiles/extras follow the chosen path, never
all-on. Path examples: [references/e2e.md](references/e2e.md).

**Agents: read [AGENTS.md](AGENTS.md) first.** It is the contract — process,
gates, banned patterns, EN/AR rules, licence rules. This README is the
human quickstart.

## First 5 minutes (lite surface)

One command — doctor → intake → first artefact:

```sh
python3 tools/quickstart.py
# non-interactive: --yes --name my-site --idea "…" --path marketing-site
```

It reports the doctor verdict verbatim (a FLOOR still means restart
in the kit root before in-session agent intake/design; quickstart
only scaffolds local files), asks the intake questions with the
path as your pick, stamps the project, and writes
`projects/<name>/FIRST-ARTEFACT.md` with the exact next prompt.
Find any later capability by need instead of browsing everything:
`python3 tools/catalog_search.py "<need>"` (lite top-5;
`--all` expands). Browse skills/tools/proof/gallery in the
generated static site: open [`docs/site/index.html`](docs/site/index.html)
(regenerate: `python3 tools/docs_site.py`). Everything else is
progressive disclosure — lite first, full kit by stage/need:
[references/onboarding-lite.md](references/onboarding-lite.md);
measured steps/tokens/time before vs after:
[references/onboarding-measurement.md](references/onboarding-measurement.md).
(Skill/tool counts in generated pages are live at generation time
and may change as the kit grows.)

## Apps — FigCraft, VectorCraft, PhotoCraft

The kit drives three ArtCraft apps. **None of their binaries are in
this zip** (see below); `install.sh` fetches the pinned, checksum-
verified release asset for your platform at install time.

| App | Pinned | What it does in the kit | How you get it |
|---|---|---|---|
| **FigCraft** | 0.21.0 | Canvas/screens/design system, editable `.figcraft`, rendered PNG proof, plugins (design-lint, token-binder, design2code, redraw) | Default: every `./install.sh` run fetches it into `./figcraft/` |
| **VectorCraft** | 0.26.0 | Vector production: live image-trace (re-preset before expand), Pathfinder/booleans, logo/mark cleanup, SVG export — routed by the `artcraft-production` skill | **Opt-in only:** `./install.sh --artcraft=vectorcraft` → `./apps/vectorcraft/` |
| **PhotoCraft** | 0.24.6 | Raster production: layered compositing, masks/adjustment layers, PSD round-trip, batch OG/favicon — routed by the `artcraft-production` skill | **Opt-in only:** `./install.sh --artcraft=photocraft` → `./apps/photocraft/` |

Both together: `./install.sh --artcraft=vectorcraft,photocraft`
(add `--dry-run` to preview). Intake (step 0) offers them explicitly;
they are in **no default profile** — alpha software, fetched only when
the human picks them, with VTracer/redraw (vector) and PIL/code
(raster) fallbacks when absent.

**Why they are not in the zip:** platform-specific binaries (macOS
universal CLI zip + GUI `.dmg`, Linux x86_64/aarch64 AppImages —
VectorCraft's AppImage alone is ~262MB, PhotoCraft's ~134MB) would
bloat a ~2.8MB kit and ship the wrong platform to most users; the kit
does not redistribute upstream binaries. Instead each app is pinned
by version + SHA-256 in `skills-lock.json` (`apps[]`), downloaded
from the official GitHub release, and verified before extraction
into gitignored `./apps/` (FigCraft: `./figcraft/`). Licence for all
three: MIT OR Apache-2.0 — see [LICENSES.md](LICENSES.md). On macOS
the GUI `.dmg` URL + checksum is printed for manual install, never
mounted. Routing/discipline: `skills/artcraft-production/SKILL.md`.


## Detector — one command over every gate

```sh
python3 tools/detector.py <project-or-site-or-SVG> [--json[=FILE]] [--html FILE] [--strict]
python3 tools/detector.py --rules   # 180-rule catalogue, Floor/Reflex/Finish
```

Runs every applicable checker (design-lint, repetition, frontend-lint,
svg-lint, logo-audit, RTL, launch, tokens, harness config, catalog,
evals, lock, routing/stage/coverage, nav, recreate-loop), one report with fix guidance per finding, exit 1 on any
Floor (CI-ready; `--strict` also blocks Reflex/Finish). HTML report is
the shareable proof page. A pass means deterministic signals did not
fire — not proof of quality or taste. Note: logo-audit treats live
`<text>` as a Floor for logo masters; editable banner SVGs with live
type should run `--skip logo-audit` and say why.

## Evidence and honest limits

![Gulf format pack gallery proof](gallery/gulf-format.png)

Gallery proof: deterministic EN/AR output of
`tools/gulf_format.py gallery` ([gallery/gulf-format.html](gallery/gulf-format.html)) —
Hijri/IBAN/phone-bidi/VAT/ZATCA, tabular-calendar and Phase-2
limits labelled in the page. More proof in EVIDENCE.md.

Checker output is evidence; descriptions are not. Client/example
renders live in local `examples/` (gitignored, excluded from archives).
What has actually been tested — including the losses: rejected first
directions, a cold test that found the kit would not launch a product,
an independent retest that caught overstated fix claims — is recorded
in [EVIDENCE.md](EVIDENCE.md) — including a same-brief kit-vs-no-kit
proof run (fictional EN/AR studio brief, n=1: baseline already strong;
kit won launch completeness, not copy truth) — with an explicit Unverified list (macOS
host install, live fetches/lockfile hashes, harness execution, Arabic
review, host deploy recipe). No external users or launched sites are
claimed. Agents: [llms.txt](llms.txt) is the short map of what the kit
is, its install profiles, and what it does not do yet.

## Install — one line (front door)

**Publish-ready, every decision made** (name, MIT licence, v0.1.0):
`sh tools/publish.sh` performs the whole release — build, fill
`get.sh` owner + archive SHA-256, tag, push, GitHub release. The sole
external prerequisite is an authenticated GitHub account
(`gh auth login` once); owner is read from that account, never
guessed. Until that one credential step happens, `get.sh` refuses
the placeholder URL and the local archive form under Quickstart
works today.

```sh
# After publish (placeholder — do not run yet):
curl -fsSL https://raw.githubusercontent.com/hadyfayed/pick-shown/v0.1.0/get.sh | sh -s -- --profile=core
```

Inspect-first alternative (recommended — read before you run):

```sh
curl -fsSLO https://raw.githubusercontent.com/hadyfayed/pick-shown/v0.1.0/get.sh
less get.sh
sh get.sh --dry-run --profile=core   # full plan, writes nothing
sh get.sh --profile=core
# or state your intake pick instead of a profile:
sh get.sh --path=marketing-site
```

Safety design: no sudo, nothing system-wide, never deletes or
overwrites (`--dir` must be new/empty); remote archives require the
pinned SHA-256 embedded in `get.sh` (mismatch = extract nothing);
extraction rejects absolute/`..`/link entries; then `./install.sh`
runs the pinned third-party fetches (rules-only, upstream code never
executed, default profile `core`, never all-on). Verify `get.sh`
itself against the release `SHA256SUMS` before running it if you
downloaded it separately. After install, intake runs first
(AGENTS.md step 0) — the profile/path above is your stated pick, and
the checkpoint can revise it.

## Upgrade (existing kit folder)

Never unzip a new kit over a live folder, and never upgrade inside a
running agent session (skills/MCP register at session start).

**The zip is self-contained** — no sidecar download required. Inside
the extracted candidate folder: `kit-upgrade.py` at the root (standalone
upgrader), `SHA256SUMS.txt` (SHA-256 of every extracted file; verify
contents with `shasum -a 256 -c SHA256SUMS.txt`), `RELEASE.txt`, and
`tools/kit_upgrade.py`. The containing zip's own hash cannot live
inside it; compare the hash `check` prints with the download page /
sidecar sums when available.

Bootstrap — works even if your live kit predates `kit_upgrade.py`, from
the extracted candidate folder alone:

```sh
unzip ~/Downloads/pick-shown.zip -d /tmp/kit-candidate
cd /tmp/kit-candidate/pick-shown-0.1.0
shasum -a 256 -c SHA256SUMS.txt        # verify extracted contents
# --sha256 is OUT-OF-BAND only: the hash from the download page /
# publisher sidecar. Hashing the zip you already have and passing
# it back proves nothing about origin (AGENTS.md contract).
python3 kit-upgrade.py check --archive ~/Downloads/pick-shown.zip --sha256 <out-of-band-hash> --target <live-kit-folder>
python3 kit-upgrade.py apply --archive ~/Downloads/pick-shown.zip --sha256 <out-of-band-hash> --target <live-kit-folder> --dry-run
python3 kit-upgrade.py apply --archive ~/Downloads/pick-shown.zip --sha256 <out-of-band-hash> --target <live-kit-folder>
cd <live-kit-folder> && ./install.sh --profile=<your profile>
# then RESTART the agent session IN THIS FOLDER, call a read-only
# FigCraft tool in-session (agent_folders/inspect_ui), record its
# roots, and prove the live session:
#   python3 tools/agent_doctor.py --session-mcp-roots <returned-root> --session-fingerprint <stamp-fingerprint>
# Doctor floors (no intake) unless workspace == kit root, in-session
# MCP roots == kit root, and session fingerprint == current kit.
# A session opened on an old sibling extract keeps stale MCP roots
# and skills until restarted on the upgraded folder — doctor floors
# a workspace that is not the kit root, but only a restart rebinds
# the live session's MCP namespace.
```

Once upgraded, the same commands work in-folder as
`python3 tools/kit_upgrade.py …` or `./kit-upgrade.py …` (`--target`
defaults to the kit folder; `--sums <sidecar>` also accepted when a
sidecar sums file listing the archive is at hand). `apply` verifies the
SHA-256, backs up every replaced/removed file to
`.kit-backup/<utc>-<from>-to-<to>/`, replaces kit-managed files only,
and preserves `projects/`, `vendor/`, `apps/`, `figcraft/`, `.env`,
and local files. `kit_upgrade.py rollback --target <live>` restores
the backup. Existing project artefacts are never migrated silently —
new templates apply to new projects; gate findings drive the rest.

## Quickstart

Prerequisites: macOS or Linux, `python3`, `git`, and `curl` or `wget`.
No sudo, nothing installed system-wide.

Local archive, today (no publish needed):

```sh
sh get.sh --archive ./pick-shown-0.1.0.zip \
  --sha256 <hash from pick-shown-0.1.0-SHA256SUMS.txt> \
  --dir ./pick-shown --path=marketing-site --dry-run
# drop --dry-run to extract + install
```

```sh
git clone <this-repo> pick-shown
cd pick-shown
python3 tools/project_init.py my-site --path marketing-site  # intake first: stamps templates/, prints exact install command for that path
./install.sh --profile=marketing-site  # run the emitted command once (profiles: core|design|marketing|motion|marketing-site|launch|all; default core, never all-on)
./install.sh --frozen    # verify fetched skills against skills-lock.json hashes
./install.sh --artcraft=vectorcraft,photocraft  # OPTIONAL ArtCraft apps (pinned+checksum, ./apps/; in no default profile)
./install.sh --extras=iconflow,deck,seamproof,uxui,snapshot,animotion,superpowers,icm  # OPTIONAL extras (pinned, opt-in, UNVERIFIED until host QA; uxui = plugin87 subset, references/uxui-adoption.md; snapshot = FigCraft Snapshot 0.8.1 capture extension, references/figcraft-snapshot-adoption.md; animotion = AniCraft/EffectCraft skills via artcraft-production vendor, apps untested; superpowers = obra code-stage subset via quality-gates vendor, no bootstrap, references/superpowers-adoption.md; icm = RinDig/icm-architect folder-architecture rules via stack-router vendor, scripts rejected, references/icm-architect-adoption.md)
cp .env.example .env     # then put your EXA_API_KEY in .env (optional, for research)
```

`install.sh` is idempotent and never deletes anything: re-running it skips
a verified download that is already present. It checks `python3`/`git`,
downloads the official FigCraft 0.21.0 release asset for your platform
from GitHub, verifies its pinned SHA-256 before extracting into
`./figcraft/`, verifies `figcraft-cli --version` if the binary is found in
the extracted tree, and smoke-tests `tools/*.py --help` for any tools
present. On macOS it fetches the CLI zip (and reports the GUI `.dmg` URL +
checksum for manual install — it does not mount or install the GUI).

Fonts — one contract, no silent defaults. Default Latin is **Inter**
(shipped/built into FigCraft, so `--no-system-fonts` renders match on
any machine); default Arabic is the **host system Arabic face**, named
per project in DESIGN.md (specimen shown at the typography gate).
IBM Plex Sans + IBM Plex Sans Arabic (OFL) are **opt-in only** — a
project chooses them at the typography consultation, then installs:

```sh
brew install --cask font-ibm-plex-sans font-ibm-plex-sans-arabic  # macOS
# elsewhere: download from https://fonts.google.com/specimen/IBM+Plex+Sans
# and https://fonts.google.com/specimen/IBM+Plex+Sans+Arabic, install
# with your OS font manager, and record licence + coverage in DESIGN.md
```

The kit never installs fonts for you, and no skill/template may assume
Plex is present. Arabic proof route order (references/arabic.md):
`tools/arabic_render.py` defaults to Chromium (real HTML screenshot,
host Arabic shaping, no Pillow/RAQM needed) and falls back to
Pillow+RAQM with verified font coverage only when Chromium is absent;
neither available = UNVERIFIED, fail closed. `python3
tools/arabic_render.py --check` reports both routes;
`python3 tools/screenshot.py --check` reports the Chromium route and
the one-command setup when it is missing.

### Any harness (equal footing)

Canonical skills in `skills/`; mirrors generated, never hand-edited.
Codex / Gemini CLI / Cursor / OpenCode / Muse / other AGENTS.md
agents read `AGENTS.md` + `.agents/skills/` (Gemini via
`GEMINI.md` import; Cursor MCP in `.cursor/mcp.json`; OpenCode MCP
in `opencode.json` `mcp.servers.figcraft`, V2 schema, host
UNVERIFIED; Muse native skill discovery
UNVERIFIED — point it at `skills/` if needed). Details and per-harness
status: [references/clients.md](references/clients.md).

### Grok Build

1. **Install first, then open this folder as workspace root**
   (`./install.sh --profile=core`, then `cd` here and start a
   **new** `grok` session). MCP tools register at session start —
   installing inside a live session cannot add figcraft tools to
   it (host v4). Accept folder trust: repo-level MCP applies only
   once trusted. Already in a session? Restart it here.
2. Verify before prompting: `python3 tools/agent_doctor.py`
   (all harnesses), `grok inspect`, `grok mcp doctor figcraft`.
   Expected: 37 kit skills (logo-design canonical wrapper; fetched vendor optional),
   `figcraft` MCP healthy. Doctor reporting project config as
   "0 servers" is an upstream Grok attribution bug; `grok mcp
   list` `(project)` is truth. No MCP in session ≠ blocked:
   `figcraft-cli` + `tools/fcbuild.py`/`fc_patch.py` CLI route.
3. MCP is declared in `.grok/config.toml` (`[mcp_servers.figcraft]`,
   `command`/`args`/`enabled` — field names verified against xAI's
   grok-build user guide 2026-12-20; `${FIGCRAFT_CLI:-...}`
   expansion is documented Grok behaviour). `install.sh` links
   `./figcraft/bin/figcraft-cli` to the extracted platform binary,
   so the configured path exists after install; `FIGCRAFT_CLI`
   overrides. Exa optional — the `exa-search` skill helper is the
   primary path.
4. First prompt suggestion: “Read AGENTS.md, then inventory
   projects/<name>/ and tell me what is observed, inferred, and missing
   before proposing any design.”

### Claude Code

1. Open this folder in Claude Code; `CLAUDE.md` imports `AGENTS.md`
   (the contract — do not fork its content into a second copy).
2. Canonical skills live in `skills/`; `.agents/skills/`,
   `.claude/skills/` (Claude relay) and `.grok/skills/` are generated
   mirrors (`tools/generate_mirrors.py`, never hand-edited). Load the
   relevant `SKILL.md` per task (routing table in `AGENTS.md`).
3. FigCraft MCP is declared in `.mcp.json` (all harness configs
   launch `tools/figcraft-mcp.sh`, which passes absolute automation
   roots = this folder; never `"."`). Restart the session after
   install; verify with `python3 tools/agent_doctor.py`.
4. Set `EXA_API_KEY` in your environment or `.env` if you want Exa research.

### Cursor

1. Open this folder in Cursor.
2. `.cursor/mcp.json` already declares the FigCraft MCP server (stdio).
   `install.sh` links `./figcraft/bin/figcraft-cli` to the real
   binary, so no path adjustment is needed after install. Exa is deliberately not declared there: use the
   `exa-search` skill helper with `EXA_API_KEY`, or add an Exa MCP server
   yourself if you prefer it (optional either way).
3. Point Cursor's project rules at `AGENTS.md`, and load skills from
   `.agents/skills/` per task. Codex: `AGENTS.md` + `.agents/skills/`,
   FigCraft MCP with the same stdio command/args. Gemini: `GEMINI.md`
   imports `AGENTS.md`. Muse: `AGENTS.md` + `skills/`/`.agents/skills/`
   (native discovery UNVERIFIED). See `references/clients.md`.

### Optional: ComfyUI (local image exploration)

No MCP server is assumed for ComfyUI. If you run it locally, it is
expected at `http://127.0.0.1:8188` and driven through its own UI/API.
Licence warning: **Qwen-Image 2.1 is non-commercial/research — exploration
only, nothing generated with it ships commercially** unless explicitly
accepted in writing for a project. Qwen-Image-2512 / Edit-2511 are
Apache-2.0. Record which model produced which image. See
[LICENSES.md](LICENSES.md).

## Repo map

```
.
├── AGENTS.md               agent contract: routing/rules/fences (diet, Phase A)
├── CLAUDE.md / GEMINI.md   @AGENTS.md imports for those clients
├── README.md               this file
├── EVIDENCE.md             dated proof record, wins and losses, Unverified list
├── llms.txt                agent map: wedge, profiles, honest limits
├── LICENSES.md             fetched / folded / excluded licences, with reasons
├── skills-lock.json        third-party pins + computed hashes (--frozen verify)
├── profiles.json           install profiles core/design/marketing/motion/
│                           marketing-site/launch/all + opt-in extras
├── get.sh                  one-line front door (placeholder URL until publish;
│                           local --archive + --sha256 works today)
├── install.sh              FigCraft download+verify, mirrors, fetches, checks
├── references/             repo-map, tools, clients (harnesses), modalities, pin-bump-review
├── skills/                 CANONICAL kit skills (source of truth, edit here)
├── .agents/skills/         generated mirror (cross-client)
├── .claude/skills/         generated mirror (Claude Code relay)
├── .grok/                  config.toml (MCP) + generated skills/ mirror
├── .cursor/mcp.json        Cursor MCP config (FigCraft stdio)
├── opencode.json           OpenCode MCP config (mcp.servers, V2; host UNVERIFIED)
├── tools/                  gates + generate_mirrors/skill_catalog_check/
│                           skills_lock/pin_bump_scan/fetch scripts
├── tokens/                 DTCG 2025.10 token SSOT + generated CSS/Tailwind/TS/FigCraft vars
├── tests/                  Playwright visual + axe a11y + EN/AR RTL harness (pinned, see README)
├── evals/                  per-skill trigger queries + task evals scaffold (checker-validated)
├── .github/workflows/      CI validate + install matrix + visual harness
├── figcraft-plugins/       FigCraft plugins, official + kit-built
├── figcraft/               downloaded FigCraft (gitignored; created by install.sh)
├── apps/                   downloaded VectorCraft/PhotoCraft (gitignored; opt-in --artcraft)
├── templates/              intake/inventory/strategy/DESIGN/decision/placeholder/launch/recreate
├── examples/               local-only worked examples (gitignored, never archived)
└── projects/               local-only fresh project workspaces (gitignored)
```

## Workflow

0. **Intake checkpoint** — human picks the path (product type,
   platform, stack, language/market, budget/hosting) from presented
   options; profiles/extras follow that path. See above.
1. **Inventory** — what exists: site/app, logo, copy, products, audience,
   languages. Observed facts only.
2. **Strategy** — audience, offer, positioning. One page, before visuals.
3. **Voice + copy, text-first** — `copywriting-voice` skill; full copy as
   plain text, approved before layout. Client's real voice preserved;
   vocabulary is never “upgraded”.
4. **Identity** — `brand-identity` skill; concept gate, kill test, reflex
   test before screens.
5. **Art direction** — checked against the banned-pattern list and
   `tools/repetition-check.py` (overlap ≥2 of palette logic / skeleton /
   metaphor / voice vs a recent project = Floor failure).
6. **Design** — `figcraft-design` skill; `DESIGN.md` brief → FigCraft
   screens → rendered PNG proof. `tools/design-lint.py` Floor/Reflex/Finish
   gates before “done”.
7. **Code** — `css-frameworks` (decision record; framework skills
   fetched at install) for token theming, `motion-design` (Emil
   Kowalski rules fetched) for animation, `frontend-lint.py` +
   `frontend-code-review` for the result. `design-review` for critique
   of existing screens at any stage. Throughout, `svg-icon-logo` +
   `logo-design` are cross-cutting helpers for any mark/icon/SVG need.

Throughout: an **evidence ledger** tags claims observed / inferred /
substituted; placeholders are marked in the artefact itself; metrics,
clients, and status are never invented; readiness is reported as `READY`,
`READY WITH SUBSTITUTIONS`, `NOT READY`, or `UNVERIFIED`. EN/AR work
mirrors for RTL with LTR islands for code; Arabic is written as Arabic,
never generated as image text. Full rules in [AGENTS.md](AGENTS.md).


## Free assets, VC/PC ops + plugins

Free-asset registry (26 sources, licence-verified): own VC/PC first,
CC0 next, Pixabay/Unsplash/GetIllustrations fenced single-asset/
attribution/redistribution rules — `references/free-assets.md`,
`tools/free_assets.py`, reference-board mode before generation.
VectorCraft/PhotoCraft jobs run one-call via `tools/vc_ops.py` /
`tools/pc_ops.py`; both apps support WASM plugins and ours ship in
`plugins-vcpc/` (trace-QA, mark ladder, exporter, exact recolour).

![Free assets proof](gallery/free-assets.png)

## Cost, taste, entry states (2026-12-21)

Depth follows the job (`tools/depth_router.py`): small EN+AR landing
on lite measured 0.28x total context+output vs disciplined baseline,
launch READY; large site on standard peak 0.18x, total 1.09x, READY
(references/paired-ab.md). Skill listing tax is gated
(`tools/skill_budget.py`, references/skill-budget.md): core profile
~230 tok/turn always-on, all 37 skills ~893 auto (~1,120 raw),
conditional routers explicit-only. Taste benchmark, same brief
anonymised: kit 61/70, rival-style 40, baseline 33 (structured
self-judge labelled; axe 0 kit) — benchmarks/taste/RESULTS.md.
Existing projects enter scan-first (`tools/project_scan.py`, 17
entry states, references/entry-states.md), never restart/overwrite.

![Taste benchmark contact sheet](gallery/taste-benchmark.png)

## Licence summary

Kit-original material is **MIT** ([LICENSE](LICENSE), decided
2026-12-21); Pick Shown name/logo/product names are trademarks, not
licensed — forks rename ([NOTICE](NOTICE)). All
third-party skills are fetched at install (pinned in
`skills-lock.json`, rules-only, never committed; `--frozen` verifies
content hashes, pin bumps are human-reviewed — see
`references/pin-bump-review.md`) and keep their upstream licence —
mostly MIT, one Apache-2.0 fold, FigCraft itself MIT OR Apache-2.0, IBM
Plex fonts OFL. One candidate skill was **excluded** because its licence
file is BSL 1.1 despite a permissive claim elsewhere, and Qwen-Image 2.1
carries a non-commercial restriction that limits it to exploration.
Full inventory, revisions, and reasoning: [LICENSES.md](LICENSES.md).
Read it before adopting, updating, or redistributing any component.
