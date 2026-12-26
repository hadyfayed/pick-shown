---
name: diagramming
description: "Use when diagramming flows/architecture/sequence/state/ER/C4 as code EN/AR. Use docs-help for prose."
allowed-tools: Read, Grep, Glob, Write, Edit, Bash
---

> **Pick Shown router** — needs kit helpers/tools/fetched rules; full kit: https://github.com/hadyfayed/pick-shown. Missing pieces? Say so, don't improvise.

# Diagramming

Diagram = text spec in git (`diagrams/<id>.json`), rendered
everywhere; never whiteboard screenshot as source. Surfaces:
Pages SVG, GitHub Mermaid, D2/DOT, table twin.

Route: `tools/diagram.py decide <job>` (Mermaid/D2/DOT/LikeC4/PlantUML-legacy/Excalidraw-sketch/FigCraft/svgdiagram-optional-EN-only). Pins: references/diagramming.md. Agent decides engine; human decides meaning.

Kinds: flow/journey, architecture/c4, sequence, state, er.
Every flow shows entry, decision, exit **and** error/gap path
(dashed `gap`) — happy-path-only floors.

Method: inventory from source; labels ≤64 + authored `label_ar`; check→render EN+AR→Mermaid+table; show inline; spec over canvas/VC.

Floor: orphan/duplicate/unknown nodes, missing EN/AR,
overflow, >40 nodes, image without title/desc+table,
stale vs registry, PlantUML/Structurizr default,
Excalidraw-only source. Detector `diagram.*`.
No Arabic reviewer = AR `UNVERIFIED`.
