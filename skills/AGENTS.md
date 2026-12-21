# skills/ — canonical kit skills

Source of truth for kit-original skills. Edit here only, then run
`python3 tools/generate_mirrors.py` and commit the generated mirrors
(`.agents/skills/`, `.claude/skills/`, `.grok/skills/`) in the same
change. Never hand-edit a mirror; never commit `vendor/` subtrees or
fetched third-party skills here (fetch-on-install, gitignored).

New/changed skill: frontmatter `name` = folder (kebab-case),
description with front-loaded trigger + negative trigger naming a
neighbour skill, body <500 lines. Gate:
`python3 tools/skill_catalog_check.py --fixtures`.
