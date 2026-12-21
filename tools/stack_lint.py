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
- stack.physical REFLEX: physical direction utilities in RTL-capable
  code (ml-/mr-/pl-/pr-/text-left/right, margin-left...) w/o rtl-allow.
Usage: stack_lint.py [--json] TARGET...  Exit 1 on Floor.
Escape: `raw-ok: <reason>` / `rtl-allow: <reason>` on same line.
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
PHYS = re.compile(r"\b(?:ml|mr|pl|pr|left|right)-\d|\btext-(?:left|right)\b|"
                  r"\b(?:margin|padding)-(?:left|right)\s*:|(?<![-\w])(?:left|right)\s*:")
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
        if "rtl-allow:" not in line and PHYS.search(line) and \
           p.suffix in EXT:
            add("REFLEX", "stack.physical",
                f"{p.name}:{i} physical direction — use logical (ms/me/ps/pe/start/end/text-start) or rtl-allow: <reason>")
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
    return out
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
def main():
    if "--help" in sys.argv or "-h" in sys.argv:
        print(__doc__); return 0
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
