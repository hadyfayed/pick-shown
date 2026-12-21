# scaffolds/ — stamped starting states (factory)

Form: shelf of path scaffolds; each is copied into a project at
stamp time and then owned by that project, never edited in place
there back into the factory.
Owner check: script (stamp + launch/adapter gates) + human pick
of path/stack at intake — a scaffold never chooses the stack.

## Inputs

Working (this run): the one scaffold being edited, named in the
task — read its README in full, its code by the files changed.

Reference (every run, factory):
- `../AGENTS.md` — intake decides path; scaffold follows the pick
- `../references/scaffolds.md` — per-path scaffold status table
- `marketing-site/README.md` — shipped static EN/AR baseline
- `adapters/README.md` — backend/auth/payments/deploy/mobile refs
- `commerce/README.md` — commerce scaffold contract

## Process

1. Edit the factory scaffold here, not a stamped copy under
   projects/ (local-only product). Placeholder facts stay labelled
   in the artefact; Arabic stays UNVERIFIED without a reviewer.
2. Keep the stamp honest: `python3 tools/scaffold.py <project>
   --path marketing-site` copies into `projects/<project>/site/`;
   anything the stamp must substitute is a named placeholder.
3. Update `../references/scaffolds.md` status in the same change
   when a scaffold ships, gaps, or changes verification.

## Outputs

- `scaffolds/<path>/` — the edited factory scaffold
- A stamped `projects/<project>/site/` only when verifying a stamp

## Check

Stamp into a scratch project and run the scaffold README's own
verify commands (marketing-site: `tools/launch_check.py` +
`tools/nav_check.py` on the stamped site; adapters:
`tools/adapter_check.py`). Detector skips scaffolds/ as starting
state — gates bite on the stamped project, so an unverified stamp
is not proof. Broken EN/AR parity or a fake-success form floors.
