#!/usr/bin/env python3
"""Site option frames: DESIGN.md + COPY.md -> one FigCraft command script.

  site_frames.py --design DESIGN.md --copy COPY.md --options D1,D2,D3 \
      --out script.json --schema split [--imagery diagram-label]
      [--write-contrast]
  site_frames.py ... --options-file OPTIONS.md   (reads schemas-pick)
  site_frames.py ... --directions                (explicit cycle)

Per option: EN + AR x web1440 + mobile390 (4 frames). The skeleton
(split / stacked / single) is a consulted decision, not a generator
default: --schema or the OPTIONS.md schemas-pick/schema-locked pick
applies that ONE skeleton to every option; skeletons cycle only on
an explicit --directions request (Round A directions). No schema
and no --directions = refusal with the fix, never a silent cycle. AR frames are built after
fcbuild.configure(design, direction="rtl"): logical start/end alignment
resolves mirrored and column order flips. Every frame carries a labelled
diagram placeholder block for the picked imagery (never generated text/
imagery pretending to be final). Contrast ratios for the token pairs the
frames actually use are computed (WCAG) and printed; --write-contrast
also writes them as a table into DESIGN.md (generated block, replaced on
re-run). The script JSON is written to --out and never printed.
Arabic copy is taken from Arabic-script lines / AR sections in COPY.md;
absent that, a labelled placeholder is used (authored Arabic, never
invented). Stdlib only. --fixtures runs self-tests on temp DESIGN/COPY.
"""
import argparse, contextlib, io, json, re, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fcbuild as fc

SKELETONS = ("split", "stacked", "single")
ARABIC = re.compile(r"[\u0600-\u06FF]")
CONTRAST_MARK = "<!-- site_frames:contrast -->"


# ------------------------------------------------------- schema pick
# The skeleton is a consulted decision (OPTIONS.md schemas-pick),
# not a generator default: one picked schema for every option, or
# an explicit --directions request to cycle skeletons (Round A).
_SCHEMA_PHRASES = {
    "split": ("split", "two column", "two-column", "2 column",
              "2-column", "side by side", "side-by-side", "sidebar",
              "facts rail", "copy+facts", "copy + facts", "rail"),
    "stacked": ("stacked", "centered", "centred", "center column",
                "centre column", "full-width band", "full width band",
                "banded", "hero-first", "hero first"),
    "single": ("single", "one column", "one-column", "1 column",
               "narrow measure", "editorial column", "reading path"),
}


def map_schema_text(text):
    """Skeleton named by free text (schema option name/rationale or
    --schema value), or None when absent/ambiguous."""
    low = f" {(text or '').strip().lower()} "
    hits = [skel for skel, phrases in _SCHEMA_PHRASES.items()
            if any(re.search(rf"(?<![a-z]){re.escape(p)}(?![a-z])", low)
                   for p in phrases)]
    return hits[0] if len(hits) == 1 else None


def _options_field(text, name):
    m = re.search(rf"^{re.escape(name)}:\s*(.+)$", text, re.I | re.M)
    return m.group(1).strip() if m else None


def _schema_option_rows(text):
    """{number: 'name rationale'} from the ## Schema options table."""
    rows, in_section = {}, False
    for line in text.splitlines():
        if re.match(r"^#{1,3}\s+", line):
            in_section = bool(re.match(
                r"^#{1,3}\s+(schema|layout)[^#]*options?\s*$",
                line.strip(), re.I))
            continue
        if in_section and line.strip().startswith("|"):
            cells = [c.strip().strip("`")
                     for c in line.strip().strip("|").split("|")]
            if len(cells) >= 2 and re.fullmatch(r"[A-Za-z]?\d+",
                                                cells[0]):
                rows[int(re.sub(r"\D", "", cells[0]))] = \
                    " ".join(cells[1:-1] or cells[1:])
    return rows


