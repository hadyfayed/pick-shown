---
name: experimentation
description: "Use when running A/B tests/feature flags. Use analytics for event plans."
allowed-tools: Read, Grep, Glob, Write, Edit, Bash
---

> **Pick Shown router** — needs kit helpers/tools/fetched rules; full kit: https://github.com/hadyfayed/pick-shown. Missing pieces? Say so, don't improvise.

# experimentation (thin router)

Trigger: A/B test, feature flag rollout, pricing/copy variant, holdout, or 'did it work'.
Structures decision + evidence; does not invent metrics, users, or
provider facts — observed cite source/date, assumptions labelled.

## Human decisions (stop and ask)
Decision the test informs; primary metric + guardrails; minimum effect worth shipping; exposure/ramp; who can stop it. Options sized by traffic reality; human picks — no test theatre on tiny samples.

## Artefact: `EXPERIMENTS.md`
- Hypothesis, variant spec, assignment unit + persistence, flag cleanup date/owner
- Sample/duration estimate from observed traffic (labelled assumption if none), pre-registered success/stop rules
- EN/AR parity: variant in both languages or explicitly scoped, RTL checked
- Result record: effect + uncertainty, decision, flag removed or promoted; null results kept
- Evidence ledger + verdict; placeholders labelled in artefact.

## Gates / floors
Floor: peeking-then-stopping without rule; metric invented post-hoc; variant degrading price/consent honesty; stale flags. No significance claim without stated method.
Verdict `READY` only with human pick + verified evidence;
labelled gaps = `READY WITH SUBSTITUTIONS`, invented data = `NOT READY`.
EN/AR both considered; no Arabic reviewer = AR `UNVERIFIED`.
