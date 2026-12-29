#!/usr/bin/env python3
"""Stack lint: framework/templating hazards agents actually ship.

Rules (references/frontend-landscape.md):
- stack.raw-output FLOOR: unescaped template output (|safe, |raw,
  {!! !!}, {{{ }}}, <%- non-include, raw/html_safe, templ.Raw,
  Html.Raw/MarkupString, th:utext, PreEscaped) without `raw-ok:` reason.
- stack.licence REFLEX/FLOOR: Shoelace (sunset), Prime w/o licence key
  note, MUI X / Chakra Pro / Web Awesome Pro imports.
- stack.hydration REFLEX: Astro client:* on likely-static component.
- stack.boundary REFLEX: hooks in Next file without 'use client' when
  it also exports async server component / metadata.
- stack.legacy-syntax REFLEX: Svelte export let / $: in runes project
  (file uses $state/$props), Solid prop destructuring hint.
Alpine lane (references/frontend-landscape.md item 10):
- alpine.standard-build FLOOR: standard Alpine build (evaluates
  expressions, forces CSP unsafe-eval) or unsafe-eval beside Alpine.
  Only @alpinejs/csp pinned/vendored passes. Escape: alpine-ok: reason.
- alpine.x-html FLOOR: x-html renders raw HTML (user data = XSS);
  x-text escapes. Escape: alpine-ok: sanitized <how> on same line.
- alpine.unpinned-cdn FLOOR: Alpine from a CDN without an exact
  x.y.z pin (@3, @latest, bare package). Vendor pinned offline.
- alpine.missing-cloak REFLEX: x-show/x-if without x-cloak flashes
  pre-init content.
- alpine.toggle-aria FLOOR/REFLEX: toggle button (aria-controls, or
  toggle/open/close/menu/drawer/accordion handler) without
  aria-expanded (static or bound).
Usage: stack_lint.py [--json] TARGET... | --fixtures  Exit 1 on Floor.
Physical direction utilities are NOT checked here: rtl_check.py
owns that condition as rtl.physical FLOOR (stack.physical REFLEX
duplicated it at a weaker severity; retired 2026-12-25).
Escape: `raw-ok: <reason>` on same line.
"""
import json, re, sys
from pathlib import Path
EXT = {".html",".htm",".tsx",".jsx",".ts",".js",".vue",".svelte",".astro",
       ".jinja",".jinja2",".j2",".twig",".tera",".askama",".njk",".hbs",
       ".handlebars",".liquid",".ejs",".erb",".blade.php",".php",".cshtml",
       ".razor",".templ",".go",".rs",".css",".scss"}
SKIP = {".git","node_modules","vendor","apps","__pycache__",".agents",
        ".claude",".grok","examples","fixtures","templates","scaffolds"}
RAW = [
 (r"\|\s*safe\b", "|safe"), (r"\|\s*raw\b", "|raw"),
 (r"\{!!", "{!! !!}"), (r"\{\{\{", "{{{ }}}"),
 (r"<%-(?!\s*include)", "<%- raw"), (r"\bhtml_safe\b|\braw\s*\(", "raw/html_safe"),
 (r"templ\.Raw\s*\(", "templ.Raw"), (r"Html\.Raw\s*\(|MarkupString", "Html.Raw"),
 (r"th:utext", "th:utext"), (r"PreEscaped\s*\(", "PreEscaped"),
 (r"autoescape\s+false|escape\s*=\s*\"none\"", "autoescape off"),
]
def scan_file(p):
    t = p.read_text(errors="ignore"); out = []
    def add(sev, rule, msg):
        out.append({"severity": sev, "file": str(p),
                    "message": f"{rule} {msg}"})
    for i, line in enumerate(t.splitlines(), 1):
        if "raw-ok:" not in line:
            for pat, name in RAW:
                if re.search(pat, line):
                    add("FLOOR", "stack.raw-output",
                        f"{p.name}:{i} unescaped {name} — escape or raw-ok: <reason>")
                    break
    low = t.lower()
    if "@shoelace-style" in low or "shoelace" in low and "import" in low:
        add("REFLEX", "stack.licence", f"{p.name} Shoelace is sunset (2025) — Web Awesome successor")
    if re.search(r"from\s+['\"]primereact|from\s+['\"]primevue|@primeng/", t) \
       and "licence" not in low and "license" not in low:
        add("REFLEX", "stack.licence", f"{p.name} PrimeUI 2026 licence: eligibility/key must be recorded")
    if re.search(r"@mui/x-|@chakra-ui/pro|webawesome.*\bpro\b", low):
        add("REFLEX", "stack.licence", f"{p.name} paid-tier import (MUI X/Chakra Pro/WA Pro) — licence gate")
    if p.suffix == ".astro":
        for m in re.finditer(r"<([A-Z]\w*)[^>]*client:(load|idle|visible)", t):
            add("REFLEX", "stack.hydration",
                f"{p.name} client:{m.group(2)} on <{m.group(1)}> — justify hydration or ship static")
    if p.suffix in {".tsx", ".jsx"} and re.search(r"\buse(?:State|Effect|Ref)\s*\(", t) \
       and "use client" not in t and re.search(r"export\s+(?:async\s+)?(?:default|const\s+metadata)", t) \
       and ("next" in low or "app/" in str(p)):
        add("REFLEX", "stack.boundary",
            f"{p.name} hooks without 'use client' in Next app file — server/client boundary")
    if p.suffix == ".svelte" and re.search(r"\$(?:state|props|derived)\b", t) \
       and re.search(r"^\s*export\s+let\b|^\s*\$:", t, re.M):
        add("REFLEX", "stack.legacy-syntax",
            f"{p.name} legacy Svelte syntax mixed with runes")
    if "alpine" in t.lower() or "x-data" in t or "x-show" in t \
            or "x-html" in t:
        scan_alpine(p, t, add)
    return out

