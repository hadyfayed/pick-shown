#!/usr/bin/env python3
"""Deterministic frontend/codegen lint. Stdlib only, no network, no telemetry.

Scans .tsx/.jsx/.ts/.js/.html/.vue/.svelte/.css/.scss for the mechanical
failures generated and hand-written UI code share: magic colours/sizes,
undefined design tokens, div soup, absolute-positioning abuse, missing
alt/labels/focus/states. It is a floor checker, not a reviewer: it cannot
judge contrast pairs, reading order, or whether a component API is sane.
Pair it with the frontend_code_review skill checklist.

Token/focus context is aggregated before judging a file: definitions and
:focus styles are collected across the scanned set, stylesheets reached
via <link>/@import (relative or node_modules package), CSS in the
surrounding workspace packages, and next/font `variable:` names — a var
defined in a sibling package's tokens.css or a focus ring in globals.css
is not missing just because it is not in the component file.

Usage:
  frontend-lint.py FILE... [--json|--markdown] [--strict]
Exit: 0 clean/advisory, 1 with --strict when blocking findings exist, 2 usage.
"""
import json, os, re, sys
from pathlib import Path

EXTS = {".tsx", ".jsx", ".ts", ".js", ".html", ".vue", ".svelte", ".css", ".scss"}
SEMANTIC = "main header footer nav section article aside h1 h2 h3 h4 h5 h6 ul ol li button a form label table figure figcaption blockquote address search".split()
SPACING_PROPS = "padding|margin|gap|row-gap|column-gap|inset|top|right|bottom|left|padding-top|padding-right|padding-bottom|padding-left|margin-top|margin-right|margin-bottom|margin-left"
NUMERIC_STYLE = r"(?:width|height|left|right|top|bottom|fontSize|lineHeight|borderRadius|gap|padding|margin|inset)\s*:\s*(-?\d+(?:\.\d+)?)\b"
NUMERIC_SPACING = r"(?:left|right|top|bottom|gap|padding|margin|inset)\s*:\s*(-?\d+(?:\.\d+)?)\b"
# --name: value;  '--name': value (inline style object); @property --name
DEF_RE = re.compile(r"(--[\w-]+)[\"']?\s*:|@property\s+(--[\w-]+)\b")
NEXT_FONT_VAR = re.compile(r"variable\s*:\s*[\"'](--[\w-]+)[\"']")
SKIP_DIRS = {"node_modules", ".next", ".git", "dist", "build", "out", "coverage", ".turbo", "vendor"}
# Files whose whole job is holding literals: hex/px there are token values.
TOKEN_LAYER = re.compile(r"(?:^|[-_.])(?:tokens?|theme|variables|vars|palette|colou?rs|design-tokens|foundations?)(?:[-_.]|$)", re.I)
# Blocks that define tokens wherever they appear (:root, @theme, dark, ...).
TOKEN_BLOCK = re.compile(r"(?::root|:host|html\b|@theme\b|\[data-theme[^\]]*\]|\.dark\b|\.light\b|@layer\s+base\b)[^{]*\{", re.I)
TAILWIND_PREFIXES = ("--color-", "--font-", "--text-", "--spacing", "--radius-", "--shadow-",
                     "--breakpoint-", "--container-", "--animate-", "--ease-", "--default-",
                     "--tracking-", "--leading-", "--inset-shadow-", "--drop-shadow-",
                     "--blur-", "--perspective-", "--aspect-")


def blank_comments(t: str) -> str:
    """Blank /* */, <!-- --> and line-leading // comments, preserving
    length/newlines. Markup inside a comment (e.g. a CSS comment naming
    a <select>) is documentation, not a control. The /* opener must not
    be glued to a word/quote/slash, so glob strings like "src/**/*.css"
    survive."""
    def blank(m):
        return re.sub(r"[^\n]", " ", m.group(0))
    t = re.sub(r"<!--.*?-->", blank, t, flags=re.S)
    t = re.sub(r"(?<![\w\"'`/])/\*.*?\*/", blank, t, flags=re.S)
    t = re.sub(r"(?m)^[ \t]*//[^\n]*", blank, t)
    return t


