#!/usr/bin/env python3
"""RTL physical-utility ban checker (kit-original, stdlib only).

EN/AR parity rule: layout must use CSS logical properties / Tailwind
logical utilities (ms-/me-/ps-/pe-/start-/end-/text-start) so one
stylesheet mirrors. Physical direction utilities silently break RTL,
so they are banned in scanned sources:

  Tailwind: ml- mr- pl- pr- left- right- text-left text-right
            float-left float-right clear-left clear-right
            border-l border-r rounded-l rounded-r space-x- divide-x-
            (space-x/divide-x need rtl:space-x-reverse gymnastics;
            use gap instead)
  CSS:      margin-left/right, padding-left/right, left:, right:,
            border-left/right, text-align:left/right, float:left/right

Escape hatch for genuinely physical things (a logo cascade that is
clockwise in both locales, a chart axis): append
  rtl-allow: <reason>
on the same line. The reason is mandatory; bare rtl-allow fails.

Not physical-direction bugs (exempt, no rtl-allow needed):
  - mentions inside comments (/* */, //, <!-- -->) — stripped first;
    rtl-allow in a comment still counts for real code on its line
  - symmetric pairs with equal values in one class list / style /
    rule block (ml-4 mr-4, left-0 right-0, margin-left+right:1rem):
    direction-agnostic by construction. Unequal pairs still fire.
  - honeypot fields (honeypot/bot-field/_gotcha markers, or the
    classic offscreen left:-9999px / -left-[9999px] hiding)
  - static fixed-canvas surfaces where logical properties do not
    exist: Satori / OG image files (opengraph-image, twitter-image,
    @vercel/og ImageResponse, satori) and email templates (emails/
    dir, react-email, MJML, Outlook VML/MSO markup). Physical only;
    letter-spacing/bidi rules still apply there.

Arabic letter-spacing rule (rtl.arabic-letter-spacing, Floor):
letter-spacing / Tailwind tracking-* on Arabic text breaks letter
joining (cursive script) — tracking is for latin eyebrows, never AR.
Fires when a file carries Arabic script or lang=ar/dir=rtl and sets a
non-zero letter-spacing, or a [lang=ar]/[dir=rtl] selector block does.
letter-spacing:0/normal is the fix; rtl-allow: <reason> escapes.
Cascade resets in the same file count: [lang=ar] .kicker{letter-
spacing:0} exempts the .kicker rule (and a tracking-* class beside a
kicker class), [lang=ar] *{letter-spacing:0} exempts rules it
out-specifies (!important exempts inline styles too), a later
letter-spacing:0 in the same block wins, ltr:tracking-* /
[lang=en]/[dir=ltr] rules are latin-only, and tracking-* beside
rtl:tracking-normal is reset in RTL. A reset for a different
selector, or a bare [lang=ar]{letter-spacing:0} (inheritance only,
explicit rules still win), does not exempt.

Bidi placeholder rule (rtl.bidi-placeholder, Floor): in RTL/Arabic
markup, a bracketed placeholder mixing Arabic with a latin token
(PLACEHOLDER/UNVERIFIED/TODO/TBD) renders scrambled — brackets and
the latin run jump sides. Arabic placeholders are Arabic-only:
[مؤقت: … — بانتظار مراجعة عربية أصيلة] (copy_check floors them as
placeholder writing). A latin token that must stay is isolated:
<bdi>TOKEN</bdi>, <span dir="ltr">TOKEN</span>, or unicode isolates
\\u2066TOKEN\\u2069 (the only option in attributes/meta).

Usage: python3 tools/rtl_check.py [paths...] [--fixtures]
Default scan: tests/fixtures, tokens/generated.
Exit 1 on any banned physical utility.
"""
import argparse
import re
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EXTS = {".html", ".css", ".tsx", ".jsx", ".ts", ".js", ".vue", ".svelte"}
TAILWIND_UNPAIRED = re.compile(r"(?<![\w-])(?:space|divide)-x-")
TW_TEXT = re.compile(
    r"(?<![\w-])((?:[a-z][\w-]*:)*)(text|float|clear)-(left|right)(?![\w-])")
