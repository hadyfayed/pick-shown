# LICENSES.md

Licence inventory for everything fetched, folded, downloaded, or
deliberately excluded by this kit. **Kit rule (hady, 2026-12-20): all
third-party skills are fetched at install — pinned commit,
licence/attribution preserved, rules-only copy, fetched trees
gitignored — never committed to this repo.** Kit-original wrappers and
composites are labelled own. Rules that produced this file:

- Inspect the actual licence file before adopting a skill, plugin, font,
  model, or asset. A README claim does not override a `LICENSE` file.
- Record name, licence, source, and pinned revision for anything taken in.
- No third-party installers, telemetry, or opaque scripts. Downloads come
  from the project's official release page with checksum verification.
- When updating a fetched component, re-check its licence at the new
  revision and update this file in the same change.

Kit-original material (the studio's own skills text, tools, plugins, docs)
is MIT-licensed (LICENSE, human pick 2026-12-21); trademarks reserved in NOTICE.
Everything below is third-party. Machine-readable pins/hashes:
`skills-lock.json` (computedHash recorded for all 26
entries (Impeccable added 2026-12-23, KIT-085) after reviewed fetch at each pin; `--frozen` installs verify
non-opt-in entries against it, opt-in hashes recorded for the same
check). Pin-bump process:
`references/pin-bump-review.md`.

## Vendored runtime (committed, pinned — the one exception)

### Alpine.js CSP build 3.17.6 — MIT (Kit UI + Pages site)

`tools/assets/alpine-csp-3.17.6.min.js` is the `@alpinejs/csp`
3.17.6 `dist/cdn.min.js`, committed because Kit UI must work
offline on loopback with no CDN and no install-time fetch in
the pick path (hady direction 2026-12-28). CSP build only: the
standard build needs `unsafe-eval`, which would weaken the
picker CSP. Source: npm registry tarball, integrity verified
against the registry sha512; file sha256 + provenance in
`tools/assets/README.md`; licence text in
`tools/assets/LICENSE-alpine.md` (MIT, Caleb Porzio and
contributors). Pin bumps are human-diff-reviewed like every
other pin; the fixture suite pins the sha256 so a silent swap
floors. The Pages site reuses the same vendored file:
`tools/build_site.py` copies it + the licence into `docs/assets/`
at build time (interactive pages only, hash-drift floors), so
there is still exactly one committed source. This exception is
for a runtime library the kit itself
executes, not for third-party skills (fetched, never committed).

## Fetched at install time — third-party skill rules (not in git)

`tools/fetch-third-party-skills.sh` (run by `install.sh`) clones each
upstream at its pinned commit into `vendor/` (gitignored), verifies
HEAD, and copies rules-only (`*.md`/`*.yaml`, no scripts/evals) plus
the upstream licence into the composite kit skill's `vendor/` subtree
in every generated mirror (`.agents/`, `.claude/`, `.grok/` skills), with a
`LOCAL-OVERRIDES.md` stating kit rules win. Composite wrappers
(`design-review`, `copywriting-voice`, `brand-identity`,
`motion-design`, `css-frameworks`) are
kit-original; only their `vendor/` subtrees are third-party.

### coreyhaines31/marketingskills — MIT

- Skills fetched: `copywriting`, `copy-editing`, `product-marketing`
  into `copywriting-voice/vendor/marketingskills/`.
- Source: <https://github.com/coreyhaines31/marketingskills>, pinned
  commit `90606af73c0848bc7d86e011a2e305c83961e0b3`.
- Licence: MIT; upstream licence travels with the fetched material.

### samber/cc-skills — MIT

- Skill fetched: `copywriting-tone-of-voice-creator` into
  `copywriting-voice/vendor/samber/`.
- Source: <https://github.com/samber/cc-skills>, pinned commit
  `e5d716ee487337a59875121469094e8fa0e84fbe`.
- Licence: MIT; upstream licence travels with the fetched material.

### fatihaydost/brand-identity-skill — MIT, rules only

- Fetched: `brand-identity` skill rules into
  `brand-identity/vendor/fatihaydost/`, with `THIRD_PARTY_NOTICES.md`.
  **Its scripts are never fetched or run** (rules-only copy); they shell
  out and fetch over the network — do not run them without the user
  asking and a fresh code review.
- Source: <https://github.com/fatihaydost/brand-identity-skill>, pinned
  commit `4639362602153ddeed49b593dd7f286bfa9627c2`.
- Licence: MIT.

### jakubkrehel/better-* — MIT

- The eight `better-*` discipline skills (interface, accessibility,
  layout, writing, typography, colors, ui, motion) fetched rules-only
  into `design-review/vendor/jakubkrehel/`.
- Source: <https://github.com/jakubkrehel/skills>, pinned commit
  `f8457b0f6c786ae1342d20ecd85ef8e332d652a2`.
- Licence: MIT; upstream licence travels with the fetched material.

### Owl-Listener/designer-skills — MIT (design-review wrapper)

- 24 gap skills fetched rules-only into
  `design-review/vendor/designer-skills/` (research, IA/blueprint,
  heuristic, state/forms/search, handoff, critique, data-viz,
  localization, accessibility-audit). Whole 111-skill bundle,
  commands, and sibling collections not fetched.
- Source: <https://github.com/Owl-Listener/designer-skills>, pinned
  commit `42241ae6e1f74a536a731923b4ea3ec24a3a6a43`.
- Licence: MIT © 2026 MC Dean (LICENSE checked); upstream licence
  travels with fetched material. No upstream scripts run.

### pbakaus/impeccable — Apache-2.0 (design-review wrapper)

- 44 verb playbooks (`skill/reference/*.md`: critique, audit,
  polish, craft-floor, modes, live/hooks docs, ios/android)
  fetched rules-only, sparse, into
  `design-review/vendor/impeccable/reference/`, with upstream
  `LICENSE` + `NOTICE.md` (third-party attributions; ios/android
  playbooks distilled from MIT platform-design-skills). Profiles
  design/marketing-site/all, not core. Census dedupe: an existing
  standalone impeccable skill = use-existing, vendor fetch skipped.
- Source: <https://github.com/pbakaus/impeccable>, pinned commit
  `bf2be0d5187b1779a2596b2237682f244050baff` (v4.13.20).
- Licence: Apache-2.0 (`LICENSE` checked). **Scripts, launcher
  binary, hooks, live-browser injection, and `npx impeccable`
  are never fetched or run** — rules-only; kit detector and
  proof routes substitute. Impeccable name/marks remain
  upstream's. Register: references/impeccable-adoption.md.

### emilkowalski/skills — MIT (motion-design wrapper)

- 15 skills fetched rules-only into `motion-design/vendor/emilkowalski/`:
  emil-design-eng, animate, choreograph, gestures,
  animation-performance, animation-vocabulary, review-animations,
  improve-animations, find-animation-opportunities, remove-animations,
  interrupt-ui, mobile-native, break-ui, fix-layout-shift,
  apple-design. Excluded: ask-emil, write-swift, and optional
  Expo/prototype/learn-taste/ui-research/pick-ui-library/ask-sonner.
- Source: <https://github.com/emilkowalski/skills> (official, verified),
  pinned commit `82d613b20ae1ef6e8c1951232d8f8edabf784f95`.
- Licence: MIT © 2026 Emil Kowalski (actual LICENSE file checked).
  No scripts/hooks/telemetry exist upstream; instruction-level risks
  (greeting scripts, unpinned install instructions) are overridden in
  the kit wrapper.

### LottieFiles/motion-design-skill — MIT (motion-design wrapper)

- Philosophy-first motion skill fetched rules-only into
  `motion-design/vendor/lottiefiles/motion-design/` (director/,
  patterns/, reference/; SKILL.md installs as RULES.md — upstream
  name collides with the wrapper).
- Source: <https://github.com/LottieFiles/motion-design-skill>
  (official LottieFiles), pinned commit
  `d77a9fc8cb371cab1ba5420df5bfd232cd14c9bb`.
- Licence: MIT © 2025 LottieFiles (LICENSE checked). No scripts.
  Creator MCP upsell/referral links overridden in wrapper:
  hosted service, explicit user opt-in only.

### gokalpgecekusu/artcraft-skills — MIT (artcraft-production wrapper)

- Community skills (no official ArtCraft SKILL.md pack exists; apps'
  MCP/docs are source of truth) fetched rules-only into
  `artcraft-production/vendor/gokalpgecekusu/`: vectorcraft,
  photocraft, materialcraft, texturecraft, designcraft, deckcraft.
  Written against VectorCraft 0.26.0 / PhotoCraft 0.24.6 (kit pins
  are now VectorCraft 0.27.0 / PhotoCraft 0.25.0; upstream skill
  refresh pending review);
  designcraft retargeted to DesignCraft 0.23.0 at this pin (plain
  `designcraft-cli mcp` refuses without both automation roots).
  Opt-in `--extras=animotion` fetches anicraft + effectcraft from
  the same pin into `artcraft-production/vendor/gokalp-animotion/`.
- Source: <https://github.com/gokalpgecekusu/artcraft-skills>,
  pinned commit `5ffc79166e39a74e598c71b318a8055d34b4d5d6`.
- Licence: MIT © 2026 gokalpgecekusu (LICENSE checked). Upstream
  install.sh/install.ps1 never copied or run; wrapper overrides win
  (selection, exactness, licence fences, Arabic shaping).

### Framework skills — css-frameworks wrapper (Exa-verified 2026-12-20)

Tier 1, fetched by default (chosen stack Tailwind v4 + shadcn/ui):

- **shadcn-ui/ui — MIT, official.** `shadcn` + `migrate-radix-to-base`
  into `css-frameworks/vendor/shadcn/`, sparse fetch of `skills/`,
  pinned `b37b8de86abf8da35698ac8a0249119459330ed6`. Upstream SKILL.md
  contains a dynamic `npx shadcn@latest` directive — never executed
  on load (wrapper override); CLI use needs user go-ahead + pinned
  version.
- **Lombiq/Tailwind-Agent-Skills — BSD-3-Clause.** `tailwind-4-docs`
  into `css-frameworks/vendor/tailwind/`, pinned
  `634ec184c36e495fae1d8cf7975df7e6969e3a89`. No official Tailwind
  skill exists. Its docs-sync script is never fetched/run; Tailwind
  docs are source-available (not open source) and that licence is
  never auto-accepted at install — user opt-in only, snapshot never
  committed/redistributed.

Tier 2, opt-in only (`KIT_FRAMEWORK_SKILLS=unocss,daisyui,bootstrap`):

- **antfu/skills — MIT** (Anthony Fu, author-maintained UnoCSS skill):
  `unocss` into `css-frameworks/vendor/unocss/`, sparse, pinned
  `33347c73b1227a4e15ee653fc4d617ac2e820b86`.
- **saadeghi/daisyui — MIT, official:** `daisyui` into
  `css-frameworks/vendor/daisyui/`, sparse, pinned
  `6b542047b900ec4c5a864c8397afc7486883b8be`. Upstream "must use for
  all HTML/Tailwind work" trigger is overridden in the wrapper.
- **twbs/bootstrap — MIT code / CC BY 3.0 docs, official:** 11
  skills (`bootstrap-v6-install`, `bootstrap-npm`, `bootstrap-webpack`,
  `bootstrap-parcel`, `bootstrap-vite`, `bootstrap-component`,
  `bootstrap-component-js`, `bootstrap-color-system`,
  `bootstrap-utility-api`, `bootstrap-v5-v6-migration`,
  `bootstrap-v4-v6-migration` — upstream names verified at pin
  2026-12-21; only the install skill carries the `v6` infix) into
  `css-frameworks/vendor/bootstrap/`,
  sparse, pinned `bcdd6f214aa8081ab89d57d6c721519ff6bc81c0`.
  **Bootstrap 6 alpha only** — not for v5 projects. Preserve both
  licence notices.

No official skill: Open Props (community options low-trust, not
fetched) and Pico CSS (upstream archived, v2.1.1 final; "Pico
Reforged" is a separate fork, not fetched/labelled as Pico).


### Opt-in trial extras (decided by test 2026-12-20; `--extras=`, no default profile, UNVERIFIED until host QA)

- **snowyukitty/ai-iconflow** @ `345d3a3` — tiered licence (actual
  `LICENSES.md`): tool Apache-2.0, skill/playbook **CC-BY-SA-4.0**
  (fetched unfolder into `brand-assets/vendor/snowyukitty/`,
  attribution travels, never folded/committed), templates CC0,
  corpus CC-BY-NC-ND + trademark **never fetched** (sparse
  `skills/iconflow` only), output unencumbered per upstream terms.
  Tool install (venv + Playwright Chromium) is a separate user step.
- **MBGrao/deck-skill — MIT** @ `a83dc9f`, trial. Sparse
  `skills/deck` into `deck-production/vendor/mbgrao/`; scripts/assets
  exception (copied, never run by install; `npm ci` user-approved);
  example fonts excluded (Plex OFL governs). Arabic UNVERIFIED.
- **RakTikoo/seamproof — MIT** @ `35ad850`, optional tool to
  `apps/seamproof/` (sparse). Never `pip install git+...@main`;
  pinned venv, numpy/Pillow pinned at first reviewed install.
- **plugin87/ux-ui-agent-skills — MIT** (v3.1.1) @ `d0ee2fa`,
  opt-in `--extras=uxui` only, in no default profile. Sparse fetch
  of `.claude/skills/{critique,design-qa,a11y-audit,design-doctrine}`
  + `taste/` rules-only into `design-review/vendor/plugin87/`
  (SKILL.md → RULES.md; upstream `design-review` not fetched, name
  collision with the wrapper). Whole bundle rejected (26 skills
  overlap kit owners, discovery tax); 52 gate scripts never
  fetched/run (deterministic class folded own-code,
  `tools/design_qa_check.py`); 2,144-system corpus (~32MB measured
  live sites) never fetched by default — measured brand systems
  are study-only trademark reference, never copied as identity.
  Table + overrides: references/uxui-adoption.md.
- **joaosantos99/figcraft-snapshot — MIT** (v0.8.1, tag commit
  `4936ac6a69b693f3924ba986248833c4f05cf68a`; main `6ff002d` at
  survey, not pinned), opt-in `--extras=snapshot` only, in no
  default profile. Direct-use, not fold (large TypeScript/WXT
  extension + native agent). Pinned release assets fetched to
  `apps/figcraft-snapshot/` (gitignored, never redistributed in
  git/archives), SHA-256 computed at adoption and verified before
  extraction: `figcraft-snapshot-0.8.1-chrome.zip`
  `4de1a18ed8b40ffeef58771d6d85c04fef57fe030055a6f9363b0fcf9b843fc0`,
  `figcraft-snapshot-0.8.1-firefox.zip`
  `caac1a5be462cca9b0c7a1a6dc4c97a7e34f51bebe7d4f39061b94a1632eb1f3`
  (also `skills-lock.json` `apps[]`). Upstream code never executed
  by install; load-unpacked/store + MCP agent install
  (`bun run agent:install`, options enable, MCP add) are human
  host steps. Permissions `activeTab`/`scripting`, optional
  `<all_urls>`/`nativeMessaging`, no tracking. Captures of
  third-party sites are study-only under the recreate
  licence/trademark fence — never shipped; signed-in captures are
  private data. Routing + limits:
  references/figcraft-snapshot-adoption.md.
- **obra/superpowers — MIT** (v7.1.0) @
  `522986dabe61efd8bee711a6ffe30df679cf6195`, opt-in
  `--extras=superpowers` only, in no default profile. Sparse fetch
  of 8 code-stage skills (`skills/systematic-debugging`,
  `verification-before-completion`, `writing-plans`,
  `requesting-code-review`, `receiving-code-review`,
  `using-git-worktrees`, `finishing-a-development-branch`,
  `dispatching-parallel-agents`) rules-only into
  `quality-gates/vendor/superpowers/` (SKILL.md → RULES.md;
  LICENSE travels with the fetch). Rejected, never fetched:
  `using-superpowers` bootstrap/hook, mandatory brainstorming, TDD
  as default, visual companion (telemetry), auto-update. Kit
  doctor/stage gates/human picks win; telemetry off; code stage
  only. Table + overrides: references/superpowers-adoption.md.
- **RinDig/icm-architect — MIT** (Copyright Jake Van Clief) @
  `8bc2f5610d3843b3ffa31a142effe6b6337fef3c`, opt-in
  `--extras=icm` only, in no default profile. Repo root is the
  skill; fetched rules-only into `stack-router/vendor/
  icm-architect/` (SKILL.md → RULES.md; references/templates
  travel; LICENSE preserved). Upstream `scripts/` rejected,
  never copied or run (viz.py loads CDN code at view time);
  own `tools/workspace_walk.py` is the checker. Method folded
  own-words: references/workspace-architecture.md. Table +
  overrides: references/icm-architect-adoption.md.
- **Folded, fetch rejected:** uilianks/loom (MIT) texture habits and
  Adobe-skill edit discipline (photoshop-mcp-imt Apache-2.0,
  illustrator-ai-editing MIT) adapted own-words into
  `artcraft-production`; no text copied. dnviti/artcraft-skills
  (MIT) evaluated, cross-check only (duplicate routing, name
  collision, version lag).

## Folded (ideas/process adapted into kit-original text, not copied wholesale)

### kaankiziltug logo process — MIT

- Logo design process guidance folded into the kit's `brand-identity`
  and `svg-icon-logo` skills.
- Licence: MIT.
- The full upstream skill is also fetched fetch-on-install; see
  "kaankiziltug/logo-design-skill" under Downloaded at install time.

### LangChain brand-design — Apache-2.0

- Concept-gate approach folded into the kit's identity/art-direction gates
  (concept gate / kill test / reflex test in `AGENTS.md` and
  `brand-identity`).
- Licence: Apache License 2.0. If any upstream text is ever copied rather
  than adapted, retain the Apache-2.0 notice and mark the changes, as the
  licence requires.

## Also downloaded at install time (not in git)

### kaankiziltug/logo-design-skill — MIT; library logos trademark study-only

- Source: <https://github.com/kaankiziltug/logo-design-skill>, pinned
  commit `9e92d677c1c4b971c13f492d62d81a3de7d27442`.
- `tools/fetch-logo-design-skill.sh` (run by `install.sh`) clones the
  pinned revision into `vendor/` (gitignored), verifies the commit, and
  installs `skills/logo-design` into every mirror's
  `skills/logo-design/` with upstream `LICENSE` and
  `TRADEMARKS.md` alongside. The kit does not redistribute the ~24MB
  bundle in git or archives.
- Licence: MIT © 2026 kaankiziltug for the skill text/scripts.
- **The 1,432-logo reference library is NOT under MIT.** Every logo is a
  trademark of its owner, included upstream solely as study reference.
  Never copy, trace, imitate, or ship library logos; no product or
  marketing use. See upstream `TRADEMARKS.md` in the installed skill.
- Local override: the kit's selection rule (fair-test all strong
  variants, numbered, user picks) supersedes upstream's 3-concept
  pre-selection — see `LOCAL-OVERRIDES.md` written into the installed
  skill folder. Inspect upstream scripts before running them; the fetch
  script never executes upstream code.

### FigCraft 0.21.0 — MIT OR Apache-2.0

- Source: official releases at
  <https://github.com/storytold/figcraft/releases/download/v0.21.0/>.
- `install.sh` downloads the platform asset, verifies its pinned SHA-256,
  and extracts it into `./figcraft/` (gitignored). The kit does not
  redistribute FigCraft binaries.
- Licence: MIT OR Apache-2.0 (dual-licensed; either licence may be used).

### VectorCraft 0.27.0 + PhotoCraft 0.25.0 (optional) — MIT OR Apache-2.0

- Source: official releases at
  <https://github.com/storytold/vectorcraft/releases/tag/v0.27.0> and
  <https://github.com/storytold/photocraft/releases/tag/v0.25.0>.
  Adopted by hady 2026-12-20 after headless bake-offs; **opt-in only**
  (`./install.sh --artcraft=vectorcraft,photocraft`), in no default
  profile. `tools/fetch-artcraft-apps.sh` downloads the platform asset,
  verifies its pinned SHA-256 (from each release `SHA256SUMS.txt`;
  see `skills-lock.json` `apps[]`), extracts into `./apps/` (gitignored).
  The kit does not redistribute these binaries. macOS GUI `.dmg` is
  printed with its hash for manual install, never mounted.
- Licence: MIT OR Apache-2.0 (dual-licensed; either may be used).
  Early alpha: pin version+checksum, keep VTracer/redraw/PIL fallbacks.

### Official FigCraft plugins tidy-names / swatch-grid — MIT OR Apache-2.0

- The official `tidy-names` and `swatch-grid` plugins in
  `figcraft-plugins/` are under the same dual licence as FigCraft:
  MIT OR Apache-2.0. Kit-built plugins in that folder are kit-original;
  see the folder's own README/PLUGINS.md for per-plugin provenance.

### IBM Plex Sans + IBM Plex Sans Arabic — OFL

- Fonts are **not** bundled; `install.sh` and the README only link to them:
  <https://fonts.google.com/specimen/IBM+Plex+Sans> and
  <https://fonts.google.com/specimen/IBM+Plex+Sans+Arabic>.
- Licence: SIL Open Font License 1.1 (OFL). If fonts are ever bundled
  into a project deliverable, include the OFL text and copyright notice
  as the licence requires, and do not sell the fonts by themselves.

## Excluded (evaluated and deliberately not adopted)

### curiositech typography-expert — BSL 1.1, excluded

- **Why excluded:** the repository presents itself as Apache-2.0, but the
  actual licence file shipped in it is the **Business Source License 1.1
  (BSL 1.1)**, which restricts production/commercial use until its change
  date and is not an open-source licence. The licence file governs, not
  the claim.
- Consequence: nothing from typography-expert is vendored, folded, or
  copied into this kit, and it must not be added later on the strength of
  the Apache claim. Re-evaluate only if the upstream licence file itself
  changes to a permissive licence, and record that change here.
- This is the standing example for the kit's rule: read the `LICENSE`
  file, every time, before adopting.

## Models (local image generation, not distributed with the kit)

### Qwen-Image 2.1 — non-commercial / research licence, exploration only

- Qwen-Image 2.1 weights carry a non-commercial research licence.
  **Outputs are exploration-only**: they must not ship in client or other
  commercial work unless that licence risk is explicitly accepted in
  writing for the specific project.
- Model weights are never committed to this repo (`*.safetensors` /
  `*.gguf` are gitignored) and are not downloaded by `install.sh`.
- Record which model produced which image in the project evidence ledger.

### Qwen-Image-2512 / Qwen-Image-Edit-2511 — Apache-2.0

- The 2512 base model and Edit-2511 variant are Apache-2.0 and are the
  preferred Qwen-Image weights for anything that might ship. If they are
  installed locally, prefer them over 2.1 for production-bound imagery and
  still record model provenance per image.

## Services

### Exa (web search/research)

- Accessed with the user's own `EXA_API_KEY` (environment or `.env`,
  never committed). The `exa-search` skill helper is the primary path;
  an Exa MCP server is optional. Use is subject to Exa's own terms;
  no Exa code is vendored in this kit.

