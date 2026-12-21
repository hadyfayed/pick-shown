#!/usr/bin/env python3
"""PhotoCraft cost-reduction ops: one quiet call per job instead of
catalogue dumps (1040 cmds / ~480KB JSON), per-file info and per-size
convert calls an agent would otherwise read. Exact pixel work is PIL
(code stays primary for exact hexes; never hue replaceColor for brand
colours). PSD layer census / PSD flatten use the PINNED CLI only (kit
apps/ opt-in fetch, $PHOTOCRAFT_CLI, or PATH) after a --version pin
check (0.24.6) — never downloads, never runs unpinned upstream.
Absent app/PIL = labelled fallback or fail-closed, never silent.

  pc_ops.py census FILE...          size/mode/top colours; PSD layers
                                    via pinned CLI info, else labelled
  pc_ops.py recolour IN... --map '#A=#B' [--map ...] --out-dir DIR
  pc_ops.py composite --bg IMG --fg IMG --out OUT [--size 1200x630]
            [--fit cover|contain] [--fg-scale 0.6] [--pos cx,cy]
  pc_ops.py fit IN... --out-dir DIR --size WxH
            [--mode crop|contain|stretch] [--bg '#0B0F13']
  pc_ops.py export IN... --out-dir DIR [--formats png,jpg,webp]
            [--sizes 1200,600]      widths, aspect kept
  pc_ops.py diff A B [--expect '#HEX']  pixel-diff QA, exact counts
  pc_ops.py sheet IN... --out OUT [--cols 4] [--thumb 256]
  pc_ops.py commands [--filter X|--id ID|--out FILE]  cheatsheet/lookup
  pc_ops.py fixtures                self-test, passes with no app

Global: --summary, --cli PATH, --allow-unpinned, --force, --manifest.
Batch ops write ops-manifest.json + .ops-cache.json in the out-dir;
unchanged inputs (sha256+params) skip. Shared helpers: tools/vc_ops.py.
Guide: references/artcraft-ops.md; cheatsheet references/pc-commands.md.
"""
import argparse, collections, json, os, sys, tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from vc_ops import (Job, cli_ok, emit, find_cli, norm_hex, op_commands,
                    parse_map, pil, run_cli)  # noqa: E402

def need_pil():
    Image, ImageDraw = pil()
    if not Image:
        sys.exit("PIL ABSENT: install Pillow or use pinned PhotoCraft "
                 "convert per file (labelled, fail-closed here)")
    return Image, ImageDraw

def load_raster(a, path, tmp=None):
    """PIL image; PSD/PSB flattened via pinned CLI convert first."""
    Image, _ = need_pil()
    if path.lower().endswith((".psd", ".psb", ".pcraft")):
        cli = None if getattr(a, "no_app", False) else find_cli("photocraft", a.cli)
        ok, label = ((False, "--no-app") if getattr(a, "no_app", False)
                     else cli_ok("photocraft", cli, a.allow_unpinned))
        if not ok:
            sys.exit(f"{os.path.basename(path)}: layered format needs pinned "
                     f"PhotoCraft to flatten — {label} (fail-closed)")
        out = os.path.join(tmp or tempfile.mkdtemp(), "flat.png")
        r, _ = run_cli([cli, "convert", path, out])
        if r.returncode != 0 or not os.path.exists(out):
            sys.exit(f"photocraft convert failed rc={r.returncode}: "
                     f"{(r.stderr or r.stdout)[:300]}")
        path = out
    im = Image.open(path)
    im.load()
    return im

def top_colours(im, n=6):
    small = im.convert("RGBA")
    if max(small.size) > 512:
        small.thumbnail((512, 512))
    c = collections.Counter()
    for px in small.getdata():
        if px[3] > 128:
            c["#%02X%02X%02X" % px[:3]] += 1
    return c.most_common(n)

