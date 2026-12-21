# Workspace architecture

ICM fold (arXiv:2603.16021, RinDig MIT); register
references/icm-architect-adoption.md. Kit gates win.

## When this applies

The kit already *is* a folder architecture (AGENTS.md contract,
canonical skills/, stage packs, templates/, gates). This reference
covers the jobs the kit did not: designing a repeatable process
that is not idea→product (weekly report, client onboarding,
research corpus, record library), or restructuring a messy
folder/repo/vault an agent must navigate. It is not a second
process for kit projects — never renumber kit stages or fork
AGENTS.md into per-folder contracts inside a kit project.

Ladder first (don't over-structure): chat → saved prompt/skill →
folders + one agent → orchestration code. Climb only when the
rung below is automated and repeating. A workspace for a thing
done twice is scaffolding. If the job fits one saved prompt, say
so and build nothing.

## Primitives and forms

- **Sequence**: numbered folders `01_`, `02_`; each step's output
  is the next step's input.
- **Shelf**: folder of same-shaped files, each copied from one
  template (records, notes, clients).
- **Catalog**: small file that points down and stores no content
  (entry AGENTS.md, an index). Nest catalogs; each links down
  and stops.

Forms (recipes over the primitives; human picks the form;
stamp with `tools/project_init.py NAME --form <form>` — product
is the only default, a non-product form is never inferred):
pipeline (same steps, deliverable each run) · record library
(unit is an accumulating record) · knowledge bundle (product is
the knowledge; quotes checked against sources, keep-out list) ·
context map (organisation: teams/processes/data linked
consumes/produces) · system map (tree later agents edit: nouns,
verbs, change-impact index, re-verify step).

## Invariants

1. One folder, one job; purpose stated inside itself.
2. Small stable entry file routes, never holds content (~60
   lines; the kit's own AGENTS.md is a documented exception —
   it is a contract, not only a router). Other harness names
   get one-line pointers, never a second copy.
3. Numbering encodes order where sequence matters.
4. Every working folder has a contract: `CONTEXT.md` with
   Inputs (exact paths, working vs reference) / Process /
   Outputs / Check (templates/WORKSPACE-CONTEXT.md).
5. Factory vs product: stable reference (rules, voice, schema,
   templates) apart from per-run artifacts. References
   constrain; inputs are worked on.
6. Every step ends at a check a human can open: person, script,
   or small model. Non-person checks write `check.md`, first
   line `pass` or `fail: <why>`; fail stops the run.
7. Load only what the step needs: contract + references +
   inputs, under ~8,000 tokens (same budget as stage packs).
   Prevent, don't compress.
8. Plain text, linkable, queryable: markdown + frontmatter,
   relative links that resolve, one home per fact (link beats
   copy), first heading names the file's job.
9. Status lives on disk; generated indexes are rebuilt by
   script, never hand-edited.
10. Instantiate by copying a template (`_templates/`), scripts
    in `_tools/` — audited before they run, never upstream
    code executed on trust.

## Build

Extract the structure from how the owner describes the work —
their pauses are stage boundaries, their "I always check X"
becomes the Check, their "always sound like Z" becomes factory
reference. Ask only what context leaves unanswered: repeating
unit, one run start→finish, stable vs per-run, what "done"
emits, who else must find things unaided. Present form options
with trade-offs; human picks (selection rule). Scaffold the
smallest structure that carries it: three real stages beat
seven imagined ones; no empty misc buckets, no speculative
depth. Write contracts, then walk test.

## Restructure

1. Inventory before touching: tree, last touched, what refers
   to each area. No moves/deletes in this pass.
2. Find the hidden form: repeating unit, where work enters and
   leaves. Extract the skeleton; don't replace it.
3. Classify every file: catalog / contract / factory / product
   / dead. Dead proposes `_archive/`, never delete.
4. Referrer hunt before any move: internal links, sibling `../`
   paths, symlinks, and outside consumers (other repos,
   configs, scheduled jobs, hardcoded agent paths) — ask the
   owner; the tree does not name them. Live referrer = hold,
   or update every referrer in the same change.
5. Propose before moving: target tree + migration map (old
   path, new path, role, referrers) in
   templates/WORKSPACE-MIGRATION.md; human approves.
6. Migrate copy → verify → remove: tracked/backed-up first;
   case-fold collision check before any rename (CONTEXT.md
   silently overwrites context.md on macOS/Windows); parity by
   file count + content hash; leave a link where anything
   referred to the old home. Keep blank template apart from
   the filled deployment.
7. Walk test.

## Walk test (gate)

Cold, as an agent with no memory — mechanised where possible
by `tools/workspace_walk.py TARGET` (detector `workspace.*`):
entry routes within entry + ≤2 reads; every contract names
exact inputs/job/output/check; status readable from disk
including check.md verdicts; no routing file carrying content;
no fact in two places; every link/input path resolves; one
step under ~8k tokens; broken invariants explained where they
break. Fail = fix structure (move/split files), not explain
more. The human half (can a person find and check things?)
stays a human verdict — checker-clean is not the walk.

Kit stages carry the same contract shape: stage-map.json
`_contracts` (Inputs/Process/Outputs/Check per gate stage) rides
in every stage pack; completeness is gated by stage_load --check.
The kit's own audit: references/workspace-audit.md.

## Limits

Real-time multi-agent collaboration, high-concurrency serving,
automated mid-pipeline branching need framework code. This is
for sequential, checked, repeatable work. Inside the kit, the
factory lane (references/factory-lane.md) is the bounded-loop
answer; workspace architecture is the layout answer. Neither
replaces human gates: form, migration map, and any taste call
are human picks, options shown.
