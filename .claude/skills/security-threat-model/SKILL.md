---
name: security-threat-model
description: "Threat model: assets, actors, boundaries, abuse cases. Use before auth/payments/data flows. Use quality-gates for launch checks."
allowed-tools: Read, Grep, Glob, Write, Edit, Bash
---

> **Pick Shown router** — needs kit helpers/tools/fetched rules; full kit: https://github.com/hadyfayed/pick-shown. Missing pieces? Say so, don't improvise.

# Security threat model (thin router)

Trigger: new product/feature handling accounts, personal or
payment data, uploads, admin access, multi-tenancy, public APIs,
or AI/tool integrations — before build, and again when a boundary
changes. This skill reasons about abuse; it is not a penetration
test and never claims a system is "secure" or certified. Flag qualified
security review where stakes warrant it.

## Human decisions (stop and ask)
What data/assets actually matter and their sensitivity; who the
realistic attackers are (curious user, competitor, fraudster,
insider) vs out-of-scope nation-state theatre; risk appetite —
which residual risks the owner accepts in writing; launch blockers
vs accepted-with-date. Unknowns are labelled assumptions, not
quietly treated as safe.

## Artefact: `THREAT-MODEL.md`
- Assets + data flows: entry points, trust boundaries (browser,
  API, workers, third parties, admin), where data rests and moves.
- Threat table, one row each: actor, abuse case in plain words,
  asset hit, impact, likelihood with reasoning, mitigation in the
  build, owner, residual risk, verification evidence or
  `UNVERIFIED`. Cover at least: broken access control/tenant
  isolation, auth/session abuse, injection, file-upload abuse,
  secrets leakage, dependency/supply-chain compromise, rate-limit
  and cost abuse (incl. AI endpoints), insider/admin misuse.
- Abuse of legitimate features: scraping, spam, fake accounts,
  refund/coupon fraud — route money paths via `gulf-commerce`.
- Incident basics: detection signal, who is paged, key rotation
  and session-revocation path, breach-notification handoff to
  `legal-privacy` (PDPL/GDPR clocks are a qualified-review item).

## Gulf context
Saudi/Gulf users raise the stakes on personal-data exposure and
residency claims: state where data and backups actually live,
who at which provider can access them, and never market residency
or compliance the architecture does not deliver. EN/AR surfaces
share the same controls. Payment data stays with the licensed provider —
card data touching own servers is a floor, not a feature.

## Gates / floors
Floor: secrets in repo/client bundle; authz checked only in UI;
tenant data reachable by changing an ID; unrate-limited expensive
or auth endpoints; no owner for a high-impact row. Mitigations
verified by test/evidence in `checks/`, else `UNVERIFIED`.
`quality-gates` runs pre-launch checks; this model decides what
must be true. Verdict `READY` only with human-accepted residual
risks recorded; open high-impact row = `NOT READY`.
