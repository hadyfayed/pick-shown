# Cold-path simulation (2026-12-21, Linux x86_64)

Automated rerun: `tools/host_proof.py --cold <zip> --work <dir>
[--install] --out HOST-PROOF.md` (host runs once; verdict PASS
only with real in-session `--session-mcp-roots` +
`--session-fingerprint`, else HOST-PENDING exit 3 / FAIL exit 1).
`tools/proof_dist.py host-proof` remains the compact in-folder
variant; host_proof adds unzip-alone, upgrade-apply on a copied
live folder, real install, MCP initialize+agent_folders+
inspect_ui, Kit UI HTTP pick roundtrip, harness-config parsing
and a free-disk preflight.

Zip: `esegments-design-kit.zip` 2,421,873 B, sha256
`12d82db3cd17aa7e2646795b3ebcba3a184568611f221ad01f55c80a0851a1c8`
(computed locally — simulation only; origin proof needs the
out-of-band hash). HEAD 62168ab.

## Steps, evidence

| step | result |
|---|---|
| unzip zip alone to clean /tmp | PASS 0.09 s |
| in-zip `sha256sum -c SHA256SUMS.txt` (938 entries) | PASS |
| upgrade copied live folder via candidate `kit-upgrade.py` check/dry/apply (managed AGENTS.md edited, references/arabic.md deleted, projects/keepme + LOCAL-NOTE added) | PASS: +1 ~1 -0, projects/local preserved, edit reverted, file restored, `.kit-backup/` written |
| `install.sh --profile=core` in /tmp | **FAIL (environment)**: /tmp is 512 MB tmpfs shared with siblings; FigCraft tarball 138 MB + extracted ~301 MB filled it, tar died mid-extract (exit 2, obscure message) |
| same install on home filesystem (labelled deviation) | PASS exit 0, ~145 s incl. download; figcraft-cli 0.21.0, stamps written, pinned vendor fetches verified |
| fresh-process `agent_doctor.py` | NOT READY as designed (no in-session roots); with stdio-derived roots+fingerprint supplied, sole floor = `workspace-walk` |
| detector on extracted candidate (pre-install) | PASS WITH NOTES, 0 floor / 97 reflex (144 rules) |
| detector on live folder **after upgrade+install** | **FAIL 23 floor** — see blocker below |
| FigCraft MCP stdio initialize + tools/list + agent_folders + inspect_ui | PASS: figcraft 0.21.0, 27 tools, roots = live folder, inspect_ui headless ok (CLI-only, not in-session) |
| Kit UI start + fetch + pick roundtrip | PASS: GET 200, /state, POST pick 303, ui-picks.json complete 2/2; fixtures 28/28. Printed token URL is redacted by this runtime, so probe ran in-process over real HTTP |
| harness configs parse (Grok .grok/config.toml, Claude .mcp.json+.claude/settings.json, Cursor .cursor/mcp.json, Codex .codex/config.toml, Gemini .gemini/settings.json, OpenCode opencode.json) | PASS all parse (JSON/TOML) |
| `proof_dist.py host-proof` in live folder | INCOMPLETE exit 1; doctor/detector steps labelled "ok" despite rc=1 — host_proof labels them FAIL |
| macOS GUI / DMG, real restarted in-session MCP | UNVERIFIED — environment-unavailable here (Linux VM, no harness session in the kit root); not claimed |

## Blocker found (fix owed, not fixed in this slice)

After a real install, the kit can never reach doctor READY:
`workspace_walk` scans the installed `figcraft/` tree and floors
21 broken relative links from FigCraft's own bundled README
(docs/mcp.md etc.), `coverage_check` floors 3 nested vendor
SKILL.md files the installer itself placed, and logo-audit
floors FigCraft's bundled SVG (embedded raster). Detector goes
0 floor (candidate) → 23 floor (installed live). Fix direction:
walk/coverage/logo-audit must exclude install-owned trees
(`figcraft/`, `vendor/`, `.kit-backup/`, fetched vendor skill
dirs) the way they already exclude projects/examples — or
install must place them where gates do not scan. Until then
every cold host ends NOT READY through no fault of theirs,
which trains users to ignore the doctor.

Second gap: install has no free-disk preflight; on a small
tmpfs it downloads 138 MB then fails in tar with no actionable
message. `tools/host_proof.py` preflights ≥600 MB; install.sh
should too.
