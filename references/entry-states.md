# Existing-project entry states — scan-first intake

Projects rarely start at zero. They arrive with design but no code,
code but no content, a logo, a backend, a stale live site, a
competitor reference, a messy handover — or several at once.
**Intake is scan-first, never restart/overwrite:** before path/stack
options, run the deterministic scanner and route from what exists.

```bash
python3 tools/project_scan.py PATH --write     # folder / repo clone
python3 tools/project_scan.py --url URL        # live site (no JS; UNVERIFIED render)
python3 tools/project_scan.py PATH --reference # declared competitor/reference
python3 tools/project_scan.py PATH --check     # detector gate mode
```

`--write` emits `ENTRY-STATE.md` (templates/ENTRY-STATE.md) and
refuses to overwrite an existing one (exit 3): a human archives or
merges first. Scanning is read-only; `.env`/secret-shaped files are
noted by name only, never read. A repo URL is not cloned by the
scanner — clone (human/agent step, own account/licence) then scan
the folder; git signals (last-commit age, dirty count) are read
from the clone.

## Matrix (primary state; secondary states ride as tags)

One primary state routes the entry; every other matching state is a
tag on ENTRY-STATE.md (e.g. `design-no-code` + `copy-en-no-ar` +
`repo-no-tests-docs`). Priority: competitor-reference (reference
only) > messy-handover > live-site-stale > backend-no-frontend >
half-built-app > locale gap (copy exists, one language, design/code
present) > code-design-no-backend > design-no-code >
prototype-only > code-no-content > brief-content-no-design >
repo-no-tests-docs > tokens/brand/assets-only > complete-ish >
idea-only. Depth defaults: light = verify-and-slot (brand/tokens/
assets, clean licence), standard = audit-then-build, deep =
triage/characterize first (backend, half-built, stale, messy,
untested code); licence/messy/untested signals escalate depth,
never lighten it silently. Human may override depth on
ENTRY-STATE.md with reason.

| State | Entry stage | Depth | First artefact | Gap artefacts |
|---|---|---|---|---|
| `idea-only` | intake | standard | IDEA-ASSESSMENT.md | INTAKE.md; IDEA-ASSESSMENT.md; ROUTING.md |
| `brief-content-no-design` | copy | standard | COPY.md approval record (or TONE.md if voice undecided) | STRATEGY.md (if absent); IDENTITY.md; DESIGN.md; OPTIONS.md axes consultation |
| `design-no-code` | design | standard | DESIGN-AUDIT.md (screens, states, tokens extracted) | DESIGN.md; assets/tokens.css; COPY.md (text lifted from design, human-approved); component map |
| `code-no-content` | copy | standard | CONTENT-INVENTORY.md (every string/route, placeholder-flagged) | COPY.md EN+AR; TONE.md; STRATEGY.md (if absent) |
| `code-design-no-backend` | code | deep | API-CONTRACT.md (every call the UI makes, mocked vs real) | STACK.md backend layers; specs/<cap>/spec.md; auth/payments decisions; seed/demo data plan |
| `backend-no-frontend` | inventory | deep | API-CONTRACT.md (endpoints, auth, errors, from code/OpenAPI) | COPY.md; DESIGN.md; screen inventory from endpoints; STACK.md frontend layers |
| `brand-only` | strategy | light | STRATEGY.md (audience/offer; brand fit checked against it) | COPY.md; IDENTITY.md (logo usage/colour/type record); DESIGN.md |
| `copy-en-no-ar` | copy | standard | COPY.md Arabic section (authored, reviewer labelled) | LANGUAGE-BRIEF.md; ar/ routes or locale files; RTL check |
| `copy-ar-no-en` | copy | standard | COPY.md English section (authored from AR source of truth) | LANGUAGE-BRIEF.md; en/ routes or locale files; LTR islands |
| `live-site-stale` | inventory | deep | INVENTORY.md from site_audit.py (observed facts + stale list) | STRATEGY.md refresh; COPY.md refresh; redirect map; analytics/SEO baseline |
| `repo-no-tests-docs` | code | deep | CHARACTERIZATION.md (behaviour pinned before any refactor) | test suite (smoke first); README.md run/build/test; RUNBOOK.md if operated |
| `tokens-only` | identity | light | IDENTITY.md (tokens verified: contrast, type, licence) | DESIGN.md; COPY.md; component proof sheet |
| `assets-only` | inventory | light | ASSET-LICENCES.md (per-asset source/licence/provenance) | INVENTORY.md; IDENTITY.md if logo among assets; COPY.md |
| `prototype-only` | design | standard | PROTOTYPE-AUDIT.md (flows, screens, what was validated) | DESIGN.md; COPY.md (real text); specs/<cap>/spec.md |
| `half-built-app` | inventory | deep | TRIAGE.md (works / broken / fake / missing, per route) | FINDINGS.md rows per gap; test smoke suite; COPY.md gaps; launch checklist delta |
| `competitor-reference` | strategy | standard | BENCHMARK.md (observed patterns, own-brand translation) | STRATEGY.md; COPY.md (own words); RECREATE.md if recreate |
| `messy-handover` | inventory | deep | HANDOVER-TRIAGE.md (quarantine list + canonical-file picks) | INVENTORY.md; ASSET-LICENCES.md; FINDINGS.md rows; archive/ for superseded duplicates |
| `complete-ish` | launch | standard | LAUNCH-CHECKLIST.md delta (what remains before go-live) | quality gates evidence; analytics/operate cadence |

