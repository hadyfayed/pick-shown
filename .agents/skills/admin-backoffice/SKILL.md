---
name: admin-backoffice
description: "Use when building admin/back-office tools. Use security-threat-model for threats."
disable-model-invocation: true
allowed-tools: Read, Grep, Glob, Write, Edit, Bash
---

> **Pick Shown router** — needs kit helpers/tools/fetched rules; full kit: https://github.com/hadyfayed/pick-shown. Missing pieces? Say so, don't improvise.

# admin-backoffice (conditional router)

Trigger: internal admin panel, back-office, ops console, support
tooling, moderation queue, or staff-only CRUD over product data.
No staff surface = `not-applicable` in ROUTING.md with that reason.
Admin is a product surface with higher blast radius, not a
shortcut around design, auth, or audit. Observed cite source/
date; assumptions labelled, never invented.

## Human decisions (stop and ask)
Who gets access (roles, least privilege, joiner/leaver process);
which actions are destructive or money-moving and need two-person
or confirm-with-reason; audit retention + who reads the log;
build vs buy (internal framework, hosted admin, raw DB access —
raw DB is an option only with its risks stated). Present 2-3
numbered options with cost/risk trade-offs; recommendation
labelled; human picks.

## Artefact: `ADMIN-BACKOFFICE.md`
- Role/action matrix: role x entity x action (view/create/edit/
  delete/export/impersonate), default deny, enforced server-side
- Audit log: actor, action, before/after, reason, timestamp;
  append-only, exportable, alerting on destructive/export actions
- Safety UX: confirm + type-to-confirm for irreversible, soft
  delete + restore window, bulk actions show affected count first,
  impersonation bannered, time-boxed, and logged
- Data handling: PII masking by role, export approval + watermark,
  search that cannot enumerate beyond role scope
- Ops fit: EN/AR if staff need it, keyboard-first tables, saved
  views, support escape hatch; evidence ledger + verdict,
  placeholders labelled in artefact

## Gates / floors
Floor: admin reachable without SSO/MFA where the product has it;
authorization only in the UI; destructive action with no audit
row; shared staff account; production data edited with no
before/after; export of full user table by any staff role;
impersonation silent or unlogged. Threat model via
security-threat-model before build; provider/framework via
stack-router, pinned, exit cost noted. Test with a low-privilege
account attempting every denied action — evidence, not assertion.
Verdict `READY` only with human pick + role-matrix test evidence;
labelled gaps = `READY WITH SUBSTITUTIONS`, invented access
control = `NOT READY`. EN/AR both considered; no Arabic reviewer
= AR `UNVERIFIED`.

Helper: `python3 tools/router_helpers.py admin matrix.json` (RBAC least-privilege + audit check; `--generate` deny-all template).

Wiring: conditional on intake staff-surface=yes (references/bundles.md); artefact gated by `tools/router_check.py` when present; figcraft-design/design-review own screens, frontend-code-review owns code.
