#!/usr/bin/env python3
"""Anti-self-repetition checker for DESIGN.md briefs (our own, stdlib only).

Compares a new brief against recent projects (the register) on four axes:
palette logic, skeleton, metaphor/genre, voice cadence. Overlap on two or
more axes is a FLOOR finding (see figcraft_design SKILL.md and
projects-register.md): the new design is last project in a new skin unless
the brief justifies the overlap from the client's own assets.

Usage:
  repetition-check.py NEW_DESIGN.md RECENT_DESIGN.md [MORE...] [--json]
Exit: 1 if any comparison is FLOOR (>=2 axes), else 0. A pass is not proof
of originality; it only means these deterministic signals did not fire.
"""
import json
import math
import re
import sys

HEX = re.compile(r"#([0-9A-Fa-f]{6})\b")
NEUTRAL = {"FFFFFF", "000000"}  # shared white/black alone proves nothing
NEAR = 45.0  # euclidean RGB distance: same colour decision, new hex

GENRE = ["ledger", "datasheet", "specimen", "cabinet", "field guide",
         "terminal", "operating system", "console", "instrument",
         "calibrat", "catalogue", "catalog", "index", "archive",
         "blueprint", "workshop", "atelier", "playground", "garden",
         "kitchen", "stage", "newspaper", "magazine", "poster", "map"]
PALETTE_LOGIC = ["rationed", "hairline", "borders only", "flat",
                 "no gradients", "no soft shadows", "off-white",
                 "one accent", "single accent", "brass", "amber"]
STRUCTURE = ["numbered section", "index rows", "rows not cards",
             "proof table", "hairline", "status label", "segmented rule",
             "spaced capitals", "mono for labels", "mono labels",
             "section 0", "01-04", "01–04"]
VOICE_PATTERNS = [
    ("antithesis 'not X' template", re.compile(r"\bnot (a|an|the)\b[^.\n]{0,60}\b(landing page|startup|platform|generic)\b|\bnot\b[^.\n]{0,40},\s*(but|it'?s)\b", re.I)),
    ("short declarative fragments", re.compile(r"['\"](?:[A-Z][^'\".]{2,40}\.\s*){2,}")),
    ("'rationed to' accent sentence", re.compile(r"rationed to", re.I)),
    ("genre-not-genre identity line", re.compile(r"\b(a|an) [a-z ]{3,30}, not (a|an)\b", re.I)),
]


def parse(text):
    """Tiny YAML-subset reader (same shape as design-lint.py)."""
    data, body = {}, text
    if text.startswith("---"):
        end = text.find("\n---", 3)
        if end != -1:
            fm, body = text[3:end], text[end + 4:]
            section = None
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


def rgb(h):
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def dist(a, b):
    return math.dist(rgb(a), rgb(b))


def nums(s):
    return [float(x) for x in re.findall(r"-?\d+(?:\.\d+)?", s or "")]


class Brief:
    def __init__(self, path):
        self.path = path
        text = open(path, encoding="utf-8").read()
        self.text = text
        self.lower = text.lower()
        data, body = parse(text)
        self.data, self.body = data, body
        self.name = data.get("name") if isinstance(data.get("name"), str) else path
        colors = data.get("colors") if isinstance(data.get("colors"), dict) else {}
        self.roles = {}
        for role, val in colors.items():
            m = HEX.search(val or "")
            if m:
                self.roles[role.lower()] = m.group(1).upper()
        if not self.roles:  # fall back to every hex in the file
            self.roles = {f"hex{i}": h.upper()
                          for i, h in enumerate(HEX.findall(text))}
        typo = data.get("typography") if isinstance(data.get("typography"), dict) else {}
        self.family = (typo.get("family") or "").strip().strip('"').lower()
        self.type_sizes = sorted({nums(v)[0] for k, v in typo.items()
                                  if k != "family" and nums(v)})
        spacing = data.get("spacing")
        self.spacing = sorted(set(nums(spacing))) if isinstance(spacing, str) else []
        self.page_margin = None
        if isinstance(spacing, str):
            m = re.search(r"page:\s*(\d+)", spacing)
            self.page_margin = int(m.group(1)) if m else None
        rounded = data.get("rounded")
        self.rounded = sorted(set(nums(rounded))) if isinstance(rounded, str) else []
        self.sections = [s.strip().lower() for s in
                         re.findall(r"^##\s+(.+)$", body, re.M)]


def hits(words, brief):
    return {w for w in words if w in brief.lower}


