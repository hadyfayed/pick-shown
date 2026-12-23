# Coverage matrix — unknown-unknowns audit (2026-12-20)

Lesson (hady): copy was one path used to improve; we can't know what
we're missing if we don't know it exists. Three hole classes:
**F** forced (checker/gate fires) · **U** exists but unforced
(skill/tool present, nothing makes agent use it) · **—** missing
(labelled GAP or unknown). Mechanical enforcement:
`tools/coverage_check.py` (kit self) + `tools/stage_check.py`
(project artefacts) + `tools/routing_check.py` (per-skill decision) +
`tools/findings_check.py` (closure: every hole below is a register
row driven to fixed/improved/optimized or waived-human).

## Skill × stage (owner / force)

| Stage | Owner skill | Force | Hole |
|---|---|---|---|
| Intake/path | human + project_init | STAGES/INTAKE artefact F | — |
| Discovery | — (process only) | — | GAP product-discovery |
| Inventory | site_audit tool | stage_check F | no skill owner U |
| Strategy | copywriting-voice (partial) | stage_check F | no strategy skill U |
| Naming/TM/domain | brand-identity (partial) | — | GAP naming-clearance |
| Voice/copy EN/AR | copywriting-voice | copy_check + stage F | Arabic reviewer UNVERIFIED |
| Identity/logo | brand-identity + helpers | logo-audit/svg-lint F | — |
| Art direction | — (banned list+repetition) | repetition F | no skill owner U |
| Design screens | figcraft-design | design-lint F | — |
| Design review | design-review | routing decision F | judgement unforced U |
| Tokens/system | css-frameworks + tokens_compile | tokens F | registry GAP |
| Imagery/assets | artcraft-production, brand-assets | stage manifest F | Deck/DesignCraft apps unfetched U |
| Motion | motion-design | stage MOTION/waiver F | was U (Sofax skip) |
| Decks | deck-production (trial) | routing F | Arabic UNVERIFIED |
| Frontend code | frontend-code-review + fetched FW | frontend-lint/rtl F | build router GAP |
| Backend/API/data | — | — | GAP |
| Auth/payments | — | — | GAP |
| Mobile build/store | motion (screens only) | — | GAP |
| Desktop packaging | — | — | GAP |
| Quality/a11y/perf | quality-gates | harness config F | execution UNVERIFIED |
| Deploy | deploy | launch_check F | host fetch per intake |
| Analytics | analytics | routing F | live verify unforced U |
| Launch/SEO/forms | launch | launch_check F | — |
| Support/operate | onboarding, lifecycle-email, experimentation, observability, seo-content-ops, docs-help | routing + router_check F | conditional routers landed 2026-12-20: ai-evals/i18n-qa/admin-backoffice/api-data/aso/product-discovery/naming-clearance/support-iteration |
| Money/law/risk | legal-privacy, pricing-packaging, gulf-commerce, security-threat-model | routing F | qualified review UNVERIFIED per project |
| Research | exa-search | routing F | — |
| Recreate/clone loop | recreate-loop | recreate_check F (triggered builds) | target pick human |

## Path × profile holes (found + fixed where noted)

- marketing-site profile lacked `motion-design` → scroll/motion
  silently unrouted. Fixed: added.
- `all` profile lacked `deck-production`. Fixed: added.
- core/marketing/motion profiles omit launch-stage skills by design
  (path-scoped); ROUTING.md still forces a decision per skill.
- Fetched helper `logo-design` had no ROUTING row (not canonical) —
  now named in ROUTING template helper note; coverage_check asserts
  AGENTS routing. Vendor skills generally: routed via wrapper skill.
- 10 tools undocumented in references/tools.md (detector itself!) →
  undiscoverable. Fixed; coverage_check now Floors recurrence.