def find_tags(t: str, names) -> list:
    """Opening tags for `names` as (name, tag_text, start, end).

    Scans past `>` inside quoted attrs and {...} expressions, so
    <img ref={el => { el.focus(); }} alt=""> is one tag, not a tag
    truncated at the arrow."""
    out = []
    for m in re.finditer(r"<([a-zA-Z][\w.-]*)\b", t):
        if m.group(1).lower() not in names:
            continue
        i, depth, quote = m.end(), 0, None
        while i < len(t):
            c = t[i]
            if quote:
                if c == quote:
                    quote = None
            elif c in "\"'`":
                quote = c
            elif c == "{":
                depth += 1
            elif c == "}":
                depth = max(0, depth - 1)
            elif c == ">" and depth == 0:
                break
            i += 1
        out.append((m.group(1).lower(), t[m.start():i + 1], m.start(), i + 1))
    return out


def token_block_spans(t: str) -> list:
    """Spans of token-definition blocks (:root/@theme/[data-theme]/...)."""
    spans = []
    for m in TOKEN_BLOCK.finditer(t):
        i, depth = m.end() - 1, 0
        while i < len(t):
            if t[i] == "{":
                depth += 1
            elif t[i] == "}":
                depth -= 1
                if depth == 0:
                    break
            i += 1
        spans.append((m.start(), i + 1))
    return spans


def is_page(path: Path, t: str) -> bool:
    """Page/screen (owes exactly one <h1>) vs partial/component (does not)."""
    parts = [p.lower() for p in path.parts]
    stem = path.stem.lower()
    if any(p in {"components", "partials", "includes", "layouts", "sections",
                 "blocks", "widgets", "ui", "shared"} for p in parts):
        return False
    if path.suffix.lower() in {".html", ".htm"}:
        return bool(re.search(r"<!doctype|<html\b", t, re.I))
    if stem in {"page", "index", "home", "route", "screen", "app"}:
        return True
    if "pages" in parts and not stem.startswith("_"):
        return True
    # A default-exported screen with its own <main> is a page even when
    # named after the screen (Dashboard.tsx); partials rarely own <main>.
    return "<main" in t and bool(re.search(r"export\s+default", t))


def _attr_true(tag: str, name: str) -> bool:
    return bool(re.search(
        rf"\b{name}\s*=\s*(?:\"true\"|'true'|\{{\s*true\s*\}}|\{{\s*[\"']true[\"']\s*\}})"
        rf"|\b{name}(?=[\s/>])", tag))


def _is_honeypot(tag: str, t: str, start: int) -> bool:
    """Bot-trap field, not a user control: removed from tab order and/or
    hidden from AT, usually autocomplete=off under a trap name. A lone
    autocomplete=off on a real field is NOT a honeypot (still labelled)."""
    aria_hidden = _attr_true(tag, "aria-hidden")
    tab_neg = bool(re.search(
        r"\btab[Ii]ndex\s*=\s*(?:\"-1\"|'-1'|\{\s*-1\s*\}|\{\s*[\"']-1[\"']\s*\}|-1\b)", tag))
    ac_off = bool(re.search(
        r"\bauto[Cc]omplete\s*=\s*(?:\"off\"|'off'|\{\s*[\"']off[\"']\s*\})", tag))
    hiddenish = bool(re.search(
        r"\bhidden(?=[\s/>])|class(?:Name)?\s*=\s*[\"'][^\"']*\b(?:hidden|sr-only|visually-hidden|honeypot)\b"
        r"|display\s*:\s*[\"']?none|visibility\s*:\s*[\"']?hidden|left\s*:\s*[\"']?-9999", tag))
    trap_name = bool(re.search(
        r"(?:name|id|class|className|data-[\w-]+)\s*=\s*[\"'][^\"']*"
        r"(?:honeypot|honey-pot|bot[-_]?(?:field|trap)|spam[-_]?trap|gotcha|_gotcha)",
        tag, re.I))
    if aria_hidden and (tab_neg or hiddenish or ac_off):
        return True
    if trap_name and (tab_neg or aria_hidden or ac_off or hiddenish):
        return True
    if tab_neg and hiddenish:
        return True
    if tab_neg and ac_off and hiddenish:
        return True
    # Wrapped in an aria-hidden/hidden ancestor (the usual honeypot div).
    for name, open_tag, s, e in find_tags(t[:start], {"div", "span", "fieldset", "form", "section", "p"}):
        if e <= start and (_attr_true(open_tag, "aria-hidden") or
                           re.search(r"display\s*:\s*[\"']?none|class(?:Name)?\s*=\s*[\"'][^\"']*\bhidden\b", open_tag)):
            depth = 1
            for nm, ot, _s, _e in find_tags(t[e:start], {name}):
                if not ot.rstrip().endswith("/>"):
                    depth += 1
            depth -= len(re.findall(rf"</{name}\s*>", t[e:start]))
            if depth > 0:
                if tab_neg or ac_off or trap_name or _attr_true(open_tag, "aria-hidden"):
                    return True
    return False


