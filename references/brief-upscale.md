# Brief upscaling — 1 line in, buildable brief out

Safa failure (2026-12-20): thin fictional brief → empty facts card,
meta-placeholder copy, email label with no input. Cause: agent
waited for facts instead of enriching. A lazy/stupid 1-line brief
is normal input, not a blocker.

## Rule
Thin brief (<25 given facts) is upscaled BEFORE design:
`python3 tools/brief_upscale.py upscale "<brief>" --out
projects/<name>/BRIEF-UPSCALED.md` (add `--just-do-it` when user
says just do it / won't answer questions).

## Labels (every field, no exceptions)
- **GIVEN** — user's words verbatim.
- **INFERRED** — agent draft from category playbook (studio, SaaS,
  commerce, clinic, restaurant, app, portfolio, event, generic):
  audience, offer, jobs, pages, sections, features, draft copy
  EN+AR, confidence + reason. Editable; correct in one pass after
  first artefact.
- **PLACEHOLDER** — fact only user can supply: prices, clients,
  metrics, contact, team, dates, legal entity. Lives in
  PLACEHOLDERS.md + labelled slots. Never visible page filler,
  never invented.
- **OPTION** — colours/schema/typography/imagery numbered options
  at consultation gates; recommendation = first, user picks or
  says go (selection rule unchanged).

## Question policy
Max 3 batched questions, only if answer changes path (what is
sold/booked, who for, EN or EN/AR). Otherwise proceed with
labelled assumptions + correction checkpoint. Just-do-it mode:
zero questions, full good output, assumptions in one place.

## Enrichment sources
Category playbooks offline-first. When available: Exa category/
competitor research (economical, cited, own-words), free-asset
reference boards (`tools/free_assets.py`, reference-only mode),
naming if unnamed (working name labelled INFERRED). Research
enriches INFERRED fields; it never manufactures proof.

## Gates (detector brief.*)
- `brief.thin` FLOOR: thin brief without BRIEF-UPSCALED.md.
- `brief.meta-placeholder` FLOOR: "facts to be supplied", coming
  soon, lorem, placeholder text on page (EN+AR).
- `brief.assumptions` FLOOR: missing GIVEN/INFERRED/PLACEHOLDER/
  OPTION labelling.
Proof: `tools/brief_upscale.py proof benchmarks/brief-upscale`
— 3 one-liners (Safa studio, commerce, app) → lite EN/AR sites,
launch READY, slop 0, gallery/brief-upscale.png before/after.
