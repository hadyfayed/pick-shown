#!/usr/bin/env python3
"""Static design-QA gate (kit-original; plugin87 class, own code).

Folded from the plugin87/ux-ui-agent-skills survey (MIT v3.1.1,
references/uxui-adoption.md): the wins worth owning are deterministic
intent/taste signals a source scan can prove without a browser.
Rendered truth (contrast in states, real target boxes, overflow)
stays with tests/ axe+Playwright and tools/axe_perf.py — this checker
never claims it.

  FLOOR  destructive-intent hue: a delete / cancel-subscription /
         close-account control (EN+AR labels) filled with a saturated
         non-danger hue. Danger-red, neutral/grey fill, outline/text
         only all pass; plain "Cancel" is a safe action, not flagged.
  FLOOR  target size: interactive element with a statically explicit
         width/height (CSS, inline, Tailwind h-/w-/size-) under
         24px on either axis (WCAG 2.2 SC 2.5.8 minimum), after
         min-size and padding are accounted. Unknown size = silent.
         Visually-hidden elements (.visually-hidden/.sr-only/clip
         pattern — the label is the real target) are waived.
Generated dirs (dist/build/out/target/.next/.nuxt/coverage/.turbo/
.svelte-kit/.output/.cache) and *.min.js/*.min.css bundles under a
scanned root are skipped: build output is not source. Naming such a
dir/file explicitly as the target still scans it.
  REFLEX display scale: h1 under 2x body font-size is bold body
         text, not a display scale (clamp() judged at its max).
         Email .ts/.js builders/templates are excluded: mail
         clients cap type sizes, so their h1/body pair is not a
         page display scale and must not contaminate one.
  REFLEX spacer frame: empty spacer-named element (or empty
         fixed-height div) doing layout's job — use gap/margin/
         padding on the parent (divikwu structural-lint class,
         own code; references/artcraft-repos-adoption.md).
  REFLEX elevation sprawl: >3 distinct box-shadow values in one
         file (CSS/inline, JS boxShadow, Tailwind shadow-*;
         duplicates normalised, var(--shadow-*) tokens counted
         once each) — elevation is a scale, not per-card taste.
         Counted per file: three steps in each of two files is a
         shared scale, not six steps of sprawl.
  REFLEX loading dimming: loading/busy state borrowing disabled
         dimming (opacity <0.9 tied to loading/aria-busy). Loading
         keeps full strength + spinner/label; disabled:opacity-*
         alone is normal disabled styling and passes.
  FLOOR  emoji icon: emoji inside an interactive element or
         icon-named element — icons are SVG, never emoji (Setproduct
         design-to-code class, own code;
         references/setproduct-adoption.md). Editorial emoji in
         body copy is not flagged.
  REFLEX raster/icon-font icon: <img> icon or fa-/material-icons
         class — inline SVG from the project icon set instead.
  FLOOR  screenshot background: reference/screenshot/mockup image
         used as page background or hero <img> — dominant asset
         must be real DOM or an authorised image, never the
         reference pasted in. Product screenshots labelled as
         media (alt/caption says screenshot) pass.
  REFLEX forced heading break: <br> inside h1/h2 hides a font-plan
         wrap mismatch — fix family/size/measure, not the break.

Colours resolve through CSS variables defined in the scanned set,
hex/rgb/hsl/named values, and Tailwind palette utilities. An
unresolvable var() is silent unless its name says danger/destructive
(pass) — static scan, no guessing. Escape per element/line:
design-qa-allow: <reason> (reason required).

Usage: design_qa_check.py TARGET... [--json] | --fixtures | --help
Exit 0 no floor, 1 floor findings, 2 usage/not found.
"""
import colorsys
import json
import re
import sys
import tempfile
from pathlib import Path

EXTS = {".html", ".htm", ".tsx", ".jsx", ".ts", ".js", ".vue",
        ".svelte", ".css", ".scss"}
# Generated/build output is not source: scanning dist/ bundles floors
# minified code nobody authored (issue #57). Aligned with
# frontend-lint SKIP_DIRS, plus framework output dirs.
SKIP = {".git", "node_modules", "vendor", "__pycache__",
        "dist", "build", "out", "target", ".next", ".nuxt",
        "coverage", ".turbo", ".svelte-kit", ".output", ".cache"}
DESTRUCTIVE = re.compile(
    r"(?i)\b(delete|remove|destroy|erase|wipe|revoke|terminate|"
    r"cancel\s+(subscription|plan|membership|account)|"
    r"close\s+(my\s+)?account|deactivate\s+account)\b"
    r"|حذف|إلغاء\s+(الاشتراك|الخطة|الحساب)|إغلاق\s+الحساب|مسح\s+نهائي")
TAILWIND_HUE = {  # palette family -> (hue, saturated?)
    "red": (0, True), "rose": (350, True), "orange": (25, True),
    "amber": (40, True), "yellow": (50, True), "lime": (85, True),
    "green": (140, True), "emerald": (160, True), "teal": (175, True),
    "cyan": (190, True), "sky": (200, True), "blue": (220, True),
    "indigo": (240, True), "violet": (265, True), "purple": (275, True),
    "fuchsia": (300, True), "pink": (330, True),
    "gray": (0, False), "grey": (0, False), "slate": (0, False),
    "zinc": (0, False), "neutral": (0, False), "stone": (0, False),
    "black": (0, False), "white": (0, False)}
