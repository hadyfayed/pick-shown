#!/usr/bin/env python3
"""Navigation gate: dead links, reachability, breadcrumb, aria-current,
labelled pagination (kit-original, stdlib only).

Patterns: references/navigation.md. Rules (severity in detector):
  nav.dead-link    FLOOR   internal href resolves to no file / no #id,
                           or bare href="#" placeholder link
  nav.orphan       FLOOR   page unreachable from header nav, footer, or
                           sitemap.xml (404/auth/coming-soon exempt:
                           standalone by design, see navigation.md)
  nav.breadcrumb   FLOOR   deep/detail page (path depth >=2 after locale
                           prefix) has no breadcrumb
                   REFLEX  shallow inner page has no breadcrumb
                           (override with recorded reason)
                   FLOOR   breadcrumb present but unlabelled, or last
                           item lacks aria-current="page"
  nav.aria-current FLOOR   nav self-link without aria-current="page";
                           .active class with no aria-current (visual-only
                           active state); >1 aria-current="page" in a nav;
                           aria-current="page" on a link to another page
  nav.pagination   FLOOR   pagination / prev-next nav without aria-label,
                           or current page item without aria-current
  nav.mobile-menu  FLOOR   menu toggle button without aria-expanded
  nav.footer       REFLEX  multi-page site page (non-standalone) with no
                           footer nav (footer sitemap pattern)
  nav.locale-parity FLOOR  ar/ locale exists but an EN page has no
                           ar/ counterpart (or vice versa), or a page
                           lacks hreflang to its counterpart — AR home
                           with EN-only inner pages is not bilingual

Static HTML only: JS-rendered nav is invisible here (label UNVERIFIED,
check in browser harness). Extensionless and directory URLs resolve to
.html / index.html. External/mailto/tel/data links are out of scope.
Usage: nav_check.py <site-dir> [--json] | nav_check.py --fixtures
Exit 1 on FLOOR findings.
"""
import json, re, sys
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urlparse

KIT = Path(__file__).resolve().parent.parent
STANDALONE = {"404.html", "auth.html", "coming-soon.html", "login.html",
              "signup.html", "sign-in.html", "sign-up.html", "reset.html",
              "reset-password.html"}
LOCALES = {"ar", "en"}
VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input",
        "link", "meta", "param", "source", "track", "wbr"}


