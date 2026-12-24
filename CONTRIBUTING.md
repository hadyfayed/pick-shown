# Contributing

Repo is public (MIT). Issues/PRs welcome; entry flows: references/entry-flows.md.

- Read `AGENTS.md` first — it is the contract.
- Canonical skills live in `skills/`; mirrors are generated
  (`tools/generate_mirrors.py`), never hand-edited.
- Third-party skills are fetched pinned at install, never vendored.
  Pin bumps follow `references/pin-bump-review.md`.
- Gates must pass with output attached: catalog checker, mirror
  drift, tokens compile/drift, harness/evals checkers, install
  dry-run. "Gates passed" without output is not evidence.
- Design options are presented numbered; the user picks.
  Treatments are recommendations, not silent defaults.
- Placeholders are labelled; never invent facts, metrics, or proof.

- Security reports: see SECURITY.md (private, never public issue with exploit detail).
- Support: GitHub issues with version, harness, doctor/detector output attached.
