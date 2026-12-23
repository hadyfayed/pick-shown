# AGENTS.md — Pick Shown kit

**Vision: idea→product e2e, multimodal/multi-harness; human
decides** (e2e.md).

## Bootstrap

- **First run:** `tools/agent_doctor.py --harness <name>` +
  `tools/session_start.py --check`. MCP/skills register at
  **session start**: install, (re)start, accept trust.
  **STALE**/missing tool = updated mid-session: restart.
  **Upgrade (terminal):** SHA-256 out-of-band only (own-zip hash
  proves nothing): `python3 kit-upgrade.py apply --archive ZIP
  --sha256 <hash> --target <live>`; install+restart after.
  **Doctor FLOOR = restart in kit root only, no intake;** CLI
  fallback `UNVERIFIED`. Options inline; paths≠shown.

## Process (backwards on gate failure)

0. **Intake (human decides)** — **scan-first if anything exists**:
   `tools/project_scan.py PATH --write` → `ENTRY-STATE.md`
   (reuse-vs-redo, entry stage, licence; entry-states.md);
   never restart/overwrite, human confirms. Idea unvalidated?
   `templates/IDEA-ASSESSMENT.md` first. Product/platform/stack/
   language/budget; path options+trade-offs (any stack; e2e.md+
   `stack-router`), user picks, stamp `tools/project_init.py <name>
   --path <pick>` (emits install command). Profiles follow path,
   never all-on. **Offer apps:** FigCraft
   0.21.0 default; VectorCraft 0.26.0 + PhotoCraft 0.24.6 opt-in
   `--artcraft=vectorcraft,photocraft`, human picks. Thin brief: brief_upscale.py; gaps=labelled placeholders. **Census first:** `skill_census.py <proj> --stage S --write` (delta only). **Stage gates:**
   stop, evidence+options, human decides; run
   `tools/gate.py projects/<name> --stage <stage>` (intake…launch;
   WAITING-HUMAN ≠ pass).
1. **Inventory** — observed facts: site/app, assets/copy/
   products/audience/languages.
2. **Strategy** — audience/offer/positioning, one page.
3. **Voice + copy, text-first** (`copywriting-voice`) — plain-text
   copy approved (human verdict in COPY.md) before layout; no lorem.
   Recreate/benchmark: real copy, fictional brand, labelled
   placeholders; placeholder headlines=Floor (`tools/copy_check.py`).
4. **Identity** (`brand-identity`+helpers) — concept/kill/reflex
   tests before screens multiply a weak idea.
5. **Art direction** — banned list + repetition.
6. **Design** (`figcraft-design`) — `DESIGN.md`+COPY.md →
   `tools/site_frames.py` options → `tools/fc_build.py`
   → `tools/proof_sheet.py`/`kit_ui.py` numbered options
   (serve+`--wait`+`--ack`); mark `mark_sheet.py` (32px).
   Canvas required; code via **design2code**+tokens or
   human waiver (never self-waive).
7. **Code** (`css-frameworks` → `frontend-code-review`; `motion-design`
   animation). Behaviour: `specs/<cap>/spec.md` + `tools/spec_check.py`
   (clarify before approved); bounded mechanical loops only via
   `tools/factory_lane.py` (human entry/exit, never taste/auto-merge).
8. **Launch** (`quality-gates` → `deploy` → `launch`/`analytics`):
   forms tested live, human go/no-go, operate cadence.

## Routing

Load `SKILL.md` first. **No silent skips:** `ROUTING.md` per project — each
`used`+evidence / `not-applicable`+reason / `deferred-human`+decision
Load `SKILL.md` first.
**No silent skips:** every project carries `ROUTING.md` — each skill
`used`+evidence+census hash / `not-applicable`+reason / `deferred-human`+decision
before build; blank/missing = Floor (`tools/routing_check.py`).

| Situation | Skill |
|---|---|
| Positioning, voice, site/product copy | `copywriting-voice` |
| Logo/wordmark/type/palette/identity | `brand-identity` |
| Logo/mark/icon/favicon/SVG | `svg-icon-logo` + `logo-design` (its `LOCAL-OVERRIDES.md`) |
| New screens/app/design system in FigCraft | `figcraft-design` |
| Critique/audit/polish of existing design or UI | `design-review` (+Impeccable) |
| Screens/app/design system in FigCraft | `figcraft-design` |
| Critique/audit/polish design/UI | `design-review` |
| Frontend code review | `frontend-code-review` |
| CSS framework choice/theming, tokens | `css-frameworks` |
| UI motion design/build/review/removal | `motion-design` (Emil rules; wrapper wins) |
| Vector/raster (VectorCraft/PhotoCraft) | `artcraft-production` (wrapper wins) |
| Banner/social/OG/favicon/asset sets | `brand-assets` |
| Decks/slides/editable PPTX | `deck-production` (trial, opt-in fetch) |
| Web research/semantic search/page text | `exa-search` |
| Deploy/hosting/DNS/rollback | `deploy` |
| Pre-launch a11y/RTL/perf/security gates | `quality-gates` |
| Analytics/events/consent | `analytics` |
| Launch: forms recipe, SEO, announcement, operate | `launch` |
| Recreate/clone/benchmark growth loop | `recreate-loop` |
| Privacy · pricing · Gulf/ZATCA · threat | `legal-privacy` · `pricing-packaging` · `gulf-commerce` · `security-threat-model` |
| Onboarding/activation · lifecycle email · A/B tests/flags | `onboarding` · `lifecycle-email` · `experimentation` |
| Conditional routers (explicit-only: ROUTING/`/name`, not auto-listed) | `observability`·`seo-content-ops`·`docs-help`·`ai-evals`·`i18n-qa`·`admin-backoffice`·`api-data`·`aso`·`product-discovery`·`naming-clearance`·`support-iteration` |
| Any stack; workspace architecture | `stack-router` |
| Engineering principles | references/engineering-principles.md |

