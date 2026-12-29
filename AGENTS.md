# AGENTS.md — Pick Shown kit

**Vision: idea→product; human decides.**

## Bootstrap

- **First run:** `tools/agent_doctor.py --harness <name>` +
  `tools/session_start.py --check`. MCP/skills register at
  **session start**: install, (re)start, accept trust.
  **STALE**/missing tool = updated mid-session: restart.
  **Upgrade (terminal):** SHA-256 out-of-band only (own-zip hash
  proves nothing): `python3 kit-upgrade.py apply --archive ZIP
  --sha256 <hash> --target <live>`; install+restart after.
  **Doctor FLOOR = restart in kit root only, no intake;** CLI
  fallback `UNVERIFIED`. Kit UI picks; paths≠shown.

## Process (backwards on gate failure)

0. **Intake (human decides)** — **scan-first if anything exists**:
   `tools/project_scan.py PATH --write` → `ENTRY-STATE.md`
   (reuse-vs-redo, entry stage, licence; entry-states.md);
   never restart/overwrite, human confirms. Idea unvalidated?
   `templates/IDEA-ASSESSMENT.md` first. Product/platform/stack/
   language/budget; path options+trade-offs (any stack; e2e.md+
   `stack-router`), user picks, stamp `tools/project_init.py <name>
   --path <pick>` (emits install command). Profiles follow path,
   never all-on. FigCraft 0.21.0 default; VectorCraft 0.27.0/PhotoCraft 0.24.6 **optional=agent-decided**
   (fetch unasked per `artcraft_decide.py`, ROUTING).
   Thin brief: brief_upscale.py; gaps=labelled placeholders. **Census first:** `skill_census.py <proj> --stage S --write` (delta only). **Stage gates:**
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
   → proof sheet + `kit_ui.py` (screenshot+link, `--wait`);
   mark `mark_sheet.py` (32px).
   Canvas required; code via **design2code**+tokens or
   human waiver (never self-waive).
7. **Code** (`css-frameworks` → `frontend-code-review`; `motion-design`
   animation). Behaviour: `specs/<cap>/spec.md` + `tools/spec_check.py`
   (clarify before approved); bounded mechanical loops only via
   `tools/factory_lane.py` (human entry/exit, never taste/auto-merge).
8. **Launch** (`quality-gates` → `deploy` → `launch`/`analytics`):
   forms tested live, human go/no-go, operate cadence.

## Routing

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
| Frontend code review | `frontend-code-review` |
| CSS/theming/tokens; Alpine lane | `css-frameworks` |
| UI motion design/build/review/removal | `motion-design` (Emil rules; wrapper wins) |
| Vector/raster (VC/PC) | `artcraft-production` (wrapper wins; `artcraft_decide.py <job>`) |
| Banner/social/OG/favicon/asset sets | `brand-assets` |
| Locales/RTL | `i18n-qa` (`tools/i18n.py`; one template+dictionaries) |
| Diagrams: flow/architecture/sequence/state/ER/C4/journey | `diagramming` (`tools/diagram.py decide`) |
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
- **Evidence:** observed/inferred/substituted labelled.
- **Closure (hady):** no gap unclosed; research ends in action.
  Every finding → `FINDINGS.md` row → fixed+evidence,
  waived/waiting-human; open floor/high blocks READY.
- **Improvement/PR/CI duties:** continuous-improvement.md;
  `improvement_loop.py rank`; same-day PR review; red CI
  root-caused same cycle, never merge/mask.
- **Present gate:** no incomplete `COMPLETENESS.md`;
  `gate.py --stage present` .
- Project verdict ≠ checker.
  **Verdicts:** READY / READY WITH SUBSTITUTIONS / NOT READY / UNVERIFIED.

## Banned

Ledger/numbered/amber/specimen/terminal/slogan/purple-blue/
default-face/generated-logo-text-Arabic/literal-predators;
slop cluster (`slop.*`); text-everywhere/default nav+footer (`layout.*`).

## Truth
- Placeholders marked **in the artefact**, not a side note.
- Never invent metrics/clients/results/status/pricing/dates/team.
  Not in inventory = substituted+labelled, or out.
- Preserve client voice; unclear=ask or mark substituted.
- 
## Languages EN/AR

EN/AR unless brief else. Arabic authored, never
generated image text; no reviewer=`UNVERIFIED` (references/arabic.md).
RTL mirrors; code/URLs LTR islands. Single-source i18n (`tools/i18n.py`); separate locale pages=Floor.

## Licences/supply chain (fences)

- **Third-party fetched at install, never committed** — pinned,
  licence/attribution preserved, rules-only, `LOCAL-OVERRIDES.md`
  where kit supersedes. Pins: `skills-lock.json`; reasoning:
  [LICENSES.md](LICENSES.md). Pin bumps: human diff review only
  (references/pin-bump-review.md).
- Read `LICENSE`; record LICENSES.md. Foreign skill:
  skill-audit (skill-budget.md).
- **Qwen-Image 2.1: non-commercial/research — exploration only;**
  nothing it generates ships commercially without written per-project
  acceptance. 2512/Edit-2511 Apache-2.0; record model per image.
- No opaque installers/telemetry; official+checksum; read scripts
  first; `curl|sh` only own pinned `get.sh`; upstream code never run.
- Fonts: Inter+host Arabic default; Plex opt-in install only.

## Selection (hady, 2026-12-20)

User's eye decides: numbered variants, labelled recommendation,
commit after pick; bare glyphs, then treatments.
**Choice contract (Floor):** Kit UI
primary for EVERY pick — screenshot+link, session record;
chat = recorded fallback only.
Generic: `CHOICE.md`.
**Verdicts (KIT-124):** Kit UI loser-tray journal rows — `kill`+note
= never re-deal that direction without addressing the note; `pin`
= carry verbatim (same hash) into next batch; semantics in
references/kit-ui.md.
**Presentation+consultation (Floor):** consult colors/schemas/
typography/imagery FIRST (swatches+contrast, schema, type
EN+AR+licence, art-direction; pick/labelled recommendation;
N/A+reason), then SHOW design/mark numbered, pick-by-number;
`OPTIONS.md`/`CHOICE.md`.

## Token economy

- Read this + relevant skill; check `projects/<name>/` first.
  **Stage pack:** current stage only:
  `tools/stage_load.py --path P --stage S --pack` (~7.7k tok peak);
  read pack, not whole skills/refs.
- `detector.py TARGET --summary`.
- **Audit:** audit-recipe.md; checks.json, `--profile audit`, `--changed`/`--delta`.
