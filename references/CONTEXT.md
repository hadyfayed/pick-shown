# references/ — kit reference shelf (factory)

Form: shelf of same-shaped reference docs; SUMMARIES.md is the
generated catalog pointing down at them, storing no content.
Owner check: script (stage_load budgets/drift) + human on truth.

## Inputs

Working (this run): the one reference being edited or added,
named in the task — check its summary chunk before touching it.

Reference (every run, factory):
- `../AGENTS.md` — contract the reference must not fork or repeat
- `SUMMARIES.md` — generated summaries; what a stage pack loads
- `repo-map.md` — where a fact already lives (one home per fact)

## Process

1. One home per fact: extend the reference that owns it, link from
   the others; never copy a rule AGENTS.md or a skill already owns.
2. First heading names the file's job. The first two non-heading
   lines become its summary (truncated at 70 chars) and its first
   five headings are listed — write both to be read cold, short.
3. Adoption/survey records are evidence, not stage drill-downs:
   stage_load excludes them from summaries by name; a new one
   needs that exclusion, not a summary-budget bump by stealth.
4. Regenerate, never hand-edit, the catalog:
   `python3 tools/stage_load.py --write-summaries` from kit root.

## Outputs

- `references/<name>.md` — the edited or new reference
- `references/SUMMARIES.md` — regenerated in the same change

## Check

`python3 tools/stage_load.py --check` passes (summaries drift +
budgets: stage peak, cumulative, summaries) and
`python3 tools/workspace_walk.py . --exclude projects --exclude examples`
shows 0 floor. A reference no stage, skill, or AGENTS.md line
routes to is dead weight — wire it in or propose archiving it.
