#!/usr/bin/env python3
"""AI-slop cluster checker (kit-original, stdlib).

Slop is a cluster of unchosen defaults, not one element: this flags
measurable tells in shipped HTML/CSS/JS/copy and floors only invented
proof and dense clusters. Escape per file: `slop-allow: <reason>`
(recorded justification tied to the client/subject). Taste judgement
stays human — see references/ai-slop.md.

Usage: slop_check.py [--json] FILE... | --fixtures
"""
import json, re, sys
from pathlib import Path

HYPE = r"delve|elevate|empower|leverage|streamline|supercharge|foster|underscore|seamless|robust|cutting-edge|effortless|game-chang\w+|next-level|revolution\w+|world-class|enterprise-grade|unlock the power|all-in-one|everything you need|grow with confidence|for modern teams|beautifully simple"
AR_HYPE = r"تجربة سلسة|حلول مبتكرة|نقلة نوعية|ثورة في|بكل سهولة وسلاسة|ارتقِ بأعمالك|منصة متكاملة لجميع احتياجاتك"

def findings_for(path, text):
    if "slop-allow:" in text:
        return []
    out, tells = [], set()
    def add(rule, sev, msg):
        out.append({"rule": rule, "severity": sev, "message": f"{path}: {msg}", "file": str(path)})
        tells.add(rule)
    text = re.sub(r"/\*.*?\*/|<!--.*?-->", "", text, flags=re.S)  # comments are not shipped surface
    low = text.lower()
    # visual
    if re.search(r"(linear|radial)-gradient\([^)]*(#7|#8|#6|purple|violet|indigo|fuchsia|pink)", low) or "background-clip:text" in low.replace(" ", ""):
        add("slop.gradient", "REFLEX", "purple/blue gradient or gradient text — derive colour from subject or record why")
    elif "gradient(" in low:
        add("slop.gradient", "REFLEX", "gradient decoration — record what it means or remove")
    if "backdrop-filter" in low:
        add("slop.glass", "REFLEX", "glassmorphism/backdrop blur — solid surface unless overlay over moving content")
    radii = {int(x) for x in re.findall(r"border-radius:\s*(\d+)px", low) if int(x) < 100}  # 999 pill = functional status/chip
    if len(radii) > 4 or max(radii or [0]) >= 28:
        add("slop.radius", "REFLEX", f"radius sprawl {sorted(radii)} — one shape scale (controls/cards/media differ deliberately)")
    if re.search(r"box-shadow:[^;]*(blur|0\s+\d+px\s+(4\d|[5-9]\d|\d{3})px)", low) or re.search(r"box-shadow:[^;]*0 0 \d+px #(7|8|a|f)", low):
        add("slop.glow", "REFLEX", "large soft/glow shadow — elevation is a scale, glow must mean something")
    if re.search(r"class=\"[^\"]*(eyebrow|badge|pill-badge)", low) or re.search(r"letter-spacing:\s*\.?\d+em[^}]*text-transform:\s*uppercase|text-transform:\s*uppercase[^}]*letter-spacing", low):
        add("slop.badge-eyebrow", "REFLEX", "tracked-uppercase eyebrow / badge pill — hierarchy from type/space, label real stages only")
    if re.search(r"\.(hero|page-hero)[^{]*\{[^}]*text-align:\s*center", low):
        add("slop.centered-hero", "REFLEX", "centered hero default — start from buyer question/evidence, align to reading start")
    if re.search(r"grid-template-columns:\s*repeat\(3,\s*1fr\)", low) and re.search(r"class=\"[^\"]*(card|grid|listing|features)", low):
        add("slop.card-grid", "REFLEX", "identical 3-card grid — unequal content needs sequence/table/asymmetry (pricing tiers: slop-allow with reason)")
    # motion
    if re.search(r"animation:[^;]*infinite|class=\"[^\"]*marquee|data-count|parallax|transition:\s*all|filter:\s*blur\(10px\)", low):
        add("slop.motion", "REFLEX", "generic motion (marquee/counter/parallax/transition-all/blur-reveal) — motion must respond to state/input")
    if re.search(r"\.reveal[^{]*\{[^}]*opacity:\s*0|data-scroll[^{]*\{[^}]*opacity:\s*0", low):
        add("slop.motion", "REFLEX", "fade-up reveal hides content at rest — visible by default, one orchestrated moment")
    # fake proof (floor) — placeholder-labelled numbers exempt
    body = re.sub(r"\[[^\]]*(placeholder|مؤقت)[^\]]*\]", "", text, flags=re.I)
    if re.search(r"[\d,]+\+?\s*(happy\s+)?(customers|users|clients|teams)\b|\b(SAR|\$|USD)\s?[\d,]+[MK]\+|[\d.]+/5\b[^<]*(rating|stars)|trusted by (thousands|leading|top)", body, re.I):
        add("slop.fake-proof", "FLOOR", "invented-looking proof stat/rating — cite named source or labelled placeholder")
    if re.search(r"class=\"[^\"]*(dash|mockup|browser-frame)|dash-bar|traffic", low):
        add("slop.fake-proof", "REFLEX", "fake dashboard/browser mockup — real product state or explanatory diagram")
    # unlabelled proof specimen (gallery): a proof image/table with no
    # caption is decoration, not evidence — the taste contact sheet
    # shipped with X/Y/Z unlabelled and every gallery table but one
    # had no caption, while this checker passed them all.
    if "gallery" in Path(path).parts and str(path).lower().endswith(".html"):
        for img in re.findall(r"<img\b[^>]*>", low):
            alt = re.search(r'alt="([^"]*)"', img)
            if not alt or len(alt.group(1).strip()) < 20:
                add("slop.fake-proof", "REFLEX", "gallery proof image without descriptive alt — name what it proves")
                break
        if "<img" in low and "<figcaption" not in low:
            add("slop.fake-proof", "REFLEX", "gallery proof image without figcaption — caption the claim, method and limits")
        if "<table" in low and "<caption" not in low:
            add("slop.fake-proof", "REFLEX", "gallery proof table without caption — a specimen table states what it measures")
    # copy
    hits = re.findall(HYPE, low)
    if len(hits) >= 2 or (hits and re.search(r"delve|supercharge|seamless|all-in-one", low)):
        add("slop.copy", "REFLEX", f"AI copy cluster {sorted(set(hits))[:5]} — plain verb + fact that justifies it")
    if re.search(AR_HYPE, text):
        add("slop.copy", "REFLEX", "Arabic hype cluster — write Arabic for the audience, name the fact")
    if re.search(r"not just [^<.]{2,40}\.\s*(it'?s|we|more)", low):
        add("slop.copy", "REFLEX", "forced-contrast slogan cadence — one concrete claim, proved")
    # arabic fake italic
    if re.search(r"(:lang\(ar\)|\[lang=.?ar.?\])[^{]*\{[^}]*font-style:\s*italic", low):
        add("slop.arabic", "REFLEX", "fake italic Arabic — weight/size/colour emphasis instead")
    # cluster floor: dense defaults together = slop even if each is reflex
    if len(tells) >= 5:
        out.append({"rule": "slop.cluster", "severity": "FLOOR",
                    "message": f"{path}: slop cluster {sorted(tells)} — unchosen defaults together; re-derive from subject or slop-allow each with client-tied reason",
                    "file": str(path)})
    return out

