# Continuous improvement

Sense→Decide→Build→Prove→Learn→Release.

## Sense

Rotating audits, one theme per weekly cycle. Never audit everything
at once; depth beats coverage theatre.

| Rotation | Looks for |
|---|---|
| skills census | kit skills ignored, or pulled when already held (duplicate) |
| slop | AI-default UI/copy cluster, second-order anti-slop tells |
| layout | text-everywhere, missing standard pages, default nav/footer |
| Arabic | RTL parity, shaping, bidi, letter-spacing, native UNVERIFIED |
| cost/token | stage packs re-carrying, reads, calls, small-job overhead |
| host/harness | cold install, session/MCP roots, stale kit, exec bits |
| taste | blind compare vs references; checker-clean ≠ good |
| security/licence | pins, hashes, fetched rules, licence fences, secrets |
| docs/Pages | front door one click deep, links, catalog, proof honesty |
| recreate fidelity | pages/motion/backgrounds vs original, skills actually used |
| PR review | open PRs unreviewed, stale branches, masked CI |
| CI health | red/flaky jobs, slow jobs, gates that pass broken paths |

Inputs: audits, CI + detector trends, real recreates/projects,
the other agent's PRs, FINDINGS register, hady's corrections.
No invented users/metrics — sense from evidence in the repo.

## Decide

Backlog: `IMPROVEMENT-BACKLOG.md`, seeded from FINDINGS open rows
(`tools/improvement_loop.py seed`), scored
**impact × evidence / cost** (1–5 each). Rank, don't vibes-pick.
One theme per cycle; top of queue unless a Floor/red CI preempts.

Kill criteria: no evidence after one audit pass, duplicates an
existing gate, cost > impact for two cycles, or hady kills it.
Killed is a decision, recorded — not silent rot. Stale open
>45 days floors: re-score, do, or kill.

Research ends **adopt: / reject: / defer-human: / action:** —
research-only is not closure (closure rule, hady 2026-12-20).

## Build

Branch + PR, never direct main. Tests/fixtures first where the
change is a gate. Dogfood on Pick Shown itself before claiming
it helps projects. Small diffs; one theme; FINDINGS row per gap.

## Prove

Cycle cannot close without proof in its report
(`templates/IMPROVEMENT-CYCLE.md`): tests result, CI result,
host proof or explicit `UNVERIFIED`. Before/after numbers for
improved/optimized claims. Checker-clean is not taste proof —
design work still goes to hady's eye, numbered, shown inline.

## Learn

Every correction becomes a detector rule or fixture, so the same
mistake cannot ship twice silently. Examples already banked:
options unseen → presentation Floor; copy skipped → ROUTING gate;
exec bits stripped → exec-bit guard; gulf markup scan → visible-
text fixtures. If a lesson has no gate, the cycle is not done.

## Release

Per release: version + changelog, tagged archive + get.sh SHA
filled and proven, Pages proof updated, host cold run of the
exact archive. No release claim from a stale zip.

## Cadence

- **Daily small fix** (`daily-fix`): top backlog item that fits
  a day, or red CI / open PR duty below. Ship PR, report proof.
- **Weekly audit theme** (`weekly-audit`): one rotation row,
  findings → backlog scored → fix top items same cycle.
- **PR review** (`pr-review`): see duty below; SLA same day a
  PR opens or updates, before new feature work.
- **CI fix** (`ci-fix`): red CI preempts everything, same cycle.
- **Per-release host proof** (`release`): cold run on real host.

## PR review duty (both agents)

Both kit agents review each other's PRs; author never self-merges
without hady's go. Review within the same day / next cycle start,
whichever first; stale PR >3 days is a backlog item itself.

Checklist, every PR:

- [ ] Truth: no invented metrics/users/status; placeholders labelled
- [ ] Design picks: options shown numbered inline, hady picked,
      recommendation labelled only; no silent treatment imposed
- [ ] Licence: fetched pinned, attribution, no vendored copies,
      Qwen fence, trademark/own-geometry for marks
- [ ] Tests: fixtures for new gates, negative cases floor
- [ ] Detector: 0 floor, rule-count docs updated, no gate weakened
- [ ] Exec bits: tracked `.sh` are 100755 in the PR tree
- [ ] No masked CI: green means the user path works, not that
      CI was taught to step around the breakage
- [ ] FINDINGS/CHANGELOG updated; host-pending labelled honestly

## CI fixing duty

Red CI is root-caused **same cycle**, before new work:

1. Read the failing job/step; reproduce locally first.
2. Fix root cause on the PR branch. If main itself is broken,
   say so with evidence and fix it in the PR — never weaken a
   gate to go green.
3. **Never merge red. Never mask:** switching CI to
   `bash install.sh` while `install.sh` ships 100644 greens CI
   and breaks `./install.sh` for every clone. The fix is the
   mode + a fail-closed exec-bit guard, not the workaround.
4. CI failure → FINDINGS row + fixture/guard so the class
   cannot recur silently.
5. Verify rerun green; report job names, not "CI fixed".

## Roles

- **Sidra / other agent:** sense, decide by score, build, prove,
  review each other's PRs, fix red CI. Report what each change
  added, with numbers.
- **hady:** design picks, merge go-ahead, licence/publish calls,
  taste verdicts. Nothing design-shaped commits without his pick.
- Merge is hady's go per PR; a yes to push is not a yes to merge.

## Gates

`tools/improvement_loop.py check` (in detector as `improvement.*`):
backlog rows need source/owner/status/next action, research
needs a decision, stale floors, closed cycle needs tests+CI+
host-or-UNVERIFIED and cannot close on red CI.
