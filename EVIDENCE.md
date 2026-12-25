# Evidence — what was tested, what failed, what changed

Last updated: 2026-12-21. **Launch note 2026-12-25:** entries below
predate v0.2.0–v0.15.0 (Pages site, completeness/present gates,
partials/SEO/plugins, diagramming, Kit UI Mix A + pair preview,
i18n single-source, redundancy rounds, Giant pilot). Some UNVERIFIED
items below were closed by that work; the current top gaps are
HOST-001 Mac cold run of the current release, native Arabic review,
axe, VC/PC GUI/wasm, and zero external users. Refresh this file
before any public announcement (docs/launch/README.md Phase 0).

This is the kit's public-proof record: wins **and** losses, dated, each
entry traceable to a report or commit from the work itself. It is
deliberately pattern-level — no client copy, palettes, or project
answers ship here (same decontamination rule as
`skills/figcraft-design/projects-register.md`); full reports live in the
local project folders, outside the release archives. Kit commits are
cited by hash so claims can be checked against the tree.

What this file is **not**: there are no external users, stars,
testimonials, or launched client sites to report yet, and none are
implied. The kit was built and tested on one studio's real work plus
cold simulations of a fresh user, plus one same-brief with-kit/without-kit
proof run (below; n=1, limits stated). Where a check has not run, it says
UNVERIFIED — that label is never upgraded by optimism.

## Losses first (they shaped the kit most)

### 2026-12-18 — First redesign directions rejected as AI slop

- **Tested:** three visual directions for a studio site redesign,
  produced before a proper inventory/copy pass.
- **Result:** the owner rejected all three as AI slop and as reskins of
  an earlier test project; the real logo geometry had not been captured
  even though it existed as SVG. Two of the three directions were the
  same skeleton in different skins (register patterns P2/P3).
- **Changed because of it:** inventory-first and copy-first became hard
  process steps (AGENTS.md steps 1–3); the banned-defaults list and the
  anti-self-repetition check (overlap ≥2 of palette/skeleton/metaphor/
  voice vs a recent project = Floor failure) exist because of this
  rejection. The redo was built copy-first from the real logo SVG and
  passed the repetition check; it is presented, not launched, and its
  design/voice/Arabic verdicts are still the owner's to give.

### 2026-12-18 → 2026-12-20 — Broken logo ring rationalised, then fixed

- **Tested:** geometry audit of the studio's logo SVG.
- **Result:** one vertex ring in the source SVG is an open arc while the
  other five are complete rings. The first audit described this as
  construction (a notch where frame bars pass) instead of flagging it
  as a probable defect. The owner flagged it; it is a defect, and the
  live source carries the same break.
- **Changed because of it:** production banners (below) use a complete
  ring matching the other five, with a before/after proof render.
  Rule recorded: a defect in source material is reported as a defect,
  not explained away as intent. Fixing the live source logo remains
  the owner's call.

### 2026-12-20 — Product-mark round 1 rejected wholesale; unfair kills

- **Tested:** first concepts for an animal-metaphor database product
  mark (scorpion), then a 12-variant second round with finalists.
- **Result:** round 1 was rejected on metaphor, execution, and family
  language alike. A later selection audit found a second failure: some
  killed variants were stronger than the finalists they lost to, because
  refined finalists had been compared against unrefined kills and
  judging leaned too hard on the smallest size.
- **Changed because of it:** the selection rule (AGENTS.md) — generate
  volume, fair-test all strong variants at equal treatment, numbered
  options, recommendation labelled as recommendation only, the user
  picks; system treatments (frame/ring/plate) are user decisions, bare
  glyphs first. Taste gates were added to the svg-icon-logo skill
  after this failure. The replacement family system is a proposal
  awaiting the owner's picks, not an adopted identity.

### 2026-12-20 — Cobra mark: stock icons are study material, not logos

- **Tested:** 13 reference icons from a stock library (licences checked
  per icon: 3 CC BY, 10 stock-library licence), then three own-geometry
  variants in the proposed family system, render ladder 16–512px.
- **Result:** the stock licence grants no trademark rights, so a stock
  icon cannot be an ownable product logo even where use is licensed.
  Of the own variants, the side-profile read instantly at 32px; the
  front-outline was weaker and the solid-hood variant was rejected
  (face-blob risk). Animal-first vs function-glyph purity across the
  family is still an open owner decision.