def scan(path: Path, extra_defined=(), defined_prefixes=(), global_focus=False) -> dict:
    raw = path.read_text(errors="replace")
    t = blank_comments(raw)
    lines = t.splitlines()
    suffix = path.suffix.lower()
    markup = suffix not in {".css", ".scss"}
    # token definitions: --name: value;  (CSS, @theme, inline <style>/style={{}})
    defined = {a or b for a, b in DEF_RE.findall(t)}
    defined |= set(NEXT_FONT_VAR.findall(t)) if "next/font" in t else set()
    # var(--x, fallback) is defined-by-fallback, not undefined
    used = [m.group(1) for m in re.finditer(r"var\(\s*(--[\w-]+)\s*(,)?", t) if not m.group(2)]
    # Hex/px on a definition line, in a token block, or anywhere in a
    # token-layer file is a token value, not a magic literal.
    def_lines = {i for i, l in enumerate(lines)
                 if re.search(r"--[\w-]+[\"']?\s*:|\$[\w-]+\s*:", l)}
    spans = token_block_spans(t)
    in_token_block = lambda pos: any(a <= pos < b for a, b in spans)
    token_layer = bool(TOKEN_LAYER.search(path.stem)) or path.name.startswith("tailwind.config")
    magic_hex, token_hex = [], []
    for i, l in enumerate(lines):
        offset = sum(len(x) + 1 for x in lines[:i])
        for m in re.finditer(r"#[0-9a-fA-F]{3,8}\b", l):
            is_token = token_layer or i in def_lines or in_token_block(offset + m.start())
            (token_hex if is_token else magic_hex).append(m.group(0).upper())
    # px: spacing values on the 2px grid up to 96px are the spacing scale
    # in use, not magic; off-grid/oversized spacing and all other px count.
    spacing_px_pos = set()
    for m in re.finditer(rf"(?:{SPACING_PROPS})\s*:\s*[^;{{}}]*?(-?\d+(?:\.\d+)?)px\b", t):
        spacing_px_pos.add(m.start(1))
    for m in re.finditer(r"\b(?:p|px|py|pt|pb|pl|pr|m|mx|my|mt|mb|ml|mr|gap|gap-x|gap-y|space-x|space-y|inset|top|right|bottom|left)-\[(-?\d+(?:\.\d+)?)px\]", t):
        spacing_px_pos.add(m.start(1))
    line_starts = [0]
    for l in lines:
        line_starts.append(line_starts[-1] + len(l) + 1)
    def line_of(pos):
        import bisect
        return bisect.bisect_right(line_starts, pos) - 1
    px, magic_px = [], []
    for m in re.finditer(r"(-?\d+(?:\.\d+)?)px\b", t):
        v = float(m.group(1))
        px.append(v)
        if abs(v) <= 2 or token_layer or line_of(m.start()) in def_lines or in_token_block(m.start()):
            continue
        if m.start(1) in spacing_px_pos and abs(v) <= 96 and v % 2 == 0:
            continue
        magic_px.append(v)
    numeric = []
    for m in re.finditer(NUMERIC_STYLE, t):
        v = float(m.group(1))
        numeric.append(v)
        if abs(v) <= 2 or token_layer:
            continue
        if re.match(NUMERIC_SPACING, m.group(0)) and abs(v) <= 96 and v % 2 == 0:
            continue
        magic_px.append(v)
    tags = re.findall(r"<([a-z][a-z0-9]*)\b", t) if markup else []
    divs = tags.count("div") + tags.count("span")
    semantic = sum(tags.count(s) for s in SEMANTIC)
    imgs = find_tags(t, {"img"}) if markup else []
    input_matches = find_tags(t, {"input", "select", "textarea"}) if markup else []
    label_tags = find_tags(t, {"label"}) if markup else []
    label_fors = set()
    label_expr = False
    for _, tag, _, _ in label_tags:
        m = re.search(r"\b(?:for|htmlFor)\s*=\s*[\"']([^\"']+)", tag)
        if m:
            label_fors.add(m.group(1))
        elif re.search(r"\b(?:for|htmlFor)\s*=\s*\{", tag):
            label_expr = True
    # wrapping <label>…<input>…</label> (or <Label> component) associates
    label_spans = []
    for name, _tag, s, e in label_tags:
        close = re.search(rf"</{name}\s*>", t[e:], re.I)
        label_spans.append((s, e + close.end() if close else len(t)))
    def unlabelled(entry):
        _name, tag, start, _end = entry
        if re.search(r"aria-label|aria-labelledby|type\s*=\s*[\"'{](?:hidden|submit|button|image)", tag):
            return False
        if _is_honeypot(tag, t, start):
            return False
        if "{..." in tag:  # spread props may carry the label/id
            return False
        if any(a <= start < b for a, b in label_spans):
            return False
        m = re.search(r"\bid\s*=\s*[\"']([^\"']+)", tag)
        if m:
            return m.group(1) not in label_fors
        if re.search(r"\bid\s*=\s*\{", tag) and label_expr:
            return False  # id/htmlFor both expressions: cannot judge
        return True
    headings = [int(h[1]) for h in tags if re.fullmatch(r"h[1-6]", h)]
    findings = []  # (severity, message)
    undef = sorted({u for u in used if u not in defined and u not in set(extra_defined)
                    and not u.startswith(tuple(defined_prefixes))})
    if undef: findings.append(("blocking", f"{len(undef)} token var(s) used but never defined: {', '.join(undef[:8])}"))
    no_alt = [tag for _n, tag, _s, _e in imgs
              if not re.search(r"\balt\s*=", tag) and "{..." not in tag]
    if no_alt: findings.append(("blocking", f"{len(no_alt)} <img> without alt"))
    no_label = [e for e in input_matches if unlabelled(e)]
    if no_label: findings.append(("blocking", f"{len(no_label)} form control(s) without label/aria-label"))
    if re.search(r"outline\s*:\s*(?:none|0)\b", t) and "focus" not in t and not global_focus:
        findings.append(("blocking", "outline removed with no :focus replacement anywhere"))
    pos_tab = re.findall(r'tabIndex=\{?[1-9]|tabindex=["\'][1-9]', t)
    if pos_tab: findings.append(("blocking", f"{len(pos_tab)} positive tabindex (breaks natural order)"))
    abs_n = len(re.findall(r"position\s*:\s*['\"]?absolute", t)) + len(re.findall(r'(?<![\w-])absolute(?![\w-])', t)) if suffix in {".tsx",".jsx",".html",".vue",".svelte"} else len(re.findall(r"position\s*:\s*['\"]?absolute", t))
    # Transcription density: canvas coordinates copied layer-by-layer.
    # Density (share of elements absolutely placed), not raw count —
    # 6 absolutes in a 12-element screen is transcription; 6 in a
    # 300-element app shell is overlays.
    _static = bool(re.search(r"opengraph|twitter-image|/og/|satori|email|\.mjml", str(path), re.I))
    if not _static and abs_n >= 5 and tags and abs_n / max(len(tags), 1) >= 0.25:
        findings.append(("major", f"absolute-density transcription: {abs_n} absolute placements = {abs_n/len(tags):.0%} of {len(tags)} elements — layout transcribed from canvas coordinates, not flow; rebuild with flex/grid + tokens"))
    if not _static and abs_n >= 10: findings.append(("major", f"{abs_n} position:absolute — layout is coordinates, not flow; breaks resize/zoom/text growth"))
    if divs and semantic == 0: findings.append(("major", f"div/span only ({divs}), zero semantic elements"))
    elif divs > 3 * max(semantic, 1): findings.append(("major", f"div soup: {divs} div/span vs {semantic} semantic elements"))
    click_div = sum(1 for _n, tag, _s, _e in find_tags(t, {"div", "span", "p"})
                    if re.search(r"\bonClick\b", tag)) if markup else 0
    if click_div: findings.append(("major", f"{click_div} click handler(s) on non-interactive elements (use <button>/<a>)"))
    buttons, links = tags.count("button"), tags.count("a")
    # focus/state styles may live in a linked local stylesheet, not inline
    css_text = t
    if suffix in {".html", ".htm"}:
        for href in [l for l in re.findall(r"<link[^>]*>", t, re.I) if re.search(r'rel=["\']stylesheet["\']', l, re.I)]:
            m = re.search(r'href=["\']([^"\']+)', href)
            if m and not re.match(r"(?:https?:)?//", m.group(1)):
                rel = m.group(1).split("?")[0].lstrip("/")
                css = next((a / rel for a in [path.parent, *path.parents] if (a / rel).is_file()), path.parent / rel)
                if css.is_file(): css_text += "\n" + css.read_text(errors="replace")
    states = {s: len(re.findall(rf":{s}\b|{s}:", css_text)) for s in ("hover", "focus", "focus-visible", "active", "disabled")}
    if global_focus and states["focus"] + states["focus-visible"] == 0:
        states["focus"] = 1  # supplied by aggregated global CSS
    if (buttons or links or click_div) and states["focus"] + states["focus-visible"] == 0:
        findings.append(("major", "interactive elements but no :focus/:focus-visible style"))
    if magic_hex: findings.append(("minor", f"{len(magic_hex)} magic hex literal(s), {len(set(magic_hex))} unique — should be tokens"))
    if len(magic_px) >= 20: findings.append(("minor", f"{len(magic_px)} magic size literal(s) >2px (px + numeric style props), {len(set(magic_px))} unique"))
    arb = [a for a in re.findall(r"(?:[\w-]+-)?\[[^\]]*(?:px|#)[^\]]*\]", t)
           if not re.fullmatch(r"(?:p|px|py|pt|pb|pl|pr|m|mx|my|mt|mb|ml|mr|gap|gap-x|gap-y|space-x|space-y|inset|top|right|bottom|left)-\[(?:\d+(?:\.\d+)?)px\]", a)
           or (lambda v: abs(v) > 96 or v % 2)(float(re.search(r"(-?\d+(?:\.\d+)?)px", a).group(1)))]
    if arb: findings.append(("minor", f"{len(arb)} Tailwind arbitrary value(s) bypassing the theme, e.g. {arb[0][:40]}"))
    action_like = len(re.findall(r'(?:data-layer|className|class)=["\'][^"\']*(?:button|btn|cta|nav|tab|action|see-all|send)[^"\']*["\']', t, re.I))
    if action_like and buttons + links == 0:
        findings.append(("major", f"{action_like} action/nav-looking layer(s) but zero <button>/<a> — actions are inert divs/p, unreachable by keyboard/AT"))
        if states["focus"] + states["focus-visible"] == 0:
            findings.append(("major", "no :focus/:focus-visible, :hover or :active states defined for those actions"))
    if re.search(r"<ul\b[^>]*>\s*<(?:div|p)\b", t):
        findings.append(("major", "<ul> whose first child is not <li> — invalid list semantics"))
    page = is_page(path, t) if markup else False
    if page and not headings and len(tags) > 20:
        findings.append(("minor", "no heading elements at all — screen-reader outline is empty"))
    # Partials/components owe no <h1> (the page that includes them does);
    # more than one <h1> is wrong anywhere, zero is wrong only on a page.
    if headings and (headings.count(1) > 1 or (page and headings.count(1) == 0)):
        findings.append(("minor", f"{headings.count(1)} <h1> heading(s) (want exactly 1 per page/screen)"))
    if any(b > a + 1 for a, b in zip(headings, headings[1:])): findings.append(("minor", "heading level skipped"))
    if not re.search(r"@media|@container|\b(?:sm|md|lg|xl):", t) and abs_n >= 10:
        findings.append(("minor", "no media/container query or responsive variant — single fixed size"))
    return {
        "file": str(path), "lines": len(lines), "bytes": len(raw.encode()),
        "div_span": divs, "semantic": semantic, "buttons": buttons, "links": links,
        "absolute": abs_n, "inline_styles": len(re.findall(r"style\s*=\s*\{\{|style=[\"']", t)),
        "magic_hex": len(magic_hex), "magic_hex_unique": len(set(magic_hex)),
        "token_hex_defs": len(token_hex),
        "px_literals": len(px), "numeric_style_props": len(numeric),
        "magic_sizes_gt2": len(magic_px),
        "vars_defined": len(defined), "vars_used_unique": len(set(used)),
        "vars_undefined": undef, "vars_unused": sorted(defined - set(used)),
        "img_no_alt": len(no_alt), "inputs_no_label": len(no_label),
        "aria_attrs": len(re.findall(r"\baria-[\w-]+", t)), "roles": len(re.findall(r'\brole=', t)),
        "states": states, "media_queries": len(re.findall(r"@media|@container", t)),
        "important": t.count("!important"), "is_page": page,
        "findings": [{"severity": s, "message": m} for s, m in findings],
    }


