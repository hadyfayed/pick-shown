# Idea → product, end-to-end (vision + stage map)

Vision (hady, 2026-12-20): the kit aids users from idea to product
e2e, everything between — multimodal, multi-harness. Honest coverage
per stage; gaps labelled, never implied. Full gap map, candidates,
decision log lives in the local project folder. Shape per stage: own thin router skill (gates,
vendor-neutral) + third-party fetched pinned opt-in per stack choice
— never all-on (catalog/token bloat is measured harm).

## Human-in-the-loop: intake → path → checkpoints

No default stack, no one-size route. **Intake checkpoint first:**
product type, platform, stack preferences/constraints,
language/market, budget/hosting, timeline, must-haves/refusals.
Agent presents path options with trade-offs + recommendation
labelled as such; **human picks the path**. Install
profiles/extras/apps then follow that path only. Within the chosen
path, agent tests/decides tool/skill adoption (evidence, gates);
human decides at stage gates: direction, stack, design options
(selection rule), scope/cost changes, launch. Unanswered intake =
marked placeholders + labelled assumptions, re-asked next checkpoint.

**Closure rule (hady, 2026-12-20), every stage:** no gaps left
unclosed, no finding left unfixed/unimproved/unoptimized, research
ends in adoption/action, never research-only. Each stage's gaps,
findings, and research results go in the project's `FINDINGS.md`
(templates/FINDINGS.md; kit root carries the kit's own) with owner +
plan or adoption decision, and are reviewed at every checkpoint:
driven to fixed/improved/optimized with evidence, or waived-human
by a named human with reason + date + revisit trigger
(`tools/findings_check.py` gate). Open floor/high findings block
the launch gate's READY; a stage is not done because its report
was written.

Example paths only — thousands of stacks exist; `stack-router`
(references/stack-router.md) discovers/researches/routes any
stack on demand. Examples:

| Path | Route sketch | Install shape |
|---|---|---|
| Mobile app | discovery → UX/mobile-native motion → FigCraft screens → mobile build (Expo/native per intake) → store assets → testing → release | motion profile + iconflow opt-in; build/signing GAP |
| SaaS on Rust | discovery → identity/copy → design/tokens → frontend (TS) + Rust backend/API/data → auth/payments → deploy/operate | design+build; GAP: no Rust fetch yet (labelled); --stack=rust records pick |
| SaaS on TypeScript | same stages, TS full-stack (framework/ORM/host per intake) | design+build; fetched shadcn/Tailwind; backend GAP |
| Marketing site | strategy → copy EN/AR → identity → design → static/SSR build → SEO/analytics → launch | core/design/marketing; no backend/auth extras |
| Desktop tool | discovery → UX → native/cross-platform stack per intake → packaging/signing → updates/support | design; desktop stack fetches only |
| API product | discovery → API design/docs → backend/data → auth/keys/billing → SDKs → status/support | build; docs/API fetches only |

Path is revisitable at checkpoints — changing product type/stack is
a human decision with cost stated, not agent drift.

| Stage | Coverage now | Gap / next |
|---|---|---|
| Discovery/strategy | Partial: inventory/strategy process, copywriting-voice positioning | Own `product-discovery` router; phuryn/pm-skills subset fetch (MIT). deanpeters CC BY-NC-SA: never fetch |
| Naming/trademark/domain | Brand-identity naming only | Own `naming-clearance` checker (domain-check MIT/Apache, TM knockout, Arabic transliteration, not-legal-advice gate) |
| Identity/logo | Strong: brand-identity + svg-icon-logo/logo-design helpers | — |
| Copy EN/AR | Strong: copywriting-voice + fetched marketing/tone | — |
| UX/UI design | Strong: figcraft-design, design-review, tokens DTCG | Component-mapping manifest |
| Design system/tokens | DTCG SSOT + compiler, css-frameworks | project shadcn registry |
| Frontend code | Review strong; build via fetched shadcn/Tailwind | Own build router + registry blocks |
| Backend/API/data | Runnable adapter (CRUD, smoke-tested) + stack-router; architecture router gap | Own `backend-architecture`; opt-in Supabase/Prisma/Cloudflare official skills per stack |
| Auth/payments | Adapter auth flows + checkout stub/webhook + `gulf-commerce`/`security-threat-model` routers; provider UNVERIFIED | Own `auth-payments` build skill (webhook/idempotency/test-mode E2E); provider opt-in per intake |
| Money/law/risk (P0) | `legal-privacy`, `pricing-packaging`, `gulf-commerce`, `security-threat-model` routers (2026-12-20) | Qualified legal/tax review per project |
| Operate/growth (P1) | `onboarding`, `lifecycle-email`, `experimentation`, `observability`, `seo-content-ops`, `docs-help` routers (2026-12-20) | Conditional routers landed: ai-evals, i18n-qa, admin-backoffice, api-data, aso, product-discovery, naming-clearance, support-iteration |
| Motion | Strong: motion-design (Emil) | EffectCraft bake-off for renders/Lottie |
| Imagery/assets | Strong: artcraft-production, brand-assets, iconflow/seamproof opt-in | DeckCraft/DesignCraft bake-offs |
| Decks/docs | deck-production trial (opt-in, UNVERIFIED Arabic) | Bake-off DeckCraft vs ppt-master vs Slidev, Arabic RTL decides |
| Testing/a11y/perf/security | `quality-gates` router + Playwright/axe/RTL harness scaffold, evals | Harness first pinned run/baselines; Semgrep/k6 gated |
| Deployment/hosting | `deploy` router + Docker/compose/CI adapter; named-host run UNVERIFIED | Host-specific opt-in fetch per intake choice |
| Analytics | `analytics` router (event plan, consent, live verify) | Umami/PostHog opt-in per choice |
| Marketing/SEO/social | `launch` router (forms recipe, SEO wiring, announcement, operate) + marketingskills | One SEO source decision; Postiz AGPL hosted-only |
| Support/iteration | Partial: operate cadence in `launch` | Own `support-iteration`; Chatwoot read-only MCP, Sentry FSL fence |
| Mobile app | FigCraft screens + motion mobile-native + PWA/Capacitor adapter; signing UNVERIFIED | Own `mobile-app`; Expo/Callstack opt-in, Maestro smoke |

Templates + `tools/project_init.py` stamp intake/inventory/
strategy/DESIGN/decision/placeholder/launch per project; intake
emits exact install command. `tools/site_audit.py` inventories a
live site; Arabic capability: references/arabic.md +
`tools/arabic_render.py` (fails closed without shaping).
Profiles roadmap: `product` (discovery+naming), `build`
(backend+auth+mobile), `launch` (deploy+analytics+marketing+decks,
exists as opt-in carrier), `operate` (support+quality+iteration).
Existing profiles unchanged. Licence fences: CC BY-NC-SA /
source-available never fetch; CC BY-SA fetch-as-is no folding;
AGPL hosted/unmodified only; verify-before-pin list in E2E.md.

## Intake trigger questions (unknown-unknowns, 2026-12-20)

Ask at step 0; a yes routes the stage, a no is recorded — never
silently absent: money model/pricing? jurisdictions/privacy
(PDPL/GDPR)? Gulf payments/e-invoicing (mada/STC Pay/ZATCA)?
user-generated content/trust-safety? AI features (evals)? languages
beyond EN/AR? enterprise buyers (SSO/audit/procurement)? app stores?
existing data/migration? offline/PWA? Each yes adds its stage row
to STAGES.md (artefact or waiver) — see references/coverage.md
external sweep; P0 + P1 + conditional routers landed 2026-12-20.