NAMED = {"red": (255, 0, 0), "crimson": (220, 20, 60),
         "darkred": (139, 0, 0), "firebrick": (178, 34, 34),
         "blue": (0, 0, 255), "navy": (0, 0, 128),
         "green": (0, 128, 0), "teal": (0, 128, 128),
         "purple": (128, 0, 128), "indigo": (75, 0, 130),
         "orange": (255, 165, 0), "black": (0, 0, 0),
         "white": (255, 255, 255), "gray": (128, 128, 128),
         "grey": (128, 128, 128), "transparent": None}
TEXT_PX = {"xs": 12, "sm": 14, "base": 16, "lg": 18, "xl": 20,
           "2xl": 24, "3xl": 30, "4xl": 36, "5xl": 48, "6xl": 60,
           "7xl": 72, "8xl": 96, "9xl": 128}


def collect(targets):
    files = []
    for t in targets:
        p = Path(t).expanduser()
        if p.is_dir():
            for f in sorted(p.rglob("*")):
                # Skip generated dirs BELOW the target; a target that
                # is itself dist/ was named explicitly, so scan it.
                rel_parts = f.relative_to(p).parts[:-1]
                if f.is_file() and f.suffix.lower() in EXTS \
                        and not (set(rel_parts) & SKIP) \
                        and not f.name.lower().endswith(
                            (".min.js", ".min.css")):
                    files.append(f)
        elif p.is_file():
            files.append(p)
        else:
            return None
    return files


def parse_decls(body):
    out = {}
    for part in body.split(";"):
        if ":" in part:
            k, v = part.split(":", 1)
            out[k.strip().lower()] = v.strip()
    return out


def css_rules(text):
    """(selector, decls) pairs; inner rules of @media included."""
    text = re.sub(r"/\*.*?\*/", "", text, flags=re.S)
    return [(s.strip(), parse_decls(b)) for s, b in
            re.findall(r"([^{}]+)\{([^{}]*)\}", text)]


class Style:
    """Merged static style model over the scanned file set."""

    def __init__(self, files):
        self.vars, self.classes, self.elements = {}, {}, {}
        self.rules = []  # (selector, decls, file) for state rules
        for f in files:
            text = f.read_text(errors="ignore")
            css = text if f.suffix.lower() in (".css", ".scss") else \
                "\n".join(re.findall(r"<style[^>]*>(.*?)</style>",
                                     text, re.S | re.I))
            for sel, decls in css_rules(css):
                self.rules.append((sel, decls, f))
                for k, v in decls.items():
                    if k.startswith("--"):
                        self.vars[k] = v
                for one in sel.split(","):
                    one = one.strip()
                    m = re.fullmatch(r"\.([\w-]+)", one)
                    if m:
                        self.classes.setdefault(m.group(1), {}).update(decls)
                    elif re.fullmatch(r"[a-z][\w-]*", one):
                        self.elements.setdefault(one, {}).update(decls)

    def resolve(self, value, depth=0):
        if value is None or depth > 5:
            return value
        m = re.search(r"var\(\s*(--[\w-]+)\s*(?:,([^)]*))?\)", value)
        if not m:
            return value
        sub = self.vars.get(m.group(1), (m.group(2) or "").strip())
        return self.resolve(value[:m.start()] + sub + value[m.end():],
                            depth + 1)


def colour_hue(value, style):
    """(hue_deg, saturated) or None when unresolvable/transparent."""
    if not value:
        return None
    if re.search(r"danger|destructive|error", value, re.I):
        return (0, True)
    v = style.resolve(value).strip().lower()
    v = re.sub(r"!important$", "", v).strip()
    m = re.search(r"#([0-9a-f]{3,8})\b", v)
    rgb = None
    if m:
        h = m.group(1)
        if len(h) in (3, 4):
            h = "".join(c * 2 for c in h[:3])
        rgb = tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))
    else:
        m = re.search(r"rgba?\(([^)]*)\)", v)
        if m:
            parts = [p.strip().rstrip("%") for p in
                     re.split(r"[\s,/]+", m.group(1)) if p.strip()]
            try:
                rgb = tuple(float(p) * (2.55 if "%" in m.group(1)
                                         else 1) for p in parts[:3])
            except ValueError:
                return None
        else:
            m = re.search(r"hsla?\(([^)]*)\)", v)
            if m:
                parts = re.split(r"[\s,/]+", m.group(1).strip())
                try:
                    hue = float(parts[0].replace("deg", "")) % 360
                    sat = float(parts[1].rstrip("%")) / 100
                    return (hue, sat >= 0.35)
                except (ValueError, IndexError):
                    return None
            for name, val in NAMED.items():
                if re.search(rf"\b{name}\b", v):
                    rgb = val
                    break
    if rgb is None:
        return None
    hue, _light, sat = colorsys.rgb_to_hls(*(c / 255 for c in rgb))
    return (hue * 360, sat >= 0.35)


def is_danger(hue_sat):
    hue, sat = hue_sat
    return sat and (hue <= 15 or hue >= 345)


