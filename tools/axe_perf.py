#!/usr/bin/env python3
"""Axe a11y + perf-budget evidence for a static site (fail-closed).

Axe: axe-core JS from the pinned harness install
(tests/node_modules/axe-core/axe.min.js, via @axe-core/playwright pin in
tests/package.json) injected into Playwright Chromium. Install once:
  cd tests && npm install        # exact pins + package-lock.json
  python3 -m venv ~/.cache/pw-venv && ~/.cache/pw-venv/bin/pip install playwright==1.66.1
  ~/.cache/pw-venv/bin/playwright install chromium
Perf: local static server; LCP/CLS via PerformanceObserver, resource
weight from PerformanceResourceTiming. Local numbers are a PROXY for
budget regression, not field data or a device lab — label them so.
Budgets default LCP<2500ms CLS<0.1 weight<600KB JS<60KB per page;
override with --budget lcp_ms=..,cls=..,weight_kb=..,js_kb=...
Usage: axe_perf.py SITE [PAGE ...] [--json=FILE] [--budget k=v,...]
Exit 0 pass, 1 violations/over-budget, 2 UNVERIFIED (no harness).
"""
import json, os, subprocess, sys, time
from pathlib import Path

KIT = Path(__file__).resolve().parent.parent
AXE = KIT / "tests/node_modules/axe-core/axe.min.js"
BUDGET = {"lcp_ms": 2500, "cls": 0.1, "weight_kb": 600, "js_kb": 60}
PERF_JS = """() => new Promise(res => {
  let lcp = 0, cls = 0;
  new PerformanceObserver(l => { for (const e of l.getEntries()) lcp = e.startTime; })
    .observe({type: 'largest-contentful-paint', buffered: true});
  new PerformanceObserver(l => { for (const e of l.getEntries())
    if (!e.hadRecentInput) cls += e.value; })
    .observe({type: 'layout-shift', buffered: true});
  setTimeout(() => {
    const rs = performance.getEntriesByType('resource');
    const sum = f => rs.filter(f).reduce((a, r) => a + (r.transferSize || 0), 0);
    const nav = performance.getEntriesByType('navigation')[0] || {};
    res({lcp_ms: Math.round(lcp), cls: +cls.toFixed(4),
      requests: rs.length + 1,
      weight_kb: Math.round(((nav.transferSize || 0) + sum(() => true)) / 1024),
      js_kb: Math.round(sum(r => r.name.endsWith('.js')) / 1024 * 10) / 10,
      css_kb: Math.round(sum(r => r.name.endsWith('.css')) / 1024 * 10) / 10,
      img_kb: Math.round(sum(r => /\\.(png|svg|jpg|webp)/.test(r.name)) / 1024),
      font_kb: Math.round(sum(r => /fonts\\.(googleapis|gstatic)/.test(r.name)) / 1024)});
  }, 1200);
})"""


def main():
    if "--help" in sys.argv or "-h" in sys.argv:
        print(__doc__); return 0
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if not args:
        print(__doc__); return 2
    site, pages = Path(args[0]), args[1:] or ["/", "/ar/"]
    for a in sys.argv[1:]:
        if a.startswith("--budget="):
            for kv in a.split("=", 1)[1].split(","):
                k, v = kv.split("="); BUDGET[k] = float(v)
    if not AXE.exists():
        print("UNVERIFIED: axe-core not installed (cd tests && npm install)")
        return 2
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        print("UNVERIFIED: playwright not installed (see docstring)")
        return 2
    srv = subprocess.Popen([sys.executable, "-m", "http.server", "8937",
                            "--directory", str(site)],
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(0.6)
    results = {}
    try:
        with sync_playwright() as pw:
            exe = os.environ.get('AXE_PERF_CHROMIUM')
            browser = pw.chromium.launch(executable_path=exe, args=['--no-sandbox']) if exe else pw.chromium.launch()
            for path in pages:
                page = browser.new_page(viewport={"width": 1280, "height": 900})
                errors = []
                page.on("pageerror", lambda e: errors.append(str(e)))
                page.goto(f"http://127.0.0.1:8937{path}", wait_until="load")
                perf = page.evaluate(PERF_JS)
                page.add_script_tag(path=str(AXE))
                axe = page.evaluate(
                    """async () => { const r = await axe.run(document,
                      {runOnly: {type: 'tag',
                        values: ['wcag2a','wcag2aa','wcag21a','wcag21aa']}});
                      return {violations: r.violations.map(v => ({
                        id: v.id, impact: v.impact, help: v.help,
                        nodes: v.nodes.length,
                        sample: v.nodes.slice(0,3).map(n => n.target.join(' '))})),
                        passes: r.passes.length,
                        incomplete: r.incomplete.length}; }""")
                results[path] = {"perf": perf, "axe": axe, "pageerrors": errors}
                page.close()
            browser.close()
    finally:
        srv.terminate()
    fails = 0
    for path, r in results.items():
        p, v = r["perf"], r["axe"]["violations"]
        over = [k for k in BUDGET if p[k] > BUDGET[k]]
        fails += len(v) + len(over) + len(r["pageerrors"])
        print(f"{path}: axe violations={len(v)} passes={r['axe']['passes']} "
              f"incomplete={r['axe']['incomplete']} | LCP={p['lcp_ms']}ms "
              f"CLS={p['cls']} weight={p['weight_kb']}KB js={p['js_kb']}KB "
              f"css={p['css_kb']}KB img={p['img_kb']}KB font={p['font_kb']}KB "
              f"req={p['requests']}" + (f" OVER-BUDGET:{over}" if over else ""))
        for x in v:
            print(f"  AXE {x['impact']} {x['id']} x{x['nodes']}: {x['help']} {x['sample']}")
        for e in r["pageerrors"]:
            print(f"  PAGEERROR {e}")
    for a in sys.argv[1:]:
        if a.startswith("--json="):
            Path(a.split("=", 1)[1]).write_text(json.dumps(
                {"budget": BUDGET, "pages": results}, ensure_ascii=False, indent=1))
    print("FAIL" if fails else
          "PASS: 0 axe violations, in budget (local proxy, not field data)")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
