# Lights-on factory lane

A bounded loop for mechanical, checker-verifiable work, with the
lights on: a human approves entry against a named spec, an
implementer iterates inside hard caps against public scenarios, a
validator who is not the implementer records the holdout result, and
a named human reviewer approves exit. Artefacts: `factory-lane.json`
in the project (source of truth), human card from
`templates/FACTORY-LANE.md`, checker `tools/factory_lane.py`
(`init|check|attempt|verdict`, `--json`, `--fixtures`).

This is deliberately **not** a dark factory and ships **no agent
runtime**: nothing here spawns, schedules, or supervises agents, and
nothing merges. The tool reads and writes one manifest and refuses
states that break the pattern. Whoever runs the iterations — a human
with an agent in the loop, a harness session — registers each attempt
and obeys the refusals. Merge stays a human act after exit approval,
outside the lane.

## Why JSON, not Markdown

Caps arithmetic, attempt accounting, gate ordering, and scenario
hashes are exactly the things eyeballing Markdown gets wrong. The
manifest (`factory-lane/v1`) is machine-checked; the Markdown card
mirrors it for humans and is never parsed. Drift rule: manifest wins,
fix the card.

## Allowlist

`checker-fix` · `batch-variants` · `migration` · `asset-batch` ·
`codegen` · `rtl-mechanics` · `upgrade-verify`

Shared shape: success is decidable by a reproducible command, the
work is repetitive enough that iteration beats one-shot, and a wrong
result is caught by the gates rather than by taste. Anything not on
the list floors — adding a category is a human decision to extend
the allowlist in the checker, not a manifest edit.

**Taste categories are rejected outright**: `mark`, `brand`, `copy`,
`arabic-voice`, `deploy`, `security` (including variants containing
those tokens, and taste smuggled in via `scope_tags`). These are the
kit's human-pick territory — options/consultation gates
(`tools/options_check.py`), checkpoint template, user's eye decides.
A lane that drifts into taste mid-run stops (`taste-drift`) and the
taste part splits out to a human gate. Deploy and security are on
the reject list for a different reason: irreversible/blast-radius
acts get a human checkpoint per act, not a budgeted loop.

## Pattern

1. **Entry approval.** Named human, date, spec reference —
   `entry_approval {by, date, spec}`. Missing/placeholder/future-
   dated floors. No approval, no iteration; approval covers the
   named spec, not "the project".
2. **Roles named up front.** `implementer`, `validator` (optional in
   the manifest, but the holdout recorder must differ from the
   implementer and match the validator if named), `exit_reviewer`
   (named human). Naming exit before entry prevents the lane from
   shopping for a friendly reviewer at the end.
3. **Scenarios split.** Public scenarios (id + text/path + sha256)
   are what the implementer iterates against. Holdout scenarios are
   **id + sha256 only** in the manifest — the validator holds the
   text. Extra fields on a holdout entry floor; a holdout id or text
   found in the `implementer_context` file floors as a leak. The
   hash pins which holdout was used without revealing it, so the
   validator can't quietly swap in an easier one after the fact.
4. **Caps + stop conditions.** `caps {maxIterations, maxCostUsd,
   maxMinutes}` — all three, > 0, set by the human at entry. No caps
   floors; there are no silent defaults. Stop conditions must
   include at least `cap-exceeded`, `stall-3x`, `human-stop`.
5. **Attempts registered before spending.** `attempt` charges the
   declared cost/minutes against the caps and refuses — appending
   nothing — an attempt that would exceed any cap, or a 3rd
   consecutive attempt against the same `failure_signature`. Stall
   refusal is the point: two identical failures mean the approach is
   wrong, and a third identical spend buys nothing. Change approach
   (new signature, human-visible note) or escalate. The log is
   append-only and sequential; `check` floors broken numbering,
   over-cap totals, and a recorded 3x stall.
6. **Deterministic gates before judge.** Gates are an ordered list;
   deterministic gates carry a reproducible `command`, come first,
   and must pass before a judge result may be recorded. A judge
   listed before deterministic gates, or scored while they are
   pending/failed, floors. Judges assess what checkers can't
   (coherence, quality); they never substitute for a checker.
