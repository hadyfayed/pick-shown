# Findings register — {{PROJECT}}

**Closure rule (hady, 2026-12-20): no gaps left unclosed, no finding
left unfixed / unimproved / unoptimized, and research must end in an
adoption/action decision — never a research-only report.** Every gap,
audit/review finding, defect, and research result gets a row here the
moment it is found, and is driven to `fixed`, `improved`, or
`optimized` with evidence — or `waived-human` by a named human.
Gate: `tools/findings_check.py` (in the detector). An open row with
owner + plan is tracked, not hidden; open `floor`/`high` rows and
`waiting-human` rows (listed separately) block a `READY` project
verdict. This template floors until its placeholder row is
replaced — that is the point, same as blank ROUTING.md rows.

## Columns

- **ID** — `F-001`, sequential, never reused.
- **Finding** — what is wrong/missing, one line, observed not vibes.
- **Source** — where it was observed (audit, review, checker, sweep,
  user catch, EVIDENCE/coverage reference). Research sources say so.
- **Kind** — `gap` · `defect` · `research` · `optimization` · `risk`.
- **Severity** — `floor` (blocks readiness) · `high` · `medium` · `low`.
- **Owner** — named human or role who drives it to closure. No
  "team/TBD/unassigned".
- **Status** — exactly one of:
  - `open` — needs owner + plan (next action, not "look into it").
  - `fixed` — defect/gap closed; evidence proves it.
  - `improved` — measurably better; evidence carries the number.
  - `optimized` — measurably faster/cheaper/smaller; evidence carries
    the before→after number.
  - `waived-human` — only a human can waive; agents never waive their
    own findings. Plan cell must read exactly:
    `Waived by <human> YYYY-MM-DD: <reason>; revisit <trigger>`.
    Deferred-until-X is a waiver with a revisit trigger, not a
    separate status and not silent parking.
  - `waiting-human` — a named human owes a decision; not an open
    defect, not a closure, not a waiver. Plan cell must read
    `waiting-human: <human> — decision needed: <what>`; Date is the
    date the wait began. Counted separately from `open`; the
    detector project verdict stays NOT READY (waiting-human listed
    separately) until the human decides, then the row moves to
    `open`/`fixed`/`waived-human` with that verdict as evidence.
- **Plan / adoption decision** — open: the next action + how closure
  will be proven. Research rows (kind `research`, or source says
  research/sweep/survey/bake-off/benchmark): the decision, starting
  `adopt:` / `reject:` / `defer-human:` / `action:` — what was taken
  in, folded, built, or deliberately not taken and why. A rejected
  adoption closes as `fixed` with the decision record as evidence.
  Closed rows: what was actually done.
- **Evidence** — link/path/commit/checker output. A description is
  not evidence. Open/waived rows link where the finding is observed.
- **Date** — YYYY-MM-DD of the last status change (waiver date for
  `waived-human`, must match the plan cell).

Zero findings is a claim that needs its own evidence: delete the
placeholder row and write `Findings: none — audited YYYY-MM-DD by
<owner>` instead of leaving an empty table.

| ID | Finding | Source | Kind | Severity | Owner | Status | Plan / adoption decision | Evidence | Date |
|---|---|---|---|---|---|---|---|---|---|
| F-001 | [PLACEHOLDER: first finding, or replace with the none-attestation above] | [PLACEHOLDER: source] | gap | high | [PLACEHOLDER: owner] | open | [PLACEHOLDER: next action + how closure is proven] | [PLACEHOLDER: evidence link] | {{DATE}} |
