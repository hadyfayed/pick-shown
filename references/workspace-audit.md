# Workspace audit (kit)
Kit ICM self-audit.
Contracts + walk gate.

The kit audited as its own ICM workspace (method:
references/workspace-architecture.md; adoption register:
references/icm-architect-adoption.md). Audit date 2026-12-21,
kit HEAD 767b01b before this change. This file is the record;
the gate is tools/workspace_walk.py run on the kit root.

## Form

Primary form: **system map** — a tree later agents edit. Nouns
are the shelves (skills/, references/, templates/, scaffolds/,
tokens/, evals/); verbs are tools/ (78 Python tools; detector.py
is the checker catalog, gate.py the stage gate, agent_doctor.py
the bootstrap gate). Change-impact index: AGENTS.md routing +
references/tools.md + references/repo-map.md; re-verify step is
the walk below plus one batched detector summary.

Secondary form: **pipeline**, but named and gated, not numbered
folders — idea→product stages 0–8 in AGENTS.md, stage-map.json,
tools/gate.py, tools/stage_load.py stage packs. Numbering kit
stages was rejected in the ICM fold; sequence lives in the gate,
not in folder names. Inside the pipeline, the primitives are
shelves (37 skills each one SKILL.md; 44 references; 32 templates;
3 scaffold paths) and catalogs that point down and store no
content (AGENTS.md routing table, references/SUMMARIES.md,
catalog/catalog.md, skills-lock.json, profiles.json,
stage-map.json — generated or machine catalogs, rebuilt by
script, never hand-edited).

Factory vs product: factory (stable, shipped, edited here) is
skills/, references/, tools/, templates/, scaffolds/, tokens/,
evals/, figcraft-plugins/, catalog/. Product (per-run, local-only,
gitignored, excluded from release archives) is projects/ and
examples/ — the walk excludes both by name, because client work
is not factory surface and must not floor the factory gate.
Generated mirrors (.agents/skills/, .claude/skills/,
.grok/skills/) are factory output, regenerated from canonical
skills/, never hand-edited; the walk's one-home check exempts
them by design. References constrain; project inputs are worked
on; the two never share a folder.

