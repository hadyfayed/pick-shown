# Tools reference

Run `--help` for current usage; do not guess flags. Token economy:
one batched `detector.py TARGET --summary` over running checkers
singly; full reports to `projects/<name>/checks/` via `--json=FILE`;
install/fetch `--quiet`; checker `--summary` where offered.

## Design/code gates

- `tools/design-lint.py` — Floor / Reflex / Finish over a design spec.
  Floor blocks readiness.
- `tools/repetition-check.py` — anti-self-repetition vs recent
  projects; overlap ≥2 of {palette logic, skeleton, metaphor, voice}
  is a Floor failure.
- `tools/frontend-lint.py` — deterministic frontend-code checks; run
  before `frontend-code-review` judgement, attach output. Resolves
  linked local stylesheets for focus/state rules; wrapping `<label>`
  counts as labelled; `var(--x, fallback)` is not undefined.
- `tools/stack_lint.py TARGET [--json] | --fixtures` — framework/templating hazards: raw template output Floor, licence/sunset, Astro hydration, Next boundary, legacy syntax, Alpine lane anti-patterns `alpine.*` x5 (standard build/unsafe-eval, x-html user data, unpinned CDN, missing x-cloak, toggle without aria-expanded; fixtures tools/fixtures/alpine/, kit target runs --fixtures) (physical direction owned by rtl_check rtl.physical; stack.physical retired) (references/frontend-landscape.md).
- `tools/router_check.py` — P1 router artefact gate (human/evidence/verdict) in detector.
- `tools/vocabulary.py list|search Q|show NAME|check [--fixtures]` — browse component vocabulary manifest (references/vocabulary.json: props/states/a11y/RTL/example, incl. agentic set) before inventing controls; not-found = justify hand-rolling or add entry.
- `tools/search.py "natural language query" [--top N]` — ranked FTS5 BM25 over canonical text, generated .kit-cache (hash-invalidated, never committed), rg fallback. Exact search stays `rg -l` scoped (references/tweaks.md).
- `tools/outline.py FILE...` — Python/Markdown skeleton triage reads (2.7% of tool bytes); never a skill-body substitute.
- `tools/data_export.py log|export|query|stats` — append-only JSONL logs (token/findings/eval/event) -> Parquet export + capped-TSV SQL query, optional DuckDB (`--with-data`), absent = UNVERIFIED exit 2. Parquet is export-only, never source of truth (references/data-formats.md).
- `tools/design_qa_check.py TARGET... [--json] | --fixtures` — static
  design-QA gate, own code (plugin87 class, references/uxui-adoption.md):
  destructive-intent hue Floor (delete/cancel-subscription filled
  saturated non-danger, EN+AR), static target size <24px Floor
  (WCAG 2.5.8), display scale h1<2x body Reflex, loading-borrows-
  disabled-dimming Reflex. In detector (241 rules); rendered truth
  stays axe/Playwright harness.
- `tools/interaction_check.py TARGET... [--json] | --fixtures` —
  static interaction gate, own code (Owl-Listener class,
  references/designer-skills-adoption.md): autocomplete token on
  known personal-data fields Floor (WCAG 1.3.5), wrong input type
  Reflex (password-as-text/tel-as-number Floor), unassociated
  error text Floor, search landmark/submit Reflex, chart text
  alternative Floor (1.1.1), silent loading state Floor (4.1.3).
  EN+AR, spread/dynamic JSX never guessed, `ux-allow:` escape.
  In detector; empty-state/timing/focus stay review territory.
- `tools/spec_check.py TARGET... [--json] | --fixtures` — per-capability
  spec gate, own code (spec-layer fold, references/spec-layer.md):
  specs/<cap>/spec.md SHALL + GIVEN/WHEN/THEN + REQ/SCN IDs, delta
  changes, clarify/checklist/traceability/AR-parity Floors when approved.
  In detector (241 rules).
- `tools/factory_lane.py init|check|attempt|verdict | --fixtures` —
  lights-on factory lane (references/factory-lane.md): human entry/exit,
  allowlisted mechanical categories, holdout hashes only + leak Floor,
  iteration/cost/time caps, deterministic gates before judge, never
  auto-merge. In detector.
- `tools/workspace_walk.py TARGET [--json] [--exclude NAME ...] | --fixtures` —
  folder-architecture walk test, own code (ICM fold,
  references/workspace-architecture.md): entry routing,
  CONTEXT.md contracts, links/inputs resolve, case-fold
  collisions, check.md verdicts, ~8k step load, sequence gaps,
  duplicate facts. `--exclude NAME` (repeatable) skips a subtree.
  In detector (241 rules) when contracts exist; kit target also
  walks the kit root excl projects/examples (factory contracts,
  references/workspace-audit.md), as does agent_doctor's
  workspace-walk row.
