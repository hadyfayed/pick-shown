---
name: observability
description: "Use when adding logs/metrics/alerts/incident response. Use deploy for releases."
disable-model-invocation: true
allowed-tools: Read, Grep, Glob, Write, Edit, Bash
---

> **Pick Shown router** — needs kit helpers/tools/fetched rules; full kit: https://github.com/hadyfayed/pick-shown. Missing pieces? Say so, don't improvise.

# observability (thin router)

Trigger: logging, metrics, tracing, uptime, alerting, incident runbook, status page, SLOs.
Structures decision + evidence; does not invent metrics, users, or
provider facts — observed cite source/date, assumptions labelled.

## Human decisions (stop and ask)
What failure hurts users first; SLO/error budget; on-call owner + hours; data retention/cost ceiling; status communication language(s). Options by cost/coverage; human picks.

## Artefact: `OBSERVABILITY.md`
- Signal map: golden signals per service, structured logs (no secrets/PII), trace ids across boundaries
- Alert table: condition, severity, owner, runbook link, silence/escalation; alert = action or delete
- Dashboards tied to user journeys, deploy markers, EN/AR status templates
- Incident runbook: detect, declare, mitigate, communicate, postmortem with corrections log entry
- Evidence ledger + verdict; placeholders labelled in artefact.

## Gates / floors
Floor: alert with no owner/runbook; secrets/PII in logs; uptime claimed unmeasured; single-person silent failure. Provider via stack-router, pinned, exit cost noted.
Verdict `READY` only with human pick + verified evidence;
labelled gaps = `READY WITH SUBSTITUTIONS`, invented data = `NOT READY`.
EN/AR both considered; no Arabic reviewer = AR `UNVERIFIED`.
