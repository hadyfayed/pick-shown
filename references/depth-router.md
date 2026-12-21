# Adaptive depth router — lite / standard / full

Evidence: [paired-ab.md](paired-ab.md) (2026-12-21 small-brief run:
five stage packs +48% cumulative vs disciplined baseline; lite
re-run below). Tool: `tools/depth_router.py route --pages N
--languages N [--surfaces N] [--risk a,b] [--new-identity]
[--backend] [--brief "..."]` (deterministic, fixtures 13/13).

| depth | when | context | artefacts | checks |
|---|---|---|---|---|
| lite | ≤3 pages, 1 surface, ≤2 languages, no backend, no new logo/identity system, no high-risk flag | ONE pack: `stage_load.py --lite-pack` (~656 tok measured) | minimal launch-essential set only (EN/AR index, 404+ar/404, tokens.css, favicon, sitemap, robots); no registers | `detector.py --edit` on edited files + `launch_check.py` READY + `copy_check.py` |
| standard | multi-page, or new identity, or backend on one surface | cache-prefix once + stage deltas: `stage_load.py --pack-delta DIR --stages 0-intake,3-copy,4-identity,5-design,6-code,7-assets,8-launch` | per-stage artefacts, OPTIONS.md at picks | `detector.py --changed` per stage, gate at checkpoints, `--summary`+launch at end |
| full | payments/auth/regulated/health-or-financial data/checkout, ≥3 surfaces, >20 pages, backend+multi-surface | prefix + all deltas, drill to full skills/refs | every stage artefact + registers + specs | `gate.py` every stage, detector `--summary` (`--full` on launch fail), domain checkers |

Rules that do not shrink with depth: human checkpoints, selection
rule (numbered options, user picks), truthfulness/placeholder
floors, launch essentials. Lite shrinks context and artefacts,
never the user's pick. Unknown/high-risk never routes lite —
brief keywords (checkout, login, patient records, fintech, ZATCA…)
force full even if `--risk` is omitted.

Escalate one depth when: scope grows past the routed size, a
high-risk flag appears, a new logo/identity system or options are
requested, the form needs a real backend, or the same gate fails
twice.

## Pack dedupe (cache-prefix + delta)

Every stage pack used to re-carry the AGENTS selection rule,
load-only header and shared detector command. `--pack-delta`
writes `00-cache-prefix.md` (~367 tok, shared rules once,
cache-stable) plus `<stage>.delta.md` files with stage-specific
contract/excerpt/skills/templates/refs only. Measured on the five
packs of the original paired run: prefix+5 deltas ~9,674 tok vs
5 packs ~10,067 tok (−393, −3.9% cumulative; peak unchanged —
the largest delta). Delta skill shares are priced as if the
shared block were still carried, so dedupe cannot refill itself
with more outline text (first implementation did exactly that and
measured larger; fixture now gates cumulative < packs).

## Measured paired results (summary; full tables in paired-ab.md)

Small EN+AR landing, lite vs disciplined baseline: total
context+output 2,246 vs 7,999 ~tok (0.28×); with AGENTS.md
counted resident on the lite arm too, 4,447 vs 7,999 (0.56×);
launch READY vs NOT READY (9 fails). Output alone is larger
(1,588 vs 816) — launch essentials are real bytes.

Large 8-page EN+AR site, standard (prefix+7 deltas) vs
disciplined 6-skill baseline: cumulative context 13,343 vs
14,374 (0.93×), peak 2,644 vs 14,374 (0.18×), output 5,858 vs
3,226 (1.82×), total 19,201 vs 17,600 (1.09×; 1.22× with AGENTS
resident). Standard wins peak and launch READY (baseline NOT
READY, 10 fails), loses cumulative total on this size because
launch-essential output repeats per page. Do not quote the
simulated `cost_ledger.py paired` ratio as a saving; measure
with `cost_ledger.py paired-actual SPEC.json`.