class Page(HTMLParser):
    """Collect links with ancestor context (header/nav/footer/breadcrumb/
    pagination), ids, toggles. Ancestor = open-element stack."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.stack = []          # (tag, attrs dict)
        self.links = []          # dicts: href, ctx set, attrs, text
        self.ids = set()
        self.toggles = []        # button attrs that look like menu toggles
        self.navs = []           # (attrs, ctx) for every <nav>
        self._cur = None

    def _ctx(self):
        ctx = set()
        for tag, at in self.stack:
            cls = at.get("class", "")
            if tag == "header":
                ctx.add("header")
            if tag == "footer":
                ctx.add("footer")
            if tag == "nav":
                ctx.add("nav")
                if "breadcrumb" in cls or "breadcrumb" in at.get("aria-label", "").lower():
                    ctx.add("breadcrumb")
                if re.search(r"\b(pagination|pager|prev-next|post-nav)\b", cls):
                    ctx.add("pagination")
            if "breadcrumb" in cls:
                ctx.add("breadcrumb")
            if re.search(r"\b(pagination|pager|prev-next|post-nav)\b", cls):
                ctx.add("pagination")
            if "footer-sitemap" in cls:
                ctx.add("footer")
        return ctx

    def handle_starttag(self, tag, attrs):
        at = dict(attrs)
        if at.get("id"):
            self.ids.add(at["id"])
        if tag == "nav":
            self.navs.append((at, self._ctx()))
        if tag == "button" and (re.search(r"\b(burger|menu-toggle|nav-toggle)\b",
                                           at.get("class", ""))
                                or at.get("aria-label", "").lower() in ("menu", "open menu")):
            self.toggles.append(at)
        if tag == "a" and "href" in at:
            self._cur = {"href": at["href"], "attrs": at, "ctx": self._ctx(), "text": ""}
            self.links.append(self._cur)
        if tag not in VOID:
            self.stack.append((tag, at))

    def handle_startendtag(self, tag, attrs):
        at = dict(attrs)
        if at.get("id"):
            self.ids.add(at["id"])

    def handle_endtag(self, tag):
        if tag == "a":
            self._cur = None
        for i in range(len(self.stack) - 1, -1, -1):
            if self.stack[i][0] == tag:
                del self.stack[i:]
                break

    def handle_data(self, data):
        if self._cur is not None:
            self._cur["text"] += data


def resolve(site, page_rel, href):
    """-> (kind, target_rel_or_None, fragment)
    kind: external | fragment | internal | placeholder"""
    href = href.strip()
    if href in ("", "#"):
        return ("placeholder", None, "")
    if re.match(r"(?i)^(https?:)?//|^(mailto|tel|sms|data|javascript):", href):
        return ("external", None, "")
    u = urlparse(href)
    path, frag = unquote(u.path), u.fragment
    if not path:
        return ("fragment", page_rel, frag)
    if path.startswith("/"):
        rel = path.lstrip("/")
    else:
        base = str(Path(page_rel).parent)
        rel = str(Path(base) / path) if base != "." else path
    # normalise ./ ../ without touching the filesystem
    parts = []
    for p in rel.split("/"):
        if p in ("", "."):
            continue
        if p == "..":
            if parts:
                parts.pop()
        else:
            parts.append(p)
    rel = "/".join(parts)
    for cand in (rel, rel + ".html", (rel + "/index.html").lstrip("/"),
                 "index.html" if rel == "" else rel):
        if cand and (site / cand).is_file():
            return ("internal", cand, frag)
    return ("internal", None, frag)  # dead: no candidate file


def check(site):
    site = Path(site)
    pages = sorted(p.relative_to(site).as_posix()
                   for p in site.rglob("*.html")
                   if ".git" not in p.parts and "node_modules" not in p.parts)
    parsed = {}
    for rel in pages:
        pg = Page()
        pg.feed((site / rel).read_text(errors="ignore"))
        parsed[rel] = pg
    out = []

    def add(sev, rule, msg, rel):
        out.append({"severity": sev, "rule": rule, "message": msg,
                    "file": str(site / rel)})

    reachable = set()
    sitemap = site / "sitemap.xml"
    if sitemap.exists():
        for loc in re.findall(r"<loc>([^<]+)</loc>", sitemap.read_text(errors="ignore")):
            kind, tgt, _ = resolve(site, "index.html", urlparse(loc.strip()).path or "/")
            if tgt:
                reachable.add(tgt)

    for rel in pages:
        pg = parsed[rel]
        name = Path(rel).name
        standalone = name in STANDALONE
        segs = [s for s in rel.split("/") if s]
        if segs and segs[0] in LOCALES:
            segs = segs[1:]
        is_home = name == "index.html" and len(segs) <= 1

        for link in pg.links:
            kind, tgt, frag = resolve(site, rel, link["href"])
            if kind == "placeholder":
                add("FLOOR", "nav.dead-link",
                    f"bare href=\"#\" placeholder link ({link['text'].strip()[:40]!r})", rel)
                continue
            if kind == "external":
                continue
            if tgt is None:
                add("FLOOR", "nav.dead-link",
                    f"dead internal link {link['href']!r} — no such page", rel)
                continue
            if frag and tgt in parsed and frag not in parsed[tgt].ids:
                add("FLOOR", "nav.dead-link",
                    f"dead anchor {link['href']!r} — no id=\"{frag}\" in {tgt}", rel)
            if link["ctx"] & {"header", "footer"} or "nav" in link["ctx"]:
                reachable.add(tgt)

            # aria-current correctness on nav links
            if "nav" in link["ctx"] and "breadcrumb" not in link["ctx"] \
                    and "pagination" not in link["ctx"]:
                cur = link["attrs"].get("aria-current")
                # duplicate self-links (mega + top bar): one aria-current="page",
                # duplicates/section parents aria-current="true" — checked below
                if tgt == rel and not frag and cur not in ("page", "true") \
                        and "header" in link["ctx"]:
                    add("FLOOR", "nav.aria-current",
                        f"nav link to this page ({link['href']!r}) lacks aria-current", rel)
                if cur == "page" and tgt != rel:
                    add("FLOOR", "nav.aria-current",
                        f"aria-current=\"page\" on nav link to another page ({link['href']!r})", rel)
                if re.search(r"\b(active|current)\b", link["attrs"].get("class", "")) \
                        and not cur:
                    add("FLOOR", "nav.aria-current",
                        f"visual-only active state (class) on {link['href']!r} without aria-current", rel)

        # >1 aria-current=page inside primary navs (breadcrumb/pagination exempt)
        prim = [l for l in pg.links if "nav" in l["ctx"] and "header" in l["ctx"]
                and not l["ctx"] & {"breadcrumb", "pagination"}
                and l["attrs"].get("aria-current") == "page"]
        if len(prim) > 1:
            add("FLOOR", "nav.aria-current",
                f"{len(prim)} aria-current=\"page\" links in primary nav — exactly one", rel)

        # breadcrumb
        crumbs = [l for l in pg.links if "breadcrumb" in l["ctx"]]
        has_crumb = bool(crumbs) or any(
            "breadcrumb" in at.get("class", "") for at, _ in pg.navs)
        if not is_home and not standalone and not has_crumb:
            deep = len(segs) >= 2
            add("FLOOR" if deep else "REFLEX", "nav.breadcrumb",
                f"{'deep/detail' if deep else 'inner'} page has no breadcrumb "
                f"(references/navigation.md)", rel)
        if has_crumb:
            labelled = any(at.get("aria-label") for at, _ in pg.navs
                           if "breadcrumb" in at.get("class", "")
                           or "breadcrumb" in at.get("aria-label", "").lower())
            if not labelled:
                add("FLOOR", "nav.breadcrumb",
                    "breadcrumb nav has no aria-label (e.g. \"Breadcrumb\")", rel)
            text = (site / rel).read_text(errors="ignore")
            if not re.search(r"breadcrumb[\s\S]{0,2000}?aria-current=\"page\"", text):
                add("FLOOR", "nav.breadcrumb",
                    "breadcrumb last item lacks aria-current=\"page\"", rel)

        # pagination / prev-next labelling
        for at, _ in pg.navs:
            cls = at.get("class", "")
            if re.search(r"\b(pagination|pager|prev-next|post-nav)\b", cls) \
                    and not (at.get("aria-label") or at.get("aria-labelledby")):
                add("FLOOR", "nav.pagination",
                    f"pagination/prev-next nav (class={cls!r}) has no aria-label", rel)
        pag_links = [l for l in pg.links if "pagination" in l["ctx"]]
        if pag_links and not any(l["attrs"].get("aria-current") == "page"
                                 for l in pag_links):
            # prev/next-only navs have no current item; numbered ones must mark it
            if any(re.fullmatch(r"\d+", l["text"].strip()) for l in pag_links):
                add("FLOOR", "nav.pagination",
                    "numbered pagination has no aria-current=\"page\" item", rel)

        # mobile menu toggle
        for t in pg.toggles:
            if "aria-expanded" not in t:
                add("FLOOR", "nav.mobile-menu",
                    "menu toggle button lacks aria-expanded", rel)

        # footer sitemap presence
        if len(pages) > 1 and not standalone and not is_home:
            if not any("footer" in l["ctx"] for l in pg.links):
                add("REFLEX", "nav.footer",
                    "inner page has no footer nav / footer sitemap", rel)

    # locale parity: ar/<path> mirrors <path> for every page, hreflang both ways
    if "ar/index.html" in pages:
        for rel in pages:
            if rel.startswith("ar/"):
                en = rel[3:]
                if en not in pages:
                    add("FLOOR", "nav.locale-parity",
                        f"AR page has no EN counterpart ({en})", rel)
                elif 'hreflang="en"' not in (site / rel).read_text(errors="ignore"):
                    add("FLOOR", "nav.locale-parity",
                        "AR page lacks hreflang=\"en\" to its EN counterpart", rel)
            else:
                if "ar/" + rel not in pages:
                    add("FLOOR", "nav.locale-parity",
                        f"EN page has no Arabic counterpart (ar/{rel}) — "
                        "author it or drop the AR locale claim", rel)
                elif 'hreflang="ar"' not in (site / rel).read_text(errors="ignore"):
                    add("FLOOR", "nav.locale-parity",
                        "EN page lacks hreflang=\"ar\" to its AR counterpart", rel)

    for rel in pages:
        if Path(rel).name in STANDALONE:
            continue
        if rel not in reachable and rel != "index.html":
            add("FLOOR", "nav.orphan",
                "page unreachable from header nav, footer, or sitemap.xml", rel)
    seen, deduped = set(), []
    for f in out:  # same link repeated in header/footer = one finding
        k = (f["severity"], f["rule"], f["message"], f["file"])
        if k not in seen:
            seen.add(k); deduped.append(f)
    return deduped


def fixtures():
    base = KIT / "tools/fixtures/nav"
    good = check(base / "good")
    bad = check(base / "bad")
    ok = True
    gf = [f for f in good if f["severity"] == "FLOOR"]
    print(f"nav fixtures good: {len(gf)} floor, "
          f"{sum(1 for f in good if f['severity'] == 'REFLEX')} reflex")
    for f in good:
        print(f"  {f['severity']} {f['rule']}: {f['message']} ({Path(f['file']).name})")
    if gf:
        ok = False
    want = {"nav.dead-link", "nav.orphan", "nav.breadcrumb",
            "nav.aria-current", "nav.pagination", "nav.mobile-menu",
            "nav.locale-parity"}
    got = {f["rule"] for f in bad if f["severity"] == "FLOOR"}
    print(f"nav fixtures bad: floor rules {sorted(got)}")
    for f in bad:
        print(f"  {f['severity']} {f['rule']}: {f['message']} ({Path(f['file']).name})")
    if not want <= got:
        print(f"  MISSING expected floor rules: {sorted(want - got)}")
        ok = False
    print("nav fixtures:", "PASS" if ok else "FAIL")
    return 0 if ok else 1


def main():
    if "--help" in sys.argv or "-h" in sys.argv:
        print(__doc__); return 0
    args = [a for a in sys.argv[1:] if a != "--json"]
    if "--fixtures" in args:
        return fixtures()
    if not args:
        print(__doc__)
        return 2
    findings = []
    for a in args:
        findings += check(a)
    if "--json" in sys.argv:
        print(json.dumps(findings))
    else:
        for f in findings:
            print(f"{f['severity']} {f['rule']} {f['file']}: {f['message']}")
        fl = sum(1 for f in findings if f["severity"] == "FLOOR")
        rf = sum(1 for f in findings if f["severity"] == "REFLEX")
        print(f"nav_check: {fl} floor, {rf} reflex")
    return 1 if any(f["severity"] == "FLOOR" for f in findings) else 0


if __name__ == "__main__":
    sys.exit(main())
