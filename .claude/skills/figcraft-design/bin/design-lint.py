#!/usr/bin/env python3
"""Deterministic checker for DESIGN.md briefs (our own, stdlib only).

Gates, adapted to canvas design:
  FLOOR  - never ship: missing tokens/sections, contrast below WCAG AA,
           placeholder copy, invented vanity stats.
  REFLEX - AI-default tells: override only with a recorded reason.
  FINISH - craft polish: never blocks a ship on its own.

Usage: design-lint.py DESIGN.md [more-files...] [--strict]
Exit: 1 if any FLOOR finding (or any finding with --strict), else 0.
"""
import re
import sys

HEX = re.compile(r"#[0-9A-Fa-f]{6}\b")
REF = re.compile(r"\{colors\.([\w-]+)\}")


def luminance(hexcolor):
    c = [int(hexcolor[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    c = [x / 12.92 if x <= 0.03928 else ((x + 0.055) / 1.055) ** 2.4 for x in c]
    return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]


def contrast(a, b):
    la, lb = luminance(a), luminance(b)
    hi, lo = max(la, lb), min(la, lb)
    return (hi + 0.05) / (lo + 0.05)


def parse_frontmatter(text):
    """Tiny YAML-subset reader: top-level maps of scalars / inline maps."""
    if not text.startswith("---"):
        return {}, text
    end = text.find("\n---", 3)
    if end == -1:
        return {}, text
    fm, body = text[3:end], text[end + 4:]
    data, section = {}, None
    for line in fm.splitlines():
        if not line.strip() or line.strip().startswith("#"):
            continue
        if not line.startswith((" ", "\t")):
            m = re.match(r"([\w-]+):\s*(.*)$", line)
            if m:
                section = m.group(1)
                data[section] = m.group(2).strip().strip('"') or {}
            continue
        m = re.match(r"\s+([\w-]+):\s*(.*)$", line)
        if m and isinstance(data.get(section), dict):
            data[section][m.group(1)] = m.group(2).strip()
    return data, body


def resolve(value, colors):
    if not value:
        return None
    m = REF.search(value)
    if m:
        return colors.get(m.group(1))
    m = HEX.search(value)
    return m.group(0) if m else None


GENERIC_COPY = [
    "seamless experience", "cutting-edge", "revolutionize", "game-changer",
    "one beautiful app", "money that moves at your speed", "supercharge",
    "effortlessly", "in today's fast-paced", "unlock the power",
]
VANITY = re.compile(
    r"(\d[\d,.]*\s*[MK]\+\s*(customers|users|downloads|happy)"
    r"|\$\s*\d[\d,.]*\s*[BM]\+\s*(moved|processed|saved)"
    r"|\b[45]\.\d\s*/\s*5\b|\btrusted by (thousands|millions|leading))", re.I)
EXCUSED = re.compile(r"fictional|example|replaced|banned|avoid|never|v1\b|instead", re.I)


def lint(path, text):
    floor, reflex, finish = [], [], []
    data, body = parse_frontmatter(text)
    colors = {}
    if isinstance(data.get("colors"), dict):
        for k, v in data["colors"].items():
            h = HEX.search(v or "")
            if h:
                colors[k] = h.group(0)

    # --- Floor: structure ---
    if not data:
        floor.append("no YAML front matter: tokens are not machine-readable")
    if not colors:
        floor.append("no color tokens found in front matter")
    if not data.get("typography"):
        floor.append("no typography tokens in front matter")
    if not data.get("name"):
        finish.append("brief has no name")
    headings = {h.lower() for h in re.findall(r"^##\s+(.+)$", body, re.M)}
    for needed in ("overview", "colors", "typography", "layout"):
        if not any(needed in h for h in headings):
            floor.append(f"missing '## {needed.title()}' section")
    for wanted in ("elevation", "shapes"):
        if not any(wanted in h for h in headings):
            finish.append(f"no '## {wanted.title()}' section")
    if not re.search(r"persuade|operate|read|experience", body, re.I):
        finish.append("surface mode (Persuade/Operate/Read/Experience) not named")

    # --- Floor: contrast from component tokens ---
    comps = data.get("components") if isinstance(data.get("components"), dict) else {}
    checked = 0
    for name, spec in (comps or {}).items():
        fill_m = re.search(r'fill:\s*("[^"]+"|[^,}]+)', spec)
        fill = resolve(fill_m.group(1), colors) if fill_m else None
        fg_m = re.search(r'text:\s*("[^"]+"|[^,}]+)', spec)
        fg = resolve(fg_m.group(1), colors) if fg_m else None
        if fill and fg:
            checked += 1
            ratio = contrast(fg, fill)
            if ratio < 4.5:
                floor.append(f"component {name}: text {fg} on fill {fill} "
                             f"is {ratio:.2f}:1, below AA 4.5:1")
    # Conventional pairs when tokens exist.
    for fg_name in ("ink", "muted"):
        for bg_name in ("paper", "surface"):
            if fg_name in colors and bg_name in colors:
                checked += 1
                ratio = contrast(colors[fg_name], colors[bg_name])
                if ratio < 4.5:
                    floor.append(f"{fg_name} on {bg_name} is {ratio:.2f}:1, below AA")
    if colors and checked == 0:
        finish.append("no contrast pairs could be checked from tokens")

    # --- Floor: declared contrast claims must be true ---
    for m in re.finditer(r"([\w-]+) on ([\w-]+)\s+(\d+(?:\.\d+)?):1", body):
        fg = colors.get(m.group(1)) or ("#FFFFFF" if m.group(1) == "white" else None)
        bg = colors.get(m.group(2))
        claimed = float(m.group(3))
        if fg and bg:
            actual = contrast(fg, bg)
            if actual < 4.5:
                floor.append(f"declared pair {m.group(1)} on {m.group(2)} "
                             f"actually {actual:.2f}:1, below AA")
            elif abs(actual - claimed) > 0.6:
                reflex.append(f"contrast claim {m.group(1)} on {m.group(2)} "
                              f"says {claimed}:1, computed {actual:.2f}:1")

    # --- Floor/Reflex: copy ---
    for i, line in enumerate(text.splitlines(), 1):
        low = line.lower()
        if "lorem ipsum" in low or re.search(r"\b(todo|placeholder|tbd)\b", low):
            floor.append(f"line {i}: placeholder copy")
        if VANITY.search(line) and not EXCUSED.search(line):
            floor.append(f"line {i}: invented-looking vanity stat: {line.strip()[:80]}")
        for phrase in GENERIC_COPY:
            if phrase in low and not EXCUSED.search(line):
                reflex.append(f"line {i}: generic copy '{phrase}'")

    # --- Reflex: AI-default tells ---
    low_all = text.lower()
    gradient_mentioned = "gradient" in low_all and not re.search(
        r"no gradients|zero gradients|without gradients|gradient[^\n]*\b(banned|replaced|removed)\b",
        low_all)
    purple_blue = gradient_mentioned and bool(re.search(r"purple|violet", low_all)) and "blue" in low_all
    token_names = " ".join(colors)
    if re.search(r"purple|violet", token_names) and "blue" in token_names:
        purple_blue = True
    if gradient_mentioned and purple_blue:
        reflex.append("purple-to-blue gradient: the canonical AI-fintech default")
    elif gradient_mentioned:
        reflex.append("gradient in the system: record why it earns its place")
    if re.search(r"cream", low_all) and re.search(r"terracotta", low_all):
        reflex.append("cream + terracotta palette: current AI default")
    if re.search(r"tracked[- ]out|all[- ]caps eyebrow|uppercase eyebrow", low_all) \
            and not re.search(r"banned|never|avoid", low_all):
        reflex.append("tracked-out all-caps eyebrows above headings")
    radii = []
    if isinstance(data.get("rounded"), str):
        radii = [int(x) for x in re.findall(r":\s*(\d+)", data["rounded"])]
    if radii and sum(1 for r in radii if r >= 24) >= 2:
        reflex.append("pill-heavy radius scale (2+ radii >= 24)")
    if len(radii) > 4:
        finish.append(f"radius scale has {len(radii)} values; keep it small")
    sizes = [int(x) for x in re.findall(r"size:\s*(\d+)", text)]
    if sizes and min(sizes) < 12:
        finish.append(f"type size {min(sizes)}px is below a 12px floor")
    if "inter" in low_all and purple_blue:
        reflex.append("Inter + purple/blue: default stack; identity must come from elsewhere")

    return floor, reflex, finish


def main(argv):
    if "--help" in argv or "-h" in argv:
        print(__doc__)
        return 0
    strict = "--strict" in argv
    paths = [a for a in argv[1:] if not a.startswith("--")]
    if not paths:
        print(__doc__)
        return 2
    failed = False
    for path in paths:
        try:
            text = open(path, encoding="utf-8").read()
        except OSError as e:
            print(f"{path}: cannot read ({e})")
            failed = True
            continue
        floor, reflex, finish = lint(path, text)
        print(f"== {path}")
        for label, items in (("FLOOR", floor), ("REFLEX", reflex), ("FINISH", finish)):
            for item in items:
                print(f"  {label}: {item}")
        if not (floor or reflex or finish):
            print("  PASS: no findings")
        elif not floor:
            print(f"  PASS with {len(reflex)} reflex / {len(finish)} finish note(s)")
        if floor or (strict and (reflex or finish)):
            failed = True
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
