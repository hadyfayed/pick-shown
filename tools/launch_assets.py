#!/usr/bin/env python3
"""Launch images with derived truth — counts/version never typed by hand.

Regenerates the social preview (1280x640) and Product Hunt gallery
(1270x760 x3) + thumbnail (240x240) from VERSION + site_data.facts().
The previous social preview shipped v0.3.0/37/207 long after the kit
moved on; this tool exists so that drift cannot recur silently.
Usage: launch_assets.py [--check]  (--check: fail if images are stale)
"""
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

COAL, PAPER, RED, AMBER, MUTED = (13, 15, 19), (244, 238, 226), (232, 57, 42), (242, 169, 59), (168, 158, 142)
FONTS = ["/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
         "/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf"]
FONTS_REG = ["/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
             "/usr/share/fonts/truetype/noto/NotoSans-Regular.ttf"]

def font(size, bold=True):
    from PIL import ImageFont
    for p in (FONTS if bold else FONTS_REG):
        if Path(p).exists():
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()

def mark(draw, x, y, s):
    """Deal-three glyph: three option cards, middle raised + checked."""
    w, h, gap = s * 0.30, s * 0.78, s * 0.10
    for i in range(3):
        cx = x + i * (w + gap)
        top = y - (s * 0.16 if i == 1 else 0)
        if i == 1:
            draw.rounded_rectangle([cx, top, cx + w, top + h], radius=s*0.06, fill=RED)
            draw.line([(cx + w*0.24, top + h*0.52), (cx + w*0.44, top + h*0.70),
                       (cx + w*0.78, top + h*0.30)], fill=PAPER, width=max(3, int(s*0.07)))
        else:
            draw.rounded_rectangle([cx, top, cx + w, top + h], radius=s*0.06,
                                   outline=PAPER, width=max(3, int(s*0.055)))

def canvas(w, h):
    from PIL import Image, ImageDraw
    img = Image.new("RGB", (w, h), COAL)
    d = ImageDraw.Draw(img)
    step = 64
    for gx in range(0, w, step):
        d.line([(gx, 0), (gx, h)], fill=(30, 33, 40))
    for gy in range(0, h, step):
        d.line([(0, gy), (w, gy)], fill=(30, 33, 40))
    return img, d

def social(f):
    img, d = canvas(1280, 640)
    d.rectangle([0, 0, 1280, 64], fill=RED)
    d.text((48, 16), f"MIT  ·  v{f['version']}", font=font(30), fill=PAPER)
    t = "Human picks. Agent builds."
    d.text((1280 - 48 - d.textlength(t, font=font(30)), 16), t, font=font(30), fill=PAPER)
    mark(d, 56, 128, 84)
    d.text((210, 118), "Pick Shown", font=font(64), fill=PAPER)
    d.text((52, 248), "Options ", font=font(104), fill=PAPER)
    x = 52 + d.textlength("Options ", font=font(104))
    d.text((x, 248), "picked,", font=font(104), fill=RED)
    d.text((52, 362), "not assumed.", font=font(104), fill=PAPER)
    d.rectangle([56, 500, 556, 512], fill=AMBER)
    d.text((52, 532), f"{f['core']} core routers  ·  {len(f['pulled'])} pulled-in skills  ·  {f['rules']} detector rules",
           font=font(30), fill=PAPER)
    d.text((52, 580), "Idea to product for AI agents — EN / AR", font=font(28, bold=False), fill=MUTED)
    return img

def gallery(f, headline, sub, accent_word=None):
    img, d = canvas(1270, 760)
    mark(d, 64, 72, 72)
    d.text((196, 66), "Pick Shown", font=font(52), fill=PAPER)
    y = 240
    for line in headline:
        d.text((60, y), line, font=font(88), fill=PAPER)
        y += 104
    d.rectangle([64, y + 18, 464, y + 30], fill=AMBER)
    d.text((60, y + 58), sub, font=font(32, bold=False), fill=MUTED)
    d.text((60, 700), f"MIT  ·  v{f['version']}  ·  github.com/hadyfayed/pick-shown",
           font=font(26, bold=False), fill=MUTED)
    return img

def thumb():
    from PIL import Image, ImageDraw
    img = Image.new("RGB", (240, 240), RED)
    d = ImageDraw.Draw(img)
    # white glyph on red plate (favicon treatment A)
    global PAPER
    s, x, y = 150, 32, 62
    w, h, gap = s * 0.30, s * 0.78, s * 0.10
    for i in range(3):
        cx = x + i * (w + gap)
        top = y - (s * 0.16 if i == 1 else 0)
        if i == 1:
            d.rounded_rectangle([cx, top, cx + w, top + h], radius=9, fill=(255, 255, 255))
            d.line([(cx + w*0.24, top + h*0.52), (cx + w*0.44, top + h*0.70),
                    (cx + w*0.78, top + h*0.30)], fill=RED, width=10)
        else:
            d.rounded_rectangle([cx, top, cx + w, top + h], radius=9,
                                outline=(255, 255, 255), width=8)
    return img

def outputs(root=ROOT):
    import site_data
    f = site_data.facts(root)
    return f, {
        "brand/derived/social-preview.png": social(f),
        "docs/assets/social-preview.png": social(f),
        "docs/launch/assets/ph-gallery-1.png": gallery(
            f, ["Options picked,", "not assumed."],
            "Your agent shows numbered options. You pick. It builds."),
        "docs/launch/assets/ph-gallery-2.png": gallery(
            f, ["Idea to product.", "Design included."],
            "Discovery, copy EN/AR, identity, design, code, deploy — gated."),
        "docs/launch/assets/ph-gallery-3.png": gallery(
            f, [f"{f['rules']} rules floor", "what agents skip."],
            f"{f['core']} core routers · {len(f['pulled'])} pinned pulled-in skills · MIT"),
        "docs/launch/assets/ph-thumbnail.png": thumb(),
    }

def main():
    if "--help" in sys.argv or "-h" in sys.argv:
        print(__doc__); return 0
    check = "--check" in sys.argv
    f, outs = outputs()
    stale = []
    for rel, img in outs.items():
        p = ROOT / rel
        if check:
            import io
            buf = io.BytesIO(); img.save(buf, "PNG")
            if not p.exists() or p.read_bytes() != buf.getvalue():
                stale.append(rel)
        else:
            p.parent.mkdir(parents=True, exist_ok=True)
            img.save(p, "PNG")
            print("wrote", rel, img.size)
    if check and stale:
        print("STALE launch images (run tools/launch_assets.py):", *stale, sep="\n  ")
        return 1
    print(f"launch assets {'current' if check else 'generated'}: v{f['version']} "
          f"{f['core']} core / {len(f['pulled'])} pulled / {f['rules']} rules")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
