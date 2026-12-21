# Spec layer — capability specs, delta changes, traceability

The kit's spec layer, in our own words, folding two ideas from the
spec-driven-development world (OpenSpec-style delta changes against
per-capability base specs; SpecKit-style clarify gates and review
checklists). No upstream text or tooling is vendored: the format is
plain markdown, the checker is `tools/spec_check.py` (stdlib only),
and the templates are `templates/CAPABILITY-SPEC.md` and
`templates/CHANGE-SPEC.md`.

Why it exists: `templates/SPEC-KERNEL.md` holds project-level truth
(identity, path, decisions, verdict). It does not hold behaviour.
Behaviour — what the system SHALL do, capability by capability,
and how a change alters that behaviour — lives here, so a reviewer,
a test suite, and the next agent all read the same contract instead
of reconstructing it from chat history.

## Layout

```
specs/<capability>/spec.md        EN normative base spec
specs/<capability>/spec.ar.md     Arabic mirror, same IDs (if AR)
changes/<change>/specs/<capability>/spec.md   delta spec
tests/…  evidence/…               files tagged with REQ IDs
```

One directory per capability; capability names are short domain
words (`checkout`, `auth`, `billing`), not layers (`api`, `ui`).
A change that touches three capabilities carries three delta specs
under its `changes/<change>/` directory. Proposal/design/task
notes may sit beside them; the checker only gates the delta specs.

## Capability spec anatomy

Header fields first (`capability`, `status`, `author`, `reviewer`,
`locales`, `normative: en`), then Purpose, Non-goals, Human picks,
Requirements, Open questions, Review checklist.

- **Requirement**: `### Requirement: REQ-<CAP>-<NNN> — title`, body
  carrying the normative sentence with **SHALL** or **MUST**.
  SHOULD/MAY is a recommendation; a requirement that only SHOULD
  is a FLOOR, because nothing can fail it. One behaviour per
  requirement; split conjunctions that can fail independently.
- **Scenario**: `#### Scenario: SCN-<CAP>-<NNN> — title` nested
  under its requirement, with **GIVEN** context, **WHEN** action,
  **THEN** observable outcome. Every requirement has ≥1 scenario,
  including the failure/edge case where one exists. A THEN nobody
  can observe ("handles it gracefully") is not a scenario.
- **IDs are stable**: uppercase `REQ-`/`SCN-`, unique across the
  project, never reused after removal, never renumbered to close
  gaps. Gaps are history; renumbering breaks every test tag and
  cross-reference that ever pointed at the old ID.
- **Human picks** are recorded as presented: options, labelled
  recommendation, the human's pick. The agent never backfills a
  pick. An unmade pick is an open question, and open questions
  block approval (below).
- **Non-goals** refuse the nearest scope creep by name.

## Delta changes

A change does not edit base specs in flight. It declares, per
capability, one or more of four delta verbs (delete the sections
it does not use; an empty delta heading is a FLOOR):

| Verb | Entry form | Rules |
|---|---|---|
| ADDED | Full requirement + scenarios | ID must be new; colliding with the base is a FLOOR |
| MODIFIED | Full replacement requirement + scenarios | ID must exist in base; whole new text, never a diff fragment |
| REMOVED | `- REQ-… — Reason: … Migration: …` | Reason mandatory; ID retired forever |
| RENAMED | `- REQ-OLD -> REQ-NEW — Reason: …` | Rare; new ID must not collide; retag tests in the same change |

MODIFIED as full text is the load-bearing choice: reviewers judge
the requirement as it will read, and archiving is a paste into the
base spec, not a three-way merge. Unknown verbs (`CHANGED`,
`UPDATED`) are a FLOOR — four verbs, no synonyms, so tooling and
humans parse the same file.

**Archive**: when the change ships and is accepted, fold the delta
into `specs/<cap>/spec.md`, fold the same IDs into `spec.ar.md`,
retag tests for REMOVED/RENAMED IDs, then retire the change
directory. Until archive, base + delta together are the truth;
after archive, the base alone is.

## Status and the clarify gate

`status:` is one of `draft`, `clarifying`, `in-review`,
`approved`, `ready`, `superseded`, `archived`. Status drives
severity — the same defect is guidance while drafting and a gate
once approved:

| Finding | draft/clarifying | approved/ready |
|---|---|---|
| Open clarification question | REFLEX | FLOOR |
| Placeholder left in spec or AR mirror | REFLEX | FLOOR |
| Unchecked / missing review checklist | REFLEX | FLOOR |
| Author or reviewer unnamed | REFLEX | FLOOR |
| Requirement with no test/evidence tag | REFLEX | FLOOR |
| AR mirror missing or ID drift | REFLEX | FLOOR |
| Orphan ID tagged in tests/evidence | REFLEX | FLOOR |