def resolve_schema(schema=None, options_file=None, directions=False):
    """(skeleton|None, source). None skeleton = directions cycle.
    Raises ValueError with the fix when no consulted schema exists —
    silently cycling/defaulting a skeleton is the failure this
    replaces (schema is a user pick, OPTIONS.md)."""
    if directions and (schema or options_file):
        raise ValueError("--directions (cycle skeletons) contradicts "
                         "--schema/--options-file (one consulted "
                         "skeleton); pass only one")
    if directions:
        return None, "--directions (explicit skeleton cycle, Round A)"
    text = None
    if options_file:
        if not Path(options_file).exists():
            raise ValueError(f"--options-file missing: {options_file}")
        text = Path(options_file).read_text(errors="ignore")
    if schema:
        skel = map_schema_text(schema)
        if skel:
            return skel, f"--schema {schema}"
        if schema.strip().isdigit() and text is not None:
            row = _schema_option_rows(text).get(int(schema))
            skel = map_schema_text(row or "")
            if skel:
                return skel, (f"--schema {schema} via {options_file} "
                              f"schema option {schema}: {row}")
            raise ValueError(
                f"schema option {schema} in {options_file} "
                f"({row!r}) does not name a known skeleton "
                f"({'/'.join(SKELETONS)}); pass --schema <skeleton>")
        raise ValueError(
            f"--schema {schema!r} is not a known skeleton "
            f"({'/'.join(SKELETONS)}; aliases like single-column, "
            "split/rail, stacked/centered work, or a number with "
            "--options-file)")
    if text is not None:
        pick = _options_field(text, "schemas-pick") or \
            _options_field(text, "schema-pick")
        if pick:
            m = re.search(r"\d+", pick)
            num = int(m.group()) if m else None
            row = _schema_option_rows(text).get(num, "") if num else ""
            skel = map_schema_text(row) or map_schema_text(pick)
            if skel:
                return skel, (f"{options_file} schemas-pick: {pick}"
                              + (f" ({row})" if row else ""))
            raise ValueError(
                f"{options_file} schemas-pick: {pick!r} (row: "
                f"{row!r}) does not name a known skeleton "
                f"({'/'.join(SKELETONS)}); rename the schema option "
                "or pass --schema <skeleton>")
        locked = _options_field(text, "schema-locked") or ""
        if locked.lower().startswith("yes"):
            skel = map_schema_text(locked)
            if skel:
                return skel, f"{options_file} schema-locked: {locked}"
            raise ValueError(
                f"{options_file} schema-locked: {locked!r} does not "
                f"name a known skeleton ({'/'.join(SKELETONS)}); "
                "pass --schema <skeleton>")
        if _options_field(text, "schemas-recommendation") or \
                _options_field(text, "schema-recommendation"):
            raise ValueError(
                f"{options_file} has only a schemas-recommendation "
                "(recommendation only, not a pick): record the human "
                "schemas-pick, or pass --schema/--directions "
                "explicitly — building on a recommendation silently "
                "pre-commits the user's schema decision")
        raise ValueError(
            f"{options_file} records no schemas-pick/schema-locked: "
            "consult schemas first (OPTIONS.md), or pass "
            "--schema/--directions explicitly")
    raise ValueError(
        "no consulted schema: pass --schema <split|stacked|single>, "
        "--options-file OPTIONS.md (reads schemas-pick/schema-locked), "
        "or --directions to explicitly cycle skeletons for Round A "
        "directions — site_frames no longer cycles by default")