- **Changed because of it:** reference-library rule in svg-icon-logo —
  study simplification/anatomy, redraw own geometry, keep the licence
  record; library artwork never ships as a mark.

## Production tests

### 2026-12-20 — Banners: generated exploration lost to deterministic vector

- **Tested:** local image-model banner exploration vs a deterministic
  vector set built from the real logo SVG (4 banners: light/dark ×
  labelled/hero, SVG + PNG + @2x, measured WCAG contrast), then six
  licence-clean vector/raster/code options (banner + OG sizes, EN + AR).
- **Result:** the image model shuffled brand colours and broke the mark
  centre, and its licence is non-commercial/research — its output
  cannot ship. The vector set is exact-geometry, exact-colour, and
  licence-clean. In the six-option set, naive SVG text broke Arabic
  shaping in one renderer; rendering Arabic through a shaping-aware
  route (RAQM) fixed it. The owner kept all six options as a set for
  different jobs. Honest limit: the image model still wins true
  photographic material (metal, glass, studio light); the vector/code
  routes approximate mood with gradient/grain/shadow.
- **Changed because of it:** raster generation is exploration-only in
  the kit's modality routing; vector/code is truth for anything
  shipped; Arabic raster type requires a shaping-aware renderer.

### 2026-12-20 — Image tracing bake-off (redraw / built-in / VTracer / VectorCraft)

Same fixtures, same metrics (foreground IoU, % pixels differing,
MAE), rendered comparisons:

| Fixture | Route | IoU | Note |
|---|---|---|---|
| Banner 1536×640 | VectorCraft Auto Color | 0.948 | all ring hexes exact |
| Banner | FigCraft built-in vectorize (best) | 0.924 | rings merged to mud/amber |
| Banner | Kit redraw plugin @1024px cap | 0.818 | palette-true by construction; cap not directly comparable |
| Banner | VTracer (host, full res) | 0.934 | close colours, none exact |
| Animal mark cell | VectorCraft Flat Logo | 0.987 | vs VTracer 0.960 |
| Cobra reference render | VectorCraft Flat Logo | 0.996 | vs VTracer 0.953 |
| Monochrome logo | FigCraft built-in | 0.955 | **built-in wins**; redraw 0.892 |

- **Losses recorded:** the kit's own redraw plugin blew the plugin
  sandbox fuel budget on every input in its first build (logo decode
  alone), and still fails on photographic/large PNGs at any cap —
  host-side tracing remains the route for photo work. VectorCraft is
  alpha, a 262 MB download, and its raw SVG is 3–4× VTracer bytes
  until simplified.
- **Changed because of it:** VectorCraft/PhotoCraft adopted as
  optional, pinned, opt-in fetches only (commit `c304b41`); VTracer
  stays the lightweight default; redraw stays in-FigCraft for
  palette-true colour work within its cap.

## Cold tests of the kit itself

### 2026-12-20 — Cold test: fresh user, brief only

- **Method:** dry-run simulation. The kit was given a studio brief and
  nothing else; prior project outputs were not inputs, only compared
  afterwards. No kit changes during the test.
- **Result:** the kit would plausibly reach credible bilingual design +
  frontend code, and would **not** reach a launched product. Ten gaps
  ranked; the biggest was contamination — the kit shipped one
  project's answers (copy, identity, tokens, samples), so a "fresh"
  run was not fresh and a public kit would ship client work to
  everyone. Others: no launch path, zero templates, install default
  contradicting the intake rule, inventory un-tooled, build
  review-heavy, Arabic a rule rather than a capability, token weight,
  harness/evals unverified, human decision cost unpriced.
- **Changed because of it:** fix order implemented in commit
  `29ca334` (decontamination, templates + project-init emitting the
  exact install command, default profile `core`, launch routers,
  site-audit and Arabic helpers, big skills split).

### 2026-12-20 — Independent retest: fixes real, verbs overstated

- **Method:** no kit changes; gates and install dry-runs executed in a
  temp copy from `git archive HEAD`; archives inspected by listing and
  content scan; cold walk from kit docs only.
