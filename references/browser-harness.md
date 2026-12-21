# Browser harness: tiered, cheapest tier that can answer wins

Bake-off 2026-12-20 on Northloop recreate (44-page EN/AR site).
Exa research spend $0.020. Rule: no research without adoption — adopted
below, rejected with reasons.

## Measured

| Candidate | Footprint | Output/task | Screenshot | Interact | a11y/perf | Licence |
|---|---|---|---|---|---|---|
| **Tier 0 stdlib DOM** (`tools/browser_check.py`) | 0 MB | ~300 B summary | no | no | structure only | own |
| **agent-browser 0.45.1** (Vercel Labs, Rust CLI) | 25 MB CLI + **414 MB** Chrome installed | snapshot `-i` **8,028 B (~2k tok)** EN, 1,998 B AR; full 20,552 B | yes 66 KB, 0.11 s | yes, role/ref; pricing toggle verified $19→$190 | vitals cmd; axe via `eval` injection | Apache-2.0 |
| Playwright (current) | venv 185 MB + browser ~170 MB class; tests/node_modules 30 MB | aria_snapshot 18,521 B (~4.6k tok); HTML 28,625 B | yes 54 KB | yes, toggle verified | axe+perf matrix, deterministic | Apache-2.0 |
| Playwright MCP | +browser | schema tax ~3,940 tok always-on (25 tools) | yes | yes | partial | Apache-2.0 |
| Chrome DevTools MCP | +browser | schema tax ~6,924 tok always-on (33 tools) | yes | yes | perf/trace strong | BSD-3 |
| Lightpanda 1.0.x | small binary (unverified here: GitHub API 403, engine not installed) | CDP, agent-designed | unverified | CDP | unverified | **AGPL-3.0** |
| linkedom 0.18.15 | 2.8 MB installed | DOM in 163 ms, 198 links | no (layout all zero) | JS partial | no | ISC |
| happy-dom 21.0.4 | 18 MB installed | DOM in 241 ms | no | JS better | no | MIT |
| browser-use / Stagehand | Python/TS + Chrome + LLM loop | model tokens per step | yes | yes | no | MIT / MIT |
| Steel / Browserbase | cloud | per-session cost, data leaves host | yes | yes | partial | AGPL / commercial |
| Crawlee | Node + browser pool | crawl-oriented | yes | yes | no | Apache-2.0 |

## Verdict / adoption

- **No candidate makes Chrome small.** agent-browser's win is token
  output (2.3× less than Playwright aria, 3.6× less than HTML) and zero
  MCP schema tax — CLI, not MCP. Footprint claim would be false.
- **Tier 0 default for agents:** structure/nav/copy questions answered
  by `browser_check.py` stdlib summary. Most "open the page and check"
  tasks never needed a browser. linkedom/happy-dom rejected: kit
  already parses DOM in stdlib at 0 MB; no layout either way.
- **Tier 1 agent-browser opt-in** for interactive agent tasks:
  `npm i -g agent-browser@0.45.1 && agent-browser install`, or attach
  existing Chrome (`--cdp`/`--auto-connect`) to avoid second download.
  Arabic snapshot verified (RTL page, Arabic labels, refs work).
  Known quirk: refs can go stale after snapshot variants — prefer
  `find role … --name` semantic locators (verified), re-snapshot after
  DOM change. Vitals on file:// returned empty LCP — perf stays Tier 2.
- **Tier 2 Playwright kept** for CI gates: visual matrix, axe,
  perf budgets (`tools/axe_perf.py`, `tests/`). Determinism beats
  token size where no agent reads output.
- **MCPs rejected as defaults:** 3.9–6.9k tok schema tax every session
  vs 0 for CLI. Mount only for a session that needs DevTools trace.
- **browser-use/Stagehand rejected for QA:** LLM-in-loop adds model
  cost + nondeterminism to deterministic checks. Revisit only for
  exploratory dogfooding of unknown sites.
- **Lightpanda:** AGPL fence — opt-in engine only via
  `agent-browser --engine lightpanda`, never bundled/fetched by kit
  default. Screenshot/layout unverified; do not claim.
- **Cloud browsers:** human opt-in only (cost, privacy, account).

## Savings

Per interactive page check: ~4,600 → ~2,000 tok snapshot (−57%),
plus 0 vs 3,940–6,924 tok/session MCP tax avoided. Tier 0 checks:
browser launch (~2.6 s, 414 MB resident class) → ~0.05 s, ~75 tok.