# ---------------------------------------------------------------- copy
def parse_copy(text):
    """{en:{headline,sub,cta,sections:[(title,line)]}, ar:{...}} from COPY.md.

    EN: first Hero/first section line = headline, `Sub:`/`CTA:` lines win,
    remaining `##` sections become cards. AR: sections headed AR/Arabic/
    عربي, else Arabic-script lines in order (headline, sub, cta)."""
    sections, cur = [], None
    for raw in text.splitlines():
        line = raw.strip()
        m = re.match(r"^#{1,3}\s+(.*)$", line)
        if m:
            cur = (m.group(1).strip(), [])
            sections.append(cur)
        elif cur is not None and line and not line.startswith("copy-approved"):
            cur[1].append(line)
    if not sections:  # heading-less copy: treat whole file as one section
        lines = [l.strip() for l in text.splitlines() if l.strip()]
        sections = [("Hero", lines)]

    def pick(secs, lang):
        head = sub = cta = None
        cards = []
        for title, lines in secs:
            body = []
            for l in lines:
                low = l.lower()
                if low.startswith(("sub:", "subtitle:")):
                    sub = sub or l.split(":", 1)[1].strip()
                elif low.startswith(("cta:", "button:")):
                    cta = cta or l.split(":", 1)[1].strip()
                else:
                    body.append(l)
            if head is None and body:
                head = body[0]
                if sub is None and len(body) > 1:
                    sub = body[1]
            elif body:
                cards.append((title, body[0]))
        return {"headline": head, "sub": sub, "cta": cta, "sections": cards[:3]}

    ar_secs = [s for s in sections
               if re.search(r"\b(ar|arabic)\b|عربي", s[0], re.I)]
    en_secs = [s for s in sections if s not in ar_secs]
    en = pick(en_secs or sections, "en")
    if ar_secs:
        ar = pick(ar_secs, "ar")
    else:
        ar_lines = [l.strip() for l in text.splitlines()
                    if ARABIC.search(l) and not l.strip().startswith("#")]
        ar = {"headline": ar_lines[0] if ar_lines else None,
              "sub": ar_lines[1] if len(ar_lines) > 1 else None,
              "cta": ar_lines[2] if len(ar_lines) > 2 else None,
              "sections": []}
    en["headline"] = en["headline"] or "[PLACEHOLDER: headline — from COPY.md]"
    en["sub"] = en["sub"] or "[PLACEHOLDER: subhead — from COPY.md]"
    en["cta"] = en["cta"] or "[PLACEHOLDER: CTA]"
    # Arabic placeholders are Arabic-only (bidi rule, references/arabic.md):
    # [مؤقت: … — بانتظار مراجعة عربية أصيلة], never Latin [PLACEHOLDER: …].
    ar["headline"] = ar["headline"] or "[مؤقت: العنوان الرئيسي — بانتظار مراجعة عربية أصيلة]"
    ar["sub"] = ar["sub"] or "[مؤقت: النص الفرعي — بانتظار مراجعة عربية أصيلة]"
    ar["cta"] = ar["cta"] or "[مؤقت: زر الإجراء — بانتظار مراجعة عربية أصيلة]"
    if not ar["sections"]:
        ar["sections"] = [("[مؤقت: عنوان القسم — بانتظار مراجعة عربية أصيلة]",
                           "[مؤقت: نص القسم — بانتظار مراجعة عربية أصيلة]")
                          for _ in en["sections"]]
    if not en["sections"]:
        en["sections"] = [("[PLACEHOLDER: section]", "[PLACEHOLDER: section copy]")]
        ar["sections"] = ar["sections"] or \
            [("[مؤقت: عنوان القسم — بانتظار مراجعة عربية أصيلة]",
              "[مؤقت: نص القسم — بانتظار مراجعة عربية أصيلة]")]
    return {"en": en, "ar": ar}


# ------------------------------------------------------------ contrast
def _lum(hexcolor):
    h = hexcolor.lstrip("#")
    rgb = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    lin = [c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
           for c in rgb]
    return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]


def contrast_ratio(fg, bg):
    a, b = sorted((_lum(fg), _lum(bg)), reverse=True)
    return (a + 0.05) / (b + 0.05)


def palette(T):
    def pick(*names, default):
        for n in names:
            if isinstance(T.get(n), str) and T[n].startswith("#"):
                return n, T[n]
        return default[0], default[1]
    return {
        "ink": pick("ink", "text", "foreground", default=("ink", fc.INK)),
        "paper": pick("paper", "background", "bg", default=("paper", fc.PAPER)),
        "surface": pick("surface", "card", default=("surface", fc.SURFACE)),
        "muted": pick("muted", "secondary", default=("muted", fc.MUTED)),
        "accent": pick("accent", "primary", "brand", "ink",
                       default=("accent", fc.INK)),
        "line": pick("line", "border", default=("line", fc.LINE)),
    }


def contrast_rows(pal):
    pairs = [("ink", "paper"), ("muted", "paper"), ("ink", "surface"),
             ("muted", "surface"), ("accent", "paper")]
    rows = []
    for fg, bg in pairs:
        r = contrast_ratio(pal[fg][1], pal[bg][1])
        rows.append((f"{pal[fg][0]} {pal[fg][1]}", f"{pal[bg][0]} {pal[bg][1]}",
                     r, "AA" if r >= 4.5 else "AA-large" if r >= 3 else "FAIL"))
    r = contrast_ratio("#FFFFFF", pal["accent"][1])  # button label on accent
    rows.append(("#FFFFFF (button label)",
                 f"{pal['accent'][0]} {pal['accent'][1]}", r,
                 "AA" if r >= 4.5 else "AA-large" if r >= 3 else "FAIL"))
    return rows


