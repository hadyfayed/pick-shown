---
name: api-data
description: "Use when designing APIs/data/migrations. Use stack-router for stack."
disable-model-invocation: true
allowed-tools: Read, Grep, Glob, Write, Edit, Bash
---

> **Pick Shown router** — needs kit helpers/tools/fetched rules; full kit: https://github.com/hadyfayed/pick-shown. Missing pieces? Say so, don't improvise.

# api-data (conditional router)

Trigger: public or partner API, internal service contract, data
model/schema design, migration, import/export, webhooks, or SDK.
Static site with no data layer = `not-applicable` in ROUTING.md
with that reason. Stack/provider choice is stack-router; this
router owns contract, data integrity, and change safety. Observed
cite source/date; assumptions labelled, never invented.

## Human decisions (stop and ask)
Consumers (public, partner, first-party only) and their change
tolerance; consistency needs (strong vs eventual, per entity);
data ownership + retention/deletion duties (PDPL/GDPR where they
apply, via legal-privacy); versioning + deprecation window;
rate/cost ceilings. Present 2-3 numbered contract options
(REST/GraphQL/RPC/events as fits) with trade-offs; recommendation
labelled; human picks.

## Artefact: `API-DATA.md`
- Contract: resources/entities, fields + types, errors as data
  (code, message EN/AR where user-facing, retryable?), pagination,
  filtering/sorting, idempotency keys on unsafe retries, auth
  scopes per endpoint; spec file (OpenAPI/schema) is source of truth
- Data model: entities, keys, constraints in the database not
  only app code, indexes for named query patterns (N+1 named and
  avoided), soft vs hard delete, audit fields
- Migrations: expand-migrate-contract, backfill plan + runtime,
  rollback or forward-fix stated, tested on production-shaped data
- Webhooks/events: signing, replay, ordering, dedupe, retry
  schedule, dead-letter handling; import/export formats versioned
- Evidence ledger + verdict; placeholders labelled in artefact

## Gates / floors
Floor: breaking change shipped without version/deprecation path;
migration with no tested rollback on a data copy; secrets or PII
in URLs/logs/errors; list endpoint unpaginated or unbounded;
auth scope checked only in client; webhook accepted unsigned;
deletion request with no path through backups/exports. Contract
tests run in CI against the spec; examples in docs executed, not
hand-typed (docs-help). Provider via stack-router, pinned, exit
cost + data-export path noted before adoption.
Verdict `READY` only with human pick + contract/migration test
evidence; labelled gaps = `READY WITH SUBSTITUTIONS`, invented
consumers or volumes = `NOT READY`. EN/AR both considered for
user-facing errors; no Arabic reviewer = AR `UNVERIFIED`.

Helper: `python3 tools/router_helpers.py api spec.yaml` (contract lint: auth/errors/pagination/idempotency/versioning; JSON or YAML).

Wiring: conditional on intake API/data=yes (references/bundles.md); artefact gated by `tools/router_check.py` when present; security-threat-model owns abuse cases, observability owns contract-error alerting.
