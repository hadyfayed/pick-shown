# Launch assets — specs, what exists, what is missing

Regenerate all derived images before any launch:
`python3 tools/launch_assets.py` · verify: `python3 tools/launch_assets.py --check`

| Asset | Spec | State |
|---|---|---|
| Social preview / OG | 1280×640 PNG | `brand/derived/social-preview.png` + `docs/assets/social-preview.png`, generated derived counts. GitHub upload is manual: Settings → Social preview. |
| Product Hunt thumbnail | 240×240 PNG/GIF ≤2MB | `assets/ph-thumbnail.png` (red plate, favicon treatment A). |
| Product Hunt gallery | ≥3 images 1270×760 | `assets/ph-gallery-1..3.png` generated. Replace/extend with real Kit UI + detector screenshots before launch — product in use beats headline cards. |
| Kit UI screenshot | desktop + mobile + AR | Exists from Mix A work (maintainer workspace); re-shoot at launch version with a real choice + actual preview pane. |
| Demo video | 60–90s YouTube (PH) + <20s cut (X) | **MISSING — launch blocker.** Script below. |
| README hero | social preview + proof panels | Exists; counts derived by `tools/site_data.py`. |
| Logo | `brand/logo.svg`, `brand/derived/logo-512.png` | Exists, deal-three mark. |
| One-liner / npx CTA | tested cold exactly as written | Dry-run verified; real clean-machine run = HOST-001, pending. |

## Demo script (60–90s, no voiceover needed, captions EN + AR)

1. 0–10s: one-line brief typed. Agent deals path options with
   trade-offs in Kit UI. Human picks.
2. 10–30s: identity/design options numbered, actual preview pane
   swaps per option, pick confirmed. (This is the shot tastelab-style
   pair tools also show — ours continues past it.)
3. 30–50s: copy approved before layout; EN/AR toggle, Arabic RTL
   from the same template; detector run floors a planted stale count
   / overflow, fix, green.
4. 50–75s: design2code output, site live, install command on screen.
5. End card: `Options picked, not assumed.` + repo + install command.

Rules: real screens only, no invented stats in frame, licence-clean
assets, Arabic captions shaped/rendered correctly and native-review
labelled until reviewed.
