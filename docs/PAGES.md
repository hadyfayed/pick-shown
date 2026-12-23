# GitHub Pages layout

Source: repo folder `docs/` (Settings → Pages → Deploy from branch → `/docs`).

Public root: `https://hadyfayed.github.io/pick-shown/`

| Path | Role |
|---|---|
| `docs/index.html` + `catalog/skills/tools/search/proof/gallery.html` | EN front door: exact mix look; home story-first (grievance/method/lineage/join), other pages exact mix |
| `docs/ar/index.html` + `ar/catalog.html`, `ar/proof.html` | AR front door: exact mix design (structural draft) |
| `docs/site/` | Generated branded catalog (EN) |
| `docs/site/ar/` | Generated branded catalog (AR) |
| `docs/site/assets/gallery/` | Gallery binaries copied by `tools/docs_site.py` |
| `docs/site/proof/*.html` | Per-artefact proof pages |

Regenerate catalog: `python3 tools/docs_site.py`  
Subpath crawl: `python3 tools/pages_crawl.py`  
Do not hand-edit files under `docs/site/` — change the generator.