# paired Tailwind utilities: variant prefix + optional negative + value
TW_PAIRED = re.compile(
    r"(?<![\w-])((?:[a-z][\w-]*:)*)(-?)(ml|mr|pl|pr|left|right)-([^\s\"'`<>]+)")
TW_BORDER_ROUNDED = re.compile(
    r"(?<![\w-])((?:[a-z][\w-]*:)*)(border|rounded)-(l|r)(?:-([^\s\"'`<>]+))?(?![\w-])")
CSS_PAIRED = re.compile(
    r"\b(margin|padding|border)-(left|right)(-(?:width|style|color))?\s*:\s*([^;}\n\"']+)"
    r"|(?<![\w-])(left|right)\s*:\s*([^;}\n\"']+)")
CSS_UNPAIRED = re.compile(
    r"\b(text-align|float)\s*:\s*(left|right)\b")
ALLOW = re.compile(r"rtl-allow:\s*(\S.*)$")
ARABIC = re.compile(r"[؀-ۿ]")
LATIN_PH = re.compile(r"\b(PLACEHOLDER|UNVERIFIED|TODO|TBD)\b", re.I)
BRACKET = re.compile(r"\[[^\]\n]{0,240}\]")
ISOLATED = [
    re.compile(r"<bdi\b[^>]*>.*?</bdi>", re.I | re.S),
    re.compile(r"<span\b[^>]*\bdir=[\"']ltr[\"'][^>]*>.*?</span>", re.I | re.S),
    re.compile("\u2066[^\u2069]*\u2069"),  # unicode isolates
    re.compile(r"<!--.*?-->", re.S),
    re.compile(r"<(script|style)\b[^>]*>.*?</\1>", re.I | re.S),
]
HONEYPOT = re.compile(
    r"honeypot|honey-pot|bot[-_]?field|bot[-_]?trap|spam[-_]?trap"
    r"|hp[-_]?field|_gotcha\b", re.I)
STATIC_DIRS = {"emails", "email", "og", "opengraph", "open-graph",
               "satori", "mjml"}
STATIC_NAME = re.compile(
    r"(?:^|[._-])(?:og|opengraph|open-graph|twitter-image|satori|mjml)"
    r"(?:[._-]|$)", re.I)
# email-input/email-field are UI components, not email templates
EMAIL_NAME = re.compile(
    r"^(?:emails?|email-(?:template|layout|mailer))$|[-_.]emails?$", re.I)
STATIC_CONTENT = re.compile(
    r"@vercel/og|\bImageResponse\b|from\s+[\"']satori[\"']|require\([\"']satori[\"']\)"
    r"|\bsatori\s*\(|@react-email|react-email|<mjml\b|<mj-body\b"
    r"|urn:schemas-microsoft-com:(?:vml|office:office)|\[if\s+mso\]", re.I)


def _blank(m):
    return "".join("\n" if c == "\n" else " " for c in m.group(0))


def strip_comments(text, suffix=""):
    """Blank comments (line-preserving): mentions in comments are not
    code. rtl-allow is read from the original line separately."""
    text = re.sub(r"<!--.*?-->", _blank, text, flags=re.S)
    text = re.sub(r"/\*.*?\*/", _blank, text, flags=re.S)
    if suffix.lower() in {".ts", ".tsx", ".js", ".jsx", ".vue", ".svelte",
                          ".html", ".htm"}:
        text = re.sub(r"(?<![\w:\"'`=])//[^\n]*", _blank, text)
    return text


