---
name: brand-assets
description: "Banner/social/OG/favicon sets, licence-clean, exact geometry, EN/AR. Use for banners/cards/batches. Use svg-icon-logo for marks."
allowed-tools: Read, Grep, Glob, Write, Edit, Bash
---

> **Pick Shown router** — needs kit helpers/tools/fetched rules; full kit: https://github.com/hadyfayed/pick-shown. Missing pieces? Say so, don't improvise.

# Brand Assets (kit-original — proven on the six VC/PC banners)

Handrolled from proven kit banner work (licence-clean, exact logo
geometry/colours). Qwen/diffusion: exploration only, never final.

> **Helpers:** mark/icon/favicon/SVG → `svg-icon-logo` + `logo-design`.
> Selection rule: numbered variants fairly tested (same sizes/
> light-dark), user picks; frame/ring/treatment is a user decision.

## Routing

| Asset | Route |
|---|---|
| Vector scene/depth/blueprint/type-led/segment bars | VectorCraft or code SVG (editable source kept) |
| Material grain/texture/lighting composite | PhotoCraft layered PSD + exact vector overlay |
| Social set frames | FigCraft frames, rendered proof |
| OG 1200×630 | Deterministic type (HTML/CSS, RAQM/browser, or VC/PC); never diffusion text; Satori Arabic unproven — test shaping |
| Favicon/app-icon ladder | svg-icon-logo helper; 16px budget, silhouette check |
| Full platform icon set (.icns/Android adaptive/iOS tinted/tray/PWA) | opt-in iconflow rules in `vendor/snowyukitty/` (`--extras=iconflow`, CC-BY-SA text unfolder, corpus banned, tool install separate) |
| Exact recolour/resize/crop batch | PIL/code primary; PhotoCraft batch when layered |

## Gates (all, before showing options)

- Exactness: logo geometry/hexes from source SVG; broken-geometry
  defects fixed deliberately and stated, never rationalised.
- Sizes/safe zones: banner 1536×640, OG 1200×630, GitHub 1280×640,
  platform social/story sizes verified current; safe-zone margins.
- Tests: 150px thumbnail + 3-second read, contrast numbers, file
  size, light/dark pair, small-size ladder for marks.
- EN/AR: Arabic written as Arabic, RTL mirrored layout, shaping-aware
  renderer (RAQM/browser), LTR islands for code/URLs.
- Licence per layer: own geometry, OFL fonts, MIT/Apache tools;
  CC-BY-SA/AGPL/no-licence externals stay fetch-on-install, unfolder;
  stock/generated layers flagged with provenance.
- Repeating texture: seam score recorded (seamproof opt-in `--extras=seamproof`, score-first; fix is user-picked option).
- Manifest: one run emits banner+OG+social+favicon refs + recipe
  sidecar (sources, pins, sizes, hexes) so a mark change propagates.
- Words first: headline/sub-line from copywriting-voice/copy doc;
  placeholders labelled, never invented claims/metrics.

## Free assets + batch ops
Own first, CC0 next, custom single-asset never redistributed;
reference board `mode=reference-only`, IoU recorded.
Check `tools/free_assets.py check`; batch via vc/pc_ops; user picks.
AI-slop: references/ai-slop.md, detector `slop.*`.

Imagery: layout_plan quota, own VC/PC.