7. **Satisfaction is advisory.** An optional satisfaction score may
   be recorded as a signal. `overrides_floor: true` floors, and the
   verdict ignores satisfaction entirely — a happy score over a
   failed floor is still a failed floor (kit rule: Finish never
   compensates for Floor).
8. **Verdict.** `CONVERGED` only if deterministic gates pass **and**
   holdout pass was recorded by a validator ≠ implementer **and**
   the named exit reviewer approved exit. Gates + holdout green
   without exit approval is `WAITING-HUMAN` (exit 3) — waiting is
   not passing, same as stage gates. Self-validated holdout,
   failed/pending gates, missing holdout, or any floor is
   `NOT CONVERGED`. `auto_merge: true` floors; the verdict output
   always states merge is human-only.

## Floors

Missing/placeholder human entry approval · taste or non-allowlisted
category (incl. `scope_tags`) · holdout leak (id/text in implementer
context, or text/path fields on a holdout entry) · missing caps ·
judge before deterministic gates (order or recorded result) ·
satisfaction overriding a floor · plus: no exit reviewer/implementer,
empty public/holdout scenarios, unpinned or mismatched scenario
hashes, duplicate scenario/gate ids, deterministic gate without a
command, missing required stop conditions, attempt-log accounting
breaks (numbering, over-cap, recorded stall), `auto_merge: true`,
wrong schema. Warnings (non-blocking): exit approval by someone
other than the named reviewer, holdout pass recorded by the
implementer — both make the verdict refuse, so they surface early.

## Running one

```sh
python3 tools/factory_lane.py init projects/<name> \
  --category checker-fix --entry-by <human> --entry-date <YYYY-MM-DD> \
  --spec <spec-ref> --exit-reviewer <human> --implementer <id> \
  --validator <id> --max-iterations 5 --max-cost-usd 20 --max-minutes 120
# fill scenarios (hashes), gates (commands), implementer context file
python3 tools/factory_lane.py check projects/<name>/factory-lane.json
python3 tools/factory_lane.py attempt projects/<name>/factory-lane.json \
  --cost-usd 2 --minutes 15 --failure-signature floor:options --note "..."
# ... iterate; record gate results; validator records holdout_result ...
python3 tools/factory_lane.py verdict projects/<name>/factory-lane.json
python3 tools/factory_lane.py --fixtures   # embedded suite, prints count
```

`init` writes placeholders that floor until a human fills them —
a copied skeleton is not an approved lane. `attempt` also refuses
while the manifest floors, so a broken lane can't accumulate spend.

## Limits (what this does not prove)

- **Identity is asserted, not authenticated.** `by`/`recorded_by`
  are strings; the checker enforces separation and naming, not that
  the named human actually approved. Pair with the checkpoint
  template / run ledger where proof matters.
- **Leak check is literal.** It catches holdout ids and known holdout
  text in the one named context file. Paraphrased holdout content,
  or a second context file nobody declared, is out of reach — the
  discipline (validator holds text, implementer never sees the
  holdout file) is the real control; the checker is the tripwire.
- **Declared cost is charged.** The tool can't meter actual spend;
  under-declaring attempts defeats the caps. Declare honestly, or
  reconcile against harness billing at exit review.
- **Hashes pin, they don't judge.** A pinned holdout can still be a
  bad holdout. Scenario quality is the entry approver's call.
- **Convergence is lane-scoped.** `CONVERGED` means this spec, these
  scenarios, these gates. It is not a project verdict (`READY` etc.
  still come from the stage gates) and never a merge instruction.

## Relation to existing kit gates

The lane sits *inside* a stage, not above the process: intake,
options/consultation, and stage gates (`tools/gate.py`) still decide
path and picks; the lane only accelerates mechanical iteration once
a human has approved a spec. Its verdict vocabulary mirrors the
kit's (`WAITING-HUMAN` ≠ pass) without replacing project verdicts.
