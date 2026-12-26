---
name: naming-clearance
description: "Use when naming product/company. Use brand-identity for identity."
disable-model-invocation: true
allowed-tools: Read, Grep, Glob, Write, Edit, Bash, WebSearch, WebFetch
---

> **Pick Shown router** — needs kit helpers/tools/fetched rules; full kit: https://github.com/hadyfayed/pick-shown. Missing pieces? Say so, don't improvise.

# naming-clearance (conditional router)

Trigger: new product/company/feature name, rename, or market expansion. Existing cleared name = not-applicable+reason. Structures decision+evidence; never claims legal clearance — qualified counsel decides.

## Human decisions (stop and ask)
Name job (descriptive/invented/founder), markets/languages, domains/handles budget, trademark classes/countries, deal-breakers (meaning, pronunciation, Gulf/AR connotation). Present numbered candidates fair-tested; recommendation labelled; human picks — never pre-select winner.

## Artefact: `NAMING.md`
- Candidates: origin/meaning, EN+AR pronunciation + connotation check, spelling/radio test
- Screens: domain, handles, app stores, trademark databases searched with date/source per candidate
- Conflicts: same/adjacent class hits recorded, risk rated, counsel review status
- Shortlist decision: human pick, rejected reasons, fallback candidate
- Registration plan: marks/domains/handles owner + renewal, placeholders labelled

## Gates / floors
Floor: shipping name with no trademark/domain screen; agent claiming 'cleared'; Arabic meaning unchecked for AR market; single candidate presented as decision. Verdict READY only human pick + screens + counsel sign-off recorded; else READY WITH SUBSTITUTIONS/UNVERIFIED. No Arabic reviewer = AR UNVERIFIED.

Helper: `python3 tools/router_helpers.py naming NAME...` (scoring + domain/trademark/store search URLs; screen only, never clearance).

Wiring: conditional on intake: new name needed (references/bundles.md); artefact gated by `tools/router_check.py` when present; open items become FINDINGS.md rows — no gap rests as a label.