def op_census(a):
    Image, _ = need_pil()
    lines = []
    for p in a.files:
        if p.lower().endswith((".psd", ".psb", ".pcraft")):
            cli = None if a.no_app else find_cli("photocraft", a.cli)
            ok, label = ((False, "--no-app") if a.no_app
                         else cli_ok("photocraft", cli, a.allow_unpinned))
            if ok:
                r, ms = run_cli([cli, "info", "--compact", p])
                if r.returncode == 0:
                    d = json.loads(r.stdout)
                    layers = d.get("layers") or []
                    kinds = collections.Counter(
                        l.get("kind", "?") for l in layers)
                    names = ",".join(
                        f"{l.get('name')}:{l.get('kind')}"
                        f"{'' if l.get('visible', True) else '(hidden)'}"
                        for l in layers[:12])
                    lines.append(
                        f"{os.path.basename(p)} {os.path.getsize(p)}B "
                        f"{d.get('width')}x{d.get('height')} depth={d.get('depth')} "
                        f"layers={len(layers)} {dict(kinds)} [{names}] "
                        f"engine=photocraft ({label}) {ms}ms")
                    continue
                label += f"; info rc={r.returncode}"
            im = Image.open(p)  # composite only, say so
            lines.append(f"{os.path.basename(p)} {os.path.getsize(p)}B "
                         f"{im.width}x{im.height} mode={im.mode} "
                         f"layers=UNVERIFIED [{label}] top={top_colours(im)}")
        else:
            im = load_raster(a, p)
            alpha = im.convert("RGBA").getchannel("A").getextrema()
            lines.append(f"{os.path.basename(p)} {os.path.getsize(p)}B "
                         f"{im.width}x{im.height} mode={im.mode} "
                         f"alpha={alpha} top={top_colours(im)}")
    emit(lines, a.summary)

def op_recolour(a):
    Image, _ = need_pil()
    mapping = parse_map(a.map)
    job = Job("pc.recolour", a.out_dir, {"map": mapping}, a.manifest, a.force)
    lines = []
    for p in a.files:
        stem = os.path.splitext(os.path.basename(p))[0]
        out = os.path.join(a.out_dir, stem + ".png")
        _, hit = job.cached([p], [out])
        if hit:
            lines.append(f"{stem} cache-hit -> {out}")
            job.record([p], [out], "cache", True); continue
        im = load_raster(a, p).convert("RGBA")
        lut = {tuple(int(k[i:i + 2], 16) for i in (1, 3, 5)):
               tuple(int(v[i:i + 2], 16) for i in (1, 3, 5))
               for k, v in mapping.items()}
        counts = collections.Counter()
        data = []
        for px in im.getdata():
            if px[:3] in lut and px[3] > 0:
                counts[px[:3]] += 1
                data.append(lut[px[:3]] + (px[3],))
            else:
                data.append(px)
        im.putdata(data)
        im.save(out)
        parts = []
        for old, new in mapping.items():
            rgb = tuple(int(old[i:i + 2], 16) for i in (1, 3, 5))
            parts.append(f"{old}->{new}x{counts[rgb]}px"
                         + (" ABSENT" if counts[rgb] == 0 else ""))
        lines.append(f"{stem} -> {out} " + " ".join(parts))
        job.record([p], [out], "PIL-exact", False,
                   {"counts": {k: counts[tuple(int(k[i:i + 2], 16)
                                                for i in (1, 3, 5))]
                               for k in mapping}})
    job.flush()
    emit(lines, a.summary)

