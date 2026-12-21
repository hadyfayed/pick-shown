#!/usr/bin/env python3
"""svg-lint: deterministic gates for icon/logo SVG. Stdlib only."""
import argparse, re, sys, xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("file")
    ap.add_argument("--palette", default="", help="comma hex list allowed (fills/strokes)")
    ap.add_argument("--max-paths", type=int, default=24)
    ap.add_argument("--max-nodes", type=int, default=400)
    a = ap.parse_args()
    text = Path(a.file).read_text()
    root = ET.fromstring(text)
    els = list(root.iter())
    def tag(e): return e.tag.split('}')[-1]
    counts = Counter(tag(e) for e in els)
    paths = [e for e in els if tag(e) == 'path']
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
    palette = {c.strip().upper() for c in a.palette.split(',') if c.strip()}
    off = {c: n for c, n in colours.items() if palette and c not in palette}
    floors = []
    if unclosed_filled: floors.append(f"{unclosed_filled} filled path(s) not closed")
    if off: floors.append(f"off-palette colours: {off}")
    if len(paths) > a.max_paths: floors.append(f"path soup: {len(paths)} paths > {a.max_paths}")
    if nodes > a.max_nodes: floors.append(f"node soup: {nodes} commands > {a.max_nodes}")
    if vb == 'MISSING': floors.append("no viewBox")
    print(f"{a.file}: {Path(a.file).stat().st_size}B viewBox={vb}")
    print(f"  elements={dict(counts)} paths={len(paths)} path-commands={nodes} transforms={transforms}")
    print(f"  stroke-widths={dict(strokes) or 'none'} colours={dict(colours)}")
    for f in floors: print(f"  FLOOR: {f}")
    print("  PASS" if not floors else "  FAIL")
    return 1 if floors else 0

if __name__ == '__main__':
    sys.exit(main())