def bidi_placeholder_errors(path, text):
    """Mixed latin placeholder token + Arabic in one bracket, unisolated."""
    if Path(path).suffix.lower() not in {".html", ".htm", ".tsx", ".jsx",
                                         ".vue", ".svelte"}:
        return []
    if not ARABIC.search(text) and not re.search(
            r"\bdir=[\"']rtl[\"']|\blang=[\"']ar", text, re.I):
        return []
    cleaned = text
    for pat in ISOLATED:
        cleaned = pat.sub(_blank, cleaned)
    errors = []
    for m in BRACKET.finditer(cleaned):
        seg = m.group(0)
        if ARABIC.search(seg) and LATIN_PH.search(seg):
            line = cleaned.count("\n", 0, m.start()) + 1
            errors.append(
                f"{path}:{line}: mixed latin placeholder in RTL text "
                f"without bidi isolation: {seg[:60]!r} — Arabic-only "
                f"[مؤقت: … — بانتظار مراجعة عربية أصيلة], or isolate "
                f"the latin token (<bdi>/dir=ltr/U+2066…U+2069)")
    return errors


HTML_TAG = re.compile(r"<html\b[^>]*>", re.I | re.S)
INPUT_TAG = re.compile(r"<input\b[^>]*>", re.I | re.S)
DIR_ATTR = re.compile(r"\bdir\s*=\s*(?:[\"']|\{)", re.I)
LTR_INPUT = re.compile(r"\btype\s*=\s*[\"'](tel|email|url)[\"']", re.I)
# U+FFFD, Arabic Presentation Forms (disconnected glyphs), and
# UTF-8-as-Latin-1 mojibake runs — broken text that renders but
# reads as garbage; never intentional in shipped copy.
BROKEN_TEXT = re.compile(
    "\ufffd|[\ufb50-\ufdff\ufe70-\ufefe]"
    "|(?:[\u00d8\u00d9\u00c3\u00c2]"
    "[\u0080-\u00ff\u2018-\u201e\u2020-\u2026]){2,}")


def structure_errors(path, text):
    """rtl.missing-dir / rtl.ltr-input / rtl.broken-text floors:
    <html> without dir flips whole pages; tel/email/url inputs
    without dir=ltr scramble in RTL context; mojibake, U+FFFD and
    Arabic Presentation Forms ship broken Arabic silently.
    rtl-allow: <reason> on the line escapes, as elsewhere."""
    if Path(path).suffix.lower() not in EXTS:
        return []
    stripped = strip_comments(text, Path(path).suffix)
    orig_lines = text.splitlines()
    rtl_context = bool(ARABIC.search(text) or re.search(
        r"\bdir=[\"']rtl[\"']|\blang=[\"']ar", text, re.I))
    errors = []

    def report(pos, msg):
        line = stripped.count("\n", 0, pos) + 1
        orig = orig_lines[line - 1] if line <= len(orig_lines) else ""
        allow = ALLOW.search(orig)
        if allow and len(allow.group(1).strip()) >= 8:
            return
        if "rtl-allow" in orig:
            errors.append(f"{path}:{line}: rtl-allow needs a real reason")
        else:
            errors.append(f"{path}:{line}: {msg}")

    for m in HTML_TAG.finditer(stripped):
        if not DIR_ATTR.search(m.group(0)):
            report(m.start(),
                   "rtl.missing-dir: <html> has no dir attribute \u2014 "
                   "set dir from the locale (rtl for ar, ltr for en) "
                   "or rtl-allow: <reason>")
    if rtl_context:
        for m in INPUT_TAG.finditer(stripped):
            t = LTR_INPUT.search(m.group(0))
            if t and not DIR_ATTR.search(m.group(0)):
                report(m.start(),
                       f"rtl.ltr-input: <input type={t.group(1)!r}> "
                       "in RTL context has no dir \u2014 add dir=\"ltr\" "
                       "so the value does not scramble, or "
                       "rtl-allow: <reason>")
    for m in BROKEN_TEXT.finditer(stripped):
        report(m.start(),
               "rtl.broken-text: mojibake / U+FFFD / Arabic "
               "Presentation Form in shipped text \u2014 re-encode as "
               "UTF-8 Arabic, or rtl-allow: <reason>")
    return errors


