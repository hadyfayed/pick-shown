# Changelog

## Unreleased
- PhotoCraft pin bumped 0.24.6 -> 0.25.0 (KIT-136, upstream
  2026-12-28): asset SHA-256 verified against the release
  SHA256SUMS and GitHub digests, Linux x86_64 AppImage also
  download-hashed. Command catalogue (references/pc-commands.md)
  still describes 0.24.6 until regenerated against the new CLI;
  GUI/host behaviour UNVERIFIED.
- Arabic Pages accessible names are Arabic now (KIT-113 slice):
  ar/proof image alt text, breadcrumb/Home on ar/proof + ar/catalog,
  and the main-nav aria-label (was hardcoded English in the shared
  nav partial) come from the i18n dictionaries. `build_site.py
  --check` floors English alt/aria-label/title on Arabic pages and
  hardcoded accessible names in partials, so the class cannot
  silently return. Native Arabic review still UNVERIFIED.
- Feed winners 2026-12-31 (generic steals): `tools/i18n.py check`
  floors broken ICU message syntax in every locale — unbalanced
  braces, plural/select/selectordinal without the required `other`
  branch, unknown plural category — which parity alone missed when
  all locales were broken the same way; ICU argument names now count
  as placeholders (KIT-134). svg-lint floors animated SVG (SMIL or
  CSS animation) without a `prefers-reduced-motion` guard (KIT-135).
  Both can fail files that passed on v0.19.1; no release cut.

## v0.19.1 — 2026-12-30
- Security: `kit_upgrade.py` now replaces the shipped plugins
  (KIT-133). It never touched `figcraft-plugins/`, so upgrading to
  v0.19.0 kept the unsafe design2code 3.2.0 while reporting success.
  Your own files beside the shipped ones are kept. `agent_doctor` and
  `plugins.py verify` fail on a known-unsafe plugin build. Fresh
  installs and the plugin zip were not affected.
  `docs/` is replaced too: the v0.19.0 README links pictures there, so
  the install check failed after an upgrade.

## v0.19.0 — 2026-12-30
- Minor, not patch: the svg-lint accessible-name Floor (KIT-126) can
  fail SVGs that passed on v0.18.0.
- Release assets again include the unversioned `pick-shown.zip` and
  `pick-shown.tar.gz` that SHA256SUMS lists; publish.sh had left them
  to a manual upload.
- Security: design2code escapes design text in generated scripts,
  comments, attributes and CSS (KIT-131). Copy containing
  `</script>`, a frame name containing `-->` or a label containing a
  quote could inject markup or handlers into exported files, and
  `@php(...)` in copy could run as code in Blade exports. Plugin
  rebuilt as 3.3.0, now with the Alpine target. Anyone using the
  3.2.0 plugin from v0.18.0 or earlier should re-import it.
- Fresh install passes the fetched-scripts check and `--frozen`
  again (KIT-132): upstream logo-design scripts are no longer copied.
  Upgrades move the old copies to `vendor/logo-design-old-scripts/`.
- Kit UI delivers its 403 instead of a connection reset (KIT-129);
  copy_check catches placeholders with nested brackets, EN and AR;
  rtl_check no longer slows down on long pages (KIT-130, detector
  48 s to 4 s on the kit).
- `tools/selftest_all.py` runs every tool's self-tests, in CI too
  (KIT-128). New `plugins` workflow runs the Rust tests and build.
- README shows the picker and a result; maintainer notes moved to
  CONTRIBUTING. get.sh header no longer says it is not live.
- Feed winners 2026-12-30 (generic steals, hady go-ahead):
  svg-lint accessible-name Floor (KIT-126) — non-decorative
  SVG needs a non-empty <title> or aria-label/labelledby,
  decorative aria-hidden exempt, optimizer title/desc
  stripping taught off, --selftest 9/9; Kit UI session
  lease (KIT-127) — token expires at idle 1800s of no
  authenticated activity or absolute --lease 28800s even
  with the tab open, unauthenticated probes cannot extend
  it, revoked on shutdown, MCP lease = wait timeout + 120s.
- Pinned PyPI proof/data deps (trust-proof 2026-12-30, first weekly
  run): install.sh --with-deps/--with-data floated Pillow/playwright/
  fonttools/duckdb — the only unpinned code-execution fetches in the
  install path (marketing-site implies --with-deps). Now exact pins
  (Pillow==13.0.0, playwright==1.66.1, fonttools==4.69.1,
  duckdb==2.0.1) in install.sh, quoted identically in the
  screenshot/data_export/axe_perf setup hints, with a validate.yml
  guard flooring unpinned pip installs. Transitive deps still float
  (no hash lockfile); Mac host install UNVERIFIED (HOST-001).
- AR pulled page numerals (KIT-113 slice, improvement loop
  2026-12-30): hero counts are Arabic-Indic (١٠٤ مهارة مجلوبة،
  ٢٦ مصدراً), matching the ٣٨ core count in the same lede,
  derived via {{pulled_ar}}/{{groups_ar}} placeholders (EN lede
  source count also derived, {{groups}}); site_data parity now
  floors western numerals in AR count claims, which slipped
  past the Arabic-Indic-only parity patterns before. KIT-113
  stays open for AR page coverage and ar/proof alt copy.
  Native Arabic UNVERIFIED.

