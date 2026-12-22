# Skill census — inventory before pulling (KIT-081)

Receiving agents ignored kit skills, or when forced pulled a skill
they already had. Root cause: no inventory before routing. Audit
cases A1–A11 (ignore/duplicate-pull) close as follows; mirrors are
per-harness delivery by design — duplicate *loaded* roots are
detected and warned, never fixed by deleting a mirror.

`tools/skill_census.py PROJECT --stage <stage> [--harness H]
[--trigger <conditional>] --write` inventories every root that may
already supply a skill — `--have` dirs, project-local roots, kit
mirrors (only the roots harness H loads when named: cursor/muse/
opencode cross-load compat roots), home/global roots — against the
stage pack, matches by name / normalized capability / content hash,
and records one decision per needed skill in `SKILL-CENSUS.json`
(+ `.md`): use-existing (identical, or version >= kit; source
hash+path recorded, shadowed same-name copies listed), use-kit
(kit newer), pull-missing (the delta only), conflict (same name,
different content, no version order — decision owed), waived
(human + reason). Identical skill+hash in >1 loaded root is
reported as duplicate_roots; `agent_doctor.py --harness H` warns
the same way. Kit canonical `skills/` is the pull source, never
counted as already-existing. Kit skills carry no version field, so
a differing global copy is a recorded conflict, not a guessed
older/newer ordering.

- **Routing bind (A2):** `ROUTING.md` `used` must cite the census
  decision's kit/existing hash; backfilled used with no census
  entry, a waived/conflict decision, or no hash floors
  (`tools/routing_check.py`, detector routing.*).
- **Vendor (A5):** pinned third-party entries get census rows
  (pin, computedHash, installed/at-pin mirrors). Upstream skill
  already available outside the kit = use-existing, fetch skipped,
  wrapper `LOCAL-OVERRIDES.md` applies; tree without matching
  `.pinned-commit` = conflict.
- **Install/profile (A6):** `skill_census.py PROJECT
  --profile=<p>` emits the delta (profile own+vendor minus
  already-have, skipped-with-reason, tokens saved); `install.sh`
  reports it and the fetch script skips already-have vendor.
  `--frozen` disables the fetch skip (it verifies installed trees).
- **Packs (A7/A10):** `stage_load.py --pack/--pack-delta/
  --lite-pack --census SKILL-CENSUS.json` emits a pointer (source
  path + hash) instead of the body for use-existing/waived skills.
  Paths with no stage map still census first (`--need` +
  `--trigger`); no pack never means no census, and census check
  floors an unmapped path without `--need`.
  `depth_router.py route --census …` reads the census: lite pack
  delta-only, tokens saved in the plan.
- **Conditional (A8):** the 11 `disable-model-invocation` skills
  get explicit census rows (triggered / not-triggered); a triggered
  conditional skill without a decision floors. Trigger check, not
  listing presence.
- **Existing projects (A9):** `project_scan.py` signals
  skills-present roots, tags the entry state, and puts
  SKILL-CENSUS.json in gap artefacts — census before install or
  profile choice.

Gate runs `--check --stage` at every stage; detector `census.*`
(184 rules) floors missing census, ignored stage skill, duplicate
pull, unresolved conflict — plus stale kit_hash, use-existing
without source, vendor conflict, triggered conditional without
decision. Tokens saved by use-existing vs pull-all are reported.