- `tools/agent_config_scan.py [ROOT]` — agent harness config security scan (secrets redacted/bypass/curl|sh floored, unpinned npx/injection reflex; ECC/AgentShield class, references/ecc-adoption.md). In detector.
- `tools/gate.py PROJECT [--stage axes|design|mark|copy|launch]` — ONE gate command: stage checkers only, detail to checks/<stage>.txt, 8-12 line verdict (READY/NOT READY/WAITING-HUMAN), refuses missing pick/copy approval. Agent default at every stop.
- `tools/brief_apply.py PROJECT --brief brief.md` — tagged brief -> INTAKE/INVENTORY/STRATEGY/PLACEHOLDERS/TONE/COPY-draft/STATUS stamps, missing=[PLACEHOLDER], never invents.
- `tools/project_reset.py PROJECT --reason R [--dry-run]` — brief change: live artefacts to superseded/<date>-<slug>/ + restamp, never deletes.
- `tools/copy_draft.py PROJECT [--approve "name date"]` — COPY.md draft from INVENTORY+TONE, copy_check, awaiting-approval stamp; approval only explicit.
- `tools/site_frames.py --design DESIGN.md --copy COPY.md --options-file projects/<name>/OPTIONS.md --out script.json` — EN/AR web+mobile frames in the consulted/picked schema only (`--schema split|stacked|single`, or `--directions` pre-lock); refuses recommendation-only/no schema; contrast computed; script never printed.
- `tools/fc_build.py SCRIPT --out file.figcraft [--export DIR] [--sheet PNG]` — quiet FigCraft wrapper: per-step JSON to log file, prints exit/nodes/paths/first failure only.
- `tools/render.py shot|arabic|check` — thin CLI over the shared screenshot.py Playwright core (route discovery/re-exec/settle shot), Arabic shaping via Chromium, fail-closed exit 2 + install command. Deps: `./install.sh --with-deps`.
- `tools/findings.py add|close|wait|list` + `tools/stage.py set|show` — register/stage table CLIs, waiting-human separate from defects, brief-hash stamped.
- `tools/stage_load.py --pack [FILE]` — one stage-pack.md Read (commands+skill+templates, boilerplate stripped) instead of AGENTS+skills+refs re-reads.
- `tools/proof_sheet.py` — harness-agnostic numbered contact sheet PNG + embedded-base64 HTML fallback + presentation checklist (references/proof-presentation.md).
- `tools/brief_reset.py` — move superseded artefacts to superseded/<date>/ with manifest, never delete.
- `tools/mark_sheet.py` — parametric mark variants SVG + 16/32/64/256 contact sheet + CRITIQUE.md before presenting.
- `tools/options_check.py PROJECT [--json] [--require] | --fixtures` — options-gate presentation: OPTIONS.md manifest, sheet + per-option rendered images exist, shown inline, numbered, recommendation labelled only, pick-by-number prompt (detector `options.presentation` Floor; Grok v5 named-not-shown lesson).
- `tools/router_helpers.py <discovery|naming|api|aso|admin|ai-evals|i18n|support> ... [--json|--fixtures]` — executable helpers for the 8 conditional routers (script/scoring/lint/triage; embedded good+bad fixtures gated in detector as router-helpers). Screen/lint only: no clearance, invented evidence, or SLA promise.
- `tools/stack_check.py` — STACK.md gate: layers decided, official source, licence, verify command; placeholder pick/evidence = Floor (in detector).
- `tools/routing_check.py` — ROUTING.md gate: every canonical skill used+evidence / not-applicable+reason / deferred-human; missing/blank = Floor (in detector). Stamped by project_init/scaffold.
- `tools/svg_merge.py FILE.svg…` — merge same-style paths into
  compound paths + drop zero-length segments (VectorCraft/PhotoCraft
  scene exports); screenshot pixel-diff after use.
- `tools/fcbuild.py` — compact FigCraft builder helper (library module,
  docstring is the guide); prefer over long raw MCP sequences.
- `tools/fc_ops.py fill|variant|components|autolayout|a11y|export|tokens|bridge FILE`
  — the eight PLUGINS.md cost-audit candidates as scripts (sandbox
  limits plugins): COPY.md/JSON content filler; variant generator
  (RTL mirror / dark recolor / width reflow); component extraction
  (repeated-subtree report + convert to component+instances);
  auto-layout fixer (strict gap inference, `--normalize` opt-in);
  a11y fixer (nearest passing colour, 44pt targets); export batch
  (frames x scales x formats + contact sheet + screenshot diff);
  DESIGN.md <-> variables token sync; placeholder ->
  VectorCraft/PhotoCraft bridge manifest. One CLI call per op
  (variant/components two), report-only modes where fixing is
  judgement. Verified evidence + limits: figcraft-plugins/PLUGINS.md
  "Built 2026-12-20".
