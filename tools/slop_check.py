#!/usr/bin/env python3
"""AI-slop cluster checker (kit-original, stdlib).

Slop is a cluster of unchosen defaults, not one element: this flags
measurable tells in shipped HTML/CSS/JS/copy and floors only invented
proof and dense clusters. Escape per file: `slop-allow: <reason>`
(recorded justification tied to the client/subject). Taste judgement
stays human — see references/ai-slop.md.

Documented exemptions (issue39): a tell whose every occurrence sits
in an exempt context is reported INFO (visible, never counted
toward the cluster), not REFLEX; one non-exempt occurrence keeps
the REFLEX. Per-occurrence escape for a context the checker cannot
see: `slop-exempt: <glass|gradient|glow|radius> <reason>` in a
comment just before the declaration.
  glass    overlay over moving content (modal/dialog/drawer/menu/
           toast/lightbox/command palette/video/canvas controls);
           a glass nav/header is still the default.
  gradient functional scrim/fade (grayscale alpha fade, mask,
           scrim/overlay/shade), brand provenance (var(--brand-*)/
           --logo-*/--identity-* stops, brand/logo context), or
           data-viz (chart/heatmap/legend/scale/meter context).
  glow     active/focus ring state (:focus-visible, [aria-selected],
           .active, ring context — a blur-0 spread ring is not a
           glow at all) or thematic (neon/live/status/ember...).
  radius   functional pills/circles (pill/chip/badge/avatar/dot/
           toggle/search context, aspect-ratio:1, square box,
           >=999px) excluded from the shape scale before sprawl
           is judged.

Usage: slop_check.py [--json] FILE... | --fixtures
"""
import colorsys, json, re, sys
from pathlib import Path

HYPE = r"delve|elevate|empower|leverage|streamline|supercharge|foster|underscore|seamless|robust|cutting-edge|effortless|game-chang\w+|next-level|revolution\w+|world-class|enterprise-grade|unlock the power|all-in-one|everything you need|grow with confidence|for modern teams|beautifully simple"
AR_HYPE = r"تجربة سلسة|حلول مبتكرة|نقلة نوعية|ثورة في|بكل سهولة وسلاسة|ارتقِ بأعمالك|منصة متكاملة لجميع احتياجاتك"

GLASS_EXEMPT = ("overlay", "modal", "dialog", "drawer", "sheet",
                "popover", "dropdown", "menu", "toast", "lightbox",
                "palette", "scrim", "backdrop", "video", "player",
                "canvas", "command", "popover-open")
SCRIM_CTX = ("scrim", "overlay", "shade", "vignette", "fade",
             "backdrop")
BRAND_CTX = ("brand", "logo", "wordmark", "identity")
DATAVIZ_CTX = ("chart", "graph", "heatmap", "legend", "scale",
               "meter", "gauge", "progress", "sparkline",
               "choropleth", "dataviz", "data-viz", "donut", "pie",
               "histogram", "treemap", "viz")
ACTIVE_CTX = (":focus", ":active", "aria-selected", "aria-current",
              "data-state", "data-active", "active", "selected",
              "checked", "ring")
THEMATIC_CTX = ("neon", "live", "recording", "presence", "status",
                "ember", "flame", "candle", "halo", "aura",
                "spotlight", "stage")
PILL_CTX = ("pill", "chip", "badge", "tag", "avatar", "circle",
            "round", "dot", "thumb", "toggle", "switch", "fab",
            "search", "status", "indicator", "knob", "handle",
            "spinner")
SATURATED_WORDS = ("purple", "violet", "indigo", "fuchsia", "pink",
                   "blue", "cyan", "teal", "green", "lime", "yellow",
                   "amber", "orange", "red", "magenta")


def blank_comments(text):
    """Blank /* */ and <!-- --> in place (offsets preserved): a
    tell mentioned in a comment is not shipped surface, and a
    slop-exempt comment stays findable at its real offset."""
    def blank(m):
        return "".join("\n" if c == "\n" else " " for c in m.group(0))
    return re.sub(r"/\*.*?\*/|<!--.*?-->", blank, text, flags=re.S)


def has_token(ctx, tokens):
    return any(re.search(rf"(?<![a-z]){re.escape(t)}(?![a-z])", ctx)
               for t in tokens)


