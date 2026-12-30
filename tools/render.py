#!/usr/bin/env python3
"""Unified screenshot / Arabic proof via Playwright Chromium.

  render.py shot URL|FILE --out PNG [--width 1440] [--height 900] [--full]
  render.py arabic TEXT --out PNG [--width 900] [--font-size 40]
            [--html-out proof.html]
  render.py check          # dependency report, exit 0 route / 2 none
  render.py --fixtures

Thin CLI over tools/screenshot.py, the shared Playwright core
(route discovery, venv re-exec, scroll/settle shot, fail-closed
exit 2 UNVERIFIED with the exact one-command install). This file
owns only the Arabic shaping proof: real Chromium shaping of an
lang=ar dir=rtl HTML page (host Arabic font stack) — no
Pillow/RAQM requirement, no generated Arabic text.
"""
import argparse, html, importlib.util, re, sys, tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import screenshot as _shot

ROOT = Path(__file__).resolve().parent.parent
INSTALL = _shot.SETUP
find_route = _shot.find_route
candidate_pythons = _shot.candidate_pythons
ARABIC_FONT_STACK = ('"Noto Sans Arabic","Noto Naskh Arabic",'
                     '"Segoe UI",Tahoma,sans-serif')


def shot(src, out, width=1440, height=900, full=False, argv=None):
    if not src.startswith(("http://", "https://", "file://")) \
            and not Path(src).exists():
        print(f"failure: not a URL or existing file: {src}")
        return 2
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    rc = _shot.shot(src, out, width, height, full)
    if rc == 0:
        print(f"shot: {out} ({width}x{height}{' full' if full else ''})")
    return rc


def arabic_html(text, font_size=40):
    """Shaping-safe proof page: Chromium does bidi/shaping, text escaped."""
    return ("<!doctype html>\n<html lang=\"ar\" dir=\"rtl\">\n"
            "<meta charset=\"utf-8\">\n<title>Arabic proof</title>\n"
            "<style>body{margin:0;padding:48px;background:#fff;color:#111;"
            f"font-family:{ARABIC_FONT_STACK};font-size:{font_size}px;"
            "line-height:1.7} .note{font-size:14px;color:#555;"
            "direction:ltr;text-align:left}</style>\n"
            f"<p dir=\"rtl\" lang=\"ar\">{html.escape(text)}</p>\n"
            "<p class=\"note\">Arabic proof via Chromium shaping "
            "(host Arabic font); reviewer verdict still required.</p>\n"
            "</html>\n")


def arabic(text, out, width=900, font_size=40, html_out=None, argv=None):
    page = arabic_html(text, font_size)
    if html_out:
        Path(html_out).parent.mkdir(parents=True, exist_ok=True)
        Path(html_out).write_text(page)
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as td:
        proof = Path(td) / "arabic-proof.html"
        proof.write_text(page)
        rc = _shot.shot(str(proof), out, width, 600, True)
    if rc == 0:
        print(f"arabic: {out} (Chromium shaping, dir=rtl)")
    return rc


def check():
    kind, py, detail = find_route()
    print(f"python: {sys.executable}")
    print(f"playwright (this interpreter): "
          f"{'importable' if importlib.util.find_spec('playwright') else 'absent'}")
    cands = candidate_pythons()
    print(f"venv candidates: {', '.join(str(c) for c in cands) or 'none'}")
    print("pillow/raqm: not required")
    if kind:
        print(f"ok: render route available ({kind}): {detail}")
        return 0
    print(f"UNVERIFIED: no render route — {detail}")
    print(f"install (once, from kit root): {INSTALL}")
    return 2


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--fixtures", action="store_true")
    sub = ap.add_subparsers(dest="cmd")
    s = sub.add_parser("shot", help="screenshot URL or local file")
    s.add_argument("src")
    s.add_argument("--out", required=True)
    s.add_argument("--width", type=int, default=1440)
    s.add_argument("--height", type=int, default=900)
    s.add_argument("--full", action="store_true")
    a = sub.add_parser("arabic", help="Arabic shaping proof PNG")
    a.add_argument("text")
    a.add_argument("--out", required=True)
    a.add_argument("--width", type=int, default=900)
    a.add_argument("--font-size", type=int, default=40)
    a.add_argument("--html-out", help="also keep the proof HTML")
    sub.add_parser("check", help="dependency report")
    args = ap.parse_args(argv)
    if args.fixtures:
        return fixtures()
    if args.cmd == "shot":
        return shot(args.src, args.out, args.width, args.height,
                    args.full, argv=argv)
    if args.cmd == "arabic":
        return arabic(args.text, args.out, args.width, args.font_size,
                      args.html_out, argv=argv)
    if args.cmd == "check":
        return check()
    ap.print_help()
    return 0


