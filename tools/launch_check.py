#!/usr/bin/env python3
"""Launch evidence checker: OG/hreflang/form/sitemap/robots/AR page,
COMPOSED with copy_check + nav_check floors. Never READY while any
composed gate floors (external review 2026-12-20: launch_check blessed
a scaffold copy_check blocked). --no-compose skips the composed
gates for callers that already run them (detector runs copy+nav
itself; re-running inside launch double-executed and double-counted
the same floors as launch.evidence). Standalone default composes."""
import argparse, re, subprocess, sys
from pathlib import Path
TOOLS = Path(__file__).resolve().parent
def run_fixtures():
    import tempfile
    def site(root, en_extra, ar_extra):
        s = Path(root); (s/"ar").mkdir(parents=True); (s/"assets").mkdir()
        head = '<link rel="icon" href="/f.svg"><meta property="og:title" content="T"><meta property="og:image" content="/o.png">'
        (s/"index.html").write_text(f'<html lang="en"><head>{head}{en_extra}</head><body><a href="/ar/">AR</a><form data-endpoint=""></form></body></html>')
        (s/"ar/index.html").write_text(f'<html lang="ar" dir="rtl"><head>{head}{ar_extra}</head><body><a href="/">EN</a></body></html>')
        (s/"sitemap.xml").write_text("<urlset/>"); (s/"robots.txt").write_text("User-agent: *")
        (s/"assets/tokens.css").write_text(":root{}")
        return s
    good_en = '<link rel="alternate" hreflang="ar" href="/ar/"><link rel="alternate" hreflang="x-default" href="/"><meta property="og:locale" content="en_US"><meta property="og:locale:alternate" content="ar_SA">'
    good_ar = '<link rel="alternate" hreflang="en" href="/"><link rel="alternate" hreflang="x-default" href="/"><meta property="og:locale" content="ar_SA"><meta property="og:locale:alternate" content="en_US">'
    with tempfile.TemporaryDirectory() as td:
        g = site(Path(td)/"good", good_en, good_ar)
        b = site(Path(td)/"bad", good_en.replace('content="ar_SA"','content="en_GB"'), good_ar)
        rg = subprocess.run([sys.executable, __file__, str(g)], capture_output=True, text=True)
        rb = subprocess.run([sys.executable, __file__, str(b)], capture_output=True, text=True)
        ok_good = "og:locale parity EN page" in rg.stdout and "FAIL: og:locale" not in rg.stdout
        ok_bad = "FAIL: og:locale parity EN page" in rb.stdout
        rn = subprocess.run([sys.executable, __file__, "--no-compose", str(b)], capture_output=True, text=True)
        ok_nc = rn.returncode == 1 and "composed" not in rn.stdout
    print(f"fixture launch-og/good: {'PASS' if ok_good else 'FAIL'}")
    print(f"fixture launch-og/bad: {'PASS (rejected)' if ok_bad else 'FAIL'}")
    print(f"fixture launch/no-compose: {'PASS' if ok_nc else 'FAIL'}")
    return 0 if ok_good and ok_bad and ok_nc else 1

def main():
    ap = argparse.ArgumentParser(description=__doc__); ap.add_argument("site", nargs="?"); ap.add_argument("--fixtures", action="store_true"); ap.add_argument("--no-compose", action="store_true"); a = ap.parse_args()
    if a.fixtures: return run_fixtures()
    if not a.site: ap.print_help(); return 2
    s = Path(a.site); fails = []
    def need(cond, msg):
        print(("ok: " if cond else "FAIL: ") + msg)
        if not cond: fails.append(msg)
    en = (s/"index.html").read_text() if (s/"index.html").exists() else ""
    ar = (s/"ar/index.html").read_text() if (s/"ar/index.html").exists() else ""
    need(bool(en), "EN index"); need('dir="rtl"' in ar and 'lang="ar"' in ar, "AR RTL page")
    need("hreflang" in en and "hreflang" in ar, "hreflang EN+AR")
    need("og:title" in en and "og:image" in en, "OG tags")
    # og:locale/hreflang parity: each page declares its own locale and
    # the alternate; x-default present both ways. A page pair that
    # disagrees sends crawlers/social scrapers the wrong language.
    def has(txt, *pats): return all(re.search(p, txt) for p in pats)
    need(has(en, r'og:locale" content="en[_-]', r'og:locale:alternate" content="ar[_-]'),
         "og:locale parity EN page (en + alternate ar)")
    need(has(ar, r'og:locale" content="ar[_-]', r'og:locale:alternate" content="en[_-]'),
         "og:locale parity AR page (ar + alternate en)")
    need('hreflang="x-default"' in en and 'hreflang="x-default"' in ar,
         "hreflang x-default EN+AR")
    need("<form" in en and "data-endpoint" in en, "form + endpoint hook (empty=placeholder, labelled)")
    need((s/"sitemap.xml").exists(), "sitemap"); need((s/"robots.txt").exists(), "robots")
    need((s/"assets/tokens.css").exists(), "tokens wired")
    need('rel="icon"' in en or "rel='icon'" in en, "favicon linked (brand-assets)")
    for gate in (() if a.no_compose else ("copy_check.py", "nav_check.py")):
        r = subprocess.run([sys.executable, str(TOOLS/gate), str(s)],
                           capture_output=True, text=True)
        floors = [l for l in r.stdout.splitlines() if l.startswith("FLOOR")]
        need(r.returncode == 0 and not floors,
             f"{gate} composed: {len(floors)} floor(s)" + (f" — first: {floors[0][:110]}" if floors else ""))
    print("READY" if not fails else f"NOT READY: {len(fails)} fail(s)")
    return 1 if fails else 0
if __name__ == "__main__": sys.exit(main())
