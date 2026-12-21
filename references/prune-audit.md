# Prune audit — goal loop round 5 (2026-12-21)

Measured on disk, keep/cut decided. Zip diet cuts only duplicates/
generated/evidence; runtime truth stays.

| Candidate | Measured | Decision |
|---|---|---|
| Template stamping all-40 | 40 templates, 59,374B | CUT default: selective core(18)+path (marketing 22), deferred listed in STATUS.md, `--full-templates` restores |
| figcraft-plugins/*.zip | 6 zips, 561,450B, wasm+manifest already ship | CUT from archives (repo keeps) |
| token-binder before/after PNGs | evidence, not runtime | CUT from archives |
| catalog/catalog.html | generated from catalog.json | CUT from archives, regenerable |
| Mirrors .agents/.claude/.grok | 243,030+244,595+245,431B vs skills 241,978B | KEEP: harnesses read different paths; generated, drift-gated; cutting breaks Claude/Grok discovery |
| Adoption refs (10) | 45,392B total | KEEP separate: licence/provenance per source; merging loses audit trail for ~11k tok never loaded by default |
| AGENTS.md | 8,440B / 8,500 budget | KEEP: contract, stage packs carry detail; trim only with gate proof |
| evals/ | 39 files, 230,804B | KEEP: trigger/regression proof; theatre risk noted, host LLM eval owed |
| references/ total | 50 files, 293,263B | KEEP: stage-loaded on demand, not resident |
| tools/ | 227 files, 2,692,658B (incl. fixtures/binaries) | KEEP: deterministic offload is the cost win |
| figcraft-plugins/ total | 43 files, 2,472,524B | KEEP wasm/manifest; zips cut above |

Rule: prune duplicates, generated artefacts, and default loading —
never provenance, mirrors a harness actually reads, or gates.
Re-measure each round; a cut needs fixture/gate proof it broke
nothing (project_init 45/45, detector 0 floor).