### ComfyUI (optional, local)

- Not installed by this kit and no MCP server is assumed for it. If run
  locally (expected at `http://127.0.0.1:8188`), it is subject to its own
  licence, and the licence of whichever model weights are loaded into it
  (see Qwen-Image notes above) governs the outputs.

## Test harness dependencies (tests/, Phase B)

- `@playwright/test` 1.57.0 — Apache-2.0 (Microsoft). Exact-pinned in
  `tests/package.json`, installed only when running the harness, never
  vendored. Browser binaries download from Playwright's CDN on first
  reviewed install (or use the pinned Docker image in CI).
- `@axe-core/playwright` 4.11.0 — MPL-2.0 (Deque). Exact-pinned,
  test-only. No axe code is copied into kit sources.
- Lockfile: not yet generated (would require a first install); first
  reviewed `npm install` in tests/ must commit `package-lock.json`
  and CI then switches to `npm ci`. Until then harness execution is
  UNVERIFIED — see tests/README.md.

## Frontend landscape adoptions (2026-12-20)

- Panda official skills: chakra-ui/panda pinned in skills-lock.json,
  MIT, fetch-at-install `--stacks=panda-ark`. Panda CSS MIT, Ark UI
  MIT, UnoCSS MIT, Astro MIT — adapter pins exact in scaffolds.