## v0.18.0 — 2026-12-29
- Kit UI design picks A1/B1+B2/C2/D2+D1/F3 (hady 2026-12-29
  "go with recommendations", KIT-124; stacked on multi-pick
  KIT-120 (landed via PR #78)): A1 confirm bottom sheet
  over the dimmed stage (picks+notes+preview hashes+Reopen
  per axis, open axis named, Done blocked, Esc/back records
  nothing; no-JS direct submit unchanged); B preview
  lightbox — B1 drag wipe default (drag/arrow keys/slider)
  with B2 toggle to synced side-by-side zoom/pan +
  hold-Space blink, actual-size/backdrop, focus trap/return;
  C2 coal loser tray (sticky under axis, keep/kill/pin/none
  chips + note ≤280 per non-picked option, verdict stamps on
  cards, notes in sheet + export; journal `verdicts` rows
  {axis_id, option_id, verdict, note, preview_hash,
  batch_id, ts} written on confirm only, kill+note/pin
  agent semantics in references/kit-ui.md + AGENTS pointer);
  D mobile ≤820px — D2 preview bottom sheet + sticky
  filmstrip/fixed confirm, D1 hamburger command-rail drawer
  from inline-start (EN left/AR right); F3 export native
  `<details>` + print stylesheet at 0 KB script (pair
  stacked, verdicts/notes/hashes, all escaped), F1
  inline-Alpine only via explicit `--interactive` flag
  (static script, no user text inlined). Mix A exact hexes
  coal #14161a/paper #f3efe6/red #d63a2f; EN/AR, RTL logical
  properties, reduced-motion; CSP/POST/hash/Origin/no-JS
  unchanged. Fixtures kit_ui 100/100 (was 88/88); Mac host +
  native Arabic UNVERIFIED.
- Kit UI multi-pick + mix tray (hady pick 2026-12-29, option 1
  of 3 shown; KIT-120): an axis may declare
  `<!-- kit-ui: mode=multi|mix max=3 parts=hero,colors -->`
  under its heading (default single unchanged, generic CHOICE
  axes too). Multi/mix axes render checkboxes (none exclusive)
  + a sticky mix tray — live recipe, take-from part selects,
  Confirm mix (`continue`: agent renders the actual mix and
  re-presents before finish; no silent finish on an
  unpreviewed mix). Manifest records `design-pick: 2+3` +
  `design-mix: hero=2 colors=3`; journal adds `pick_sets` /
  `mixes` additively (`picks` stays `"2+3"`, `--wait`/MCP carry
  the recipe). Server enforces distinct/1..max/shown rows/
  none-alone/mix sources inside the set (400, nothing saved);
  `options_check` gates set members, declared mode/max, mix
  parts/sources, journal set coverage with legacy `"2"` = {2}.
  No-JS native form submits; Alpine tray/draft/live-update
  preserve sets + part selects; EN/AR strings. Fixtures:
  kit_ui 88/88 (was 77/77), options_check 57/57 (was 52/52);
  Mac host + native Arabic UNVERIFIED.
- Feed-watch winners (generic, no source names/code in repo):
  script-execution approval gate for fetched skills — every
  `skills-lock.json` entry declares `scriptsAllowed` (default
  false; deck is the one reviewed exception with `scriptsReason`,
  never run by install), and `tools/skills_lock.py script-gate`
  scans installed vendor trees in all mirrors for
  script/executable/shebang/symlink files, failing closed on
  unapproved code. Wired into fetch (dies the install),
  `agent_doctor` (`fetched-scripts` floor) and the detector
  (`script-gate` checker); present-vs-install separation is now
  enforced, not just documented (selftest 5/5). Pixels-first
  visual-QA triage — `tools/visual_qa.py triage`: within the diff
  allowance PASS on pixel evidence with no model call (matching
  EN/AR renders cost nothing); above allowance NEEDS-REVIEW with a
  packet (baseline/candidate/diff.png, boxed regions, REVIEW.md
  fail-when-unsure checklist, packet.json) instead of bare FAIL
  (selftest 16/16, was 13/13).
- Pages mobile nav takeover (hady design pick E1, 2026-12-29;
  KIT-125): at <=960px the hidden link row + wrapping Ctrl-K button
  become a hamburger opening the picked coal full-screen takeover —
  Georgia serif links with one-line descriptors for the full roster
  (EN + authored AR/RTL, derived counts incl. Arabic-Indic, slides
  from inline-start), GitHub row, sticky install CTA, language link
  in the bar and the takeover head, utility bar one counts row
  (closes the KIT-113 AR header-wrap remainder). Single-source nav
  partial + `_i18n` descriptors; Alpine `psNav` where the vendored
  CSP build already loads, identical vanilla fallback on plain
  pages (Alpine still load-where-needed only, no CDN), static link
  list with no JS. `aria-expanded`/dialog semantics, focus
  trap/return, Esc closes, scroll lock, reduced-motion honoured;
  desktop unchanged. CDP proof 17/17 EN/AR/mobile/vanilla/no-JS;
  native Arabic UNVERIFIED.
- Alpine lane for kit users (hady 2026-12-29: add ALL Alpine
  improvements; KIT-115): named lane in `css-frameworks` +
  `stack-router` (when Alpine beats React/Vue, CSP-build-only rule,
  vendored pinned runtime exception, EN/AR, census/routing);
  interactive starter in `templates/i18n/`
  (`alpine-components.html.tmpl` + `alpine-components.js`: nav
  drawer, accordion FAQ, tabs, modal, toast, form validation —
  Alpine CSP `Alpine.data` components, EN/AR single-source, aria
  bound, no-JS fallback); detector `alpine.*` x5 in
  `tools/stack_lint.py` (standard build/unsafe-eval, `x-html` user
  data, unpinned CDN, missing `x-cloak`, toggle without
  `aria-expanded`; deliberate-break + clean fixtures; rules
  236 -> 241, counts derived EN/AR); design2code Alpine target in
  source 3.3.0 (`x-data` component, `x-for`/`x-text` rows, no
  `x-html`) — shipped wasm still 3.2.0 without it, wasm rebuild
  build-required, not claimed shipped.
- Kit UI Alpine foundation (hady 2026-12-29: add ALL Alpine
  improvements, slice A non-design, KIT-114): the split Alpine-nav +
  vanilla-IIFE page is now ONE Alpine CSP component owning all
  state — pair preview/Prefer, presence, dirty/stale, `x-for`
  axis tabs + filmstrip (no innerHTML rebuild; static stage kept
  for no-JS/export). Draft autosave of picks+notes to
  localStorage keyed by `options_sha`, restored on reload with a
  toast (cache, never truth; pruned, cleared after a recorded
  pick). Options changing on disk now update in place — rail/
  main/preview swapped from a fresh server render, picks, notes,
  scroll, filters and collapsed axes preserved, no morph plugin
  vendored (deferred with an Apply banner while typing; reload
  banner remains the fallback). Cmd/Ctrl-K jump palette over
  axes+options, within-axis filters (hide rejected, only
  unsettled, search now filters cards too), `?` shortcuts
  overlay, roving-tabindex `role=tab`/`aria-selected` tabs and
  filmstrip with arrow/Home/End keys and focus return,
  `x-transition` motion under `prefers-reduced-motion`, live
  sidebar progress (count, bar, `aria-valuenow`), autogrow
  notes with a rail note dot and unsaved indicator, and
  toast + compact-density / light-preview-backdrop toggles
  (persisted). Server form POST, hash binding, Origin checks
  and CSP `script-src 'self'` unchanged; Alpine still enhances,
  never gates. EN/AR strings throughout. Fixtures 77/77 (was
  62/62); headless-Chromium CDP proof 18/18 EN/AR/mobile
  (palette, filters, live update preserving picks/notes/scroll,
  draft restore); Mac host UNVERIFIED.
- Pages site Alpine improvements (hady: add ALL Alpine improvements;
  slice B, non-design): the same vendored Alpine.js CSP build 3.17.6
  as Kit UI (single source `tools/assets/`, copied into
  `docs/assets/` at build time with hash-drift floor + licence, no
  CDN/`unsafe-eval`) now loads only on interactive pages (home EN/AR,
  search, catalog EN/AR, skills, tools, pulled EN/AR, flows).
  Command palette gains full keyboard navigation (arrows/Home/End/
  Enter/Esc, `aria-activedescendant`, listbox semantics); live search
  is `x-for` text-bound with match highlighting, derived facet counts,
  `?q=`/`kind` URL sync, a build-derived index (was a stale typed
  copy: 37 skills, `diagramming` missing — now 38, also added to
  skills/catalog rows) and server-rendered no-JS results; filters are
  Alpine state with derived counts + `?f=` sync over server rows;
  picker demo is an `x-data` state machine (aria-pressed, gate log,
  1/2/3 keys); copy buttons and the compare slider (`x-model`
  `--split`) are components; long pages get a scrollspy TOC,
  back-to-top and intersect reveal. Non-interactive pages ship no
  Alpine and keep the same palette/reveal/copy behaviour via a
  vanilla fallback in `site.js` (also serves `docs/site`). EN/AR
  string parity incl. Arabic-Indic counts; AR home English alt text
  fixed, remaining AR drift recorded as KIT-113. Proof: build_site
  fixtures, SEO/overflow/components/RTL 0 floor, Pages crawl
  43 visited/0 errors, headless-Chromium 33/33 interaction checks
  EN/AR/mobile with 0 console errors.
- Host-session issue fixes (#59/#61, reported against v0.17.0):
  `agent_doctor` FAIL lines are now only floors driving NOT
  READY — duplicate loaded skill roots (kit mirrors / global
  copies a harness cross-loads) print WARN/info, never FAIL, and
  untouched template/example projects under `projects/`
  (placeholder manifest, `shown: no`, no pick/journal) are
  skipped by the doctor options-gates scan instead of flooring
  bootstrap; a started gate still floors, and gate.py/detector
  on the project itself still floor its template (fixtures
  16/16). `options_check` accepts a legacy pre-`kit-ui-*`-fields
  project whose existing `ui-events.jsonl` pick events cover
  every recorded pick as the session evidence — no manual
  OPTIONS.md backfill after upgrade; a manifest recording any
  `kit-ui-*` field must record all of them, and a journal not
  covering a pick still floors (fixtures 52/52).

## v0.17.2 — 2026-12-29
- Kit UI recommendation label (issue #60, reported against v0.17.0):
  the preview meta grid rendered the recommendation under a
  "CHANGES" heading; it now reads RECOMMENDATION (AR التوصية).
  The issue's second half — confirm actions scrolling off-screen
  on long option lists — was already fixed by the sticky confirm
  bar and sticky preview pane in the nav 2+3 mix above; verified
  in code and fixture. Fixtures 62/62 (was 61/61).
- Kit UI navigation 2+3 mix (hady pick 2026-12-28: "Ui kit is
  hard to navigate... add alpine.js"; options 2 command rail +
  3 focus stage, both "very good ideas"): sidebar is now a
  command rail (axis table of contents with settled/open marks,
  `/` jump search, scrollspy), settled axes collapse to a
  summary line (heading/rail reopens), a sticky confirm bar
  names the next open axis from anywhere on the page, and the
  preview pane is a focus stage (axis tabs, options filmstrip
  with actual thumbnails, arrow keys flip the A/B pair, RTL
  aware). Driven by the Alpine.js **CSP build** 3.17.6 (MIT),
  vendored pinned offline in `tools/assets/` (sha256 in
  `tools/assets/README.md`, licence alongside) and served
  same-origin — no CDN, no `unsafe-eval`, page CSP unchanged.
  The server-rendered form still works with JS off; Alpine
  enhances navigation, never gates the pick. Fixtures 61/61
  (was 52/52); headless-Chromium proof EN/AR/mobile (settled
  collapse, next-open bar, filmstrip); Mac host UNVERIFIED.
- Host-session issue fixes (#55/#56/#57, reported against v0.17.0):
  a Kit UI page rendered while the session stamp is stale now
  reloads itself once the session is re-stamped (banner carries a
  Reload button + re-stamp hint EN/AR, no stray radios while stale;
  fixtures 52/52). `options_check` accepts `<axis>-pick: none`
  (Kit UI "None of these — deal again") as a settled round answer on
  consultation, design/mark and generic axes — `status: picked`
  still requires a numbered pick, with a re-deal message instead of
  "not among the presented options" (fixtures 48/48).
  `design_qa_check` skips generated dirs (dist/build/out/target/
  .next/.nuxt/coverage/.turbo/.svelte-kit/.output/.cache) and
  `*.min.js`/`*.min.css` bundles under a scanned root (naming one
  explicitly still scans it), and waives visually-hidden/sr-only/
  clip-pattern elements from the target-size floor — the label is
  the real target (fixtures 25/25).
- Kit UI preview fix: preview references in every form agents write
  (bare path, backticked, markdown image/link, gif) now
  parse, preview and hash-bind — before, only a bare path did, so a
  markdown-image row silently showed no preview and its pick was not
  bound to the shown bytes. Cards carry the option's actual image as
  a thumbnail (Mix A otherwise unchanged), hidden preview media no
  longer displays through the `[hidden]` override, a missing preview
  file reads as no-preview instead of a broken-image icon, and a
  single-option axis hides the empty pair figure B (fixtures 51/51).

## v0.17.1 — 2026-12-28
- Feed watch 2026-12-28: Kit UI now refuses cross-site and opaque
  (`null`) Origin / cross-site Sec-Fetch-Site requests with 403 even
  when the per-run token is present — localhost is not trust, a
  sandboxed preview or foreign page must not reach the pick endpoint
  (fixtures 47/47). Restored `tools/visual_qa.py` + its quality-gates
  wiring, dropped by a parallel-branch merge after v0.17.0 notes
  claimed it shipped, and added `visual_qa.py contrast`: text colour
  measured against the actual rendered background pixels
  (photo/gradient), verdict on the p5 ratio at a 4.5:1 floor, since
  token-pair contrast cannot see a bright corner (selftest 13/13;
  Pillow absent = UNVERIFIED exit 2; Mac host UNVERIFIED).

## v0.17.0 — 2026-12-27
- Upstream pins: VectorCraft 0.26.0 -> 0.27.0 (data-recovery
  folder-deletion fix; asset SHA-256s from release SHA256SUMS.txt,
  verified against downloaded assets, CLI smoke-tested, command
  catalogue regenerated: 1740 commands) and D2 v0.12.0 -> v0.12.1
  (patch fixes; asset SHA-256s recorded from downloaded tarballs,
  Arabic-label render smoke-tested). Weekly upstream watch
  2026-12-27.
- Feed watch 2026-12-27: RTL structure floors in rtl_check
  (rtl.missing-dir, rtl.ltr-input, rtl.broken-text — <html> dir,
  tel/email/url dir=ltr in RTL context, mojibake/U+FFFD/Arabic
  Presentation Forms; detector 233→236 rules, counts re-derived,
  fixtures per rule). Kit UI picks now bind to the referenced
  preview files' bytes too: a preview changed or deleted since
  the page rendered refuses the pick (409, re-ask) instead of
  authorizing an artifact the human never saw; fixture covers
  change + restore.

- Skill supply chain: skill-audit v1.4.0 adopted as optional
  second-opinion pre-install scanner beside skill_budget --gate
  (pinned commit in skills-lock apps[], MIT, fetch-on-install;
  clean != safe, 0/103 instruction-shaped harm). Kit skills
  measured SAFE 0 findings/120 files. references/skill-budget.md.

- Visual-QA acceptance (tools/visual_qa.py, generic, local-only):
  perceptual screenshot compare with boxed changed regions +
  ignore areas + diff budget, journey JSON/YAML -> Playwright
  spec with semantic locators, selector healing (unique match or
  marked uncertain, never guessed), trace.zip/HAR proof with
  secrets masked -> ACCEPTANCE.md. Wired into quality-gates;
  selftest 9/9. No MCP wrapper/studio UI yet (CLI only); compare
  needs Pillow (UNVERIFIED exit if absent); Mac host UNVERIFIED.

- Diagramming: svgdiagram v0.4.0 evaluated/tested — optional EN-only publication-template lane for kit users (AGPL tool, outputs unrestricted, no Arabic), pinned in skills-lock; not kit core.

## v0.16.0 — 2026-12-26
- Audit token cost (issue #40): per-skill machine-readable
  `skills/<name>/checks.json` (38, generated by tools/checks_json.py
  from detector rules/headings, --check drift floor) with
  `max_read_kb` exploration budget (exceed = unverified);
  references/audit-recipe.md scoped dispatch + sequential mode;
  AGENTS/llms surface --profile audit + --changed/--delta re-audit.
- Detector trust on real repos (issue #39, first external report):
  fixed crash on directories named index.md and ~180 false-positive
  classes on non-kit Next.js — comments/honeypots/img-ref-arrow,
  workspace-package tokens + next/font vars, aggregated global focus,
  partials owe no h1, magic token-layer/spacing-scale, lockfile
  walk-up to workspace root, tests/fixtures excluded from arabic.qa,
  rtl cascade resets/comments/symmetric/static exemptions, elevation
  per-file count, email display-scale exclusion, documented slop
  exemptions now INFO, Satori/OG absolute-density exempt, and
  `detector.py --profile audit` for established repos (process gates
  skipped). Fixtures per class; true positives preserved.
- Standalone skill guard: registries installing one core SKILL.md alone
  now get a Pick Shown router guard (full-kit link; missing helpers/
  tools/fetched rules must be declared, not improvised) plus declared
  `allowed-tools` permissions per skill (no send pre-approved), single-
  sourced by tools/skill_guard.py across canonical + mirrors and floored
  by skill_catalog_check.
- Kit UI MCP wrapper (`tools/kit_ui_mcp.py`, stdlib stdio
  JSON-RPC): MCP-native harnesses present options/pair and block
  for the human pick without shelling to `--wait` —
  present_options/present_pair reuse the same loopback picker,
  journal and ack/resume (sandboxed HTML pair unchanged,
  preselect is presentation only), pick_status non-blocking,
  ack_pick records receipt; timeout/cancel record nothing and
  never fabricate a pick. Declared as `kit-ui` in all six
  harness configs. kit_ui_mcp fixtures 15/15, kit_ui 41/41.
  Host harness run UNVERIFIED (KIT-101).

## v0.15.1 — 2026-12-25
- Removed a competitor name from repo/docs/release notes;
  the feature is documented generically as pair preview.
- Launch kit (prepare-only, nothing posted): docs/launch/ sequenced
  distribution plan (prove first run → registries skills.sh/awesome/
  plugin directory → communities staggered → Show HN/Product Hunt
  after proof), ranked channels with rules/pitfalls, EN copy per
  channel + AR copy native-review UNVERIFIED, asset specs + demo
  script. tools/launch_assets.py regenerates social preview +
  Product Hunt gallery/thumbnail from derived facts (--check floors
  stale; previous preview shipped v0.3.0/37/207). Launch skill gains
  distribution section so kit users get the playbook out of the box.
  KIT-100 open: HOST-001 + demo video gate Phase 1.

## v0.15.0 — 2026-12-25
- Kit UI generic pair preview + confirm actions: preview pane
  shows selected option vs next in its axis
  (wrap) side by side, each figure the real image or a sandboxed
  live HTML iframe (`sandbox="allow-scripts"`, no
  allow-same-origin, CSP `frame-src 'self'`, HTML asset served
  with `sandbox allow-scripts` CSP) when the manifest row cell is
  an .html/.htm file; Prefer A / Prefer B sets the radio and
  updates the preview. Confirm carries an action — continue
  (Next batch) / pivot (Pivot direction) / finish (Done — build
  this, default for back-compat) — validated, recorded in the
  journal event + manifest `kit-ui-action:` line, carried by
  `--wait` JSON. EN/AR strings (native Arabic UNVERIFIED).
  kit_ui fixtures 41/41.

## v0.14.0 — 2026-12-25
- Tools/gates/rules redundancy round (coverage-preserving): audit
  measured 124 tools / 42,559 lines, 234 detector rules with 35 ids
  never emitted. Wired the dead completeness checker into detector
  (11 complete.* axes now emit); partials/seo/components/plugins/
  entry/overflow/page-design/i18n/diagram/browser/completeness are
  named checkers, so --only/--skip/--changed select them; subrule
  ids parsed per finding instead of one collapsed last-line finding
  (seo.*, entry.*, components.*, i18n.*, diagram.*, p1.*,
  finance.unit vs validation.evidence, proof.host). finding()
  validates rule ids with checker fallback — uncatalogued gulf.bidi
  (now gulf.artefact at the emitter) can no longer crash detector.
  repetition.overlap and copy.cadence now actually emit.
- Dedupe: stack.physical retired (rtl.physical FLOOR is canonical;
  233 rules, counts re-derived), exact-duplicate findings collapse,
  present.*/completeness alias duplicates suppress (one floor per
  condition, alias table in references/completeness.md), launch
  --no-compose stops detector double-running copy/nav, gate floor
  total counts detector-covered checkers once (stage-specific
  floors preserved), render.py is a thin CLI over the shared
  screenshot.py Playwright core, public_identity_check folded into
  detector proof, browser_check wired as tier-0 INFO checker.
  After: 124 tools / 42,785 lines (wiring+fixtures outweigh dedupe),
  detector kit wall 7.05s -> 6.80s. Gate fixtures pre-existing
  failure fixed (picked OPTIONS fixture now records chat-fallback).

## v0.13.0 — 2026-12-25
- Redundancy round: audited 1,488 tracked files / 17,658,205 B;
  180 exact-duplicate groups / 4,135,071 redundant bytes measured.
  Removed proven copies: gallery taste-sheet PNG (809,751 B, page
  now points at benchmarks/taste/contact-sheet.png), ten fake
  -800.webp variants byte-identical to their base (srcset now uses
  the base at 800w), dead picker-ar pair, root kit-upgrade.py copy
  -> shim over tools/kit_upgrade.py (release archive still ships
  the full standalone, generated by make_release). srcset width
  descriptors corrected to actual pixels (several -1600.webp
  claimed 1280w at 640-720px); gulf/skill-budget large variants
  wired into srcset instead of sitting unused.
- New gate: tools/redundancy_check.py + detector redundancy.* x2
  (234 rules) floors unallowlisted exact duplicates >=2KB and
  lying srcset widths; intentional copies (generated mirrors,
  generated docs/site, EN/AR, licence copies, served-tree copies,
  Playwright baselines, standalone skill-bin pairs) allowlisted
  with reasons. CI + Giant redundancy task wired.

## v0.12.0 — 2026-12-25
- i18n single-source taught to kit+plugins out of the box:
  tools/i18n.py init/check/render + templates/i18n starter,
  i18n-qa skill default, references/i18n.md, detector i18n.* x3
  (232 rules), project_init --locales stamps starter, design2code
  i18n:<key> text nodes emit dictionary lookups + logical props
  (wasm rebuild host-required, no cargo on VM).
- i18n single source site: locale dictionaries + one nav/footer/scripts template render EN/AR; Arabic-Indic derived counts; cross-locale parity gate (AR home was ٣٧/١٩٤ vs EN 38/229).

## v0.11.0 — 2026-12-24

- Loop reconcile KIT-099: improvement_loop reconcile +
  improvement.drift floor (229 rules); backlog/FINDINGS
  reconciled, host proof HOST-001 re-ranked top.

## v0.10.0 — 2026-12-24

- Kit UI Mix A KIT-098 (hady pick): coal sidebar + paper
  editorial cards + coal actual-preview pane (selected option
  image/content live, meta, confirm per pick), motion +
  reduced-motion, EN/AR RTL, responsive, a11y. FigCraft ->
  design2code provenance components/proof/kitui-mix-a/.
  kit_ui fixtures 32/32.

## v0.9.0 — 2026-12-24

- Giant pilot (hady pick 1 via Kit UI): giant.toml internal
  opt-in wrapping detector/site/seo/crawl/plugins/release,
  Giant v0.2.8 pinned + SHA-256 per platform in
  references/ci.md (Giant pilot section); measured cold 6.7s / no-op 9ms,
  affected + --verify correct. Never a required dependency;
  Windows unsupported upstream, plain commands remain truth.

- Kit UI choice contract KIT-096: Kit UI is the primary pick
  surface for every human pick (screenshot+link presented,
  session record per pick), chat the recorded fallback with
  explicit reason; detector choice.presentation FLOOR (228
  rules) verifies kit-ui-session/presented/event against
  ui-events.jsonl covering recorded picks, or chat-fallback.
  Generic non-design decisions first-class: templates/CHOICE.md
  generic axes served by kit_ui beside OPTIONS.md (both
  manifests, one journal), options_check validates CHOICE.md
  without design-axis floors. AGENTS/kit-ui/proof-presentation
  flow inverted (was: inline chat first, UI supplements).

## v0.8.0 — 2026-12-24

- Diagramming KIT-095: own diagramming skill (38 core routers) +
  tools/diagram.py spec/render/emit/decide EN/AR a11y; D2 v0.12.0
  MPL-2.0 + Mermaid CLI 12.2.0 MIT pinned opt-in, Graphviz/LikeC4/
  Excalidraw optional, PlantUML legacy, Structurizr/Kroki rejected;
  detector diagram.* x3 (227 rules); 6 entry-flow diagrams redone
  as specs rendered EN/AR on Flows pages.

## v0.7.0 — 2026-12-24

- Page archetypes KIT-094: flows/catalog/skills/tools/search/
  gallery/proof/plugins/pulled each own layout in mix identity;
  detector layout.page-variety (224 rules), page_design_check.
- Overflow fix KIT-093: long slash/URL/code strings wrap in-column
  (overflow-wrap:anywhere, minmax(0,..) grids, min-width:0 children,
  pre scrolls) across site/system/front-door CSS + generated catalog;
  detector layout.overflow (223, then 224 rules), tools/overflow_check.py.

## v0.6.0 — 2026-12-24

- VC/PC optional agent-decided (artcraft_decide.py) + entry
  points/flows registry/diagrams/Pages EN/AR + detector entry.*
  x4 (222 rules). Missing nodes ranked; uninstall/WSL/security
  nodes fixed. KIT-092.

## v0.5.0 — 2026-12-24

- Component cycle truth gate: registry status shipped|planned +
  provenance (canvas/design2code/output hash or waiver), motion/seo
  schema, detector components.provenance (218 rules). Nav proof
  FigCraft->design2code->partial in components/proof/nav/;
  references/component-cycle.md audit. KIT-091.

## v0.4.0 — 2026-12-24

- Partials engine + component registry (design->FigCraft->code),
  SEO applied+gated (seo.* x6, 217 rules), plugins registry/pack/
  page (VC/PC build-required labelled). KIT-089/KIT-090.

- Mark replaced (hady pick): deal-three glyph — A red plate for
  favicon/tab, B coal plate/red pick for nav/README/social/OG.
  Retired red-tile “M” and ink pick-frame unified across brand/,
  docs/, generated catalog; social card regenerated at current
  version/counts.

## v0.3.0 — 2026-12-24

- **v0.3.0 release:** pre-1.0 MINOR, not PATCH — the completeness
  gates below are a feature, and v0.2.0 (189-rule detector) no
  longer matched the site advertising them. 37 core routers, 104
  pulled-in, 207 detector rules. Release notes:
  docs/releases/v0.3.0.md. Honest limits stay UNVERIFIED: Mac cold
  run of this release, non-Grok harnesses, native Arabic review,
  axe; repo social preview still a manual Settings upload.

- Release-freshness floor: detector `release.freshness` (207 rules)
  + `tools/release_freshness.py` wired into the detector proof
  checker (CI) — floors when docs/releases/v<VERSION>.md is missing
  or carries stale derived counts, or CHANGELOG Unreleased grows
  past 8 entries (a release is owed). Fixtures: clean pass, stale
  counts / large Unreleased / missing notes floor. Site truth can
  no longer outrun the installable release silently.


- Image system rethink (KIT-088, hady pick A1+B1/B3+C1+D1/D3): hero
  picker shows real current pages (catalog/pulled-in/proof) as WebP
  srcset; proof is one legible panel per claim plus runnable commands;
  taste sheet with invented stats and stale direction boards removed;
  gallery curated to six, data-as-hero skill-budget/gulf panels;
  mix-identity social/OG card on Pages + README hero; duplicate PNG
  copies deleted (docs assets 3.7MB -> under 1MB).

- Pulled-in skills first-class (KIT-087): docs/pulled.html + AR generated
  from skills-lock.json (104 skills, 26 sources, licence/pin/wrapper);
  core 37 labelled routers/wrappers honestly; tools/site_data.py derives
  counts/version and floors stale data via detector truth.derived;
  README/llms release status corrected (v0.2.0 published, one-liner live).

- Completeness manifest gate (KIT-086): 206 detector rules total; gate --stage present.

- Before-present gate (KIT-086): tools/present_check.py + detector
  present.* x5 (206 rules) — story-first home, motion-or-waiver
  (declared-but-dead keyframes floor), exact fidelity to picked
  design, reference comparison, PRESENT.md completeness checklist.
  Owner reminders become floors, not memory.

- Home rebuilt story-first (structure only, exact mix look kept):
  grievance (agent assumes/invents/skips) → Exhibit A slop test →
  method deal/pick/build/prove with allowed/never lists → deal
  three → detector → lineage → join → proof with runnable
  commands → install → limits → FAQ. Catalog-preview counts
  section removed from home. EN+AR home; other pages unchanged
  except motion. Motion system site-wide: reveal-on-scroll with
  stagger, hero/picker entrance, ticker actually animates,
  hover/active on options/buttons/cards, palette entrance,
  view-transition page fades with nav/footer named; transform/
  opacity only, prefers-reduced-motion disables all.

- Pages front door restored to the exact mix design shown to hady
  (nav/hero scale/buttons/picker boards/ticker/copy verbatim from
  pick-shown-mix; PR #10 adaptation reverted). Only true counts
  updated: v0.2.0, 104 pulled-in, 206 detector rules. Mix pages
  (catalog/skills/tools/search/proof/gallery + AR) served at docs
  root; generated catalog remains under docs/site/.

## 2026-12-23 — Impeccable adoption: verb playbooks, rules-only (KIT-085)

pbakaus/impeccable (Apache-2.0 v4.13.20, pin `bf2be0d`) adopted
through the design-review wrapper: 44 verb playbooks
(critique/audit/polish/bolder/quieter/distill/typeset/layout/…)
sparse-fetch rules-only into `vendor/impeccable/reference/` on
design/marketing-site/all profiles (not core), frozen hash in
skills-lock.json, LICENSE+NOTICE travel. Rejected, never
fetched/run: launcher binary, live-browser injection, hooks,
`npx impeccable`, entry SKILL.src.md, Pro/usage/update flows —
kit detector, proof_sheet/kit_ui numbered options, and
design2code substitute (Live = method only). Census dedupe:
existing standalone impeccable = use-existing, fetch skips the
vendor duplicate. Overrides: user-pick shown options,
consultation-first, EN/AR RTL, licence/trademark. Gate
calibration: skill_budget no longer floors rule-marker/SEED
comments or loopback dev URLs (fixtures added; real hidden
instructions/raw-IP exfil still CRITICAL). Register:
references/impeccable-adoption.md. Host fetch + `--frozen`
verify pending — KIT-085 stays open until then.
## 2026-12-23 — Pages owner fix: real proof, plain copy (KIT-083)

Front door and catalog no longer use multi-panel test contact
sheets as proof images: single legible panels cropped from the
real kit-produced pages (`gallery/*-panel.png`), picker/deal/
gallery/proof/catalog hero all use them. Headline and gate copy
in plain words (no harness/boards/Floor jargon first screen),
catalog hero meaningless box diagram replaced with a real page,
group rows no longer show raw `.html` filenames, gallery
companions with repo-relative dead links no longer copied into
the served tree, proof pages get breadcrumbs and correct
aria-current, og:image is the social preview. Crawl 55 pages
0 errors; kit detector 0 floor; axe UNVERIFIED (harness not
installed in this worktree).
## 2026-12-23 — Gallery specimens earn the taste claim (KIT-084)

The proof gallery was the weakest design in the kit: the taste
contact sheet spliced X/Y/Z with no labels, the free-assets board
repeated one placeholder hexagon for five different studies, the
skill-budget specimen was a browser-default table truncated
mid-row in its PNG, and the Gulf specimen shipped navy + rationed
amber — a banned default — while `slop_check` passed all four.
Now: labels burned into the contact sheet
(`benchmarks/taste/contact_sheet.py`), distinct own-diagram tiles
per aspect studied, both generators restyled to the shipped
paper/ink/green identity (profile-vs-cap bars as the skill-budget
hero), claim/method/limits/regenerate on every specimen, a
curated `gallery/README.md` ordered by proof strength, and
`slop.fake-proof` flags gallery images without
figcaption/descriptive alt and tables without captions
(specimen fixture: 3 findings). No new direction; the shipped
command-slab identity, applied to proof.
## Unreleased

## v0.11.0 — 2026-12-24

- Loop reconcile KIT-099: improvement_loop reconcile +
  improvement.drift floor (229 rules); backlog/FINDINGS
  reconciled, host proof HOST-001 re-ranked top.

## v0.8.0 — 2026-12-24

- Diagramming KIT-095: own diagramming skill (38 core routers) +
  tools/diagram.py spec/render/emit/decide EN/AR a11y; D2 v0.12.0
  MPL-2.0 + Mermaid CLI 12.2.0 MIT pinned opt-in, Graphviz/LikeC4/
  Excalidraw optional, PlantUML legacy, Structurizr/Kroki rejected;
  detector diagram.* x3 (227 rules); 6 entry-flow diagrams redone
  as specs rendered EN/AR on Flows pages.

## v0.6.0 — 2026-12-24

- VC/PC optional agent-decided (artcraft_decide.py) + entry
  points/flows registry/diagrams/Pages EN/AR + detector entry.*
  x4 (222 rules). Missing nodes ranked; uninstall/WSL/security
  nodes fixed. KIT-092.

- **v0.2.0 (first published release; planned v0.1.0 bumped pre-publish):**
  pre-1.0 MINOR, not PATCH — features landed since the v0.1.0 plan
  (skill census KIT-081, continuous improvement KIT-082, Pages owner
  fix KIT-083, taste gallery KIT-084, Impeccable KIT-085, CI 14→3
  jobs) and no v0.1.0 tag/release ever existed, so nothing breaks.
  Mix design applied to Pages (coal/paper/red/amber, Archivo, dark
  blueprint hero, ticker, detector table) EN+AR + generated catalog;
  count truth fixed (104 pulled-in, 206 detector rules) and floored
  in version_check. Release notes: docs/releases/v0.2.0.md.

- Versioning ownership: Sidra owns Pick Shown versioning —
  semver policy with pre-1.0 bump rules (breaking contract /
  detector floor / skill removal = MINOR pre-1.0, features =
  MINOR/PATCH, fixes = PATCH), per-PR entries under Unreleased,
  tag/release cadence, deprecation window, per-version get.sh
  pinning (`--version=X.Y.Z`, non-default requires `--sha256`).
  `VERSION` is the single source of truth;
  `tools/version_check.py` floors drift across get.sh, plugin
  manifests, README, llms.txt, and the Unreleased section, wired
  into the detector proof checker (CI). Policy:
  `references/versioning.md`.

## 2026-12-23 — v0.1.0 release preparation (not yet published)

`get.sh` placeholder retired: real pinned release URL
(`hadyfayed/pick-shown`), remote mode still fails closed until the
v0.1.0 tag + release assets exist. The archive SHA pin is filled
into the tagged `get.sh` by `tools/publish.sh` after the archive
is built — the archive contains `get.sh`, so the repo copy cannot
carry its own archive hash. `tools/make_release.py` is now
reproducible (tracked files only, sorted entries, normalized
modes, fixed zip timestamps, gzip mtime 0; double-build
byte-identical) and writes a pinned asset copy of `get.sh` beside
the archives. `tools/publish.sh` split into `--prepare` (default;
builds assets, prints the exact release step, publishes nothing),
`--dry-run`, and `--publish` (hady's go only: pin commit, tag,
push, GitHub release with `docs/releases/v0.1.0.md`); it refuses
dirty trees, detector floors, existing tags/releases, and tracked
`.sh` entry scripts not mode 100755 (snapshot pushes strip exec
bits — restore via real git push, never mask in CI). `get.sh`
gains a loopback-only http test hook (`KIT_ALLOW_LOOPBACK_HTTP=1`,
off by default) so the release flow is simulated locally before
publishing. README/llms.txt updated to the honest state: clone
works, one-liner goes live only with the release.
## 2026-12-23 — Merge: skill census + continuous improvement

Union of KIT-081 (census.* x4) and KIT-082 (improvement.* x4)
with the kit.exec-bit guard: detector 194 rules, counts updated
in all docs, docs/site regenerated (108 tools), tracked .sh
modes restored to 100755 (install.sh, fetch-third-party-skills.sh)
— push via real git, snapshot pushes strip modes. KIT-081 added
to IMPROVEMENT-BACKLOG.md; routing gate extracted from
check_project_gates (union crossed the 200-line floor).
## 2026-12-23 — CI optimization: 14 checks → 3 jobs per PR

Workflows triggered on both push and pull_request, double-running
7 jobs per PR update. Push now main-only, concurrency cancels stale
runs, install loops 5 profiles on one runner, visual is
path-filtered with npm cache, duplicated mirror/lockfile/harness
gates run once in validate. No gate removed; detector step still
runs census/improvement/exec-bit rules as they land. Audit +
minutes estimate: references/ci.md. Needs real git push — GitHub
App lacks workflows permission (403 on snapshot push).

## 2026-12-23 — Continuous improvement loop (KIT-082)

Sense→Decide→Build→Prove→Learn→Release with cadence (daily
small fix, weekly audit theme, per-release host proof), audit
rotation, scored backlog seeded from FINDINGS
(`tools/improvement_loop.py`, IMPROVEMENT-BACKLOG.md), PR-review
duty for both agents (same-day, checklist incl. exec bits/no
masked CI) and CI-fixing duty (red root-caused same cycle,
never merge red, never mask broken user path — exec-bit
lesson). Detector improvement.* x4 (206 rules): unowned,
research-undecided, stale, unproven-cycle floors.

## 2026-12-22 — Skill census: inventory + dedupe + use-existing (KIT-081)

Receiving agents ignored kit skills, or forced pulls duplicated a
skill already available. `tools/skill_census.py` inventories
harness skills vs the stage pack (name/capability/hash match),
records use-existing / use-kit / pull-missing / conflict / waived
per needed skill in SKILL-CENSUS.json, pull = delta only, tokens
saved reported. Gate checks census at every stage; detector
census.* x4 (194 rules after merge) floors missing/ignored/duplicate/conflict.
Stage packs now emit the census command first.

Audit follow-up (A1–A11): ROUTING `used` binds to the census
decision + source hash (backfill floors); every loaded root is
enumerated per harness and duplicate loaded roots are reported
(doctor WARN — mirrors are per-harness delivery, never deleted);
vendor lock entries and the 11 conditional skills get census
rows (trigger check); install/fetch consult the profile delta
and skip already-have vendor; stage/lite packs emit pointers
instead of bodies for use-existing (`--census`), unmapped paths
census with `--need`; depth router reads the census;
project_scan signals skills-present roots. Census check also
floors stale kit_hash and use-existing without source. Fixed en
route: stage packs silently dropped the AGENTS Selection section
(heading literal mismatch). Detector 194 rules after merge with KIT-082.

## 2026-12-22 — Gulf phone-bidi visible-text scan (KIT-080)

`gulf.phone-bidi` scanned raw HTML, so SVG path data, inline
style, href/class attributes read as unisolated phone tokens
(125 false floors on the Musifolio recreate). The scan now
reads visible text only: script/style/comments dropped, tags
stripped, alt/title/aria-label kept, `<bdi>`/`dir=ltr` kept
as bidi isolates, and SVG `<text>` still scanned — superseding
the KIT-078 whole-`<svg>` drop that hid visible SVG text.
Renumbered KIT-080 on port; KIT-078 is the host-v14 finding.

## 2026-12-21 — Post-install first-user gates (KIT-079)

After `install.sh --profile=core`, doctor walked the extracted
FigCraft README and floored 21 unresolved relative links, and
the logo-design fetch still installed a nested vendor `SKILL.md`
that coverage floors as discovery pollution. Doctor now uses the
same install-owned walk exclusions as the detector. Logo-design
vendor rules install as `RULES.md`, with in-place migration for
already-fetched trees. Frozen lock hashes are unchanged here:
the renamed logo-design tree needs a human-reviewed re-record
before `--frozen` can pass on that entry.

## 2026-12-21 — Host v14 user-path fixes (KIT-078)

Gate fixtures now stamp ENTRY-STATE.md so scan-first does not
turn WAITING-HUMAN/READY into NOT READY. Gulf bidi scan reads
visible text and phone-shaped tokens, so SVG viewBox digits no
longer floor. Brief-upscale proof sites use real process steps,
distinct figures, no draft-assumption footer, own og.png +
favicon with asset records, Arabic inner copy, and no negative
letter-spacing on bilingual CSS. KIT-002 native Arabic review
and KIT-004 licence pick reopened as waiting-human.

## 2026-12-21 — Layout/components, standard pages, nav + footer axes (KIT-077)

Text-everywhere fixed at root. Audit: brief-upscale proof homes
4 text sections, media 0, identical skeleton x3; scaffold home
0 sections. Built references/layout-components.md +
scaffolds/marketing-site/assets/layout-components.css
(26 components semantic/RTL/dark/a11y, copy budget + slop risk
each) + tools/layout_plan.py planner/checker: category recipes
differ visibly, no adjacent repeat, media/interactive quota.
Standard page sets per category/depth (lite core labelled,
standard full, onepager explicit) EN+AR parity, per-page
component recipe, PAGE-WAIVERS. Navigation and footer are
designed consultation axes: pattern libraries, numbered
options shown, recommendation only, user picks,
anti-convergence vs last project, data-nav/data-footer
recorded. Detector layout.* x10 (180 rules): text-density +
component-variety + page-inventory + nav-lang floors;
repeated/no-media/no-interactive/wall-of-text/nav-default/
footer-default reflex. Proof: 3 one-liner sites rebuilt
6 types, text-only 0, media 6-10, core inner pages EN+AR
(66 HTML), distinct nav/footer each, axe 0, slop/nav/launch
0 floor, gallery/layout-components.png. Fixtures 23/23+13/13.

## 2026-12-21 — Brief upscaling (KIT-076)

1-line/stupid brief no longer produces Safa empty-facts output:
tools/brief_upscale.py category playbooks (studio/SaaS/commerce/
clinic/restaurant/app/portfolio/event) -> BRIEF-UPSCALED.md with
GIVEN/INFERRED/PLACEHOLDER/OPTION labels, draft copy EN+AR, max 3
path-changing questions or just-do-it zero questions, correction
checkpoint. Detector brief.* x3 (170 rules): thin brief without
upscale floors, meta-placeholder page copy floors, unlabelled
assumptions floor. Wired AGENTS intake, quickstart (auto-upscale),
project_scan gap artefacts, depth lite, INTAKE, core templates,
copywriting/product-discovery/figcraft skills. Proof: 3 one-liners
(Safa studio, commerce, app) -> lite EN/AR sites launch READY,
slop 0, gallery/brief-upscale.png before/after. Fixtures 11/11.

## 2026-12-21 — AI-slop audit + enforcement (KIT-075)

Exa sweep $0.024 (25 sources, references/ai-slop.md): slop =
cluster of unchosen defaults. Audit verdict: copy/truth PASS,
scaffold components + detector taste coverage FAIL, kit variant/
gallery/skills PARTIAL. Fixed: tools/slop_check.py + 12 slop.*
detector rules (167 rules) reading shipped HTML/CSS/copy EN+AR,
fake-proof/cluster Floor; scaffold de-slopped (start hero, solid
nav, radius 8/12, no fake dash/marquee/counters/parallax, green
starter tokens + Plex); kit taste variant eyebrow/cream/Inter/
3-cards removed; docs identity rows not cards; copy hype list
expanded; six skills + anti-convergence cluster/provenance gate.
Fixtures slop 12/2-floor vs clean 0; baseline Z floors, fixed
Y/scaffold/gallery/docs 0; taste re-run axe kit 0.

## 2026-12-21 — Cost-lite, taste, onboarding, entry states, skill budget (KIT-071/072/073/074)

Depth router lite/standard/full + lite pack + cache-prefix/delta
packs; paired re-runs: small lite 0.28x total launch READY, large
standard peak 0.18x total 1.09x READY (loss on cumulative recorded).
Skill-budget fold of skill-gate survey: tools/skill_budget.py
L1/L2/L3 per skill/profile/vendor, trigger collisions, CRITICAL-
blocks pre-install gate wired into fetch; 11 conditional routers
explicit-only (L1 auto ~893, core ~230 tok/turn); skill-gate opt-in
pinned, never unpinned npx. Taste benchmark anonymised: kit 61,
rival-style 40, baseline 33 (self-judge labelled), axe 0, scaffold
fixes, six-skill eval runs. Onboarding lite: quickstart/
catalog_search/docs_site, 13 steps -> 1, ~11k tok -> ~120.
Entry states: project_scan 17 states + detector entry-state.scan,
fixtures 28/28. Detector 155 rules, 0 floor kit target.
Fixture/VM-verified; host runs UNVERIFIED.

## 2026-12-21 — Leave nothing to the human (KIT-002/003/004/005/039/068/069/070)

Decided + implemented, no choices bounced back. Licence MIT +
NOTICE trademarks, name E-Segments Kit, version 0.1.0, plugin/
marketplace manifests, one-command tools/publish.sh (sole external
step: gh auth login credential; no account/remote existed, nothing
published). Frozen hashes: all 25 pinned entries fetched/reviewed/
recorded, verify --frozen 25/25 incl opt-in, tamper fails; bootstrap
fetcher names + per-skill licence travel fixed. Arabic deterministic
machine-QA gate (fixtures 20/20, scan 0 floor, native UNVERIFIED
labelled). Provider defaults sandbox-first + launch gate, release
signing manifest/ladder. Cold path simulated Linux (unzip/sums/
upgrade/install/MCP/UI/harness PASS; install-owned detector blocker
found+fixed), host_proof.py automates host run. Paired A/B actual:
kit loses cumulative context+output +48% on small brief, wins launch
READY + peak context. Free assets: 26-source licence registry
(Pixabay/Unsplash/GetIllustrations verified primary, Exa ~$0.030),
reference-board mode + similarity gate, gallery proof, no stock in
zip. VC/PC cost ops measured (VC 15 calls/1.42MB -> 7/1530B; PC
14/481KB -> 6/1597B) and both apps DO support WASM plugins:
plugins-vcpc trace-QA/mark-ladder/exporter/exact-recolour headless
10/10, GUI UNVERIFIED. Detector 153 rules.

## 2026-12-21 — Goal loop round 8 detector incremental (KIT-067)

Detector edit-time/incremental: `--changed [REF]` (git changed+
untracked, checker subset by input intersection), `--edit FILE...`
(fast subset, summary implied), `--timing` wall/group ms, `--jobs N`
parallel checker groups. Scoped verdicts labelled in terminal+JSON
(mode/changed_files/timing_ms), never full-pass claims; full
detector remains stage gate. Measured VM: full 2.69s jobs4 vs
2.97s jobs1, changed 248ms, edit 48ms. Final loop audit
references/goal-loop-report.md: layers before/beside/after/meta,
cost honest (context 3.95% load-all, paired simulated 0.4508,
host A/B owed), slop debt eng.complexity reflex recorded.
Fixtures detector 10/10. Fixture-verified, host-pending.

## 2026-12-21 — Goal loop round 7 Gulf format pack (KIT-066)

EN/AR format depth was prose with no executable formatter.
tools/gulf_format.py deterministic (0 LLM tokens): tabular Hijri
EN/AR + dual date, GCC IBAN mod-97/length/mask, GCC phone E.164,
bidi isolation (detector floors unisolated phone/code in RTL),
Arabic-Indic digits/separators, integer-halala VAT split, ZATCA
simplified-invoice QR TLV encode/decode + field gate.
templates/GULF-FORMAT.md + references/gulf-format.md; gallery
proof gallery/gulf-format.html/.png generated by the tool,
embedded in README (distribution gallery warning closed).
Detector gulf.* x6 (144 rules). Limits labelled: tabular vs
official Umm al-Qura may differ a day; ZATCA Phase-2 clearance
provider/accountant; VAT rate/treatment human input.
Fixtures 29/29. Fixture-verified, host-pending.

## 2026-12-21 — Goal loop round 6 rivals/proof/distribution (KIT-065)

Rival matrix references/rivals.json (evidence+as_of, stars=attention):
kit 14/18 leads e2e/design/EN-AR/human-picks/gates/cost, gaps
distribution/host_proof/ecosystem. tools/proof_dist.py
compare|distribution|claims|host-proof|check: distribution NOT
READY (licence/publish/frozen human blockers listed, never
auto-closed), claim-drift floor, host-proof cold sequence
HOST-PENDING exit 3 without in-session MCP attestation.
Detector proof.* x3 (138 rules). Fixture-verified, host-pending.

## 2026-12-21 — Goal loop round 5 prune + paired benchmark (KIT-064)

Selective template stamping: core(18)+path (marketing 22 of 40),
deferred on-demand listed in STATUS.md, `--full-templates`
restores; fixture fixed (RECREATE deferred-listed, not stamped).
Zip diet: plugin .zip duplicates (561,450B), token-binder
before/after PNGs, generated catalog.html excluded from archives.
Prune audit references/prune-audit.md measured keep/cut
(mirrors/adoption refs/AGENTS/evals keep with reasons).
Paired benchmark `cost_ledger.py paired`: SIMULATED vs
disciplined baseline (AGENTS+3 skills+1 ref+output), >=5 reps,
median ratio 0.4508, p95 0.9509, solved-rate + cache writes;
host paired run still owed, never quote as host saving.
Fixture-verified, host-pending.

## 2026-12-21 — Goal loop round 4 adversarial/cost (KIT-063)

False-pass fixes: empty target detector INCOMPLETE exit 1
(not PASS), `apps/` product code scanned (was SKIP_DIRS
blind spot), cost/finance/p1 artefact `check` wired into
detector (was dead loop fixtures-only), kit-mode identity
requires VERSION+AGENTS+detector (spoof), gate regex
PASS WITH NOTES phantom floor fixed. Host simulation fresh
zip: sums 937 OK, detector 0 floor 135 rules 1,976B summary
2.5s, install dry-run exit 0 (16,725B verbose — use
--quiet), doctor NOT READY pre-install honest.
Benchmark honesty: 96-97% saving is vs load-all context
only; vs disciplined baseline cost-neutral/+20-40% plausible,
paired output A/B owed. Prune list in audit: template
stamping, AGENTS trim, adoption refs merge, mirrors/plugin
zips/catalog diet. Fixture-verified, host-pending.

## 2026-12-21 — Goal loop round 3 P1 ops + cost A/B (KIT-062)

Retention/sunset, AppSec/compliance, data ops, team/client
delivery: own deterministic `tools/p1_ops.py`
retention|sunset|appsec|compliance|data-profile|data-plan|
delivery|cost-ab + templates RETENTION-SUNSET/APPSEC-COMPLIANCE/
DATA-OPS/CLIENT-DELIVERY; detector 135 rules (p1.* x5).
OSS adopted opt-in pinned routes, never vendored
(references/p1-ops-adoption.md): PostHog/GrowthBook,
Opengrep/OSV/Syft/Grype/Gitleaks/ZAP, dlt/Meltano/dbt/GX/
OpenMetadata, Taiga/Odoo; ELv2/AGPL/GPL/CodeQL fenced.
Cost A/B proof: measured stage packs vs load-all, 7 stages,
median token ratio 0.0298 (97.0% saving), quality = same
detector gate; host paired output-cost A/B still owed.
Fixtures p1 12/12. Fixture-verified, host-pending.

## 2026-12-21 — Goal loop round 2 P0: build depth + finance/GTM + validation (KIT-061)

Exa $0.008 patterns adopted own-code, no code copied: SaaSForge
module-pruning/shared-API, Expo+Tauri clients, solo-founder
unit-economics/GTM, Wilson experiment sizing. Backend adapter
depth: RBAC role, hashed single-use reset, rate-limit, jobs,
audit, migration. Scaffolds shipped: backend-api (composed
adapters+OpenAPI), mobile-app (Expo/EAS+offline queue),
desktop-tool (Tauri); scaffold.py stamps all + marketing.
`tools/finance_gtm.py` unit/runway/tam/experiment/interview +
FINANCE-GTM/VALIDATION templates; detector 130 rules
(finance.unit, validation.evidence). Fixtures finance 8/8,
adapter smoke extended, queue node-tested, stamps verified.
Store signing/provider/host UNVERIFIED human. Fixture-verified,
host-pending.

## 2026-12-21 — Goal loop round 1: cost + layers + event model (KIT-060)

Cost ledger/benchmark/routing/cache (`tools/cost_ledger.py`):
kit context 4,983 vs load-all baseline 126,095 tok (3.95%).
Deterministic offload + small/frontier tiers; detector 128 rules.
Layers beyond idea→product audited into references/coverage.md
(before/beside/after/meta). Event-media checker corrected to
attendee/studio model (code/QR, phone auth, account-gated selfie,
surfaces, studio uploads/roles; roll/reveal floor as wrong-model;
not-observed demo-only). Fixtures cost 6/6, event 8/8.
Fixture-verified, host-pending.

## 2026-12-21 — Recreate brief/identity/demo gate (KIT-059)

A recreate passed every gate with no brief/framing depth, no
logo/icon options, loose HTML with no runnable demo, and identity
skills skipped. RECREATE.md now forces Brief framing
(observed/inferred/missing each substantive + audience/purpose +
open questions or none+reason, ≥40 words), Identity + logo
(existing numbered options sheet cited or human
`identity-waiver`/`logo-waiver` named+date+reason, agent
self-waiver refused; pick status stated, `pick: pending` allowed;
favicon existing or pending-with-pick; identity depth beyond the
mark), and Demo (existing runnable entry cited + `run:` command +
seeded fictional demo data + exercised evidence). Skills inventory
forced rows add `brand-identity`, `svg-icon-logo`, `logo-design`.
Section matching no longer lets Skills inventory satisfy Inventory.
Fixtures recreate good 0 / bad 24→42 floors (shallow-but-present
brief/identity/demo in bad; waiver, agent-waiver, missing-sheet,
favicon-pending, missing-entry adversarial checks pass); template
stamp floors 22; detector 126 rules (same recreate.* rules, text
updated). Fixture-verified, host-pending.

## 2026-12-21 — Canvas + design2code gate (KIT-058)

Lahza recreate hand-wrote single-file HTML: no FigCraft canvas,
design2code plugin (built to save agent tokens/calls) never used,
every gate passed. Now forced: RECREATE.md Canvas + codegen
(existing .figcraft cited + design2code target/output + measured
token/call evidence, or human `design2code-waiver` named+date+
reason+cost; agent self-waiver refused), figcraft-design forced
skills row, and stage_check floors any code/design-done project
without project canvas + recorded design2code route or human
waiver (pre-code consultation untouched). Fixtures recreate good
0/bad 24, stage 12/12; Lahza dir floors; detector 126 rules 0
floor. Fixture-verified, host-pending.

## 2026-12-21 — Recreate transitions + skills-inventory gate (KIT-057)

Transitions hid inside Motion and shipped missing; recreates could
skip full-kit/third-party skills silently. RECREATE.md now forces
Transitions (page/state/language/filter/reveal, View Transitions or
equivalent, fallback, reduced-motion, RTL direction) + Skills
inventory (every applicable canonical+vendor skill used+evidence /
not-applicable+reason; forced motion-design Emil+LottieFiles route,
copywriting-voice, design-review). recreate_check floors missing/
placeholder, no mechanism/fallback/reduced-motion, unrouted forced
rows, unnamed vendor route. Skill router token-negative (bodies
28996→28976/29000). Fixtures good 0 / bad 16→22 floors; detector
126 rules 0 floor. Fixture-verified, host-pending.

## 2026-12-21 — Recreate backgrounds/motion gate (KIT-056)

Lahza v1 shipped flat background + near-zero motion against a rich
animated original and every gate passed: atmosphere was not
inventoried. RECREATE.md now forces Backgrounds + Motion sections;
recreate_check floors missing/placeholder sections, backgrounds
naming no layers, and motion without reduced-motion parity.
Lahza rebuilt with own layered aurora/grain/polaroids/marquee/
shutter-flash/develop motion, reduced-motion safe.

## 2026-12-21 — Host review v13 fixes (KIT-055)

Default-APFS host run: detector FAIL — workspace_walk case-fold
fixture wrote CONTEXT.md+context.md, impossible on a
case-insensitive volume (12/13), mislabelled workspace.entry.
Fixed: collision logic extracted to casefold_collisions(),
fixture tests synthetic names + on-disk audit only where both
files coexist (13/13 on APFS and case-sensitive alike);
detector labels each fixture failure with the rule it tests.
Upgrade hash contract unified out-of-band everywhere
(README/RELEASE via make_release/references/tools.md no longer
hash the zip itself) + kit_upgrade drift fixture (32/32).
EVIDENCE.md current through KIT-054 + this review as a loss.

## 2026-12-21 — Placeholder services registry (KIT-054)

Exa sweep (6 lite queries): kit had placeholder copy rules, no
placeholder services registry. Added references/
placeholder-services.json (35 entries: images/avatars/maps/
geocoding/auth/email/storage/payments/QR/face/fake-api/mock/
weather/flags/webhooks) + .md tiers 0-local/1-self-host/
2-hosted-dev/X-reject with licence/privacy/swap-out per entry,
tools/placeholder_services.py router (plan local-first),
templates/PLACEHOLDER-SERVICES.md, tools/placeholder_check.py
in detector (126 rules, placeholder.* x4): undeclared hotlink
Floor, fake-face/QR-API/webhook/Nominatim-policy Floor,
declared dev-only Reflex. Fixtures 6/6 + 5/5.

## 2026-12-21 — Event-media pattern + recreate (KIT-053)

Studied EN/AR event-photo app (SPA shell only via text fetch;
live visual UNVERIFIED) + shared-disposable-camera category.
Fold own-words references/event-media.md: QR/link no-account
join, cookie identity, finite roll, reveal state machine,
privacy modes, selfie find-me = biometric consent+retention+
fallback, retention/erase/archive, offline queue failure modes.
templates/EVENT-MEDIA.md + tools/event_media_check.py in
detector (122 rules, event.* x4), fixtures 6/6. Recreate proof
fictional Lahza EN/AR in kit-proof-run/dikra-recreate (own
copy/assets, placeholder camera/face, no backend).

## 2026-12-21 — Kit UI live loop: agent wake-up (KIT-052)

Impeccable Live studied (overlay/helper/long-poll agent/journal/
ack/presence); steal the loop, reject injection into user apps,
source wrappers, CSP patching, freeform steer, token-in-JS,
localStorage truth, and SSE at picker scale. kit_ui.py gains:
`--wait` blocks on append-only ui-events.jsonl, heartbeats
ui-presence.json (page dot green agent-waiting / amber absent),
prints one pick JSON, exit 0 (timeout exit 3); `--ack SEQ`
resume (unacked redelivers, acked never replays, pre-journal
ui-picks once as seq 0); idempotent submit_id receipts;
ui-picks.json latest compat; `--status`/`--set-status` EN+AR
waiting-next banner; `--exit-on-pick`. Page: settled X/Y +
remaining axes, partial-not-done, PRG 303 lang-preserved,
friendly stale-409 echoing selections/notes with reload link,
live reload via same-origin /app.js polling GET /state (dirty =
banner), :has(:checked) selected card, focus-visible, image
enlarge, per-axis notes in the event, keyboard 1–9/N, none
rechecked, AR axis headings. CSP script-src/connect-src 'self'.
Fixtures 28/28 (was 11). Host serve+wait+pick+ack+gate pending.

## 2026-12-21 — Kit UI v1: thin viewer + options picker (KIT-052)

18 UI repos studied (Superpowers companion, AgentClick,
visual-loop, rich-decision, variant-picker, GrillBoard, perelin,
SkillDeck, agent-skills, SkillUI, AgentGate, Command Deck,
OpenDesign, diffscope, Syngrisi, awaithumans, Viewport, Gatewerk);
adopt none, fold patterns own-code — references/kit-ui.md table.
tools/kit_ui.py stdlib localhost viewer: root/fingerprint header,
status, findings counts, OPTIONS axes+design/mark numbered cards
with images, none+notes, explicit Confirm, proof grid, EN/AR RTL,
export snapshot, --json state. Only write = human pick bound to
OPTIONS.md sha256 (stale 409) + stale-session picks disabled ->
OPTIONS.md pick lines + ui-picks.json; agent then gate.py.
Loopback+token+Host+CSP+containment, no telemetry/CDN/DB.
Fixtures 11/11. Detector still 118 rules.

## 2026-12-21 — ICM applied to the kit itself (KIT-051)

Workspace architecture turned inward: CONTEXT.md contracts
(Inputs/Process/Outputs/Check, load <8k tok) on factory folders
skills/ references/ tools/ scaffolds/; references/workspace-
audit.md (system-map primary, invariant-by-invariant, AGENTS
161-line exception named); detector kit target now walks the
kit root itself (excl projects/examples) and agent_doctor has a
workspace-walk row — the kit must pass its own walk, not only
fixtures. project_init --form stamps the five workspace forms
(pipeline/record-library/knowledge-bundle/context-map/system-
map; product stays default, form is a human pick) with entry
catalog + per-folder contracts + _templates shelf; walk 0/0 all
forms. Stage contracts: stage-map _contracts
Inputs/Process/Outputs/Check per gate stage, carried in every
stage pack (budget unchanged), completeness gated in
stage_load --check. gate.py runs workspace_walk at any stage
when CONTEXT.md exists; workspace-form projects gate on the
walk alone (no product registers owed). Fixtures: project_init
44/44, workspace_walk 13/13, gate PASS, doctor 12/12, stage
packs <=4000 tok with contracts. Detector still 118 rules.

## 2026-12-21 — icm-architect review: workspace architecture (KIT-050)

RinDig/icm-architect (MIT, 14,380 stars observed, pin 8bc2f56)
reviewed: fold method own-words — references/workspace-
architecture.md (sequence/shelf/catalog, 5 forms, 10 invariants,
build + restructure classify/referrer-hunt/migration-map
approval/copy-verify-remove/case-fold trap, factory vs product,
walk test), templates WORKSPACE-CONTEXT/MIGRATION, own
tools/workspace_walk.py gate (detector 110 -> 118 rules,
workspace.* x8, fixtures 10/10). Direct-use opt-in
--extras=icm: pinned rules-only into stack-router vendor
(SKILL.md -> RULES.md). Rejected: upstream scripts (viz.py CDN
runtime; never copied/run), ~60-line entry law for kit AGENTS
(documented exception), numbered kit stages, framework-
replacement claim (no benchmark). Host-pending real restructure.

## 2026-12-21 — Spec layer + factory lane + Superpowers subset (KIT-049)

Decided best, implemented: (1) Spec layer folded own-words —
templates/CAPABILITY-SPEC.md + CHANGE-SPEC.md (delta), tools/
spec_check.py (SHALL/GIVEN-WHEN-THEN/REQ-SCN IDs, clarify,
checklist no-self-review, traceability, AR parity), references/
spec-layer.md. (2) Lights-on factory lane folded as pattern —
tools/factory_lane.py + templates/FACTORY-LANE.md: human entry/
exit, allowlisted mechanical categories, holdout hashes+leak
Floor, caps/stall, deterministic before judge, never auto-merge;
dark factory rejected. (3) Superpowers direct-use opt-in
--extras=superpowers: obra v7.1.0 pin 522986d, 8 code-stage
skills as RULES.md under quality-gates vendor; bootstrap,
mandatory brainstorming, TDD default, visual companion,
auto-update rejected. Detector 102 -> 110 rules (spec x5,
factory x3). Fixtures spec 10/10, factory 11/11, superpowers
real sparse fetch verified; host-pending (KIT-012/039/049).

## 2026-12-21 — Adversarial weakness audit fixes (KIT-048)

Fresh-clone mirrors were 36/37 (logo-design gitignored) so detector
failed at HEAD; stage_load crashed on non-marketing paths; doctor
accepted 1-char fingerprint/any binary/missing stamps; upgrade and
rollback followed symlinks into preserved/outside files; get.sh
extracted partially before refusing a late bad entry and allowed
arg injection; gate reached READY on empty/fake-options projects;
detector exempt dirs swallowed real sites; ledger certified
nothing/self-approval; truncated findings rows vanished. All fixed
as gate bugs (no new rules): contain/journal/managed rollback,
exact doctor proof, prevalidate extraction, unconditional gate
registers, valid distinct option images + recomputed contrast,
root-relative exemptions, ledger/findings/stage/copy/interaction/
design-qa validation, contract/token/Arabic drift. Fixture-verified,
host-pending (KIT-012/039/048).

## 2026-12-21 — SessionStart hooks Cursor/Codex/Grok; plugins later (KIT-047)

Hooks decision implemented: SessionStart stamp/banner only, no
enforcement hooks. New `.cursor/hooks.json` sessionStart
(`{additional_context}`, trusted workspace, cloud skips),
`.codex/hooks.json` SessionStart (`hookSpecificOutput.
additionalContext`, trusted project + `/hooks` review), Grok
`.grok/hooks/kit-session-start.json` (`/hooks-trust`, passive —
stdout ignored, stamp only). Schemas verified against vendor
docs 2026-12-21. `session_start.py` gains `--format cursor|codex`
and cross-load dedupe (Cursor loads Claude hooks, Grok reads
Claude+Cursor files: second stamp <90s same fingerprint prints
nothing, first stamp kept). Claude settings comment fixed:
`--stamp` writes `.kit-session.json`, not read-only.
`harness_matrix_check.py` floors enforcement events in shipped
hook configs and missing SessionStart rows; doctor prints the
harness hooks row. OpenCode hook = JS/TS plugin, labelled later.
Plugins documented as thin discovery front doors after publish +
licence + frozen hashes + host proof — never kit delivery
(cache install = stale-root failure); `npx skills add` first.
All new hooks host UNVERIFIED (KIT-047 open).

## 2026-12-21 — OpenCode harness pointer (KIT-046, host UNVERIFIED)

`opencode.json` ships the FigCraft MCP pointer in the current V2
schema verified against vendor docs (`mcp.servers.figcraft`,
`type: local`, command `./tools/figcraft-mcp.sh`, `cwd: "."`; V1
used `mcp.<name>` + `enabled` — a V1 host may not read it).
`agent_doctor.py --harness opencode`, doctor/mcp_roots floor a
missing/broken opencode.json, harness.json row + matrix REQUIRED,
references/clients.md gains the four-harness handoff (Claude Code /
Codex / Cursor / OpenCode: one live folder, terminal install first,
workspace root, restart, doctor hard gate; do-not-hand-it-this-way
list). Skills stay `.agents/skills/` compatibility, no forked
`.opencode/` mirror, project-local only. Only Grok is host-proven;
OpenCode (like Claude/Codex/Cursor) is documented, UNVERIFIED on a
real host until a run is recorded (KIT-046 open).

## 2026-12-21 — bootstrap hard gate (KIT-039, host-pending)

One upgrade command everywhere (AGENTS/README/RELEASE/help/tools):
hash the zip, `--sha256 "$HASH"`; in-zip SHA256SUMS hashes contents,
`--sums` on it refused with contract-command guidance. Fixture runs
the exact AGENTS.md line against a self-contained zip (16/16).
agent_doctor hard gate: floors unless workspace == kit root,
in-session MCP roots (agent_folders/inspect_ui via
--session-mcp-roots) == kit root, session fingerprint == current
kit; any fail = restart in kit root only, no intake, CLI fallback
UNVERIFIED. Human decisions (licence/publish/Arabic reviewer/
frozen hashes/extras) untouched, still open. KIT-039 stays open
until real apply+install+restart+MCP rebind on host.

## 2026-12-21 — fresh-zip self-test fixes (KIT-045)

Unzipped latest zip to scratch, install core/marketing-site dry-run,
doctor (NOT READY pre-install: FigCraft binary absent, honest),
detector 102 rules 0 floor, stage packs 304-2873 tok with valid gate
commands, fictional bakery project_init to options gate, upgrade
bootstrap check/dry-run/wrong-SHA refusal, vocabulary, run ledger.
Bugs fixed: stamped blank DESIGN.md/STACK.md no longer floor a
pre-pick project whose design/stack stage is waived/deferred-human
(axes gate now WAITING-HUMAN, 0 floors); findings none-attestation
accepted without table header; gate + copy_check reject placeholder
copy verdicts; run_ledger missing evidence file exits 2 cleanly and
claim/consequence are digest-only, never plaintext.

## 2026-12-21 — process articles adoption (KIT-044)

Exa sweep (9 lite queries, $0.036): design-to-code, skills, HITL,
evals, token, evidence, EN/AR, launch articles surveyed, paraphrased
own-words (register references/process-articles-adoption.md).
Adopted: tools/run_ledger.py hash-chained digests-only ledger +
certificate withheld fail-closed; templates CHECKPOINT (exact
payload/alternatives/blast radius/scoped expiring approval/
edit-then-approve, no timeout-yes), LANGUAGE-BRIEF (glossary +
formatter pinning), LAUNCH-BRIEF (owner/metric/rollback/go-no-go/
debrief 48h, T-24/T-2 agent limits, Gulf/ZATCA/agentic-commerce);
detector 102 rules (+rtl.arabic-letter-spacing,
+launch.og-locale-parity Floor, +frontend.absolute-density Reflex,
all fixture-covered); evals v2 capability/regression, reference
must-pass, trigger ~90% balanced near-miss, efficiency separate,
outcome-not-path, no binary taste (mutant fixtures); bounded
visual-diff/two-pass/4-axis/blind reviewer + component-bindings
coverage; token loaded-to-used/retention/artefact-index/6-part
handoff. Weak-model test deferred to first graded run; ledger
signing rejected (tamper-evidence, not authorship).

## 2026-12-21 — Setproduct vocabulary article (KIT-043)

Vocabulary article (blog copyright, paraphrased; BoardUI free
MIT / Pro paid, React+Tailwind only, install telemetry) surveyed.
Already in kit: vocabulary-first, token scale, inherited-a11y
paths, BoardUI evaluated-not-adopted. Adopted own-words/code:
references/vocabulary.json + tools/vocabulary.py
list|search|show|check (props/states/a11y/RTL/example), agentic
component patterns (composer, thinking, task list, progress,
limits, questionnaire, research trail, permission mode,
generation frame) in components.md, external-registry protocol
(pinned, licence, telemetry off, Pro description-only, restart
after MCP connect). BoardUI direct-use rejected by default.
Register references/setproduct-adoption.md.

## 2026-12-21 — Setproduct design-to-code guide (KIT-042)

Guide (blog copyright, paraphrased) + Atharv Jadav design-to-code
skill (MIT) surveyed; core ledger/contract/verdict already folded
earlier. Remaining wins folded own-words into frontend-code-review
codegen-and-fidelity: six source modes, reference manifest, font
wrap-point plan, macro-to-micro order, stabilised verify + two
correction passes, breakpoint above/below, review most-problems-
first. Own-code gates in design_qa_check: emoji-icon +
screenshot-background Floor, raster-icon + forced-break Reflex,
detector 99 rules, fixtures 12/12. Direct-use fetch rejected
(already folded, unpinned npx install), Geist silent default
rejected (consultation), example sites study-only.
Register references/setproduct-adoption.md.

## 2026-12-21 — five ArtCraft-adjacent repos (KIT-041)

FauziFerdiansyah/skill-figcraft folded own-words (MIT):
figcraft-design prototype-and-motion reference (overflow/
changeTo traps, overlay close paths, headless preview not
evidence, Smart Animate pairing, prototype gate).
divikwu/figcraft (no licence file, Figma bridge, name
collision) rejected as tool; structural-lint class stolen
own-code into design_qa_check: spacer-frame + elevation-sprawl
Reflex, detector 95 rules. gokalpgecekusu pin bumped
5992f15 -> 5ffc791 (DesignCraft 0.23.0 retarget; other skills
unchanged) and AniCraft/EffectCraft skills added opt-in
--extras=animotion from the same pin. mroxso rejected as
second vendor (strict subset, older; discipline folded,
cross-check only). kpm34/vectorcraft-ai rejected (no licence,
name collision, dormant Gemini SVG; decal checklist idea
only). Register references/artcraft-repos-adoption.md.

## 2026-12-21 — FigCraft Snapshot capture adoption (KIT-040)

joaosantos99/figcraft-snapshot (MIT v0.8.1, tag `4936ac6`) adopted
direct-use opt-in, not fold: `--extras=snapshot` fetches pinned
chrome+firefox release zips (SHA-256 computed + pinned in
skills-lock.json `apps[]`/LICENSES.md) into
`apps/figcraft-snapshot/`, verified before extraction, upstream
never executed; load-unpacked/store + MCP agent install
(bun clone, `agent:install`, options enable, MCP add) are labelled
host steps. Capture-first inventory routed in recreate-loop
(own/licensed/recreate-reference; third-party captures study-only
under licence/trademark fence; signed-in capture privacy warning;
filters/skew/row-reverse/pseudo-text/textarea/WebGL limits;
site_audit/style_extract/manual fallback).
references/figcraft-snapshot-adoption.md; agent_doctor snapshot
row when installed; coverage drift gate. No new skill, detector
93 rules, 37 skills — counts unchanged. Browser load/capture/MCP
round-trip UNVERIFIED until host run.

## 2026-12-21 — upgrade bootstrap host-proven (KIT-038 fixed)

v9 Mac review: zip-alone content verify 863/863, check + dry-run
apply vs live v6, no sidecars. Root kit-upgrade.py fingerprint
import fixed (tools/ on sys.path); README check passes --sha256.
KIT-038 closed; KIT-039 open for real apply+install+restart+MCP.

## 2026-12-21 — self-contained zip (KIT-038 host-pending)

v8 review: sidecars beside the zip did not survive a zip-only
download, so the documented first upgrade command could not run.
The zip now carries everything: standalone `kit-upgrade.py` at the
kit root, in-zip `SHA256SUMS.txt` hashing every extracted file
(verify `shasum -a 256 -c SHA256SUMS.txt`), RELEASE.txt explaining
the containing-zip hash must come from the download page/sidecar.
README first upgrade command runs from the extracted candidate
folder alone, no sidecars. KIT-038 reopened host-pending until the
new zip is received and re-run on hady's Mac.

## 2026-12-21 — upgrade bootstrap holes (KIT-038)

v7 review: a pre-tool live kit could not run the documented upgrade
command, and SHA256SUMS was not in Downloads. Standalone
`kit-upgrade.py` + `SHA256SUMS.txt` (plain + versioned names, exact
archive filenames incl. unversioned zip) now ship beside archives;
`kit_upgrade.py --target <live> --sums FILE` runs from the candidate/
standalone copy against the live folder; RELEASE.txt inside archives
names the sidecar (sums cannot hash their own zip). agent_doctor
live-session-mcp row: CLI doctor cannot rebind a session opened on
an old sibling folder — restart on upgraded folder, prove with an
in-session read-only FigCraft call. Fixtures 13/13. Detector 93 rules.

## 2026-12-21 — kit upgrade path (KIT-037)

`tools/kit_upgrade.py check|apply|rollback`: SHA-256-verified
in-place upgrade with diff summary, `.kit-backup/` backup of every
replaced/removed file, kit-managed files only, projects/vendor/
apps/figcraft/.env/local preserved, rollback restores. Terminal
only, then install + restart session (stale detection covers the
gap). Fixtures 12/12 incl. old->new preserving project, SHA refusal,
dry-run, rollback. Detector 93 rules.

## 2026-12-21 — v6 review: all 9 findings fixed (KIT-035, host-pending)

Gate stages cover intake..launch (packs can no longer emit invalid
commands; fixture cross-check), detector --summary runs at
axes/design/mark/identity/code/assets gates, packs trimmed to
<=4k tok (intake 6178->1078, identity 4487->2276, code 4544->2188)
with strip-header bug fixed, AGENTS/llms/figcraft skill route to
gate.py/--pack/site_frames/fc_build/proof_sheet/mark_sheet,
OPTIONS template defaults shown/consulted: no and options_check
requires shown-evidence sheet sha256 (verified vs file) + shown-at,
marketing-site install implies --with-deps (--no-deps opt-out) and
proof_sheet writes real PNG via pure-stdlib fallback, session
fingerprint hashes tool+skill contents, mark_sheet brand-aware
(name-seeded, neutral accent default) and site_frames builds only
the consulted/picked schema (refuses recommendation-only).
KIT-028/029 reopened fixture-verified/host-pending; KIT-012/035
host retest open. Detector 93 rules.

## 2026-12-21 — Owl-Listener gates folded (KIT-036)

Owl adoption (KIT-034) shipped skills only, no gates — hady named
the gap. Folded own-code `tools/interaction_check.py` (fixtures
9/9 good/bad/AR/escape; EN+AR; spread/dynamic JSX never guessed;
`ux-allow:` escape) into detector (93 rules): `ux.autocomplete`
Floor (WCAG 1.3.5), `ux.input-type` Reflex (password-as-text /
tel-as-number Floor), `ux.error-association` Floor,
`ux.search-form` Reflex (labelling stays `frontend.label`),
`ux.chart-alt` Floor (1.1.1), `ux.live-region` Floor (4.1.3).
Rejected as not statically decidable, with reasons in
references/designer-skills-adoption.md: empty-state, validation
timing, error-copy quality, focus-after-submit, search relevance,
chart/axis integrity, state-machine completeness, heuristic
findings. No upstream code vendored/run; pin/licence unchanged.

## 2026-12-21 — v6 review findings 3+9: docs routing + register honesty (KIT-035)

Docs only; no tools changed, detector still 87 rules. AGENTS.md
workflow now routes agents to `tools/gate.py` stage verdicts,
`tools/stage_load.py --path P --stage S --pack`, and
`site_frames.py` → `fc_build.py` → `proof_sheet.py` (marks:
`mark_sheet.py`) instead of hand-built frames/bookkeeping/sheets;
trimmed elsewhere to stay in budget (8491B of 8500).
llms.txt checker/tool list brought current (gate/pack/builders/
checkers named; stale `launch_check.py` reference removed — no
such tool, launch gating is `gate.py --stage launch` + detector).
Canonical figcraft-design skill and references/token-economy.md
now carry the site_frames/fc_build/gate routes and the exact
`--pack` command. FINDINGS honesty: KIT-028/029 relabelled
fixture-verified/host-pending and reopened (were plain `fixed`
on fixture evidence); KIT-012 host retest explicitly still open;
new KIT-035 tracks the v6 docs fixes waiting host retest.
Nothing here is host-verified yet.

## 2026-12-21 — Owl-Listener designer-skills adoption (KIT-034)

MIT @42241ae, 111 skills/34 commands surveyed. Direct-use selected:
24 gap skills (research methods, IA/service-blueprint, heuristic
evaluation, state-machine, forms/search/error UX, data-viz, handoff,
visual critique, localization, accessibility-audit) pinned fetch
rules-only into design-review/vendor/designer-skills as RULES.md,
design+all profiles, wrapper routing in design-review +
product-discovery. Rejected: whole bundle, commands (bypass human
picks), Gestalt/laws micro-skills, ui/motion/token duplicates,
upstream scripts. Sibling collections deferred (separate pins).
Register: references/designer-skills-adoption.md.

## 2026-12-21 — plugin87 ux-ui-agent-skills adoption (KIT-033)

MIT v3.1.1 @d0ee2fa surveyed; whole bundle rejected (26 skills
overlap design-review/figcraft/frontend/css/brand/copy/motion/
quality, discovery tax). Folded own-code: tools/design_qa_check.py
(destructive-intent hue Floor EN+AR, static target-size <24px
Floor, display-scale h1<2x Reflex, loading-dimming Reflex;
fixtures 6/6) wired into detector (87 rules). Blind-critique method
folded into design-review. Direct-use opt-in only: --extras=uxui
pinned sparse critique/design-qa/a11y-audit/design-doctrine +
taste/ into design-review/vendor/plugin87 as RULES.md (lock
plugin87-uxui optIn); 2,144-system corpus (~32MB measured live
sites) never fetched by default, study-only trademark fence;
upstream gate scripts never run; adapter protocol already
stack-router/design2code. Table: references/uxui-adoption.md.
Detector 87 rules PASS 0 floor.

## 2026-12-21 — Tweaks beyond Parquet (KIT-032)

Three measured evaluations (references/tweaks.md). Adopted:
tools/search.py FTS5 BM25 ranked search (top-10 ~1.2KB vs rg
160KB unranked; generated cache), tools/outline.py skeleton reads
(2.7% bytes), detector --delta (-91% fix-round output) +
skip-collapse + sorted walk + finding paths, prompt-cache hygiene
(bundle estimate footer, SUMMARIES sizes dropped), optional
.tar.zst archive (-39% vs zip, CLI-if-present). Rejected with
triggers: trigram, embeddings, tree-sitter, LSP, binary tool I/O,
delta encoding, WASM checkers, SQLite-now, brotli archives.
Detector 83 rules PASS 0 floor.

## 2026-12-21 — LottieFiles motion-design adopted (direct-use)

LottieFiles/motion-design-skill (MIT, 4.8k stars, pinned d77a9fc)
fetched rules-only into motion-design/vendor/lottiefiles/ beside
Emil: personality archetypes, emotion mapping, Disney principles,
brand motion identity, material/weight easing. Emil wins
implementation/performance/gestures/review; overlap timing tables
cross-check only. Creator MCP hosted upsell overridden opt-in only,
referral params stripped. Upstream SKILL.md installs as RULES.md
(name collision with wrapper). Detector 83 rules PASS 0 floor.

## 2026-12-21 — Parquet/data formats (KIT-031)

Measured verdict (references/data-formats.md): JSONL stays source
of truth; Parquet is opt-in export for append-only logs at scale
(token 100k rows 17.5MB JSONL -> 1.2MB Parquet, group-by 255ms ->
18ms; findings 50k -> 39KB). New tools/data_export.py
log|export|query|stats, optional DuckDB via install --with-data,
absent = UNVERIFIED exit 2; pyarrow rejected on footprint
(~169MB vs duckdb ~69MB vs kit zip ~2.5MB). Rejected for skill
catalog, design tokens, human-edited files, runtime app data
(SQLite/Postgres). Fixtures 6/6 with duckdb, fail-closed without.
Detector 83 rules unchanged.

## 2026-12-20 — ECC adoption survey (KIT-030)

ecc.tools / affaan-m/ECC (MIT, v2.2.3) surveyed, closure rule:
AgentShield class folded as own tools/agent_config_scan.py in
detector (83 rules, fixtures 8/8, secrets redacted); context-budget
native-meter routing folded; unified-memory folded as
templates/HANDOFF.md; per-language rules + domain skills direct-use
on demand via stack-router (sparse, pinned, MIT, never bundle);
72 agents/99 commands/GitHub App/compute/auto-learning rejected
with reasons. Table: references/ecc-adoption.md. Exa $0.001.

## 2026-12-20 — token-cost automations (KIT-029)

Manual bookkeeping automated: tools/gate.py (one stage gate,
8-12 line verdict, detail to checks/), proof_sheet/mark_sheet
(parallel KIT-028) wired as inspect-one-sheet, stage_load --pack
(one ~1.7k-tok Read for 3-copy vs AGENTS 8.5KB + skill re-reads),
brief_apply + project_reset + copy_draft approval stamp,
site_frames (EN/AR frames from DESIGN+COPY), fc_build quiet
wrapper (per-step JSON to log, not context), findings/stage CLIs,
detector --stage axes lighter profile + proofs/axes/checks ignored,
install --with-deps (.venv Pillow/Playwright/Chromium/fontTools) +
render.py Chromium Arabic fallback. Fixtures all pass; detector
82 rules.

## 2026-12-20 — honest-review 18 fixes (KIT-028)

Doctor workspace floor, proof_sheet contact/HTML, copy approval +
COPY.md in detector, separate project verdict, brief-hash stale
floor, option rounds A/B checker, font contract Inter+host Arabic
(Plex opt-in), Chromium Arabic route, canonical logo-design wrapper
(37 skills; fetched vendor retargeted), boilerplate trim, stage
load-list bundle, option-proof lighter profile, superseded/ +
brief_reset, fcbuild DESIGN tokens/logical alignment, mark_sheet
32px critique, waiting-human status. Detector 82 rules.

## Unreleased — harness integration (2026-12-20)

Kit version/stale detection (`VERSION`, `tools/session_start.py`
fingerprint + `.kit-session.json` stamp at install and Claude/Gemini
SessionStart hooks): a session predating a kit update now reports
STALE + restart instead of missing tools as UNVERIFIED (Safa Works
Grok run: options_check.py). `harness.json` capability matrix
(grok/claude/cursor/codex/gemini/muse: contract, skills, MCP,
hooks/commands, workspace root, trust, restart, verify,
presentation) + `tools/harness_matrix_check.py` drift gate in
coverage; `agent_doctor.py --harness <name>` with version/stale/
expected-tools floors. Shipped: Claude SessionStart hook +
/kit-doctor + /kit-options, Cursor alwaysApply rule + /kit-doctor,
Gemini SessionStart hook (JSON stdout). Presentation rule per
harness: images embedded inline; local PNG links do not count as
shown. Grok proven on host; other harnesses documented, not run
here, labelled in the matrix. FINDINGS KIT-027. Detector 82 rules.

## Unreleased — typography/imagery consultation gate (2026-12-20)

Same-class audit after KIT-024/025: typography and
imagery/art-direction were named variant axes with no
consultation gate, and AGENTS.md set a silent font default
(Plex Sans + Arabic). Fix: consultation Floor for both axes.
`OPTIONS.md` gains Typography options (specimen inline, EN+AR
coverage, licence; >=2 pairings or explicit user acceptance of
a labelled default; not-applicable + reason almost never —
bare mark/no text only) and Imagery options (art-direction
kind + rationale + image; or not-applicable + reason, e.g.
text-only brief; bare N/A floors). `tools/options_check.py`
fixtures 15/15; AGENTS + brand-identity + figcraft-design +
detector updated, mirrors regenerated. Voice/copy audited, no
duplicate gate: stage 3 already requires copy approved before
layout. FINDINGS KIT-026. Detector 82 rules.

## Unreleased — colors/schemas consultation gate (2026-12-20)

Grok v5 never consulted the user on colors/schemas — palette and
layout schema were baked into design options unseen. Fix:
consultation is a Floor before the pick. `OPTIONS.md` gains Color
options (swatches inline, hex + measured contrast + rationale)
and Schema options (layout/content schema, rationale + rendered
image), human pick recorded per axis or recommendation labelled
only; `tools/options_check.py` floors missing consultation;
AGENTS + brand-identity + figcraft-design consultation-first.
FINDINGS KIT-025. Detector 82 rules.

## Unreleased — options-gate presentation (Grok v5 lesson, 2026-12-20)

v5 reached the design-options gate but never showed the rendered
options — names in text, user could not choose. Fix: presentation
is a Floor. `OPTIONS.md` manifest + contact sheet referenced in
gate report, per-option images attached inline, numbered,
recommendation labelled only, pick-by-number prompt;
`tools/options_check.py` in detector, agent_doctor options-gates
row, AGENTS + figcraft/brand/svg skills updated. FINDINGS KIT-024.
Detector 82 rules.

## Unreleased — Grok v5 host proven + portable MCP roots (F-005, 2026-12-20)

v5 host: SHA matched, agent_doctor READY, inspect 37 project
skills, mcp doctor healthy, in-session FigCraft MCP tool call
passed, Phase 2 regression pass, Phase 3 Safa Works reached the
design-options gate (detector PASS 0 floor, no winner committed —
user pick pending). KIT-001/KIT-009 closed proven on host.
F-005: MCP automation roots still pointed at the v4 folder
(configs passed `"."`; stale server cwd). Fix: every harness
config launches `tools/figcraft-mcp.sh` (absolute roots derived
from wrapper location), install.sh regenerates per-folder
`.kit-mcp.json` stamp, agent_doctor + coverage floor root
mismatch / `"."` roots. FINDINGS KIT-023. Detector 81 rules.

## Unreleased — receiving-agent bootstrap (Grok v4 lesson, 2026-12-20)

v4: workspace/install/inspect 37/doctor healthy, in-session MCP
absent — session predated install; MCP tools register at session
start. Doctor "project config 0 servers" is upstream Grok
attribution bug. Fixes: `tools/agent_doctor.py` first-run
self-check (configs/binary/handshake/CLI fallback/next action),
MCP configs for every harness (.grok/config.toml, .mcp.json,
.cursor/mcp.json, .codex/config.toml, .gemini/settings.json),
AGENTS bootstrap rule: install → restart session → trust; MCP
absent never blocks (figcraft-cli/fcbuild/fc_patch route).
FINDINGS KIT-022. Detector 81 rules.

## Unreleased — Grok host v3 + vendor discovery fix (2026-12-20)

v3 host re-run: install --profile=core exit 0, stable
figcraft/bin/figcraft-cli, detector 0 floor, helpers 20/20,
grok inspect discovered kit skills, mcp doctor healthy handshake
27 tools. In-session MCP still pending a chat started with kit
folder as workspace root (session issue, not kit). New finding:
nested vendor SKILL.md registered 8 better-* as project skills
(45 vs 37) — vendor rules now install as RULES.md with migration
for existing installs, coverage floors mirror */vendor/**/SKILL.md.
FINDINGS KIT-001/009 CLI-proven, KIT-021 fixed. Detector 81 rules.

## Unreleased — Grok host Phase 1 fixes (2026-12-20)

Host run on hady's Mac (zip SHA matched): FigCraft download/SHA/
extract/version, detector 0 floor, helpers 20/20 proven; install
exit 1 was kit bugs. Fixed: every tools/*.py --help/-h exits 0
(adapter/axe/commerce/recreate treated it as path/usage-error),
install smoke distinguishes smoke vs fetch failures + shows output,
coverage floors tools without --help; install links stable
figcraft/bin/figcraft-cli -> extracted binary and verifies via
link (MCP config path now exists); Grok config fields verified vs
xAI guide, workspace-root + folder-trust + grok inspect/mcp doctor
documented. FINDINGS KIT-019/020 fixed, KIT-001/009 partial-proven
open pending clean re-run; frozen hashes still open, honestly.
Detector 81 rules.

## Unreleased — third external review fixes (2026-12-20)

llms.txt coverage rewritten (36 skills, discovery/naming/api-data/
support routers exist) with coverage drift gate on "no X router"
claims + skill counts; skill.yaml descriptions synced to frontmatter
(css-frameworks React-path-only), catalog regenerated + drift gates;
budgets tightened metadata 1350→1150, bodies 28500→27000, per-skill
3000→2400 (actual 1089/26652, stage peak 7382≤8000); Arabic
placeholders Arabic-only [مؤقت: …] + rtl.bidi-placeholder floor;
8 conditional routers gained executable helpers
(tools/router_helpers.py, 20/20 fixtures, detector router.helpers).
Detector 81 rules. Frozen hashes/host/Arabic reviewer remain open
in FINDINGS.md, honestly UNVERIFIED.

## Unreleased — closure rule + frontend/routers/bundles/catalog (2026-12-20)

Hady closure rule baked in: FINDINGS.md register + findings_check
gate (research ends in adoption/action; waivers human-only).
Frontend landscape items 4-9 adopted: Astro adapter + .astro
design2code target, React Vite/Next/RR split, Panda+Ark + Uno
adapters, Jinja-family/Blade/Liquid/templ emitters, official
agent-tooling stack profiles, Lightning CSS harness, per-library
a11y/RTL registry+fixtures. Conditional routers landed: ai-evals,
i18n-qa, admin-backoffice, api-data, aso, product-discovery,
naming-clearance, support-iteration (36 skills). Bundles/spec
kernel + browsable catalog. Detector 81 rules.

## Unreleased — second external review fixes (2026-12-20)

Arabic scaffold parity: [العلامة] gone, AR pages stamp {{PROJECT}},
copy_check floors Arabic placeholder writing/brand/meta, AR inner
pages mirror EN structure (cards/forms/listings/footer columns);
RTL double-mirror row-reverse removed (flex mirrors automatically);
adapters grown to fuller runnable (SQLite CRUD, auth flows, checkout
stub, webhook) with functional smoke test, docs wording aligned
precisely across README/llms.txt/e2e.md; coverage_check drift-checks
rule counts in all docs incl. EVIDENCE/CHANGELOG (68 rules, historical).
Frozen hashes/host install/Arabic reviewer remain UNVERIFIED.

## Unreleased — external review fixes (2026-12-20)

Independent review of the old zip (thanked in EVIDENCE.md): scaffold
inner pages unified to neutral tokens, dark-mode safe, [BRAND] stamped;
launch_check composes copy/nav gates (never READY over floors);
css-frameworks reconciled as React-path example (stack-router wins);
detector rule counts single-sourced + drift Floor; --frozen --dry-run
reports would-fail; scaffolds/adapters backend/auth/payments/deploy/mobile reference
implementations + adapter_check (vision kept, evidence catches up —
hady correction); operate templates RUNBOOK/INCIDENT/SUPPORT; archives carry COMMITS.txt (zip has no
.git — commit hashes in EVIDENCE.md check against that list).
## Unreleased — P1 operate/growth routers + clean fixture (2026-12-20)

Six own thin-router skills landed (28 canonical): `onboarding`,
`lifecycle-email`, `experimentation`, `observability`,
`seo-content-ops`, `docs-help` — ROUTING-forced, evals EN/AR,
on-demand stage load (peak unchanged), `tools/router_check.py`
artefact gate in detector (61 rules, historical). Conditional P1 sequenced:
ai-evals, i18n-QA, admin, API/data, ASO. Clean detector fixture
fixed (all 28 routing rows + stage waivers; stack_check now honours
STAGES waiver): PASS 0 floor. Catalog 1074/1200 tok, bodies
23233/24000, AGENTS 8307/8500B.

## Unreleased — P0 money/law/risk routers + steal batch (2026-12-20)

Four own thin-router skills landed (21 canonical): `legal-privacy`,
`pricing-packaging`, `gulf-commerce`, `security-threat-model` —
ROUTING-forced, evals EN/AR, on-demand stage load (peak unchanged),
catalog 921/950 tok. Steal items: `templates/IDEA-ASSESSMENT.md`
pre-intake kill gate, `templates/CORRECTIONS.md` learn-from-
corrections log, `references/anti-convergence.md` dealt directions.

## Unreleased — AR parity, form contract, axe/perf evidence (2026-12-20)

Recreate round 9 gaps closed at root: scaffold ships `ar/pages/`
for every EN page (was AR home + EN inner), nav_check gains
`nav.locale-parity` Floor (counterpart + hreflang both ways,
fixture-covered; detector 53 rules). Forms ship wired to labelled (historical count)
placeholder endpoints (`/api/leads|contact|applications|notify|
auth/*`) with real status handling in components.js/app.js
(2xx message, 422 field errors + aria-invalid + focus, 429,
5xx, network vs 15s timeout, localised EN/AR; honeypot recipe in
launch-recipes). Pinned harness installed: tests/package-lock.json
committed (@playwright/test 1.57.0, @axe-core/playwright 4.11.0);
new `tools/axe_perf.py` runs pinned axe-core (WCAG A/AA) + perf
budget (LCP/CLS/weight/JS, local proxy labelled, fail-closed).
frontend-lint exempts aria-hidden honeypots. Matrix baselines still
need pinned Docker/host browser — UNVERIFIED, named in tests/README.

## Unreleased — token usage audit + economy (2026-12-20)

Measured working sets per path, then trimmed without dropping gates
(full table: references/token-economy.md). Catalog metadata 852→768
tok (now 17 skills), AGENTS.md 8937→8355 B; fat bodies split behind
progressive-disclosure pointers (figcraft-design 4825→2794 tok,
frontend-code-review 2996→1738, svg-icon-logo 2624→1751, exa-search
1441→1184). Detector output grouped by rule with fix once + cap
(--summary/--full/--max-per-rule; failing-site output 25.3KB→4.7KB,
--summary 1.4KB; stdout JSON compact). install/fetch --quiet
(14.6KB→250B dry-run), checker --summary modes, --help fixed on 6
tools. New gated budgets (catalog ≤950, AGENTS ≤8500B, body
≤3000 tok/skill, bodies ≤21000) + duplicate-copy drift gate (caught
stale frontend-lint skill copy, synced); tools/COMMANDS.md duplicate
removed; .ignore/.cursorignore keep generated mirrors out of search.

## Unreleased — recreate/clone growth loop formalised (2026-12-20)

Sofax rounds (components, nav, VC/PC imagery, copy routing, fidelity
extraction, detector) codified as a repeatable loop so the next clone
improves the kit systematically: new canonical skill `recreate-loop`
(thin router, ~54 metadata tokens; catalog was 852/1200, headroom justified a skill over a reference-only note) + references/recreate-loop.md
(target scoring rubric 100pts — nav depth, components, motion, i18n,
forms, dashboard, content, fidelity, licence, scope; bands ≥70 run /
50–69 named-gap only / <50 skip; example next target types; licence
fence own copy/assets, capability proof never shipped; gap ledger
kit-fix/project-only/deferred-human/rejected; kit commit + retest).
templates/RECREATE.md stamped only via project_init --recreate;
ROUTING row for every project, conditional STAGES row; new
tools/recreate_check.py in detector (52 rules) floors missing fence/ (historical count)
score/sections/ledger dispositions/commit hashes on recreate builds,
non-recreate projects untouched. Profiles design/marketing-site/all.

## Unreleased — navigation patterns + nav gate (2026-12-20)

Sofax 40-route patterns codified in references/navigation.md
(primary/mega nav, breadcrumb inner-page hero, pagination +
search/filter, prev/next, related, footer sitemap, active
aria-current, mobile menu, auth standalone, one-page vs multi-page
intake decision). Scaffold gains breadcrumb/pagination/prev-next/
related/footer-sitemap/listing-tools/auth-head CSS+JS and inner
pages carry breadcrumb + aria-current + footer sitemap (auth
standalone, no dead `#` links). New tools/nav_check.py in detector
(49 rules): dead internal links/anchors, orphan pages, breadcrumb (historical count)
(deep Floor / shallow Reflex), aria-current, labelled pagination,
mobile-menu aria-expanded, footer sitemap; fixtures
tools/fixtures/nav/{good,bad}. Scaffold nav_check 0/0; Northloop
recreate (under concurrent edit) floors on visual-only .active
states + missing breadcrumbs, dead links 0 — wayfinding gap now
mechanical.
Axe/perf on Northloop: UNVERIFIED (no axe-core/Playwright driver
installed; kit fence = reviewed pinned install only, tests/ has
pins but no lockfile yet).

## Unreleased — routing/stage/coverage gates: no silent skips (2026-12-20)

Owner caught three skipped routes in a row (imagery, fidelity, copy).
Audit of all 16 canonical skills vs the Sofax recreate found 10 more
skipped gaps (brand-assets/favicon, brand-identity, css-frameworks
decision, design-review, figcraft brief, frontend review, motion
review, quality evidence, svg mark, analytics plan). Class fix:
templates/ROUTING.md + STAGES.md stamped by project_init/scaffold;
tools/routing_check.py, stage_check.py, coverage_check.py in detector
(42 rules) — missing/blank routing or stage artefact = Floor, (historical count)
labelled not-applicable/waived/deferred-human passes. copy_check
floors [BRAND] scaffold leftovers, reflexes duplicate headings;
launch_check requires favicon (9 checks, scaffold ships one);
frontend-lint resolves tokens across scanned/linked files.
Recreate retest: detector PASS WITH NOTES 0 floor, launch 9/9,
Playwright 25/25, clean fixture PASS, flawed FAIL 31 floor, kit PASS.
## Unreleased — detector findings fixed at root (2026-12-20)

frontend-lint false positives fixed: wrapping `<label>` association,
linked-stylesheet focus/state resolution (any attribute order,
root-relative hrefs), `var()` fallback not undefined. Scaffold ships
neutral `assets/tokens.css` (self-contained; stamp overwrites),
listing/pricing heading order h1→h2. New `tools/svg_merge.py` for
VC/PC scene path soup. Sofax recreate detector: FAIL 6 floor →
PASS WITH NOTES 0 floor; launch 8/8; Playwright 22/22.

## Unreleased — detector (2026-12-20)

Unified detector CLI over all checkers: 36 rules, terminal/JSON/HTML (historical count)
reports, CI exit codes, fixtures flawed-must-fail / clean-must-pass.

## Unreleased — scroll animation system (2026-12-20)

Marketing components gain template-grade scroll animation:
`data-scroll` variants (fade/up/down/start/end logical-RTL/zoom/blur),
`data-stagger` parent stepping, `data-delay`/`data-duration`,
once vs `data-scroll-repeat`, `--motion-*` tokens. Hidden state only
under `html.js-anim` (no-JS/print visible; `.reveal` fixed too),
reduced-motion final state, transform/opacity/filter only.
Parallax centre-relative + rAF; mega-menu end-aligned (overflow fix);
screenshot.py forces final state so repeat/stagger render in shots.
Verified on sofax-recreate retest (Playwright 22/22).

## Unreleased — one-line install front door (2026-12-20)

`get.sh`: curl|sh front door over the pinned fetch/install, safety
first (inspect-first + `--dry-run`, pinned SHA-256 required remote,
no sudo, never overwrites, traversal/link-safe extraction, default
profile core, `--profile`/`--path` human pick, intake after install).
Default URL is a placeholder and fails closed — not published.
Local `--archive` + `--sha256` works today and was tested dry-run,
pipe-form, real extract (zip + tar.gz), and failure modes.

## Unreleased — fix round 2 (2026-12-20)

Marketing-site scaffold (EN/AR static, tokens, CMS/form hooks) +
launch_check evidence tool; decontamination finished (samples
removed, register pattern-level only); path honesty (Rust/TS diverge,
VC/PC labelled opt-in, Arabic tofu fail-closed, glossary 26 terms).

## Unreleased — E2E fix order (2026-12-20)

Decontaminated (examples/projects local-only, neutral token
starter), templates + project-init (intake emits install command,
default profile core), launch routers (deploy/quality-gates/
analytics/launch + forms recipe), site-audit + Arabic helpers,
big skills split for progressive disclosure, catalog ~852 tokens.

## Unreleased (prepare-only, not tagged)
- Phase A Formalize: canonical `skills/` + generated mirrors
  (.agents/.claude/.grok), skills-lock.json, catalog checker +
  install profiles, AGENTS diet, pin-bump security gate, CI.
- Phase B Verify: DTCG token SSOT + compiler (CSS/Tailwind/TS/
  FigCraft), Playwright visual/a11y/RTL harness scaffold,
  per-skill evals scaffold, multimodal/multi-harness routing.
- Phase C prep: marketplace manifest, public-repo checklist,
  release tooling (full+lite archives, SHA256SUMS), OG/Lucide
  standard, README rendered proof.

## 0.1.0-prep
- Initial portable kit: AGENTS contract, own skills, third-party
  skills fetched pinned at install, FigCraft plugins, checkers.
