#!/usr/bin/env python3
"""Parametric mark variants + contact sheet + critique checklist.

Grid primitives only (bars, cut letter, monogram, square, ticks,
rails, ring) on a 96-unit grid, code-computed coordinates — no
hand-written paths. Brand-aware: geometry is seeded by --name +
--initials (same brand = same sheet, different brand = different
geometry, not one house mark recoloured), --brief keywords shape
radius/weight/concept cues (soft/sharp, bold/light, growth/
connection/trust/system/cycle), and --accent is the consulted
palette pick — the default is a neutral slate, labelled as such,
never a baked-in house colour. Emits per-variant SVG, an HTML
contact sheet (16/32/64/256px, light+dark, numbered), a PNG sheet
when Pillow is present, and CRITIQUE.md. A 32px sheet is required
before presenting mark options (svg-icon-logo skill): variants
that only read at 256px are technical failures, not options.

Usage: mark_sheet.py --name Brand --initials B --out DIR
       [--accent #0B5C46] [--ink #1A1D21] [--brief "soft, growth"]
       [--no-png] | --fixtures
--letter is a legacy alias for --initials; initials default to the
first letters of the --name words (max 3). Selection rule: sheet
is numbered, user picks; critique flags are facts beside the
options, recommendation labelled only."""
import argparse, hashlib, html, math, re, sys
from pathlib import Path
from xml.etree import ElementTree

GRID = 96
# 5x7 bitmap letterforms (parametric monogram/cut-letter; own grid)
FONT = {
 "A": "01110 10001 10001 11111 10001 10001 10001",
 "B": "11110 10001 10001 11110 10001 10001 11110",
 "C": "01110 10001 10000 10000 10000 10001 01110",
 "D": "11100 10010 10001 10001 10001 10010 11100",
 "E": "11111 10000 10000 11110 10000 10000 11111",
 "F": "11111 10000 10000 11110 10000 10000 10000",
 "G": "01110 10001 10000 10111 10001 10001 01111",
 "H": "10001 10001 10001 11111 10001 10001 10001",
 "I": "01110 00100 00100 00100 00100 00100 01110",
 "J": "00111 00010 00010 00010 00010 10010 01100",
 "K": "10001 10010 10100 11000 10100 10010 10001",
 "L": "10000 10000 10000 10000 10000 10000 11111",
 "M": "10001 11011 10101 10101 10001 10001 10001",
 "N": "10001 11001 10101 10011 10001 10001 10001",
 "O": "01110 10001 10001 10001 10001 10001 01110",
 "P": "11110 10001 10001 11110 10000 10000 10000",
 "Q": "01110 10001 10001 10001 10101 10010 01101",
 "R": "11110 10001 10001 11110 10100 10010 10001",
 "S": "01111 10000 10000 01110 00001 00001 11110",
 "T": "11111 00100 00100 00100 00100 00100 00100",
 "U": "10001 10001 10001 10001 10001 10001 01110",
 "V": "10001 10001 10001 10001 10001 01010 00100",
 "W": "10001 10001 10001 10101 10101 11011 10001",
 "X": "10001 01010 00100 00100 00100 01010 10001",
 "Y": "10001 01010 00100 00100 00100 00100 00100",
 "Z": "11111 00001 00010 00100 01000 10000 11111",
 "0": "01110 10001 10011 10101 11001 10001 01110",
 "1": "00100 01100 00100 00100 00100 00100 01110",
 "2": "01110 10001 00001 00010 00100 01000 11111",
 "3": "11110 00001 00001 01110 00001 00001 11110",
 "4": "00010 00110 01010 10010 11111 00010 00010",
 "5": "11111 10000 11110 00001 00001 10001 01110",
 "6": "00110 01000 10000 11110 10001 10001 01110",
 "7": "11111 00001 00010 00100 01000 01000 01000",
 "8": "01110 10001 10001 01110 10001 10001 01110",
 "9": "01110 10001 10001 01111 00001 00010 01100",
}


