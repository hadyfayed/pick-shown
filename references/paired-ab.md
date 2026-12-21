# Paired A/B — actual outputs (2026-12-21)

Tool: `tools/host_proof.py` (cold path, see
[cold-path-proof.md](cold-path-proof.md)); base simulation:
`tools/cost_ledger.py paired`. This file is the actual-output run
that simulation said was owed. It is **not** a blind host trial:
one agent produced both arms sequentially in one session, so kit
knowledge contaminates the baseline and authoring time/tokens of
the model itself are unmeasured. Context sizes, output sizes and
deterministic gate scores below are measured from disk
(bytes/4 = kit token convention, labelled ~tok).

## Brief (identical both arms)

Fictional Riyadh physiotherapy clinic "Wahat Physio /
واحة للعلاج الطبيعي": EN+AR landing, hero, 3 services, booking
CTA/form, footer; no invented stats/prices/ratings/testimonials,
unknown facts labelled; launch-ready static files only.
Outputs in `/tmp/ab/baseline`, `/tmp/ab/kit` (ephemeral; numbers
here are the record).

## Arms

- **Baseline (disciplined):** AGENTS.md + 3 skills
  (copywriting-voice, brand-identity, i18n-qa) + 1 ref (arabic),
  loaded upfront, one-shot write, no kit gates during authoring.
- **Kit:** stage packs only, sequential
  (`stage_load.py --path marketing-site --stage S --pack` for
  3-copy, 4-identity, 5-design, 6-code, 8-launch), one write,
  then deterministic gates (copy/launch/detector, 0 LLM tok)
  and **one** gate-driven fix round (og:locale parity +
  404 hreflang, which the packs had not surfaced).

## Context + output (~tok, bytes/4)

| | baseline | kit |
|---|---|---|
| context loaded | 28,374 B ≈ 7,094 | packs 40,965 B ≈ 10,241 cumulative; peak single pack (5-design) 11,783 B ≈ 2,946 |
| output files | 3 files, 5,513 B ≈ 1,378 | 11 files, 9,322 B ≈ 2,330 (8,916 B before fix round) |
| context+output | ≈ 8,472 | ≈ 12,571 cumulative (**+48% vs baseline**); ≈ 5,276 on a peak-pack basis |
| write batches / gate runs | 1 / 0 during authoring | 1 + 1 fix / copy+launch+detector ×2 (~1–2 s each, deterministic) |

Honest read: for a brief this small, five stage packs cost more
cumulative context than a disciplined 3-skill baseline — each pack
re-carries an AGENTS excerpt and stage contract. The kit win is
**peak** context (≈2.9k vs 7.1k loaded at once) and cache-prefix
reuse across stages/projects, not cumulative bytes on one small
job. `cost_ledger.py paired` simulated median ratio 0.45 assumed
cache reads at 10% + lower rework; this actual run does not
confirm that ratio. Do not quote 0.45 as a host saving.

## Deterministic gate scores (same gates, both arms)

| gate | baseline | kit (pre-fix → post-fix) |
|---|---|---|
| `copy_check.py` | 0 floor (3 files) | 0 floor (5 files) |
| `launch_check.py` | NOT READY, 9 fails (OG, og:locale ×2, x-default, form hook, sitemap, robots, tokens, favicon) | NOT READY 3 fails → **READY, 0 fails** |
| `detector.py --summary <dir>` | FAIL 30 floor / 2 reflex / 2 finish | FAIL 22 → **16 floor** / 4 reflex / 6 finish / 5 info |
| `ux.autocomplete` floors | 4 | 0 |

Remaining kit detector floors are process artefacts the brief
scoped out (ROUTING/STAGES waivers, INTAKE/STRATEGY/IDENTITY/
STACK/FINDINGS, copy human verdict, canvas waiver, DESIGN.md
front-matter tokens ×3) — both arms carry that class (baseline
13 stage.skipped, kit 9). On site-evidence alone (launch+copy+
nav+autocomplete) kit is clean after one fix round; baseline
is not launchable as written.

## Verdict

