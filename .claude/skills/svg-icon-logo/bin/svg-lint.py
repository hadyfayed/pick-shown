#!/usr/bin/env python3
"""svg-lint: deterministic gates for icon/logo SVG. Stdlib only.

Accessible name is a Floor: a non-decorative SVG needs a non-empty
<title> child or aria-label / aria-labelledby on the root (role="img"
alone names nothing). Decorative art opts out explicitly with
aria-hidden="true" or role="presentation"/"none". Optimizers strip
<title>/<desc> by default in some configs — disable title/desc
removal there, or the shipped file loses its name after linting.
"""
import argparse, re, sys, tempfile, xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path

def _tag(e): return e.tag.split('}')[-1]

def accessible_name(root):
    """Return (name, decorative). Name '' = unnamed."""
    if root.get('aria-hidden') == 'true' or \
            root.get('role') in ('presentation', 'none'):
        return '', True
    label = (root.get('aria-label') or '').strip()
    if label: return label, False
    by_id = {e.get('id'): e for e in root.iter() if e.get('id')}
    for ref in (root.get('aria-labelledby') or '').split():
        el = by_id.get(ref)
        if el is not None:
            text = ''.join(el.itertext()).strip()
            if text: return text, False
    for child in root:
        if _tag(child) == 'title':
            text = ''.join(child.itertext()).strip()
            if text: return text, False
    return '', False

def lint(path, palette_arg='', max_paths=24, max_nodes=400):
    text = Path(path).read_text()
    root = ET.fromstring(text)
    els = list(root.iter())
    counts = Counter(_tag(e) for e in els)
    paths = [e for e in els if _tag(e) == 'path']
    nodes = 0; unclosed_filled = 0
    for p in paths:
        d = p.get('d', '')
        nodes += len(re.findall(r'[MLHVCSQTAZmlhvcsqtaz]', d))
        fill = p.get('fill', '')
        if fill and fill != 'none' and not re.search(r'[Zz]\s*$', d.strip()):
            unclosed_filled += 1
    strokes = Counter(e.get('stroke-width') for e in els if e.get('stroke-width'))
    colours = Counter(c.upper() for c in re.findall(r'#[0-9A-Fa-f]{6}\b', text))
    transforms = sum(1 for e in els if e.get('transform'))
    vb = root.get('viewBox', 'MISSING')
    palette = {c.strip().upper() for c in palette_arg.split(',') if c.strip()}
    off = {c: n for c, n in colours.items() if palette and c not in palette}
    name, decorative = accessible_name(root)
    floors = []
    if unclosed_filled: floors.append(f"{unclosed_filled} filled path(s) not closed")
    if off: floors.append(f"off-palette colours: {off}")
    if len(paths) > max_paths: floors.append(f"path soup: {len(paths)} paths > {max_paths}")
    if nodes > max_nodes: floors.append(f"node soup: {nodes} commands > {max_nodes}")
    if vb == 'MISSING': floors.append("no viewBox")
    if not name and not decorative:
        floors.append("no accessible name: add a non-empty <title> child or "
                      "aria-label/aria-labelledby on the root (role=\"img\" "
                      "alone names nothing), or mark decorative art "
                      "aria-hidden=\"true\"; keep title/desc stripping off "
                      "in the optimizer config")
    print(f"{path}: {Path(path).stat().st_size}B viewBox={vb}")
    print(f"  elements={dict(counts)} paths={len(paths)} path-commands={nodes} transforms={transforms}")
    print(f"  stroke-widths={dict(strokes) or 'none'} colours={dict(colours)}")
    print(f"  accessible-name={'(decorative)' if decorative else (name or 'MISSING')}")
    for f in floors: print(f"  FLOOR: {f}")
    print("  PASS" if not floors else "  FAIL")
    return 1 if floors else 0

def selftest():
    base = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" {attrs}>{inner}<path d="M2 2h20v20H2z"/></svg>'
    cases = [
        ("title child passes", base.format(attrs='', inner='<title>Mark</title>'), 0),
        ("aria-label passes", base.format(attrs='role="img" aria-label="Mark"', inner=''), 0),
        ("aria-labelledby passes", base.format(
            attrs='role="img" aria-labelledby="t"', inner='<title id="t">Mark</title>'), 0),
        ("decorative aria-hidden passes", base.format(attrs='aria-hidden="true"', inner=''), 0),
        ("decorative role passes", base.format(attrs='role="presentation"', inner=''), 0),
        ("unnamed floors", base.format(attrs='', inner=''), 1),
        ("empty title floors", base.format(attrs='', inner='<title> </title>'), 1),
        ("role=img alone floors", base.format(attrs='role="img"', inner=''), 1),
        ("desc alone floors", base.format(attrs='', inner='<desc>Mark</desc>'), 1),
    ]
    failed = 0
    with tempfile.TemporaryDirectory() as td:
        for label, svg, want in cases:
            p = Path(td) / "case.svg"; p.write_text(svg)
            import io, contextlib
            with contextlib.redirect_stdout(io.StringIO()):
                got = lint(p)
            ok = got == want
            failed += 0 if ok else 1
            print(f"  {'ok' if ok else 'FAIL'} {label}")
    print(f"svg-lint selftest: {len(cases) - failed}/{len(cases)} passed")
    return 1 if failed else 0

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("file", nargs="?")
    ap.add_argument("--palette", default="", help="comma hex list allowed (fills/strokes)")
    ap.add_argument("--max-paths", type=int, default=24)
    ap.add_argument("--max-nodes", type=int, default=400)
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest: return selftest()
    if not a.file: ap.error("file required (or --selftest)")
    return lint(a.file, a.palette, a.max_paths, a.max_nodes)

if __name__ == '__main__':
    sys.exit(main())
