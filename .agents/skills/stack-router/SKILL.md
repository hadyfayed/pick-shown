---
name: stack-router
description: "Use when choosing/adapting any stack. Use deploy for hosting."
allowed-tools: Read, Grep, Glob, Write, Edit, Bash, WebSearch, WebFetch
---

> **Pick Shown router** — needs kit helpers/tools/fetched rules; full kit: https://github.com/hadyfayed/pick-shown. Missing pieces? Say so, don't improvise.

# Stack router (generic, thousands of stacks)

No stack list is canonical; examples are examples. User stack,
constraints, team skills, hosting, existing code outrank kit
familiarity. Never force example-stack defaults.

## Intake discovery (human decides)
Record in `STACK.md`: product/platform, existing code/data,
team-maintainable languages, refusals, hosting/budget,
offline/realtime, auth/payments, compliance, release, timeline.
Unknown = placeholder + re-ask.

## Unknown-stack protocol
1. **Research** (`exa-search`): official docs/repo first, then
   official agent skills/MCP, starter/scaffold, licence file read
   directly, maintenance/security signals. Community skills are
   candidates, not authority.
2. **Propose options** per layer with trade-offs + labelled
   recommendation; human picks direction/stack/scope/cost.
3. **Fetch/generate**: third-party skills pinned fetch-on-install,
   rules-only, licence/attribution, `LOCAL-OVERRIDES.md`; never run
   upstream installers/code. No fit = generate project-local adapter
   notes in `STACK.md`, not a fake canonical skill.
4. **Verify**: scaffold/build/test/lint commands from official docs
   actually run, or `UNVERIFIED` with blocker. Pin versions/lockfiles.
5. **Cache**: `stack-registry.json` records sources/pins/licences/
   commands/evidence/date; re-check freshness before reuse.

## Layer abstraction (adapter per stack)
frontend · backend/API · data · auth · payments · deploy ·
mobile · desktop · AI · testing/observability. Each layer in
STACK.md: choice or `not-applicable`+reason or
`deferred-human`+decision, official source, pin, verify command,
owner skill. Kit gates still apply (copy/identity/tokens/RTL/security/legal/
quality/launch); stack convenience never waives one.

## Floors
Building on an unresearched stack; unpinned fetched skill;
licence unread; scaffold command invented from memory;
auth/payments/data layer silently absent; verify claimed without
output. Detail: references/stack-router.md. Gate:
`tools/stack_check.py` in detector.

## Named lane: Alpine (no-build interactivity)

Server/static HTML + local interactivity: offer **Alpine lane**
beside React/Vue. CSP build only (`@alpinejs/csp` pin,
vendored+licence; standard=`unsafe-eval`, floored). STACK.md: pin,
path+sha256, CSP `script-src 'self'`, EN/AR, no-JS fallback. Census
first (user Alpine skill=use-existing); kit lane=css-frameworks+
starter+`alpine.*`, no fetched skill.
Library-first: references/engineering-principles.md.

Workspace architecture: references/workspace-architecture.md
+ `tools/workspace_walk.py`; `--extras=icm` vendor rules;
human picks form/migration before moves.
