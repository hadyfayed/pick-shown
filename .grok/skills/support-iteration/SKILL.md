---
name: support-iteration
description: "Use when support/feedback loops needed. Use docs-help for help content."
disable-model-invocation: true
allowed-tools: Read, Grep, Glob, Write, Edit, Bash
---

> **Pick Shown router** — needs kit helpers/tools/fetched rules; full kit: https://github.com/hadyfayed/pick-shown. Missing pieces? Say so, don't improvise.

# support-iteration (conditional router)

Trigger: launched product, support channel opening, or feedback backlog. Pre-launch no users = not-applicable+reason. Structures decision+evidence; never invents tickets, CSAT, or response times.

## Human decisions (stop and ask)
Channels + hours + languages (EN/AR coverage), response/resolution targets, escalation owner, refund/goodwill authority, data/PII handling. Present 2-3 numbered service levels with cost trade-offs; recommendation labelled; human picks.

## Artefact: `SUPPORT-ITERATION.md`
- Intake: channels, triage taxonomy, severity + SLA per class, EN/AR routing
- Macros/runbooks linked to docs-help; known-issue + status communication template
- Feedback loop: ticket themes -> FINDINGS.md rows -> fix/ship/close with evidence
- Metrics ledger: volume, first-response, resolution, CSAT source/date; placeholders labelled
- Review cadence: weekly themes, monthly SLA/quality audit, owner named

## Gates / floors
Floor: support promised with no owner/escalation; SLA claimed unmeasured; PII in tickets without retention rule; feedback collected with no loop to fixes; Arabic support claimed with no AR coverage. Verdict READY only human pick + staffed rota + measured baseline; gaps=READY WITH SUBSTITUTIONS. No Arabic reviewer = AR UNVERIFIED.

Helper: `python3 tools/router_helpers.py support "ticket text"` (severity/SLA/queue triage + EN/AR reply template).

Wiring: conditional on intake: launched product with users (references/bundles.md); artefact gated by `tools/router_check.py` when present; open items become FINDINGS.md rows — no gap rests as a label.