def px(value, style):
    """Static px for a CSS length, clamp() at max; None if dynamic."""
    if not value:
        return None
    v = style.resolve(value).strip().lower()
    if "clamp(" in v:
        inner = v[v.index("clamp(") + 6:]
        args = [a for a in inner.split(",")]
        return px(args[-1].rstrip(") "), style) if args else None
    m = re.fullmatch(r"([\d.]+)(px|rem|em|pt)?", v)
    if not m:
        return None
    n = float(m.group(1))
    return n * {"px": 1, "rem": 16, "em": 16, "pt": 4 / 3,
                None: 1}[m.group(2)]


def tw_size(cls, prefix):
    """Tailwind spacing utility -> px (h-4=16, h-[18px], size-6)."""
    m = re.search(rf"(?:^|\s){prefix}-(\d+(?:\.\d+)?)(?:\s|$)", cls)
    if m:
        return float(m.group(1)) * 4
    m = re.search(rf"{prefix}-\[([\d.]+)px\]", cls)
    return float(m.group(1)) if m else None


def decls_for(tag, cls, inline, style):
    out = dict(style.elements.get(tag, {}))
    for c in cls.split():
        out.update(style.classes.get(c, {}))
    out.update(parse_decls(inline))
    return out


def fill_hue(cls, decls, style):
    for c in cls.split():
        m = re.fullmatch(r"bg-([a-z]+)(?:-\d+)?(?:/\d+)?", c)
        if m and m.group(1) in TAILWIND_HUE:
            return TAILWIND_HUE[m.group(1)]
        m = re.fullmatch(r"bg-\[(#[0-9a-fA-F]{3,8})\]", c)
        if m:
            return colour_hue(m.group(1), style)
        if re.search(r"bg-(danger|destructive|error)", c):
            return (0, True)
    for key in ("background-color", "background"):
        if key in decls:
            return colour_hue(decls[key], style)
    return None


def target_dims(cls, decls, style):
    dims = {}
    for axis, keys, tw in (("width", ("width", "min-width"), ("w", "size", "min-w")),
                           ("height", ("height", "min-height"), ("h", "size", "min-h"))):
        vals = [px(decls[k], style) for k in keys if k in decls]
        vals += [tw_size(cls, p) for p in tw]
        vals = [v for v in vals if v is not None]
        if vals:
            dims[axis] = max(vals)  # min-size wins over a small base
    pad = {"width": 0, "height": 0}
    for key, axis in (("padding-inline", "width"),
                      ("padding-block", "height")):
        if key in decls:
            pad[axis] = 2 * (px(decls[key].split()[0], style) or 0)
    if "padding" in decls:
        parts = [px(p, style) or 0 for p in decls["padding"].split()]
        if parts:
            pad["height"] = 2 * parts[0]
            pad["width"] = 2 * (parts[1] if len(parts) > 1 else parts[0])
    for tw, axis in (("px", "width"), ("py", "height"), ("p", None)):
        v = tw_size(cls, tw)
        if v is not None:
            if axis:
                pad[axis] = max(pad[axis], 2 * v)
            else:
                pad["width"] = max(pad["width"], 2 * v)
                pad["height"] = max(pad["height"], 2 * v)
    return {a: v + pad[a] for a, v in dims.items()}


TAG_RE = re.compile(
    r"<(button|a|input|select|textarea)\b([^>]*)>(.*?)</\1\s*>"
    r"|<(input)\b([^>]*?)/?>", re.S | re.I)


def attr(attrs, name):
    m = re.search(rf"""{name}\s*=\s*(?:"([^"]*)"|'([^']*)'|\{{([^}}]*)\}})""",
                  attrs, re.I)
    return next((g for g in m.groups() if g is not None), "") if m else ""


def allowed(text):
    """design-qa-allow: <reason> with the reason on the SAME line.

    A bare marker whose "reason" is the next line of code, or a
    placeholder reason, suppresses nothing."""
    for m in re.finditer(r"design-qa-allow:[ \t]*(\S[^\n\r]*)",
                         text):
        reason = re.sub(r"(-->|\*/|\}\s*)$", "",
                        m.group(1)).strip()
        if len(reason) >= 8 and not re.search(
                r"PLACEHOLDER|\{\{|\b(TODO|TBD)\b", reason, re.I):
            return True
    return False


def allowed_at(text, pos):
    """Per-line escape: allow on the finding's line or the line
    immediately above it — never file-wide, never 200 chars of
    unrelated markup away."""
    start = text.rfind("\n", 0, pos) + 1
    end = text.find("\n", pos)
    line = text[start:end if end != -1 else len(text)]
    if allowed(line):
        return True
    prev_end = start - 1
    if prev_end <= 0:
        return False
    prev_start = text.rfind("\n", 0, prev_end) + 1
    return allowed(text[prev_start:prev_end])


VISUALLY_HIDDEN_CLASSES = {"visually-hidden", "visuallyhidden",
                           "sr-only", "screen-reader-only",
                           "a11y-hidden"}


def visually_hidden(cls, decls):
    """Standard visually-hidden pattern (1px clipped input operated
    through its label/button): the rendered label is the target, so
    static 1px width/height is not a hit-area failure (issue #57)."""
    if set(cls.split()) & VISUALLY_HIDDEN_CLASSES:
        return True
    clip = (decls.get("clip", "") + " "
            + decls.get("clip-path", "")).lower()
    return bool(re.search(
        r"rect\(\s*0(px)?[\s,]+0(px)?[\s,]+0(px)?[\s,]+0(px)?\s*\)"
        r"|inset\(\s*(50%|100%)\s*\)", clip))