LS = re.compile(r"letter-spacing\s*:\s*(-?[\d.]+(?:px|em|rem|%)?|normal|var\([^)]*\))|letterSpacing\s*:\s*['\"]?(-?[\d.]+(?:px|em|rem|%)?|normal)|(?<![\w-])tracking-(?!normal\b)([a-z]+|\[[^\]]+\])")
AR_CONTEXT = re.compile(r"lang=[\"']ar|dir=[\"']rtl|\[lang=[\"']?ar|\[dir=[\"']?rtl", re.I)
AR_CTX_SEL = re.compile(
    r"\[\s*(?:lang\s*[*^$|~]?=\s*[\"']?ar(?:-[\w]+)?[\"']?"
    r"|dir\s*=\s*[\"']?rtl[\"']?)\s*\]|:lang\(\s*ar(?:-[\w]+)?\s*\)", re.I)
LATIN_CTX_SEL = re.compile(
    r"\[\s*(?:lang\s*[*^$|~]?=\s*[\"']?en(?:-[\w]+)?[\"']?"
    r"|dir\s*=\s*[\"']?ltr[\"']?)\s*\]|:lang\(\s*en(?:-[\w]+)?\s*\)", re.I)
ZERO_LS = {"0", "0px", "0em", "0rem", "normal"}


def _split_selectors(sel_text):
    parts, depth, cur = [], 0, ""
    for ch in sel_text:
        if ch in "([":
            depth += 1
        elif ch in ")]":
            depth -= 1
        if ch == "," and depth == 0:
            parts.append(cur)
            cur = ""
        else:
            cur += ch
    if cur.strip():
        parts.append(cur)
    return [p.strip() for p in parts if p.strip()]


def _norm_selector(sel):
    sel = re.sub(r"\s+", " ", sel.strip())
    return re.sub(r"\s*([>+~])\s*", r"\1", sel)


def _specificity(sel):
    ids = sel.count("#")
    classes = len(re.findall(r"\.[\w-]+|\[[^\]]+\]|:(?!:)[\w-]+(?:\([^)]*\))?", sel))
    elems = len(re.findall(r"(?:^|[\s>+~])([a-zA-Z][\w-]*)", sel)) + sel.count("::")
    return (ids, classes, elems)


def _css_rules(text):
    """(body_start, body_end, selector_text, body) per innermost rule."""
    rules = []
    # Lookbehind: a selector run may only start where the previous one
    # ended. Without it every offset rescans to the next brace (O(n^2)).
    for m in re.finditer(r"(?<![^{}])([^{}]+)\{([^{}]*)\}", text):
        sel = m.group(1).split(";")[-1].split(">")[-1].strip()
        rules.append((m.start(2), m.end(2), sel, m.group(2)))
    return rules


def _ls_resets(rules):
    """Same-file cascade resets: target selector -> !important flag,
    universal [lang=ar] * resets, bare-root (inheritance) resets."""
    targets, universal, root = {}, [], []
    for _bs, _be, sel_text, body in rules:
        decls = re.findall(r"letter-spacing\s*:\s*([^;]+)", body)
        if not decls:
            continue
        last = decls[-1].strip().lower()
        important = last.endswith("!important")
        if last.replace("!important", "").strip() not in ZERO_LS:
            continue
        for sel in _split_selectors(sel_text):
            if not AR_CTX_SEL.search(sel):
                continue
            target = _norm_selector(AR_CTX_SEL.sub(" ", sel))
            target = target.lstrip(">+~ ").strip()
            # html[dir=rtl] .k / [lang=ar] body .k: root ancestor is
            # the context carrier, the real target follows it
            target = re.sub(r"^(?:html|body|:root)(?=[\s>+~])\s*[>+~]?\s*",
                            "", target)
            if target == "*":
                universal.append((_specificity(sel), important))
            elif target in ("", "html", "body", ":root"):
                root.append((_specificity(sel), important))
            else:
                targets[target] = targets.get(target, False) or important
    return targets, universal, root