def letter_cells(letter, x, y, cell, fill, gap=0):
    rows = FONT.get(letter.upper(), FONT["A"]).split()
    shapes = []
    for r, row in enumerate(rows):
        for c, bit in enumerate(row):
            if bit == "1":
                shapes.append(("rect", x + c * cell, y + r * cell,
                               cell - gap, cell - gap, 0, fill))
    return shapes


NEUTRAL_INK = "#1A1D21"
NEUTRAL_ACCENT = "#5B6470"  # neutral slate; real accent = consulted pick


def _seeded(name, initials, salt, options):
    """Deterministic pick from brand identity (sha256, stable across
    runs/versions): same brand -> same sheet, different brand ->
    different geometry, so recipes are not one house mark recoloured."""
    digest = hashlib.sha256(
        f"{name.strip().lower()}|{initials.upper()}|{salt}".encode()
    ).digest()
    return options[int.from_bytes(digest[:4], "big") % len(options)]


def _brief_traits(brief):
    """(radius, weight, cues) from brief keywords; defaults neutral."""
    text = (brief or "").lower()
    if any(w in text for w in ("soft", "round", "friendly", "organic",
                               "warm", "playful")):
        radius = "round"
    elif any(w in text for w in ("sharp", "angular", "technical",
                                 "precise", "engineered", "brutal")):
        radius = "sharp"
    else:
        radius = "medium"
    if any(w in text for w in ("bold", "heavy", "strong", "loud")):
        weight = "bold"
    elif any(w in text for w in ("light", "minimal", "fine", "quiet",
                                 "delicate")):
        weight = "light"
    else:
        weight = "medium"
    cue_words = {
        "growth": ("growth", "grow", "rise", "rising", "upward", "scale"),
        "connection": ("connect", "link", "network", "join", "bridge"),
        "trust": ("trust", "verify", "check", "safe", "secure", "proof"),
        "system": ("system", "grid", "segment", "module", "stack",
                   "platform"),
        "cycle": ("cycle", "loop", "orbit", "round", "circle", "return"),
    }
    cues = [cue for cue, words in cue_words.items()
            if any(w in text for w in words)]
    return radius, weight, cues


def _initials_cells(initials, fill, gap=0):
    """1-3 initials centred on the 96 grid, sized to fit."""
    text = (initials or "A").upper()[:3]
    cell = {1: 8, 2: 6, 3: 4}[len(text)]
    gap_px = 6 if len(text) == 2 else 4 if len(text) == 3 else 0
    total_w = len(text) * 5 * cell + (len(text) - 1) * gap_px
    x = (GRID - total_w) / 2
    y = (GRID - 7 * cell) / 2
    shapes = []
    for i, ch in enumerate(text):
        shapes += letter_cells(ch, x + i * (5 * cell + gap_px), y,
                               cell, fill, gap=gap)
    return shapes