Kit **loses** on cumulative context+output for a small one-off
brief (+48% ~tok, more files), **wins** on launch readiness
(READY vs 9 fails), peak context, and gate-driven repair at
0 LLM tokens. Copy quality tied (0 floors both; same author).
A fair host claim still needs: fresh sessions per arm, same
model, several briefs incl. a large multi-stage one where pack
peak/cache should dominate, and model token metering — none of
which this single-agent run provides. Label: **actual outputs,
simulated isolation.**

## Re-run with adaptive depth (2026-12-21, Track A cost-lite)

Fix for the small-brief loss above: route by job size/risk
(`tools/depth_router.py`, [depth-router.md](depth-router.md)).
Lite = ONE pack (`stage_load.py --lite-pack`, ~656 tok) +
minimal launch-essential artefacts + `detector.py --edit`.
Standard = cache-prefix once + stage delta packs
(`stage_load.py --pack-delta`; shared AGENTS/selection/commands
not re-carried: prefix+5 deltas ~9,674 vs 5 packs ~10,067 tok).
Measured with `cost_ledger.py paired-actual` (bytes/4 ~tok,
context/output from disk, model authoring unmeasured, one agent
both arms — same isolation caveat as above). Outputs in
`/tmp/ab2/{baseline,lite}-small`, `/tmp/ab2/{baseline,standard}-large`
(ephemeral; numbers here are the record). One gate-driven fix
round on kit arms (dir="rtl" quoting, ar/404 counterpart,
breadcrumb aria-current — all three folded back into the lite
pack so the next lite job starts with them).

### Small brief (same Wahat Physio EN+AR landing): lite vs baseline

Baseline context identical to the first run (AGENTS + 3 skills +
arabic ref, upfront). Lite context = the single lite pack.

| ~tok | baseline | lite |
|---|---|---|
| context cumulative / peak | 7,183 / 7,183 | 658 / 658 |
| output (files) | 816 (3) | 1,588 (8) |
| total context+output | 7,999 | 2,246 (**0.28×**) |
| total with AGENTS resident both arms | 7,999 | 4,447 (**0.56×**) |
| launch_check | NOT READY, 9 fails | **READY** |
| copy_check | 0 floors | 0 floors |
| detector --summary floors | 27 | 16 (process-artefact class both arms) |

Lite is cost-neutral-or-better on the small brief under both
accounting bases, without losing launch READY — the +48%
five-pack loss is gone because a small job no longer loads five
packs. Output bytes grow (launch essentials); context shrinks
far more. Detector floors remaining on lite are the same
process-artefact class as before (registers/waivers scoped out
by lite depth), not site evidence.

### Large brief (8 pages × EN+AR, same clinic): standard vs baseline

Baseline: AGENTS + 6 skills (copywriting-voice, brand-identity,
figcraft-design, css-frameworks, frontend-code-review, i18n-qa)
+ arabic + components refs, upfront. Standard: cache-prefix +
7 deltas (0-intake, 3-copy, 4-identity, 5-design, 6-code,
7-assets, 8-launch), read sequentially.

| ~tok | baseline | standard |
|---|---|---|
| context cumulative | 14,374 | 13,343 (0.93×) |
| context peak | 14,374 | 2,644 (**0.18×**) |
| output (files) | 3,226 (17) | 5,858 (22) |
| total context+output | 17,600 | 19,201 (1.09×) |
| total with AGENTS resident both arms | 17,600 | 21,402 (1.22×) |
| launch_check | NOT READY, 10 fails | **READY** |
| detector --summary floors | 56 | 16 |

Honest read: standard wins peak (−82%) and readiness, roughly
ties cumulative context (−7%), and **loses cumulative total**
(+9%, +22% AGENTS-resident) because launch-essential head/
breadcrumb/file output repeats across 16 pages while the
baseline output is not launchable as written. Repairing the
baseline to the same READY output would cost its context +
standard's output = 20,232 ~tok vs standard 19,201 (0.95×,
pack accounting) — near parity, not a saving claim. The kit's
large-job claim is peak/cache/readiness, not cumulative bytes.
The simulated `cost_ledger.py paired` median ratio (~0.43–0.45
across runs) remains a simulation with assumed cache/rework;
**never quote it as a saving.** Fair host claim still needs
fresh sessions per arm + model metering.
