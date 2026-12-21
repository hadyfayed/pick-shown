# <capability> — capability spec

<!-- Copy to specs/<capability>/spec.md in the project, then replace
     every <angle-bracket> field and the CAP in the example IDs.
     EN spec.md is normative. If the project ships Arabic, mirror
     this file as spec.ar.md in the same directory: same REQ/SCN
     IDs, Arabic prose, native reviewer named below. The mirror
     never overrides the EN text; on drift, EN wins and the mirror
     is fixed. See references/spec-layer.md.
     Status drives the gates in tools/spec_check.py:
       draft / clarifying — open questions, placeholders, unchecked
         checklist and uncovered requirements are REFLEX.
       approved / ready — the same are FLOOR. Approve only after
         the clarify gate is empty and a reviewer who is not the
         author has ticked the checklist.
     IDs are stable: REQ-<CAP>-<NNN> / SCN-<CAP>-<NNN>, never
     reused, never renumbered to close gaps. A requirement that
     dies is REMOVED through a delta spec (templates/CHANGE-SPEC.md),
     not deleted here. -->

capability: <capability>
status: draft
author: <name>
reviewer: <name — not the author>
locales: en, ar
normative: en
ar-reviewer: <native reviewer name, or delete ar from locales>

## Purpose

<One paragraph: what this capability does, for whom, and the
observed problem it answers. Facts from inventory; anything not
yet known is an open question below, not invented prose.>

## Non-goals

- <What this capability deliberately does not do. Name the nearest
  tempting scope creep and refuse it here.>

## Human picks

<!-- The human decides; the agent recommends. Record options as
     presented (numbered, shown inline where visual), the labelled
     recommendation, and the pick. Never backfill a pick the human
     did not make — an unmade pick is an open question. -->

| Date | Decision | Options presented | Recommendation (labelled) | Human pick |
|---|---|---|---|---|
| <YYYY-MM-DD> | <decision> | <1/2/3 …> | <option + why> | <pick, or OPEN> |

## Requirements

<!-- One ### Requirement per behaviour. The body carries the
     normative sentence with SHALL or MUST (SHOULD/MAY is a
     recommendation, not a requirement). Every requirement has at
     least one #### Scenario with a stable SCN ID and
     GIVEN / WHEN / THEN lines whose THEN is observable — a test
     or a human can tell pass from fail without asking the author.
     Tag the proving test/evidence with the REQ ID (comment or
     test name); spec_check counts coverage from tests/evidence
     only, never from code comments. -->

### Requirement: REQ-CAP-001 — <short title>

The system SHALL <observable behaviour, one requirement per
heading; split conjunctions that can fail independently>.

#### Scenario: SCN-CAP-001 — <short title>

- GIVEN <starting context>
- WHEN <action or event>
- THEN <observable outcome>

#### Scenario: SCN-CAP-002 — <the failure/edge case>

- GIVEN <starting context>
- WHEN <invalid or boundary action>
- THEN <observable refusal or fallback>

### Requirement: REQ-CAP-002 — <short title>

The system MUST <behaviour>. <Constraints, limits, and error
behaviour belong here, not in a scenario.>

#### Scenario: SCN-CAP-003 — <short title>

- GIVEN <starting context>
- WHEN <action or event>
- THEN <observable outcome>

## Open questions

<!-- Clarify gate. Every ambiguity that could change a requirement
     is a question here, asked of the human, not guessed. While any
     box is unchecked the spec stays draft/clarifying; approving
     with an open question is a FLOOR. Answered questions stay,
     checked, with the answer and who decided — they are the audit
     trail for the human picks above. -->

- [ ] OPEN: <question — options, trade-off, recommendation?>
- [x] RESOLVED: <question> — <answer, decided by whom, date>.

## Review checklist

<!-- Ticked by the reviewer, who is not the author. Self-review
     is a FLOOR at any status. -->

- [ ] Every requirement has SHALL/MUST and ≥1 GIVEN/WHEN/THEN scenario
- [ ] IDs stable, unique, none reused from a removed requirement
- [ ] Open questions empty; human picks recorded, none backfilled
- [ ] Non-goals refuse the nearest scope creep explicitly
- [ ] Each REQ ID tagged in tests/evidence, or coverage gap named
- [ ] spec.ar.md mirrors the same IDs (or ar dropped from locales)
- [ ] No placeholders left; unknown facts are open questions