- **Result:** scorecard vs the original 10 gaps — **1 closed, 8
  partial, 1 open** (build scaffold). Deterministic gates passed
  (catalog ~852/1200 tokens, mirrors in sync, token compiler, evals
  scaffold, harness config, RTL fixtures, install dry-runs incl.
  loud failure on a bogus profile). `--frozen` lockfile verification
  **failed**: 9 entries with no recorded hash. The fix report had
  overstated several claims: decontamination had removed project
  trees but not sample files or a projects-register containing a real
  project's answers; launch "routers" were ~1 KB checklists, not
  executable recipes; the site-audit tool was single-page with no
  crawl or copy extraction; one path's install note claimed stack
  skills were fetched when nothing stack-specific was fetched;
  optional apps were silently auto-included in some emitted install
  commands despite being fenced opt-in.
- **Changed because of it:** fix round 2, commits `3bd82c2` +
  `26a6295` — marketing-site scaffold + launch checker, samples
  removed and register reduced to pattern-level entries, path honesty
  (stack picks recorded, gaps labelled, optional apps labelled
  opt-in), Arabic render fail-closed on missing shaping/font
  coverage. **Fix round 2 has not yet had its own independent
  retest**; treat its claims as builder-reported until it does.

### 2026-12-20 — Comparable-kits research (market, not performance)

Web research over comparable design/process/SaaS kits found no kit
matching this combination (idea→product + human path-choice intake +
multimodal production design + launch/operate routers + EN/AR), and
identified the real risk as distribution and visible proof, not scope.
That is a research finding about the field, not evidence this kit
works; star counts of other kits are not proof of anything here. This
file exists because that research ranked proof discipline — public
evidence including losses — as the first thing to steal. Adoption
decision (recorded per the closure rule below): **adopted** — this
file, the `FINDINGS.md` register, and its gate; the distribution/
proof risk itself stays open as register rows KIT-005/KIT-012.

### 2026-12-20 — One-line install front door (local verified, remote not)

- **Built:** `get.sh` — curl|sh front door wrapping the pinned
  fetch/install. Default download URL is a placeholder
  (`<OWNER>/<REPO>`, kit not published) and the script fails closed
  against it; inspect-first and `--dry-run` are the documented
  alternatives; default profile `core`, `--path` translates the
  human's intake pick, intake still runs after install.
- **Tested locally against the real release archive:** dry-run
  (writes nothing), pipe form (`cat get.sh | sh -s -- …`), real
  extraction of zip and tar.gz with SHA-256 verified against
  SHA256SUMS, then `install.sh --dry-run` inside the extracted tree
  (exit 0). Failure modes all refused: placeholder URL, bad/missing
  checksum, unknown profile, path/profile conflict, non-empty
  `--dir`, http URL, remote without pinned hash, `../` traversal
  entry. First extraction lost executable bits (fetch scripts
  arrived non-executable, install dry-run degraded) — extractor now
  preserves file modes; retest passed.
- **Not proven:** the remote one-liner itself (no publish yet),
  macOS host run, and download-verify path against a real https
  release asset.

### 2026-12-20 — Same-brief proof run: kit vs no kit (fictional brief)

- **Method:** fictional studio brief (EN/AR marketing site, no known
  clients/metrics/contact — invent nothing), parallel single pass,
  same model family. With-kit read AGENTS/skills/scaffold; baseline
  was forbidden kit/custom skills. Fictional brief avoids leaking a
  real project's answers. Limits: n=1, coordinator wrote brief and
  criteria, agents knew their condition, no browser render available
  (visual quality UNVERIFIED both sides), Arabic not native-reviewed,
  token counts not exposed.
- **Result:** baseline was already strong — 0 invented facts, real
  RTL, good accessibility/contrast (7.53–14.89:1), leaner (4 files).
  With-kit also 0 invented facts, and won on launch completeness:
  sitemap/robots/OG/favicon (labelled placeholders), 7 placeholder
  markers per page, form that never fake-succeeds on empty endpoint
  (baseline shipped `action="#"`), named repeatable checks
  (launch_check 8/8, rtl_check, frontend-lint) and a verdict
  (READY WITH SUBSTITUTIONS). Kit cost: more files/process overhead.
- **Changed because of it:** claim narrowed honestly — in this run kit
  value was launch-readiness + repeatability, not better copy truth
  or proven better visual design. Full outputs/comparison kept with
  the project records outside release archives.

## Unverified (explicit)

Except where a bullet says PROVEN (with date/report), none of the
following has been verified on a real host yet; the kit labels them
UNVERIFIED wherever they surface. Fixture/detector passes are not a
host run:

