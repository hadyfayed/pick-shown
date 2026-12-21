#!/usr/bin/env python3
"""Compact FigCraft builder helpers: a screen in tens of lines of Python instead
of hundreds of lines of raw JSON in agent context. Generates one command script
for a single `figcraft-cli run` call (batching rule #1).

Usage:
    from fcbuild import *
    T = tokens("DESIGN.md")            # {name: hex} + _radii/_typography/
                                       # _fontFamily/_direction/_components
    configure("DESIGN.md")             # sets R, FONT, DIR, TYPE from tokens
    script = build("My App", [
        ("00 · Design System", [design_system_frame(T)]),
        ("01 · Screens", [mobile_frame, web_frame]),
    ], variables={"color/ink": T["ink"], ...})
    write_script(script, "design-script.json")
Then ONE call: figcraft-cli run design-script.json --out design.figcraft
"""
import json, re

CLEAR = "#00000000"
INK = "#14201B"; MUTED = "#4C5A54"; PAPER = "#F6F7F4"; SURFACE = "#FFFFFF"
LINE = "#DCE3DD"; WHITE = "#FFFFFF"
R = {"sm": 8, "md": 12, "lg": 16, "pill": 999}
FONT = "Inter"          # font contract default (FigCraft-shipped)
DIR = "ltr"             # "ltr" | "rtl" — logical start/end resolve by this
TYPE = {}               # typography scale {name: {size,weight,lineHeight,...}}
COMPONENT_RADII = {}    # {"button": n, "card": n} from components: radius refs

def _front_matter(text):
    m = re.match(r"^---\n(.*?)\n---", text, re.S)
    return m.group(1) if m else text

def _flow_map(s):
    """{k: v, k2: {..}} one-level flow map -> dict (numbers coerced)."""
    out = {}
    for part in re.findall(r"([\w-]+)\s*:\s*(\"[^\"]*\"|'[^']*'|\{[^}]*\}|[^,}]+)", s):
        k, v = part[0], part[1].strip().strip("\"'")
        if v.startswith("{") and ":" in v:
            out[k] = _flow_map(v[1:-1])
        else:
            try: out[k] = int(v)
            except ValueError:
                try: out[k] = float(v)
                except ValueError: out[k] = v
    return out

def parse_design_file(design_md_path):
    """Structured DESIGN.md front-matter tokens:
    {colors, radii, typography, fontFamily, direction, components}.
    Accepts the kit's shapes: colors:/typography: block maps,
    rounded:/radii:/radius: flow or block maps, typography.family /
    fontFamily / font-family, direction:/dir: ltr|rtl, components:
    with radius: "{rounded.md}" refs resolved into radii."""
    fm = _front_matter(open(design_md_path).read())
    colors, radii, typography, components = {}, {}, {}, {}
    font, direction, section = None, None, None
    for line in fm.splitlines():
        top = re.match(r"^([\w-]+):\s*(.*)$", line)
        if top and not line.startswith((" ", "\t")):
            section, rest = top.group(1), top.group(2).strip()
            if section in ("rounded", "radii", "radius") and rest.startswith("{"):
                radii.update({k: v for k, v in _flow_map(rest[1:-1]).items()
                              if isinstance(v, (int, float))})
            elif section in ("direction", "dir") and rest:
                direction = rest.strip("\"'").lower()
            elif section in ("fontFamily", "font-family", "font") and rest:
                font = rest.strip("\"'").split(",")[0].strip()
            continue
        m = re.match(r"\s+([\w-]+):\s*(.*)$", line)
        if not m or section is None:
            continue
        key, val = m.group(1), m.group(2).strip()
        if section == "colors":
            hexm = re.search(r"#[0-9A-Fa-f]{6}", val)
            if hexm: colors[key] = hexm.group(0).upper()
        elif section in ("rounded", "radii", "radius"):
            num = re.search(r"-?\d+(?:\.\d+)?", val)
            if num: radii[key] = float(num.group(0)) if "." in num.group(0) else int(num.group(0))
        elif section == "typography":
            if key in ("family", "fontFamily", "font-family"):
                font = val.strip("\"'").split(",")[0].strip()
            elif val.startswith("{"):
                typography[key] = _flow_map(val[1:-1])
            elif val:
                typography[key] = val.strip("\"'")
        elif section == "components" and val.startswith("{"):
            components[key] = _flow_map(val[1:-1])
    # resolve component radius refs "{rounded.md}" / numbers
    for name, spec in components.items():
        r = spec.get("radius") if isinstance(spec, dict) else None
        ref = re.match(r"\{(?:rounded|radii|radius)\.([\w-]+)\}", str(r or ""))
        if ref and ref.group(1) in radii:
            spec["radius"] = radii[ref.group(1)]
    return {"colors": colors, "radii": radii, "typography": typography,
            "fontFamily": font, "direction": direction,
            "components": components}

