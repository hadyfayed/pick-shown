#!/usr/bin/env python3
"""Merge same-style <path> elements into compound paths (own code, stdlib).
VectorCraft/PhotoCraft scene exports emit one path per shape; icons/scenes
then trip path-soup gates. Merging identical fill/stroke/opacity paths
preserves rendering for non-overlapping shapes — verify with screenshot
pixel-diff after use. Usage: svg_merge.py FILE.svg [...] (in place)"""
import re, sys
from pathlib import Path
if "--help" in sys.argv or "-h" in sys.argv or len(sys.argv) < 2:
    print(__doc__); sys.exit(0)
for name in sys.argv[1:]:
    p = Path(name); t = p.read_text()
    paths = list(re.finditer(r'<path\s+d="([^"]+)"([^>]*?)/>', t))
    groups, order = {}, []
    for m in paths:
        key = m.group(2).strip()
        if key not in groups: groups[key] = []; order.append(key)
        groups[key].append(m.group(1))
    first = {}
    def repl(m):
        key = m.group(2).strip()
        if key in first: return ""
        first[key] = 1
        return f'<path d="{" ".join(groups[key])}"{m.group(2)}/>'
    out = re.sub(r'<path\s+d="([^"]+)"([^>]*?)/>', repl, t)
    # drop zero-length L segments (export artefact: L to current point)
    def dedupe(m):
        toks = re.findall(r"([MLCZ])\s*([^MLCZ]*)", m.group(1)); keep, cur = [], None
        for cmd, args in toks:
            nums = [float(x) for x in re.findall(r"-?[\d.]+", args)]
            end = (nums[-2], nums[-1]) if len(nums) >= 2 else cur
            if cmd == "L" and end == cur: continue
            keep.append(cmd + (" " + args.strip() if args.strip() else ""))
            if cmd in "MLC": cur = end
        return f'<path d="{" ".join(keep)}"{m.group(2)}/>'
    p.write_text(re.sub(r'<path\s+d="([^"]+)"([^>]*?)/>', dedupe, out))
    print(f"{p}: {len(paths)} paths -> {len(order)} compound")