- macOS host install + in-session MCP: PROVEN 2026-12-20 v5
  (SHA matched, agent_doctor READY, inspect 37 project skills,
  mcp doctor healthy 27 tools, in-session figcraft tool call,
  Phase 2 regression pass, Phase 3 Safa Works to design-options
  gate, detector PASS 0 floor, no winner committed). GUI app
  import still unverified (KIT-007). F-005 stale MCP roots fixed
  same day: wrapper-derived absolute roots + per-folder stamp
  (KIT-023), host re-verify on next run.
- Remote one-line install (`get.sh` default URL is a placeholder,
  fails closed; local-archive route is the tested one).
- Grok Build host discovery: PROVEN v5 (above). Other harnesses
  (Claude Code/Cursor/Codex/Gemini/OpenCode/Muse) configs shipped +
  doctor-checked, native runs unverified per clients.md.
  SessionStart hooks (Claude/Gemini/Cursor/Codex/Grok, KIT-047) and
  the OpenCode pointer (KIT-046) are fixture/document-verified,
  host-pending; real kit-upgrade apply + install + restart + MCP
  rebind on a host is pending (KIT-039; bootstrap host-proven only).
- Live third-party fetches and lockfile hashes: pins exist, but
  computed hashes are recorded only after a first reviewed fetch, so
  `install.sh --frozen` fails closed until then (23 lock entries
  today; 9 at the earlier retest).
- FigCraft GUI plugin import (plugins are built and headless-tested;
  GUI import not exercised).
- Playwright/axe harness execution and visual baselines (scaffold and
  config checks pass; the harness itself has never run; LLM-graded
  evals have not been executed).
- Arabic reviewer capability and shaping-aware render execution on
  host (glossary + reviewer checklist + fail-closed helper exist —
  Chromium route default, Pillow+RAQM fallback; no native reviewer
  has signed off Arabic output).
- Host-specific deploy recipe (deploy/launch/analytics are router
  checklists plus a launch checker; no preview→production recipe for
  a named host has been run end-to-end).
- Optional apps/extras on host (VectorCraft/PhotoCraft and the
  iconflow/deck/seamproof/uxui/snapshot/animotion extras are pinned
  opt-ins, alpha/trial grade; AniCraft/EffectCraft apps untested).
- Backend/API/data, auth/payments, mobile build/signing/store
  submission: labelled gaps, not capabilities (see `llms.txt`).

## Findings register + closure gate (2026-12-20)

Rule (hady, 2026-12-20): **no gaps left unclosed, no finding left
unfixed/unimproved/unoptimized, and research must end in an
adoption/action decision — never a research-only report.** Baked in
as a register + gate, not a slogan: `FINDINGS.md` at kit root (and
`templates/FINDINGS.md` stamped into every project) lists each
gap/finding/research result with source, severity, owner, status
(`open`/`fixed`/`improved`/`optimized`/`waived-human`), plan or
adoption decision, evidence, and date. `tools/findings_check.py`
Floors open rows without owner+plan, research rows without an
adopt/reject/defer-human/action decision, waivers without a named
human + reason + date + revisit trigger, and closures without
evidence (improved/optimized need a measured number). Fixtures
verified 2026-12-20: pass register 0 Floor; fail register fires every
closure rule. This file stays the narrative evidence; the register
is the tracked state — an item leaves "Unverified" above only when
its register row closes with evidence. Seeded state: 18 rows, 16
open (7 at floor/high, so the kit verdict is **not** READY), 2
waived-human with recorded human decisions (publish go-ahead, Qwen
licence fence). Human-blocked rows name hady as owner with a
`defer-human:` plan — deferred is tracked, never silently parked,
and never fake-closed.


## Detector as product surface (2026-12-20, steal #4)

Unified `tools/detector.py`: 12 checkers, 36-rule catalogue *(at that time; now 233 rules — coverage_check floors drift in all docs)*
(Floor/Reflex/Finish/Info), terminal + JSON + HTML report, CI exit
codes, fix guidance per finding. Tested: flawed fixture FAIL
(20 floor, exit 1), clean fixture PASS (exit 0), Sofax recreate FAIL
(6 floor incl. unlabelled controls — real findings in our own proof
site, not hidden), banner SVGs FAIL on logo-audit live-text (editable
type is deliberate there; `--skip logo-audit` with reason is the
documented route). CI validate workflow runs the detector on the kit
itself + both fixtures. Limits: orchestration only — each checker
keeps its own blind spots; harness remains config-only.