templates/ deliberately has no CONTEXT.md: tools/project_init.py
stamps every templates/*.md except README.md into
projects/<name>/, so a factory contract there would be stamped
verbatim into every project. Its contract is templates/README.md
plus this audit; a project's own contracts come from
templates/WORKSPACE-CONTEXT.md when the human picks that form.

## Invariants

1. **One folder, one job, purpose stated inside — PASS (fixed).**
   skills/, references/, tools/, scaffolds/ now each carry a
   CONTEXT.md contract (Inputs/Process/Outputs/Check, exact
   resolving paths). templates/, projects/, examples/, tokens/,
   evals/, tests/ state purpose in README.md; catalog/ and
   figcraft-plugins/ in their generated/index files.
2. **Small stable entry routes, never holds content — EXCEPTION
   (documented).** AGENTS.md is 161 lines against the ~60-line
   ICM target. It is a contract+router (process, routing, gates,
   fences, selection rule), not only a catalog; shrinking it to
   60 would fork rules into files a cold agent may not load.
   CLAUDE.md/GEMINI.md are one-line pointers, never second
   copies. The walk reports this as its single REFLEX
   (workspace.entry); detector and doctor count it in their
   detail and never floor on it. Any other entry growth is a
   finding, not covered by this exception.
3. **Numbering encodes order — PASS by substitution.** No
   numbered folders; order is stage names + gate.py verdicts +
   stage-map.json. The walk's sequence check finds no numbered
   siblings to gap-check. A designed workspace still numbers.
4. **Every working folder has a contract — PASS (fixed).** The
   four factory folders above; contract input paths resolve
   (walk workspace.links, 0 floor). templates/ exception as
   above. Product folders get contracts per project, not here.
5. **Factory vs product apart — PASS.** See Form. The split is
   enforced by .gitignore (projects/*, examples/* local-only),
   release-archive exclusion, and now the walk --exclude flags
   in detector/doctor so product state cannot mask factory rot.
6. **Every step ends at an openable check — PASS.** Script
   checks per folder contract (skill_catalog_check, stage_load
   --check, detector summary, scaffold stamp + launch/nav/
   adapter checks); human checks where taste decides (selection
   rule, stage gates WAITING-HUMAN ≠ pass). check.md verdicts
   are honoured by the walk (fail floors) in designed
   workspaces; kit gates write verdicts via gate.py/detector.
7. **Load only what the step needs, under ~8k tokens — PASS.**
   Measured contract+inputs load (walk formula): skills/ ~6,526
   tok, references/ ~5,969, tools/ ~7,367, scaffolds/ ~4,439 —
   all under 8,000, tools/ tightest because references/tools.md
   is its catalogue input; growth there trips workspace.load
   REFLEX before it silently taxes every tool edit. Stage packs
   keep the same budget for project work (stage_load --check).
8. **Plain text, linkable, one home per fact — PASS.** Markdown
   + frontmatter throughout; walk verifies every relative link
   and contract input resolves (0 floor) and no identical file
   is stored twice outside generated mirrors/templates.
9. **Status on disk; generated indexes rebuilt by script —
   PASS.** FINDINGS.md register, stage/gate verdicts, session
   stamps; SUMMARIES.md, catalog/, mirrors, tokens/generated/
   are script-built and drift-gated, never hand-edited.
10. **Instantiate by copying a template; scripts audited —
    PASS.** project_init.py stamps templates/, scaffold.py
    stamps scaffolds/, WORKSPACE-CONTEXT/MIGRATION templates
    instantiate designed workspaces. Tools are own-code stdlib;
    upstream code is fetched pinned/rules-only or rejected,
    never run on trust (ICM scripts rejected in the fold).

Walk verdict on the kit root, excluding product trees:
`python3 tools/workspace_walk.py . --exclude projects --exclude examples`
→ 0 floor, 1 reflex (invariant 2 exception above). Detector kit
branch and agent_doctor workspace-walk row run the same walk
(install-owned `figcraft`/`vendor`/`apps`/`.kit-backup` excluded),
so the audit cannot silently rot: a broken contract, dead link,
or load blowout floors the kit gate, not just this document.

## Findings fixed

- **No factory contracts.** Four factory folders had purpose
  implied by AGENTS.md/repo-map but no Inputs/Process/Outputs/
  Check a cold agent could execute. Fixed: CONTEXT.md in
  skills/, references/, tools/, scaffolds/ (templates/ excluded
  deliberately, reason recorded above).
- **Walk could not audit the kit itself.** workspace_walk.py had
  no exclusion, so local-only projects/examples (client work,
  stale fixtures) shared the factory verdict. Fixed: audit(root,
  exclude=set) + repeatable CLI --exclude NAME (bare name matches
  any component; slashed name matches a relative prefix),
  fixtures cover audit + CLI.
- **Detector kit branch only ran fixtures.** The kit's own tree
  was never walked by its own gate. Fixed: fixtures plus kit-root
  walk excluding projects/examples; walk floors record as
  workspace.* findings, entry reflex counted as the documented
  exception. Rule catalogue unchanged at 118 — no new rules.
- **Doctor had no workspace row.** Bootstrap proved session/MCP
  but not that the factory tree is navigable. Fixed:
  workspace-walk row (floor on walk floors, reflex count in
  detail, entry reflex = documented exception), fixtures cover
  exception-ok and broken-contract-floor; workspace_walk.py
  added to expected-tools.
- **Summaries budget headroom.** references/SUMMARIES.md sat at
  2,383 of 2,400 tok before this file; this audit's summary
  chunk is 42 tok (short first lines/headings by design), taking
  summaries to 2,426 — 26 over budget, plus SUMMARIES.md drift
  until regenerated. This is an evidence/audit record like
  the adoption registers stage_load already excludes from
  summaries — exclude workspace-audit.md there on regen, or
  raise SUM_BUDGET deliberately; do not trim the audit to fit.
