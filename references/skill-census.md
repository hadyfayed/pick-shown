# Skill census — inventory before pulling (KIT-081)

Receiving agents ignored kit skills, or when forced pulled a skill
they already had. Root cause: no inventory before routing.

`tools/skill_census.py PROJECT --stage <stage> --write` inventories
harness-available skills (`.agents/.claude/.cursor/.grok/.codex`
skills, project + home, plus `--have DIR`) against the stage pack,
matches by name / normalized capability / content hash, and records
one decision per needed skill in `SKILL-CENSUS.json` (+ `.md`):
use-existing (identical or version >= kit), use-kit (kit newer),
pull-missing (the delta only), conflict (same name, different
content, no version order — decision owed), waived (human + reason).

Gate runs `--check --stage` at every stage; detector `census.*`
(184 rules) floors missing census, ignored stage skill, duplicate
pull, unresolved conflict. Tokens saved by use-existing vs pull-all
are reported in the census. Kit canonical `skills/` is the pull
source, never counted as already-existing.