def write_contrast(design_path, rows):
    table = [CONTRAST_MARK, "## Contrast (computed by tools/site_frames.py)",
             "", "| Foreground | Background | Ratio | WCAG |",
             "|---|---|---|---|"]
    table += [f"| {fg} | {bg} | {r:.2f}:1 | {grade} |"
              for fg, bg, r, grade in rows]
    block = "\n".join(table) + "\n"
    text = Path(design_path).read_text()
    if CONTRAST_MARK in text:  # replace generated block, don't stack copies
        text = text[:text.index(CONTRAST_MARK)].rstrip() + "\n\n" + block
    else:
        text = text.rstrip() + "\n\n" + block
    Path(design_path).write_text(text)


# -------------------------------------------------------------- frames
def diagram(name, x, y, w, h, label, pal, lang="en"):
    """Labelled placeholder block for the picked imagery/diagram.
    AR frames get the Arabic-only placeholder, never Latin text."""
    text = (f"IMAGERY: {label} [PLACEHOLDER diagram — replace with "
            f"picked imagery]" if lang == "en"
            else "[مؤقت: صورة — بانتظار مراجعة عربية أصيلة]")
    kids = [fc.text("imagery label", 16, 14, w - 32, text,
                    size=13, weight=600,
                    color=pal["muted"][1])]
    # schematic nodes + bars: structure only, no fake content
    for i in range(3):
        cx = 24 + i * (w - 48) / 3
        kids.append(fc.ellipse(f"diagram node {i + 1}", cx, 56, 44, 44,
                               pal["accent"][1] if i == 1 else pal["line"][1]))
        kids.append(fc.rect(f"diagram bar {i + 1}", cx, 116,
                            (w - 48) / 3 - 24, 10, pal["line"][1], radius=5))
    if h > 190:
        kids.append(fc.rect("diagram baseline", 24, h - 36, w - 48, 2,
                            pal["line"][1]))
    return fc.card(name, x, y, w, h, kids, fill=pal["surface"][1],
                   border=pal["line"][1])


def site_frame(opt, skeleton, lang, copy, pal, imagery, x, width):
    """One frame. Caller must fc.configure(direction=...) for lang first;
    logical alignment + mirrored column x come from fc.DIR."""
    rtl = fc.DIR == "rtl"
    web = width >= 1000
    h = 900 if web else 844
    pad = 72 if web else 24
    inner = width - 2 * pad
    ink, muted, accent = pal["ink"][1], pal["muted"][1], pal["accent"][1]
    kids = [fc.text("brand", pad, 28, 240,
                    "[BRAND]" if lang == "en"
                    else "[مؤقت: العلامة — بانتظار مراجعة عربية أصيلة]",
                    size=18, weight=700,
                    color=ink),
            fc.text("nav", width - pad - 320, 32, 320,
                    "Products  Services  Pricing" if lang == "en"
                    else "[مؤقت: التنقل — بانتظار مراجعة عربية أصيلة]",
                    size=14, color=muted, align="end"),
            fc.rect("nav line", pad, 68, inner, 1, pal["line"][1])]
    head_size = 52 if web else 34
    cta_w = 220 if web else inner

    def text_block(bx, by, bw, align="start"):
        return [
            fc.text("headline", bx, by, bw, copy["headline"],
                    size=head_size, weight=700, color=ink, align=align,
                    lh=round(head_size * 1.12)),
            fc.text("subhead", bx, by + (150 if web else 128), bw,
                    copy["sub"], size=18 if web else 16, color=muted,
                    align=align, lh=26),
            fc.button("cta", bx if align == "start" or not web
                      else bx + (bw - cta_w) / 2,
                      by + (232 if web else 208), cta_w, 52, copy["cta"],
                      accent),
        ]

    def cards(cy, cols):
        out, gap = [], 20
        cw = (inner - gap * (cols - 1)) / cols
        for i, (title, line) in enumerate(copy["sections"][:cols if web else 2]):
            cx = pad + i * (cw + gap)
            if rtl:  # first card at inline-start = right in RTL
                cx = width - pad - cw - i * (cw + gap)
            out.append(fc.card(f"section {i + 1}", cx, cy, cw, 132, [
                fc.text("section title", 18, 18, cw - 36, title, size=17,
                        weight=600, color=ink),
                fc.text("section copy", 18, 52, cw - 36, line, size=14,
                        color=muted, lh=20)],
                fill=pal["surface"][1], border=pal["line"][1]))
        return out

    if skeleton == "split":
        if web:
            tw, dw = inner * 0.46, inner * 0.48
            tx = width - pad - tw if rtl else pad
            dx = pad if rtl else width - pad - dw
            kids += text_block(tx, 150, tw)
            kids.append(diagram(f"imagery diagram ({imagery})", dx, 150,
                                dw, 400, imagery, pal, lang))
            kids += cards(620, 3)
        else:
            kids += text_block(pad, 104, inner)
            kids.append(diagram(f"imagery diagram ({imagery})", pad, 404,
                                inner, 220, imagery, pal, lang))
            kids += cards(652, 2)
    elif skeleton == "stacked":
        bw = min(inner, 820) if web else inner
        bx = (width - bw) / 2
        kids += text_block(bx, 120 if web else 104, bw, align="center")
        dy = 440 if web else 404
        kids.append(diagram(f"imagery diagram ({imagery})", pad, dy, inner,
                            240 if web else 220, imagery, pal, lang))
        if web:
            kids += cards(716, 3)
    else:  # single: one narrow measure, diagram inline, list rows
        bw = min(inner, 680) if web else inner
        bx = width - pad - bw if rtl else pad
        kids += text_block(bx, 120 if web else 104, bw)
        dy = 440 if web else 404
        kids.append(diagram(f"imagery diagram ({imagery})", bx, dy, bw,
                            200 if web else 190, imagery, pal, lang))
        ry = dy + (228 if web else 218)
        for i, (title, line) in enumerate(copy["sections"][:2 if web else 1]):
            kids.append(fc.card(f"section row {i + 1}", bx, ry + i * 84, bw, 72, [
                fc.text("section title", 18, 12, bw - 36, title, size=16,
                        weight=600, color=ink),
                fc.text("section copy", 18, 38, bw - 36, line, size=14,
                        color=muted)],
                fill=pal["surface"][1], border=pal["line"][1]))
    name = f"{opt} {skeleton} {lang.upper()} {'web1440' if web else 'mobile390'}"
    return fc.frame(name, x, 0, width, h, fill=pal["paper"][1], children=kids)


