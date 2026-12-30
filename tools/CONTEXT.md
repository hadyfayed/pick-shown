# tools/ — kit checkers and verbs (factory)

Form: shelf of same-shaped stdlib Python tools (plus shell fetch
scripts); detector.py is the catalog that runs the checkers.
Owner check: script (fixtures + detector) + human on new rules.

## Inputs

Working (this run): the one tool being edited, named in the task
— outline first when large, read changed sections in full.

Reference (every run, factory):
- `../AGENTS.md` — gates, verdicts, token economy the tool serves
- `../references/tools.md` — tool catalogue; update its line when
  a tool's usage or gate changes, in the same change

## Process

1. Own code, stdlib only; upstream code is never copied or run.
   Read-only by default; a tool that writes says so in `--help`.
2. Every checker ships `--fixtures` self-tests covering its floor
   cases; a behaviour change without a fixture is unfinished.
3. Wire new checkers into `tools/detector.py` (rule catalogue +
   kit/project branch) or state why they stay standalone. Rule
   count changes are deliberate and recorded, never incidental.
4. Token economy: `--summary`/`--json` output an agent can act on
   in one batched call; no chatty per-file dumps by default.

## Outputs

- `tools/<name>.py` — the edited or new tool, fixtures included
- `references/tools.md` line and detector wiring, same change

## Check

The tool's `--fixtures` pass, `python3 tools/selftest_all.py` shows
0 failed (CI runs it; suites are discovered), then one batched
`python3 tools/detector.py . --summary` from kit root shows the
checker PASS with no new floor and the expected rule count.
A checker that cannot fail on its own bad fixture is sent back.
