# obra/superpowers adoption (2026-12-21)

MIT, v7.1.0, pinned `522986dabe61efd8bee711a6ffe30df679cf6195`
(verified ls-remote + clone at adoption). Upstream:
<https://github.com/obra/superpowers>.

**Decision: opt-in code-stage subset only, never the whole
bundle.** `--extras=superpowers` sparse-fetches the 8 skills below
rules-only into `quality-gates/vendor/superpowers/` in every
mirror (SKILL.md installs as RULES.md, so harness discovery cannot
register them standalone; LICENSE travels with the fetch). Lock
`obra-superpowers`, optIn, MIT. In no default profile; upstream
code/scripts are never copied or run (kit rules-only rule).

## Subset (direct-use opt-in)

| Skill (`skills/<name>`) | Code-stage use |
|---|---|
| `systematic-debugging` | Bug/failure investigation before fixing |
| `verification-before-completion` | Evidence check before claiming done |
| `writing-plans` | Implementation plan for a picked task |
| `requesting-code-review` | Asking for review of finished work |
| `receiving-code-review` | Acting on review feedback |
| `using-git-worktrees` | Isolated branch workspaces |
| `finishing-a-development-branch` | Branch completion/integration |
| `dispatching-parallel-agents` | Parallel subagent dispatch |

Read only the one the task needs, through the `quality-gates`
wrapper — never resident, never as standalone triggers.

## Rejected (never fetched)

| Upstream piece | Why |
|---|---|
| `using-superpowers` bootstrap/hook | Kit bootstrap is `agent_doctor.py` + session-start; a second always-on bootstrap/hook is discovery tax and a second law beside AGENTS.md |
| Brainstorming as mandatory step | Kit intake/stage gates + human picks already own exploration; mandatory upstream brainstorming would override them |
| TDD as default | Test strategy follows the picked stack/project (stack-router, human checkpoint), never an upstream default |
| Visual companion | Telemetry — kit rule: no opaque telemetry, telemetry off |
| Auto-update | Pins move only by human diff review (references/pin-bump-review.md); nothing self-updates |

## Overrides (kit wins, always)

Recorded in `skills/quality-gates/SKILL.md`: kit doctor, stage
gates (`tools/gate.py`, WAITING-HUMAN ≠ pass), and human picks
(selection rule, consultation-first) beat every fetched rule;
telemetry off; code stage only — these rules never route design,
copy, identity, or launch decisions, and upstream "must use /
load first" triggers are void (routing is AGENTS.md + ROUTING.md).
Where a fetched rule conflicts with AGENTS.md or the wrapper, the
kit text wins; never edit fetched files in place
(`LOCAL-OVERRIDES.md` in the installed vendor tree says the same).

## Honest limits

Opt-in fetch is UNVERIFIED until first reviewed host fetch + hash
record (`computedHash: null` in skills-lock.json; frozen verify
fails closed on it, KIT-003/KIT-011 class). Pin bumps: bump
`tools/fetch-third-party-skills.sh`, `skills-lock.json`, and
LICENSES.md together after human diff review.
