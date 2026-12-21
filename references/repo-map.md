# Repo map (reference — not always-on)

Moved out of AGENTS.md in the Phase A diet (N4): inventory detail is
loaded on demand, not taxed every turn. AGENTS.md keeps routing, rules,
and fences.

```
.
├── AGENTS.md               contract: routing/rules/fences (always-on)
├── CLAUDE.md               @AGENTS.md import (Claude Code)
├── GEMINI.md               @./AGENTS.md import (Gemini; see clients.md)
├── README.md               human quickstart
├── LICENSES.md             fetched/folded/excluded licences + reasoning
├── skills-lock.json        third-party pins + computed hashes (N2)
├── profiles.json           install profiles core/design/marketing/motion/all (N3)
├── install.sh              FigCraft download+verify, mirrors, fetches
├── references/             this folder: repo-map, tools, clients (harnesses), modalities, pin-bump-review
├── tokens/                 DTCG 2025.10 SSOT + generated/ CSS/Tailwind/TS/FigCraft vars (N7)
├── tests/                  Playwright visual/axe/RTL harness, matrix.json, fixtures (N8)
├── evals/                  per-skill evals.json scaffold + schema (checker-validated)
├── skills/                 CANONICAL kit-original skills (source of truth)
│   ├── figcraft-design/    canvas design, DESIGN.md → rendered proof
│   ├── brand-identity/     logo/mark, type, palette, identity gates
│   ├── svg-icon-logo/      HELPER: SVG icons/logos for every skill
│   ├── copywriting-voice/  positioning, tone, page/product copy
│   ├── design-review/      critique/polish of existing screens/UI
│   ├── frontend-code-review/ generated/hand-written frontend review
│   ├── motion-design/      wrapper; Emil rules fetched into vendor/
│   ├── css-frameworks/     decision record+router; framework skills fetched
│   └── exa-search/         web research via Exa helper
├── .agents/skills/         GENERATED mirror (cross-client canonical)
├── .claude/skills/         GENERATED mirror (Claude Code relay)
├── .grok/skills/           GENERATED mirror (Grok) + config.toml (MCP)
│   └── logo-design/        third-party, fetch-on-install, gitignored
│       (same in every mirror; vendor/ subtrees likewise gitignored)
├── .cursor/mcp.json        Cursor MCP config (FigCraft stdio)
├── tools/                  checkers + fetch/generate/lock/scan (tools.md)
├── .github/workflows/      CI validate + install matrix (N6)
├── figcraft-plugins/       FigCraft plugins, official + kit-built
├── figcraft/               downloaded FigCraft (gitignored)
├── vendor/                 upstream clones at install (gitignored)
└── projects/               per-project briefs, copy, designs, ledgers
```

Editing rules:

- Edit skills only under `skills/`, then run
  `python3 tools/generate_mirrors.py` and commit mirrors with it.
  CI fails on mirror drift.
- Never edit `vendor/` trees or `logo-design/` in place; kit overrides
  live in the wrapper `SKILL.md` / `LOCAL-OVERRIDES.md`.
- Do not assume a file exists because it is listed here — check.

- `templates/` + `tools/project_init.py` — project scaffold; intake emits install command.
- `tools/site_audit.py` — site inventory extractor. `tools/arabic_render.py` — shaping-safe Arabic render (fail-closed).
- `examples/`, `projects/` — local-only, gitignored, never archived.

## Lazy-load index (read on demand, never wholesale)

references/: e2e (intake/path) · arabic (EN/AR work) · navigation +
components (site build) · tools (choosing a checker) · modalities
(new medium) · imagery/og-lucide (assets) · launch-recipes (launch) ·
coverage/clients/pin-bump-review/scaffolds/repo-map (kit maintenance).
Skill `references/` subfolders: only per SKILL.md pointer. README =
human quickstart, EVIDENCE/LICENSES = audit trail, llms.txt = external
map — none are per-task reading. Search canonical `skills/` only;
`.ignore`/`.cursorignore` exclude generated mirrors from search.