def _read(p: Path) -> str:
    try:
        return p.read_text(errors="replace") if p.stat().st_size < 1_000_000 else ""
    except OSError:
        return ""


def _defs_from(text: str) -> set:
    t = blank_comments(text)
    out = {a or b for a, b in DEF_RE.findall(t)}
    if "next/font" in t:
        out |= set(NEXT_FONT_VAR.findall(t))
    out |= set(re.findall(r"setProperty\(\s*[\"'](--[\w-]+)[\"']", t))
    return out


def _has_focus(text: str) -> bool:
    return bool(re.search(r":focus(?:-visible)?\b|\bfocus(?:-visible)?:", blank_comments(text)))


def _resolve_import(spec: str, from_dir: Path):
    """@import spec -> file: relative, ~package, or bare node_modules pkg."""
    spec = spec.split("?")[0].lstrip("~")
    if re.match(r"(?:https?:)?//", spec):
        return None
    candidates = []
    if spec.startswith((".", "/")):
        candidates.append(from_dir / spec.lstrip("/"))
    else:
        for anc in [from_dir, *from_dir.parents]:
            candidates.append(anc / "node_modules" / spec)
    for c in candidates:
        for cand in (c, Path(str(c) + ".css"), c / "index.css"):
            if cand.is_file():
                return cand
    return None