Structural defects are FLOOR at any status: no SHALL/MUST, missing
GIVEN/WHEN/THEN, missing/duplicate/malformed IDs, scenario outside
a requirement, empty or unknown delta sections, REMOVED without a
reason, and **reviewer == author** — self-review is not review,
even in draft. The reviewer may be a human or a different agent;
what matters is that author and reviewer are not the same name.

The clarify gate in practice: every ambiguity that could change a
requirement is an unchecked item under Open questions
(`- [ ] OPEN: …?`, or an inline `[NEEDS CLARIFICATION: …]`).
Ask the human, record the answer checked with who decided, and
fold it into Human picks / Requirements. Approving over an open
question means the requirement was guessed; the checker floors it.

Placeholders follow kit truthfulness: a marked placeholder is
honest in a draft and a FLOOR in an approved spec. Unknown facts
become open questions with an owner, never invented prose.

## Traceability: ID coverage

Coverage is literal and deliberately narrow. A requirement counts
as covered only when its REQ ID appears in a test/evidence file
inside the target tree: under `tests/`, `test/`, `evidence/`,
`checks/`, `e2e/`, `__tests__/`, or in a `*test*` / `*evidence*` /
`*.spec.*` filename. Tag the test with the ID in a comment or the
test name itself. Mentions in implementation code, docs, or the
spec itself do not count — code claiming to implement a
requirement is not evidence that it does.

- **Uncovered REQ** (defined, never tagged): REFLEX in draft,
  FLOOR once its spec is approved/ready. REMOVED and
  RENAMED-from IDs are exempt — they are being retired.
- **Orphan ID** (tagged in tests/evidence, defined nowhere):
  REFLEX, or FLOOR when any spec in the target is approved. An
  orphan is a typo, a deleted requirement whose tests survived, or
  a spec that was never written; all three need a human answer.
- **Delta references** are checked against the base specs when the
  base is in the target (pass the project root). Checking a change
  directory alone leaves references unverified — the checker says
  so as a REFLEX rather than passing silently.

The checker proves tags exist; it cannot prove the tagged test
actually asserts the THEN. That judgement stays with the reviewer
and the checklist.

## EN normative, AR mirror

`spec.md` (EN) is normative. `spec.ar.md` mirrors it in Arabic
with **the same REQ/SCN ID set** — parity is ID-set equality, so
drift is mechanical to detect and fix. Declare `locales: en, ar`
(or `ar-mirror: required`) and the checker floors a missing or
drifted mirror once approved; EN-only projects declare
`locales: en` and owe no mirror. A mirror with no Arabic script,
or with placeholders left while EN is approved, floors. Arabic is
authored as Arabic with a named native reviewer
(references/arabic.md); no reviewer = the mirror is UNVERIFIED,
labelled as such — ID parity alone never certifies translation
quality. On any EN/AR conflict, EN wins and the mirror is fixed;
`normative:` naming anything but `en` is a FLOOR.

## Checker

```
python3 tools/spec_check.py <project-root> [--json]
python3 tools/spec_check.py --fixtures
```

Targets may be a project root (preferred — tests/ in scope), a
`specs/` or `changes/` subtree, or a single spec file (its sibling
mirror and project root are inferred). Findings are
`{rule, severity, message, path}`; exit 1 on any FLOOR, 2 on usage
errors, `--help` exits 0. Rules:

| Rule | Covers |
|---|---|
| `spec.structure` | IDs, SHALL/MUST, scenarios, delta form, placeholders, status |
| `spec.clarify` | Open clarification questions vs status |
| `spec.traceability` | Coverage tags, orphan IDs, delta-vs-base references |
| `spec.parity` | AR mirror presence, ID-set parity, normative EN |
| `spec.checklist` | Checklist presence/completion, reviewer ≠ author |

Fenced code and HTML comments are guidance, not spec text, and are
ignored — templates can show examples without gating themselves.
A target with no spec at all is a FLOOR: nothing to gate is not a
pass.

## Lifecycle, end to end

1. **Draft** the capability spec from the template; unknowns are
   open questions, options go to the human, picks are recorded.
2. **Clarify** until Open questions is empty; fold answers into
   requirements and Human picks.
3. **Review**: a reviewer who is not the author ticks the
   checklist; status becomes `approved`.
4. **Implement** against REQ IDs; tag tests/evidence as they land.
   Behaviour changes mid-flight go through a delta spec, not
   silent base edits.
5. **Change** later via `changes/<change>/` delta specs, same
   clarify/review gates, then **archive** by folding into base +
   AR mirror and retagging tests.

What the layer does not do: judge whether a requirement is the
right requirement, whether a scenario's THEN is the outcome users
need, or whether a tagged test truly asserts it. Those stay human
and reviewer judgements — the checker's job is to make sure the
contract is written, unambiguous, reviewed by someone else, and
traceable to evidence before anyone calls it approved.