Per-state ordered plan, gates, and never-do list live in
`tools/project_scan.py` STATES (single source; this table is
generated from it) and are emitted into every ENTRY-STATE.md.

## Signals (deterministic, observed only)

Folder/repo: design sources (.fig/.figcraft/.sketch/.xd, Figma
design links), design-as-spec (screenshots/mockups/PDF), prototype
links/folders, brand/logo files, tokens, brief/copy (+ EN/AR locale
signals: paths, `lang=`, Arabic script), frontend (components,
HTML, framework deps), backend (api/server dirs, OpenAPI, framework
markers), tests, docs, assets/fonts/media, live markers (CNAME,
deploy config, sitemap), reference/competitor folders, messy
signals (final-final, `(1)`, untitled, archives, duplicate
basenames), TODO/placeholder density, stale signals (old copyright,
lorem, last commit >365d). URL: title, lang, Arabic text, images,
logo reference, copyright/lorem staleness — no JS execution, so
rendered state is labelled UNVERIFIED until site_audit/browser.
Stamped kit templates (placeholder registers) are not existing
assets; real content in COPY.md/DESIGN.md is. Declared inputs
(`--reference`, `--goal`) are recorded as declared, not observed.

## Reuse vs redo (per dimension, human confirms)

- **reuse** — approved copy, tested code: truth, keep green.
- **reuse-with-audit** — design source, brand, tokens, untested
  code/backend, live site, assets: verify (screens/states, vector
  master, contrast/licence, contract/auth, URLs/SEO, provenance)
  before building on it.
- **redo-as-source** — screenshots/PDF/prototype: a spec to rebuild
  from in FigCraft, never transcribed or shipped as-is.
- **reference-only** — competitor/reference: study patterns, never
  reuse copy, assets, logo, or trade dress.
Redoing reusable work needs a recorded reason on ENTRY-STATE.md;
"starting fresh is cleaner" is not one.

## Skipped stages need evidence

A stage is a skip *candidate* only with artefact evidence (approved
copy -> copy; SVG logo -> identity; design source -> design; tested
code -> code; licensed assets -> assets; brief -> strategy).
Screenshots do not skip design, a raster logo does not skip
identity, untested code does not skip code. Candidates are listed
with evidence and stay **waiting-human** until a named human
confirms on ENTRY-STATE.md — nothing auto-skips, and STAGES.md
waivers still apply for stages with no candidate.

## Licence / provenance

Every existing asset gets source + licence in ASSET-LICENCES.md
before shipping; unknown provenance = quarantine. Stock-shaped
filenames (unsplash/pexels/shutterstock…), font files, and
AI-generated assets are flagged by the scan for licence/model
recording. Competitor/reference material never ships. Handover
material: canonical version per artefact is a human pick; the rest
moves to `archive/`, nothing is deleted during intake.

## Gate

Detector checker `entry-state` (rule `entry-state.scan`, FLOOR):
a project/site target with existing-asset signals but no valid
ENTRY-STATE.md floors; template placeholders, unknown state, or
missing reuse/licence sections floor; fingerprint drift since the
scan is REFLEX (re-scan before trusting reuse/redo). Kit target
exempt; idea-only/stamped-template projects do not trigger it.
Fixtures: `tools/project_scan.py --fixtures` (28 cases incl. six
committed samples in tools/fixtures/entry-states/).
