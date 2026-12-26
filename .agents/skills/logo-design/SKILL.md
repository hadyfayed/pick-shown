---
name: logo-design
description: "Logo process wrapper: concepts, library study, audit sheets via fetched kaankiziltug skill. Use for logo exploration. Use svg-icon-logo for geometry."
allowed-tools: Read, Grep, Glob, Write, Edit, Bash
---

> **Pick Shown router** — needs kit helpers/tools/fetched rules; full kit: https://github.com/hadyfayed/pick-shown. Missing pieces? Say so, don't improvise.

# Logo Design (kit wrapper — canonical, always present)

> **Helpers:** logo/mark/icon/favicon/SVG → load `svg-icon-logo` +
> this wrapper alongside, never improvise geometry. Selection rule:
> numbered options, user picks; treatments are recommendations.

This wrapper is kit-original and **always present** in `skills/`
(canonical skill #37), so routing never depends on a fetch having
happened. The deep process/library it routes to is third-party and
**optional, fetched at install** — kit rule: third-party skills are
fetched pinned, never committed.

## Fetched library (optional)

- Source: kaankiziltug/logo-design-skill (MIT), pinned commit in
  `vendor/kaankiziltug/.pinned-commit` after
  `./install.sh` (or `tools/fetch-logo-design-skill.sh`).
- Location once fetched: `vendor/kaankiziltug/logo-design/` inside
  this skill's mirror folder (`.agents/.claude/.grok/skills/
  logo-design/vendor/…`, preserved by mirror generation). Fetched
  `SKILL.md` stores as `RULES.md`. Read `RULES.md`, `LICENSE`,
  `TRADEMARKS.md`, and `LOCAL-OVERRIDES.md` before use; never edit
  fetched files — adaptations live in this wrapper.
- **Library logos are trademark study-only** (~1,432 logos, NOT
  under MIT): study construction/category conventions; never copy,
  trace, imitate, or ship them. Shipped marks are own geometry.
- Inspect upstream scripts before running any; install never
  executes upstream code.
- If `vendor/` is missing: say so, run the kit-original route below
  (brand-identity `logo-process.md` + `svg-icon-logo` +
  `tools/mark_sheet.py`), and label library/audit steps UNVERIFIED
  until fetched. Missing vendor never blocks mark work.

## Routing

| Need | Route |
|---|---|
| Concept list, cliché audit, word map | Fetched skill if present, else `brand-identity/logo-process.md` |
| Reference-library study, logo audit, test sheets | Fetched `vendor/kaankiziltug/logo-design/` (+ LOCAL-OVERRIDES) |
| Drawing geometry, grid/primitives, render ladder | `svg-icon-logo` (always) + `tools/mark_sheet.py` sheet |
| Identity mechanism, type, palette, concept gate | `brand-identity` first/alongside |
| Family/system treatment decision | User pick: glyphs bare first, treatments T1… second |

## Kit overrides (win over fetched rules)

- **Selection rule supersedes upstream pre-selection.** Upstream
  builds 3 concepts and recommends one at a checkpoint. Here:
  generate volume, fair-test ALL strong variants (equal treatment,
  neutral order, numbered), recommendation labelled only, refine/
  commit only after the user picks. Kill only technical failures
  (illegible at 16/32px, licence-blocked, broken geometry), never
  taste. The upstream checkpoint (stop, user picks, kit only after
  pick) is kept and strengthened; `OPTIONS.md` + shown sheet
  (`tools/options_check.py`) at the gate.
- **Option rounds:** Round A directions before schema/concept lock
  vary >=2 axes; Round B refinements of the locked concept vary
  only still-free axes and are labelled as refinements
  (templates/OPTIONS.md).
- **32px sheet before presenting:** `tools/mark_sheet.py` contact
  sheet (16/32/64/256, light+dark) + critique checklist recorded
  per variant; a mark that only reads large is a technical failure.
- **Font contract:** wordmark type = Inter (FigCraft-shipped) +
  host Arabic default unless the project opted into Plex and
  installed it (README Fonts); no silent Plex in lockups.
- Our pipeline complements upstream: generation exploration +
  tracing our OWN exploration, redraw/VTracer/VectorCraft with IoU,
  segment family system (`svg-icon-logo`). Success is great SVGs
  from prompts, using whatever tools help.
