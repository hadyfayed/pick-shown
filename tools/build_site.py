#!/usr/bin/env python3
"""Partials templating engine for the Pick Shown docs site (stdlib only).

Edit chrome ONCE in docs/_partials/ (head, nav-en/ar, footer-en/ar,
scripts, logo); edit page bodies only in docs/_src/**/*.page.html
(frontmatter JSON in an HTML comment: title, description, lang,
current, alternate). This renders docs/**/*.html + sitemap.xml +
robots.txt with full SEO head (canonical, OG, Twitter, hreflang,
JSON-LD) and derived counts/version — never hand-edit rendered pages.

Tokens: {{var}} (HTML-escaped), {{{var}}} (raw), {{> partial}}
(nested, cycle-checked), {{current:slug}} -> aria-current="page".
Usage: build_site.py [--check] [--fixtures]
--check floors on rendered drift or duplicated chrome in sources.
"""
import html, json, re, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"; SRC = DOCS / "_src"; PART = DOCS / "_partials"
BASE = "https://hadyfayed.github.io/pick-shown/"

def facts(root=ROOT):
    sys.path.insert(0, str(root / "tools"))
    import site_data
    f = site_data.facts(root)
    return dict(version=f["version"], core=f["core"],
                pulled=len(f["pulled"]), rules=f["rules"])

def render(tpl, ctx, partials, depth=0):
    if depth > 8: raise ValueError("partial cycle/depth")
    tpl = re.sub(r"\{\{>\s*([\w-]+)\}\}",
                 lambda m: render(partials[m.group(1)], ctx, partials, depth+1), tpl)
    tpl = re.sub(r"\{\{current:([\w-]+)\}\}",
                 lambda m: ' aria-current="page"' if ctx.get("current") == m.group(1) else "", tpl)
    tpl = re.sub(r"\{\{\{(\w+)\}\}\}", lambda m: str(ctx.get(m.group(1), "")), tpl)
    tpl = re.sub(r"\{\{(\w+)\}\}", lambda m: html.escape(str(ctx.get(m.group(1), "")), quote=True), tpl)
    return tpl

def load_partials():
    return {p.stem: p.read_text() for p in PART.glob("*.html")}

def parse_page(p):
    t = p.read_text()
    m = re.match(r"<!--meta\s*(\{.*?\})\s*-->\s*", t, re.S)
    if not m: raise ValueError(f"{p}: missing <!--meta {{...}}--> frontmatter")
    return json.loads(m.group(1)), t[m.end():]

def page_ctx(meta, rel, f):
    lang = meta.get("lang", "en"); root = "../" if "/" in rel else ""
    url = BASE + ("" if rel == "index.html" else rel)
    alt = meta.get("alternate")
    hreflang = ""
    if alt:
        en = rel if lang == "en" else alt; ar = alt if lang == "en" else rel
        hreflang = (f'<link rel="alternate" hreflang="en" href="{BASE}{en}">'
                    f'<link rel="alternate" hreflang="ar" href="{BASE}{ar}">'
                    f'<link rel="alternate" hreflang="x-default" href="{BASE}{en}">')
    schema = json.dumps({"@context": "https://schema.org", "@type": "WebPage",
        "name": meta["title"], "description": meta["description"], "url": url,
        "inLanguage": lang, "isPartOf": {"@type": "WebSite", "name": "Pick Shown", "url": BASE},
        "about": {"@type": "SoftwareApplication", "name": "Pick Shown",
                  "applicationCategory": "DeveloperApplication",
                  "operatingSystem": "Cross-platform", "softwareVersion": f["version"],
                  "license": "https://opensource.org/license/mit",
                  "offers": {"@type": "Offer", "price": "0", "priceCurrency": "USD"}}},
        ensure_ascii=False)
    return dict(meta, root=root, url=url, hreflang=hreflang, schema=schema,
                dir="rtl" if lang == "ar" else "ltr",
                locale="ar_EG" if lang == "ar" else "en_US",
                locale_alt="en_US" if lang == "ar" else "ar_EG",
                og_image=BASE + "assets/social-preview.png", **f)

