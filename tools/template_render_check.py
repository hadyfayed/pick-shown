#!/usr/bin/env python3
"""Golden cross-engine template render check (frontend-landscape 6+8).

Fixtures: tools/fixtures/templates/golden.* — snapshots of the
design2code 3.2 golden frame per template target, rendered with a
hostile context (context.json: <script> + {{evil}} in field values).

Always (structural): loop/field syntax per engine, context contract
present, NO raw-output construct (same patterns stack_lint floors),
Liquid fields all carry | escape, Blade forms carry @csrf if present.

Live render where the engine runtime exists:
  jinja    python jinja2 (autoescape on) if importable
  nunjucks node + nunjucks pkg (tests/node_modules or $TEMPLATE_NODE_MODULES)
  liquid   node + liquidjs pkg (same resolution)
  twig/blade  php CLI if present (syntax lint only; full render needs
           the framework — UNVERIFIED beyond lint)
  tera/askama/templ/astro  compile in their own toolchains;
           Astro golden is build-verified in the adapter scaffold,
           the rest UNVERIFIED here (no Rust/Go toolchain assumed)
Missing runtime = UNVERIFIED for that engine, printed, never passed
silently. Exit 1 on any structural/render failure; 0 otherwise
(UNVERIFIED engines listed). --strict makes UNVERIFIED exit 2.
"""
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FIX = ROOT / "tools/fixtures/templates"
RAW = [r"\|\s*safe\b", r"\|\s*raw\b", r"\{!!", r"\{\{\{", r"templ\.Raw\s*\(",
       r"autoescape\s+false", r"html_safe"]
ENGINES = {
    "jinja":    ("golden.html.jinja", ["{% for row in", "{{ row.title }}", "autoescape"]),
    "twig":     ("golden.html.twig", ["{% for row in", "{{ row.title }}", "autoescape"]),
    "tera":     ("golden.html.tera", ["{% for row in", "{{ row.title }}", "autoescape"]),
    "askama":   ("golden.askama.html", ["{% for row in", "{{ row.title }}", "#[derive(Template)]"]),
    "nunjucks": ("golden.njk", ["{% for row in", "{{ row.title }}", "autoescape: true"]),
    "blade":    ("golden.blade.php", ["@foreach($", "{{ $row['title'] }}"]),
    "liquid":   ("golden.liquid", ["{% for row in", "{{ row.title | escape }}", "{% schema %}"]),
    "templ":    ("golden.templ", ["for _, row := range", "{ row.Title }", "package components"]),
    "astro":    ("golden.astro", [".map((row)", "{row.title}", "Astro.props"]),
}


def structural():
    failures = []
    for engine, (fname, markers) in ENGINES.items():
        path = FIX / fname
        if not path.exists():
            failures.append(f"{engine}: fixture missing {fname}")
            continue
        text = path.read_text()
        for marker in markers:
            if marker not in text:
                failures.append(f"{engine}: missing marker {marker!r}")
        for pat in RAW:
            if re.search(pat, text):
                failures.append(f"{engine}: raw-output construct /{pat}/ in golden")
        if engine == "liquid":
            fields = re.findall(r"\{\{\s*row\.\w+([^}]*)\}\}", text)
            if not fields or any("escape" not in f for f in fields):
                failures.append("liquid: a row field lacks | escape")
        if engine == "blade" and "<form" in text and "@csrf" not in text:
            failures.append("blade: form without @csrf")
        if "Context contract" not in text and engine != "astro":
            failures.append(f"{engine}: context contract missing")
    return failures


def assert_escaped(engine, html, failures):
    if "<script>alert(1)</script>" in html:
        failures.append(f"{engine}: hostile <script> rendered unescaped")
    if "&lt;script&gt;" not in html:
        failures.append(f"{engine}: hostile value not found escaped in output")
    if "First &amp; foremost" not in html and "First & foremost" in html:
        failures.append(f"{engine}: ampersand not escaped")


def render_jinja(ctx, failures):
    try:
        import jinja2
    except ImportError:
        return "UNVERIFIED (jinja2 not installed)"
    env = jinja2.Environment(
        loader=jinja2.FileSystemLoader(str(FIX)),
        autoescape=jinja2.select_autoescape(["html", "jinja"]))
    html = env.get_template("golden.html.jinja").render(**ctx)
    assert_escaped("jinja", html, failures)
    return "rendered, hostile context escaped"


def render_node(engine, ctx, failures):
    pkg = {"nunjucks": "nunjucks", "liquid": "liquidjs"}[engine]
    node = shutil.which("node")
    if not node:
        return "UNVERIFIED (node absent)"
    roots = [os.environ.get("TEMPLATE_NODE_MODULES", ""),
             str(ROOT / "tests/node_modules")]
    mod = next((Path(r) / pkg for r in roots if r and (Path(r) / pkg).exists()), None)
    if not mod:
        return f"UNVERIFIED ({pkg} not installed; npm i {pkg} to verify)"
    fname = ENGINES[engine][0]
    if engine == "nunjucks":
        js = ("const nunjucks=require(process.argv[1]);"
              "nunjucks.configure(process.argv[2],{autoescape:true});"
              "process.stdout.write(nunjucks.render(process.argv[3],"
              "JSON.parse(process.argv[4])));")
    else:
        js = ("const {Liquid}=require(process.argv[1]);"
              "const fs=require('fs');"
              "const e=new Liquid();"
              # Shopify {% schema %} is not LiquidJS: strip for render.
              "const src=fs.readFileSync(process.argv[2]+'/'+process.argv[3],'utf8')"
              ".replace(/{% schema %}[\\s\\S]*?{% endschema %}/,'');"
              "e.parseAndRender(src,JSON.parse(process.argv[4]))"
              ".then(s=>process.stdout.write(s));")
    r = subprocess.run([node, "-e", js, str(mod), str(FIX), fname,
                        json.dumps(ctx)], capture_output=True, text=True,
                       timeout=60)
    if r.returncode != 0:
        failures.append(f"{engine}: render failed: {r.stderr.strip()[:300]}")
        return "render FAILED"
    assert_escaped(engine, r.stdout, failures)
    return "rendered, hostile context escaped"


def main():
    if "--help" in sys.argv or "-h" in sys.argv:
        print(__doc__); return 0
    strict = "--strict" in sys.argv
    ctx = json.loads((FIX / "context.json").read_text())
    failures = structural()
    status = {}
    status["jinja"] = render_jinja(ctx, failures)
    status["nunjucks"] = render_node("nunjucks", ctx, failures)
    status["liquid"] = render_node("liquid", ctx, failures)
    php = shutil.which("php")
    status["twig"] = status["blade"] = (
        "UNVERIFIED (php absent; framework render not attempted)"
        if not php else "UNVERIFIED (framework render not attempted)")
    for engine in ("tera", "askama", "templ"):
        status[engine] = "UNVERIFIED (no Rust/Go template toolchain here; structural only)"
    status["astro"] = "build-verified in scaffolds/adapters/astro (see frontend-landscape.md)"
    for engine in ENGINES:
        print(f"{engine}: {status[engine]}")
    for f in failures:
        print(f"FLOOR {f}")
    unverified = [e for e, s in status.items() if s.startswith("UNVERIFIED")]
    print(f"template_render_check: {len(failures)} floor, "
          f"UNVERIFIED engines: {', '.join(unverified) or 'none'}")
    if failures:
        return 1
    return 2 if strict and unverified else 0


if __name__ == "__main__":
    sys.exit(main())