- `tools/fc_patch.py outline|find|census|patch FILE` — compact inspect
  (depth-1 outline 302B vs 365KB document.json on the 615-node recreate)
  + patch existing files (replace-text/recolor/set/delete) as ONE CLI
  call instead of rebuilding; never in-place without `--in-place`.
- `skills/figcraft-design/COMMANDS.md` — FigCraft cheatsheet (single
  canonical copy; grep it, never dump full `commands --json`).
- `figcraft-plugins/` — optional accelerators; read its PLUGINS.md
  first. Gates still apply to anything they produce.

## Kit formalization (Phase A)

- `tools/generate_mirrors.py [--check]` — canonical `skills/` →
  `.agents/skills`, `.claude/skills`, `.grok/skills`. Preserves fetched
  `vendor/` + `logo-design/`. Idempotent; `--check` is the CI drift gate.
- `tools/skill_guard.py [--check]` — single-source standalone guard +
  declared `allowed-tools` on every core skill (registry lone-file
  installs point at the full kit). Run before generate_mirrors; --check in catalog gate.
- `tools/skill_catalog_check.py [--fixtures] [--summary]` — spec/
  composition: triggers + negative triggers, body <500 lines and
  ≤3000 tok/skill (split references), catalog/AGENTS budgets, mirror
  sync, duplicate-copy drift, lock pin drift, relative links.
- `tools/skills_lock.py` — `verify [--frozen]`, `record`,
  `check-updates` (read-only, diff links), `profile-includes`.
  See [pin-bump-review.md](pin-bump-review.md).
- `tools/pin_bump_scan.py [--strict] [paths…]` — report-only scan of
  fetched trees (pipe-to-shell, credential access, injection phrases,
  hooks/MCP, dynamic exec). Signals, not verdicts.
- `tools/fetch-third-party-skills.sh [--dry-run] [--profile=NAME]
  [--frameworks=…] [--frozen]` — pinned rules-only fetches into every
  mirror's `vendor/`. Never executes upstream code.
- `tools/fetch-logo-design-skill.sh [--dry-run] [--profile=NAME]
  [--frozen]` — kaankiziltug logo-design into every mirror.
  Library logos are trademark study-only.

## Install profiles

`profiles.json`: `core` default (never all-on), `design`, `marketing`,
`marketing-site`, `motion`, `launch`, `all` explicit opt-in. Profiles
select fetches + catalog accounting; canonical skills always ship.
`./install.sh --quiet` / `KIT_QUIET=1`: summary+warnings only.

## Verify layer (Phase B)

- `tools/tokens_compile.py [--check|--fixtures]` — DTCG 2025.10
  validation + compile `tokens/` → CSS vars, Tailwind v4 `@theme`,
  TS, FigCraft variables manifest. Own code, stdlib only.
- `tools/harness_check.py` — Playwright harness config/matrix/pins/
  fixture/contrast validation without installing Playwright/axe.
- `tools/rtl_check.py [paths] [--fixtures]` — physical-direction
  utility ban (logical properties only; `rtl-allow: <reason>` escape)
  + bidi placeholder floor + Arabic letter-spacing floor (tracking
  breaks letter joining).
- `tools/evals_check.py [--fixtures] [--summary]` — evals gate: 20
  trigger queries/skill (EN/AR, balanced near-miss, ~90% target),
  capability+regression suites, reference must-pass, efficiency
  separate, outcome-not-path, no binary taste (mutant fixtures).
  LLM-graded runs not executed.
- `tools/run_ledger.py append|verify|certificate LEDGER.jsonl
  [--fixtures]` — hash-chained evidence ledger, digests only;
  certificate withheld fail-closed (tamper/missing evidence/open
  checkpoint/expired approval). Register:
  references/process-articles-adoption.md.
- `tests/` — Playwright visual + axe a11y + RTL specs, 12-project
  EN/AR×theme×viewport matrix; execution pinned-env only, see
  tests/README.md for UNVERIFIED status + first-run procedure.