def _workspace_dirs(start: Path) -> list:
    """Package dirs whose CSS/source counts as context for `start`:
    the workspace packages if an ancestor declares workspaces
    (package.json / pnpm-workspace.yaml), else the nearest package."""
    nearest = None
    for anc in [start, *start.parents]:
        globs = []
        pkg = anc / "package.json"
        if pkg.is_file():
            if nearest is None:
                nearest = anc
            try:
                ws = json.loads(_read(pkg) or "{}").get("workspaces")
                globs = ws.get("packages", []) if isinstance(ws, dict) else (ws or [])
            except (ValueError, AttributeError):
                globs = []
        pnpm = anc / "pnpm-workspace.yaml"
        if pnpm.is_file():
            globs += re.findall(r"(?m)^\s*-\s*[\"']?([^\"'\n]+)", _read(pnpm))
        if globs:
            dirs = [anc]
            for g in globs:
                g = g.strip().rstrip("/")
                if "*" in g:
                    parent, _, _ = g.partition("*")
                    base = anc / parent.rstrip("/")
                    if base.is_dir():
                        dirs += [d for d in sorted(base.iterdir()) if d.is_dir()]
                elif (anc / g).is_dir():
                    dirs.append(anc / g)
            return dirs
        if (anc / ".git").exists():
            break
    return [nearest] if nearest else []


