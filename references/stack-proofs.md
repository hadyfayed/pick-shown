# Stack route proofs (2026-12-20)

Route generation only — no full builds claimed. Protocol:
references/stack-router.md. Sources checked 2026-12-20.

## 1. Laravel + Vue (PHP monolith + Inertia)
- Discovery assumed: team knows PHP, wants auth included, shared
  hosting/VPS budget, EN/AR SaaS.
- Official route: Laravel starter kits include Vue via Inertia
  (Vue 3 Composition API, TypeScript, Tailwind, shadcn-vue),
  Fortify auth; MIT. Sources:
  https://laravel.com/php/docs/starter-kits ·
  https://github.com/laravel/vue-starter-kit
- Layers: frontend Vue/Inertia (RTL logical props, tokens→Tailwind
  theme) · backend Laravel controllers/routes · data Eloquent +
  migrations (DB choice human) · auth Fortify from kit ·
  payments deferred-human (provider + gulf-commerce) · deploy
  PHP host/queue/worker recipe · mobile/desktop not-applicable ·
  AI deferred-human · testing PHPUnit/Pest + Playwright harness.
- Verify (to run at build): installer create, npm build,
  php artisan test, detector. Status: route READY, build UNVERIFIED.

## 2. Go + HTMX (hypermedia, no SPA)
- Discovery assumed: small team, low ops, server-rendered CRUD,
  single binary deploy.
- Official route: Go stdlib net/http + html/template
  (https://go.dev/doc/articles/wiki/); HTMX docs install pinned
  script/self-host (https://htmx.org/docs/ — 2.0.11 shown;
  pin exact version + hash at fetch, licence read from repo).
- Layers: frontend HTMX fragments + kit components/RTL ·
  backend Go handlers/middleware · data human pick (SQLite/Postgres,
  migrations) · auth session adapter + security-threat-model ·
  payments deferred-human · deploy single binary + reverse proxy ·
  mobile/desktop/AI not-applicable or deferred · testing go test
  + Playwright fragment flows.
- Verify: go vet/test/build, fragment swap smoke, detector.
  Status: route READY, build UNVERIFIED. No community Go-HTMX
  skill fetched: stdlib + official docs suffice; adapter local.

## 3. Flutter (cross-platform app)
- Discovery assumed: iOS+Android one codebase, store release,
  backend API separate decision.
- Official route: flutter create / analyze / test / run;
  Android appbundle + iOS ipa release guides; BSD-3-Clause.
  Sources: https://docs.flutter.dev/reference/create-new-app ·
  https://docs.flutter.dev/reference/flutter-cli ·
  https://docs.flutter.dev/deployment/android ·
  https://docs.flutter.dev/deployment/ios ·
  https://github.com/flutter/flutter
- Layers: frontend Flutter widgets (tokens→ThemeData, RTL
  Directionality) · backend/API deferred-human (separate stack
  route) · data local storage + API sync decision · auth provider
  decision · payments store IAP vs web (human, Gulf rules) ·
  deploy Play/App Store signing (human accounts) · mobile primary ·
  desktop optional same codebase · AI deferred · testing flutter
  test + integration_test + store screenshots via brand-assets.
- Verify: flutter doctor/analyze/test, build appbundle, ipa on
  Mac. Status: route READY, build/signing UNVERIFIED (host).