### 2026-12-20 — Routing audit: owner catches were a class, not instances

- **Tested:** all 16 canonical skills vs the Sofax recreate build.
- **Result:** 3 used, 3 not applicable, 10 silently skipped — including
  a 1.83:1 link colour and `[BRAND]` left on inner pages. Nothing in
  the kit forced routing; each catch depended on the owner noticing.
- **Changed because of it:** ROUTING.md/STAGES.md stamped per project,
  routing/stage/coverage checkers in the detector (missing/blank =
  Floor; labelled not-applicable/waived/deferred-human passes),
  favicon in launch_check, [BRAND] floor in copy_check. Recreate
  fixed and retested (detector 0 floor, launch 9/9, Playwright 25/25).
  Residual: FigCraft canvas proof for the recreate still not done.

### 2026-12-20 — Recreate loop formalised from the Sofax rounds

- **Tested:** the Sofax recreate as a process — each round's gaps
  (imagery, fidelity, copy, routing, navigation) were fixed in the
  kit and retested, detector 6 floor → 0 across rounds.
- **Result:** the improvement came from the fix-at-root + retest
  discipline, not from cloning well; ad-hoc rounds depended on the
  owner catching skips.
- **Changed because of it:** `recreate-loop` skill + reference (target
  rubric, licence fence, gap ledger), RECREATE.md artefact, and
  recreate_check gate in the detector. Next clone is scored against
  banked lessons; rehearsing them scores novelty 0. Unverified: the
  loop has not yet run end-to-end on a second target type.

## plugin87 adoption (2026-12-21, KIT-033)

Surveyed plugin87/ux-ui-agent-skills MIT v3.1.1 @d0ee2fa (26
skills ~120KB, 52 gate scripts, 2,144 measured design systems
~32MB). Whole bundle rejected on overlap/discovery tax; folded
own-code tools/design_qa_check.py (fixtures 6/6 good/bad incl.
Arabic destructive label) into detector (102 rules then, historical);
direct-use
subset opt-in --extras=uxui pinned sparse, corpus never fetched
by default (study-only trademark fence). Fetch itself UNVERIFIED
until first reviewed host fetch + hash record. Table:
references/uxui-adoption.md.

## Owl-Listener gates folded (2026-12-21, KIT-036)

Owl adoption (KIT-034) shipped 24 fetched skills, no gates — gap
hady named. Folded own-code tools/interaction_check.py (fixtures
9/9 good/bad/AR/escape) into detector (102 rules then, historical): autocomplete
Floor, input-type Reflex/Floor, error-association Floor,
search-form Reflex, chart-alt Floor, live-region Floor. Rejected
as not statically decidable: empty-state, validation timing,
focus-after-submit, search relevance, chart/axis integrity,
state-machine completeness, heuristic findings — register:
references/designer-skills-adoption.md.

## How to check these claims

- Kit history: `git log` — cited commits `c304b41`, `29ca334`,
  `3bd82c2`, `26a6295` are in this repo.
- Gates: run the checkers in `tools/` (catalog, mirrors, tokens,
  evals, harness config, RTL fixtures) and `install.sh --dry-run`;
  each labels what it does not prove.
- Archives: `tools/make_release.py` excludes `examples/` and
  `projects/`; listing an archive should show no project data. This
  file and `llms.txt` are pattern-level and ship in archives on
  purpose.
- Anything above that cannot be traced to a report or commit should
  be treated as a bug in this file — flag it and it gets corrected or
  removed, same as the overstated claims the retest caught.

## External review of the old zip (2026-12-20) — loss, thanked

An independent reviewer ran the kit and found what our gates missed:
scaffold inner pages still wore leftover clone CSS (purple pill/
gradient, unreadable on dark canvas, [BRAND] unstamped),
launch_check printed READY over copy_check floors, css-frameworks
fought the no-default-stack contract, doc rule counts drifted
(52/42/36 vs 61, historical), --frozen --dry-run exited 0 while frozen could not
pass, README vision ran ahead of the proven core, and the zip's
missing .git made cited hashes uncheckable. All fixable items fixed
same day (see CHANGELOG); root lesson: a gate that does not compose
the stricter gate is a blessing machine, and scaffold stamps must be
screenshot-tested in dark mode, not only detector-tested. Thank you —
this is exactly the review the evidence file exists to invite.

