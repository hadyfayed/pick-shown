# Stack router — generic system

Correction (hady, 2026-12-20): thousands of stacks exist; kit
examples (Rust/TS/mobile) were top-of-head examples, not the menu.
This system routes *any* stack the human brings or picks.

## Intake stack discovery
Ask/record: existing code+data+migrations; team-maintainable
languages; platform/devices; hosting/region/budget; auth,
payments, tenancy; realtime/offline; compliance/data residency;
release channels (web/store/desktop/API); refusals; timeline.
Present 2–3 credible routes when stack is open, trade-offs +
labelled recommendation; human picks. When stack is fixed by the
user, do not re-litigate — research and adapt.

## Research order (per stack/layer)
1. Official docs + official repo + actual LICENSE file.
2. Official starter/scaffold/CLI and official agent skill/MCP.
3. Maintained community skills/starters: licence, activity,
   scripts inspected textually, telemetry/installer fences.
4. Blog/forum claims only as leads, verified against 1–3.
Record source URL, revision/version, licence, date checked in
project `stack-registry.json`. Pin fetched skills in
`skills-lock.json` flow; rules-only; LOCAL-OVERRIDES where kit
gates supersede. CC BY-NC-SA/source-available never fetch;
AGPL hosted/unmodified only; paid kits = human purchase decision.

## Layers and adapters
| Layer | Adapter questions |
|---|---|
| frontend | rendering (SSR/SPA/native/hypermedia), routing, i18n/RTL, tokens |
| backend/API | runtime, framework, API style, jobs/queues, websockets |
| data | DB, ORM/migrations, cache, search, files, backups |
| auth | sessions/tokens, SSO, roles/tenancy, recovery |
| payments | provider, webhooks/idempotency, tax/ZATCA via gulf-commerce |
| deploy | host, CI, env/secrets, preview, rollback, cost |
| mobile | build/signing, store release, push, offline |
| desktop | packaging/signing, updates, OS targets |
| AI | model/provider, evals, data/privacy, cost caps |
| testing/observability | unit/e2e, a11y/perf, logs/metrics/alerts |
Each layer: choice / not-applicable+reason / deferred-human.
Adapter = stack-specific commands+conventions mapped onto kit
gates (copy, identity, tokens, RTL, security, legal, quality).

## Unknown-stack protocol
research → options → human pick → fetch pinned or generate
project-local adapter → scaffold → build/test/lint verify →
cache registry → detector. Failure at verify = route is
UNVERIFIED, not "probably fine"; propose fallback route.

## Registry/cache
Project-local `stack-registry.json` (template in STACK.md):
stack, layers, sources, pins, licences, commands, evidence,
checked date. Kit-level promotion only after a second project
proves it; promotion = thin router + fetched pins, never a
copied mega-skill. Stale registry (>90 days or major release)
must be re-researched before reuse.

## Proof routes (2026-12-20, route generation, no full builds)
See references/stack-proofs.md: Laravel+Vue, Go+HTMX, Flutter —
three stacks outside prior examples, routed by this protocol.

## Frontend landscape registry (2026-12-20)

See references/frontend-landscape.md: CSS/component/frontend/templating survey, official agent-tooling fetch candidates, version-channel discipline (RC majors = human opt-in), Astro/Panda-Ark/Jinja-family priorities, PrimeUI licence gate, Pico/Shoelace sunset demotions.