def check_markup(f, text, style, out):
    for m in TAG_RE.finditer(text):
        tag = (m.group(1) or m.group(4)).lower()
        attrs = m.group(2) or m.group(5) or ""
        inner = re.sub(r"<[^>]+>", " ", m.group(3) or "")
        if allowed(attrs) or allowed_at(text, m.start()):
            continue
        cls = attr(attrs, "class") or attr(attrs, "className")
        decls = decls_for(tag, cls, attr(attrs, "style"), style)
        label = " ".join((attr(attrs, "aria-label") or inner).split())
        if tag == "input":
            label = label or attr(attrs, "value")
            if attr(attrs, "type").lower() in ("hidden", "checkbox",
                                                "radio"):
                continue
        line = text[:m.start()].count("\n") + 1
        if DESTRUCTIVE.search(label):
            hue = fill_hue(cls, decls, style)
            if hue and hue[1] and not is_danger(hue):
                out.append(("FLOOR", "design-qa.destructive-hue",
                            f"{f.name}:{line} destructive control "
                            f"{label[:40]!r} filled saturated non-danger "
                            f"hue {hue[0]:.0f}deg — danger variant or "
                            "neutral/outline", str(f)))
        for axis, v in ({} if visually_hidden(cls, decls) else
                        target_dims(cls, decls, style)).items():
            if v < 24:
                out.append(("FLOOR", "design-qa.target-size",
                            f"{f.name}:{line} <{tag}> {axis} {v:g}px "
                            "statically under 24px target minimum "
                            "(WCAG 2.5.8)", str(f)))
        busy = re.search(r"aria-busy|loading|isLoading|busy", attrs, re.I)
        dim = re.search(r"(?:^|\s)opacity-(\d+)\b", cls)
        try:
            inline_op = float(decls.get("opacity", "").rstrip("%"))
            if decls.get("opacity", "").endswith("%"):
                inline_op /= 100
        except ValueError:
            inline_op = None
        if busy and ((dim and int(dim.group(1)) < 90) or
                     (inline_op is not None and inline_op < 0.9)):
            out.append(("REFLEX", "design-qa.loading-dimming",
                        f"{f.name}:{line} loading/busy state borrows "
                        "disabled dimming — keep full strength, swap "
                        "in spinner/label", str(f)))


def check_css_states(style, out, css_only=False):
    for sel, decls, f in style.rules:
        if allowed(sel):
            continue
        if "opacity" in decls:
            try:
                op = float(style.resolve(decls["opacity"]).strip()
                           .rstrip("%"))
                if style.resolve(decls["opacity"]).strip().endswith("%"):
                    op /= 100
            except ValueError:
                op = None
            if op is not None and op < 0.9 and re.search(
                    r"loading|aria-busy|is-busy|\.busy\b", sel, re.I):
                out.append(("REFLEX", "design-qa.loading-dimming",
                            f"{f.name} selector {sel[:60]!r} dims loading "
                            f"state to opacity {op:g} — disabled dimming "
                            "borrowed", str(f)))
        # interactive-looking CSS-only target (no markup scanned;
        # with markup the element check already covers it)
        if css_only and re.search(
                r"(^|[\s>+~.])(button|btn|icon-btn)\b|\[role=.?button",
                sel) and not re.search(r":(hover|focus|active)", sel) \
                and not visually_hidden(
                    " ".join(re.findall(r"\.([\w-]+)", sel)), decls):
            for axis in ("width", "height"):
                v = px(decls.get(axis, ""), style)
                if v is not None and v < 24 and \
                        (px(decls.get(f"min-{axis}", ""), style) or 0) < 24:
                    out.append(("FLOOR", "design-qa.target-size",
                                f"{f.name} selector {sel[:60]!r} {axis} "
                                f"{v:g}px under 24px target minimum",
                                str(f)))


def font_px(tag, files, style):
    """Explicit font-size for tag: CSS rule, inline, or Tailwind text-*."""
    v = px(style.elements.get(tag, {}).get("font-size", ""), style)
    if v:
        return v
    for f in files:
        text = f.read_text(errors="ignore")
        m = re.search(rf"<{tag}\b([^>]*)>", text, re.I)
        if not m:
            continue
        attrs = m.group(1)
        cls = attr(attrs, "class") or attr(attrs, "className")
        decls = decls_for(tag, cls, attr(attrs, "style"), style)
        v = px(decls.get("font-size", ""), style)
        if v:
            return v
        m2 = re.search(r"(?:^|\s)text-(xs|sm|base|lg|xl|\dxl)\b", cls)
        if m2:
            return TEXT_PX[m2.group(1)]
        m2 = re.search(r"text-\[([\d.]+)px\]", cls)
        if m2:
            return float(m2.group(1))
    return None


EMAIL_SEGMENT = re.compile(
    r"(?i)^(e-?mails?|mailer|mail-templates?|transactional)"
    r"([-_.]|$)|([-_])(e-?mails?|mailer)([-_.]|$)")