def build(root=ROOT, check=False):
    docs, src = root / "docs", root / "docs/_src"
    partials = {p.stem: p.read_text() for p in (docs / "_partials").glob("*.html")}
    f = facts(root); out = {}; urls = []
    for p in sorted(src.rglob("*.page.html")):
        rel = str(p.relative_to(src)).removesuffix(".page.html") + ".html"
        meta, body = parse_page(p); ctx = page_ctx(meta, rel, f)
        lang = ctx["lang"]
        page = ("<!doctype html>\n<html lang=\"{{lang}}\" dir=\"{{dir}}\">"
                + partials["head"] + "<body>\n" + partials[f"nav-{lang}"]
                + render(body, ctx, partials) + partials[f"footer-{lang}"]
                + partials[f"scripts-{lang}"] + "</body></html>\n")
        out[rel] = render(page, ctx, partials); urls.append(ctx["url"])
    sm = ['<?xml version="1.0" encoding="UTF-8"?>',
          '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    sm += [f"<url><loc>{u}</loc></url>" for u in sorted(urls)] + ["</urlset>", ""]
    out["sitemap.xml"] = "\n".join(sm)
    out["robots.txt"] = f"User-agent: *\nAllow: /\nSitemap: {BASE}sitemap.xml\n"
    drift = []
    for rel, content in out.items():
        dest = docs / rel
        if not dest.exists() or dest.read_text() != content:
            drift.append(rel)
            if not check:
                dest.parent.mkdir(parents=True, exist_ok=True); dest.write_text(content)
    # duplicated chrome in sources = partials bypassed
    for p in src.rglob("*.page.html"):
        t = p.read_text()
        if re.search(r'<header class="nav"|<footer>|<div class="util">', t):
            drift.append(f"{p.relative_to(root)}: duplicated chrome in source")
    return drift

def fixtures():
    import tempfile, shutil
    tmp = Path(tempfile.mkdtemp())
    try:
        (tmp / "docs/_partials").mkdir(parents=True); (tmp / "docs/_src").mkdir(parents=True)
        (tmp / "VERSION").write_text("0.0.1"); (tmp / "skills/x").mkdir(parents=True)
        (tmp / "skills/x/SKILL.md").write_text("x"); (tmp / "skills-lock.json").write_text('{"entries":[]}')
        (tmp / "tools").mkdir(); shutil.copy(ROOT / "tools/site_data.py", tmp / "tools/site_data.py")
        (tmp / "tools/detector.py").write_text("RULES=[1,2,3]\n")
        for n, c in [("head", "<head><title>{{title}}</title>{{{hreflang}}}</head>"),
                     ("nav-en", '<header class="nav">NAV{{current:home}}</header>'),
                     ("footer-en", "<footer>FOOT</footer>"), ("scripts-en", "<script></script>")]:
            (tmp / f"docs/_partials/{n}.html").write_text(c)
        (tmp / "docs/_src/index.page.html").write_text(
            '<!--meta {"title":"T <x>","description":"D","lang":"en","current":"home"}--><main>Hi {{rules}}</main>')
        assert build(tmp) and "NAV aria-current" in (tmp / "docs/index.html").read_text()
        assert "T &lt;x&gt;" in (tmp / "docs/index.html").read_text()  # escaped
        assert not build(tmp, check=True)  # no drift after build
        (tmp / "docs/_partials/nav-en.html").write_text('<header class="nav">NAV2</header>')
        assert build(tmp, check=True) == ["index.html"]  # nav edit propagates / drift caught
        build(tmp); assert "NAV2" in (tmp / "docs/index.html").read_text()
        print("ok build_site fixtures: partials, escaping, current, drift, propagation")
        return 0
    finally: shutil.rmtree(tmp)

def main():
    if "--help" in sys.argv or "-h" in sys.argv: print(__doc__); return 0
    if "--fixtures" in sys.argv: return fixtures()
    drift = build(check="--check" in sys.argv)
    if "--check" in sys.argv and drift:
        print("FLOOR partials.drift: " + ", ".join(drift) + " — run tools/build_site.py"); return 1
    print(f"build_site {'check ok' if '--check' in sys.argv else 'rendered'} drift={drift or 'none'}")
    return 0
if __name__ == "__main__": sys.exit(main())
