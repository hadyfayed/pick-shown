# Diagramming — engines, licences, pins (2026-12-24)

Inventory before: Mermaid blocks in entry-flows.md only, hand SVG
on Flows page, no skill/tool/gate. Now: own `diagramming` skill +
`tools/diagram.py` spec/render/emit/check/decide, specs in
`diagrams/*.json`, detector `diagram.*` x3.

| Engine | Licence | Pin | Lane | Verdict |
|---|---|---|---|---|
| Own SVG renderer | MIT (kit) | in-repo | Pages/docs, EN/AR, a11y gates | core |
| Mermaid | MIT | CLI 12.2.0 / Mermaid 12.4.1 (hold vs 13.0.0 rewrite) | Markdown/GitHub, sequence/state/ER | core, opt-in fetch |
| D2 | MPL-2.0 | v0.12.0 binary + SHA-256 in skills-lock apps[] | architecture/flow polish, browserless | core, opt-in fetch |
| Graphviz | EPL-2.0 | system `dot` detect, never fetch | generated dense graphs | optional |
| LikeC4 | MIT | npm likec4@1.62.0 | C4 model, SVG via D2 codegen | optional |
| Excalidraw | MIT | npm @excalidraw/excalidraw@0.18.1 | human sketch only, redraw to spec | optional |
| PlantUML | multi; MIT jar only | plantuml-mit-1.2026.10.jar | legacy .puml only, Java | legacy opt-in |
| Structurizr | Apache-2.0 + server licence | — | C4 | rejected: EOL CLI, Java/Playwright, server trap |
| svgdiagram | AGPL-3.0-only + §7 output grant | v0.4.0 tarball + SHA-256 in skills-lock apps[] | EN-only publication templates (chart/matrix/timeline/funnel) | optional for kit users, NOT kit core |
| Kroki | MIT gateway, engines own licences | — | render API | rejected: server weight, RCE CVE ≤0.34.0, public service leak |

Pulled skills: d2lang/d2 `skills/d2/` MPL-2.0 at v0.12.0 and
likec4 skills MIT at v1.62.0 are pull candidates at fetch time
(pinned, never committed); coleam00 excalidraw skill rejected
(no licence). Until fetch wiring lands, own skill rules govern —
labelled, not silently claimed.

Arabic: own renderer authored label_ar + RTL mirror (golden specs
in diagrams/*.ar.svg). D2 Arabic label render verified locally
2026-12-24 (design-cycle AR → SVG, text intact); font measurement
on host UNVERIFIED. Mermaid/Excalidraw/LikeC4 Arabic UNVERIFIED
golden test owed before claiming.

FigCraft/VC: spec is source; FigCraft canvas frames for designed
pages (design2code provenance), VectorCraft path cleanup on
exported SVG when agent decides (artcraft_decide.py).

Flows redo: 6 entry-flow diagrams as specs (install-session,
project-entry, design-cycle, vcpc-decision agent-decided fix,
release-proof, pages-conversion) rendered EN/AR SVG on Flows
pages + Mermaid emitted for GitHub from same spec.

## svgdiagram v0.4.0 evaluation (2026-12-27, tested locally)

Verdict: adopt as an **optional lane for kit users**, not for the kit
itself. 1,073 templates / 27 categories, CLI + stdio MCP (4 tools) +
JS SDK + skill, deterministic font-embedded SVG from JSON, zero
network/API key. Tested: tarball SHA-256 verified against release,
install 40s / ~187MB / 95 packages (Node 24), architecture render
846x714 in 2.7s, schema errors name the fix.

Why not kit core: (1) **No Arabic** — 15 languages, none Arabic;
rendering Arabic content fails explicitly ("fonts cannot draw" U+0645),
so EN/AR parity jobs stay own renderer/D2. (2) **AGPL-3.0** engine +
templates vs kit MIT — the Section 7 output grant makes generated
diagrams unrestricted (commercial, no attribution), but vendoring,
bundling, modifying, or host-embedding the renderer would copyleft
the kit; fetch-on-install as a separate opt-in tool, outputs free.
(3) Weight/maturity: 17MB tarball, ~187MB installed, Node 22+ install
path via release tarball (not npm registry), repo created 2026-12-14 —
pin exactly, expect schema movement. (4) Template look is theirs;
kit Pages/docs keep own spec/theme/a11y gates (output text is largely
paths, aria-label only — table twin still owed).

Agent decides: `tools/diagram.py decide publication-template` when an
EN-only (or Latin/CJK) publication diagram matches a template shape
better than own/Mermaid/D2; human picks still govern meaning/style.
Never default, never for Arabic, never hosted as a service.