def collect_context(paths) -> dict:
    """Aggregate token definitions + focus presence around the scanned
    set: scanned files, <link>/@import chains, same-dir CSS, and CSS /
    next/font variables across the workspace packages. Bounded walks."""
    defined, prefixes, focus = set(), set(), False
    seen_css, queue = set(), []

    def absorb_css(p: Path):
        nonlocal focus
        rp = p.resolve()
        if rp in seen_css:
            return
        seen_css.add(rp)
        text = _read(p)
        defined.update(_defs_from(text))
        focus = focus or _has_focus(text)
        if re.search(r"@import\s+[\"']tailwindcss[\"']|@tailwind\b", text):
            prefixes.update(TAILWIND_PREFIXES)
        for spec in re.findall(r"@import\s+(?:url\()?[\s\"']([^\"')]+)", text):
            target = _resolve_import(spec, p.parent)
            if target:
                queue.append(target)

    scanned_dirs = set()
    for p in paths:
        text = _read(p)
        defined.update(_defs_from(text))
        focus = focus or _has_focus(text)
        if re.search(r"@import\s+[\"']tailwindcss[\"']|@tailwind\b", text):
            prefixes.update(TAILWIND_PREFIXES)
        scanned_dirs.add(p.parent)
        for spec in re.findall(r"@import\s+(?:url\()?[\s\"']([^\"')]+)", text):
            target = _resolve_import(spec, p.parent)
            if target:
                queue.append(target)
        for href in re.findall(r"<link[^>]+href=[\"']([^\"']+\.css)[\"']", text):
            target = _resolve_import(href, p.parent)
            if target:
                queue.append(target)
    # same-dir CSS (globals.css next to the component) + workspace packages
    for d in scanned_dirs:
        queue += sorted(d.glob("*.css")) + sorted(d.glob("*.scss"))
    roots = set()
    for d in scanned_dirs:
        roots.update(_workspace_dirs(d))
    css_budget, src_budget = 600, 600
    for root in roots:
        for dirpath, dirnames, filenames in os.walk(root):
            dirnames[:] = sorted(x for x in dirnames if x not in SKIP_DIRS)
            for fn in sorted(filenames):
                q = Path(dirpath) / fn
                if q.suffix.lower() in {".css", ".scss"} and css_budget > 0:
                    css_budget -= 1
                    queue.append(q)
                elif q.suffix.lower() in {".ts", ".tsx", ".js", ".jsx", ".mjs"} and src_budget > 0:
                    src_budget -= 1
                    text = _read(q)
                    if "next/font" in text:
                        defined.update(NEXT_FONT_VAR.findall(text))
    while queue:
        absorb_css(queue.pop())
    return {"defined": defined, "prefixes": tuple(sorted(prefixes)), "focus": focus}


