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
