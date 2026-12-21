# Pick Shown open-source design

Date: 2026-12-21  
Status: waiting for human review  
Scope: first public GitHub release only. Product work (MVP/alpha/beta/open-beta/production knowledge, project management, spec management, production AI software factory) starts after this release.

## Decisions already made

| Item | Decision | Status |
| --- | --- | --- |
| Working name | Pick Shown | Human pick |
| GitHub repo | `hadyfayed/pick-shown` (public) | Human pick; repo name screened free on 2026-12-21 |
| Kit-original licence | MIT | Human pick (KIT-004) |
| Domain purchase | None | Human constraint |
| Rename then publish | Yes | Human pick |
| Rename scope | Public identity now; keep internal plugin IDs and history | Human pick |
| Project folder | `/Users/hadyfayed/Projects/pick-shown` | Approved path |

This is a screen, not legal clearance. Arabic native review remains UNVERIFIED. USPTO/WIPO/SAIP live trademark searches were not completed. Adjacent product: PickShow at pickshow.day.

## Goal

Publish the current kit as a public GitHub repository under the name Pick Shown and the MIT licence, without changing product behaviour, without recording frozen lockfile hashes, and without applying `kit_upgrade.py`.

## Source and destination

- Source of truth for the copy: `/Users/hadyfayed/Downloads/esegments-design-kit-v14-live/esegments-design-kit-0.1.0`
- Leave untouched: `/Users/hadyfayed/Downloads/esegments-design-kit-v14-review/` and the original zip
- Destination: `/Users/hadyfayed/Projects/pick-shown`
- Do not copy session stamps, installed `figcraft/`, `vendor/`, `apps/`, `.kit-backup/`, or local `projects/` / `examples/` contents. Existing `.gitignore` already excludes those.

## Public identity changes

Change these to Pick Shown / `pick-shown`:

- Display name in README, AGENTS.md, `llms.txt`, install/get banners, plugin manifests
- `LICENSE` copyright line: `Copyright (c) 2026 Pick Shown`
- `LICENSES.md` kit-original licence line: record MIT as the human pick on 2026-12-21
- `NOTICE`: replace E-Segments trademark reservation with Pick Shown; keep the other listed product trademarks (cobra-term, fang-kit, git-talon, scorpion-db, raptor-stack, mantis-colony)
- Repo, zip, install-dir, and archive defaults: `pick-shown` / `pick-shown-0.1.0`
- `tools/publish.sh` repo default, zip names, and release title
- `get.sh` default archive URL and dest dir
- `.claude-plugin/plugin.json` and `marketplace.json` names
- `FINDINGS.md`: close KIT-004 as human-confirmed MIT; leave KIT-005 open until the public repo exists

## Left unchanged in this release

- Internal plugin IDs such as `dev.esegments.mark-tools`
- Historical CHANGELOG, FINDINGS, and COMMITS mentions of E-Segments
- Kit version `0.1.0`
- Third-party licences and pins
- Frozen hash recording (do not record)
- `kit_upgrade.py apply` (do not run)
- Safa Works and any kit-user intake
- Domain registration
- Product features: release-stage knowledge, project management, spec management, production factory

## GitHub publish

1. Copy the live kit into `/Users/hadyfayed/Projects/pick-shown` without overwriting this spec.
2. Apply the public identity changes.
3. `git init -b main` in the project folder.
4. Run the kit detector. Do not push if it floors.
5. Commit only when the human asks, or when publish requires a first commit after they have approved this spec and the implementation.
6. Create public repo `hadyfayed/pick-shown` with `gh` and push `main`.
7. Do not create a tagged GitHub Release or fill `get.sh` archive SHA until a later explicit publish step. First public artifact is the repo itself.
8. After the repo exists, mark KIT-005 in progress or closed only with evidence of the public URL.

`tools/publish.sh` currently refuses a dirty tree, requires a passing detector, tags `v0.1.0`, and creates a release. That full release path is out of scope for the first push. The first push is repo create + `main`.

## Verification

- `hadyfayed/pick-shown` is public and contains the renamed README/LICENSE/NOTICE
- Downloads review extract is unchanged
- Detector summary has 0 floor on the project copy
- No frozen hashes were written
- No domain was purchased
- Name/trademark/Arabic review remain labelled UNVERIFIED

## Out of scope after publish

Only after the public repo exists: design and implement MVP through production stage knowledge, project management, spec management, and a production AI software factory that keeps existing human gates.
