# GitHub Pages layout

Source: repo folder `docs/` (Settings → Pages → Deploy from branch → `/docs`).

Public root: `https://hadyfayed.github.io/pick-shown/`

| Path | Role |
|---|---|
| `docs/index.html` | EN front door (hand-authored hybrid) |
| `docs/ar/index.html` | AR front door (structural draft) |
| `docs/site/` | Generated branded catalog (EN) |
| `docs/site/ar/` | Generated branded catalog (AR) |
| `docs/site/assets/gallery/` | Gallery binaries copied by `tools/docs_site.py` |
| `docs/site/proof/*.html` | Per-artefact proof pages |

Regenerate catalog: `python3 tools/docs_site.py`  
Subpath crawl: `python3 tools/pages_crawl.py`  
Do not hand-edit files under `docs/site/` — change the generator.