- `templates/` + `tools/project_init.py` — project scaffold; intake emits install command.
- `tools/project_scan.py PATH|--url URL [--write|--check|--reference|--fixtures]` — existing-project entry-state scan+router: partial-state matrix (design-no-code, code-no-content, backend-only, stale site, messy handover…), reuse-vs-redo, entry stage, skipped-stage evidence, depth, first artefact; ENTRY-STATE.md, never overwrite (references/entry-states.md; detector `entry-state.scan`).
- `tools/site_audit.py` — site inventory extractor.
- `tools/style_extract.py URL|FILE [--width] [--out] [--shot]` — measured computed-style extraction (type/colours/radii/shadows/section proportions) for fidelity work; match system, never copy assets/text.
- `tools/visual_diff.py REF OURS [--out] [--width]` — side-by-side sheet + pixel-diff metrics.
- `tools/visual_qa.py compare|compile|heal|proof|contrast|selftest` — local acceptance QA: perceptual (YIQ, AA-tolerant) screenshot diff with boxed changed regions, ignore regions (clocks/ads), diff-% budget + large-block fail; declarative journey JSON/YAML → Playwright `.spec.ts` with semantic locators; broken-selector healing ranked by unique testid/role/label (uncertain marked, never guessed); Playwright trace.zip/HAR root-cause (4xx/5xx, page/console errors, secrets masked) → `ACCEPTANCE.md`; `contrast IMAGE --fg #rrggbb [--region x,y,w,h]` measures a text colour against the actual rendered background pixels (photo/gradient hero), verdict on the low percentile (default p5, floor 4.5:1) — token-pair contrast cannot see a bright corner swallowing white text. 100% local, no uploads; compare/contrast need Pillow (UNVERIFIED exit 2 if absent). `tools/arabic_render.py` — shaping-safe Arabic render (fail-closed).
- `examples/`, `projects/` — local-only, gitignored, never archived.

## Unknown-unknowns gates (2026-12-20)

- `tools/detector.py TARGET [--summary|--full|--delta PREV_JSON|--max-per-rule N|
  --json[=FILE]|--html|--strict|--rules [--summary]]` — one CLI over
  every checker; Floor exit 1. Default groups by rule, fix once, caps
  5/rule; `--summary` counts only (agent default); `--json=FILE` full
  report to disk (stdout JSON is compact). Incremental:
  `--changed [REF]` git changed+untracked checker subset,
  `--edit FILE...` edit-time fast subset, `--timing` wall/group ms,
  `--jobs N` parallel groups; scoped verdict labelled, full run is
  the gate (references/goal-loop-report.md).
- `tools/copy_check.py` — placeholder writing Floor, cadence Reflex
  (in detector). `tools/launch_check.py SITE [--fixtures]` — OG/hreflang/sitemap/
  robots/AR/form evidence + og:locale/hreflang parity floor. `tools/routing_check.py` — ROUTING.md gate.
- `tools/launch_assets.py [--check]` — launch images (social preview
  1280×640, Product Hunt gallery 1270×760×3 + 240×240 thumbnail)
  generated from derived version/counts; --check floors stale images.
  Plan/copy/channels: docs/launch/ (prepare-only, human approves posts).
- `tools/nav_check.py SITE [--json|--fixtures]` — navigation gate:
  dead internal links/anchors, orphan pages (nav/footer/sitemap
  reachability), breadcrumb, aria-current active state, labelled
  pagination/prev-next, mobile-menu aria-expanded, footer sitemap,
  EN/AR locale parity + hreflang (in detector; patterns
  references/navigation.md, references/arabic.md).
- `tools/axe_perf.py SITE [PAGE ...] [--json=FILE] [--budget k=v,...]`
  — axe (pinned tests/ install, WCAG 2 A/AA) + perf budget
  (LCP/CLS/weight/JS, local proxy labelled) over a static site;
  exit 2 UNVERIFIED when harness/browser missing, never a silent pass.
- `tools/recreate_check.py TARGET [--json|--fixtures]` — recreate-loop
  gate: triggered by RECREATE.md or `recreate-loop` routed used;
  licence fence, target score, loop sections incl. skills inventory
  (forced motion-design Emil/Lottie + copywriting-voice + design-review
  + figcraft-design used/N/A) + transitions (mechanism/fallback/
  reduced-motion) + canvas/codegen (existing .figcraft + design2code
  target/output/token evidence, or human waiver), gap
  ledger + kit hashes, detector retest (in detector).
- `tools/stage_check.py TARGET` — skipped-stage detector: stage
  artefacts present or STAGES.md waiver, else Floor; code/design-done
  also floors without *.figcraft canvas + `design2code: used …` route
  or human `design2code-waiver:` in STAGES.md (in detector).
- `tools/stage_load.py --path P [--stage S] [--check]` — stage-scoped
  load list from `stage-map.json` + token budgets; reference summaries
  in `references/SUMMARIES.md` (drill to full ref on need, log it).
- `tools/findings_check.py [TARGET] [--json|--summary|--fixtures]` —
  closure gate over `FINDINGS.md` (kit root + per project, stamped
  from templates/FINDINGS.md): open findings need owner+plan,
  research findings an adopt/reject/defer-human/action decision,
  waived-human a named human+reason+date+revisit trigger, closures
  evidence (improved/optimized a measured number); missing/empty/
  placeholder register = Floor. `--summary` counts statuses + open
  floor/high (blocks READY).
