# Change: <change-name>

<!-- Copy to changes/<change-name>/specs/<capability>/spec.md — one
     delta spec per capability the change touches. A delta spec
     says how this change alters the base specs under
     specs/<capability>/spec.md; it never rewrites them in place
     while the change is in flight. On archive (change shipped and
     accepted), fold ADDED/MODIFIED/REMOVED/RENAMED into the base
     spec, mirror the fold into spec.ar.md, retag tests, then
     retire the change directory. See references/spec-layer.md.
     Delete delta sections the change does not use; an empty
     section heading is a FLOOR. Status gates match capability
     specs: draft/clarifying = REFLEX, approved/ready = FLOOR for
     open questions, placeholders, unchecked checklist, uncovered
     ADDED/MODIFIED requirements. EN normative; AR mirror carries
     the same IDs. -->

change: <change-name>
capability: <capability>
status: draft
author: <name>
reviewer: <name — not the author>
locales: en, ar
normative: en

## Why

<The observed problem or human decision driving this change, in
one paragraph. Link the inventory/evidence; do not invent metrics.>

## Non-goals

- <What this change deliberately does not touch, especially
  neighbouring requirements a reader might expect to change.>

## Human picks

<!-- Options presented, labelled recommendation, human pick.
     An unmade pick is an open question below, never a silent
     default baked into a delta. -->

| Date | Decision | Options presented | Recommendation (labelled) | Human pick |
|---|---|---|---|---|
| <YYYY-MM-DD> | <decision> | <1/2/3 …> | <option + why> | <pick, or OPEN> |

## ADDED Requirements

<!-- New IDs only — an ADDED ID that already exists in the base
     spec is a FLOOR. Full requirement text: SHALL/MUST body plus
     GIVEN/WHEN/THEN scenarios, exactly as it will land in the
     base spec on archive. -->

### Requirement: REQ-CAP-010 — <short title>

The system SHALL <new observable behaviour>.

#### Scenario: SCN-CAP-010 — <short title>

- GIVEN <starting context>
- WHEN <action or event>
- THEN <observable outcome>

## MODIFIED Requirements

<!-- Existing ID, full replacement text — the whole requirement
     as it will read after the change, not a diff fragment or
     "same as before except…". Reviewers judge the new text
     standalone; the archive fold is then a paste, not a merge. -->

### Requirement: REQ-CAP-001 — <short title, updated if needed>

The system SHALL <complete new behaviour, replacing the base
text in full>.

#### Scenario: SCN-CAP-001 — <short title>

- GIVEN <starting context>
- WHEN <action or event>
- THEN <observable outcome>

## REMOVED Requirements

<!-- One line per removal, reason mandatory, migration expected:
     what happens to data, users, and tests that relied on it.
     The ID is retired forever, never reused. -->

- REQ-CAP-002 — Reason: <why this requirement dies>.
  Migration: <data/users/tests — what happens to each>.

## RENAMED Requirements

<!-- Rare: IDs are stable, so rename only when the old ID actively
     misleads (capability split, wrong domain word). Arrow form,
     reason recorded; retag every test/evidence reference in the
     same change. -->

- REQ-CAP-003 -> REQ-CAP-103 — Reason: <why the old ID misleads>.

## Open questions

<!-- Clarify gate: unchecked questions block approval. Answered
     questions stay checked with the answer and who decided. -->

- [ ] OPEN: <question — options, trade-off, recommendation?>
- [x] RESOLVED: <question> — <answer, decided by whom, date>.

## Review checklist

<!-- Ticked by the reviewer, who is not the author. -->

- [ ] ADDED IDs are new; MODIFIED/REMOVED/RENAMED IDs exist in base
- [ ] MODIFIED entries are full replacement text, not fragments
- [ ] REMOVED entries carry Reason + Migration; IDs retired, not reused
- [ ] Open questions empty; human picks recorded, none backfilled
- [ ] ADDED/MODIFIED REQ IDs tagged in tests/evidence
- [ ] Archive fold planned: base spec + spec.ar.md + test retags
- [ ] No placeholders left; unknown facts are open questions