def variants(initials, ink, accent, name="Brand", brief=""):
    """[(name, concept, [shapes])] — shape tuples:
    rect(x,y,w,h,r,fill) circle(cx,cy,r,fill) ring(cx,cy,r,w,stroke)
    poly(points,fill) line(points,w,stroke). Coordinates on 96 grid.
    Geometry is seeded by brand name+initials and shaped by brief
    traits (radius/weight/cues); accent is the caller's consulted
    colour, never a baked-in house colour."""
    ini = (initials or "A").upper()[:3]
    radius_kind, weight, cues = _brief_traits(brief)
    r_plate = {"round": 24, "medium": 14, "sharp": 2}[radius_kind]
    r_bar = {"round": 8, "medium": 4, "sharp": 0}[radius_kind]
    bar_w = {"bold": 20, "medium": 16, "light": 12}[weight]
    stroke = {"bold": 16, "medium": 13, "light": 10}[weight]
    cue = lambda c: f" (brief cue: {c})" if c in cues else ""

    # bars: seeded heights (rising overall) + seeded accent position
    base = _seeded(name, ini, "bars", [(34, 50, 68), (28, 48, 72),
                                       (40, 54, 66), (30, 44, 70)])
    accent_bar = _seeded(name, ini, "bars-accent", [0, 1, 2])
    gap = (72 - 3 * bar_w) // 2
    bars = [("rect", 12 + i * (bar_w + gap), 84 - base[i], bar_w,
             base[i], r_bar, accent if i == accent_bar else ink)
            for i in range(3)]
    # stacked: seeded widths + accent row
    widths = _seeded(name, ini, "stacked",
                     [(68, 48, 60), (56, 68, 44), (64, 40, 68),
                      (48, 64, 56)])
    accent_row = _seeded(name, ini, "stacked-accent", [0, 1, 2])
    row_h = {"bold": 19, "medium": 16, "light": 13}[weight]
    y0 = (GRID - (3 * row_h + 20)) // 2
    stacked = [("rect", 14, y0 + i * (row_h + 10), widths[i], row_h,
                r_bar, accent if i == accent_row else ink)
               for i in range(3)]
    # square-grid: seeded absent + accent cells (2x2)
    cells = [(14, 14), (52, 14), (14, 52), (52, 52)]
    absent = _seeded(name, ini, "grid-absent", [0, 1, 2, 3])
    accent_cell = _seeded(name, ini, "grid-accent",
                          [i for i in range(4) if i != absent])
    squares = [("rect", x, y, 30, 30, r_bar,
                accent if i == accent_cell else ink)
               for i, (x, y) in enumerate(cells) if i != absent]
    # ticks: seeded tick depth/echo
    tick_y = _seeded(name, ini, "tick", [18, 24, 30])
    echo = _seeded(name, ini, "tick-echo", [0, 1])
    ticks = [("line", [(14, 54), (38, 78), (82, tick_y)],
              stroke, ink)]
    if echo:
        ticks.append(("line", [(14, 80), (26, 88), (44, 68)],
                      max(7, stroke - 5), accent))
    else:
        ticks.append(("circle", 80, 76, 9, accent))
    # rails: seeded post positions + accent post
    post_a = _seeded(name, ini, "rail-a", [20, 26, 32])
    post_b = _seeded(name, ini, "rail-b", [56, 62, 68])
    accent_post = _seeded(name, ini, "rail-accent", [0, 1])
    rail_h = {"bold": 15, "medium": 12, "light": 10}[weight]
    rails = [("rect", 12, 22, 72, rail_h, r_bar, ink),
             ("rect", 12, 62, 72, rail_h, r_bar, ink),
             ("rect", post_a, 22, rail_h, 52, r_bar,
              accent if accent_post == 0 else ink),
             ("rect", post_b, 22, rail_h, 52, r_bar,
              accent if accent_post == 1 else ink)]
    # ring-dot: seeded dot angle around the ring
    angle = _seeded(name, ini, "ring-dot",
                    [0, 45, 90, 135, 180, 225, 270, 315])
    rad = math.radians(angle - 90)
    dot = (round(48 + 34 * math.cos(rad)), round(48 + 34 * math.sin(rad)))
    dot_r = {"bold": 12, "medium": 10, "light": 8}[weight]
    mono_dot = _seeded(name, ini, "mono-dot",
                       [(80, 80), (80, 16), (16, 80)])
    return [
        ("bars-ascending",
         f"three {name} segment bars rising, accent bar "
         f"{accent_bar + 1}{cue('growth')}", bars),
        ("bars-stacked",
         f"stacked segments, accent row {accent_row + 1}"
         f"{cue('system')}", stacked),
        ("cut-letter",
         f"{radius_kind} plate, {ini} knocked out",
         [("rect", 10, 10, 76, 76, r_plate, ink)]
         + _initials_cells(ini, "#FFFFFF")),
        ("monogram",
         f"{ini} bitmap monogram + accent dot",
         _initials_cells(ini, ink, gap=1)
         + [("circle", mono_dot[0], mono_dot[1], 8, accent)]),
        ("square-grid",
         f"2x2 squares, one accent, one absent{cue('system')}", squares),
        ("ticks",
         f"bold tick, accent echo{cue('trust')}", ticks),
        ("rails",
         f"two rails joined by posts{cue('connection')}", rails),
        ("ring-dot",
         f"ring with accent dot at {angle} degrees{cue('cycle')}",
         [("ring", 44, 48, 30, stroke, ink),
          ("circle", dot[0], dot[1], dot_r, accent)]),
    ]