EMAIL_CONTENT = re.compile(
    r"@react-email|react-email|build\w*email|emailhtml|"
    r"emailtemplate|renderemail", re.I)


def is_email_builder(f):
    """Email .ts/.js builder/template: path segment (emails/,
    welcome-email.ts, mailer.ts) or builder markers in content
    (react-email, buildWelcomeEmail, welcomeEmailHtml). A plain
    sendEmail API route is not a template and stays scanned."""
    if f.suffix.lower() not in (".ts", ".tsx", ".js", ".jsx",
                                 ".mjs", ".cjs"):
        return False
    if any(EMAIL_SEGMENT.search(part) for part in f.parts):
        return True
    return bool(EMAIL_CONTENT.search(f.read_text(errors="ignore")))


def check_display(files, style, out):
    has_h1 = any(re.search(r"<h1\b", f.read_text(errors="ignore"), re.I)
                 or "h1" in style.elements for f in files)
    if not has_h1:
        return
    h1 = font_px("h1", files, style)
    if not h1:
        return  # browser default 2em is exactly 2x — not a finding
    body = font_px("body", files, style) or 16
    if h1 / body < 2:
        out.append(("REFLEX", "design-qa.display-scale",
                    f"h1 {h1:g}px vs body {body:g}px = {h1/body:.2f}x "
                    "under 2x — display type is bold body text, not a "
                    "display scale", str(files[0])))


SPACER = re.compile(
    r"<(div|span)\b[^>]*(?:class|id)\s*=\s*[\"'][^\"']*"
    r"\bspacer(?:-frame)?\b[^\"']*[\"'][^>]*>\s*</\1>"
    r"|<(div)\b[^>]*class\s*=\s*[\"'][^\"']*\bh-\d+\b[^\"']*[\"']"
    r"[^>]*>\s*</\2>", re.I)
SHADOW = re.compile(r"box-shadow\s*:\s*([^;}]+)", re.I)
SHADOW_JS = re.compile(r"boxShadow\s*:\s*(['\"`])([^'\"`]+)\1")
TW_SHADOW = re.compile(
    r"(?<![\w-])(?:[a-z][\w-]*:)*shadow-"
    r"(sm|md|lg|xl|2xl|inner|\[[^\]]+\])(?![\w-])")
CLASS_ATTR = re.compile(
    r"""class(?:Name)?\s*=\s*(?:"([^"]*)"|'([^']*)')""")


def blank_comments(text):
    """Blank /* */ and <!-- --> in place (offsets preserved) so a
    shadow mentioned in a comment is not counted as shipped."""
    def blank(m):
        return "".join("\n" if c == "\n" else " " for c in m.group(0))
    return re.sub(r"/\*.*?\*/|<!--.*?-->", blank, text, flags=re.S)


def normalize_shadow(value):
    """One elevation step, one key: 0px=0, .08=0.08, spacing and
    rgb()/rgba() syntax, short hex expanded. A multi-layer shadow
    stays one value; var(--shadow-x) is its token name."""
    v = " ".join(value.strip().lower().split())
    v = re.sub(r"!important$", "", v).strip()
    v = re.sub(r"\s*,\s*", ",", v)
    v = re.sub(r"\b0(?:px|rem|em)\b", "0", v)
    v = re.sub(r"(?<![\d.])\.(\d)", r"0.\1", v)

    def rgb(m):
        parts = [p for p in re.split(r"[\s,/]+", m.group(1)) if p]
        name = "rgba" if len(parts) > 3 else "rgb"
        return f"{name}({','.join(parts)})"
    v = re.sub(r"rgba?\(([^)]*)\)", rgb, v)

    def hex_expand(m):
        h = m.group(1)
        if len(h) in (3, 4):
            h = "".join(c * 2 for c in h)
        return "#" + h
    return re.sub(r"#([0-9a-f]{3,8})\b", hex_expand, v)


def file_shadows(f, text):
    """Distinct elevation steps declared in one file."""
    blanked = blank_comments(text)
    vals = set()
    for m in SHADOW.finditer(blanked):
        if allowed_at(text, m.start()):
            continue
        v = normalize_shadow(m.group(1))
        if v not in ("none", "inherit", "initial", "unset"):
            vals.add(v)
    for m in SHADOW_JS.finditer(blanked):
        if "${" in m.group(2) or allowed_at(text, m.start()):
            continue
        v = normalize_shadow(m.group(2))
        if v not in ("none", "inherit", "initial", "unset"):
            vals.add(v)
    for m in CLASS_ATTR.finditer(blanked):
        for tw in TW_SHADOW.finditer(m.group(1) or m.group(2) or ""):
            step = tw.group(1)
            vals.add("shadow-" + (normalize_shadow(
                step[1:-1].replace("_", " "))
                if step.startswith("[") else step))
    return vals
EMOJI = re.compile(
    "[\U0001F300-\U0001FAFF\u2600-\u27BF\uFE0F]")
ICON_CTX = re.compile(
    r"<(button|a)\b[^>]*>(.*?)</\1>"
    r"|<(\w+)\b[^>]*(?:class|id)\s*=\s*[\"'][^\"']*\bicon\b[^\"']*[\"']"
    r"[^>]*>(.*?)</\3>", re.I | re.S)
