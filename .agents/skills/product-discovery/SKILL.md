---
name: product-discovery
description: "Use when problem/users unvalidated. Use copywriting-voice for words."
disable-model-invocation: true
allowed-tools: Read, Grep, Glob, Write, Edit, Bash
---

> **Pick Shown router** — needs kit helpers/tools/fetched rules; full kit: https://github.com/hadyfayed/pick-shown. Missing pieces? Say so, don't improvise.

# product-discovery (conditional router)

Trigger: idea stage, unvalidated problem/users, or pivot proposed. Validated demand with evidence = not-applicable+reason in ROUTING.md. Structures decision+evidence; never invents users, interviews, or market size.

## Human decisions (stop and ask)
Who hurts, how often, current workaround + cost; riskiest assumption; kill criteria agreed before building; evidence budget/timebox; who may kill/pivot. Present 2-3 numbered bets with cost/evidence trade-offs; recommendation labelled; human picks.

## Artefact: `DISCOVERY.md`
- Problem + segment: observed evidence cited source/date, assumptions labelled, EN/AR market as shipped
- Assumption map: desirability/feasibility/viability, riskiest first, test per assumption
- Evidence ledger: interviews/data/prototype tests, n, source, consent; no cherry-picked quotes
- Kill/pivot/persist criteria set before tests; decision + date + owner recorded
- Handoff: validated scope to intake/strategy, unvalidated items as FINDINGS.md rows

## Gates / floors
Floor: building on unvalidated riskiest assumption with no test or waiver; invented users/market; interviews claimed without ledger; kill criteria written after results. Verdict READY only human pick + evidence meets criteria; gaps=READY WITH SUBSTITUTIONS, invented evidence=NOT READY. No Arabic reviewer = AR UNVERIFIED.

Helper: `python3 tools/router_helpers.py discovery --segment smb` (script+evidence log); `--check DISCOVERY.md` kill-criteria gate.
Research methods: fetched Owl-Listener rules under
`../design-review/vendor/designer-skills/` (jobs-to-be-done,
interview-script, survey-design, usability-test-plan,
qual-quant-triangulation) — templates only, evidence ledger rules above win.

Wiring: conditional on intake: problem or users unvalidated (references/bundles.md); artefact gated by `tools/router_check.py` when present; open items become FINDINGS.md rows — no gap rests as a label.

