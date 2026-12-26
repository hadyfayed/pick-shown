---
name: deploy
description: "Deploy/hosting: host, env, preview-to-prod, DNS/TLS, rollback, smoke. Use when shipping. Use quality-gates for pre-launch checks."
allowed-tools: Read, Grep, Glob, Write, Edit, Bash, WebSearch, WebFetch
---

> **Pick Shown router** — needs kit helpers/tools/fetched rules; full kit: https://github.com/hadyfayed/pick-shown. Missing pieces? Say so, don't improvise.

# Deploy (thin router, marketing-site first)

Human decides host/budget at intake; agent presents options with
trade-offs + recommendation labelled, never a default host.
Marketing site default shape: static/SSR, preview per change,
prod promotion explicit, rollback = previous artefact.

## Gate checklist
- Artefact reproducible from clean checkout; env vars inventoried
  (names only in docs, values in host secret store / .env local).
- Preview URL shared at launch gate; prod deploy is a human go.
- DNS + TLS verified live (not assumed); www/apex + EN/AR routes.
- Rollback rehearsed once; smoke test: home EN+AR, form, 404, OG.
- Cost stated monthly + what scales it; domain renewal owner noted.
- No deploy credentials in repo/chat; least-privilege tokens.
Verdict READY only with live smoke evidence; else UNVERIFIED.

Pin runtime/deps exact + lockfile; dependency audit in CI (references/engineering-principles.md).
