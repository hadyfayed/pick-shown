#!/usr/bin/env python3
"""Shaping-safe Arabic render; fails closed (exit 2 UNVERIFIED).

Routes (auto = first available):
  1. chromium (default): real HTML (lang=ar dir=rtl, host Arabic
     default font — font contract: Inter Latin, host Arabic, Plex
     only if opted in) screenshotted via tools/screenshot.py, which
     finds Playwright in .venv/venv/system. No Pillow/RAQM needed.
  2. pillow: Pillow+RAQM with --font, or a discovered host Arabic
     font whose coverage is verified (fontTools cmap) — tofu risk
     refuses. Use --route pillow --font X to proof a specific file.
--check reports both routes and the one auto would take.
Setup for chromium route: python3 tools/screenshot.py --check
(prints the one command)."""
import argparse, glob, html, subprocess, sys, tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ARABIC_PROBE = "سلامابتثجحخدذرزسشصضطظعغفقكلمنهوية"


def coverage(font_path):
    try:
        from fontTools.ttLib import TTFont
        cmap = TTFont(font_path).getBestCmap()
        return all(ord(c) in cmap for c in ARABIC_PROBE)
    except Exception:
        return None


def find_arabic_font():
    """Host Arabic font with verified coverage, or None. Known Noto
    Arabic/Naskh locations first, then fontconfig :lang=ar."""
    candidates = []
    for pat in ("/usr/share/fonts/**/NotoSansArabic-Regular.ttf",
                "/usr/share/fonts/**/NotoNaskhArabic-Regular.ttf",
                "/usr/share/fonts/**/NotoSansArabic*.ttf",
                "/Library/Fonts/*Arabic*.ttf",
                str(Path.home() / "Library/Fonts/*Arabic*.ttf")):
        candidates += sorted(glob.glob(pat, recursive=True))
    try:
        r = subprocess.run(["fc-match", ":lang=ar", "-f", "%{file}"],
                           capture_output=True, text=True, timeout=10)
        if r.returncode == 0 and r.stdout.strip():
            candidates.append(r.stdout.strip())
    except Exception:
        pass
    for c in candidates:
        if Path(c).exists() and coverage(c) is True:
            return c
    return None


def pillow_status(font=None):
    """(ok, msg, font_used)"""
    try:
        from PIL import Image, ImageDraw, ImageFont, features
    except ImportError:
        return False, "Pillow not installed", None
    if not features.check("raqm"):
        return False, "Pillow without RAQM", None
    used = font or find_arabic_font()
    if not used:
        return False, ("no --font and no host Arabic font with verified "
                       "coverage found (tofu risk) — refusing"), None
    cov = coverage(used)
    if cov is False:
        return False, f"font {used} lacks Arabic coverage (tofu) — refusing", None
    if cov is None:
        return False, (f"font coverage UNVERIFIED for {used} "
                       "(fontTools absent/unreadable) — refusing"), None
    try:
        f = ImageFont.truetype(used, 32)
        ImageDraw.Draw(Image.new("RGB", (200, 60))).text(
            (0, 0), "سلام", font=f, direction="rtl", language="ar")
    except Exception as e:
        return False, f"shaping probe failed ({e}); use Chromium route", None
    return True, f"Pillow+RAQM+verified coverage ({used})", used


def chromium_status():
    """(ok, msg) via screenshot.py --check (venv/system discovery)."""
    try:
        r = subprocess.run([sys.executable, str(HERE / "screenshot.py"), "--check"],
                           capture_output=True, text=True, timeout=60)
    except Exception as e:
        return False, f"screenshot check failed ({e})"
    lines = (r.stdout + r.stderr).strip().splitlines()
    return r.returncode == 0, lines[0] if lines else "no output"


def routes(font=None):
    """{route: (ok, msg, extra)} + auto choice."""
    cok, cmsg = chromium_status()
    pok, pmsg, pfont = pillow_status(font)
    auto = "chromium" if cok else ("pillow" if pok else None)
    return {"chromium": (cok, cmsg, None), "pillow": (pok, pmsg, pfont)}, auto


def check(font=None, route="auto"):
    r, auto = routes(font)
    for name in ("chromium", "pillow"):
        ok, msg, _ = r[name]
        print(f"{'ok' if ok else 'UNVERIFIED'}: {name} route — {msg}")
    chosen = auto if route == "auto" else (route if r[route][0] else None)
    if chosen:
        print(f"ok: default route = {chosen}")
        return 0
    print("UNVERIFIED: no shaping-safe Arabic route available; "
          "run `python3 tools/screenshot.py --check` for the one-command setup")
    return 2