- `tools/improvement_loop.py seed|add|rank|next|stale|report|check`
  — continuous-improvement backlog (IMPROVEMENT-BACKLOG.md seeded
  from FINDINGS open rows, score impact×evidence/cost), cycle
  reports (daily-fix/weekly-audit/pr-review/ci-fix/release),
  stale/research-undecided/unproven-cycle floors; in detector
  improvement.* (241 rules). Reference:
  references/continuous-improvement.md.
- `tools/coverage_check.py` — kit self-check: every skill routed/
  profiled/eval'd, every stage owned or GAP-labelled, every tool
  documented here, stage templates present, every app
  (FigCraft/VectorCraft/PhotoCraft, pinned version + fetch route)
  documented in README/AGENTS/install help/INTAKE template.
- `tools/scaffold.py` — stamp marketing-site scaffold (+ROUTING.md).
  `tools/screenshot.py` — Playwright shots, fail-closed, pixel-diff.
  `tools/agent_doctor.py` — receiving-agent bootstrap self-check:
  HARD GATE: workspace == kit root, in-session MCP roots (via
  `--session-mcp-roots`, from agent_folders/inspect_ui) == kit
  root, session fingerprint == current kit — any fail floors,
  only next step restart in kit root, no intake. CLI handshake
  alone proves binary, not live session; CLI fallback UNVERIFIED.
  `tools/figcraft-mcp.sh` — MCP launcher every harness config points
  at: derives absolute automation roots from its own location
  (never `"."` — F-005 stale-folder roots), `FIGCRAFT_CLI` override.
  `tools/mcp_roots.py` — floors `"."` roots / non-wrapper configs /
  stamp-folder mismatch; `--write` regenerates the per-folder
  `.kit-mcp.json` stamp (install.sh runs it every install).
  Absent stamp: coverage/detector note/skip pre-install (fresh
  clone/CI passes), doctor/default floors it; symlinked or
  mismatched stamp floors everywhere.
  `tools/kit_upgrade.py` — `python3 kit-upgrade.py apply --archive ZIP --sha256 <out-of-band-hash> --target <live>`
  — the one upgrade command (AGENTS/README/RELEASE identical;
  hash out-of-band only — hashing the zip itself proves nothing):
  SHA verify, diff, backup `.kit-backup/`, managed files only,
  preserves projects/vendor/apps/figcraft/.env/local, rollback;
  then install + restart. Zip is self-contained: root
  `kit-upgrade.py` + in-zip `SHA256SUMS.txt` hashing extracted
  contents (NOT the zip — `--sums` only for a sidecar listing the
  archive itself).
  `tools/session_start.py` — kit VERSION/fingerprint + stale-session
  stamp/check (SessionStart hooks + install stamp; STALE = restart).
  `tools/harness_matrix_check.py` — harness.json vs shipped
  configs/hooks/commands drift gate (in coverage_check).
  `tools/browser_check.py [--fixtures]` — tiered browser checks, wired into detector as checker `browser` (tier-0 INFO; floors stay seo/launch/frontend) (tier 0 stdlib DOM
  summary 0 MB; tier 1 agent-browser CLI snapshot/click/shot opt-in;
  tier 2 Playwright axe/perf gates; references/browser-harness.md).
  `tools/placeholder_image.py` — labelled placeholder SVG (pre-direction
  only; VC/PC cover real imagery). `tools/make_release.py` — reproducible archives
  (tracked files only, deterministic zip/tar) + SHA256SUMS +
  pinned asset `get.sh` copy. `tools/fetch-artcraft-apps.sh` — pinned VectorCraft/
  PhotoCraft opt-in fetch, checksum-verified.

- `tools/kit_ui.py PROJECT` — thin localhost viewer + options
  picker + live loop (stdlib, loopback+token+CSP, EN/AR RTL;
  references/kit-ui.md 19-repo study incl. Impeccable Live).
  Renders status/findings/OPTIONS cards/proof from files; only
  browser write is a human Confirm pick bound to OPTIONS.md
  sha256 (friendly stale 409 echoing selections, stale session
  disabled, PRG 303) -> OPTIONS.md pick lines + append-only
  ui-events.jsonl (idempotent submit) + ui-picks.json latest.
  Agent flow: serve (background, or `--exit-on-pick`) -> `--wait
  [--timeout N]` blocks, heartbeats presence (page dot green/
  amber), prints one pick JSON, exit 0 (timeout exit 3) ->
  `--ack SEQ` -> gate.py -> `--set-status working|done`
  EN+AR banner. `--status`/`--json` state, `--export` read-only
  snapshot, `--fixtures` self-test; page live-reloads via
  same-origin /app.js polling /state.
