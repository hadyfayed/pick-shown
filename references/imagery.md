# Product imagery route

**Primary route (hady, 2026-12-20): imagery is covered by
VectorCraft + PhotoCraft.** Labelled placeholders only pre-direction
(user hasn't chosen yet) — placeholder is a decision state, not a
capability gap. Real screenshot when the product exists.

Order of preference, licence-clean at every step:

1. **Real screenshot** of the real product (host app / staging). Truth
   wins; crop/frame in PhotoCraft (layered, PSD kept) or code (PIL
   exact resize). Record source + date in the asset manifest.
2. **VectorCraft vector scene** — dashboard/product illustration,
   pipeline/insight scenes, abstract avatars, integration glyphs,
   marks: own geometry, exact brand colours, editable SVG shipped
   from the VectorCraft export, native `.vectorcraft` kept as source.
   Live-trace from own exploration if needed. Ships licence-clean.
   Never copied third-party logos/assets; customer logos only from
   inventory (abstract marks labelled illustrative, never fake proof).
3. **PhotoCraft layered composite** — hero/OG/thumbnail artwork:
   gradient fill layer + placed VectorCraft render as Smart Object +
   adjustment layer; material/texture/grain over exact vector overlay;
   selection+fill for brand hexes, never hue replace. Layered PSD
   kept, PNG shipped. Grain/noise filters need working memory —
   if refused, ship gradient+adjustment and retry grain on host,
   recorded in the manifest, never silently dropped.
4. **Code placeholder** — `tools/placeholder_image.py out.svg
   --kind dashboard|product --label "…"`; label baked in, never shipped
   as if real. Scaffold `.panel`/`.thumb` are the CSS equivalent.
   Pre-direction only; replaced by step 1–3 once direction is chosen.
5. **Generated raster** — exploration/mood only unless licence-clean
   model recorded per image (Qwen-Image-2.1 never ships).

Per asset: manifest sidecar (source, licence, model/tool, date,
placeholder yes/no). Dashboard mocks in components are placeholders
until step 1–3 replaces them.

Proof (2026-12-20, sofax recreate): 19 own-geometry SVGs round-tripped
through VectorCraft 0.26.0 (shipped SVG = VC export, exact palette
hexes preserved, 19 native sources kept); 4 PhotoCraft 0.24.6
composites (hero/OG + 3 thumbs, layered PSDs verified: gradient fill
+ Smart Object + adjustment); all imagery placeholders replaced in
EN/AR + inner pages; screenshot retest desktop/mobile/AR and
launch_check READY. Grain filters refused under VM memory pressure
(even 256px) — recorded, retry on host.