def _universal_exempts(universal, spec, hit_important, inline=False):
    return any((imp and not hit_important)
               or (not inline and not hit_important and uspec >= spec)
               for uspec, imp in universal)


def _selector_exempt(sel, hit_important, targets, universal, root_resets):
    if LATIN_CTX_SEL.search(sel) and not AR_CTX_SEL.search(sel):
        return True
    if _norm_selector(sel) in targets and \
            (targets[_norm_selector(sel)] or not hit_important):
        return True
    if sel.strip() in ("html", "body", ":root") and root_resets and \
            not hit_important:
        return True
    if AR_CTX_SEL.search(sel):
        # tracked rule aimed at Arabic itself: only an !important
        # universal reset outranks it
        return _universal_exempts(universal, _specificity(sel),
                                  hit_important, inline=True)
    return _universal_exempts(universal, _specificity(sel), hit_important)


def arabic_letter_spacing_errors(path, text):
    stripped = strip_comments(text, Path(path).suffix)
    if not (ARABIC.search(stripped) or AR_CONTEXT.search(stripped)):
        return []
    orig_lines = text.splitlines()
    rules = _css_rules(stripped)
    targets, universal, root_resets = _ls_resets(rules)

    errors, offset = [], 0
    for i, line in enumerate(stripped.splitlines(), 1):
        for m in LS.finditer(line):
            val = next((g for g in m.groups() if g), "").strip()
            if val.lower() in ZERO_LS:
                continue
            allow = ALLOW.search(orig_lines[i - 1]) if i <= len(orig_lines) else None
            if allow and len(allow.group(1).strip()) >= 8:
                continue
            pos = offset + m.start()
            hit_important = "!important" in line[m.end():m.end() + 12]
            exempt = False
            rule = next((r for r in rules if r[0] <= pos < r[1]), None)
            if rule is not None and "letter-spacing" in m.group(0):
                decls = re.findall(r"letter-spacing\s*:\s*([^;]+)", rule[3])
                last = decls[-1].strip().lower() if decls else ""
                if last.replace("!important", "").strip() in ZERO_LS:
                    exempt = True  # later reset in same block wins
                else:
                    sels = _split_selectors(rule[2])
                    exempt = bool(sels) and all(
                        _selector_exempt(s, hit_important, targets, universal, root_resets) for s in sels)
            elif m.group(0).startswith("tracking-"):
                before = line[:m.start()]
                # enclosing quoted class list, else the line
                q = max(before.rfind('"'), before.rfind("'"), before.rfind("`"))
                seg = line[q + 1:] if q >= 0 else line
                seg = seg.split('"')[0].split("'")[0].split("`")[0]
                if before.endswith(("ltr:", "[dir=ltr]:", "[lang=en]:")):
                    exempt = True
                elif re.search(r"(?:rtl|ar):tracking-normal\b", seg):
                    exempt = True
                elif _universal_exempts(universal, (0, 1, 0), hit_important):
                    exempt = True
                elif any("." + tok in targets
                         for tok in re.findall(r"[\w-]+", seg)):
                    exempt = True
            else:  # inline style / JS style object
                seg = line[m.end():]
                if re.search(r"letter-spacing\s*:\s*(?:0|normal)\b", seg):
                    exempt = True  # later reset in same style wins
                elif _universal_exempts(universal, (0, 0, 0), hit_important, inline=True):
                    exempt = True
            if not exempt:
                errors.append(
                    f"{path}:{i}: arabic letter-spacing {m.group(0)!r} breaks "
                    "letter joining — letter-spacing:0/normal on AR text, "
                    "tracking only on latin; or rtl-allow: <reason>")
        offset += len(line) + 1
    return errors


def _is_static_surface(path, text):
    p = Path(path)
    if {part.lower() for part in p.parts[:-1]} & STATIC_DIRS:
        return True
    if STATIC_NAME.search(p.name) or EMAIL_NAME.search(p.stem):
        return True
    return bool(STATIC_CONTENT.search(strip_comments(text, p.suffix)))


