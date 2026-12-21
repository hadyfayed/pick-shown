# Asset licences — <project>

Every shipped or referenced external asset gets one row here AND one
entry in `assets-manifest.json` (checker: `tools/free_assets.py check
<project>`; registry: `references/free-assets.json`). No row = not
shipped. Reference-only assets live under `reference/`, never in the
shipped tree.

| File | Source (registry id) | Licence | Attribution (exact text + where shown) | Source URL | Mode | What studied / similarity |
|---|---|---|---|---|---|---|
| assets/example.svg | own-vc-pc | own | — | — | shipped | IoU vs closest reference: 0.00 |
| reference/example.svg | undraw | unDraw licence | — | <asset page URL> | reference-only | composition, palette |

Rules: attribution-required sources (Storyset, Freepik free,
GetIllustrations free, Hero Patterns, OSM, CC BY items) show the
credit visibly where the licence demands it. Derivatives are labelled
with attribution/share-alike. Ownable marks record similarity vs the
closest reference (floor ≥0.85). Template/kit redistribution only for
CC0/ISC/OFL/own (checker `--template`).