RASTER_ICON = re.compile(
    r"<img\b[^>]*(?:class|id|src)\s*=\s*[\"'][^\"']*\bicon\b[^\"']*[\"']"
    r"[^>]*>|<(?:i|span)\b[^>]*class\s*=\s*[\"'][^\"']*"
    r"\b(?:fa-[\w-]+|material-icons|glyphicon)\b[^\"']*[\"']", re.I)
SHOT_BG = re.compile(
    r"background(?:-image)?\s*:[^;}]*url\([^)]*"
    r"(?:screenshot|reference|mockup|design-image)[^)]*\)"
    r"|<img\b[^>]*src\s*=\s*[\"'][^\"']*"
    r"(?:screenshot|reference|mockup)[^\"']*[\"'][^>]*>", re.I)
HEADING_BR = re.compile(r"<h[12]\b[^>]*>.*?<br\b", re.I | re.S)


def check_structure(files, out):
    for f in files:
        text = f.read_text(errors="ignore")
        if any(not allowed_at(text, m.start())
               for m in SPACER.finditer(text)):
            out.append(("REFLEX", "design-qa.spacer-frame",
                        "empty spacer element doing layout — use gap/"
                        "margin/padding on the parent", str(f)))
        shadows = file_shadows(f, text)
        if len(shadows) > 3:
            out.append(("REFLEX", "design-qa.elevation-sprawl",
                        f"{f.name}: {len(shadows)} distinct box-shadow "
                        "values in one file — elevation is a scale "
                        "(<=3 steps), not per-card taste: "
                        + "; ".join(sorted(shadows)[:6]), str(f)))
        for m in ICON_CTX.finditer(text):
            if allowed_at(text, m.start()):
                continue
            inner = re.sub(r"<[^>]+>", " ", m.group(2) or m.group(4)
                           or "")
            if EMOJI.search(inner):
                out.append(("FLOOR", "design-qa.emoji-icon",
                            "emoji used as icon in interactive/icon "
                            "element — inline SVG from the project "
                            "icon set, never emoji", str(f)))
                break
        if any(not allowed_at(text, m.start())
               for m in RASTER_ICON.finditer(text)):
            out.append(("REFLEX", "design-qa.raster-icon",
                        "raster or icon-font icon — inline SVG from "
                        "the project icon set instead", str(f)))
        for m in SHOT_BG.finditer(text):
            if allowed_at(text, m.start()):
                continue
            if re.search(r"alt\s*=\s*[\"'][^\"']*screenshot",
                         m.group(0), re.I):
                continue  # labelled product media, not a fake page
            out.append(("FLOOR", "design-qa.screenshot-background",
                        "reference/screenshot image as background or "
                        "hero — dominant asset must be real DOM or "
                        "authorised media, never the reference "
                        "pasted in", str(f)))
            break
        if any(not allowed_at(text, m.start())
               for m in HEADING_BR.finditer(text)):
            out.append(("REFLEX", "design-qa.forced-break",
                        "<br> inside h1/h2 — forced break hides a "
                        "font-plan wrap mismatch; fix family/size/"
                        "measure", str(f)))


def check(files):
    style = Style(files)
    out = []
    for f in files:
        if f.suffix.lower() not in (".css", ".scss"):
            check_markup(f, f.read_text(errors="ignore"), style, out)
    check_css_states(style, out, css_only=not any(
        f.suffix.lower() not in ('.css', '.scss') for f in files))
    if files:
        # display scale judges pages, not mail: email builders get
        # their own Style so their h1/body cannot contaminate a page
        display_files = [f for f in files if not is_email_builder(f)]
        if display_files:
            check_display(display_files, Style(display_files), out)
        check_structure(files, out)
    seen, dedup = set(), []
    for item in out:
        if item not in seen:
            seen.add(item)
            dedup.append(item)
    return dedup


GOOD = """<style>
:root{--danger:#c81e1e;--ink:#111}
body{font-size:16px} h1{font-size:clamp(32px,6vw,56px)}
.btn{min-height:40px;padding:8px 16px}
.danger{background:var(--danger);color:#fff}
.ghost{background:transparent;color:#c81e1e}
.icon{width:32px;height:32px}
.is-loading{cursor:progress}
.card{box-shadow:0 1px 2px rgba(0,0,0,.08)}
.modal{box-shadow:0 8px 24px rgba(0,0,0,.16)}
</style>
<h1>Account</h1><p>Body copy.</p>
<button class="btn danger">Delete account</button>
<button class="btn ghost">Cancel subscription</button>
<button class="btn" style="background:#2563eb;color:#fff">Cancel</button>
<button class="icon" aria-label="Close">x</button>
<button class="btn is-loading" aria-busy="true">Saving…</button>
<button class="btn disabled:opacity-50" disabled>Save</button>
"""
BAD = """<style>
body{font-size:14px} h1{font-size:24px}
.icon-btn{width:16px;height:16px}
.is-loading{opacity:.5}
.a{box-shadow:0 1px 2px #0003}.b{box-shadow:0 2px 4px #0003}
.c{box-shadow:0 4px 8px #0003}.d{box-shadow:0 8px 16px #0003}
</style>
<h1>Dashboard</h1>
<button style="background:#2563eb;color:#fff;min-height:40px">Delete account</button>
<button class="bg-indigo-600" style="min-height:40px">Cancel subscription</button>
<button class="icon-btn" aria-label="Close">x</button>
<button aria-busy="true" class="opacity-50">Saving</button>
<div class="spacer"></div><div class="h-8"></div>
<button>🚀 Launch</button><span class="icon">⭐</span>
<img class="icon" src="check.png" alt="">
<i class="fa-solid fa-check"></i>
<section style="background-image:url(reference-screenshot.png)">
<h2>Two<br>lines</h2></section>
<p>Editorial emoji in body copy 🎉 is not an icon.</p>
"""