def _spans(pattern, text, flags=0):
    return [(m.start(), m.end()) for m in re.finditer(pattern, text, flags)]


def _group_of(pos, span_groups, line_no):
    for kind, spans in span_groups:
        for idx, (a, b) in enumerate(spans):
            if a <= pos < b:
                return (kind, idx)
    return ("line", line_no)


def _norm_value(v):
    v = re.split(r",\s*(?=[\w-]+\s*:)", v)[0]  # JS style-object next key
    v = re.sub(r"\s+", " ", v.strip().lower().rstrip(",)"))
    important = v.endswith("!important")
    v = v.replace("!important", "").strip()
    v = re.sub(r"\b0(?:px|em|rem|%|vh|vw)\b", "0", v)
    return v, important


def _tailwind_hits(stripped, class_spans, tag_spans, honeypot, line_no, hits, add):
    for m in TW_PAIRED.finditer(stripped):
        variant, neg, util, value = m.groups()
        value = value.rstrip(",;)]}")
        side = {"ml": "l", "mr": "r", "pl": "l", "pr": "r",
                "left": "l", "right": "r"}[util]
        kind = {"ml": "m", "mr": "m", "pl": "p", "pr": "p",
                "left": "inset", "right": "inset"}[util]
        group = _group_of(m.start(), [("class", class_spans),
                                      ("tag", tag_spans)], line_no(m.start()))
        if variant in ("ltr:", "rtl:"):
            variant = "dir:"  # ltr:ml-4 rtl:mr-4 = manual mirror pair
        offscreen = (neg == "-" and re.match(r"\[\d{3,}", value)) or \
            re.match(r"\[-\d{3,}", value)
        add(m.start(), f"{util}-",
            pair=(group, kind, variant, neg, value, side),
            exempt=bool(offscreen) or honeypot(m.start()))
    for m in TW_BORDER_ROUNDED.finditer(stripped):
        variant, kind, side, value = m.groups()
        value = (value or "").rstrip(",;)]}")
        if variant in ("ltr:", "rtl:"):
            variant = "dir:"
        group = _group_of(m.start(), [("class", class_spans),
                                      ("tag", tag_spans)], line_no(m.start()))
        add(m.start(), f"{kind}-{side}",
            pair=(group, kind, variant, "", value, side),
            exempt=honeypot(m.start()))
    for m in TW_TEXT.finditer(stripped):
        variant, kind, side = m.groups()
        group = _group_of(m.start(), [("class", class_spans),
                                      ("tag", tag_spans)], line_no(m.start()))
        pair = (group, kind, "dir:" if variant in ("ltr:", "rtl:") else variant,
                "", "", "l" if side == "left" else "r", variant, True) \
            if variant in ("ltr:", "rtl:") else None
        add(m.start(), f"{kind}-{side}", pair=pair,
            exempt=honeypot(m.start()))
    paired_spans = [(h["pos"], h["pos"] + len(h["label"])) for h in hits]
    for m in TAILWIND_UNPAIRED.finditer(stripped):
        if any(a <= m.start() < b for a, b in paired_spans):
            continue
        add(m.start(), m.group(0), exempt=honeypot(m.start()))

