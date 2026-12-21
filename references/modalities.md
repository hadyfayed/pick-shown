# Modalities — routing + licence fences

The kit is multimodal (hady, 2026-12-20), not a screens-only kit.
Every modality runs the same process (inventory → strategy → voice →
identity → design → code), gates, selection rule (numbered options,
user picks), evidence ledger, and EN/AR rule. Detail per modality:

| Modality | Route | Truth / fence |
|---|---|---|
| Text: positioning, copy, decks' words, scripts | `copywriting-voice`, text-first, approved before layout | Client voice preserved; placeholders labelled; Arabic authored as Arabic, never image text |
| Screens / canvas / design systems | `figcraft-design` (DESIGN.md → FigCraft → PNG proof) + `tokens/` DTCG SSOT | Real logo/assets; rendered proof, not claims |
| SVG / vector: icons, logos, marks, diagrams | helpers `svg-icon-logo` + `logo-design` (fetch-on-install) in every workflow; optional VectorCraft 0.26.0 live-trace route when fetched (`--artcraft=vectorcraft`) | Own geometry; library logos trademark study-only; vector is truth for marks; VTracer/redraw fallbacks stay |
| Raster image generation/editing | Host image model (any harness) or local ComfyUI/Qwen on the user's machine; editing: PIL/code primary for exact recolour/composite/resize, optional PhotoCraft 0.24.6 (`--artcraft=photocraft`) for layered/mask/PSD work — selection+fill discipline, never hue replaceColor for brand hexes | **Qwen-Image-2.1 non-commercial/research: exploration/reference only, never ships** without written acceptance. Qwen-Image-2512/Edit-2511 Apache-2.0 preferred for production-bound work. Record model per image. Generated raster explores looks; code/vector enforces exact geometry, colour, type (composite/recolour, vector type on top). No generated Arabic lettering, no generated logo geometry as final |
| Motion / interaction / video-ish UI | `motion-design` (Emil rules fetched, wrapper overrides win) | Reduced-motion variant mandatory; motion earns its place |
| Decks / PDF / documents | Host document tools fed by kit copy + `tokens/` + SVG assets; export PDF proof | Same copy/identity gates; font contract: Inter (FigCraft-shipped) + host Arabic default, Plex opt-in only (README Fonts); Arabic typeset, not rendered as image |
| Audio (voiceover, podcast, sound) where relevant | Host audio tools; script via `copywriting-voice` first | Script approved text-first; voice/model licence recorded per artefact; Arabic script reviewed by a reader or marked UNVERIFIED |
| Code: web/mobile implementation | `css-frameworks` → `frontend-code-review`; `tests/` visual/a11y/RTL harness | Logical CSS only (RTL checker); tokens from DTCG SSOT, no re-typed hexes |
| Research | `exa-search` | Primary sources, dates, licences; no invented figures |

Selection rule applies to every modality: generate volume, fair-test
strong variants numbered, recommendation labelled, user picks. Agent
kills only technical failures (illegible, licence-blocked, broken
geometry), never taste — in images and audio exactly as in logos.

Hooks for Phase C (distribute): modality examples belong in the
README/gallery proof grid; do not build distribution surfaces in
Phase B.
