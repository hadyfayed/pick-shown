#!/usr/bin/env python3
"""Labelled contact sheet for the taste benchmark.

The old sheet spliced the three routes with no labels at all: a
reader could not tell X from Y from Z, which breaks the kit's own
proof rule (numbered/labelled sheet, same box per option —
references/proof-presentation.md). This composes desktop + mobile
shots into one sheet with a burned-in label bar per cell and a
method/limits footer, so the image still reads when it is copied
into a README or a chat without its caption.

Usage:
  contact_sheet.py --shots DIR --out contact-sheet.png
  contact_sheet.py --fixtures
Shots are X|Y|Z-desktop.png and X|Y|Z-mobile.png in DIR
(benchmarks/taste/run.mjs writes them to shots/).
Exit 0 ok, 1 fixture failure, 2 usage/missing input.
"""
import argparse
import sys
import tempfile
from pathlib import Path

LABELS = ["X", "Y", "Z"]
INK, PAPER, MUTE, LINE, ACCENT = "#111418", "#f2f3f1", "#4c5751", "#c5ccc6", "#0a5842"
FONT_CANDIDATES = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    "/System/Library/Fonts/Helvetica.ttc",
]


def _font(size, bold=True):
    from PIL import ImageFont

    for cand in FONT_CANDIDATES:
        if bold and "Bold" not in cand and "Helvetica" not in cand:
            continue
        if Path(cand).exists():
            return ImageFont.truetype(cand, size)
    return ImageFont.load_default()


def compose(shots: Path, out: Path) -> Path:
    from PIL import Image, ImageDraw

    missing = [f"{v}-{k}.png" for v in LABELS for k in ("desktop", "mobile")
               if not (shots / f"{v}-{k}.png").exists()]
    if missing:
        raise FileNotFoundError(f"missing shots in {shots}: {', '.join(missing)}")

    col_w, gap, pad = 800, 24, 40
    desk_h = round(col_w * 900 / 1280)          # shots are 1280x900
    mob_w = 300
    mob_h = round(mob_w * 844 / 390)            # shots are 390x844
    header_h, label_h, footer_h = 168, 52, 120
    width = pad * 2 + col_w * 3 + gap * 2
    height = header_h + label_h + desk_h + gap + label_h + mob_h + footer_h + pad
    sheet = Image.new("RGB", (width, height), PAPER)
    d = ImageDraw.Draw(sheet)

    d.text((pad, 36), "Taste benchmark — same brief, three anonymised routes",
           font=_font(44), fill=INK)
    d.text((pad, 98), "Desktop (1280px) above, mobile (390px) below. Labels X/Y/Z only; "
                      "the key stays sealed in KEY.md.",
           font=_font(27, bold=False), fill=MUTE)

    def cell(x, y, label, img_path, w, h):
        d.rectangle([x, y, x + w, y + label_h], fill=INK)
        d.text((x + 18, y + 10), label, font=_font(30), fill="#ffffff")
        img = Image.open(img_path).convert("RGB").resize((w, h), Image.LANCZOS)
        sheet.paste(img, (x, y + label_h))
        d.rectangle([x, y + label_h, x + w - 1, y + label_h + h - 1], outline=LINE, width=2)

    y = header_h
    for i, v in enumerate(LABELS):
        cell(pad + i * (col_w + gap), y, f"{v} — desktop",
             shots / f"{v}-desktop.png", col_w, desk_h)
    y += label_h + desk_h + gap
    for i, v in enumerate(LABELS):
        x = pad + i * (col_w + gap) + (col_w - mob_w) // 2
        cell(x, y, f"{v} — mobile", shots / f"{v}-mobile.png", mob_w, mob_h)

    fy = height - footer_h - pad + 24
    d.line([pad, fy - 18, width - pad, fy - 18], fill=LINE, width=2)
    d.text((pad, fy), "Method: one brief (BRIEF.md), three routes, structured self-judge "
                      "labelled as such; axe/targets machine-measured.",
           font=_font(26, bold=False), fill=MUTE)
    d.text((pad, fy + 40), "Limits: one author judged all three — a regression signal, "
                           "not proof over a real rival. Scores: RESULTS.md.",
           font=_font(26, bold=False), fill=MUTE)
    out.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out, optimize=True)
    return out


def fixtures() -> int:
    from PIL import Image

    with tempfile.TemporaryDirectory() as td:
        shots = Path(td) / "shots"
        shots.mkdir()
        for v in LABELS:
            Image.new("RGB", (1280, 900), "#ffffff").save(shots / f"{v}-desktop.png")
            Image.new("RGB", (390, 844), "#eeeeee").save(shots / f"{v}-mobile.png")
        out = compose(shots, Path(td) / "sheet.png")
        with Image.open(out) as img:
            ok = img.width > 2400 and img.height > 1600
        try:
            compose(Path(td) / "nope", Path(td) / "x.png")
            ok = False
        except FileNotFoundError:
            pass
    print(f"contact_sheet fixtures: labelled sheet + missing-shot refusal -> "
          f"{'PASS' if ok else 'FAIL'}")
    return 0 if ok else 1


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--shots", help="directory with X|Y|Z-desktop/mobile.png")
    ap.add_argument("--out", help="output PNG path")
    ap.add_argument("--fixtures", action="store_true")
    a = ap.parse_args(argv)
    if a.fixtures:
        return fixtures()
    if not a.shots or not a.out:
        ap.print_help()
        return 2
    try:
        out = compose(Path(a.shots), Path(a.out))
    except (FileNotFoundError, ImportError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    print(f"wrote {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
