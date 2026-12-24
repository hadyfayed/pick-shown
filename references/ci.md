# CI — audit + optimization (2026-12-23)

## Before: why 14 checks

3 workflows (validate, visual, install-matrix×5 profiles) = 7 jobs.
Every workflow triggered on both `push` and `pull_request`, so a PR
branch push ran all 7 twice: **14 checks per update**, identical trees.
No concurrency cancellation: rapid pushes queued full duplicate runs.

Duplication inside jobs:
- exec-bit guard copy-pasted (validate + each install job on PR #3).
- mirrors `--check` + generate+diff in validate (second subsumes first);
  mirrors + lockfile again in every install job (×5).
- harness/rtl/tokens in both validate and visual.
- install matrix: 5 runners for ~4s of local dry-runs (measured);
  checkout+setup dominated. Detector full run ~5.4s local.

## After: 3 jobs per PR, same gates

- `push` only on `main`; `pull_request` for branches. PR = 7→3 jobs
  (validate, install, visual) and no double-run. Main push unchanged.
- `concurrency` cancel-in-progress per workflow+ref (never on main).
- install: one runner loops core/design/marketing/motion/all, each
  dry-run twice + fetch dry-runs, failures aggregate (`::group::` per
  profile keeps failure signal per profile).
- visual: path-filtered (docs/tests/tokens/workflow) — kit-code-only
  PRs skip the Playwright container pull; npm cache on lockfile.
  Deterministic harness/rtl/tokens stay in validate (ran once).
- validate: exec-bit guard once; mirror generate+diff once; all other
  gates unchanged. Detector step runs census/improvement/exec-bit
  rules automatically as those PRs land — no workflow edit needed.
- `timeout-minutes` on every job (hung job ≠ 6h burn).

Not done, deliberately:
- Detector `--changed` on PRs: full detector is ~5s; incremental
  risks missing cross-file floors for negligible saving. Revisit if
  detector exceeds ~60s.
- Path-filtering validate/install: gates are cheap and cross-cutting
  (skills/catalog/detector); a wrong path list silently skips a gate.
- Python cache: no dependencies to cache.

## Minutes estimate

Per PR update: 14 job-runs → 3 (visual only when paths match, else 2).
Runner setup (~30-60s/job) was the dominant cost, so wall-clock and
billed minutes drop roughly 4-5×; exact minutes depend on GitHub
queue/container pull, measure on first PR run.

## Blocker

GitHub App lacks `workflows` permission: snapshot push of
`.github/workflows/*` returns 403. This change needs a real
`git push` (hady/other agent) or App permission grant. Until then CI
keeps the 14-check shape; no gate was weakened to work around it.
# Giant pilot — internal, opt-in only

Giant internal opt-in, never required.

## Pin

Giant v0.2.8 (2026-12-10), official releases
github.com/giantdotbuild/giant. SHA-256 of tarballs:

- x86_64-unknown-linux-musl `3f91128545e5868917e2c9315b6bc204ec88581217dc29d5c7a25b5775a6e49f`
- aarch64-unknown-linux-musl `379f5bcd4fcb663d261fc407a53216679242200fedae2178a3f793f7f7f1b401`
- aarch64-apple-darwin `360ff10c3a0708a7ea47501a99267ee666aabd9aff741d7ed355c9457e08d0e8`
- x86_64-apple-darwin `73d941350724c579d9c5ad2330812deafe28453ef66f34014cf9921fbda753af`

Deliberate internal exception to never-run-upstream: pinned official
binary, checksum-verified before running, opt-in only.

## Measured

- `giant check` cold: 6.7s (detector 6.7s dominates; site/seo/crawl/plugins <1s)
- `giant check` no-op: 9ms, 5 cached — vs plain detector alone 6.2s
- Touch (mtime only): still cache hit — content-hash, correct
- Content change in tools/seo_check.py: `giant why seo` names the
  file, only seo reruns (51ms); revert returns to cache hit
- Unrelated README change: no-op 7ms
- `giant --verify detector`: reran, outputs match cache

## Risks

No sandbox: undeclared reads can stale-hit — inputs lists are
maintained by hand, `--verify` is the audit. Early project (v0.2.x),
config may change. Adoption gate: Windows/WSL proof, stable config,
cache-correctness fixtures in CI. Exit path: delete giant.toml,
plain commands unchanged. Fallback if Giant stalls: moon, not Buck2.
