# Factory lane — [PLACEHOLDER: lane title]

Human card for one lights-on factory lane. Copy to
`projects/<name>/FACTORY-LANE.md` next to `factory-lane.json`.

**The JSON manifest is the source of truth** (`factory-lane.json`,
schema `factory-lane/v1`); this card mirrors it for humans and is
never checked. Why JSON: caps arithmetic, attempt accounting, gate
ordering, and scenario hashes must be machine-checked, not eyeballed
from Markdown. If card and manifest disagree, the manifest wins —
fix the card. Pattern + limits: `references/factory-lane.md`.
Checker: `tools/factory_lane.py init|check|attempt|verdict`.

A lane is for mechanical, checker-verifiable work only, inside hard
caps, with a human at entry and exit. No dark factory, no agent
runtime, **never auto-merge** — merge is a human act after exit
approval, outside this lane.

## Entry (human approves before any iteration)

| Field | Value |
|---|---|
| Lane id / title | [PLACEHOLDER] |
| Category (allowlist only) | [PLACEHOLDER: checker-fix \| batch-variants \| migration \| asset-batch \| codegen \| rtl-mechanics \| upgrade-verify] |
| Entry approval — by / date | [PLACEHOLDER: named human] / [PLACEHOLDER: YYYY-MM-DD] |
| Spec approved | [PLACEHOLDER: spec path/reference the approval covers] |
| Implementer | [PLACEHOLDER: agent/person id] |
| Validator (≠ implementer) | [PLACEHOLDER: who records the holdout result] |
| Exit reviewer (named human) | [PLACEHOLDER] |
| Caps | [PLACEHOLDER: maxIterations / maxCostUsd / maxMinutes — all three, set by the human at entry] |
| Stop conditions | cap-exceeded · stall-3x · deterministic-floor · holdout-fail · human-stop · taste-drift |

Taste work never enters a lane: **mark, brand, copy, arabic-voice,
deploy, security** are human picks (options/consultation gates,
checkpoint template), not iterations. If the work drifts into taste
mid-lane, stop (`taste-drift`) and split it out.

## Scenarios

Public scenarios are visible to the implementer; holdout scenarios
are **hashes only** in the manifest — holdout text never appears in
the implementer-context file, this card, or any implementer-visible
file. The validator holds the holdout text and records only the
result.

| # | Public scenario id | What it proves | sha256 (in manifest) |
|---|---|---|---|
| 1 | [PLACEHOLDER] | [PLACEHOLDER] | [PLACEHOLDER: 64-hex] |

| # | Holdout scenario id | sha256 (hash only — no text here) |
|---|---|---|
| 1 | [PLACEHOLDER] | [PLACEHOLDER: 64-hex] |

Implementer context file: [PLACEHOLDER: path, e.g.
`IMPLEMENTER-CONTEXT.md` — the exact file handed to the implementer;
`check` floors if a holdout id/text appears in it]

## Gates (deterministic first, judge last)

| Order | Gate id | Kind | Command / judge | Result |
|---|---|---|---|---|
| 1 | [PLACEHOLDER] | deterministic | [PLACEHOLDER: reproducible command] | pending |
| 2 | [PLACEHOLDER] | judge | [PLACEHOLDER: who/what judges, advisory] | pending |

A judge result recorded before deterministic gates pass floors.
Satisfaction scores are advisory signals only and **never override
a floor** (`satisfaction.overrides_floor` must stay false/absent).

## Attempts log (mirror of manifest `attempts`)

Register each iteration **before** spending it:
`python3 tools/factory_lane.py attempt factory-lane.json --cost-usd N
--minutes N --failure-signature <sig> --note <why>`. Declared cost is
charged against the caps. The tool refuses (nothing appended) an
attempt that would exceed any cap, or a 3rd consecutive attempt
against the same failure signature (stall — change approach or
escalate to a human).

| # | Date | Cost USD | Minutes | Failure signature | Note |
|---|---|---|---|---|---|
| 1 | | | | | |

## Exit

| Field | Value |
|---|---|
| Deterministic gates | [PLACEHOLDER: pass/fail, checker output reference] |
| Holdout result | [PLACEHOLDER: pass/fail + recorded_by validator, ≠ implementer] |
| Exit approval — by / date | [PLACEHOLDER: the named exit reviewer] / [PLACEHOLDER: YYYY-MM-DD] |
| Verdict | [PLACEHOLDER: output of `factory_lane.py verdict` — CONVERGED \| WAITING-HUMAN \| NOT CONVERGED] |

`CONVERGED` requires all three: deterministic gates pass, holdout
pass recorded by a validator who is not the implementer, and exit
approval by the named reviewer. Gates + holdout passing without exit
approval is `WAITING-HUMAN`, never a pass. Even `CONVERGED` does not
merge anything: a human merges, or doesn't.