## Gates

- **Floor / Reflex / Finish** (`tools/design-lint.py`): Floor blocks
  readiness; Reflex (AI-default) needs written client-tied
  justification; Finish never compensates for Floor.
- **Anti-self-repetition:** overlap ≥2 of {palette, skeleton,
  metaphor, voice} vs recent project = Floor. **Concept/kill test:**
  one sentence, try to kill it, record outcome.
- **Evidence:** observed/inferred/substituted, labelled.
- **Closure rule (hady, 2026-12-20):** no gaps unclosed, no finding
  unfixed/unimproved/unoptimized; research ends in adoption/action,
  never research-only. Every gap/finding/research → `FINDINGS.md`
  row (kit+project; templates/FINDINGS.md) → fixed/improved/
  optimized+evidence, waived-human, or waiting-human (≠defect);
  open floor/high blocks READY.
- **Improvement/PR/CI duties:** continuous-improvement.md;
  `improvement_loop.py rank`; same-day PR review; red CI
  root-caused same cycle, never merge/mask.
- Project verdict ≠ checker (open high/unpicked=NOT READY).
  **Verdicts:** `READY` · `READY WITH SUBSTITUTIONS` (named) ·
  `NOT READY` · `UNVERIFIED` (not run; never upgraded by optimism).

## Banned

Ledger/numbered/amber/specimen/terminal/slogan/purple-blue/
default-face/generated-logo-text-Arabic/literal-predators;
slop cluster (`slop.*`); text-everywhere/default nav+footer (`layout.*`).

## Truth
- Placeholders marked **in the artefact**, not a side note.
- Never invent metrics/clients/results/status/pricing/dates/team.
  Not in inventory = substituted+labelled, or out.
- Preserve client voice; unclear=ask or mark substituted.
- Render/checker output is evidence; description is not.

## Languages EN/AR

EN/AR unless brief says else. Arabic authored, never
generated image text; no reviewer=`UNVERIFIED` (references/arabic.md).
RTL mirrors; code/URLs LTR islands.

## Licences/supply chain (fences)

- **Third-party fetched at install, never committed** — pinned,
  licence/attribution preserved, rules-only, `LOCAL-OVERRIDES.md`
  where kit supersedes. Pins: `skills-lock.json`; reasoning:
  [LICENSES.md](LICENSES.md). Pin bumps: human diff review only
  (references/pin-bump-review.md).
- Read actual `LICENSE` first; record in LICENSES.md.
- **Qwen-Image 2.1: non-commercial/research — exploration only;**
  nothing it generates ships commercially without written per-project
  acceptance. 2512/Edit-2511 Apache-2.0; record model per image.
- No opaque installers/telemetry; official+checksum; read scripts
  first; `curl|sh` only own pinned `get.sh`; upstream code never run.
- Fonts: Inter+host Arabic default; Plex opt-in install only.

## Selection (hady, 2026-12-20)

User's eye decides. Fair-test numbered variants, recommendation
labelled only, commit after pick. Kill only technical failures.
Treatments: bare glyphs, then numbered.
**Presentation+consultation (Floor):** consult colors/schemas/
typography/imagery FIRST inline (swatches+contrast+why, schema,
type EN+AR+licence, art-direction; pick or labelled
recommendation per axis; N/A+reason: imagery text-only,
typography almost never), then SHOW design/mark numbered,
pick-by-number; `OPTIONS.md` (`tools/options_check.py`).

## Token economy

- Read this + relevant skill; check `projects/<name>/` first.
  **Stage pack:** current stage only:
  `tools/stage_load.py --path P --stage S --pack` (~7.7k tok peak);
  read the pack, not whole skills/refs. Secrets `.env` only.
- Search canonical, never mirrors; one batched detector run.
  `tools/stage_load.py --path P --stage S --pack` — peak ~7.7k tok;
  read the pack, not whole skills/refs.
  Secrets `.env` only.
- Search canonical, never mirrors; one batched
  `detector.py TARGET --summary`; install `--quiet`.