def _css_hits(stripped, style_spans, blocks, honeypot, line_no, add):
    css_rules = _css_rules(stripped)

    def mirror_group(pos):
        for bs, be, sel, _body in css_rules:
            if bs <= pos < be and (AR_CTX_SEL.search(sel)
                                   or LATIN_CTX_SEL.search(sel)):
                target = _norm_selector(LATIN_CTX_SEL.sub(
                    " ", AR_CTX_SEL.sub(" ", sel))).lstrip(">+~ ").strip()
                target = re.sub(r"^(?:html|body|:root)(?=[\s>+~])\s*[>+~]?\s*",
                                "", target)
                ctx = "ar" if AR_CTX_SEL.search(sel) else "latin"
                return (("mirror", target), ctx)
        return None

    for m in CSS_PAIRED.finditer(stripped):
        if m.group(1):
            kind, side, sub, raw = m.group(1), m.group(2), m.group(3) or "", m.group(4)
            label = f"{kind}-{side}"
        else:
            kind, side, sub, raw = "inset", m.group(5), "", m.group(6)
            label = f"{side}:"
        value, important = _norm_value(raw)
        mg = mirror_group(m.start())
        group = (mg[0] if mg else None) or _group_of(
            m.start(), [("style", style_spans), ("block", blocks)],
            line_no(m.start()))
        add(m.start(), label,
            pair=(group, kind + sub, "", "!" if important else "", value,
                  "l" if side == "left" else "r"),
            exempt=honeypot(m.start(), value))
    for m in CSS_UNPAIRED.finditer(stripped):
        mg = mirror_group(m.start())
        # only a [dir=ltr]/[dir=rtl] mirror pair cancels; text-align
        # left+right in one plain rule is last-wins, not symmetric
        pair = (mg[0], m.group(1), "", "", "",
                "l" if m.group(2) == "left" else "r", mg[1], True) \
            if mg else None
        add(m.start(), m.group(0), pair=pair, exempt=honeypot(m.start()))


def _report_hits(hits, path, orig_lines):
    """Cancel symmetric pairs, report leftovers per line."""
    # symmetric pairs cancel one-to-one; unequal leftovers still fire
    unmatched = {}
    for h in hits:
        if h["exempt"] or not h["pair"]:
            continue
        group, kind, variant, neg, value, side = h["pair"][:6]
        raw_variant, cross_only = (h["pair"][6:] + (None, False))[:2]
        key = (group, kind, variant, neg, value)
        opp = "r" if side == "l" else "l"
        cands = unmatched.get(key, {}).get(opp, [])
        match = next((c for c in cands if not cross_only
                      or c["pair"][6] != raw_variant), None)
        if match is not None:
            cands.remove(match)
            match["exempt"] = True
            h["exempt"] = True
        else:
            unmatched.setdefault(key, {}).setdefault(side, []).append(h)

    errors, by_line = [], {}
    for h in hits:
        if not h["exempt"]:
            by_line.setdefault(h["line"], []).append(h["label"])
    for ln in sorted(by_line):
        orig = orig_lines[ln - 1] if ln <= len(orig_lines) else ""
        allow = ALLOW.search(orig)
        if allow and len(allow.group(1).strip()) >= 8:
            continue
        if "rtl-allow" in orig:
            errors.append(f"{path}:{ln}: rtl-allow needs a real reason")
        else:
            errors.append(f"{path}:{ln}: physical direction {by_line[ln]} — "
                          "use logical properties/utilities or rtl-allow: <reason>")
    return errors


def physical_errors(path, text):
    if _is_static_surface(path, text):
        return []
    stripped = strip_comments(text, Path(path).suffix)
    orig_lines = text.splitlines()
    class_spans = _spans(
        r"class(?:Name)?\s*=\s*(?:\{?\s*[\"'`])[^\"'`]*[\"'`]", stripped)
    style_spans = _spans(
        r"style\s*=\s*(?:\{?\s*[\"'`])[^\"'`]*[\"'`]", stripped)
    tag_spans = _spans(r"<[a-zA-Z][^>]*>", stripped, re.S)
    # brace blocks (CSS rules / style objects), innermost wins via size
    blocks, stack = [], []
    for idx, ch in enumerate(stripped):
        if ch == "{":
            stack.append(idx)
        elif ch == "}" and stack:
            blocks.append((stack.pop(), idx))
    blocks.sort(key=lambda s: s[1] - s[0])

    def line_no(pos):
        return stripped.count("\n", 0, pos) + 1

    def honeypot(pos, value=""):
        if re.match(r"-\d{3,}", value or ""):
            return True  # offscreen hiding, e.g. left:-9999px
        for a, b in tag_spans:
            if a <= pos < b:
                return bool(HONEYPOT.search(stripped[a:b]))
        ln = line_no(pos)
        line = stripped.splitlines()[ln - 1] if ln <= len(orig_lines) else ""
        if HONEYPOT.search(line):
            return True
        for a, b in blocks:  # .honeypot { left: ... } selector
            if a <= pos < b:
                sel = stripped[max(0, a - 120):a].split("}")[-1]
                return bool(HONEYPOT.search(sel))
        return False

    hits = []  # dicts: pos, line, label, pair key/side or None, exempt

    def add(pos, label, pair=None, exempt=False):
        hits.append({"pos": pos, "line": line_no(pos), "label": label,
                     "pair": pair, "exempt": exempt})

    _tailwind_hits(stripped, class_spans, tag_spans, honeypot, line_no,
                   hits, add)
    _css_hits(stripped, style_spans, blocks, honeypot, line_no, add)
    return _report_hits(hits, path, orig_lines)

