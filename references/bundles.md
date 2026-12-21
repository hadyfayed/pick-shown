# Bundles + spec kernel — path composition

BMAD-style bundles, kit-original implementation: a **bundle**
composes skills + stages + artefacts + gates for one human-picked
path, so intake selects a composition instead of re-deriving it.
Data: [bundles.json](../bundles.json) (checked by
`tools/bundle_check.py`); this doc explains, the JSON decides —
bundle_check Floors when a bundle id is undocumented here.

## Bundles

| Bundle | When (human intake pick) |
|---|---|
| `marketing-site` | Marketing/product site |
| `mobile-app` | Mobile app; store distribution named at intake |
| `saas-typescript` | SaaS, TypeScript full-stack route |
| `saas-rust` | SaaS, Rust backend + TS frontend route |
| `desktop-tool` | Desktop / native-cross-platform tool |
| `api-product` | API/developer product as the offer |
| `operate-growth` | Post-launch operate cadence, composed onto any path bundle — never a substitute for one |

Each bundle in `bundles.json`: `skills` (always routed),
`conditional` (skill + intake `when` trigger + artefact),
`stages`, `artefacts`, `gates`. Composition rules:

- **Human picks the bundle** at intake (path decision); the agent
  never defaults into one. Profiles/extras follow the pick.
- **Conditional means conditional.** `ai-evals`, `i18n-qa`,
  `admin-backoffice`, `api-data`, `aso` load only when their
  intake trigger is yes; a no is recorded `not-applicable` +
  reason in ROUTING.md, never silently absent. bundle_check
  Floors a conditional-router listed always-on in any bundle.
- **Coverage is total:** every canonical skill is in ≥1 bundle
  (bundle_check Floor otherwise) — a new skill lands with a bundle
  home or not at all.
- Bundles compose, they do not fork truth: `operate-growth` adds
  stages/artefacts to a path bundle; overlapping skills route once
  in ROUTING.md.

## Spec kernel (single source of truth)

`templates/SPEC-KERNEL.md` stamps into every project as
`SPEC-KERNEL.md` (project_init stamps all templates). It holds
current truth only: identity + path/bundle + conditional answers,
problem/audience, scope/non-scope, human decisions, artefact +
evidence status, constraints/licences, open placeholders, verdict.
Other artefacts **link to the kernel, never copy it** — a fact
copied into three artefacts will disagree in two. Detail lives in
the stage artefact (COPY.md, DESIGN.md, AI-EVALS.md, …); the
kernel carries the decision + pointer + status.

## Memlog (append-only)

`templates/MEMLOG.md` stamps as `MEMLOG.md`: dated entries for
every kernel change, gate verdict, scope/cost change, and
superseded assumption, each with evidence and a `Supersedes:`
pointer. History is never rewritten — a correction is a new entry
superseding the old. Kernel + memlog change in the same commit;
a kernel edit with no memlog entry is drift.

## Gates

```sh
python3 tools/bundle_check.py                 # kit composition gate
python3 tools/bundle_check.py --fixtures      # checker test
python3 tools/bundle_check.py --project projects/<name> --bundle <id>
```

Project mode: `SPEC-KERNEL.md` present with all kernel sections,
`MEMLOG.md` present, bundle artefacts present or
waived/not-applicable/deferred-human named in kernel/STAGES/
ROUTING. Conditional artefacts are not required by bundle_check —
their trigger decides, and `tools/router_check.py` gates them
(human decisions + evidence + verdict) whenever they exist.