def rule_spans(low):
    return [(m.start(2), m.end(2), m.group(1), m.group(2))
            for m in re.finditer(r"([^{}]+)\{([^{}]*)\}", low)]


def context(low, spans, pos):
    """(selector-or-tag context, decls before pos, full rule body)."""
    for start, end, sel, body in spans:
        if start <= pos < end:
            if "<" in sel:  # markup before <style> is not selector
                sel = sel[sel.rindex(">") + 1:] if ">" in sel else sel
            return sel[-160:], body[:pos - start], body
    window = low[max(0, pos - 220):pos]
    if "<" in window:  # inline style: its own tag's class/role
        window = window[window.rindex("<"):]
    return window, window, window


def exempt_comment(raw_low, pos, word):
    window = raw_low[max(0, pos - 260):pos]
    return bool(re.search(rf"slop-exempt:\s*{word}\b[^\n]{{8,}}",
                          window))


def balanced(text, open_paren):
    depth = 0
    for i in range(open_paren, min(len(text), open_paren + 400)):
        depth += (text[i] == "(") - (text[i] == ")")
        if depth == 0:
            return text[open_paren + 1:i]
    return text[open_paren + 1:open_paren + 400]


def grayscale_fade(args):
    """Functional scrim/fade: every stop grayscale, alpha present
    (transparent or rgba/slash-alpha) — legibility, not decoration."""
    if "transparent" not in args and not re.search(
            r"rgba\(|/\s*0?\.\d+\s*\)|#[0-9a-f]{4}\b|#[0-9a-f]{8}\b",
            args):
        return False
    if has_token(args, SATURATED_WORDS):
        return False
    for h in re.findall(r"#([0-9a-f]{3,8})\b", args):
        if len(h) in (3, 4):
            h = "".join(c * 2 for c in h)
        r, g, b = (int(h[i:i + 2], 16) for i in (0, 2, 4))
        if not (r == g == b):
            return False
    for rgb in re.findall(r"rgba?\(([^)]*)\)", args):
        parts = [p for p in re.split(r"[\s,/]+", rgb) if p]
        try:
            vals = [float(p.rstrip("%")) for p in parts[:3]]
        except ValueError:
            return False
        if len(vals) == 3 and not (vals[0] == vals[1] == vals[2]):
            return False
    return True


def saturated(layer):
    if "var(" in layer or has_token(layer, SATURATED_WORDS):
        return True
    m = re.search(r"#([0-9a-f]{3,8})\b", layer)
    if m:
        h = m.group(1)
        if len(h) in (3, 4):
            h = "".join(c * 2 for c in h)
        rgb = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
        return colorsys.rgb_to_hls(*rgb)[2] >= 0.35
    m = re.search(r"rgba?\(([^)]*)\)", layer)
    if m:
        parts = [p for p in re.split(r"[\s,/]+", m.group(1)) if p]
        try:
            rgb = [float(p.rstrip("%")) / (100 if "%" in p else 255)
                   for p in parts[:3]]
            return len(rgb) == 3 and \
                colorsys.rgb_to_hls(*rgb)[2] >= 0.35
        except ValueError:
            return False
    return False


def glow_layer(layer):
    """Large soft blur, or zero-offset coloured blur. A blur-0
    spread ring (0 0 0 3px) is a ring, never a glow."""
    bare = re.sub(r"rgba?\([^)]*\)|hsla?\([^)]*\)|var\([^)]*\)|"
                  r"#[0-9a-f]{3,8}\b", " ", layer)
    lengths = []
    for n, unit in re.findall(r"(-?[\d.]+)(px|rem|em)?\b", bare):
        try:
            lengths.append(float(n) * (16 if unit in ("rem", "em")
                                       else 1))
        except ValueError:
            pass
    if len(lengths) < 2:
        return False
    blur = lengths[2] if len(lengths) > 2 else 0
    return blur >= 40 or (lengths[0] == 0 and lengths[1] == 0
                          and blur >= 6 and saturated(layer))


