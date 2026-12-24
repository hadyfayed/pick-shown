#!/usr/bin/env python3
"""Overflow gate (KIT-093): long unbreakable strings (slash paths, URLs,
code) in rendered pages must wrap inside their column, never overlap the
next. Static, deterministic: every shipped stylesheet must carry the
overflow guard (overflow-wrap:anywhere for code/mono, minmax(0,...) grid
columns, min-width:0 grid/flex children, pre scrolls), and any page with
a >38-char unbreakable token must link a guarded stylesheet (or carry the
guard inline). Rendered proof is the browser audit; this floors regress.
Usage: overflow_check.py [DOCS_DIR] | --fixtures
"""
import re, sys, tempfile
from pathlib import Path

GUARD_MARK = "overflow guard"
REQUIRED = ["overflow-wrap:anywhere", "minmax(0", "min-width:0", "overflow-x:auto"]
TOKEN = re.compile(r"[^\s<>\"']{39,}")

def css_guarded(text):
    return GUARD_MARK in text and all(r in text for r in REQUIRED)

def check(docs):
    docs = Path(docs); errs = []
    def err(msg, f=None): errs.append(f"FLOOR layout.overflow {msg}" + (f" [{f}]" if f else ""))
    css = {}
    for p in docs.rglob("*.css"):
        if "_src" in p.parts: continue
        css[p.resolve()] = css_guarded(p.read_text(errors="ignore"))
        if not css[p.resolve()]:
            err(f"stylesheet lacks overflow guard: {p.relative_to(docs)}", p)
    for p in docs.rglob("*.html"):
        if "_src" in p.parts or "_partials" in p.parts: continue
        h = p.read_text(errors="ignore")
        text = re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", h, flags=re.S)
        text = re.sub(r"<[^>]+>", " ", text)
        long_tokens = [t for t in TOKEN.findall(text) if "/" in t or "." in t]
        if not long_tokens: continue
        guarded = GUARD_MARK in h
        for href in re.findall(r'href="([^"]+\.css)"', h):
            if href.startswith("http"): continue
            target = (p.parent / href).resolve()
            if css.get(target): guarded = True
        # generated catalog inlines system.css
        if "overflow-wrap:anywhere" in h and "minmax(0" in h: guarded = True
        if not guarded:
            err(f"{p.relative_to(docs)}: unbreakable token {long_tokens[0][:60]}… without guarded CSS", p)
    return errs

def fixtures():
    with tempfile.TemporaryDirectory() as d:
        d = Path(d)
        (d / "bad.css").write_text(".row-item{display:grid;grid-template-columns:230px 1fr auto}")
        (d / "bad.html").write_text('<link href="bad.css"><h3>catalog/skills/pulled/tools/search/gallery/proof/plugins</h3>')
        assert check(d), "flawed fixture must floor"
        (d / "bad.css").write_text("/* overflow guard */ code{overflow-wrap:anywhere}"
            ".row-item{grid-template-columns:minmax(0,230px) minmax(0,1fr)}.row-item>*{min-width:0}pre{overflow-x:auto}")
        assert not check(d), f"guarded fixture must pass: {check(d)}"
    print("overflow fixtures ok (flawed floors, guarded passes)")
    return 0

if __name__ == "__main__":
    if "--help" in sys.argv or "-h" in sys.argv: print(__doc__); sys.exit(0)
    if "--fixtures" in sys.argv: sys.exit(fixtures())
    docs = sys.argv[1] if len(sys.argv) > 1 else "docs"
    errs = check(docs)
    for e in errs: print(e)
    print(f"overflow_check: {'FAIL' if errs else 'ok'} ({len(errs)} floor)")
    sys.exit(1 if errs else 0)
