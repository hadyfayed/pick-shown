# Free assets registry + reference board

Primary licence/API pages checked 2026-12-21. Registry:
`references/free-assets.json` (26 sources). Router/checker:
`tools/free_assets.py`. Proof: `gallery/free-assets.html` (+png).
Per-project record: `templates/ASSET-LICENCES.md` +
`assets-manifest.json`.

## Ranking

1. **Own VectorCraft/PhotoCraft/code** — exact geometry/colour, no
   licence. Stock fills a named gap, never the default look.
2. **CC0 / ISC / OFL** — Open Peeps, Humaaans, Poly Haven, ambientCG,
   Lucide, Google Fonts via Fontsource (self-hosted, pinned).
3. **Per-item filtered open** — Openverse, Wikimedia Commons, Iconify,
   DiceBear: the aggregator is not a licence; record item licence.
4. **Custom-licence single-asset** — unDraw, Blush, Pixabay, Pexels,
   Unsplash (photos only), Hero Patterns (CC BY).
5. **Attribution/paid conditional** — GetIllustrations free (visible
   credit, no templates for sale), Storyset/Freepik free (attribution
   every use), GetIllustrations paid (only if user already pays).
6. **Avoid-default** — mockup sites, other aggregators: unlicensed
   until the file page proves otherwise.

## Fences that bite

- **Redistribution ≠ use.** unDraw/Blush/Pixabay/Pexels/Unsplash/
  Storyset/Freepik/GetIllustrations-free all allow use in a product
  but ban standalone/pack redistribution — raw files never go in the
  kit, a template, or a starter repo. CC0/ISC/OFL may, with notices.
- **Pixabay** is a custom Content Licence (not CC0): no standalone
  sale/distribution, no trademark use, recognisable brands/people
  restricted. API: free key, 100 req/60s, cache 24h, show source,
  **permanent hotlinking banned** — download to own server.
- **Unsplash is photos, not illustrations.** Licence page needs no
  attribution, but API use does: hotlinked `urls.*`, attribution +
  profile link + UTM, `download_location` ping, confidential keys.
  Manual download + self-host for site assets; never compile a rival.
- **GetIllustrations varies by tier:** Free = visible credit, no
  products/templates for sale; Standard/Shopper = no attribution,
  ≤500 assets/design, templates ok; Extended = packs/>500. API only
  with paid bundles. Kit never assumes a subscription.
- **unDraw** also bans AI/ML training and automated scraping/
  download; brand logos inside scenes are third-party trademarks.
- **Per-item sources** (Openverse/Wikimedia/Iconify/DiceBear/fonts):
  filter `license=cc0` / commercial first; BY needs attribution,
  BY-SA is share-alike, NC/ND are out for commercial work.
- **People/brands:** identifiable people and logos in stock carry
  privacy/trademark risk beyond copyright; never fake proof
  (testimonials/team) from stock faces.

## Reference board

Free assets are also study material for own generation:

1. Pick 3–8 references (registry-ranked); save under `reference/`,
   manifest each as `mode=reference-only` with source, licence and
   `what_studied` (composition / anatomy / palette / lighting /
   style / silhouette).
2. Brief derives palette, grid, silhouette, style from the board;
   geometry/composite is own VC/PC/code. Trace only own exploration,
   never stock into a shipped mark. No identifiable people/brands.
3. Similarity gate: overlay/IoU/perceptual vs closest reference,
   recorded in manifest. Ownable mark floors at IoU ≥0.85;
   ≥0.92 is a derivative — label attribution/share-alike and licence
   it as such. Reference-only file in the shipped tree floors.
4. `python3 tools/free_assets.py check <project> [--template]`
   enforces: unrecorded asset files, missing licence/attribution,
   permanent hotlinks, redistribution-banned sources in templates,
   reference shipped as-is / missing record, too-close marks.
   Detector wiring: `from free_assets import check_project` returns
   `(severity, code, message)` floors.

## API/key summary

No key: Openverse (anon rate-limited; register for more), Wikimedia,
Iconify public API, Poly Haven, Fontsource/npm, Lucide/npm.
Free key: Pixabay, Pexels, Unsplash. Paid/bundled: GetIllustrations,
Freepik. No API (manual download, no scraping): unDraw, Blush,
Open Peeps, Humaaans, Storyset.