def scan_paths(paths) -> list:
    ctx = collect_context(paths)
    return [scan(p, ctx["defined"], ctx["prefixes"], ctx["focus"]) for p in paths]


def run_fixtures():
    base = Path(__file__).resolve().parent / "fixtures"
    checks = []

    def check(name, ok):
        checks.append(ok)
        print(f"fixture {name}: {'PASS' if ok else 'FAIL'}")

    def msgs(results):
        return [f["message"] for r in results for f in r["findings"]]

    bad = scan(base / "frontend-density" / "bad.tsx")
    good = scan(base / "frontend-density" / "good.tsx")
    has = lambda r: any("absolute-density" in f["message"] for f in r["findings"])
    check("frontend-density/bad (rejected)", has(bad))
    check("frontend-density/good (clean)", not has(good))

    fx = base / "frontend-issue39"
    web = fx / "good" / "apps" / "web"
    good_files = [web / "app" / "page.tsx", web / "app" / "page.module.css",
                  web / "components" / "Header.tsx"]
    gm = msgs(scan_paths(good_files))
    # CSS-comment <select>, honeypot tabIndex={-1}/aria-hidden/autocomplete,
    # img ref-arrow alt="", workspace-package + @import + next/font vars,
    # global-CSS focus, partial with 0 <h1>, token-layer hex/px spacing.
    for label, needle in [("label", "without label"), ("alt", "without alt"),
                          ("token", "never defined"), ("focus", "focus"),
                          ("states-h1", "<h1>"), ("magic", "magic")]:
        check(f"frontend-issue39/good no {label} finding",
              not any(needle in m for m in gm))
    bad_files = sorted(p for p in (fx / "bad").rglob("*") if p.suffix in EXTS)
    bm = msgs(scan_paths(bad_files))
    for label, needle in [("label", "without label"), ("alt", "without alt"),
                          ("token", "never defined"), ("focus", "focus"),
                          ("states-h1", "<h1>"), ("magic-hex", "magic hex"),
                          ("magic-px", "magic size")]:
        check(f"frontend-issue39/bad keeps {label} finding",
              any(needle in m for m in bm))
    return 0 if all(checks) else 1