def compare(a, b):
    """Return (axes: dict axis->[evidence], details). a=new, b=recent."""
    axes = {"palette": [], "skeleton": [], "metaphor": [], "voice": []}

    # --- palette: exact / near hexes, role names, palette-logic language
    exact = sorted((set(a.roles.values()) & set(b.roles.values())) - NEUTRAL)
    near = []
    for ra, ha in a.roles.items():
        for rb, hb in b.roles.items():
            if ha != hb and ha not in NEUTRAL and hb not in NEUTRAL \
                    and dist(ha, hb) <= NEAR:
                near.append((dist(ha, hb), ra, ha, rb, hb))
    near.sort()
    # keep each new role's closest match only, so one colour can't inflate
    seen, near_best = set(), []
    for d, ra, ha, rb, hb in near:
        if ra not in seen:
            seen.add(ra)
            near_best.append((d, ra, ha, rb, hb))
    shared_roles = sorted(set(a.roles) & set(b.roles))
    logic = sorted(hits(PALETTE_LOGIC, a) & hits(PALETTE_LOGIC, b))
    if exact:
        axes["palette"].append(f"exact hex reused: {', '.join('#' + h for h in exact)}")
    if len(near_best) >= 2:
        axes["palette"].append("near hexes (same decision, new value): " +
            "; ".join(f"{ra} #{ha} ~ {rb} #{hb} (d={d:.0f})"
                      for d, ra, ha, rb, hb in near_best[:6]))
    if len(shared_roles) >= 4:
        axes["palette"].append(f"same palette role set: {', '.join(shared_roles)}")
    if len(logic) >= 3:
        axes["palette"].append(f"same palette logic language: {', '.join(logic)}")
    # palette axis needs substance, not one coincidental near colour
    palette_score = (2 if exact else 0) + min(len(near_best), 4) \
        + (1 if len(shared_roles) >= 4 else 0) + (1 if len(logic) >= 3 else 0)
    if palette_score < 3:
        axes["palette"] = []

    # --- skeleton: spacing, margins, type scale/family, radius, sections
    skel = []
    sp = sorted(set(a.spacing) & set(b.spacing))
    if a.spacing and b.spacing and len(sp) / max(len(a.spacing), len(b.spacing)) >= 0.6:
        skel.append(f"spacing rhythm overlap {sp} of {a.spacing} vs {b.spacing}")
    if a.page_margin and a.page_margin == b.page_margin:
        skel.append(f"same page margin {a.page_margin}px")
    ts = sorted(set(a.type_sizes) & set(b.type_sizes))
    if a.type_sizes and len(ts) / max(len(a.type_sizes), len(b.type_sizes)) >= 0.6:
        skel.append(f"type scale overlap {ts} of {a.type_sizes} vs {b.type_sizes}")
    if a.family and a.family == b.family:
        skel.append(f"same type family: {a.family}")
    rd = sorted(set(a.rounded) & set(b.rounded))
    if a.rounded and b.rounded and rd == a.rounded == b.rounded:
        skel.append(f"identical radius scale {rd}")
    sec = sorted(set(a.sections) & set(b.sections))
    struct = sorted(hits(STRUCTURE, a) & hits(STRUCTURE, b))
    if struct:
        skel.append(f"same structural devices: {', '.join(struct)}")
    # sections alone are the DESIGN.md format, not a skeleton; need 2+ signals
    # and at least one geometric signal (spacing/margin/type/radius)
    geometric = [s for s in skel if not s.startswith("same structural")]
    if len(skel) >= 2 and geometric:
        axes["skeleton"] = skel + ([f"shared sections: {', '.join(sec)}"] if sec else [])

    # --- metaphor / genre
    genre = sorted(hits(GENRE, a) & hits(GENRE, b))
    # document-genre identity template in both, even with different nouns
    tmpl = re.compile(r"\b(a|an) [a-z][a-z ]{2,30}(ledger|datasheet|cabinet|"
                      r"guide|terminal|system|instrument|catalog\w*|index)\b", re.I)
    if genre:
        axes["metaphor"].append(f"shared metaphor/genre words: {', '.join(genre)}")
    if tmpl.search(a.text) and tmpl.search(b.text):
        axes["metaphor"].append("both use a document-genre identity line "
                                 "('a <genre> for/of ...')")
    if not genre and len(axes["metaphor"]) < 2:
        axes["metaphor"] = []  # template alone, no shared noun: weak

    # --- voice cadence
    for label, pat in VOICE_PATTERNS:
        if pat.search(a.text) and pat.search(b.text):
            axes["voice"].append(f"both use {label}")
    if len(axes["voice"]) < 2:
        axes["voice"] = []  # one shared cadence habit is not yet a voice

    return axes


def main(argv):
    if "--help" in argv or "-h" in argv:
        print(__doc__)
        return 0
    as_json = "--json" in argv
    paths = [p for p in argv[1:] if p != "--json"]
    if len(paths) < 2:
        print(__doc__)
        return 2
    new, recents = Brief(paths[0]), [Brief(p) for p in paths[1:]]
    results, floor = [], False
    for recent in recents:
        axes = compare(new, recent)
        flagged = [k for k, v in axes.items() if v]
        verdict = "FLOOR" if len(flagged) >= 2 else ("WATCH" if flagged else "PASS")
        floor = floor or verdict == "FLOOR"
        results.append({"new": new.path, "against": recent.path,
                        "against_name": recent.name, "verdict": verdict,
                        "axes_flagged": flagged, "evidence": axes})
    if as_json:
        print(json.dumps(results, indent=2))
    else:
        for r in results:
            print(f"{r['verdict']}: {new.name}  vs  {r['against_name']} "
                  f"({len(r['axes_flagged'])} axis/axes: "
                  f"{', '.join(r['axes_flagged']) or 'none'})")
            for axis, evidence in r["evidence"].items():
                for line in evidence:
                    print(f"  [{axis}] {line}")
            if r["verdict"] == "FLOOR":
                print("  -> overlap on 2+ axes: justify from the client's own "
                      "assets in the brief, or change the design. "
                      "'It worked last time' is not a justification.")
    return 1 if floor else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
