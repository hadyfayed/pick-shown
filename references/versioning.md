# Versioning — Sidra owns this

Owner: **Sidra** (the kit's agent maintainer). Hady approves each
publish/tag/merge; Sidra owns the version number, the bump call,
the changelog discipline, and the release mechanics below. No
version is bumped silently in a feature PR, and no tag is cut
without hady's explicit go for that release.

## Single source of truth

`VERSION` at the repo root is the only authoritative version.
Everything else must match it, enforced by
`python3 tools/version_check.py` (also run by the detector's
proof checker on the kit target, so CI floors on drift):

- `get.sh` `KIT_VERSION` and its default release URL version
- `.claude-plugin/plugin.json` and `marketplace.json` versions
- every `vX.Y.Z` release reference in `README.md` and `llms.txt`
- `CHANGELOG.md` carries an `## Unreleased` section (below)

Historical mentions (old changelog entries, `docs/releases/`,
evidence/findings registers) are history, not drift, and are not
rewritten on a bump.

## Semver policy

Versions are `MAJOR.MINOR.PATCH`, tags are `vMAJOR.MINOR.PATCH`.
While the kit is pre-1.0 (`0.x`), the contract is still settling,
so breaking changes bump MINOR, not MAJOR:

| Change | Pre-1.0 (`0.x`) | From 1.0 |
|---|---|---|
| Breaking contract: `AGENTS.md` stage/gate contract, install/get.sh CLI, profile/path names, detector rule removal or severity raise that floors previously-clean work, skill removal/rename | MINOR | MAJOR |
| New skill, new detector rule (non-flooring for clean work), new profile/path, new opt-in extra/app, new checker/tool | MINOR if user-visible surface grows, else PATCH | MINOR |
| Bug fix, copy/docs, fixture, performance, dependency pin bump with no contract change | PATCH | PATCH |
| Security fix | PATCH, released immediately, noted as security in the changelog + release notes | PATCH |

Rules of thumb: if a receiving agent's saved project state,
routing, or a previously-passing gate can break, it is breaking.
If in doubt between MINOR and PATCH pre-1.0, choose MINOR and say
why in the changelog. 1.0 is declared when the stage contract,
install CLI, and skill roster have survived a full release cycle
without a breaking change — Sidra proposes, hady decides.

## Changelog discipline

- Every PR adds an entry under `## Unreleased` in `CHANGELOG.md`
  (what changed, why, what it breaks or proves). No entry, no merge.
- At release, `Unreleased` is renamed to
  `## vX.Y.Z — YYYY-MM-DD` and a fresh empty `Unreleased` opens.
- Release notes live in `docs/releases/vX.Y.Z.md`, written before
  the tag, honest limits included. The GitHub release uses that
  file verbatim (`tools/publish.sh`).

## Tag / release cadence

- No fixed calendar cadence. A release is cut when `Unreleased`
  holds a coherent, tested set — roughly: a MINOR when a feature
  set lands, a PATCH when fixes accumulate or a fix is urgent.
- Every release: clean `main`, detector 0 floor, CI green,
  exec bits 100755 on entry scripts, reproducible archive
  double-build check, simulated-remote get.sh test, then
  `sh tools/publish.sh --publish` on hady's go. That script pins
  the archive SHA-256 into the tagged `get.sh`, tags, pushes, and
  creates the GitHub release with zip/lite/tar.gz/SHA256SUMS/
  pinned `get.sh`/`kit-upgrade.py` assets.
- Tags are immutable. A bad release is superseded by a new PATCH,
  never re-tagged or force-pushed; the bad release's notes get a
  superseded banner.

## get.sh pinning per version

- The tagged `get.sh` defaults to its own version: `KIT_VERSION`
  equals the tag, the default URL points at that tag's release
  asset, and `DEFAULT_ARCHIVE_SHA256` pins that exact archive.
  Fetching `get.sh` from the latest tag therefore installs the
  latest release, verified.
- `--version=X.Y.Z` pins a specific older/newer release. The
  embedded SHA only covers the default version, so a non-default
  `--version` requires `--sha256` from that release's
  `SHA256SUMS.txt`; get.sh refuses unverified remote archives.
- The repo copy of `get.sh` carries an empty pin on purpose (the
  archive contains `get.sh`; it cannot hash itself). The pin is
  filled into the tagged + asset copies at publish time.

## Deprecation window

- A contract surface (skill, profile/path, CLI flag, detector
  rule, template) marked deprecated stays working for at least
  one MINOR release cycle pre-1.0 (two from 1.0), with the
  replacement named in the changelog and the deprecation warning
  printed by the relevant tool where feasible.
- Removal is a breaking change (bump per the table) and is listed
  under a `Removed` heading in that release's changelog + notes.
- Security or licence-forced removals may skip the window; the
  release notes say so plainly.

## Bump checklist (Sidra, per release)

1. Decide the bump from the table; record the reasoning in the
   release PR.
2. Update `VERSION`, `get.sh` `KIT_VERSION`, plugin manifests,
   README/llms release references; run
   `python3 tools/version_check.py` until clean.
3. Rename `Unreleased` in `CHANGELOG.md`; write
   `docs/releases/vX.Y.Z.md`.
4. Detector 0 floor, CI green, archive reproducibility +
   simulated-remote install verified.
5. Hady's go, then `sh tools/publish.sh --publish`; verify the
   live one-liner inspect-first, then core, from a temp dir.