# --- Alpine lane -------------------------------------------------------
# Standard build = alpinejs package (any CDN/local name) that is not
# the @alpinejs/csp build. CSP build references always carry "csp".
ALPINE_STD = re.compile(
    r"(?:alpinejs(?!/csp)|alpine(?:\.min)?\.js|alpine@)", re.I)
ALPINE_CDN = re.compile(
    r"https?://[^\"\'\s]*(?:alpinejs|@alpinejs/csp)[^\"\'\s]*", re.I)
EXACT_PIN = re.compile(r"@\d+\.\d+\.\d+\b|/\d+\.\d+\.\d+/")
TOGGLE_HANDLER = re.compile(
    r"(?:@click|x-on:click)\s*=\s*[\"\'][^\"\']*"
    r"(?:toggle|open|expand|menu|drawer|accordion)", re.I)
TAG_RE = re.compile(r"<(button|a|div|section|nav|span|p|li|ul|form)\b[^>]*>", re.I)

def scan_alpine(p, t, add):
    for i, line in enumerate(t.splitlines(), 1):
        if "alpine-ok:" in line:
            continue
        low = line.lower()
        is_csp = "@alpinejs/csp" in low or "alpine-csp" in low
        if "alpine" in t.lower() and (
                re.search(r"(?:script-src|default-src)[^\"'<]*unsafe-eval", low)
                or ("content-security-policy" in low
                    and "unsafe-eval" in low and "<meta" in low)):
            add("FLOOR", "alpine.standard-build",
                f"{p.name}:{i} CSP unsafe-eval beside Alpine — use the "
                "@alpinejs/csp build, keep script-src 'self'")
        elif ALPINE_STD.search(line) and not is_csp and \
                ("script" in low or "src=" in low or "import" in low
                 or "cdn" in low or "unpkg" in low or "jsdelivr" in low):
            add("FLOOR", "alpine.standard-build",
                f"{p.name}:{i} standard Alpine build evaluates expressions "
                "(forces unsafe-eval) — use @alpinejs/csp pinned/vendored")
        for m in ALPINE_CDN.finditer(line):
            if not EXACT_PIN.search(m.group(0)):
                add("FLOOR", "alpine.unpinned-cdn",
                    f"{p.name}:{i} Alpine CDN without exact x.y.z pin: "
                    f"{m.group(0)} — pin exact or vendor offline")
        if re.search(r"\bx-html\s*=", line):
            add("FLOOR", "alpine.x-html",
                f"{p.name}:{i} x-html renders raw HTML — user data is XSS; "
                "use x-text, or alpine-ok: sanitized <how>")
    for m in TAG_RE.finditer(t):
        tag = m.group(0)
        line = t.count("\n", 0, m.start()) + 1
        if re.search(r"\bx-(?:show|if)\s*=", tag) and "x-cloak" not in tag:
            add("REFLEX", "alpine.missing-cloak",
                f"{p.name}:{line} x-show/x-if without x-cloak flashes "
                "pre-init — add x-cloak + [x-cloak]{{display:none}}")
        if m.group(1).lower() in ("button", "a") and \
                "aria-expanded" not in tag:
            if "aria-controls" in tag and TOGGLE_HANDLER.search(tag):
                add("FLOOR", "alpine.toggle-aria",
                    f"{p.name}:{line} toggle with aria-controls but no "
                    "aria-expanded — bind x-bind:aria-expanded")
            elif TOGGLE_HANDLER.search(tag):
                add("REFLEX", "alpine.toggle-aria",
                    f"{p.name}:{line} toggle handler without "
                    "aria-expanded — bind x-bind:aria-expanded")

def collect(targets):
    files = []
    for tg in targets:
        p = Path(tg)
        if p.is_file(): files.append(p)
        elif p.is_dir():
            for f in p.rglob("*"):
                if f.is_file() and not (set(f.parts) & SKIP) and \
                   (f.suffix in EXT or f.name.endswith(".blade.php")):
                    files.append(f)
    return files
def fixtures():
    base = Path(__file__).resolve().parent / "fixtures" / "alpine"
    bad = {}
    for f in sorted((base / "bad").glob("*")):
        for e in scan_file(f):
            bad.setdefault(e["message"].split()[0], []).append(f.name)
    good = [e for f in sorted((base / "good").glob("*"))
            for e in scan_file(f)]
    want = ["alpine.standard-build", "alpine.x-html",
            "alpine.unpinned-cdn", "alpine.missing-cloak",
            "alpine.toggle-aria"]
    ok = True
    for rule in want:
        hit = rule in bad
        ok = ok and hit
        print(f"fixture alpine/{rule}: "
              f"{'PASS (rejected ' + ','.join(bad[rule]) + ')' if hit else 'FAIL (accepted)'}")
    print(f"fixture alpine/good: "
          f"{'PASS (clean)' if not good else 'FAIL ' + str(good)}")
    return 0 if ok and not good else 1
def main():
    if "--help" in sys.argv or "-h" in sys.argv:
        print(__doc__); return 0
    if "--fixtures" in sys.argv:
        return fixtures()
    args = [a for a in sys.argv[1:] if a != "--json"]
    findings = [f for p in collect(args or ["."]) for f in scan_file(p)]
    if "--json" in sys.argv:
        print(json.dumps(findings))
    else:
        for f in findings: print(f"{f['severity']} {f['message']}")
        print(f"stack_lint: {sum(f['severity']=='FLOOR' for f in findings)} floor, "
              f"{sum(f['severity']=='REFLEX' for f in findings)} reflex")
    return 1 if any(f["severity"] == "FLOOR" for f in findings) else 0
if __name__ == "__main__":
    sys.exit(main())