def fit_image(im, size, mode, bg):
    Image, _ = need_pil()
    W, H = size
    im = im.convert("RGBA")
    if mode == "stretch":
        return im.resize((W, H))
    scale = (max if mode == "crop" else min)(W / im.width, H / im.height)
    nw, nh = max(1, round(im.width * scale)), max(1, round(im.height * scale))
    resized = im.resize((nw, nh))
    if mode == "crop":
        x, y = (nw - W) // 2, (nh - H) // 2
        return resized.crop((x, y, x + W, y + H))
    canvas = Image.new("RGBA", (W, H),
                       tuple(int(bg[i:i + 2], 16) for i in (1, 3, 5)) + (255,))
    canvas.alpha_composite(resized, ((W - nw) // 2, (H - nh) // 2))
    return canvas

def parse_size(s):
    try:
        w, h = s.lower().split("x")
        return int(w), int(h)
    except Exception:
        sys.exit(f"--size needs WxH, got {s!r}")

def op_composite(a):
    Image, _ = need_pil()
    size = parse_size(a.size)
    out_dir = os.path.dirname(os.path.abspath(a.out))
    job = Job("pc.composite", out_dir,
              {"size": a.size, "fit": a.fit, "fg_scale": a.fg_scale,
               "pos": a.pos}, a.manifest, a.force)
    _, hit = job.cached([a.bg, a.fg], [a.out])
    if hit:
        emit([f"composite cache-hit -> {a.out}"], a.summary)
        job.record([a.bg, a.fg], [a.out], "cache", True); job.flush(); return
    canvas = fit_image(load_raster(a, a.bg), size,
                       "crop" if a.fit == "cover" else "contain", a.bg_colour)
    fg = load_raster(a, a.fg).convert("RGBA")
    tw = max(1, round(size[0] * a.fg_scale))
    fg = fg.resize((tw, max(1, round(fg.height * tw / fg.width))))
    cx, cy = (float(v) for v in a.pos.split(","))
    x = round(size[0] * cx - fg.width / 2)
    y = round(size[1] * cy - fg.height / 2)
    canvas.alpha_composite(fg, (x, y))
    canvas.convert("RGB").save(a.out) if a.out.lower().endswith(
        (".jpg", ".jpeg")) else canvas.save(a.out)
    job.record([a.bg, a.fg], [a.out], "PIL", False)
    job.flush()
    emit([f"composite {a.size} fit={a.fit} fg@{x},{y} {fg.width}x{fg.height} "
          f"-> {a.out} {os.path.getsize(a.out)}B"], a.summary)

def op_fit(a):
    size = parse_size(a.size)
    job = Job("pc.fit", a.out_dir, {"size": a.size, "mode": a.mode,
                                    "bg": a.bg}, a.manifest, a.force)
    lines = []
    for p in a.files:
        stem = os.path.splitext(os.path.basename(p))[0]
        out = os.path.join(a.out_dir, f"{stem}-{a.size}.png")
        _, hit = job.cached([p], [out])
        if hit:
            lines.append(f"{stem} cache-hit")
            job.record([p], [out], "cache", True); continue
        fit_image(load_raster(a, p), size, a.mode, a.bg).save(out)
        lines.append(f"{stem} -> {out} {a.mode} {a.size}")
        job.record([p], [out], "PIL", False)
    job.flush()
    emit(lines, a.summary)

def op_export(a):
    formats = [f.strip().lower() for f in a.formats.split(",")]
    widths = [int(s) for s in a.sizes.split(",")] if a.sizes else [None]
    job = Job("pc.export", a.out_dir, {"formats": formats, "sizes": widths},
              a.manifest, a.force)
    lines = []
    for p in a.files:
        stem = os.path.splitext(os.path.basename(p))[0]
        outs = [os.path.join(a.out_dir, f"{stem}" +
                             (f"-{w}" if w else "") + f".{f}")
                for w in widths for f in formats]
        _, hit = job.cached([p], outs)
        if hit:
            lines.append(f"{stem} cache-hit {len(outs)} files")
            job.record([p], outs, "cache", True); continue
        im = load_raster(a, p).convert("RGBA")
        for w in widths:
            sized = im if not w else im.resize(
                (w, max(1, round(im.height * w / im.width))))
            for f in formats:
                out = os.path.join(a.out_dir, f"{stem}" +
                                   (f"-{w}" if w else "") + f".{f}")
                (sized.convert("RGB") if f in ("jpg", "jpeg") else sized).save(out)
        lines.append(f"{stem} -> {len(outs)} files "
                     f"({','.join(os.path.basename(o) for o in outs)})")
        job.record([p], outs, "PIL", False)
    job.flush()
    emit(lines, a.summary)

def op_diff(a):
    Image, _ = need_pil()
    ia = load_raster(a, a.a).convert("RGBA")
    ib = load_raster(a, a.b).convert("RGBA")
    if ia.size != ib.size:
        emit([f"diff SIZE-DIFF A={ia.size} B={ib.size} (resize first: pc_ops fit)"],
             a.summary)
        sys.exit(2)
    da, db = list(ia.getdata()), list(ib.getdata())
    diff = [max(abs(x - y) for x, y in zip(pa, pb))
            for pa, pb in zip(da, db)]
    n_diff = sum(1 for d in diff if d > 0)
    line = (f"diff {ia.width}x{ia.height} differing={n_diff}px "
            f"({100 * n_diff / max(len(diff), 1):.2f}%) "
            f"max-delta={max(diff, default=0)} "
            f"mean-delta={sum(diff) / max(len(diff), 1):.3f}")
    for exp in a.expect or []:
        hx = norm_hex(exp)
        rgb = tuple(int(hx[i:i + 2], 16) for i in (1, 3, 5))
        line += (f" {hx}:A={sum(1 for p in da if p[:3] == rgb)}px"
                 f",B={sum(1 for p in db if p[:3] == rgb)}px")
    emit([line], a.summary)

def op_sheet(a):
    Image, ImageDraw = need_pil()
    out_dir = os.path.dirname(os.path.abspath(a.out))
    job = Job("pc.sheet", out_dir, {"cols": a.cols, "thumb": a.thumb},
              a.manifest, a.force)
    _, hit = job.cached(a.files, [a.out])
    if hit:
        emit([f"sheet cache-hit -> {a.out}"], a.summary)
        job.record(a.files, [a.out], "cache", True); job.flush(); return
    rows = (len(a.files) + a.cols - 1) // a.cols
    pad, label_h = 10, 18
    cell_w, cell_h = a.thumb + pad, a.thumb + label_h + pad
    sheet = Image.new("RGBA", (a.cols * cell_w + pad, rows * cell_h + pad),
                      (40, 40, 40, 255))
    d = ImageDraw.Draw(sheet)
    for i, p in enumerate(a.files):
        im = load_raster(a, p).convert("RGBA")
        im.thumbnail((a.thumb, a.thumb))
        x = pad + (i % a.cols) * cell_w
        y = pad + (i // a.cols) * cell_h
        sheet.alpha_composite(im, (x, y))
        d.text((x, y + a.thumb + 2),
               f"{i + 1}. {os.path.basename(p)[:28]}", fill=(255, 255, 255, 255))
    sheet.save(a.out)
    job.record(a.files, [a.out], "PIL", False)
    job.flush()
    emit([f"sheet {len(a.files)} imgs cols={a.cols} -> {a.out} "
          f"{sheet.width}x{sheet.height}"], a.summary)

def op_fixtures(a):
    """Passes with NO app installed (PIL paths; PSD labelled UNVERIFIED)."""
    import contextlib, io
    Image, _ = pil()
    checks = []
    if not Image:
        print("fixtures SKIP PIL absent (labelled); app paths UNVERIFIED")
        return
    with tempfile.TemporaryDirectory() as td:
        def png(name, colour, size=(64, 64)):
            p = os.path.join(td, name)
            Image.new("RGBA", size, colour).save(p)
            return p
        red = png("red.png", (255, 0, 0, 255))
        blue = png("blue.png", (0, 0, 255, 255), (128, 32))

        class A:
            pass
        base = dict(cli=None, allow_unpinned=False, manifest=None,
                    force=False, summary=True, no_app=True)

        def run(fn, **kw):
            o = A()
            for k, v in {**base, **kw}.items():
                setattr(o, k, v)
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                fn(o)
            return buf.getvalue()
        out = run(op_census, files=[red])
        checks.append(("census", "64x64" in out and "#FF0000" in out))
        recol_dir = os.path.join(td, "recol")
        out = run(op_recolour, files=[red], map=["#FF0000=#00FF00"],
                  out_dir=recol_dir)
        out2 = run(op_recolour, files=[red], map=["#FF0000=#00FF00"],
                   out_dir=recol_dir)
        checks.append(("recolour-exact", "x4096px" in out))
        checks.append(("cache-hit", "cache-hit" in out2))
        man = json.load(open(os.path.join(recol_dir, "ops-manifest.json")))
        checks.append(("manifest", man[-1]["cache"] == "hit"))
        comp = os.path.join(td, "og.png")
        run(op_composite, bg=blue, fg=red, out=comp, size="1200x630",
            fit="cover", fg_scale=0.25, pos="0.5,0.5", bg_colour="#0B0F13")
        checks.append(("composite-og", Image.open(comp).size == (1200, 630)))
        fit_dir = os.path.join(td, "fit")
        run(op_fit, files=[red, blue], out_dir=fit_dir, size="32x32",
            mode="crop", bg="#0B0F13")
        checks.append(("fit-batch",
                       Image.open(os.path.join(fit_dir, "blue-32x32.png")).size
                       == (32, 32)))
        exp_dir = os.path.join(td, "exp")
        run(op_export, files=[red], out_dir=exp_dir, formats="png,jpg",
            sizes="32,16")
        checks.append(("export-batch",
                       len(os.listdir(exp_dir)) >= 4))
        out = run(op_diff, a=red, b=os.path.join(recol_dir, "red.png"),
                  expect=["#00FF00"])
        checks.append(("diff-qa", "differing=4096px" in out
                       and "#00FF00:A=0px,B=4096px" in out))
        sheet = os.path.join(td, "sheet.png")
        run(op_sheet, files=[red, blue], out=sheet, cols=2, thumb=64)
        checks.append(("contact-sheet", os.path.exists(sheet)))
    failed = [n for n, ok in checks if not ok]
    for n, ok in checks:
        print(f"{'PASS' if ok else 'FAIL'} {n}")
    print(f"fixtures {'PASS' if not failed else 'FAIL'} "
          f"{len(checks) - len(failed)}/{len(checks)} (no app required)")
    if failed:
        sys.exit(1)

def build_parser():
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--summary", action="store_true")
    p.add_argument("--cli")
    p.add_argument("--allow-unpinned", action="store_true")
    p.add_argument("--force", action="store_true")
    p.add_argument("--manifest")
    sub = p.add_subparsers(dest="op", required=True)
    s = sub.add_parser("census"); s.add_argument("files", nargs="+")
    s.add_argument("--no-app", action="store_true")
    s = sub.add_parser("recolour"); s.add_argument("files", nargs="+")
    s.add_argument("--map", action="append", required=True)
    s.add_argument("--out-dir", required=True)
    s.add_argument("--no-app", action="store_true")
    s = sub.add_parser("composite")
    s.add_argument("--bg", required=True); s.add_argument("--fg", required=True)
    s.add_argument("--out", required=True)
    s.add_argument("--size", default="1200x630")
    s.add_argument("--fit", choices=("cover", "contain"), default="cover")
    s.add_argument("--fg-scale", type=float, default=0.6)
    s.add_argument("--pos", default="0.5,0.5")
    s.add_argument("--bg-colour", default="#0B0F13")
    s.add_argument("--no-app", action="store_true")
    s = sub.add_parser("fit"); s.add_argument("files", nargs="+")
    s.add_argument("--out-dir", required=True)
    s.add_argument("--size", required=True)
    s.add_argument("--mode", choices=("crop", "contain", "stretch"),
                   default="crop")
    s.add_argument("--bg", default="#0B0F13")
    s.add_argument("--no-app", action="store_true")
    s = sub.add_parser("export"); s.add_argument("files", nargs="+")
    s.add_argument("--out-dir", required=True)
    s.add_argument("--formats", default="png")
    s.add_argument("--sizes", default="")
    s.add_argument("--no-app", action="store_true")
    s = sub.add_parser("diff"); s.add_argument("a"); s.add_argument("b")
    s.add_argument("--expect", action="append")
    s.add_argument("--no-app", action="store_true")
    s = sub.add_parser("sheet"); s.add_argument("files", nargs="+")
    s.add_argument("--out", required=True)
    s.add_argument("--cols", type=int, default=4)
    s.add_argument("--thumb", type=int, default=256)
    s.add_argument("--no-app", action="store_true")
    s = sub.add_parser("commands")
    s.add_argument("--filter"); s.add_argument("--id"); s.add_argument("--out")
    sub.add_parser("fixtures")
    return p

def main(argv=None):
    import sys as _s
    if "--fixtures" in (argv if argv is not None else _s.argv[1:]): argv=["fixtures"]
    a = build_parser().parse_args(argv)
    if a.op == "commands":
        op_commands(a, app="photocraft", ref="references/pc-commands.md")
        return
    {"census": op_census, "recolour": op_recolour,
     "composite": op_composite, "fit": op_fit, "export": op_export,
     "diff": op_diff, "sheet": op_sheet,
     "fixtures": op_fixtures}[a.op](a)

if __name__ == "__main__":
    main()
