# Skill catalog — browsable index

Generated, never hand-edited: `tools/catalog.py` builds
`catalog/catalog.html` (self-contained search/filter UI, no
external assets), `catalog/catalog.md` (table), and
`catalog/catalog.json` (search/filter data) from the canonical
skills tree. Regenerate after any skill/profile/bundle change;
`tools/catalog.py --check` is the drift gate (writes nothing,
verifies every canonical skill appears in all three outputs with
a description and the search/filter hooks present).

## Sources, honestly

- `skills/*/skill.yaml` where present: title, category, kind,
  artefact, conditional trigger, neighbours. The five conditional
  routers (`ai-evals`, `i18n-qa`, `admin-backoffice`, `api-data`,
  `aso`) carry full skill.yaml; older core skills carry the
  original five fields.
- Thin routers without skill.yaml are **listed from SKILL.md
  frontmatter**, with `source: SKILL.md frontmatter` in the data —
  never silently dropped. Backfilling skill.yaml for them is a
  cataloguing nicety, not a correctness gate, because the fallback
  is explicit in every generated entry.
- Enrichment: install profiles ([profiles.json](../profiles.json)),
  bundle membership incl. conditional (`bundles.json`,
  [bundles.md](bundles.md)), evals presence
  (`evals/<skill>/evals.json`), body token estimate (~4 chars/tok,
  same estimator as `tools/skill_catalog_check.py`).

## Filters

Text search (name/title/description/artefact/trigger), kind
(`core` / `thin-router` / `conditional-router`), category,
install profile, has-evals. Conditional routers show their intake
trigger on the card: they load only on a yes, and a no is recorded
in ROUTING.md — the catalog makes that visible instead of implying
every skill is always-on.

## Relation to the budget gate

This catalog is for humans/agents browsing; the token-budget gate
stays `tools/skill_catalog_check.py` (metadata + body budgets,
mirror sync). A skill appearing here proves discoverability, not
budget compliance — run both.