def check_file(path):
    text = Path(path).read_text(errors="replace")
    errors = bidi_placeholder_errors(path, text)
    errors += structure_errors(path, text)
    errors += arabic_letter_spacing_errors(path, text)
    errors += physical_errors(path, text)
    return errors


def scan(paths):
    errors, files = [], []
    for p in paths:
        p = Path(p)
        if p.is_dir():
            # Minified bundles under a scanned root are vendored/
            # generated code, not authored CSS (same rule as
            # design_qa_check, issue #57); naming one explicitly
            # still scans it.
            files += sorted(f for f in p.rglob("*")
                            if f.is_file() and f.suffix in EXTS
                            and not f.name.endswith((".min.js", ".min.css")))
        elif p.is_file():
            files.append(p)
        else:
            errors.append(f"{p}: not found")
    for f in files:
        errors += check_file(f)
    return errors, files


def run_fixtures():
    base = ROOT / "tools" / "fixtures" / "rtl"
    good, _ = scan([base / "good"])
    bad, _ = scan([base / "bad"])
    import tempfile
    with tempfile.TemporaryDirectory() as td:
        bundle = Path(td) / "vendor.min.js"
        bundle.write_text(".x{left:0;margin-right:4px}")
        skipped, _ = scan([Path(td)])
        explicit, _ = scan([bundle])
    # Long prose with few braces: selector matching must stay linear
    # (62 KB page took 11.6s when every offset rescanned the text).
    prose = "word " * 12000 + ".a > .b{margin:0}" + " word" * 12000
    start = time.perf_counter()
    rules = _css_rules(prose)
    took = time.perf_counter() - start
    linear = took < 1.0 and [r[2:] for r in rules] == [(".b", "margin:0")]
    print(f"fixture rtl/long-prose: {'PASS' if linear else 'FAIL'} ({took:.2f}s)")
    ok = not good and bool(bad) and not skipped and bool(explicit) and linear
    print(f"fixture rtl/min-bundle: {'PASS (skipped in tree, scanned explicit)' if not skipped and explicit else 'FAIL'}")
    print(f"fixture rtl/good: {'PASS (clean)' if not good else 'FAIL ' + str(good)}")
    print(f"fixture rtl/bad: {'PASS (rejected ' + str(len(bad)) + ' hits)' if bad else 'FAIL (accepted)'}")
    return 0 if ok else 1


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("paths", nargs="*", help="files/dirs to scan")
    ap.add_argument("--fixtures", action="store_true", help="run checker fixture tests")
    args = ap.parse_args()
    if args.fixtures:
        return run_fixtures()
    paths = args.paths or [ROOT / "tests" / "fixtures", ROOT / "tokens" / "generated"]
    errors, files = scan(paths)
    for e in errors:
        print(f"error: {e}", file=sys.stderr)
    if errors:
        return 1
    print(f"ok: no physical direction utilities in {len(files)} file(s)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
