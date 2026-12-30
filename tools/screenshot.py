#!/usr/bin/env python3
"""Screenshot a local page/URL via Playwright Chromium; fail closed.

No venv ritual: plain `python3 tools/screenshot.py page.html out.png`
finds Playwright in the current interpreter, $VIRTUAL_ENV, ./.venv,
./venv, or the kit root's .venv/venv, and re-execs itself with that
interpreter when needed. `--check` reports the route found (or the
setup below) without taking a shot.

One-command setup (host, once; then plain python3 just works):
  python3 -m venv .venv && .venv/bin/pip install playwright==1.66.1 && .venv/bin/playwright install chromium

Usage: screenshot.py SRC OUT [--width 1280] [--height 900] [--full]
       screenshot.py --check | --diff A B | --fixtures
Exit 2 = UNVERIFIED (no Playwright/Chromium route available).
Visual-diff: --diff compares two PNGs (Pillow pixel diff if present,
else byte/hash + size only, labelled)."""
import argparse, hashlib, importlib.util, os, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SETUP = ("python3 -m venv .venv && .venv/bin/pip install playwright==1.66.1 "
         "&& .venv/bin/playwright install chromium")
REEXEC_ENV = "KIT_SCREENSHOT_REEXEC"


def _probe(python):
    """(ok, detail): can `python` import playwright AND launch chromium
    (browser binary present)? Subprocess probe, never installs."""
    code = ("from playwright.sync_api import sync_playwright\n"
            "import os\n"
            "with sync_playwright() as pw:\n"
            "    p = pw.chromium.executable_path\n"
            "    print(p if os.path.exists(p) else 'MISSING:' + p)\n")
    try:
        r = subprocess.run([str(python), "-c", code], capture_output=True,
                           text=True, timeout=30)
    except Exception as e:
        return False, f"probe failed ({e})"
    out = r.stdout.strip().splitlines()[-1] if r.stdout.strip() else ""
    if r.returncode == 0 and out and not out.startswith("MISSING:"):
        return True, out
    if out.startswith("MISSING:"):
        return False, f"playwright present, chromium binary missing ({out[8:]})"
    tail = (r.stderr.strip().splitlines() or ["import failed"])[-1]
    return False, tail


def candidate_pythons():
    seen, out = set(), []
    roots = [Path.cwd(), ROOT]
    if os.environ.get("VIRTUAL_ENV"):
        roots.insert(0, Path(os.environ["VIRTUAL_ENV"]).parent)
    for base in roots:
        for venv in (".venv", "venv"):
            for rel in ("bin/python", "bin/python3", "Scripts/python.exe"):
                p = base / venv / rel
                if p.exists() and str(p) not in seen:
                    seen.add(str(p)); out.append(p)
    return out


def find_route():
    """(kind, python_or_None, detail). kind: 'import' (this
    interpreter), 'venv' (re-exec with that python), or None."""
    if importlib.util.find_spec("playwright") is not None:
        ok, detail = _probe(sys.executable)
        if ok:
            return "import", None, f"playwright in {sys.executable}; chromium {detail}"
        import_detail = detail
    else:
        import_detail = f"no playwright in {sys.executable}"
    if os.environ.get(REEXEC_ENV):
        return None, None, import_detail + " (already re-execed; not looping)"
    for py in candidate_pythons():
        if Path(py).resolve() == Path(sys.executable).resolve():
            continue
        ok, detail = _probe(py)
        if ok:
            return "venv", py, f"playwright in {py}; chromium {detail}"
    return None, None, import_detail + "; no usable .venv/venv playwright found"


def check():
    kind, py, detail = find_route()
    if kind:
        print(f"ok: screenshot route available ({kind}): {detail}")
        return 0
    print(f"UNVERIFIED: no screenshot route — {detail}")
    print(f"setup (once, then plain `python3 tools/screenshot.py …` works): {SETUP}")
    return 2