def tokens(design_md_path):
    """Colour tokens {name: #HEX} (backward compatible) plus parsed
    extras under underscore keys: _radii, _typography, _fontFamily,
    _direction, _components. Iterate hex values only over keys not
    starting with '_'."""
    d = parse_design_file(design_md_path)
    out = dict(d["colors"])
    out.update({"_radii": d["radii"], "_typography": d["typography"],
                "_fontFamily": d["fontFamily"], "_direction": d["direction"],
                "_components": d["components"]})
    return out

def configure(design_md_path=None, *, direction=None, font=None):
    """Apply DESIGN.md tokens to module state: R (radii merged over
    defaults), FONT, DIR, TYPE, COMPONENT_RADII (button/card from
    components: button*/card|panel|chapter radius). Returns the
    structured tokens. Call before building frames; builders read
    R/FONT/DIR at call time. No path = reset to contract defaults
    (Inter, ltr) with optional direction/font overrides."""
    global FONT, DIR, TYPE, COMPONENT_RADII
    d = parse_design_file(design_md_path) if design_md_path else {
        "colors": {}, "radii": {}, "typography": {}, "fontFamily": None,
        "direction": None, "components": {}}
    R.clear(); R.update({"sm": 8, "md": 12, "lg": 16, "pill": 999})
    R.update(d["radii"])
    FONT = font or d["fontFamily"] or "Inter"
    DIR = (direction or d["direction"] or "ltr").lower()
    if DIR not in ("ltr", "rtl"):
        raise ValueError(f"direction must be ltr|rtl, got {DIR!r}")
    TYPE = d["typography"]
    COMPONENT_RADII = {}
    for name, spec in d["components"].items():
        r = spec.get("radius") if isinstance(spec, dict) else None
        if not isinstance(r, (int, float)):
            continue
        if name.startswith("button"):
            COMPONENT_RADII.setdefault("button", r)
        for prefix in ("card", "panel", "chapter"):  # priority order
            if name.startswith(prefix):
                COMPONENT_RADII.setdefault("_card_" + prefix, r)
    for prefix in ("card", "panel", "chapter"):
        if "_card_" + prefix in COMPONENT_RADII:
            COMPONENT_RADII["card"] = COMPONENT_RADII.pop("_card_" + prefix)
            break
    for prefix in ("card", "panel", "chapter"):
        COMPONENT_RADII.pop("_card_" + prefix, None)
    return d

def logical_align(align):
    """start/end -> left/right by DIR; left/right/center pass through."""
    if align == "start":
        return "right" if DIR == "rtl" else "left"
    if align == "end":
        return "left" if DIR == "rtl" else "right"
    return align

def node(type_, name, x, y, w=None, h=None, props=None, children=None, text=None):
    n = {"type": type_, "name": name, "x": x, "y": y}
    if w is not None: n["width"] = w
    if h is not None: n["height"] = h
    if text is not None: n["text"] = text
    if props: n["props"] = props
    if children: n["children"] = children
    return n

def rect(name, x, y, w, h, fill, radius=0, **kw):
    p = {"fill": fill, "cornerRadius": radius}; p.update(kw)
    return node("rectangle", name, x, y, w, h, p)

def ellipse(name, x, y, w, h, fill, **kw):
    p = {"fill": fill}; p.update(kw)
    return node("ellipse", name, x, y, w, h, p)