- `tools/kit_ui_mcp.py [--fixtures]` — MCP wrapper over Kit UI
  (stdlib stdio JSON-RPC): present_options/present_pair block for
  the human pick on the same journal/ack machinery, pick_status
  non-blocking read, ack_pick resume; declared as `kit-ui` in
  every harness config (references/kit-ui.md).
- `tools/engineering_check.py TARGET [--json]` — library-first/N+1/
  complexity/dependency-pinning gate (in detector; principles
  references/engineering-principles.md). `tools/stack_check.py` —
  STACK.md layers gate (in detector).
- `tools/adapter_check.py` — backend/auth/payments/deploy/mobile adapter contract gate (in detector).
- `tools/bundle_check.py [--project DIR --bundle ID] [--fixtures]
  [--summary] [--json]` — path-bundle composition gate over
  `bundles.json` (every skill bundled, conditional routers never
  always-on, artefacts known, kernel/memlog templates complete,
  references/bundles.md in sync); project mode gates SPEC-KERNEL
  sections + MEMLOG + bundle artefacts present-or-waived.
- `tools/catalog.py [--out DIR] [--check] [--summary]` — browsable
  skill catalog generator: `catalog/catalog.html` (search/filter),
  `catalog.md`, `catalog.json` from skills/*/skill.yaml +
  frontmatter fallback, profiles, bundles, evals; `--check` is the
  drift gate. Doc: references/catalog.md.

- `tools/agent_tooling_check.py [--json]` — official agent-tooling
  pins/licences gate (in detector). `tools/component_a11y_check.py
  [--json]` — per-library a11y/RTL registry+fixtures gate (in
  detector; live render UNVERIFIED). `tools/template_render_check.py`
  — template golden escaping renders (in detector).
  `tools/lightning_css_check.py [--fetch] [--fixtures] [files]` —
  pinned Lightning CSS harness, absent = UNVERIFIED exit 2.
  `tools/commerce_check.py <site> [--json|--fixtures]` — Saudi
  bilingual storefront gate (references/commerce.md).

- `tools/event_media_check.py PATH` — attendee/studio manifest
  gate (code/QR join, phone auth, account-gated selfie matching,
  surfaces, studio uploads/roles; references/event-media.md).
  In detector (241 rules) when EVENT-MEDIA.md exists.
- `tools/cost_ledger.py benchmark|route|record|report|cache-key`
  — cost benchmark vs load-all baseline, deterministic/small/
  frontier routing, cache keys, ledger ratio (references/
  cost-model.md). In detector (241 rules).

- `tools/placeholder_services.py list|search|show|plan CAT` —
  placeholder-services registry router (35 entries, local-first
  tiers, licence/privacy/swap; references/placeholder-services.md
  + .json). `tools/placeholder_check.py PATH` — undeclared
  placeholder hotlink / privacy-reject gate. In detector
  (241 rules); kit target runs fixtures.

- `tools/site_data.py [--check|--fixtures]` — derived site data: pulled-in skills first-class EN/AR from skills-lock.json, counts/version refreshed, stale floors via detector truth.derived.
- `tools/present_check.py SITE|--fixtures` — before-present gate: story-first home, motion-or-waiver (dead keyframes floor), picked-design fidelity, reference comparison, PRESENT.md completeness checklist. Detector present.* x5 (241 rules); references/present-gate.md.
- `tools/p1_ops.py retention|sunset|appsec|compliance|data-profile|data-plan|delivery|cost-ab` — P1 ops deterministic: cohort D1/D7/D30 + sunset plan, secrets/dangerous/SBOM scan + compliance evidence expiry, data profile/migration rollback, SOW/sign-off/invoice VAT math, paired cost A/B (`--kit` measured stage packs). OSS opt-in routes in references/p1-ops-adoption.md. In detector (241 rules); kit target runs fixtures.
- `tools/finance_gtm.py unit|runway|tam|experiment|interview` — deterministic unit economics (LTV:CAC/payback/max-CAC), runway downside, bottom-up TAM/SOM, Wilson experiment sizing/verdict, interview synthesis counts. In detector (241 rules); kit target runs fixtures.
- `tools/gulf_format.py hijri|gregorian|iban|phone|bidi|vat|zatca-qr|zatca-check|gallery|check` — Gulf format pack deterministic: tabular Hijri EN/AR, GCC IBAN mod-97/mask, GCC phone E.164, bidi isolation, integer-halala VAT split, ZATCA simplified QR TLV + field gate, gallery proof (references/gulf-format.md, gallery/gulf-format.html). In detector (241 rules); kit target runs fixtures.
- `tools/proof_dist.py compare|distribution|claims|host-proof|check` — rival matrix evidence-backed (references/rivals.json), distribution blockers human-listed, doc claim-drift floor, one-command host proof HOST-PENDING exit3 without in-session MCP attestation (references/proof-distribution.md). In detector (241 rules); kit target fixtures+claims.

| `tools/arabic_qa.py` | Deterministic Arabic machine-QA (not native review): placeholder/bidi/letter-spacing/glossary/numeral/date/phone/IBAN floors, render fail-closed | `python3 tools/arabic_qa.py [paths] [--render] [--fixtures]` |
| `tools/provider_check.py` | Provider defaults gate: sandbox/mock vs live, env-only secrets, launch floors mock/UNVERIFIED | `python3 tools/provider_check.py templates/PROVIDERS.md [--launch] [--fixtures]` |
| `tools/release_sign.py` | Release checksum manifest + verify, signer ladder minisign>cosign>HMAC, no key in repo | `python3 tools/release_sign.py manifest|verify|check-tools [--fixtures]` |
| `tools/free_assets.py` | Free-assets registry router: licence-safe recommend, per-asset manifest, reference-board mode, similarity gate | `python3 tools/free_assets.py list|search|recommend|manifest|check [--fixtures]` |
| `tools/host_proof.py` | Automated cold-path host proof: unzip/sums/upgrade/install/MCP/UI/harness parse, HOST-PENDING exit 3 without in-session attestation | `python3 tools/host_proof.py --cold|--root . [--fixtures]` |
| `tools/version_check.py` | VERSION single-source drift floor: get.sh/manifests/README/llms/CHANGELOG Unreleased (references/versioning.md; in detector proof checker) | `python3 tools/version_check.py [--fixtures]` |
| `tools/publish.sh` | Release: `--prepare` (default, builds assets, prints exact step) / `--publish` (hady's go: pin get.sh, tag, push, gh release) / `--dry-run`; exec-bit + detector + dirty-tree guards | `sh tools/publish.sh --prepare` |
| `tools/artcraft_decide.py` | VC/PC optional agent-decision: job->app/fallback/fetch/ROUTING | `python3 tools/artcraft_decide.py JOB [--json]` |
| `tools/entry_flows_check.py` | Entry points/flows registry+diagram gate | `python3 tools/entry_flows_check.py [--fixtures]` |
| `tools/page_design_check.py` | Page archetype variety gate | `python3 tools/page_design_check.py [docs] \| --fixtures` |
| `tools/overflow_check.py` | Overflow gate: long strings wrap in-column | `python3 tools/overflow_check.py [docs] \| --fixtures` |
| `tools/vc_ops.py` | VectorCraft cost ops: census/palette/trace preset matrix/export+favicon/mark ladder/IoU diff/commands cheatsheet, cache+manifest | `python3 tools/vc_ops.py <cmd> [--fixtures]` |
| `tools/pc_ops.py` | PhotoCraft cost ops: census/exact recolour/composite OG/fit/export/pixel-diff/contact sheet, cache+manifest | `python3 tools/pc_ops.py <cmd> [--fixtures]` |
| `plugins-vcpc/` | VC WASM trace-QA/mark-ladder/exporter + PC WASM exact-recolour, headless-tested 10/10, GUI UNVERIFIED | `plugins-vcpc/README.md` |
| `tools/depth_router.py` | Adaptive depth lite/standard/full by size+risk; lite one pack, standard cache-prefix+deltas, full every gate (references/depth-router.md) | `python3 tools/depth_router.py route --pages N --languages N [--risk a,b] [--fixtures]` |
| `tools/quickstart.py` | One-command doctor->intake->first artefact, lite surface, doctor verdict verbatim (references/onboarding-lite.md) | `python3 tools/quickstart.py [--yes --name X --idea Y --path P] [--fixtures]` |
| `tools/catalog_search.py` | Find skill/tool/reference by need, lite top-5 (complements search.py full-text) | `python3 tools/catalog_search.py "<need>" [--all] [--fixtures]` |
| `tools/public_identity_check.py` | Fail closed if public identity files still use the old kit name (E-Segments / esegments-design-kit); PASS only when Pick Shown strings are present | `python3 tools/public_identity_check.py` |
| `tools/docs_site.py` | Branded catalog under `docs/site/` (+ `ar/`); copies `gallery/` into `docs/site/assets/gallery/` for Pages; `--check`/`--fixtures` | `python3 tools/docs_site.py [--check] [--fixtures]` |
| `tools/redundancy_check.py` | Exact-duplicate (>=2KB) + srcset width-truth gate; intentional copies allowlisted with reasons (mirrors generated, served-tree, snapshots, licence); detector redundancy.* (241 rules) | `python3 tools/redundancy_check.py [ROOT] \| --fixtures \| --report` |
| `tools/pages_crawl.py` | Serve `docs/` under simulated `/pick-shown/` subpath; crawl every internal href/src; assert 200 + no escape + PNG/SVG headers | `python3 tools/pages_crawl.py` |
| `tools/onboarding_measure.py` | Steps/tokens/time to first value before vs after (references/onboarding-measurement.md) | `python3 tools/onboarding_measure.py [--write references/onboarding-measurement.md]` |
| `tools/release_freshness.py` | Release ships what site claims: docs/releases/v<VERSION>.md derived counts + Unreleased <=8 or release owed; detector release.freshness (241 rules) | `python3 tools/release_freshness.py [ROOT] \| --fixtures` |
| `tools/completeness_check.py` | Present gate manifest axes pass+evidence/human-waived; detector complete.* (241 rules) | `python3 tools/completeness_check.py PROJECT \| --fixtures` |
| `tools/skill_census.py` | Skill census before pulling: all loaded roots (project/kit mirrors/global/`--have`, per-harness) vs stage pack, name/capability/hash match, decision use-existing/use-kit/pull-missing/conflict/waived, duplicate-root + vendor (pin/hash) + conditional rows, profile delta, pull=delta, tokens saved; ROUTING used binds to census hash; detector census.* (241 rules) | `python3 tools/skill_census.py PROJECT --stage S [--harness H] [--trigger X] [--profile=P] [--have DIR] [--write\|--check] \| --fixtures` |
| `tools/skill_budget.py` | L1/L2/L3 skill budget per skill/profile/vendor, trigger collisions, CRITICAL-blocks pre-install security gate (references/skill-budget.md); detector skill.budget (241 rules) | `python3 tools/skill_budget.py [--check|--prune|--gate DIR|--scan DIR|--fixtures]` |
| `tools/slop_check.py` | AI-slop cluster checker shipped HTML/CSS/copy EN+AR; fake-proof/cluster Floor, rest Reflex, slop-allow reason (references/ai-slop.md); detector slop.* (241 rules) | `python3 tools/slop_check.py [--json] FILE... \| --fixtures` |

| `tools/brief_upscale.py` | 1-line brief -> rich labelled brief (GIVEN/INFERRED/PLACEHOLDER/OPTION), category playbooks, max-3 questions/just-do-it, proof sites (references/brief-upscale.md); detector brief.* (241 rules) | `python3 tools/brief_upscale.py upscale "<brief>" [--just-do-it] \| check PROJECT \| proof OUT \| --fixtures` |

- `tools/layout_plan.py components|plan|pages|nav|footer|audit|check` — layout/component planner + checker: 26-component registry (when/shape/copy-budget/slop-risk), category recipes, standard page inventory per category/depth EN+AR, nav + footer pattern planners (consultation axes, anti-convergence), shipped-HTML audit. In detector (241 rules) layout.*; kit target fixtures.

- `tools/build_site.py [--check|--fixtures]` — partials templating engine: docs/_partials (head/nav/footer/scripts/logo) + body-only docs/_src pages -> rendered docs + sitemap/robots + SEO head. Nav change = one partial edit.
- `tools/seo_check.py SITE|--fixtures` — SEO gate (launch/seo-content-ops): title/description, canonical/hreflang, OG/Twitter, sitemap/robots, JSON-LD truthful, h1/alt/links. Detector seo.* x6.
- `tools/components.py check|figcraft|--fixtures` — component registry (components/registry.json): design-system -> FigCraft component -> code partial single source.
- `tools/selftest_all.py [--jobs N] [--timeout S] [--list|--fixtures]` — every tool's own self-tests in parallel (discovered from source, about 10 s); exit 1 on any failure, absent optional binaries printed as UNVERIFIED. CI validate runs it.
- `tools/plugins.py list|verify|package OUT|--fixtures` — plugin registry (plugins.json): shipped vs build-required, deterministic release plugin pack. `verify` also fails on a known-unsafe build (hashes in `UNSAFE`).

- `tools/i18n.py init|check|render|--fixtures` — single-source i18n: one template + `_i18n/{en,ar}.json` dictionaries, parity/separate-page-drift gate, derived Arabic-Indic counts; skill i18n-qa, references/i18n.md, detector i18n.* (241 rules).
- `tools/diagram.py check|render|emit|decide` — diagram spec EN/AR render SVG, emit Mermaid/D2/DOT/table, engine routing; skill diagramming, references/diagramming.md, detector diagram.* (241 rules).
- `tools/checks_json.py [--check|--fixtures]` — per-skill checks.json + max_read_kb budgets (issue #40, audit-recipe.md).