def shot(src, out, width, height, full):
    kind, py, detail = find_route()
    if kind is None:
        print(f"UNVERIFIED: screenshot route unavailable — {detail}")
        print(f"setup (once): {SETUP}")
        return 2
    if kind == "venv":
        env = dict(os.environ, **{REEXEC_ENV: "1"})
        cmd = [str(py), str(Path(__file__).resolve()), src, out,
               "--width", str(width), "--height", str(height)]
        if full:
            cmd.append("--full")
        return subprocess.run(cmd, env=env).returncode
    from playwright.sync_api import sync_playwright
    url = src if src.startswith(("http://", "https://", "file://")) \
        else Path(src).resolve().as_uri()
    try:
        with sync_playwright() as pw:
            b = pw.chromium.launch()
            pg = b.new_page(viewport={"width": width, "height": height})
            pg.goto(url, wait_until="networkidle", timeout=30000)
            # Scroll through so IntersectionObserver reveals/counters fire,
            # then force final state: repeat-mode [data-scroll] elements
            # hide again off-screen, and stagger delays can outlast the
            # settle wait — full-page shots must show everything.
            pg.evaluate("""async () => { for (let y=0;y<document.body.scrollHeight;y+=600){
              scrollTo(0,y); await new Promise(r=>setTimeout(r,80)); } scrollTo(0,0);
              const s=document.createElement('style');
              s.textContent=('[data-scroll],.reveal{transition-delay:0s!important;'
                +'opacity:1!important;transform:none!important;filter:none!important}');
              document.head.append(s);
              document.querySelectorAll('[data-scroll],.reveal')
                .forEach(el=>el.classList.add('in'));
              await new Promise(r=>setTimeout(r,800)); }""")
            pg.screenshot(path=out, full_page=full)
            b.close()
    except Exception as e:
        print(f"UNVERIFIED: screenshot failed: {e}"); return 2
    print(f"ok: {out} ({Path(out).stat().st_size} bytes)"); return 0


def diff(a, b):
    pa, pb = Path(a), Path(b)
    ha = hashlib.sha256(pa.read_bytes()).hexdigest()
    hb = hashlib.sha256(pb.read_bytes()).hexdigest()
    if ha == hb:
        print("identical"); return 0
    try:
        from PIL import Image
        ia, ib = Image.open(pa).convert("RGB"), Image.open(pb).convert("RGB")
        if ia.size != ib.size:
            print(f"DIFF: size {ia.size} vs {ib.size}"); return 1
        px = sum(1 for x, y in zip(ia.getdata(), ib.getdata()) if x != y)
        print(f"DIFF: {px}/{ia.size[0]*ia.size[1]} pixels differ "
              f"({px/(ia.size[0]*ia.size[1])*100:.2f}%)")
    except Exception:
        print(f"DIFF: hashes differ ({pa.stat().st_size} vs {pb.stat().st_size} "
              "bytes); install Pillow for pixel diff")
    return 1


def fixtures():
    import tempfile
    cases = []
    kind, py, detail = find_route()
    cases.append(("check exit matches route availability",
                  check() == (0 if kind else 2)))
    cases.append(("setup is one command with venv+playwright+chromium",
                  SETUP.count("&&") == 2 and "playwright install chromium" in SETUP))
    with tempfile.TemporaryDirectory() as td:
        a, b = Path(td) / "a.png", Path(td) / "b.png"
        a.write_bytes(b"\x89PNG same"); b.write_bytes(b"\x89PNG same")
        cases.append(("diff identical = 0", diff(str(a), str(b)) == 0))
        b.write_bytes(b"\x89PNG different!")
        cases.append(("diff different = 1", diff(str(a), str(b)) == 1))
        if kind:
            html = Path(td) / "p.html"
            html.write_text("<h1>proof</h1>")
            out = Path(td) / "shot.png"
            rc = shot(str(html), str(out), 400, 300, False)
            cases.append(("real chromium shot writes PNG",
                          rc == 0 and out.read_bytes()[:4] == b"\x89PNG"))
        else:
            out = Path(td) / "shot.png"
            rc = shot(str(Path(td) / "p.html"), str(out), 400, 300, False)
            cases.append(("no route fails closed UNVERIFIED (exit 2, no file)",
                          rc == 2 and not out.exists()))
    ok = True
    for name, passed in cases:
        print(f"{'ok  ' if passed else 'FAIL'} {name}"); ok = ok and passed
    print(f"screenshot fixtures: {sum(p for _, p in cases)}/{len(cases)} passed")
    return 0 if ok else 1


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("src", nargs="?"); ap.add_argument("out", nargs="?")
    ap.add_argument("--width", type=int, default=1280)
    ap.add_argument("--height", type=int, default=900)
    ap.add_argument("--full", action="store_true")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--fixtures", action="store_true")
    ap.add_argument("--diff", nargs=2, metavar=("A", "B"))
    a = ap.parse_args()
    if a.check: return check()
    if a.fixtures: return fixtures()
    if a.diff: return diff(*a.diff)
    if not a.src or not a.out: ap.error("src and out required (or --check/--diff A B)")
    return shot(a.src, a.out, a.width, a.height, a.full)


if __name__ == "__main__":
    sys.exit(main())