Second review of the enhanced zip confirmed first-round fixes and
caught the Arabic half: [العلامة] unstamped with copy_check blind to
Arabic placeholders, RTL brand double-mirrored by row-reverse, EN/AR
inner pages not the same site, adapters thinner than README's "ship"
wording while llms/e2e still said gap, EVIDENCE count drift outside
coverage. All fixed same day; lesson: parity is structural (same
components both locales) and gates must speak both languages.

## Spec + factory + Superpowers (2026-12-21, KIT-049)

Folded spec layer (own checker, delta specs, clarify/trace/AR
parity) and lights-on factory lane (human entry/exit, holdout,
caps, never auto-merge); Superpowers code-stage subset opt-in
pinned. Detector grew by 8 then. Fixture/demo-verified in VM;
host project run UNVERIFIED.

icm-architect (KIT-050): method folded, skill opt-in pinned
rules-only, scripts rejected (CDN viz); workspace_walk
fixtures 10/10, detector rules then, 128 now. Host restructure UNVERIFIED.

## Kit self-contracts, Kit UI, event-media, placeholder services (2026-12-21, KIT-051–054)

KIT-051: ICM applied to the kit itself — CONTEXT.md contracts on
skills/references/tools/scaffolds, detector walks the kit root
(excl. projects/examples), doctor workspace-walk row,
project_init --form five human-picked workspace forms, stage
contracts in every pack. Fixtures: project_init 44/44 (all forms
walk 0 floor/0 reflex), gate/doctor/stage pass. Host workspace
stamp+gate UNVERIFIED.

KIT-052: Kit UI — thin localhost viewer + options picker, own
stdlib code, 19 repos studied (18 + Impeccable Live), none as
dependency. Loopback + per-run token + CSP, OPTIONS
sha256-bound picks, --wait/--ack journal, presence, live reload;
files+CLI stay truth. Fixtures 28/28. Host serve+pick+gate
UNVERIFIED.

KIT-053: event-media/guest-photo class folded (join, finite
roll, reveal, privacy, selfie biometric consent+retention);
detector event.* x4, fixtures 6/6; recreate proof fictional
EN/AR, live target visual UNVERIFIED (SPA shell only).

KIT-054: placeholder services registry (35 entries, local-first
tiers, licence/privacy/swap-out) + router + detector
placeholder.* x4 (167-rule total (historical)); fixtures 6/6 + 5/5. Host
swap-out run UNVERIFIED.

## Host review of the v13 zip (2026-12-21) — loss, thanked

Independent host run on a default case-insensitive APFS Mac:
detector FAIL, 1 floor. The workspace_walk case-fold fixture
wrote CONTEXT.md + context.md, which cannot coexist on APFS —
second write overwrote the first, walker saw no collision,
fixture failed 12/13, and detector mislabelled it
workspace.entry. VM (case-sensitive) had claimed 13/13 and
detector 0 floor; that claim did not hold on the host. Same
review: upgrade hash contract split (AGENTS/kit_upgrade
out-of-band vs README/RELEASE/tools.md hash-the-zip), and this
file stale at KIT-050. All fixed same day: collision logic
tested on synthetic names (+ on-disk audit where the volume
allows both), detector labels fixture failures by the rule
tested, hash contract unified out-of-band with a drift fixture,
EVIDENCE brought current. Lesson: fixtures must not assume a
case-sensitive filesystem, and a gate that mislabels its own
failure sends the fixer to the wrong file.

KIT-056–058: Lahza recreate losses, hady-caught three times —
flat/no-motion vs rich original, transitions+skills skipped, then
hand-written HTML with no FigCraft canvas and design2code never
used. Each became a forced RECREATE.md section + checker floor
(backgrounds/motion, transitions/skills inventory, canvas+codegen
with token evidence or human waiver) plus a general stage_check
canvas/design2code gate. Lesson: a tool the kit built to save
tokens is not used because it exists; the route must floor when
skipped, waiver human-only.

KIT-059: recreate brief/identity/demo loss — passed with no
framing depth, no logo/icon options, no runnable demo, identity
skills skipped. Brief framing + Identity + logo (options sheet or
human waiver, pick pending, favicon) + Demo (entry/run/seeded
evidence) forced, identity skills forced rows; fixtures good 0 /
bad 42, detector 167-rule (historical). Host recreate run UNVERIFIED.