- Official agent tooling pins: Svelte ai-tools MIT, React Router MIT,
  Nuxt UI MIT (skills-lock.json). Angular skills repo has NO licence
  file — opt-in fence, never default, recorded in profiles.json.
- Lightning CSS: MPL-2.0, lightningcss-cli exact-pinned in tests/,
  opt-in fetch, absent = UNVERIFIED. No code vendored.

## ECC (affaan-m/ECC) — direct-use on demand only

MIT, surveyed 2026-12-20 at commit
58749dcbb288910eafe63fe521fe4180beb05596 (references/ecc-adoption.md).
Not bundled, not fetched by default. When stack-router picks a stack,
a single ECC language-rules/skill folder may be sparse-fetched at a
pinned commit, rules-only, human diff review, licence recorded here
at fetch time. Whole-bundle (329 skills) rejected: catalog tax.

## ArtCraft-adjacent repos survey (2026-12-21)

Register: references/artcraft-repos-adoption.md (KIT-041).

- FauziFerdiansyah/skill-figcraft — MIT © 2026 Fauzi Ferdiansyah
  and Contributors, pin `52d91ab70420b9d300ad59b9eb926a140516dab0`.
  Folded own-words (prototype/motion discipline) into
  figcraft-design references; no fetch, no code copied.
- divikwu/figcraft — NO licence file (package.json MIT claim
  only); ideas rewritten own-words into design_qa_check
  structural rules, attributed as inspiration; nothing copied,
  fetched, or executed. Name collision with ArtCraft FigCraft.
- mroxso/artcraft-skills — MIT © 2026 mroxso; rejected as second
  vendor (subset of gokalp pin, older), discipline folded
  own-words, cross-check only at pin bumps.
- kpm34/vectorcraft-ai — NO licence file; rejected (name
  collision, dormant, Gemini SVG); decal checklist idea only.