- Templates missing TONE/COPY/STAGES → copy stage had no artefact
  home. Fixed; project_init stamps all templates/*.md.

## Apps layer

FigCraft (screens) · VectorCraft (vector) · PhotoCraft (raster):
optional pinned fetches, routed via figcraft-design /
artcraft-production. DeckCraft/DesignCraft/MaterialCraft/
TextureCraft: fetched *skills* exist, apps not adopted — skill
without app = U hole, labelled in artcraft-production overrides.
AniCraft/EffectCraft: skills opt-in `--extras=animotion` (gokalp pin, apps untested — motion renders/Lottie bake-off still watch).
Workspace architecture (non-product process/record/knowledge
folders, messy-folder restructure): folded references/
workspace-architecture.md + tools/workspace_walk.py gate +
templates WORKSPACE-CONTEXT/MIGRATION; upstream skill opt-in
`--extras=icm` rules-only (KIT-050). Kit itself audited
(references/workspace-audit.md, factory CONTEXT.md contracts,
detector+doctor walk kit root); project_init --form stamps
forms; stage contracts in packs (KIT-051).

## Rule

New skill/tool/stage lands only with: AGENTS routing row, ROUTING
template row, profile membership, evals, tools.md entry, stage
artefact or waiver path. coverage_check enforces; stage_check +
routing_check enforce per project. External sweep + adoptions:
kit-strategy/UNKNOWN-UNKNOWNS-EXTERNAL.md (local project folder).

## Closure rule (hady, 2026-12-20)

No gaps left unclosed, no finding left unfixed/unimproved/
unoptimized, research ends in adoption/action — never research-only.
Every hole in this matrix, every audit/review finding, and every
research result is a row in `FINDINGS.md` (kit root; per project via
templates/FINDINGS.md) with source/severity/owner/status/plan-or-
adoption-decision/evidence/date, driven to `fixed`/`improved`/
`optimized` with evidence or `waived-human` (named human + reason +
date + revisit trigger). `tools/findings_check.py` Floors: open
without owner+plan, research without an adopt/reject/defer-human/
action decision, unjustified waivers, unproven closures. Open
floor/high rows block a READY verdict. A GAP label in this file is
the start of a register row, not a resting state; conditional/
sequenced items carry their adoption decision + trigger in the row
(e.g. KIT-015/KIT-016) so "later" is a decision, not drift.

## External unknown-unknowns (Exa sweep 2026-12-20, $0.036)

Comparable kits add money/law/retention/operate layers design kits
lack. Adopted as labelled stages + intake triggers, own-words, never
all-on: **P0 routers landed 2026-12-20** — legal-privacy,
pricing-packaging, gulf-commerce, security-threat-model (on-demand
stage load, ROUTING-forced). **P1 top set landed 2026-12-20** (onboarding, lifecycle-email, experimentation, observability, seo-content-ops, docs-help; on-demand, router_check gate). Conditional P1 landed 2026-12-20 (ai-evals, i18n-qa, admin-backoffice, api-data, aso) + discovery/naming/support routers; onboarding-
activation, lifecycle-email/CRM, experimentation, observability-
incident, SEO/content-ops, docs/help, ai-product-evals, design-
research, i18n-l10n-QA, admin-backoffice, API/data design,
reliability/DR, app-store/ASO; a11y-program + perf-budgets extend
quality-gates. Licence fences: Trail of Bits CC-BY-SA fetch-as-is
never fold; GPL skip; BMAD licence verify before fetch. Full ranked
31-candidate report: kit-strategy/UNKNOWN-UNKNOWNS-EXTERNAL.md.
Intake trigger questions (references/e2e.md) turn these into asked
questions at step 0.
# Layers beyond idea→product

Idea→product is the spine, not the whole animal. Audit 2026-12-21.

## Before (should we build?)
Discovery/validation: problem evidence, willingness-to-pay,
kill criteria (IDEA-ASSESSMENT + product-discovery). Market/
competitor, naming/TM/domain, pricing hypothesis. Missing depth:
interview synthesis, landing-page smoke test, unit-economics model.
Gate: no build spend past prototype without validation evidence
or explicit human waiver.

## Spine (idea→product)
Intake→inventory→strategy→copy→identity→design→code→assets→
launch. Strongest layer; canvas+design2code, spec, factory lane.

## Beside (always-on)
Data (schema/migration/backup/analytics), security/threat,
compliance/legal/privacy (PDPL/GDPR/ZATCA), finance (pricing,
billing, tax, runway), support, team/hiring/handoff, docs.
Routers exist; depth is template+checker, qualified review human.

## After (operate/grow)
Operate: SLO/incident/runbook/support SLA. Grow: onboarding,
lifecycle, experimentation, SEO/content, ASO, partnerships,
churn/retention, pricing iteration. Exit: archive/sunset/data
export/deletion — the layer nobody plans, plan it at intake.

## Meta (kit itself)
Cost ledger, evals, evidence/findings, upgrade/host proof,
licence/publish. A kit that can't prove cost/quality on a cold
host is a claim, not a product.

Rule: intake names which layers apply; ROUTING forces a decision
per layer (used/N/A+reason/deferred-human). Silence = gap.

## Layer gaps ranked (audit 2026-12-21)
P0 CLOSED round2 2026-12-21 (fixture/host-pending KIT-061):
backend depth (RBAC/reset/jobs/audit/rate-limit/migration),
mobile Expo+EAS+offline queue, desktop Tauri, backend-api compose
scaffold; finance_gtm unit/runway/tam/experiment/interview +
FINANCE-GTM/VALIDATION templates, detector finance.* (201 rules).
Store signing/provider/host remain human UNVERIFIED.
P1 CLOSED round3 2026-12-21 (fixture/host-pending KIT-062):
retention/sunset, AppSec/compliance, data ops, team/client
delivery via tools/p1_ops.py + 4 templates + OSS opt-in routes
(references/p1-ops-adoption.md), detector p1.* (201 rules);
cost A/B context proof median ratio ~0.03, host output A/B owed.
P2: support ops depth, legal beyond privacy/naming.
Drift: stage-map marketing-only, install profiles miss operate
skills, router artefacts without templates. Next rounds close P0.
Round6 proof/distribution: rivals.json + proof_dist.py compare/distribution/claims/host-proof, detector proof.* (201 rules); gaps distribution/host_proof/ecosystem, human licence/publish/frozen never auto-closed.
Round7 Gulf format pack: tools/gulf_format.py Hijri/IBAN/phone/
bidi/VAT/ZATCA deterministic + templates/GULF-FORMAT.md + gallery
proof (gallery/gulf-format.html/.png, README), detector gulf.*
(201 rules); tabular-vs-Umm-al-Qura and ZATCA Phase-2 provider
limits labelled, never auto-closed.

Cost-lite (KIT-071): depth_router lite/standard/full + lite pack +
cache-prefix/delta packs; paired re-runs small lite 0.28x total
launch READY, large standard peak 0.18x total 1.09x READY
(references/depth-router.md, paired-ab.md). Skill budget fold
(KIT-071): skill_budget L1/L2/L3 + collisions + CRITICAL install
gate, 11 conditional routers explicit-only, detector skill.budget
(201 rules; references/skill-budget.md).
Taste benchmark (KIT-072): anonymised X/Y/Z same brief, kit 61 /
rival-style 40 / baseline 33 (structured self-judge labelled),
axe 0 kit+scaffold, scaffold target/launch fixes, eval runs for
six skills (benchmarks/taste/RESULTS.md).
Onboarding lite (KIT-073): quickstart/catalog_search/docs_site,
13 steps -> 1 command, ~11k tok -> ~120 orient
(references/onboarding-lite.md, onboarding-measurement.md).
Entry states (KIT-074): project_scan 17-state matrix + detector
entry-state.scan, fixtures 28/28 (references/entry-states.md).
Brief upscale (KIT-076): brief_upscale playbooks + detector
brief.* (201 rules); thin brief floors without BRIEF-UPSCALED,
meta-placeholder page copy floors; proof 3 one-liners lite EN/AR.

Layout/components/pages/nav/footer: references/layout-components.md + tools/layout_plan.py + scaffold layout-components.css, detector layout.* x10 (201 rules); text-only marketing page floors density/variety, missing standard page floors, default nav/footer reflex.

Completeness present gate KIT-086: tools/completeness_check.py + templates/COMPLETENESS.md + references/completeness.md, detector complete.manifest/story.arc/motion.*/fidelity.picked/reference.bar/states.matrix/surface.matrix/truth.derived/proof.interactive/quality.budgets/launch.smoke (201 rules); gate --stage present.
