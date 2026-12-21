# icm-architect adoption register (KIT-050)

Source: RinDig/icm-architect — MIT (Copyright Jake Van Clief),
14,380 stars observed 2026-12-21, created 2026-07-18, head
`8bc2f5610d3843b3ffa31a142effe6b6337fef3c` (2026-10-24).
Method: Interpretable Context Methodology (Van Clief &
McDermott, arXiv:2603.16021). One SKILL.md (13.3KB) + 4
references (core/forms/system-map/bundle-from-sources) + 14
templates + 4 stdlib Python scripts (index/links/quotes/viz).
No releases; paper argues the case, no benchmark vs frameworks
— treat star count as attention, not evidence.

Script audit (read, never run upstream): index/links/quotes are
stdlib-only, no network/subprocess/eval; index writes
`_index.md`, links `--graph` writes JSONL. viz.py writes HTML
that loads cytoscape+marked from jsDelivr CDN at view time —
external dependency + unpinned-by-hash runtime code in a
deliverable. All four rejected as shipped code; the checkable
parts are reimplemented own-code in tools/workspace_walk.py.

## Verdict: fold the method, direct-use opt-in, reject scripts

| Piece | Verdict | Why / where it landed |
|---|---|---|
| Ten invariants, 3 primitives, 5 forms | Fold own-words | references/workspace-architecture.md; kit already lived most of it (AGENTS contract, stage packs ~8k, templates, gates) but had no name/form choice for non-product workspaces |
| Build mode (extract structure from dialogue) | Fold | Workspace-architecture Build; form options = human pick, smallest structure, ladder chat→prompt→folders |
| Restructure mode (classify catalog/contract/factory/product/dead, referrer hunt, migration map approval, copy-verify-remove, case-fold trap) | Fold — biggest win | Kit had no messy-folder protocol; templates/WORKSPACE-MIGRATION.md + reference. Archive-never-delete matches kit rules |
| Walk test | Fold + mechanise | tools/workspace_walk.py own code: entry/contract/links/casefold/check/load/sequence/one-home, detector workspace.* (8 rules), fixtures 10/10 |
| Factory vs product split | Fold (naming) | Kit templates/projects already separated; now explicit for any workspace |
| System map / knowledge bundle variants | Fold summary | Nouns/verbs/change-impact + quote-check/keep-out in reference; full upstream text via opt-in fetch |
| Whole skill direct-use | Opt-in `--extras=icm` | Pinned fetch rules-only into stack-router/vendor/icm-architect (SKILL.md→RULES.md, templates+references travel, LICENSE preserved). No default profile: catalog bodies at budget, workspace design is conditional work, wrapper + AGENTS win |
| scripts/ (index/links/quotes/viz) | Reject as shipped | Upstream code never run/copied per kit fence; viz CDN runtime; links/index superseded by workspace_walk.py; quotes-check idea folded as bundle rule, own implementation only if a real bundle project needs it |
| Entry file ~60 lines as law | Reject for kit itself | Kit AGENTS.md is contract+router (documented exception, checker Reflex not Floor); applies to workspaces we design |
| Numbered folders inside kit projects | Reject | Kit stages are named + gated (gate.py/stage-map); numbering is for designed workspaces, not a second sequencing system |
| "One agent replaces multi-agent framework" claim | Reject as claim | Sequential checked work only; factory lane + human gates stay; no benchmark evidence |

## Overrides (wrapper wins)

- Human picks form and approves migration map before any move
  (selection rule); upstream "infer and confirm" never moves
  files on inference alone.
- Doctor hard gate unchanged: a designed workspace still
  opens as workspace root, install/restart, in-session proof.
- EN/AR: workspace contracts/entry authored per brief language;
  Arabic UNVERIFIED without reviewer, as everywhere.
- Fetched RULES.md is reference, not a second contract: where
  it conflicts with AGENTS.md or stack-router, kit wins.
- computedHash null until reviewed host fetch + record
  (frozen fails closed, as with every extra).

Proof this commit: workspace_walk fixtures 10/10, detector
0 floor, real pinned fetch in scratch (RULES.md + references +
templates in mirrors, 0 scripts copied), install dry-run.
Host-pending: real restructure run on hady's folder (KIT-050).