def check(paths):
    out = []
    for p in paths:
        p = Path(p)
        files = [p] if p.is_file() else sorted(f for f in p.rglob("*") if f.suffix.lower() in {".html", ".css", ".js", ".md", ".tsx", ".jsx", ".vue", ".svelte"} and "vendor" not in f.parts)
        for f in files:
            out += findings_for(f, f.read_text(errors="ignore"))
    return out

def fixtures():
    base = Path(__file__).parent / "fixtures" / "slop"
    slop = check([base / "slop.html"])
    clean = check([base / "clean.html"])
    # specimen fixture is read as if it lived in gallery/ (path-scoped rule)
    specimen = findings_for(Path("gallery/specimen.html"),
                            (base / "specimen.html").read_text(errors="ignore"))
    ok = (any(f["severity"] == "FLOOR" for f in slop) and len(slop) >= 5
          and not clean and len(specimen) >= 3)
    print(f"slop fixtures: slop={len(slop)} findings ({sum(f['severity']=='FLOOR' for f in slop)} floor) clean={len(clean)} specimen={len(specimen)} -> {'PASS' if ok else 'FAIL'}")
    for f in slop: print(" ", f["severity"], f["rule"], f["message"][:110])
    return 0 if ok else 1

if __name__ == "__main__":
    args = sys.argv[1:]
    if "--help" in args or "-h" in args: print(__doc__); sys.exit(0)
    if "--fixtures" in args: sys.exit(fixtures())
    js = "--json" in args
    paths = [a for a in args if not a.startswith("--")]
    if not paths: print(__doc__); sys.exit(2)
    fnd = check(paths)
    if js: print(json.dumps(fnd))
    else:
        for f in fnd: print(f["severity"], f["rule"], f["message"])
        print(f"{len(fnd)} slop findings")
    sys.exit(1 if any(f["severity"] == "FLOOR" for f in fnd) else 0)
