#!/usr/bin/env python3
"""Deterministic frontend/codegen lint. Stdlib only, no network, no telemetry.

Scans .tsx/.jsx/.ts/.js/.html/.vue/.svelte/.css/.scss for the mechanical
failures generated and hand-written UI code share: magic colours/sizes,
undefined design tokens, div soup, absolute-positioning abuse, missing
alt/labels/focus/states. It is a floor checker, not a reviewer: it cannot
judge contrast pairs, reading order, or whether a component API is sane.
Pair it with the frontend_code_review skill checklist.

Usage:
  frontend-lint.py FILE... [--json|--markdown] [--strict]
Exit: 0 clean/advisory, 1 with --strict when blocking findings exist, 2 usage.
"""
import json, re, sys
from pathlib import Path

EXTS = {".tsx", ".jsx", ".ts", ".js", ".html", ".vue", ".svelte", ".css", ".scss"}
SEMANTIC = "main header footer nav section article aside h1 h2 h3 h4 h5 h6 ul ol li button a form label table figure figcaption blockquote address search".split()
NUMERIC_STYLE = r"(?:width|height|left|right|top|bottom|fontSize|lineHeight|borderRadius|gap|padding|margin|inset)\s*:\s*(-?\d+(?:\.\d+)?)\b"

def scan(path: Path, extra_defined=()) -> dict:
    t = path.read_text(errors="replace")
    lines = t.splitlines()
    # token definitions: --name: value;  (CSS, @theme, inline <style>)
    defined = dict(re.findall(r"(--[\w-]+)\s*:\s*([^;}\n]+)", t))
    # var(--x, fallback) is defined-by-fallback, not undefined
    used = [m.group(1) for m in re.finditer(r"var\(\s*(--[\w-]+)\s*(,)?", t) if not m.group(2)]
    # hex on a definition line is a token value, not a magic colour
    def_lines = {i for i, l in enumerate(lines) if re.search(r"--[\w-]+\s*:", l)}
    magic_hex, token_hex = [], []
    for i, l in enumerate(lines):
        for h in re.findall(r"#[0-9a-fA-F]{3,8}\b", l):
            (token_hex if i in def_lines else magic_hex).append(h.upper())
    px = [float(x) for x in re.findall(r"(-?\d+(?:\.\d+)?)px\b", t)]
    numeric = [float(x) for x in re.findall(NUMERIC_STYLE, t)]
    tags = re.findall(r"<([a-z][a-z0-9]*)\b", t)
    divs = tags.count("div") + tags.count("span")
    semantic = sum(tags.count(s) for s in SEMANTIC)
    imgs = re.findall(r"<img\b[^>]*>", t, re.I)
    input_matches = list(re.finditer(r"<(?:input|select|textarea)\b[^>]*>", t, re.I))
    inputs = [m.group(0) for m in input_matches]
    label_fors = set(re.findall(r'<label[^>]*\bfor(?:Name)?=["\']([^"\']+)', t))
    # wrapping <label>…<input>…</label> is a valid label association
    label_spans = [(m.start(), m.end()) for m in re.finditer(r"<label\b[^>]*>.*?</label>", t, re.I|re.S)]
    def unlabelled(match):
        tag = match.group(0)
        if re.search(r"aria-label|aria-labelledby|type=[\"'](?:hidden|submit|button)", tag): return False
        # honeypot: aria-hidden + removed from tab order is not a user control
        if 'aria-hidden="true"' in tag and 'tabindex="-1"' in tag: return False
        if any(a <= match.start() < b for a, b in label_spans): return False
        m = re.search(r'\bid=["\']([^"\']+)', tag)
        return not (m and m.group(1) in label_fors)
    headings = [int(h[1]) for h in tags if re.fullmatch(r"h[1-6]", h)]
    findings = []  # (severity, message)
    undef = sorted(set(used) - set(defined) - set(extra_defined))
    if undef: findings.append(("blocking", f"{len(undef)} token var(s) used but never defined: {', '.join(undef[:8])}"))
    no_alt = [i for i in imgs if not re.search(r"\balt\s*=", i)]
    if no_alt: findings.append(("blocking", f"{len(no_alt)} <img> without alt"))
    no_label = [m.group(0) for m in input_matches if unlabelled(m)]
    if no_label: findings.append(("blocking", f"{len(no_label)} form control(s) without label/aria-label"))
    if re.search(r"outline\s*:\s*(?:none|0)\b", t) and "focus" not in t:
        findings.append(("blocking", "outline removed with no :focus replacement anywhere"))
    pos_tab = re.findall(r'tabIndex=\{?[1-9]|tabindex=["\'][1-9]', t)
    if pos_tab: findings.append(("blocking", f"{len(pos_tab)} positive tabindex (breaks natural order)"))
    abs_n = len(re.findall(r"position\s*:\s*['\"]?absolute", t)) + len(re.findall(r'(?<![\w-])absolute(?![\w-])', t)) if path.suffix.lower() in {".tsx",".jsx",".html",".vue",".svelte"} else len(re.findall(r"position\s*:\s*['\"]?absolute", t))
    # Transcription density: canvas coordinates copied layer-by-layer.
    # Density (share of elements absolutely placed), not raw count —
    # 6 absolutes in a 12-element screen is transcription; 6 in a
    # 300-element app shell is overlays.
    if abs_n >= 5 and tags and abs_n / max(len(tags), 1) >= 0.25:
        findings.append(("major", f"absolute-density transcription: {abs_n} absolute placements = {abs_n/len(tags):.0%} of {len(tags)} elements — layout transcribed from canvas coordinates, not flow; rebuild with flex/grid + tokens"))
    if abs_n >= 10: findings.append(("major", f"{abs_n} position:absolute — layout is coordinates, not flow; breaks resize/zoom/text growth"))
    if divs and semantic == 0: findings.append(("major", f"div/span only ({divs}), zero semantic elements"))
    elif divs > 3 * max(semantic, 1): findings.append(("major", f"div soup: {divs} div/span vs {semantic} semantic elements"))
    click_div = len(re.findall(r"<(?:div|span|p)\b[^>]*\bonClick", t))
    if click_div: findings.append(("major", f"{click_div} click handler(s) on non-interactive elements (use <button>/<a>)"))
    buttons, links = tags.count("button"), tags.count("a")
    # focus/state styles may live in a linked local stylesheet, not inline
    css_text = t
    if path.suffix.lower() in {".html", ".htm"}:
        for href in [l for l in re.findall(r"<link[^>]*>", t, re.I) if re.search(r'rel=["\']stylesheet["\']', l, re.I)]:
            m = re.search(r'href=["\']([^"\']+)', href)
            if m and not re.match(r"(?:https?:)?//", m.group(1)):
                rel = m.group(1).split("?")[0].lstrip("/")
                css = next((a / rel for a in [path.parent, *path.parents] if (a / rel).is_file()), path.parent / rel)
                if css.is_file(): css_text += "\n" + css.read_text(errors="replace")
    states = {s: len(re.findall(rf":{s}\b|{s}:", css_text)) for s in ("hover", "focus", "focus-visible", "active", "disabled")}
    if (buttons or links or click_div) and states["focus"] + states["focus-visible"] == 0:
        findings.append(("major", "interactive elements but no :focus/:focus-visible style"))
    if magic_hex: findings.append(("minor", f"{len(magic_hex)} magic hex literal(s), {len(set(magic_hex))} unique — should be tokens"))
    magic_px = [p for p in px + numeric if abs(p) > 2]
    if len(magic_px) >= 20: findings.append(("minor", f"{len(magic_px)} magic size literal(s) >2px (px + numeric style props), {len(set(magic_px))} unique"))
    arb = re.findall(r"\[[^\]]*(?:px|#)[^\]]*\]", t)
    if arb: findings.append(("minor", f"{len(arb)} Tailwind arbitrary value(s) bypassing the theme, e.g. {arb[0][:40]}"))
    action_like = len(re.findall(r'(?:data-layer|className|class)=["\'][^"\']*(?:button|btn|cta|nav|tab|action|see-all|send)[^"\']*["\']', t, re.I))
    if action_like and buttons + links == 0:
        findings.append(("major", f"{action_like} action/nav-looking layer(s) but zero <button>/<a> — actions are inert divs/p, unreachable by keyboard/AT"))
        if states["focus"] + states["focus-visible"] == 0:
            findings.append(("major", "no :focus/:focus-visible, :hover or :active states defined for those actions"))
    if re.search(r"<ul\b[^>]*>\s*<(?:div|p)\b", t):
        findings.append(("major", "<ul> whose first child is not <li> — invalid list semantics"))
    if not headings and len(tags) > 20:
        findings.append(("minor", "no heading elements at all — screen-reader outline is empty"))
    if headings and headings.count(1) != 1: findings.append(("minor", f"{headings.count(1)} <h1> (want exactly 1 per page/screen)"))
    if any(b > a + 1 for a, b in zip(headings, headings[1:])): findings.append(("minor", "heading level skipped"))
    if not re.search(r"@media|@container|\b(?:sm|md|lg|xl):", t) and abs_n >= 10:
        findings.append(("minor", "no media/container query or responsive variant — single fixed size"))
    return {
        "file": str(path), "lines": len(lines), "bytes": len(t.encode()),
        "div_span": divs, "semantic": semantic, "buttons": buttons, "links": links,
        "absolute": abs_n, "inline_styles": len(re.findall(r"style\s*=\s*\{\{|style=[\"']", t)),
        "magic_hex": len(magic_hex), "magic_hex_unique": len(set(magic_hex)),
        "token_hex_defs": len(token_hex),
        "px_literals": len(px), "numeric_style_props": len(numeric),
        "magic_sizes_gt2": len(magic_px),
        "vars_defined": len(defined), "vars_used_unique": len(set(used)),
        "vars_undefined": undef, "vars_unused": sorted(set(defined) - set(used)),
        "img_no_alt": len(no_alt), "inputs_no_label": len(no_label),
        "aria_attrs": len(re.findall(r"\baria-[\w-]+", t)), "roles": len(re.findall(r'\brole=', t)),
        "states": states, "media_queries": len(re.findall(r"@media|@container", t)),
        "important": t.count("!important"),
        "findings": [{"severity": s, "message": m} for s, m in findings],
    }