def text(name, x, y, w, s, size=16, weight=400, color=INK, align="start", lh=None, spacing=None, font=None):
    """align: logical start/end (default start) resolved by DIR, or
    physical left/right/center. font defaults to configured FONT."""
    p = {"fontFamily": font or FONT, "fontSize": size, "fontWeight": weight,
         "fill": color, "textAlign": logical_align(align),
         "lineHeight": lh or round(size * 1.35)}
    if spacing is not None: p["letterSpacing"] = spacing
    return node("text", name, x, y, w, None, p, text=s)

def frame(name, x, y, w, h, fill=SURFACE, radius=0, children=None, clip=True, **kw):
    p = {"fill": fill, "cornerRadius": radius, "clip": clip}; p.update(kw)
    return node("frame", name, x, y, w, h, p, children=children)

def button(name, x, y, w, h, label, fill, color=WHITE, size=16, border=None, radius=None):
    radius = COMPONENT_RADII.get("button", R["md"]) if radius is None else radius
    p = {"fill": fill, "cornerRadius": radius}
    if border: p.update({"stroke": border, "strokeWeight": 1.5})
    return frame(name, x, y, w, h, fill=CLEAR, radius=radius, children=[
        node("rectangle", name + " bg", 0, 0, w, h, p),
        text(name + " label", 0, (h - size * 1.35) / 2 + 1, w, label,
             size=size, weight=600, color=color, align="center")])

def card(name, x, y, w, h, children, fill=SURFACE, radius=None, border=LINE):
    kw = {"stroke": border, "strokeWeight": 1} if border else {}
    return frame(name, x, y, w, h, fill=fill,
                 radius=COMPONENT_RADII.get("card", R["lg"]) if radius is None else radius,
                 children=children, **kw)

def list_row(name, x, y, w, title, subtitle=None, trailing=None, h=64,
             title_color=INK, sub_color=MUTED, divider=LINE):
    kids = [text(name + " title", 16, 12 if subtitle else (h - 22) / 2, w - 120, title,
                 size=15, weight=600, color=title_color)]
    if subtitle:
        kids.append(text(name + " sub", 16, 36, w - 120, subtitle, size=13, color=sub_color))
    if trailing:
        kids.append(text(name + " trailing", w - 116, (h - 22) / 2, 100, trailing,
                         size=15, weight=600, color=title_color, align="end"))
    if divider:
        kids.append(rect(name + " divider", 16, h - 1, w - 32, 1, divider))
    return frame(name, x, y, w, h, fill=CLEAR, children=kids)

def status_bar(w=390, color=INK, time="9:41"):
    return frame("Status bar", 0, 0, w, 44, fill=CLEAR, children=[
        text("time", 32, 14, 80, time, size=15, weight=600, color=color),
        rect("signal", w - 98, 20, 18, 10, color, radius=3),
        rect("wifi", w - 74, 20, 16, 10, color, radius=3),
        rect("battery", w - 52, 19, 25, 12, color, radius=4)])

def bottom_nav(name, x, y, w, items, active=0, fill=SURFACE, ink=INK, muted=MUTED, accent=None):
    """items: [(glyph, label), ...]; 44pt+ targets, one active indicator."""
    h, slot = 84, w / len(items)
    kids = [rect("nav bg", 0, 0, w, h, fill), rect("nav line", 0, 0, w, 1, LINE)]
    for i, (glyph, label) in enumerate(items):
        c = ink if i == active else muted
        kids.append(text(f"nav {label} icon", i * slot, 14, slot, glyph, size=20,
                         weight=600, color=c, align="center"))
        kids.append(text(f"nav {label} label", i * slot, 44, slot, label, size=12,
                         weight=600 if i == active else 400, color=c, align="center"))
        if i == active and accent:
            kids.append(rect("nav indicator", i * slot + slot / 2 - 24, 2, 48, 3, accent, radius=2))
    return frame(name, x, y, w, h, fill=CLEAR, children=kids)

def swatch(x, y, color, name, w=200):
    return frame("Swatch " + name, x, y, w, 104, fill=CLEAR, children=[
        rect("chip", 0, 0, w, 56, color, radius=R["md"], stroke=LINE, strokeWeight=1),
        text("name", 0, 64, w, name, size=14, weight=600),
        text("hex", 0, 84, w, color, size=13, color=MUTED)])

