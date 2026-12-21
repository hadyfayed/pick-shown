# Stack adapters — backend/auth/payments/deploy/mobile/frontend

Runnable reference implementations of the contracts stack-router
requires from any picked stack. Framework of the picked stack stays
primary (library-first); these prove the contract and serve stacks
with no framework yet. Gate: `python3 tools/adapter_check.py
scaffolds/adapters` (in detector). Provider accounts, store signing,
named-host deploy: UNVERIFIED until human provides them.

| Layer | Adapter | Contract |
|---|---|---|
| backend | `backend/app.py` stdlib HTTP + SQLite: /healthz, JSON errors, request-id, owner-scoped CRUD + pagination, auth + RBAC role + hashed single-use reset tokens + rate-limit, jobs queue, audit log, schema migration, checkout stub, webhook verify+dedupe | health, structured errors, validation, no stack traces to client; proof: `python3 scaffolds/adapters/test_adapters.py` |
| auth | `auth/auth.py` PBKDF2 (hashlib), HMAC session cookie, expiry, constant-time compare | never handroll crypto primitives; library KDF/HMAC only |
| payments | `payments/webhook.py` signature verify (HMAC), idempotency store, event dedupe | verify before trust, replay-safe, provider-agnostic |
| deploy | `deploy/Dockerfile`, `compose.yaml`, `ci.yml` | non-root, healthcheck, pinned base, CI gates |
| mobile | `mobile/manifest.webmanifest`, `sw.js`, `capacitor.config.ts` | installable PWA first; native wrapper config, signing human |

Scope, precisely: a runnable reference implementation proving the
contracts end-to-end locally — not a production backend. Production
uses the picked stack's framework/ORM/auth/payment SDK meeting the
same contracts; provider accounts, named-host deploy, store signing
UNVERIFIED until human provides them.

## Frontend adapters (frontend-landscape items 4–5, 7)

| Layer | Adapter | Contract |
|---|---|---|
| astro | `astro/` Astro 7.5.2, i18n en/ar routing, Base layout lang/dir, DTCG tokens, static Hero (no client:*) | build-verified EN+AR; design2code Astro target lands in `src/components/` |
| panda-ark | `panda-ark/` Panda 2.7.0 recipes/semanticTokens/_rtl + Ark 5.40.3 Dialog anatomy | codegen+cssgen+tsc verified; Park UI copy-in, pin recorded |
| uno | `uno/` UnoCSS 66.14.0 Wind4 + DTCG theme, logical shortcuts, RTL proof block | vite build verified |
| agent-tooling | `agent-tooling/` official MCP snippets + registry table | profiles.json stackProfiles; gate tools/agent_tooling_check.py |