def html_doc(text, size, font_family=None):
    family = font_family or ('"Noto Sans Arabic","Noto Naskh Arabic",'
                             '"Geeza Pro","IBM Plex Sans Arabic",sans-serif')
    return ("<!doctype html><html lang=\"ar\" dir=\"rtl\"><head>"
            "<meta charset=\"utf-8\"><style>"
            "body{margin:0;background:#fff;color:#111;display:flex;"
            "align-items:center;justify-content:center;min-height:100vh}"
            f"div{{font-family:{family};font-size:{size}px;line-height:1.6;"
            "padding:24px;text-align:center}</style></head>"
            f"<body><div>{html.escape(text)}</div></body></html>")


def render_chromium(text, out, size, font_family=None):
    width = max(360, min(2400, int(len(text) * size * 0.85) + 96))
    height = max(160, int(size * 2.6))
    with tempfile.TemporaryDirectory() as td:
        page = Path(td) / "arabic.html"
        page.write_text(html_doc(text, size, font_family), encoding="utf-8")
        r = subprocess.run([sys.executable, str(HERE / "screenshot.py"),
                            str(page), out, "--width", str(width),
                            "--height", str(height)],
                           capture_output=True, text=True, timeout=120)
    sys.stdout.write(r.stdout); sys.stderr.write(r.stderr)
    if r.returncode == 0:
        print(f"ok: wrote {out} via chromium (host Arabic shaping; "
              "glyph coverage = host font fallback, reviewer still required)")
    return r.returncode


def render_pillow(text, out, size, font):
    from PIL import Image, ImageDraw, ImageFont
    f = ImageFont.truetype(font, size)
    d0 = ImageDraw.Draw(Image.new("RGB", (10, 10)))
    box = d0.textbbox((0, 0), text, font=f, direction="rtl", language="ar")
    w, h = int(box[2] - box[0]) + 40, int(box[3] - box[1]) + 40
    img = Image.new("RGB", (w, h), "white")
    ImageDraw.Draw(img).text((w // 2, h // 2), text, font=f, fill="black",
                             anchor="mm", direction="rtl", language="ar")
    img.save(out)
    print(f"ok: wrote {out} {w}x{h} via pillow+RAQM ({font})")
    return 0


def fixtures():
    cases = []
    doc = html_doc("<سلام> & \"x\"", 64)
    cases.append(("html is lang=ar dir=rtl, text escaped",
                  'lang="ar" dir="rtl"' in doc and "&lt;سلام&gt;" in doc
                  and "<سلام>" not in doc))
    r, auto = routes()
    cases.append(("auto picks an available route or None",
                  auto is None or r[auto][0]))
    cases.append(("check exit matches availability",
                  check() == (0 if auto else 2)))
    ok, msg, _ = pillow_status("/nonexistent/font.ttf")
    cases.append(("pillow with bogus font refuses", not ok))
    if auto:
        with tempfile.TemporaryDirectory() as td:
            out = str(Path(td) / "ar.png")
            rc = main(["سلام بالعالم", "--out", out])
            cases.append(("real render writes PNG",
                          rc == 0 and Path(out).read_bytes()[:4] == b"\x89PNG"))
    ok_all = True
    for name, passed in cases:
        print(f"{'ok  ' if passed else 'FAIL'} {name}"); ok_all = ok_all and passed
    print(f"arabic_render fixtures: {sum(p for _, p in cases)}/{len(cases)} passed")
    return 0 if ok_all else 1


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("text", nargs="?")
    ap.add_argument("--out", default="/tmp/arabic.png")
    ap.add_argument("--font", help="font file (pillow route; implies --route pillow)")
    ap.add_argument("--font-family", help="CSS family for chromium route")
    ap.add_argument("--route", choices=("auto", "chromium", "pillow"), default="auto")
    ap.add_argument("--size", type=int, default=64)
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--fixtures", action="store_true")
    a = ap.parse_args(argv)
    if a.fixtures:
        return fixtures()
    route = "pillow" if (a.font and a.route == "auto") else a.route
    if a.check:
        return check(a.font, route)
    if not a.text:
        ap.error("text required")
    r, auto = routes(a.font)
    chosen = auto if route == "auto" else (route if r[route][0] else None)
    if not chosen:
        check(a.font, route)
        return 2
    if chosen == "chromium":
        return render_chromium(a.text, a.out, a.size, a.font_family)
    return render_pillow(a.text, a.out, a.size, r["pillow"][2])


if __name__ == "__main__":
    sys.exit(main())