def build(doc_name, pages, variables=None, page_bg="#E4E7EC"):
    """pages: [(page_name, [top-level frame nodes]), ...] -> one command script.
    variables: {name: hex} mirrored as a token collection (unbound reference)."""
    script = [{"command": "file.rename", "params": {"name": doc_name}}]
    for i, (page_name, frames) in enumerate(pages):
        script.append({"command": "page.rename" if i == 0 else "page.add",
                       "params": {"name": page_name}})
        script.append({"command": "page.setBackground", "params": {"color": page_bg}})
        for j, fr in enumerate(frames):
            script.append({"command": "node.create", "as": f"p{i}f{j}", "params": fr})
    if variables:
        script.append({"command": "variable.createCollection", "as": "tokens",
                       "params": {"name": "Tokens"}})
        for name, val in variables.items():
            script.append({"command": "variable.create",
                           "params": {"collection": "Tokens", "name": name,
                                      "type": "color", "value": val}})
    return script

def write_script(script, path):
    with open(path, "w") as f:
        json.dump(script, f, indent=1)
    print(f"wrote {path}: {len(script)} steps")

def _fixtures():
    import tempfile, os
    cases = []
    md = """---
name: Fixture
direction: rtl
colors:
  ink: "#14201B"
  paper: "#F6F7F4"
typography:
  family: IBM Plex Sans Arabic
  display: { size: 64, weight: 700, lineHeight: 68 }
  body: { size: 16, weight: 400, lineHeight: 24 }
rounded: { sm: 6, md: 10, lg: 20, pill: 999 }
components:
  button-primary: { fill: "{colors.ink}", radius: "{rounded.pill}", height: 54 }
  panel: { fill: "#FFFFFF", radius: "{rounded.lg}" }
---
# Fixture
"""
    with tempfile.TemporaryDirectory() as td:
        path = os.path.join(td, "DESIGN.md")
        open(path, "w").write(md)
        T = tokens(path)
        cases.append(("colors backward compat", T["ink"] == "#14201B"))
        cases.append(("radii parsed", T["_radii"] == {"sm": 6, "md": 10, "lg": 20, "pill": 999}))
        cases.append(("typography+fontFamily parsed",
                      T["_typography"]["display"]["size"] == 64
                      and T["_fontFamily"] == "IBM Plex Sans Arabic"))
        cases.append(("direction parsed", T["_direction"] == "rtl"))
        configure(path)
        cases.append(("configure sets R/FONT/DIR",
                      R["md"] == 10 and FONT == "IBM Plex Sans Arabic" and DIR == "rtl"))
        t = text("t", 0, 0, 100, "hi")
        cases.append(("default align start -> right in rtl, FONT applied",
                      t["props"]["textAlign"] == "right"
                      and t["props"]["fontFamily"] == "IBM Plex Sans Arabic"))
        cases.append(("align end -> left in rtl",
                      text("t", 0, 0, 100, "hi", align="end")["props"]["textAlign"] == "left"))
        b = button("b", 0, 0, 120, 48, "Go", INK)
        cases.append(("button radius from components token (pill)",
                      b["children"][0]["props"]["cornerRadius"] == 999))
        c = card("c", 0, 0, 200, 100, [])
        cases.append(("card radius from panel token (lg=20)",
                      c["props"]["cornerRadius"] == 20))
        configure()
        cases.append(("reset to contract defaults Inter/ltr",
                      FONT == "Inter" and DIR == "ltr"
                      and text("t", 0, 0, 100, "hi")["props"]["textAlign"] == "left"))
        cases.append(("explicit radius/align still win",
                      button("b", 0, 0, 10, 10, "x", INK, radius=3)
                      ["children"][0]["props"]["cornerRadius"] == 3))
    ok = True
    for name, passed in cases:
        print(f"{'ok  ' if passed else 'FAIL'} {name}"); ok = ok and passed
    print(f"fcbuild fixtures: {sum(p for _, p in cases)}/{len(cases)} passed")
    return 0 if ok else 1

if __name__ == "__main__":
    import sys
    if "--fixtures" in sys.argv:
        sys.exit(_fixtures())
    # "--help" / "-h" / no args: usage, exit 0 (install smoke)
    print(__doc__ or "fcbuild: library, import it (see skills/figcraft-design/COMMANDS.md)")
    sys.exit(0)
