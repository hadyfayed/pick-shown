# Onboarding lite — progressive disclosure

Complexity rule: capability stays, default surface shrinks. A new
user sees 5 actions; everything else is found by need or revealed
by stage. Nothing here removes a gate, skill, or checker.

## Tiers

| Tier | Surface | When |
|---|---|---|
| L0 lite (default) | `quickstart.py` · `catalog_search.py "<need>"` (top 5) · `agent_doctor.py` · `detector.py` · `docs/site/index.html` | first run, any "where do I start / what owns X" |
| L1 path | stamped project templates (selective core+path), stage pack (`stage_load.py --pack`), profile skills for the human's picked path | after intake pick |
| L2 full | all skills/tools/references (`catalog_search.py --all`, docs site skills/tools pages, `search.py` full text, README/AGENTS in full) | stage asks, audit, kit work |

Escalation is by need/stage, never by dumping L2 at L0. Counts are
shown at L0 (docs index, `quickstart.py --surface --full`) so the
depth is honest, not hidden.

## First 5 minutes

1. `python3 tools/quickstart.py` — doctor verdict (verbatim) →
   intake prompts (path is the human's pick) → stamped project +
   `FIRST-ARTEFACT.md`. One command; `--yes --name … --idea … --path …`
   for non-interactive.
2. Doctor FLOOR still means restart-in-kit-root before in-session
   agent intake/design; quickstart scaffolds local files only and
   labels the artefact with the verdict. It never waives the gate.
3. Paste the prompt in FIRST-ARTEFACT.md step 2 into the restarted
   agent session. Find later skills by need, not by browsing.

## Catalog by need

`tools/catalog_search.py "logo" | "checkout" | "arabic qa"` ranks
skills (process owners) above tools (instruments) above references
(explanations), synonym-expanded, lite top-5 with the exact next
step. `--all`, `--kind`, `--json` expand. Full-text "where is X
decided" stays `tools/search.py` — different question, both kept
(merge proof in onboarding-measurement.md).

## Docs/gallery site

`python3 tools/docs_site.py` regenerates `docs/site/` from the kit
itself: index (L0), skills, tools, proof (EVIDENCE.md headings),
gallery, search page + `search-index.json`. Generated, never
hand-edited; `--check` verifies coverage + links. Open
`docs/site/index.html` from disk (file:// safe, no external assets)
or serve the folder statically.

## Measurement

`tools/onboarding_measure.py` re-measures steps/tokens/time
before vs after; results in references/onboarding-measurement.md.
Re-run after any onboarding change — a surface addition that
raises L0 tokens/steps needs a measured reason.