- KIT-062 P1 ops + cost A/B: p1_ops fixtures 12/12, measured stage-pack vs load-all median ratio 0.0298 (97.0% context saving, 7 stages); host paired output-cost A/B UNVERIFIED. Detector 167-rule (historical).

- KIT-066 Gulf format pack: gulf_format fixtures 29/29 (Hijri
  round-trip/anchor, IBAN mod-97, GCC phone, bidi isolate/error,
  VAT split exact, ZATCA QR TLV round-trip + bad-field floors,
  gallery + artefact check); gallery proof rendered Chromium
  1280x900 and visually inspected (Arabic shaped, phone bidi
  order correct). Detector 167-rule (historical). Tabular-vs-Umm-al-Qura and
  ZATCA Phase-2 provider limits labelled; host Gulf project
  UNVERIFIED.

## Four tracks + skill-budget fold (2026-12-21, KIT-071–074)

- KIT-071 cost-lite: depth_router lite/standard/full, lite pack
  (~656 tok), cache-prefix+delta packs. Paired re-runs (actual
  outputs, simulated isolation): small EN+AR landing lite total
  2,246 vs 7,999 ~tok (0.28x; 0.56x with AGENTS resident), launch
  READY vs NOT READY; large 8-page standard peak 0.18x, cumulative
  context 0.93x, total 1.09x, READY vs NOT READY. Standard loses
  cumulative total at that size — recorded, not spun
  (references/depth-router.md, paired-ab.md).
- KIT-071 skill budget (skill-gate article fold): L1 auto ~893
  tok/turn all 37 (raw ~1,120, avg ~30), core profile ~230, bodies
  ~28,995, largest figcraft-design ~2,204; 11 conditional routers
  explicit-only saving ~227 where honoured (Claude documented,
  other harnesses UNVERIFIED, raw reported); collision max 0.209,
  floor 0.45; CRITICAL-blocks fetch gate wired; skill-gate itself
  opt-in pinned 21cfc27, never unpinned npx
  (references/skill-budget.md, gallery/skill-budget.html).
- KIT-072 taste benchmark: anonymised same-brief X/Y/Z, kit 61/70,
  rival-style 40, baseline 33 (structured self-judge, author=judge,
  labelled); deterministic axe 0 kit + scaffold EN/AR, sub-44px
  targets fixed everywhere, launch 8/8 kit; scaffold/token fixes;
  eval runs six skills (benchmarks/taste/RESULTS.md).
- KIT-073 onboarding lite: quickstart/catalog_search/docs_site;
  13 steps -> 1 command, ~11,134+2,496 tok orient -> ~120 lite
  surface (references/onboarding-measurement.md, regenerated).
- KIT-074 entry states: project_scan 17-state matrix, detector
  entry-state.scan, fixtures 28/28 incl. six committed samples.
Detector 167-rule (historical). Host runs for all four tracks UNVERIFIED
(fixture/VM-verified, host-pending).

- KIT-076 brief upscale: fixtures 11/11, proof 3 one-liners lite EN/AR launch READY slop 0, detector count then 170. Host thin-brief run UNVERIFIED.

- KIT-077 layout/components/pages/nav/footer: audit text-only skeleton x3 media 0 -> proof homes 6 types, text-only 0, media 6-10, core inner pages EN+AR, distinct nav (split-top/utility-main/side-rail) + footer (giant-wordmark/commerce-service/app-download), axe 0, detector rules then 234, now 233. Host run UNVERIFIED.
- KIT-081+082 merge: census.* x4 + improvement.* x4 +
  kit.exec-bit union, detector rules then 234, now 233; census fixtures PASS,
  improvement fixtures 10/10, coverage 0 floor, AGENTS 8494/8500B.

## 2026-12-22 — dogfood voice-erasure (loss)

During Pick-Shown-on-Pick-Shown GitHub dogfood, the agent replaced the
founder/kit README voice with short slogan marketing copy
("Show options. You pick. Then ship."). That is exactly the failure
`copywriting-voice` forbids (voice erasure / slogan upgrade).

**Fix applied:** restore README from pre-dogfood commit `83994ea`
(mechanical URL fixes only). Finding F-006 in
`projects/github-presence/FINDINGS.md` (local). Kit gap: nothing
hard-stopped an agent from slogan-rewriting the kit's own README
mid-dogfood — track as process/checker follow-up, not as a win.