def generate(design, copy_path, options, out, imagery="diagram",
             write_contrast_flag=False, schema=None, options_file=None,
             directions=False):
    skeleton, schema_source = resolve_schema(schema, options_file,
                                             directions)
    T = fc.tokens(design)
    pal = palette(T)
    copy = parse_copy(Path(copy_path).read_text())
    pages = []
    skeletons = {}
    for i, opt in enumerate(options):
        skel = SKELETONS[i % len(SKELETONS)] if skeleton is None \
            else skeleton
        skeletons[opt] = skel
        frames, x = [], 0
        for lang, direction in (("en", "ltr"), ("ar", "rtl")):
            fc.configure(design, direction=direction)
            for width in (1440, 390):
                frames.append(site_frame(opt, skel, lang, copy[lang],
                                         pal, imagery, x, width))
                x += width + 80
        pages.append((f"{opt} · {skel}", frames))
    variables = {f"color/{k}": v for k, v in T.items()
                 if not k.startswith("_")}
    script = fc.build(f"Site options {','.join(options)}", pages,
                      variables=variables)
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    with contextlib.redirect_stdout(io.StringIO()):  # write_script prints
        fc.write_script(script, out)
    rows = contrast_rows(pal)
    if write_contrast_flag:
        write_contrast(design, rows)
    return {"options": options, "frames": sum(len(f) for _, f in pages),
            "skeletons": skeletons,
            "schema": skeleton or "directions (cycle)",
            "schema_source": schema_source,
            "contrast": rows, "out": str(out)}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--design")
    ap.add_argument("--copy")
    ap.add_argument("--options", help="comma list, e.g. D1,D2,D3")
    ap.add_argument("--out")
    ap.add_argument("--imagery", default="diagram",
                    help="picked imagery/diagram label for placeholder blocks")
    ap.add_argument("--schema",
                    help="consulted skeleton for ALL options: "
                         "split|stacked|single (aliases ok, or a "
                         "schema option number with --options-file)")
    ap.add_argument("--options-file", "--options-md", dest="options_file",
                    help="OPTIONS.md to read schemas-pick/schema-locked "
                         "from (only that skeleton is built)")
    ap.add_argument("--directions", action="store_true",
                    help="explicit Round A directions: cycle "
                         "split/stacked/single across options")
    ap.add_argument("--write-contrast", action="store_true",
                    help="append/replace computed contrast table in DESIGN.md")
    ap.add_argument("--fixtures", action="store_true")
    a = ap.parse_args(argv)
    if a.fixtures:
        return fixtures()
    missing = [n for n in ("design", "copy", "options", "out")
               if not getattr(a, n)]
    if missing:
        ap.error("required: " + ", ".join("--" + m for m in missing))
    options = [o.strip() for o in a.options.split(",") if o.strip()]
    if not options:
        ap.error("--options is empty")
    for p in (a.design, a.copy):
        if not Path(p).exists():
            print(f"FAIL missing input: {p}", file=sys.stderr)
            return 2
    try:
        s = generate(a.design, a.copy, options, a.out, a.imagery,
                     a.write_contrast, schema=a.schema,
                     options_file=a.options_file,
                     directions=a.directions)
    except ValueError as e:
        print(f"FAIL {e}", file=sys.stderr)
        return 2
    print(f"schema: {s['schema']} (source: {s['schema_source']})")
    print(f"options: {','.join(s['options'])} "
          f"({', '.join(f'{o}={k}' for o, k in s['skeletons'].items())})")
    print(f"frames: {s['frames']} (EN+AR x web1440+mobile390 per option)")
    print(f"imagery: {a.imagery} placeholder block on every frame")
    for fg, bg, r, grade in s["contrast"]:
        print(f"contrast {fg} on {bg}: {r:.2f}:1 {grade}")
    if a.write_contrast:
        print(f"contrast table written to {a.design}")
    print(f"out: {s['out']}")
    return 0


