#!/usr/bin/env python3
"""Logo production audit — own implementation, checks folded 2026-12-20
from kaankiziltug/logo-design-skill (MIT) concepts: live text/raster,
filters, colour count, near-miss angles, tiny details, complexity
calibration vs real-world library stats (median ~53 anchors for square
symbols, p75 ~96 — their published guide). Complements svg-lint.py
(palette/path-soup); this one judges production readiness.

Usage: logo-audit.py file.svg [more.svg ...]
Exit 1 on any FAIL.
"""
import math, re, sys
import xml.etree.ElementTree as ET
from collections import Counter

CLEAN = [0, 15, 30, 45, 60, 75, 90, 105, 120, 135, 150, 165, 180]

def local(tag): return tag.rsplit('}', 1)[-1]

def audit(path):
    raw = open(path, encoding='utf-8').read()
    root = ET.parse(path).getroot()
    els = [local(e.tag) for e in root.iter()]
    counts = Counter(els)
    findings = []
    def add(lvl, msg): findings.append((lvl, msg))

    vb = root.get('viewBox')
    vbw = None
    if not vb:
        add('FAIL', 'no viewBox — will not scale predictably')
    else:
        parts = [float(x) for x in re.split(r'[\s,]+', vb.strip())]
        vbw = parts[2]
        if abs(parts[2] - parts[3]) / max(parts[2], parts[3]) > 0.25:
            add('INFO', f'symbol aspect {parts[2]/parts[3]:.2f}:1 — near-square is the norm for symbols')
    if counts.get('text') or counts.get('tspan'):
        add('FAIL', 'live <text> — outline letterforms as paths for a master')
    if counts.get('image'):
        add('FAIL', 'embedded raster <image> — master must be pure vector')
    if counts.get('foreignObject'):
        add('FAIL', 'foreignObject — not portable')
    if counts.get('filter'):
        add('WARN', 'filter (blur/shadow/glow) — print/cutter unsafe, use flat shapes')
    if counts.get('mask'):
        add('WARN', 'mask — bake into paths for production')
    grads = counts.get('linearGradient', 0) + counts.get('radialGradient', 0)
    if grads:
        add('WARN', f'{grads} gradient(s) — must not rescue weak geometry; mono must still read')
    if not counts.get('title'):
        add('INFO', 'no <title> — add one for accessibility')
    if re.search(r'\d+\.\d{4,}', raw):
        add('INFO', 'coordinates with 4+ decimals — round to <=2dp')

    colours = Counter(c.upper() for c in re.findall(r'#[0-9a-fA-F]{6}\b', raw))
    if len(colours) > 4:
        add('WARN', f'{len(colours)} distinct colours — median real-world logo uses 2, ~75% use <=3')
    else:
        add('INFO', f'{len(colours)} distinct colours: {dict(colours)}')

    cmds = sum(len(re.findall(r'[MLHVCSQTAZmlhvcsqtaz]', e.get('d', '')))
               for e in root.iter() if local(e.tag) == 'path')
    if cmds > 194:
        add('WARN', f'{cmds} path commands — above p90 (~194) of real square symbols; simplify')
    elif cmds > 96:
        add('INFO', f'{cmds} path commands — above p75 (~96), below p90 (~194); traced-organic territory')
    else:
        add('INFO', f'{cmds} path commands — within real-world norm (median ~53, p75 ~96)')

    strokes = Counter()
    tiny = 0
    near_miss = []
    for e in root.iter():
        t = local(e.tag)
        style = (e.get('style') or '') + ';' + ';'.join(
            f'{k}:{v}' for k, v in e.attrib.items() if k in ('stroke-width',))
        for m in re.finditer(r'stroke-width\s*[:=]\s*"?([\d.]+)', style):
            strokes[m.group(1)] += 1
        if vbw:
            if t == 'circle' and float(e.get('r', 999)) * 2 < vbw / 48:
                tiny += 1
            if t == 'line':
                x1, y1, x2, y2 = (float(e.get(k, 0)) for k in ('x1', 'y1', 'x2', 'y2'))
                length = math.hypot(x2 - x1, y2 - y1)
                if length < vbw / 48:
                    tiny += 1
                elif length > vbw / 8:  # only judge long structural lines
                    ang = abs(math.degrees(math.atan2(y2 - y1, x2 - x1))) % 180
                    off = min(abs(ang - c) for c in CLEAN)
                    if 0.3 < off < 3:
                        near_miss.append(round(ang, 1))
    if len(strokes) > 3:
        add('WARN', f'{len(strokes)} stroke widths {dict(strokes)} — one weight system, few deliberate steps')
    if tiny:
        add('WARN', f'{tiny} element(s) smaller than 1/48 of canvas — vanish at 16px')
    if near_miss:
        add('WARN', f'near-miss angles (0.3-3deg off clean): {near_miss} — snap or make deliberate')

    print(f'== {path}')
    for lvl, msg in findings:
        print(f'  {lvl}: {msg}')
    fails = sum(1 for lvl, _ in findings if lvl == 'FAIL')
    print(f'  verdict: {"FAIL" if fails else "PASS"} ({fails} fail, '
          f'{sum(1 for l,_ in findings if l=="WARN")} warn)')
    return fails

if __name__ == '__main__':
    if len(sys.argv) < 2:
        print(__doc__); sys.exit(2)
    sys.exit(1 if sum(audit(p) for p in sys.argv[1:]) else 0)