def min_feature(shapes):
    """Smallest shape dimension in grid units (legibility proxy)."""
    vals = []
    for s in shapes:
        if s[0] == "rect": vals.append(min(s[3], s[4]))
        elif s[0] == "circle": vals.append(s[3] * 2)
        elif s[0] == "ring": vals.append(s[4])
        elif s[0] == "line": vals.append(s[2])
    return min(vals) if vals else 0


def svg(shapes, size=None, bg=None):
    wh = f' width="{size}" height="{size}"' if size else ""
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {GRID} {GRID}"{wh}>']
    if bg:
        out.append(f'<rect width="{GRID}" height="{GRID}" fill="{bg}"/>')
    for s in shapes:
        if s[0] == "rect":
            _, x, y, w, h, r, fill = s
            out.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{fill}"/>')
        elif s[0] == "circle":
            _, cx, cy, r, fill = s
            out.append(f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="{fill}"/>')
        elif s[0] == "ring":
            _, cx, cy, r, w, stroke = s
            out.append(f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" '
                       f'stroke="{stroke}" stroke-width="{w}"/>')
        elif s[0] == "poly":
            pts = " ".join(f"{x},{y}" for x, y in s[1])
            out.append(f'<polygon points="{pts}" fill="{s[2]}"/>')
        elif s[0] == "line":
            pts = " ".join(f"{x},{y}" for x, y in s[1])
            out.append(f'<polyline points="{pts}" fill="none" stroke="{s[3]}" '
                       f'stroke-width="{s[2]}" stroke-linecap="round" '
                       'stroke-linejoin="round"/>')
    out.append("</svg>")
    return "\n".join(out)


CRITIQUE = [
    "16px: silhouette reads as one idea (not mush)?",
    "32px: legible without the name beside it? (required sheet size)",
    "Mono: works in one colour (accent removed)?",
    "Family: plate/padding/weight matches sibling marks?",
    "Grid: primitives only, one stroke/weight system, no path soup?",
    "Shelf: distinct beside competitors at the same size?",
    "Licence: own geometry, no traced/copied library mark?",
    "Treatment: bare glyph judged before frame/ring/plate (user pick)?",
]


def critique_md(name, initials, vs, brief="", accent=NEUTRAL_ACCENT,
                accent_defaulted=False):
    lines = [f"# Mark critique — {name} ({initials})", "",
             f"Accent: {accent}"
             + (" (neutral default — pass --accent from the consulted "
                "palette pick before presenting as brand options)"
                if accent_defaulted else " (caller-supplied)"),
             f"Brief: {brief or '[none given — neutral traits]'}", "",
             "Record pass/fail per variant beside the numbered sheet. "
             "Kill only technical failures; taste = labelled "
             "recommendation, user picks (selection rule).", ""]
    for i, (vname, concept, shapes) in enumerate(vs, 1):
        mf = min_feature(shapes)
        at32 = mf * 32 / GRID
        flag = "TECHNICAL FAIL candidate: min feature <1px at 32px" \
            if at32 < 1 else "min feature ok at 32px"
        lines += [f"## {i}. {vname} — {concept}",
                  f"Shapes: {len(shapes)} · min feature {mf} grid units "
                  f"= {at32:.1f}px at 32px ({flag})"]
        lines += [f"- [ ] {c}" for c in CRITIQUE] + [""]
    return "\n".join(lines)


def sheet_html(name, initials, vs, ink=NEUTRAL_INK, brief="",
               accent=NEUTRAL_ACCENT, accent_defaulted=False):
    rows = []
    for i, (vname, concept, shapes) in enumerate(vs, 1):
        cells = "".join(
            f'<td class="light">{svg(shapes, s)}<div>{s}px</div></td>'
            for s in (16, 32, 64, 256))
        dark = [tuple("#FFFFFF" if c == ink else
                      "#111418" if c == "#FFFFFF" else c for c in s)
                for s in shapes]
        cells += (f'<td class="dark">{svg(dark, 64, bg="#111418")}'
                  "<div>64px dark</div></td>")
        rows.append(f"<tr><th>{i}. {html.escape(vname)}<br>"
                    f"<small>{html.escape(concept)}</small></th>{cells}</tr>")
    checks = "".join(f"<li>{html.escape(c)}</li>" for c in CRITIQUE)
    accent_note = (f"Accent {html.escape(accent)}"
                   + (" — neutral default, pass --accent from the "
                      "consulted palette pick." if accent_defaulted
                      else " — caller-supplied."))
    brief_note = (f" Brief: {html.escape(brief)}" if brief else "")
    return ("<!doctype html><html><head><meta charset=\"utf-8\">"
            f"<title>Mark sheet — {html.escape(name)}</title><style>"
            "body{font-family:sans-serif;margin:24px}table{border-collapse:collapse}"
            "td,th{border:1px solid #ccc;padding:10px;vertical-align:middle;text-align:center}"
            "th{text-align:left}.dark{background:#111418;color:#eee}"
            "td div{font-size:11px;color:#666}.dark div{color:#aaa}</style></head><body>"
            f"<h1>Mark options — {html.escape(name)} "
            f"({html.escape(initials)})</h1>"
            "<p>Numbered options, user picks by number. 32px column is "
            "the legibility gate. Recommendation, if any, is labelled "
            f"separately — never pre-committed. {accent_note}"
            f"{brief_note}</p>"
            f"<table>{''.join(rows)}</table>"
            f"<h2>Critique checklist (per variant, record in CRITIQUE.md)</h2>"
            f"<ul>{checks}</ul></body></html>")


def _hex_rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def draw_png(vs, out, ink=NEUTRAL_INK):
    """PNG contact sheet via Pillow (same shapes as SVG)."""
    from PIL import Image, ImageDraw
    sizes = (16, 32, 64, 256)
    pad, label_h = 16, 22
    col_x, x = [], pad
    for s in sizes:
        col_x.append(x); x += s + pad
    dark_x = x; width = dark_x + 64 + pad
    row_h = 256 + label_h + pad
    img = Image.new("RGB", (width, row_h * len(vs) + pad), "white")
    d = ImageDraw.Draw(img)
    for i, (vname, concept, shapes) in enumerate(vs):
        y0 = pad + i * row_h
        d.text((pad, y0), f"{i + 1}. {vname} - {concept}", fill="black")
        for s, cx in zip(sizes, col_x):
            _draw_shapes(d, shapes, cx, y0 + label_h, s)
            d.text((cx, y0 + label_h + s + 2), f"{s}px", fill="#666666")
        d.rectangle([dark_x, y0 + label_h, dark_x + 64, y0 + label_h + 64],
                    fill="#111418")
        dark = [tuple("#FFFFFF" if c == ink else
                      "#111418" if c == "#FFFFFF" else c for c in s)
                for s in shapes]
        _draw_shapes(d, dark, dark_x, y0 + label_h, 64)
        d.text((dark_x, y0 + label_h + 66), "64 dark", fill="#666666")
    img.save(out)
    return out


def _draw_shapes(d, shapes, ox, oy, size):
    k = size / GRID
    for s in shapes:
        if s[0] == "rect":
            _, x, y, w, h, r, fill = s
            box = [ox + x * k, oy + y * k, ox + (x + w) * k, oy + (y + h) * k]
            rad = min(r * k, w * k / 2 - 1.5, h * k / 2 - 1.5)
            if r and size >= 32 and rad > 0:
                d.rounded_rectangle(box, radius=rad, fill=fill)
            else:
                d.rectangle(box, fill=fill)
        elif s[0] == "circle":
            _, cx, cy, r, fill = s
            d.ellipse([ox + (cx - r) * k, oy + (cy - r) * k,
                       ox + (cx + r) * k, oy + (cy + r) * k], fill=fill)
        elif s[0] == "ring":
            _, cx, cy, r, w, stroke = s
            d.ellipse([ox + (cx - r) * k, oy + (cy - r) * k,
                       ox + (cx + r) * k, oy + (cy + r) * k],
                      outline=stroke, width=max(1, round(w * k)))
        elif s[0] == "poly":
            d.polygon([(ox + x * k, oy + y * k) for x, y in s[1]], fill=s[2])
        elif s[0] == "line":
            d.line([(ox + x * k, oy + y * k) for x, y in s[1]],
                   fill=s[3], width=max(1, round(s[2] * k)), joint="curve")


def generate(name, initials, ink, accent, outdir, png=True, brief="",
             accent_defaulted=False):
    vs = variants(initials, ink, accent, name=name, brief=brief)
    out = Path(outdir); out.mkdir(parents=True, exist_ok=True)
    for i, (vname, concept, shapes) in enumerate(vs, 1):
        (out / f"mark-{i}-{vname}.svg").write_text(svg(shapes) + "\n")
    (out / "mark-sheet.html").write_text(
        sheet_html(name, initials, vs, ink, brief, accent,
                   accent_defaulted))
    (out / "CRITIQUE.md").write_text(
        critique_md(name, initials, vs, brief, accent,
                    accent_defaulted))
    made = [f"{len(vs)} SVG variants", "mark-sheet.html (16/32/64/256, light+dark)",
            "CRITIQUE.md"]
    if png:
        try:
            draw_png(vs, out / "mark-sheet.png", ink=ink)
            made.append("mark-sheet.png")
        except ImportError:
            made.append("PNG skipped (Pillow absent) — HTML sheet is the proof")
    print(f"wrote {out}: " + ", ".join(made))
    print(f"brand {name!r} initials {initials} accent {accent}"
          + (" (neutral default — pass --accent from the consulted "
             "palette pick)" if accent_defaulted else "")
          + (f" brief {brief!r}" if brief else ""))
    print("present the 32px sheet numbered; user picks (selection rule)")
    return 0


def _derive_initials(name, given):
    if given:
        ini = re.sub(r"[^A-Za-z0-9]", "", given).upper()
        if not 1 <= len(ini) <= 3:
            raise ValueError("--initials wants 1-3 letters/digits")
        return ini
    words = re.findall(r"[A-Za-z0-9]+", name or "")
    if not words:
        raise ValueError("--name wants at least one letter/digit word")
    return "".join(w[0] for w in words[:3]).upper()


def fixtures():
    import tempfile
    cases = []
    vs = variants("S", NEUTRAL_INK, NEUTRAL_ACCENT, name="Fixture")
    cases.append(("8 parametric variants", len(vs) == 8))
    cases.append(("all SVG well-formed XML",
                  all(ElementTree.fromstring(svg(s)) is not None
                      for _, _, s in vs)))
    cases.append(("letter bitmap cells for S",
                  len(letter_cells("S", 0, 0, 8, "#000")) > 10))
    cases.append(("min feature >=1px at 32px for every variant",
                  all(min_feature(s) * 32 / GRID >= 1
                      for _, _, s in vs)))
    # Brand-awareness: no baked-in house accent, seeded geometry.
    flat = [svg(s) for _, _, s in vs]
    cases.append(("neutral default accent, no house colour",
                  NEUTRAL_ACCENT in "".join(flat)
                  and "#DD503F" not in "".join(flat)))
    other = variants("S", NEUTRAL_INK, NEUTRAL_ACCENT, name="Other Brand")
    cases.append(("different brand name -> different geometry",
                  [s for _, _, s in vs] != [s for _, _, s in other]))
    cases.append(("same brand -> deterministic sheet",
                  variants("S", NEUTRAL_INK, NEUTRAL_ACCENT,
                           name="Fixture") == vs))
    accented = variants("NL", NEUTRAL_INK, "#0B5C46",
                        name="North Loop", brief="soft growth, trust")
    cases.append(("--accent honoured in geometry",
                  "#0B5C46" in "".join(svg(s) for _, _, s in accented)))
    cases.append(("two initials in cut-letter/monogram concepts",
                  any("NL" in c for _, c, _ in accented)
                  and len(accented[3][2]) > len(vs[3][2])))
    soft = variants("NL", NEUTRAL_INK, NEUTRAL_ACCENT,
                    name="North Loop", brief="soft friendly")
    sharp = variants("NL", NEUTRAL_INK, NEUTRAL_ACCENT,
                     name="North Loop", brief="sharp technical")
    plate_r = lambda v: v[2][2][0][5]
    cases.append(("brief radius trait: soft plate rounder than sharp",
                  plate_r(soft) > plate_r(sharp)))
    bold = variants("NL", NEUTRAL_INK, NEUTRAL_ACCENT,
                    name="North Loop", brief="bold strong")
    light = variants("NL", NEUTRAL_INK, NEUTRAL_ACCENT,
                     name="North Loop", brief="light minimal")
    cases.append(("brief weight trait: bold bars wider than light",
                  bold[0][2][0][3] > light[0][2][0][3]))
    cases.append(("brief cues named in concepts",
                  any("brief cue: growth" in c for _, c, _ in accented)
                  and any("brief cue: trust" in c
                          for _, c, _ in accented)))
    cases.append(("initials derived from name words",
                  _derive_initials("North Loop Studio", None) == "NLS"
                  and _derive_initials("Fixture", None) == "F"
                  and _derive_initials("X", "a.b") == "AB"))
    with tempfile.TemporaryDirectory() as td:
        rc = generate("North Loop", "NL", NEUTRAL_INK, "#0B5C46", td,
                      brief="soft growth")
        files = sorted(p.name for p in Path(td).iterdir())
        cases.append(("generate writes SVGs+html+critique",
                      rc == 0 and len([f for f in files if f.endswith(".svg")]) == 8
                      and "mark-sheet.html" in files and "CRITIQUE.md" in files))
        sheet = (Path(td) / "mark-sheet.html").read_text()
        critique = (Path(td) / "CRITIQUE.md").read_text()
        cases.append(("sheet has 16/32/64/256 + dark + checklist",
                      all(f">{s}px<" in sheet for s in (16, 32, 64, 256))
                      and "64px dark" in sheet and "32px: legible" in sheet))
        cases.append(("sheet/critique carry name+initials+accent+brief",
                      "North Loop" in sheet and "(NL)" in sheet
                      and "#0B5C46" in sheet and "soft growth" in critique
                      and "#DD503F" not in sheet + critique))
        try:
            import PIL  # noqa
            png = Path(td) / "mark-sheet.png"
            cases.append(("PNG sheet written (Pillow present)",
                          png.exists() and png.read_bytes()[:4] == b"\x89PNG"))
        except ImportError:
            cases.append(("PNG absence labelled, HTML still proof", True))
    ok = True
    for name, passed in cases:
        print(f"{'ok  ' if passed else 'FAIL'} {name}")
        ok = ok and passed
    print(f"mark_sheet fixtures: {sum(p for _, p in cases)}/{len(cases)} passed")
    return 0 if ok else 1


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--name", default="Brand",
                    help="brand name (seeds geometry, shown on sheet)")
    ap.add_argument("--initials",
                    help="1-3 initials for cut-letter/monogram "
                         "(default: first letters of --name words)")
    ap.add_argument("--letter",
                    help="legacy alias for --initials")
    ap.add_argument("--ink", default=NEUTRAL_INK)
    ap.add_argument("--accent", default=None,
                    help="consulted palette accent hex "
                         f"(default neutral {NEUTRAL_ACCENT}, labelled)")
    ap.add_argument("--brief", default="",
                    help="brief keywords shaping radius/weight/cues, "
                         "e.g. 'soft, growth, trust'")
    ap.add_argument("--out", default="mark-sheet")
    ap.add_argument("--no-png", action="store_true")
    ap.add_argument("--fixtures", action="store_true")
    a = ap.parse_args(argv)
    if a.fixtures:
        return fixtures()
    for flag, value in (("--ink", a.ink), ("--accent", a.accent)):
        if value is not None and not re.fullmatch(
                r"#[0-9A-Fa-f]{6}", value):
            ap.error(f"{flag} wants #RRGGBB, got {value!r}")
    try:
        initials = _derive_initials(a.name, a.initials or a.letter)
    except ValueError as e:
        ap.error(str(e))
    return generate(a.name, initials, a.ink,
                    a.accent or NEUTRAL_ACCENT, a.out,
                    png=not a.no_png, brief=a.brief,
                    accent_defaulted=a.accent is None)


if __name__ == "__main__":
    sys.exit(main())