# ------------------------------------------------------------ fixtures
def fixtures():
    import tempfile
    design = """---
name: Fixture
colors:
  ink: "#111418"
  paper: "#FFFFFF"
  muted: "#3D4652"
  surface: "#F4F6F8"
  accent: "#0B5C46"
  line: "#D8DEE4"
typography:
  family: Inter
rounded: { sm: 6, md: 10, lg: 16, pill: 999 }
---
# Fixture
"""
    copy = """# Copy
## Hero
Segments for the work you already ship.
Sub: Six products, one studio.
CTA: Start a project
## Products
Six tools, one roster.
## Services
Design and build, together.
## Pricing
Plain pricing, no surprises.
## AR
قطاعات للعمل الذي تشحنه بالفعل.
Sub: ستة منتجات واستوديو واحد.
CTA: ابدأ مشروعا
"""
    cases = []
    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        (td / "DESIGN.md").write_text(design)
        (td / "COPY.md").write_text(copy)
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc = main(["--design", str(td / "DESIGN.md"), "--copy",
                       str(td / "COPY.md"), "--options", "D1,D2,D3",
                       "--out", str(td / "script.json"),
                       "--imagery", "roster-diagram", "--write-contrast",
                       "--directions"])
        printed = buf.getvalue()
        script = json.loads((td / "script.json").read_text())
        frames = [s["params"] for s in script if s["command"] == "node.create"]
        names = [f["name"] for f in frames]

        def walk(n):
            yield n
            for c in n.get("children") or []:
                yield from walk(c)

        cases.append(("exit 0, script never printed",
                      rc == 0 and '"command"' not in printed
                      and "node.create" not in printed))
        cases.append(("12 frames = 3 options x EN/AR x web/mobile",
                      len(frames) == 12
                      and sum("web1440" in n for n in names) == 6
                      and sum("mobile390" in n for n in names) == 6
                      and sum(" AR " in n for n in names) == 6))
        cases.append(("widths 1440/390",
                      sorted({f["width"] for f in frames}) == [390, 1440]))
        cases.append(("--directions cycles split/stacked/single",
                      any(n.startswith("D1 split") for n in names)
                      and any(n.startswith("D2 stacked") for n in names)
                      and any(n.startswith("D3 single") for n in names)))
        cases.append(("imagery placeholder on every frame",
                      all(any("roster-diagram" in n["name"]
                              for n in walk(f)) for f in frames)))
        def headline(frame):
            return next(n for n in walk(frame) if n["name"] == "headline")
        en = next(f for f in frames if f["name"] == "D1 split EN web1440")
        ar = next(f for f in frames if f["name"] == "D1 split AR web1440")
        cases.append(("RTL mirrored: AR headline align right + column flipped",
                      headline(ar)["props"]["textAlign"] == "right"
                      and headline(en)["props"]["textAlign"] == "left"
                      and headline(ar)["x"] > headline(en)["x"]
                      and bool(ARABIC.search(headline(ar)["text"]))))
        cases.append(("contrast computed + printed (black/white=21)",
                      abs(contrast_ratio("#000000", "#FFFFFF") - 21) < 0.01
                      and "contrast ink #111418 on paper #FFFFFF:" in printed))
        md = (td / "DESIGN.md").read_text()
        cases.append(("--write-contrast appends table once",
                      md.count(CONTRAST_MARK) == 1 and "| Ratio |" in md
                      and ":1 | AA |" in md))
        with contextlib.redirect_stdout(io.StringIO()):
            main(["--design", str(td / "DESIGN.md"), "--copy",
                  str(td / "COPY.md"), "--options", "D1",
                  "--out", str(td / "s2.json"), "--write-contrast",
                  "--schema", "split"])
        cases.append(("re-run replaces contrast block, no stacking",
                      (td / "DESIGN.md").read_text().count(CONTRAST_MARK) == 1))
        def run_frames(extra, out_name):
            err = io.StringIO()
            with contextlib.redirect_stdout(io.StringIO()), \
                    contextlib.redirect_stderr(err):
                rc = main(["--design", str(td / "DESIGN.md"), "--copy",
                           str(td / "COPY.md"), "--options", "D1,D2",
                           "--out", str(td / out_name)] + extra)
            names = []
            if rc == 0:
                script = json.loads((td / out_name).read_text())
                names = [f["params"]["name"] for f in script
                         if f["command"] == "node.create"]
            return rc, names, err.getvalue()
        rc, names, _ = run_frames(["--schema", "stacked"], "s3.json")
        cases.append(("--schema stacked: only that skeleton, all options",
                      rc == 0 and len(names) == 8
                      and all(" stacked " in n for n in names)))
        (td / "OPTIONS.md").write_text(
            "# Options\nstatus: picked\nschemas-pick: 2\n\n"
            "## Schema options\n| # | name | rationale | image |\n"
            "|---|---|---|---|\n"
            "| 1 | Single column | type-led, one reading path | a.png |\n"
            "| 2 | Split copy+facts | facts rail beside copy | b.png |\n")
        rc, names, _ = run_frames(
            ["--options-file", str(td / "OPTIONS.md")], "s4.json")
        cases.append(("OPTIONS.md schemas-pick 2: only split built",
                      rc == 0 and all(" split " in n for n in names)))
        rc, names, _ = run_frames(
            ["--schema", "1", "--options-file", str(td / "OPTIONS.md")],
            "s5.json")
        cases.append(("--schema 1 via OPTIONS.md row: only single",
                      rc == 0 and all(" single " in n for n in names)))
        rc, _, err = run_frames([], "s6.json")
        cases.append(("no schema/directions refuses (no silent cycle)",
                      rc == 2 and "no consulted schema" in err
                      and not (td / "s6.json").exists()))
        (td / "OPTIONS-REC.md").write_text(
            "# Options\nstatus: awaiting-pick\n"
            "schemas-recommendation: Option 1 (recommendation only)\n")
        rc, _, err = run_frames(
            ["--options-file", str(td / "OPTIONS-REC.md")], "s7.json")
        cases.append(("recommendation-only OPTIONS.md refuses",
                      rc == 2 and "recommendation only" in err))
        (td / "OPTIONS-LOCK.md").write_text(
            "# Options\nstatus: picked\nround: B-refinements\n"
            "schema-locked: yes — stacked, 2026-12-20\n")
        rc, names, _ = run_frames(
            ["--options-file", str(td / "OPTIONS-LOCK.md")], "s8.json")
        cases.append(("schema-locked stacked: only stacked built",
                      rc == 0 and all(" stacked " in n for n in names)))
        rc, _, err = run_frames(["--schema", "diagonal"], "s9.json")
        cases.append(("unknown --schema refuses with known list",
                      rc == 2 and "split/stacked/single" in err))
        parsed = parse_copy("# Copy\n## Hero\nHello.\n")
        cases.append(("missing AR copy = Arabic-only [مؤقت:] placeholder, "
                      "not invented, no Latin placeholder",
                      parsed["ar"]["headline"].startswith("[مؤقت:")
                      and "PLACEHOLDER" not in str(parsed["ar"])))
    ok = True
    for name, passed in cases:
        print(f"{'ok  ' if passed else 'FAIL'} {name}")
        ok = ok and passed
    print(f"site_frames fixtures: {sum(p for _, p in cases)}/{len(cases)} passed")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
