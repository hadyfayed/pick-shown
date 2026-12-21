# skills/ — canonical kit skills (shelf, factory)

Form: shelf of same-shaped skill folders, each holding one
SKILL.md; catalogued by the routing table in the entry contract.
Owner check: script (skill_catalog_check) + human pick on taste.

## Inputs

Working (this run): the one canonical skill folder being edited,
named in the task — read its SKILL.md in full; neighbour skills by
frontmatter description only, never whole-shelf load.

Reference (every run, factory):
- `../AGENTS.md` — routing table, fences, selection rule
- `AGENTS.md` — this folder's own edit rules (canonical vs mirror)
- `../skills-lock.json` — third-party pins; fetched, never vendored

## Process

1. Edit canonical `skills/<name>/SKILL.md` only; never a mirror
   (`.agents/skills/`, `.claude/skills/`, `.grok/skills/` are
   generated) and never commit `vendor/` or fetched skills here.
2. Frontmatter `name` = folder (kebab-case); description carries a
   front-loaded trigger plus a negative trigger naming a neighbour
   skill; body under 500 lines, detail pushed to references.
3. Regenerate mirrors in the same change:
   `python3 tools/generate_mirrors.py` from kit root.

## Outputs

- `skills/<name>/SKILL.md` — the edited canonical skill
- Generated mirrors under `.agents/skills/`, `.claude/skills/`,
  `.grok/skills/` — byte-derived, never hand-edited

## Check

`python3 tools/skill_catalog_check.py --fixtures` passes and
`python3 tools/detector.py . --summary` shows no new floor.
A skill that routes nowhere in AGENTS.md, or duplicates a
neighbour's trigger, is sent back — one home per capability.
