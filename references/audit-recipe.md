# Read-only audit of an existing project (issue #40)

Exploration, not kit payload, is the token driver. Audit cheap:

1. **One read per skill:** `skills/<name>/checks.json` —
   `{id, what_to_look_for, file_glob, severity, kit_rule_ref}` +
   `max_read_kb` budget. Run targeted greps per check; SKILL.md is
   the prose companion, read only when a check needs judgement.
   Exceeding `max_read_kb` → report `unverified: exceeded budget`,
   never silently sprawl.
2. **Detector, audit profile:** `detector.py <repo> --profile audit
   --summary` — kit-process gates (entry-state/options/stage/
   routing/brief/census/present/completeness/layout) auto-skipped
   on established non-kit repos; no skip-noise to explain.
3. **Re-audit incremental, never full:** `detector.py <repo>
   --profile audit --changed <ref>` or `--delta prev.json`
   (save `--json=prev.json` on wave 1). Repeat waves cost the
   delta, not the repo.
4. **Dispatch deliberately:** fresh-context subagents multiply
   input (measured issue #40: ~170k input/wave, cache reads in
   millions). Repos < ~200 code files: single-agent sequential,
   one area at a time, checks.json per area. Larger: one subagent
   per area with scoped directories + output contract
   (findings: rule id, file:line, severity, evidence quote ≤1 line;
   unverified list separate). Never one agent per skill over the
   whole repo.
5. **Output contract:** real findings only, FP classes from
   issue #39 are fixed — if one fires, report it as a kit bug
   with file:line, do not pad the report explaining skips.