# ------------------------------------------------------------ fixtures
def _install_sh_pin(package):
    """`package==X.Y.Z` as install.sh pins it (one source of truth)."""
    text = (Path(__file__).resolve().parent.parent / "install.sh").read_text()
    m = re.search(rf"\b{re.escape(package)}==[\d.]+", text)
    return m.group(0) if m else f"{package}==<unpinned in install.sh>"


def fixtures():
    import contextlib, io
    cases = []
    page = arabic_html("سلام <b>بالعالم</b>", 32)
    cases.append(("arabic html: rtl/lang, escaped, no Pillow",
                  'dir="rtl"' in page and 'lang="ar"' in page
                  and "&lt;b&gt;" in page and "سلام" in page))
    cases.append(("exact install command",
                  INSTALL == "python3 -m venv .venv && .venv/bin/pip "
                             f"install {_install_sh_pin('playwright')} && "
                             ".venv/bin/playwright install chromium"))
    cases.append(("shared core is screenshot.py",
                  _shot.find_route is find_route
                  and Path(_shot.__file__).name == "screenshot.py"))
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        rc = check()
    report = buf.getvalue()
    cases.append(("check reports deps, exit 0 route / 2 none",
                  rc in (0, 2) and "playwright" in report
                  and "pillow/raqm: not required" in report
                  and (rc == 0 or INSTALL in report)))
    kind, _, _ = find_route()
    with tempfile.TemporaryDirectory() as td:
        out = Path(td) / "arabic.png"
        if kind == "import":  # real browser proof when available here
            with contextlib.redirect_stdout(io.StringIO()):
                rc = arabic("سلام بالعالم", out)
            cases.append(("arabic render -> real PNG (browser present)",
                          rc == 0 and out.read_bytes()[:8]
                          == b"\x89PNG\r\n\x1a\n"))
            src = Path(td) / "page.html"
            src.write_text("<h1>hi</h1>")
            with contextlib.redirect_stdout(io.StringIO()):
                rc = shot(str(src), Path(td) / "shot.png", 800, 600)
            cases.append(("shot local file -> real PNG",
                          rc == 0 and (Path(td) / "shot.png").exists()))
        elif kind is None:  # fail closed, exact command, no fake PNG
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                rc = arabic("سلام", out, argv=["arabic", "سلام",
                                                "--out", str(out)])
            cases.append(("no browser route: exit 2 + install, no PNG",
                          rc == 2 and INSTALL in buf.getvalue()
                          and not out.exists()))
        else:  # venv route: re-exec path, don't trigger it inside fixtures
            cases.append(("venv route discovered (re-exec not run in "
                          "fixtures)", True))
        with contextlib.redirect_stdout(io.StringIO()):
            rc = shot(str(Path(td) / "nope.html"), Path(td) / "x.png")
        cases.append(("shot missing file exit 2", rc == 2))
    ok = True
    for name, passed in cases:
        print(f"{'ok  ' if passed else 'FAIL'} {name}")
        ok = ok and passed
    print(f"render fixtures: {sum(p for _, p in cases)}/{len(cases)} passed")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
