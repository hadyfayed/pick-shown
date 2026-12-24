#!/usr/bin/env python3
"""SEO gate (launch + seo-content-ops skills, mechanical): per page
title/description lengths, canonical absolute+self, OG/Twitter complete,
hreflang absolute both-ways where alternate exists, JSON-LD valid and
truthful (no ratings/reviews), one h1, img alt, internal links resolve;
site sitemap.xml covers pages + robots.txt points at it.
Usage: seo_check.py SITE_DIR [--json] | --fixtures
"""
import json, re, sys
from pathlib import Path
from urllib.parse import urlparse

def check(site):
    site = Path(site); errs = []
    def err(rule, msg, f=None): errs.append(dict(rule=rule, severity="FLOOR", message=msg, file=str(f) if f else None))
    pages = [p for p in site.rglob("*.html")
             if "_src" not in p.parts and "_partials" not in p.parts
             and "site" not in p.relative_to(site).parts[:1]
             and "front-door" not in p.parts]
    urls = set()
    for p in pages:
        h = p.read_text(errors="ignore"); rel = str(p.relative_to(site))
        title = re.search(r"<title>(.*?)</title>", h, re.S)
        desc = re.search(r'name="description" content="([^"]*)"', h)
        if not title or not (10 <= len(title.group(1)) <= 70): err("seo.meta", f"{rel}: title missing/length", p)
        if not desc or not (50 <= len(desc.group(1)) <= 170): err("seo.meta", f"{rel}: description missing/length {len(desc.group(1)) if desc else 0}", p)
        canon = re.search(r'rel="canonical" href="([^"]+)"', h)
        if not canon or not canon.group(1).startswith("https://"): err("seo.canonical-hreflang", f"{rel}: canonical missing/not absolute", p)
        else:
            urls.add(canon.group(1))
            if not (canon.group(1).endswith("/" + rel) or (rel == "index.html" and canon.group(1).endswith("/"))):
                err("seo.canonical-hreflang", f"{rel}: canonical not self {canon.group(1)}", p)
        for prop in ("og:type", "og:title", "og:description", "og:url", "og:image", "og:locale"):
            if f'property="{prop}"' not in h: err("seo.social", f"{rel}: missing {prop}", p)
        for name in ("twitter:card", "twitter:title", "twitter:description", "twitter:image"):
            if f'name="{name}"' not in h: err("seo.social", f"{rel}: missing {name}", p)
        for m in re.finditer(r'hreflang="(en|ar|x-default)" href="([^"]+)"', h):
            if not m.group(2).startswith("https://"): err("seo.canonical-hreflang", f"{rel}: hreflang {m.group(1)} not absolute", p)
        if 'hreflang="en"' in h and not all(f'hreflang="{x}"' in h for x in ("ar", "x-default")):
            err("seo.canonical-hreflang", f"{rel}: hreflang set incomplete", p)
        ld = re.search(r'application/ld\+json">(.*?)</script>', h, re.S)
        if not ld: err("seo.schema", f"{rel}: JSON-LD missing", p)
        else:
            try:
                d = json.loads(ld.group(1))
                if re.search(r"aggregateRating|review", json.dumps(d)): err("seo.schema", f"{rel}: fake rating/review schema", p)
            except json.JSONDecodeError: err("seo.schema", f"{rel}: JSON-LD invalid", p)
        if len(re.findall(r"<h1[\s>]", h)) != 1: err("seo.structure", f"{rel}: h1 count != 1", p)
        for img in re.findall(r"<img[^>]*>", h):
            if "alt=" not in img: err("seo.structure", f"{rel}: img without alt", p)
        for href in re.findall(r'href="([^"#]+?\.html)(?:#[^"]*)?"', h):
            if href.startswith(("http", "mailto:")): continue
            if not (p.parent / href).resolve().exists() and not (site / href).exists():
                # resolve relative to page dir properly
                target = Path(__import__("os").path.normpath(p.parent / href))
                if not target.exists(): err("seo.structure", f"{rel}: dead internal link {href}", p)
    sm = site / "sitemap.xml"; rb = site / "robots.txt"
    if not sm.exists(): err("seo.sitemap-robots", "sitemap.xml missing")
    else:
        listed = set(re.findall(r"<loc>([^<]+)</loc>", sm.read_text()))
        for u in urls - listed: err("seo.sitemap-robots", f"sitemap missing {u}")
    if not rb.exists() or "sitemap.xml" not in rb.read_text().lower():
        err("seo.sitemap-robots", "robots.txt missing or no Sitemap line")
    return errs

def fixtures():
    import tempfile, shutil
    tmp = Path(tempfile.mkdtemp())
    try:
        good = ('<html><head><title>A good page title here</title>'
          '<meta name="description" content="' + "x" * 80 + '">'
          '<link rel="canonical" href="https://ex.com/">'
          + "".join(f'<meta property="og:{p}" content="x">' for p in ("type","title","description","url","image","locale"))
          + "".join(f'<meta name="twitter:{p}" content="x">' for p in ("card","title","description","image"))
          + '<script type="application/ld+json">{"@type":"WebPage"}</script></head>'
          '<body><h1>Hi</h1><img src="a.png" alt="a"></body></html>')
        (tmp / "index.html").write_text(good)
        (tmp / "sitemap.xml").write_text("<urlset><url><loc>https://ex.com/</loc></url></urlset>")
        (tmp / "robots.txt").write_text("User-agent: *\nSitemap: https://ex.com/sitemap.xml\n")
        assert check(tmp) == [], check(tmp)
        (tmp / "index.html").write_text("<html><head><title>x</title></head><body><h1>a</h1><h1>b</h1></body></html>")
        rules = {e["rule"] for e in check(tmp)}
        assert {"seo.meta","seo.canonical-hreflang","seo.social","seo.schema","seo.structure"} <= rules, rules
        print("ok seo_check fixtures: good passes, bad floors meta/canonical/social/schema/structure")
        return 0
    finally: shutil.rmtree(tmp)

def main():
    if "--help" in sys.argv or "-h" in sys.argv: print(__doc__); return 0
    if "--fixtures" in sys.argv: return fixtures()
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if not args: print(__doc__); return 2
    errs = check(args[0])
    if "--json" in sys.argv: print(json.dumps(errs))
    else:
        for e in errs: print(f"FLOOR {e['rule']}: {e['message']}")
        print(f"seo_check {len(errs)} floor(s)")
    return 1 if errs else 0
if __name__ == "__main__": sys.exit(main())