def main(argv):
    if "--fixtures" in argv: return run_fixtures()
    if "--help" in argv or "-h" in argv:
        print(__doc__)
        return 0
    flags = {a for a in argv if a.startswith("--")}
    paths = []
    for a in argv:
        if a.startswith("--"): continue
        p = Path(a).expanduser()
        if p.is_dir(): paths += sorted(q for q in p.rglob("*") if q.suffix in EXTS)
        elif p.is_file(): paths.append(p)
        else: print(f"not found: {a}", file=sys.stderr); return 2
    if not paths: print(__doc__); return 2
    # Token layer may live in a sibling/workspace package file, focus in
    # global CSS: aggregate context before judging any single file.
    results = scan_paths(paths)
    if "--json" in flags:
        print(json.dumps(results, indent=2))
    elif "--markdown" in flags:
        cols = [("lines","Lines"),("div_span","div/span"),("semantic","Semantic"),("buttons","<button>"),
                ("absolute","absolute"),("inline_styles","Inline styles"),("magic_hex","Magic hex"),
                ("magic_sizes_gt2","Magic sizes >2"),("vars_defined","Vars defined"),
                ("vars_used_unique","Vars used"),("aria_attrs","aria-*")]
        print("| Metric | " + " | ".join(Path(r["file"]).name for r in results) + " |")
        print("|---|" + "---|" * len(results))
        for k, label in cols:
            print(f"| {label} | " + " | ".join(str(r[k]) for r in results) + " |")
        print(f"| Undefined vars | " + " | ".join(str(len(r["vars_undefined"])) for r in results) + " |")
        for r in results:
            print(f"\n**{Path(r['file']).name}**")
            for f in r["findings"]: print(f"- [{f['severity']}] {f['message']}")
            if not r["findings"]: print("- no findings")
    elif "--summary" in flags:
        # token-cheap: only files with findings + one count line
        n = sum(len(r["findings"]) for r in results)
        for r in results:
            for f in r["findings"]:
                print(f"{r['file']}: [{f['severity']}] {f['message']}")
        print(f"frontend-lint: {len(results)} files, {n} findings")
    else:
        for r in results:
            print(f"\n{r['file']}  ({r['lines']} lines)")
            for f in r["findings"]: print(f"  [{f['severity']}] {f['message']}")
            if not r["findings"]: print("  no findings")
    blocking = any(f["severity"] == "blocking" for r in results for f in r["findings"])
    return 1 if ("--strict" in flags and blocking) else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
