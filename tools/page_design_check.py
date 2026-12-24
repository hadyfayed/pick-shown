#!/usr/bin/env python3
"""Page-design gate (KIT-094): inner pages are not one template repeated.
Every rendered docs page declares data-layout="<archetype>"; archetypes
must be distinct across inner pages (proof sub-pages may share exhibit),
no archetype covers >1/3 of inner pages, each page uses >=3 component
classes beyond hero/rows, and archetype CSS exists in site.css.
Root cause floored: layout/present gates only ran on project dirs, so
the kit's own Pages bypassed layout planner/nav/footer/story/motion.
Usage: page_design_check.py [DOCS_DIR] | --fixtures
"""
import re, sys, tempfile
from collections import Counter
from pathlib import Path

SHAREABLE = {"exhibit", "story"}

def check(docs):
    docs = Path(docs); errs = []
    def err(msg): errs.append(f"FLOOR layout.page-variety {msg}")
    css = (docs / "assets/site.css").read_text(errors="ignore") if (docs / "assets/site.css").exists() else ""
    pages = [p for p in docs.rglob("*.html")
             if not any(x in p.parts for x in ("_src", "_partials", "site", "front-door"))]
    layouts = {}
    for p in pages:
        h = p.read_text(errors="ignore"); rel = str(p.relative_to(docs))
        m = re.search(r'data-layout="([^"]+)"', h)
        if not m: err(f"{rel}: no data-layout archetype"); continue
        layouts[rel] = m.group(1)
        if m.group(1) not in SHAREABLE and f'data-layout="{m.group(1)}"' not in css:
            err(f"{rel}: archetype {m.group(1)} has no CSS in site.css")
        classes = set()
        for c in re.findall(r'class="([^"]+)"', h): classes.update(c.split())
        components = classes - {"wrap", "page-hero", "eyebrow", "lede", "breadcrumb", "rows-list", "row-item", "meta", "util", "nav-in", "logo", "links", "cmdk", "foot-grid", "reveal"}
        if len(components) < 3: err(f"{rel}: only {len(components)} component classes {sorted(components)}")
    inner = {k: v for k, v in layouts.items() if v != "story"}
    counts = Counter(inner.values())
    for layout, n in counts.items():
        if layout not in SHAREABLE and n > 2: err(f"archetype {layout} reused on {n} pages (EN+AR pair max)")
        if inner and n > max(2, len(inner) / 3) and layout not in SHAREABLE:
            err(f"archetype {layout} covers {n}/{len(inner)} inner pages")
    if len(set(inner.values())) < 6: err(f"only {len(set(inner.values()))} distinct inner archetypes")
    return errs

def fixtures():
    with tempfile.TemporaryDirectory() as d:
        d = Path(d); (d / "assets").mkdir()
        (d / "assets/site.css").write_text("")
        for i in range(4):
            (d / f"p{i}.html").write_text('<main><div class="page-hero"><div class="rows-list"></div></div></main>')
        assert check(d), "same-template fixture must floor"
        css = "".join(f'main[data-layout="a{i}"]{{}}' for i in range(6))
        (d / "assets/site.css").write_text(css)
        for i in range(6):
            (d / f"p{i}.html").write_text(f'<main data-layout="a{i}"><div class="x y z"></div></main>')
        assert not check(d), f"varied fixture must pass: {check(d)}"
    print("page_design fixtures ok (same-template floors, varied passes)")
    return 0

if __name__ == "__main__":
    if "--help" in sys.argv or "-h" in sys.argv: print(__doc__); sys.exit(0)
    if "--fixtures" in sys.argv: sys.exit(fixtures())
    docs = sys.argv[1] if len(sys.argv) > 1 else "docs"
    errs = check(docs)
    for e in errs: print(e)
    print(f"page_design_check: {'FAIL' if errs else 'ok'} ({len(errs)} floor)")
    sys.exit(1 if errs else 0)
