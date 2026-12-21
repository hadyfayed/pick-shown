#!/usr/bin/env python3
"""Generate labelled placeholder product/dashboard imagery (SVG, code route).

Real imagery route (references/imagery.md): real screenshot > VectorCraft
vector scene > PhotoCraft layered composite > this placeholder. Never
ship placeholder as if real; label is baked into the SVG."""
import argparse, sys

def svg(w, h, label, kind):
    bars = "".join(
        f'<rect x="{60+i*(w-120)//7}" y="{h-80-v}" width="{(w-120)//10}" '
        f'height="{v}" rx="8" fill="#6c4cf1" opacity="{0.45+i*0.08:.2f}"/>'
        for i, v in enumerate([60, 90, 70, 120, 100, 150, 130]))
    kpis = "".join(
        f'<rect x="{40+i*(w-80)//3}" y="70" width="{(w-120)//3}" height="70" rx="14" fill="#f7f5ff"/>'
        f'<text x="{60+i*(w-80)//3}" y="112" font-size="22" fill="#475467">[KPI]</text>'
        for i in range(3))
    body = (kpis + bars) if kind == "dashboard" else (
        f'<circle cx="{w//2}" cy="{h//2-20}" r="{min(w,h)//5}" fill="#f7f5ff"/>'
        f'<rect x="{w//4}" y="{h-110}" width="{w//2}" height="18" rx="9" fill="#e4e7ec"/>')
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" '
            f'viewBox="0 0 {w} {h}"><rect width="{w}" height="{h}" rx="20" fill="#fff" '
            f'stroke="#e4e7ec"/><circle cx="28" cy="28" r="7" fill="#f04438"/>'
            f'<circle cx="52" cy="28" r="7" fill="#f79009"/><circle cx="76" cy="28" r="7" fill="#12b76a"/>'
            f'{body}<text x="{w//2}" y="{h-24}" text-anchor="middle" font-size="18" '
            f'fill="#475467">[PLACEHOLDER: {label}]</text></svg>\n')

def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("out"); ap.add_argument("--label", default="product image")
    ap.add_argument("--kind", choices=["dashboard","product"], default="dashboard")
    ap.add_argument("--width", type=int, default=960)
    ap.add_argument("--height", type=int, default=600)
    a = ap.parse_args()
    open(a.out, "w").write(svg(a.width, a.height, a.label, a.kind))
    print(f"ok: {a.out}"); return 0

if __name__ == "__main__":
    sys.exit(main())