def fixtures():
    cases = []
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        (root / "good.html").write_text(GOOD)
        (root / "bad.html").write_text(BAD)
        (root / "ar.html").write_text(
            '<button style="background:#16a34a;min-height:40px">'
            "حذف الحساب</button>")
        good = check([root / "good.html"])
        bad = check([root / "bad.html"])
        ar = check([root / "ar.html"])
        rules = {r for _, r, _, _ in bad}
        cases.append(("good page clean (danger/outline/cancel/spinner)",
                      good == []))
        cases.append(("bad: destructive blue+indigo floored",
                      sum(r == "design-qa.destructive-hue"
                          for _, r, _, _ in bad) == 2))
        cases.append(("bad: 16px target floored",
                      "design-qa.target-size" in rules))
        cases.append(("bad: h1 24/14 display-scale reflex",
                      any(s == "REFLEX" and r == "design-qa.display-scale"
                          for s, r, _, _ in bad)))
        cases.append(("bad: loading dimming reflex (css + aria-busy)",
                      sum(r == "design-qa.loading-dimming"
                          for _, r, _, _ in bad) >= 2))
        cases.append(("bad: spacer frame reflex",
                      "design-qa.spacer-frame" in rules))
        cases.append(("bad: 4 shadows elevation-sprawl reflex",
                      "design-qa.elevation-sprawl" in rules))
        cases.append(("bad: emoji icon floored",
                      "design-qa.emoji-icon" in rules))
        cases.append(("bad: raster/icon-font icon reflex",
                      "design-qa.raster-icon" in rules))
        cases.append(("bad: screenshot background floored",
                      "design-qa.screenshot-background" in rules))
        cases.append(("bad: forced heading break reflex",
                      "design-qa.forced-break" in rules))
        (root / "allow.html").write_text(
            "<!-- design-qa-allow: legacy spacer, removal tracked -->\n"
            '<div class="spacer"></div>\n'
            "<button>🚀 Launch</button>\n")
        allow = check([root / "allow.html"])
        cases.append(("allow suppresses its line only, not the file",
                      not any(r == "design-qa.spacer-frame"
                              for _, r, _, _ in allow)
                      and any(r == "design-qa.emoji-icon"
                              for _, r, _, _ in allow)))
        (root / "allow2.html").write_text(
            "<!-- design-qa-allow: -->\n"
            '<button style="background:#2563eb;min-height:40px">'
            "Delete account</button>\n")
        cases.append(("bare allow marker, reason is next line: no pass",
                      any(r == "design-qa.destructive-hue"
                          for _, r, _, _ in
                          check([root / "allow2.html"]))))
        (root / "allow3.html").write_text(
            '<div class="spacer"></div> '
            "<!-- design-qa-allow: legacy spacer, removal tracked -->\n"
            "<p>content</p>\n"
            '<div class="h-8"></div>\n')
        cases.append(("same-line allow covers spacer, later line not",
                      any(r == "design-qa.spacer-frame"
                          for _, r, _, _ in
                          check([root / "allow3.html"]))))
        cases.append(("arabic destructive green floored",
                      any(r == "design-qa.destructive-hue"
                          for _, r, _, _ in ar)))
        # elevation sprawl is per file: 3 steps in each of two
        # files is a shared scale, not 6 steps of sprawl
        for name, vals in (("elev-a.html", (1, 2, 4)),
                           ("elev-b.html", (3, 6, 12))):
            (root / name).write_text("<style>" + "".join(
                f".s{v}{{box-shadow:0 {v}px {v * 2}px #0003}}"
                for v in vals) + "</style><p>x</p>")
        cases.append(("elevation: 3+3 shadows across files, no sprawl",
                      not any(r == "design-qa.elevation-sprawl"
                              for _, r, _, _ in check(
                                  [root / "elev-a.html",
                                   root / "elev-b.html"]))))
        (root / "elev-c.html").write_text(
            "<style>.a{box-shadow:0 1px 2px #0003}"
            ".b{box-shadow:0 2px 4px #0003}"
            ".c{box-shadow:0 4px 8px #0003}"
            ".d{box-shadow:0 8px 16px #0003}</style><p>x</p>")
        sprawl = [x for x in check([root / "elev-a.html",
                                     root / "elev-c.html"])
                  if x[1] == "design-qa.elevation-sprawl"]
        cases.append(("elevation: 4 in one file sprawls, that file only",
                      len(sprawl) == 1
                      and sprawl[0][3].endswith("elev-c.html")))
        # duplicates normalised (0px=0, .08=0.08, spacing), a
        # var(--shadow-*) token counted once, comment not counted
        (root / "elev-d.html").write_text(
            "<style>.a{box-shadow:0 1px 2px rgba(0,0,0,.08)}"
            ".b{box-shadow:0px 1px 2px rgba(0, 0, 0, 0.08)}"
            ".c{box-shadow:var(--shadow-card)}"
            ".d{box-shadow:var(--shadow-card)}"
            ".e{box-shadow:0 8px 24px #0003}"
            "/* .f{box-shadow:0 99px 99px #000} */</style><p>x</p>")
        cases.append(("elevation: normalised dupes + var token = 3 steps",
                      not any(r == "design-qa.elevation-sprawl"
                              for _, r, _, _ in
                              check([root / "elev-d.html"]))))
        # JS boxShadow style objects count too (TP preserved)
        (root / "elev-e.tsx").write_text(
            "export const C=()=>(<div>"
            + "".join(f"<span style={{{{boxShadow:'0 {v}px {v}px #000'}}}}/>"
                      for v in (1, 2, 4, 8)) + "</div>)")
        cases.append(("elevation: 4 JS boxShadow values sprawl",
                      any(r == "design-qa.elevation-sprawl"
                          for _, r, _, _ in
                          check([root / "elev-e.tsx"]))))
        # display scale: email .ts builder excluded, page still judged
        (root / "emails").mkdir()
        (root / "emails" / "welcome.ts").write_text(
            "export const welcomeEmailHtml = `<style>"
            "body{font-size:16px}h1{font-size:24px}</style>"
            "<h1>Welcome</h1>`;")
        (root / "page.html").write_text(
            "<style>body{font-size:16px}h1{font-size:40px}</style>"
            "<h1>Page</h1>")
        (root / "small.html").write_text(
            "<style>body{font-size:16px}h1{font-size:24px}</style>"
            "<h1>Small</h1>")
        mail = root / "emails" / "welcome.ts"
        cases.append(("display: email builder alone, no display-scale",
                      not any(r == "design-qa.display-scale"
                              for _, r, _, _ in check([mail]))))
        cases.append(("display: email h1/body do not contaminate page",
                      not any(r == "design-qa.display-scale"
                              for _, r, _, _ in
                              check([mail, root / "page.html"]))))
        cases.append(("display: small page h1 still flagged beside email",
                      any(r == "design-qa.display-scale"
                          for _, r, _, _ in
                          check([mail, root / "small.html"]))))
        # issue #57: generated dirs + minified bundles are not source;
        # visually-hidden file input is not a 1px target
        app = root / "app"
        (app / "src").mkdir(parents=True)
        (app / "dist" / "assets").mkdir(parents=True)
        (app / ".next").mkdir()
        tiny = ('<style>.visually-hidden{width:1px;height:1px;'
                'clip:rect(0 0 0 0);position:absolute}'
                '.sr-only{width:1px;height:1px;'
                'clip-path:inset(50%)}</style>'
                '<label>Upload<input class="visually-hidden" '
                'type="file"></label>'
                '<input class="sr-only" type="file">'
                '<button style="width:12px;height:12px">x</button>')
        (app / "src" / "Compare.svelte").write_text(tiny)
        (app / "dist" / "assets" / "index-AbC123.js").write_text(
            '<button style="width:12px">bundled</button>')
        (app / ".next" / "chunk.js").write_text(
            '<button style="width:12px">bundled</button>')
        (app / "src" / "vendor.min.js").write_text(
            '<button style="width:12px">minified</button>')
        collected = collect([str(app)])
        cases.append(("collect skips dist/.next/*.min.js under root",
                      [f.name for f in collected]
                      == ["Compare.svelte"]))
        cases.append(("collect scans dist/ when named explicitly",
                      [f.name for f in collect([str(app / "dist")])]
                      == ["index-AbC123.js"]))
        src_findings = check(collected)
        cases.append(("visually-hidden/sr-only inputs waived, "
                      "real 12px button still floors",
                      sum(r == "design-qa.target-size"
                          for _, r, _, _ in src_findings) == 2))
    ok = True
    for name, passed in cases:
        print(("ok  " if passed else "FAIL"), name)
        if not passed:
            ok = False
    print(f"design_qa_check fixtures: "
          f"{sum(p for _, p in cases)}/{len(cases)}")
    return 0 if ok else 1


def main(argv):
    if "--help" in argv or "-h" in argv:
        print(__doc__)
        return 0
    if "--fixtures" in argv:
        return fixtures()
    targets = [a for a in argv if not a.startswith("--")]
    if not targets:
        print(__doc__)
        return 2
    files = collect(targets)
    if files is None:
        print("design_qa_check: target not found", file=sys.stderr)
        return 2
    findings = check(files)
    if "--json" in argv:
        print(json.dumps([{"severity": s, "rule": r, "message": m,
                           "file": f} for s, r, m, f in findings]))
    else:
        for sev, rule, msg, _f in findings:
            print(f"{sev} {rule} {msg}")
        floors = sum(s == "FLOOR" for s, *_ in findings)
        print(f"design_qa_check: {len(files)} file(s), {floors} floor, "
              f"{len(findings) - floors} reflex (static scan; rendered "
              "truth = axe/Playwright harness)")
    return 1 if any(s == "FLOOR" for s, *_ in findings) else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
