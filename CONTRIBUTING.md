# Contributing

Repo is public (MIT). Issues/PRs welcome; entry flows: references/entry-flows.md.

- Read `AGENTS.md` first — it is the contract.
- Canonical skills live in `skills/`; mirrors are generated
  (`tools/generate_mirrors.py`), never hand-edited.
- Third-party skills are fetched pinned at install, never vendored.
  Pin bumps follow `references/pin-bump-review.md`.
- Run `python3 tools/selftest_all.py` before a PR: every tool's own
  self-tests, about ten seconds. CI runs the same command.
- Gates must pass with output attached: catalog checker, mirror
  drift, tokens compile/drift, harness/evals checkers, install
  dry-run. "Gates passed" without output is not evidence.
- Design options are presented numbered; the user picks.
  Treatments are recommendations, not silent defaults.
- Placeholders are labelled; never invent facts, metrics, or proof.

- Security reports: see SECURITY.md (private, never public issue with exploit detail).
- Support: GitHub issues with version, harness, doctor/detector output attached.

## Maintainer notes

### Releases

Prepare with `sh tools/publish.sh --prepare` (notes live in
`docs/releases/`). Versioning is owned by Sidra: semver and bump rules,
changelog discipline and the deprecation window are in
`references/versioning.md`. `VERSION` is the single source of truth and
`tools/version_check.py` floors drift in CI.

### Improvement loop

Continuous improvement: Sense→Decide→Build→Prove→Learn→Release,
backlog scored impact×evidence/cost, PR-review + CI-fixing duties
— [references/continuous-improvement.md](references/continuous-improvement.md),
queue in [IMPROVEMENT-BACKLOG.md](IMPROVEMENT-BACKLOG.md)
(`python3 tools/improvement_loop.py rank`).

### Repo fields

- Description: `Idea to product for AI agents — design included, human picks from shown options. EN/AR, multi-harness, detector-gated.`
- Homepage: `https://hadyfayed.github.io/pick-shown/`
- Topics: `agent-skills ai-agents design-system figcraft arabic rtl bilingual svg claude-code cursor codex grok human-in-the-loop`
- Social preview: upload `brand/derived/social-preview.png` (1280×640)
  via Settings → Social preview. GitHub has no API for it.