def run_fixtures():
    base = Path(__file__).resolve().parent / "fixtures" / "frontend-density"
    bad = scan(base / "bad.tsx"); good = scan(base / "good.tsx")
    has = lambda r: any("absolute-density" in f["message"] for f in r["findings"])
    ok = has(bad) and not has(good)
    print(f"fixture frontend-density/bad: {'PASS (rejected)' if has(bad) else 'FAIL'}")
    print(f"fixture frontend-density/good: {'PASS (clean)' if not has(good) else 'FAIL'}")
    return 0 if ok else 1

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
    # Token layer may live in a sibling file (assets/tokens.css linked
    # before site.css): definitions union across the scanned set, plus
    # stylesheets linked from scanned HTML, before judging undefined.
    union = set()
    for p in paths:
        txt = p.read_text(errors="replace")
        union |= {m.group(1) for m in re.finditer(r"(--[\w-]+)\s*:", txt)}
        for href in re.findall(r'<link[^>]+href=["\']([^"\']+\.css)["\']', txt):
            linked = (p.parent / href.lstrip("/")).resolve() if not href.startswith("http") else None
            if linked and linked.exists():
                union |= {m.group(1) for m in re.finditer(r"(--[\w-]+)\s*:", linked.read_text(errors="replace"))}
    results = [scan(p, union) for p in paths]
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