def findings_for(path, text):
    if "slop-allow:" in text:
        return []
    out, tells = [], set()
    def add(rule, sev, msg, count=True):
        out.append({"rule": rule, "severity": sev, "message": f"{path}: {msg}", "file": str(path)})
        if count:
            tells.add(rule)
    raw_low = text.lower()
    low = blank_comments(text).lower()  # comments are not shipped surface
    spans = rule_spans(low)
    # visual: gradient (scrim / brand provenance / data-viz exempt)
    grads = []  # (exempt reason or None, purple?)
    for m in re.finditer(r"(?:repeating-)?(?:linear|radial|conic)-gradient\s*\(", low):
        args = balanced(low, m.end() - 1)
        ctx, before, _ = context(low, spans, m.start())
        purple = bool(re.search(r"#(6|7|8|a)[0-9a-f]{2,7}\b", args)
                      or has_token(args, ("purple", "violet", "indigo",
                                          "fuchsia", "pink")))
        if exempt_comment(raw_low, m.start(), "gradient"):
            reason = "documented exemption"
        elif re.search(r"mask(-image)?\s*:[^;]*$", before) \
                or has_token(ctx, SCRIM_CTX) or grayscale_fade(args):
            reason = "functional scrim/fade"
        elif re.search(r"var\(--(brand|logo|identity)", args) \
                or has_token(ctx, BRAND_CTX):
            reason = "brand provenance"
        elif has_token(ctx, DATAVIZ_CTX):
            reason = "data-viz scale"
        else:
            reason = None
        grads.append((reason, purple))
    for m in re.finditer(r"background-clip\s*:\s*text", low):
        ctx, _, body = context(low, spans, m.start())
        if exempt_comment(raw_low, m.start(), "gradient") \
                or re.search(r"var\(--(brand|logo|identity)", body) \
                or has_token(ctx, BRAND_CTX):
            grads.append(("brand provenance", True))
        else:
            grads.append((None, True))
    bad_grads = [p for reason, p in grads if reason is None]
    if bad_grads:
        add("slop.gradient", "REFLEX",
            "purple/blue gradient or gradient text — derive colour from subject or record why"
            if any(bad_grads) else
            "gradient decoration — record what it means or remove")
    elif grads:
        add("slop.gradient", "INFO",
            f"gradient exempt ({', '.join(sorted({r for r, _ in grads}))}) — functional/brand/data colour, not decoration",
            count=False)
    # glass (overlay over moving content exempt; glass nav is not)
    glass = []
    for m in re.finditer(r"backdrop-filter\s*:\s*(?!none\b)", low):
        ctx, _, _ = context(low, spans, m.start())
        glass.append(bool(exempt_comment(raw_low, m.start(), "glass")
                          or has_token(ctx, GLASS_EXEMPT)))
    if glass and not all(glass):
        add("slop.glass", "REFLEX", "glassmorphism/backdrop blur — solid surface unless overlay over moving content")
    elif glass:
        add("slop.glass", "INFO",
            "glass exempt (overlay over moving content) — backdrop blur on a transient overlay, not a glass surface default",
            count=False)
    # radius (functional pills/circles excluded from the scale)
    radii, raw_radii, functional = set(), set(), 0
    for m in re.finditer(r"border-radius\s*:\s*([^;}]+)", low):
        ctx, _, body = context(low, spans, m.start())
        square = bool(re.search(r"aspect-ratio\s*:\s*1(\s*/\s*1)?\b", body))
        wh = {k: re.search(rf"(?<![-\w]){k}\s*:\s*([\d.]+)px", body)
              for k in ("width", "height")}
        square = square or bool(wh["width"] and wh["height"]
                                and wh["width"].group(1)
                                == wh["height"].group(1))
        pill = square or has_token(ctx, PILL_CTX) \
            or exempt_comment(raw_low, m.start(), "radius")
        for n, unit in re.findall(r"([\d.]+)(px|rem|em)\b", m.group(1)):
            v = int(round(float(n) * (16 if unit in ("rem", "em") else 1)))
            if v >= 999 or pill:  # 999 pill = functional status/chip
                functional += 1
                if v < 999:
                    raw_radii.add(v)
                continue
            radii.add(v)
            raw_radii.add(v)
    if len(radii) > 4 or max(radii or [0]) >= 28:
        add("slop.radius", "REFLEX", f"radius sprawl {sorted(radii)} — one shape scale (controls/cards/media differ deliberately)")
    elif functional and (len(raw_radii) > 4
                         or max(raw_radii or [0]) >= 28):
        add("slop.radius", "INFO",
            f"radius exempt (functional pills/circles excluded) — remaining shape scale {sorted(radii)}",
            count=False)
    # glow (active/focus ring, thematic exempt)
    glows = []
    for m in re.finditer(r"box-shadow\s*:\s*([^;}]+)", low):
        layers, depth, cur = [], 0, ""
        for ch in m.group(1):
            depth += (ch == "(") - (ch == ")")
            if ch == "," and depth == 0:
                layers.append(cur)
                cur = ""
            else:
                cur += ch
        layers.append(cur)
        if not any(glow_layer(layer) for layer in layers):
            continue
        ctx, _, _ = context(low, spans, m.start())
        if exempt_comment(raw_low, m.start(), "glow"):
            glows.append("documented exemption")
        elif has_token(ctx, ACTIVE_CTX):
            glows.append("active/focus ring")
        elif has_token(ctx, THEMATIC_CTX):
            glows.append("thematic")
        else:
            glows.append(None)
    if glows and any(r is None for r in glows):
        add("slop.glow", "REFLEX", "large soft/glow shadow — elevation is a scale, glow must mean something")
    elif glows:
        add("slop.glow", "INFO",
            f"glow exempt ({', '.join(sorted(set(glows)))}) — state/thematic light, not ambient decoration",
            count=False)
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
    # (INFO exemptions never count toward the cluster)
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
    exempt = check([base / "exempt.html"])
    # specimen fixture is read as if it lived in gallery/ (path-scoped rule)
    specimen = findings_for(Path("gallery/specimen.html"),
                            (base / "specimen.html").read_text(errors="ignore"))
    sev = lambda fnd, rule: {f["severity"] for f in fnd
                             if f["rule"] == rule}
    # TP preserved: every exempted class still reflexes when unchosen
    tp = all(sev(slop, r) == {"REFLEX"} for r in
             ("slop.gradient", "slop.glass", "slop.radius", "slop.glow"))
    # exemptions: INFO only, no reflex/floor, no cluster contribution
    ex = all(sev(exempt, r) == {"INFO"} for r in
             ("slop.gradient", "slop.glass", "slop.radius", "slop.glow")) \
        and not any(f["severity"] in ("REFLEX", "FLOOR")
                    for f in exempt)
    # one non-exempt occurrence poisons the exemption (mixed file)
    mixed = findings_for(Path("mixed.html"), """<style>
.nav{backdrop-filter:blur(12px)}.modal{backdrop-filter:blur(8px)}
.hero{background:linear-gradient(135deg,#7c3aed,#2563eb)}
.scrim{background:linear-gradient(to top,rgba(0,0,0,.7),transparent)}
.card{box-shadow:0 24px 60px #000}.tab[aria-selected="true"]{box-shadow:0 0 24px #7c3aed}
.a{border-radius:6px}.b{border-radius:10px}.c{border-radius:14px}
.d{border-radius:18px}.e{border-radius:22px}.chip{border-radius:32px}
</style><p>Plain copy.</p>""")
    mx = all(sev(mixed, r) == {"REFLEX"} for r in
             ("slop.gradient", "slop.glass", "slop.radius", "slop.glow"))
    # documented per-occurrence exemption + focus ring is not a glow
    doc = findings_for(Path("doc.html"), """<style>
/* slop-exempt: glass overlay over moving video controls */
.bar{backdrop-filter:blur(10px)}
input:focus-visible{box-shadow:0 0 0 3px #7c3aed}
</style><p>Plain copy.</p>""")
    dc = sev(doc, "slop.glass") == {"INFO"} and not sev(doc, "slop.glow")
    ok = (any(f["severity"] == "FLOOR" for f in slop) and len(slop) >= 5
          and tp and ex and mx and dc
          and not clean and len(specimen) >= 3)
    print(f"slop fixtures: slop={len(slop)} findings ({sum(f['severity']=='FLOOR' for f in slop)} floor) clean={len(clean)} exempt={len(exempt)} info specimen={len(specimen)} tp={tp} exempt-ok={ex} mixed-reflex={mx} documented={dc} -> {'PASS' if ok else 'FAIL'}")
    for f in slop: print(" ", f["severity"], f["rule"], f["message"][:110])
    for f in exempt: print(" ", f["severity"], f["rule"], f["message"][:110])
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
