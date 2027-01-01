#!/usr/bin/env python3
"""Partials templating engine for the Pick Shown docs site (stdlib only).

Edit chrome ONCE in docs/_partials/ (head, nav, footer, scripts, logo);
edit page bodies only in docs/_src/**/*.page.html (frontmatter JSON in
an HTML comment: title, description, lang, current, alternate, toc).
This renders docs/**/*.html + sitemap.xml + robots.txt with full SEO
head (canonical, OG, Twitter, hreflang, JSON-LD) and derived
counts/version — never hand-edit rendered pages.

i18n: docs/_i18n/{en,ar}.json single-source dictionaries, {{t:key}}
strings, ONE nav/footer/scripts template renders both locales;
key/placeholder parity floors. Tokens: {{var}} (HTML-escaped),
{{{var}}} (raw), {{> partial}} (nested, cycle-checked),
{{current:slug}} -> aria-current="page".

Alpine: interactive pages only (ALPINE_PAGES) load the vendored
Alpine.js CSP build. The single source is
tools/assets/alpine-csp-3.17.6.min.js (pinned, MIT, licence beside
it); build copies it + licence into docs/assets/ and --check floors
on any drift/hash mismatch — never a second hand copy, no CDN, no
unsafe-eval. Non-interactive pages ship no Alpine; site.js keeps a
vanilla fallback (palette/reveal/copy/mobile-nav takeover) there
and in docs/site. Mobile nav (E1 pick): coal full-screen takeover
in the nav partial, serif links + one-line {{t:desc_*}} descriptors
EN/AR, install CTA; Alpine psNav where Alpine loads, vanilla
fallback elsewhere, static link list with no JS.

Derived at build, never typed: search index + no-JS result rows
(from skills/tools _src rows), filter/facet counts, scrollspy TOC
(meta "toc":true + <!--toc--> marker in the body).
Usage: build_site.py [--check] [--fixtures]
--check floors on rendered drift or duplicated chrome in sources.
"""
import hashlib, html, json, re, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
DOCS = ROOT / "docs"; SRC = DOCS / "_src"; PART = DOCS / "_partials"
BASE = "https://hadyfayed.github.io/pick-shown/"
ALPINE_SRC = "tools/assets/alpine-csp-3.17.6.min.js"
ALPINE_LICENCE = "tools/assets/LICENSE-alpine.md"
# Pages with real interactive components (picker demo, search,
# filters, compare, long-page TOC). Everything else: vanilla only.
ALPINE_PAGES = {"index.html", "ar/index.html", "search.html",
                "catalog.html", "ar/catalog.html", "skills.html",
                "tools.html", "pulled.html", "ar/pulled.html",
                "flows.html"}  # flows: compare slider lives there
JS_STRING_KEYS = ["copy", "copied", "back_to_top", "on_this_page",
                  "no_match", "results", "result_one", "selected",
                  "confirmed", "nothing_selected", "none_of_these",
                  "confirm_pick", "picked_again", "gate_waiting",
                  "gate_picked", "all", "skills_only", "tools_only",
                  "skills_and_tools"]

def facts(root=ROOT):
    sys.path.insert(0, str(root / "tools"))
    import site_data
    f = site_data.facts(root)
    ar=lambda n: str(n).translate(str.maketrans("0123456789","٠١٢٣٤٥٦٧٨٩"))
    return dict(version=f["version"], core=f["core"],
                pulled=len(f["pulled"]), rules=f["rules"], groups=f["groups"],
                core_ar=ar(f["core"]), pulled_ar=ar(len(f["pulled"])),
                rules_ar=ar(f["rules"]), groups_ar=ar(f["groups"]))

def load_i18n(root=ROOT):
    d={l:json.loads((root/f"docs/_i18n/{l}.json").read_text()) for l in ("en","ar")}
    if set(d["en"])!=set(d["ar"]): raise ValueError(f"i18n key parity: {set(d['en'])^set(d['ar'])}")
    for k in d["en"]:
        ph=lambda s:set(re.findall(r"\{\{(\w+)\}\}",s))
        # count placeholders differ by design (core vs core_ar): normalise _ar
        norm=lambda s:{x.removesuffix("_ar") for x in ph(s)}
        if norm(d["en"][k])!=norm(d["ar"][k]): raise ValueError(f"i18n placeholder parity {k}")
    return d

