# ECC adoption (2026-12-20)

MIT v2.2.3 @58749dc, 329 skills/72 agents. Exa $0.001.

## Verdicts

| ECC piece | Decision | Why / where it landed |
|---|---|---|
| AgentShield config scan (secrets, permissions, hooks, MCP, injection) | **Fold (built)** | Kit gated product code, never agent config. Own stdlib `tools/agent_config_scan.py`, detector rule `agent-config.security` (83 rules), fixtures 8/8, values redacted, never executes scanned content. Direct-use of `ecc-agentshield` via npx rejected: unpinned runner is the hazard class it scans for; own checker is ~150 lines. |
| Context-budget native-meter routing (Claude `/context`, Codex `/status`; static audit only on explicit ask, eager vs on-demand split) | **Fold** | references/token-economy.md: live usage = native meter, never estimated scan; static audit bounded/opt-in. |
| Agent-sort DAILY vs LIBRARY evidence buckets | **Fold (already mostly)** | Stage-scoped loading + bundles + profiles already do this; evidence-table discipline recorded here: DAILY needs repo evidence, LIBRARY = reachable not loaded. No new surface. |
| Skill-stocktake quick scan (changed-only, hash cache) | **Fold (partial)** | Catalog/coverage gates already run whole-kit cheaply; changed-only mode noted as future optimisation, not built — gates are seconds, complexity not earned. |
| Continuous learning / instincts (session lessons promoted to skills) | **Fold (already)** | templates/CORRECTIONS.md learn-from-corrections + FINDINGS closure; promotion needs evidence + human verdict, never auto-promote. ECC auto-learning rejected: unreviewed self-modification. |
| Unified memory handoff across harnesses | **Fold (built)** | templates/HANDOFF.md: cross-harness handoff (state, picks, blockers, next command). Hosted/CLI memory service rejected: files in repo win. |
| Plan Canvas (annotate plan in browser) | **Reject for now** | proof_sheet HTML + OPTIONS.md cover presentation; hosted annotation is product surface, revisit if publish. |
| Guided setup, hook profiles (minimal/standard/strict) | **Fold (already)** | install profiles + agent_doctor + harness matrix; never-all-on is stricter than ECC default. |
| Per-language rules packs (20 languages × 5 files) | **Direct-use on demand** | Via stack-router only: when stack picked, fetch that language's ECC rules/skills sparse, pinned commit above, MIT, rules-only, human diff review (pin-bump process). Never bundle all: catalog tax. |
| Domain skills (329: django, flutter, healthcare, defi…) | **Direct-use on demand** | Same route: stack-router candidate source, single-skill sparse fetch at pinned commit, licence recorded in LICENSES.md at fetch time. Whole-bundle install rejected: 329-skill discovery tax vs kit 37 + stage loading. |
| 72 specialist agents / 99 legacy commands | **Reject** | Skills-first already; agent-per-language duplicates stack-router + reviewers; commands are legacy shims upstream too. |
| Hooks runtime (memory persistence, enforcement) | **Fold (partial, already)** | SessionStart hooks exist; PreToolUse enforcement not adopted — harness schemas diverge, doctor/detector gates cover; revisit per-harness when schemas documented. |
| GitHub App / Pro ($19/seat), Itô compute, sponsors | **Reject** | Hosted/paid/repo-access; kit is local, pinned, no telemetry. |
| TDD 80% coverage mandate, immutability dogma | **Reject as dogma** | Engineering principles by context (references/engineering-principles.md); coverage where it pays. |

## Tokens

ECC optimises context inside a huge catalog (329 skills discovery tax,
agent-sort to trim). Kit starts small (37 skills, catalog ~1.1k tok,
stage peak ≤8k) — ECC's trimming tools solve a problem kit avoids by
never-all-on. Steal the meter routing and config scan; leave the catalog.
