---
name: docs-help
description: "Use when building docs/help centre. Use copywriting-voice for tone."
disable-model-invocation: true
allowed-tools: Read, Grep, Glob, Write, Edit, Bash
---

> **Pick Shown router** — needs kit helpers/tools/fetched rules; full kit: https://github.com/hadyfayed/pick-shown. Missing pieces? Say so, don't improvise.

# docs-help (thin router)

Trigger: help centre, product docs, API reference presentation, changelog, support macros.
Structures decision + evidence; does not invent metrics, users, or
provider facts — observed cite source/date, assumptions labelled.

## Human decisions (stop and ask)
Who docs serve (user, developer, admin); source of truth (code, OpenAPI, support tickets); versioning; support channel + response promise human can keep. Structure options; human picks.

## Artefact: `DOCS-HELP.md`
- Information architecture by task, search, EN/AR parity plan (authored AR, untranslated labelled)
- Every page: task, prerequisites, steps, expected result, failure recovery; screenshots real or labelled sample
- Changelog/now page maintained from releases; docs updated in same change as behaviour
- Feedback loop: was-this-helpful, ticket deflection measured via analytics, stale-page review cadence
- Evidence ledger + verdict; placeholders labelled in artefact.

## Gates / floors
Floor: docs describing unshipped features as live; copy-pasted vendor text; screenshots with real customer data; dead links (nav_check). API truth from spec/code, never hand-invented.
Verdict `READY` only with human pick + verified evidence;
labelled gaps = `READY WITH SUBSTITUTIONS`, invented data = `NOT READY`.
EN/AR both considered; no Arabic reviewer = AR `UNVERIFIED`.