def render(tpl, ctx, partials, depth=0):
    if depth > 8: raise ValueError("partial cycle/depth")
    tpl = re.sub(r"\{\{>\s*([\w-]+)\}\}",
                 lambda m: render(partials[m.group(1)], ctx, partials, depth+1), tpl)
    tpl = re.sub(r"\{\{t:([\w-]+)\}\}",
                 lambda m: render(ctx["t"][m.group(1)], ctx, partials, depth+1), tpl)
    tpl = re.sub(r"\{\{current:([\w-]+)\}\}",
                 lambda m: ' aria-current="page"' if ctx.get("current") == m.group(1) else "", tpl)
    tpl = re.sub(r"\{\{\{(\w+)\}\}\}", lambda m: str(ctx.get(m.group(1), "")), tpl)
    tpl = re.sub(r"\{\{(\w+)\}\}", lambda m: html.escape(str(ctx.get(m.group(1), "")), quote=True), tpl)
    return tpl

def parse_page(p):
    t = p.read_text()
    m = re.match(r"<!--meta\s*(\{.*?\})\s*-->\s*", t, re.S)
    if not m: raise ValueError(f"{p}: missing <!--meta {{...}}--> frontmatter")
    return json.loads(m.group(1)), t[m.end():]

def _text(frag):
    return html.unescape(re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", frag))).strip()

def search_index(root=ROOT):
    """Derived from the skills/tools _src rows — one source, no typed copy."""
    src = root / "docs/_src"; items = []
    skills = (src / "skills.page.html").read_text() if (src / "skills.page.html").exists() else ""
    for cat, body in re.findall(
            r'<article class="row-item" data-cat="([^"]*)"[^>]*>(.*?)</article>', skills, re.S):
        name = re.search(r"<h3>(.*?)</h3>", body, re.S)
        desc = re.search(r"<p>(.*?)</p>", body, re.S)
        if name:
            items.append(dict(name=_text(name.group(1)),
                              desc=_text(desc.group(1)) if desc else "",
                              cat=html.unescape(cat), kind="skill"))
    tools = (src / "tools.page.html").read_text() if (src / "tools.page.html").exists() else ""
    for cat, cmd in re.findall(
            r'<div class="cmd" data-cat="([^"]*)"><code>python3 tools/([\w.-]+\.py)</code>', tools):
        items.append(dict(name=cmd, desc=f"Kit tool — run: python3 tools/{cmd}",
                          cat=html.unescape(cat), kind="tool"))
    return items

def search_rows(items):
    """Server-rendered no-JS results (Alpine x-for replaces when JS runs)."""
    return "".join(
        f'<article class="row-item"><h3>{html.escape(i["name"])}</h3>'
        f'<p>{html.escape(i["desc"])}</p>'
        f'<div class="meta">{html.escape(i["kind"])}<br>{html.escape(i["cat"])}</div></article>'
        for i in items)

def fill_counts(body, index):
    """Fill <span class="fcount" data-count-for="CAT"> from data-cat rows
    in this body; data-count-kind="skill|tool|all" from the search index."""
    cats = [html.unescape(c) for c in re.findall(r'data-cat="([^"]*)"', body)]
    body = re.sub(r'(<span class="fcount" data-count-for="([^"]*)"[^>]*>)[^<]*(</span>)',
                  lambda m: f'{m.group(1)}({len(cats) if html.unescape(m.group(2))=="all" else cats.count(html.unescape(m.group(2)))}){m.group(3)}',
                  body)
    kinds = [i["kind"] for i in index]
    body = re.sub(r'(<option value="\w+" data-count-kind="(\w+)">)([^<]*?)(?: \(\d+\))?(</option>)',
                  lambda m: f'{m.group(1)}{m.group(3)} ({len(kinds) if m.group(2)=="all" else kinds.count(m.group(2))}){m.group(4)}',
                  body)
    return body

def slug(label, seen):
    s = re.sub(r"[^a-z0-9]+", "-", label.lower()).strip("-") or "section"
    base, n = s, 2
    while s in seen:
        s = f"{base}-{n}"; n += 1
    seen.add(s); return s

def build_toc(body):
    """Scrollspy TOC from section/div ids + group/plain h2s.
    Injects slug ids into h2s that lack one. Returns (body, entries)."""
    entries, seen = [], set()
    token = re.compile(
        r'<(?:section|div)[^>]*\bid="([\w-]+)"[^>]*>|'
        r'<div class="group-h"><h2([^>]*)>(.*?)</h2>|'
        r'<h2([^>]*)>(.*?)</h2>', re.S)
    out, pos = [], 0
    pending = None  # section id waiting for its first h2 label
    for m in token.finditer(body):
        out.append(body[pos:m.start()]); pos = m.end()
        if m.group(1):  # section/div with id
            pending = m.group(1); seen.add(pending)
            out.append(m.group(0)); continue
        attrs, label = (m.group(2), m.group(3)) if m.group(3) is not None \
            else (m.group(4), m.group(5))
        text = _text(label)
        if pending:
            entries.append((pending, text)); pending = None
            out.append(m.group(0)); continue
        idm = re.search(r'\bid="([\w-]+)"', attrs or "")
        if idm:
            seen.add(idm.group(1)); entries.append((idm.group(1), text))
            out.append(m.group(0)); continue
        sid = slug(text, seen); entries.append((sid, text))
        out.append(m.group(0).replace("<h2", f'<h2 id="{sid}"', 1))
    out.append(body[pos:])
    # dedupe consecutive same-id, cap label length for the chip bar
    dedup = []
    for i, t in entries:
        if not dedup or dedup[-1][0] != i:
            dedup.append((i, t[:44]))
    return "".join(out), dedup

def toc_nav(entries, label="On this page"):
    if len(entries) < 3:
        return ""
    links = "".join(
        f'<a href="#{i}" data-toc="{i}" x-bind:class="linkClass" '
        f'x-bind:aria-current="linkCurrent">{html.escape(t)}</a>'
        for i, t in entries)
    return (f'<nav class="toc" x-data="psToc" aria-label="{html.escape(label, quote=True)}">'
            f'<span class="toc-label">{html.escape(label)}</span>{links}</nav>')

def page_ctx(meta, rel, f, i18n=None, index=None):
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
    strings=(i18n or load_i18n())[lang]
    meta={k:(render(v,dict(f,t=strings),{}) if isinstance(v,str) else v) for k,v in meta.items()}
    palette=json.dumps([{"t":strings.get(k,k),"h":h} for k,h in
        [("home","index.html"),("catalog","catalog.html"),("skills",root+"skills.html"),
         ("pulled","pulled.html"),("tools",root+"tools.html"),("search",root+"search.html"),
         ("proof","proof.html"),("gallery",root+"gallery.html"),("plugins",root+"plugins.html"),
         ("flows","flows.html")]],ensure_ascii=False)
    index = index if index is not None else []
    js_strings = json.dumps({k: strings.get(k, k) for k in JS_STRING_KEYS},
                            ensure_ascii=False)
    alpine = (f'<script src="{root}assets/alpine-csp-3.17.6.min.js" defer></script>'
              if rel in ALPINE_PAGES else "")
    return dict(meta, root=root, url=url, hreflang=hreflang, schema=schema,
                dir="rtl" if lang == "ar" else "ltr",
                locale="ar_EG" if lang == "ar" else "en_US",
                locale_alt="en_US" if lang == "ar" else "ar_EG",
                og_image=BASE + "assets/social-preview.png", t=strings, palette=palette,
                js_strings=js_strings, alpine_script=alpine,
                search_index=json.dumps(index, ensure_ascii=False),
                search_rows=search_rows(index), search_total=len(index),
                alt_home="ar/index.html" if lang=="en" else "../index.html", **f)

def alpine_assets(root=ROOT):
    """{docs-relative path: bytes} copied verbatim from the vendored pin."""
    out = {}
    for rel in (ALPINE_SRC, ALPINE_LICENCE):
        src = root / rel
        if src.exists():
            out[f"assets/{src.name}"] = src.read_bytes()
    return out

def build(root=ROOT, check=False):
    docs, src = root / "docs", root / "docs/_src"
    partials = {p.stem: p.read_text() for p in (docs / "_partials").glob("*.html")}
    f = facts(root); out = {}; urls = []; i18n = load_i18n(root)
    index = search_index(root)
    for p in sorted(src.rglob("*.page.html")):
        rel = str(p.relative_to(src)).removesuffix(".page.html") + ".html"
        meta, body = parse_page(p); ctx = page_ctx(meta, rel, f, i18n, index)
        if meta.get("toc"):
            body, entries = build_toc(body)
            body = body.replace("<!--toc-->", toc_nav(entries, ctx["t"].get("on_this_page","On this page")), 1)
        body = fill_counts(body, index)
        page = ("<!doctype html>\n<html lang=\"{{lang}}\" dir=\"{{dir}}\">"
                + partials["head"] + "<body x-data=\"psPage\">\n" + partials["nav"]
                + render(body, ctx, partials) + partials["footer"]
                + partials["scripts"] + "</body></html>\n")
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
    # vendored Alpine: copied at build, hash-drift floors in --check
    for rel, data in alpine_assets(root).items():
        dest = docs / rel
        if not dest.exists() or hashlib.sha256(dest.read_bytes()).digest() \
                != hashlib.sha256(data).digest():
            drift.append(f"{rel} (vendored Alpine copy drift)")
            if not check:
                dest.parent.mkdir(parents=True, exist_ok=True); dest.write_bytes(data)
    # duplicated chrome in sources = partials bypassed
    for p in src.rglob("*.page.html"):
        t = p.read_text()
        if re.search(r'<header class="nav"|<footer>|<div class="util">', t):
            drift.append(f"{p.relative_to(root)}: duplicated chrome in source")
    # Arabic accessible names: English alt/aria-label/title on an ar/
    # page (or hardcoded in a partial, which renders in both locales)
    # shipped silently while visible copy was Arabic (KIT-113).
    # Empty alt (decorative) and {{t:key}} dictionary strings pass.
    for p in src.rglob("*.page.html"):
        if "ar" not in p.relative_to(src).parts[:-1]:
            continue
        for attr, val in re.findall(r'(alt|aria-label|title)="([^"]*)"',
                                    p.read_text()):
            if val.strip() and "{{t:" not in val \
                    and not re.search(r"[\u0600-\u06FF]", val):
                drift.append(f"{p.relative_to(root)}: English {attr} on "
                             f"Arabic page: {val!r} — author Arabic or "
                             "use {{{{t:key}}}}")
    for p in (docs / "_partials").glob("*.html"):
        for attr, val in re.findall(r'(alt|aria-label|title)="([^"]*)"',
                                    p.read_text()):
            if val.strip() and "{{t:" not in val:
                drift.append(f"{p.relative_to(root)}: hardcoded {attr} "
                             f"{val!r} renders in both locales — use "
                             "{{{{t:key}}}}")
    return drift

def fixtures():
    import tempfile, shutil
    tmp = Path(tempfile.mkdtemp())
    try:
        (tmp / "docs/_partials").mkdir(parents=True); (tmp / "docs/_src").mkdir(parents=True); (tmp / "docs/_i18n").mkdir(parents=True)
        for l in ("en","ar"): (tmp/f"docs/_i18n/{l}.json").write_text('{"hi":"Hi {{rules}}"}')
        (tmp / "VERSION").write_text("0.0.1"); (tmp / "skills/x").mkdir(parents=True)
        (tmp / "skills/x/SKILL.md").write_text("x"); (tmp / "skills-lock.json").write_text('{"entries":[]}')
        (tmp / "tools").mkdir(); shutil.copy(ROOT / "tools/site_data.py", tmp / "tools/site_data.py")
        (tmp / "tools/detector.py").write_text("RULES=[1,2,3]\n")
        (tmp / "tools/assets").mkdir()
        (tmp / "tools/assets/alpine-csp-3.17.6.min.js").write_text("/*alpine-fixture*/")
        (tmp / "tools/assets/LICENSE-alpine.md").write_text("MIT fixture")
        for n, c in [("head", "<head><title>{{title}}</title>{{{hreflang}}}</head>"),
                     ("nav", '<header class="nav">NAV{{current:home}}{{t:hi}}</header>'),
                     ("footer", "<footer>FOOT</footer>"),
                     ("scripts", "<script></script>{{{alpine_script}}}")]:
            (tmp / f"docs/_partials/{n}.html").write_text(c)
        (tmp / "docs/_src/index.page.html").write_text(
            '<!--meta {"title":"T <x>","description":"D","lang":"en","current":"home","toc":true}-->'
            '<main><!--toc--><section id="a"><h2>Alpha</h2></section>'
            '<section id="b"><h2>Beta</h2></section><section><h2>Gamma Ray</h2></section></main>')
        (tmp / "docs/_src/proof.page.html").write_text(
            '<!--meta {"title":"P","description":"D","lang":"en","current":"proof"}--><main>plain</main>')
        (tmp / "docs/_src/skills.page.html").write_text(
            '<!--meta {"title":"S","description":"D","lang":"en"}--><main>'
            '<article class="row-item" data-cat="Build" id="x"><h3>x-skill</h3><p><b>X</b> — does x.</p></article></main>')
        (tmp / "docs/_src/tools.page.html").write_text(
            '<!--meta {"title":"T","description":"D","lang":"en"}--><main>'
            '<div class="cmd" data-cat="Gates &amp; checks"><code>python3 tools/x_check.py</code></div></main>')
        assert build(tmp) and "NAV aria-current" in (tmp / "docs/index.html").read_text()
        assert "T &lt;x&gt;" in (tmp / "docs/index.html").read_text()  # escaped
        idx = (tmp / "docs/index.html").read_text()
        assert 'class="toc"' in idx and 'href="#a"' in idx and 'id="gamma-ray"' in idx, "toc"
        assert "alpine-csp-3.17.6.min.js" in idx, "alpine on interactive page"
        assert "alpine-csp" not in (tmp / "docs/proof.html").read_text(), "no alpine on plain page"
        assert (tmp / "docs/assets/alpine-csp-3.17.6.min.js").read_text() == "/*alpine-fixture*/"
        assert search_index(tmp) == [
            {"name": "x-skill", "desc": "X — does x.", "cat": "Build", "kind": "skill"},
            {"name": "x_check.py", "desc": "Kit tool — run: python3 tools/x_check.py",
             "cat": "Gates & checks", "kind": "tool"}], search_index(tmp)
        assert not build(tmp, check=True)  # no drift after build
        (tmp / "docs/assets/alpine-csp-3.17.6.min.js").write_text("tampered")
        assert any("Alpine" in d for d in build(tmp, check=True)), "alpine drift floors"
        build(tmp)
        (tmp / "docs/_partials/nav.html").write_text('<header class="nav">NAV2</header>')
        assert build(tmp, check=True) == ["index.html", "proof.html",
                                          "skills.html", "tools.html"]  # nav edit propagates
        build(tmp); assert "NAV2" in (tmp / "docs/index.html").read_text()
        # E1 takeover floor on the shipped partial + dictionaries:
        # toggle/panel/CTA wired, a descriptor per roster link EN+AR
        nav = (ROOT / "docs/_partials/nav.html").read_text()
        for marker in ('x-data="psNav"', 'data-nav-toggle',
                       'aria-controls="mobile-nav"', 'aria-expanded="false"',
                       'id="mobile-nav"', 'role="dialog"', 'take-cta',
                       '{{t:install_kit}}'):
            assert marker in nav, f"takeover marker missing: {marker}"
        dicts = load_i18n(ROOT)
        for slug in ("home", "catalog", "skills", "pulled", "tools",
                     "search", "proof", "gallery", "plugins", "flows"):
            assert f"{{{{t:desc_{slug}}}}}" in nav, f"desc_{slug} not in nav"
            for lang in ("en", "ar"):
                assert dicts[lang][f"desc_{slug}"].strip(), (lang, slug)
        # KIT-113: English accessible name on an Arabic page floors;
        # Arabic alt + empty decorative alt pass
        (tmp / "docs/_src/ar").mkdir()
        ar_page = tmp / "docs/_src/ar/proof.page.html"
        ar_page.write_text(
            '<!--meta {"title":"P","description":"D","lang":"ar"}-->'
            '<main><img src="x.webp" alt="Layout panel">'
            '<img src="y.webp" alt=""></main>')
        assert any("English alt on Arabic page" in d
                   for d in build(tmp, check=True)), "ar English alt floors"
        ar_page.write_text(
            '<!--meta {"title":"P","description":"D","lang":"ar"}-->'
            '<main><img src="x.webp" alt="لوحة التخطيط">'
            '<img src="y.webp" alt=""></main>')
        build(tmp)
        assert not any("English" in d or "hardcoded" in d
                       for d in build(tmp, check=True)), "ar Arabic alt passes"
        print("ok build_site fixtures: partials, escaping, current, drift, propagation, "
              "alpine copy/drift + interactive-only, toc, derived search index, "
              "E1 takeover markers + EN/AR descriptors, ar accessible-name floor")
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
