#!/usr/bin/env python3
"""VectorCraft cost-reduction ops: one quiet call per job instead of
catalogue dumps (1719 cmds / ~1.4MB JSON), per-file info and per-size
convert calls an agent would otherwise read. Stdlib census/palette/
recolour need no app; raster/trace/simplify use the PINNED CLI only
(kit apps/ agent-decided fetch, $VECTORCRAFT_CLI, or PATH) after a --version
pin check (0.26.0) — never downloads, never runs unpinned upstream.
Absent app = labelled fallback or fail-closed, never silent.

  vc_ops.py census|palette FILE...        compact SVG census / colours
  vc_ops.py outline FILE [--max 120]      element tree, capped
  vc_ops.py find FILE QUERY               id/class/tag/fill/text match
  vc_ops.py recolour IN... --map '#A=#B' [--map ...] --out-dir DIR
  vc_ops.py simplify IN --out OUT [--level 50] [--no-app]
  vc_ops.py trace IN... --out-dir DIR [--presets 'Flat Logo,Auto Color']
            [--simplify 50]               preset matrix, one run/preset
  vc_ops.py export IN --out-dir DIR [--sizes 16,32,128,512] [--favicon]
  vc_ops.py ladder IN --out-dir DIR [--sizes 16,32,64,128,256]
  vc_ops.py diff A B [--size 256]         mask IoU + exact-colour share
  vc_ops.py commands [--filter X|--id ID|--out FILE]  cheatsheet/lookup
  vc_ops.py fixtures                      self-test, passes with no app

Global: --summary (one line), --cli PATH, --allow-unpinned, --force
(bypass cache), --manifest FILE. Batch ops write ops-manifest.json +
.ops-cache.json in the out-dir; unchanged inputs (sha256+params) skip.
pc_ops.py imports the shared helpers below. Guide:
references/artcraft-ops.md; cheatsheet references/vc-commands.md.
"""
import argparse, collections, hashlib, json, os, re, shutil, subprocess
import sys, tempfile, time
import xml.etree.ElementTree as ET

PIN = {"vectorcraft": "0.26.0", "photocraft": "0.24.6"}
KIT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HEX = re.compile(r"#[0-9a-fA-F]{6}\b|#[0-9a-fA-F]{3}\b")
RGBF = re.compile(r"rgb\(\s*(\d+)[,\s]+(\d+)[,\s]+(\d+)\s*\)")

# ------------------------------------------------------------- shared
def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()

def norm_hex(s):
    s = s.strip().lstrip("#").lower()
    if len(s) == 3:
        s = "".join(c * 2 for c in s)
    if not re.fullmatch(r"[0-9a-f]{6}", s):
        sys.exit(f"bad hex colour: {s!r}")
    return "#" + s.upper()

def find_cli(app, explicit=None):
    """Pinned CLI or None. Search: --cli, $APP_CLI, kit apps/, PATH."""
    env = os.environ.get(app.upper() + "_CLI")
    for cand in (explicit, env):
        if cand:
            return cand if os.path.exists(cand) else None
    import glob
    for pat in (f"apps/{app}/**/{app}-cli", f"apps/{app}/**/{app}-cli.exe"):
        hits = sorted(glob.glob(os.path.join(KIT, pat), recursive=True))
        if hits:
            return hits[0]
    return shutil.which(app + "-cli")

def cli_ok(app, cli, allow_unpinned=False):
    """(ok, label). Fail-closed on pin mismatch unless allowed."""
    if not cli:
        return False, f"{app}-cli absent (agent may fetch: tools/fetch-artcraft-apps.sh --apps={app}; decide: tools/artcraft_decide.py)"
    try:
        r = subprocess.run([cli, "--version"], capture_output=True,
                           text=True, timeout=30)
        ver = (r.stdout + r.stderr).strip()
    except Exception as e:  # noqa: BLE001 - report, don't crash census
        return False, f"{app}-cli unusable: {e}"
    if PIN[app] in ver:
        return True, f"{app} {PIN[app]} pinned"
    if allow_unpinned:
        return True, f"{app} UNPINNED ({ver[:60]}) --allow-unpinned"
    return False, f"{app} version {ver[:60]!r} != pin {PIN[app]} (fail-closed; --allow-unpinned to override)"

def run_cli(cmd, timeout=180):
    t0 = time.time()
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    return r, round((time.time() - t0) * 1000)

class Job:
    """Manifest + input-hash cache for one batch op."""
    def __init__(self, op, out_dir, params, manifest=None, force=False):
        self.op, self.params, self.force = op, params, force
        self.out_dir = out_dir
        os.makedirs(out_dir, exist_ok=True)
        self.manifest = manifest or os.path.join(out_dir, "ops-manifest.json")
        self.cache_path = os.path.join(out_dir, ".ops-cache.json")
        self.cache = {}
        if os.path.exists(self.cache_path):
            try:
                self.cache = json.load(open(self.cache_path))
            except Exception:
                self.cache = {}
        self.entries, self.t0 = [], time.time()

    def key(self, inputs):
        raw = json.dumps([self.op, self.params,
                          [(os.path.basename(p), sha(p)) for p in inputs]],
                         sort_keys=True)
        return hashlib.sha256(raw.encode()).hexdigest()[:16]

    def cached(self, inputs, outputs):
        k = self.key(inputs)
        hit = (not self.force and k in self.cache
               and all(os.path.exists(o) for o in outputs))
        return k, hit

    def record(self, inputs, outputs, engine, cache_hit, extra=None):
        e = {"op": self.op, "engine": engine, "cache": "hit" if cache_hit else "miss",
             "inputs": [{"path": p, "sha256": sha(p)[:16]} for p in inputs],
             "params": self.params, "outputs": outputs,
             "ms": round((time.time() - self.t0) * 1000)}
        if extra:
            e.update(extra)
        self.entries.append(e)
        if not cache_hit:
            self.cache[self.key(inputs)] = {"outputs": outputs, "op": self.op}
        return e

    def flush(self):
        old = []
        if os.path.exists(self.manifest):
            try:
                old = json.load(open(self.manifest))
            except Exception:
                old = []
        json.dump(old + self.entries, open(self.manifest, "w"), indent=1)
        json.dump(self.cache, open(self.cache_path, "w"), indent=1)

def emit(lines, summary=False):
    if summary:
        print(lines[0] if lines else "ok")
    else:
        print("\n".join(lines))

def pil():
    try:
        from PIL import Image, ImageDraw
        return Image, ImageDraw
    except ImportError:
        return None, None

# ------------------------------------------------------------- SVG parse
def parse_svg(path):
    text = open(path, encoding="utf-8", errors="replace").read()
    root = ET.fromstring(text)
    return text, root

def tag(el):
    return el.tag.rsplit("}", 1)[-1]

def colours(text):
    c = collections.Counter(norm_hex(m) for m in HEX.findall(text))
    for r, g, b in RGBF.findall(text):
        c["#%02X%02X%02X" % (int(r), int(g), int(b))] += 1
    return c

def anchors(root):
    n = 0
    for el in root.iter():
        if tag(el) in ("path", "polyline", "polygon"):
            d = el.get("d") or el.get("points") or ""
            n += len(re.findall(r"[MLCQAZHVSTmlcqazhvst]", d)) or \
                len(re.findall(r"-?\d+\.?\d*", d)) // 2
    return n

def census_line(path):
    text, root = parse_svg(path)
    kinds = collections.Counter(tag(e) for e in root.iter())
    cols = colours(text)
    fonts = sorted({e.get("font-family") for e in root.iter()
                    if e.get("font-family")})
    top = ",".join(f"{k}:{v}" for k, v in kinds.most_common(6))
    return (f"{os.path.basename(path)} {os.path.getsize(path)}B "
            f"viewBox={root.get('viewBox')} w={root.get('width')} "
            f"h={root.get('height')} els={sum(kinds.values())} [{top}] "
            f"anchors~{anchors(root)} colours={len(cols)} "
            f"text={kinds.get('text', 0)} fonts={fonts or '-'} "
            f"images={kinds.get('image', 0)} grads="
            f"{kinds.get('linearGradient', 0) + kinds.get('radialGradient', 0)}")

# ------------------------------------------------------------- ops
def op_census(a):
    emit([census_line(p) for p in a.files], a.summary)

def op_palette(a):
    lines = []
    for p in a.files:
        cols = colours(open(p, encoding="utf-8", errors="replace").read())
        lines.append(f"{os.path.basename(p)} " + " ".join(
            f"{k}x{v}" for k, v in cols.most_common()))
    emit(lines, a.summary)

def op_outline(a):
    _, root = parse_svg(a.file)
    lines = []

    def walk(el, depth):
        if len(lines) >= a.max:
            return
        bits = [tag(el)]
        for k in ("id", "class", "fill", "stroke"):
            if el.get(k):
                bits.append(f"{k}={el.get(k)[:40]}")
        if el.text and el.text.strip():
            bits.append(repr(el.text.strip()[:40]))
        lines.append("  " * depth + " ".join(bits))
        for ch in el:
            walk(ch, depth + 1)
    walk(root, 0)
    total = sum(1 for _ in root.iter())
    if total > len(lines):
        lines.append(f"… +{total - len(lines)} more (raise --max)")
    emit(lines, a.summary)

def op_find(a):
    _, root = parse_svg(a.file)
    q = a.query.lower()
    lines = []
    for el in root.iter():
        hay = " ".join([tag(el)] + [f"{k}={v}" for k, v in el.attrib.items()]
                       + [el.text or ""]).lower()
        if q in hay:
            lines.append(f"{tag(el)} id={el.get('id')} class={el.get('class')} "
                         f"fill={el.get('fill')} "
                         f"text={(el.text or '').strip()[:40]!r}")
    emit(lines or [f"no match: {a.query}"], a.summary)

def parse_map(items):
    out = {}
    for m in items or []:
        if "=" not in m:
            sys.exit(f"--map needs #OLD=#NEW, got {m!r}")
        old, new = m.split("=", 1)
        out[norm_hex(old)] = norm_hex(new)
    if not out:
        sys.exit("need at least one --map '#OLD=#NEW'")
    return out

def op_recolour(a):
    mapping = parse_map(a.map)
    job = Job("vc.recolour", a.out_dir, {"map": mapping}, a.manifest, a.force)
    lines = []
    for p in a.files:
        out = os.path.join(a.out_dir, os.path.basename(p))
        _, hit = job.cached([p], [out])
        if hit:
            lines.append(f"{os.path.basename(p)} cache-hit -> {out}")
            job.record([p], [out], "stdlib-exact", True)
            continue
        text = open(p, encoding="utf-8", errors="replace").read()
        counts = {}
        for old, new in mapping.items():
            pat = re.compile(re.escape(old) + r"\b", re.I)
            text, n = pat.subn(new, text)
            # 3-digit shorthand of the same colour
            if old[1] == old[2] and old[3] == old[4] and old[5] == old[6]:
                short = "#" + old[1] + old[3] + old[5]
                text, n2 = re.subn(re.escape(short) + r"\b", new, text, flags=re.I)
                n += n2
            counts[old] = n
        open(out, "w", encoding="utf-8").write(text)
        absent = [k for k, v in counts.items() if v == 0]
        lines.append(f"{os.path.basename(p)} -> {out} " +
                     " ".join(f"{k}->{mapping[k]}x{v}" for k, v in counts.items()) +
                     (f" ABSENT:{','.join(absent)}" if absent else ""))
        job.record([p], [out], "stdlib-exact", False, {"counts": counts})
    job.flush()
    emit(lines, a.summary)

def stdlib_cleanup(text):
    text = re.sub(r"<!--.*?-->", "", text, flags=re.S)
    text = re.sub(r"<metadata>.*?</metadata>", "", text, flags=re.S)
    text = re.sub(r'\s(?:inkscape|sodipodi|sketch|figma):[\w-]+="[^"]*"', "", text)
    text = re.sub(r"-?\d+\.\d{3,}", lambda m: f"{float(m.group()):.2f}".rstrip("0").rstrip("."), text)
    return re.sub(r">\s+<", "><", text).strip() + "\n"

def op_simplify(a):
    out_dir = os.path.dirname(os.path.abspath(a.out))
    job = Job("vc.simplify", out_dir, {"level": a.level, "no_app": a.no_app},
              a.manifest, a.force)
    _, hit = job.cached([a.file], [a.out])
    before_b = os.path.getsize(a.file)
    try:
        _, root = parse_svg(a.file)
        before_a = anchors(root)
    except Exception:
        before_a = -1
    if hit:
        emit([f"simplify cache-hit -> {a.out}"], a.summary)
        job.record([a.file], [a.out], "cache", True); job.flush(); return
    cli = None if a.no_app else find_cli("vectorcraft", a.cli)
    ok, label = (False, "--no-app") if a.no_app else cli_ok("vectorcraft", cli, a.allow_unpinned)
    engine = "stdlib-cleanup-fallback"
    if ok:
        r, ms = run_cli([cli, "run", "--in", a.file, "--cmd", "select.all",
                         "--cmd", "object.path.cleanUp", "--params", "{}",
                         "--cmd", "object.path.simplify",
                         "--params", json.dumps({"level": a.level}),
                         "--export", a.out])
        if r.returncode == 0 and os.path.exists(a.out):
            engine = f"vectorcraft ({label}, 1 run call, {ms}ms)"
        else:
            ok = False
            label += f"; run failed rc={r.returncode}, stdlib fallback"
    if not ok:
        text = open(a.file, encoding="utf-8", errors="replace").read()
        open(a.out, "w", encoding="utf-8").write(stdlib_cleanup(text))
        engine = f"stdlib-cleanup-fallback [{label}]"
    try:
        _, root = parse_svg(a.out)
        after_a = anchors(root)
    except Exception:
        after_a = -1
    after_b = os.path.getsize(a.out)
    job.record([a.file], [a.out], engine, False,
               {"bytes": [before_b, after_b], "anchors": [before_a, after_a]})
    job.flush()
    emit([f"simplify {os.path.basename(a.file)} {before_b}B->{after_b}B "
          f"anchors~{before_a}->{after_a} engine={engine} -> {a.out}"], a.summary)

def op_trace(a):
    presets = [p.strip() for p in a.presets.split(",") if p.strip()]
    job = Job("vc.trace", a.out_dir,
              {"presets": presets, "simplify": a.simplify}, a.manifest, a.force)
    cli = None if a.no_app else find_cli("vectorcraft", a.cli)
    ok, label = (False, "--no-app") if a.no_app else cli_ok("vectorcraft", cli, a.allow_unpinned)
    vtracer = shutil.which("vtracer")
    lines, failed = [], 0
    for p in a.files:
        stem = os.path.splitext(os.path.basename(p))[0]
        for preset in presets:
            slug = re.sub(r"[^a-z0-9]+", "-", preset.lower()).strip("-")
            out = os.path.join(a.out_dir, f"{stem}-{slug}.svg")
            _, hit = job.cached([p], [out])
            if hit:
                lines.append(f"trace {stem} [{preset}] cache-hit")
                job.record([p], [out], "cache", True); continue
            if ok:
                cmd = [cli, "run", "--in", p, "--cmd", "select.all",
                       "--cmd", "imageTrace.makeAndExpand",
                       "--params", json.dumps({"preset": preset})]
                if a.simplify is not None:
                    cmd += ["--cmd", "object.path.simplify",
                            "--params", json.dumps({"level": a.simplify})]
                cmd += ["--export", out]
                r, ms = run_cli(cmd)
                stats = ""
                for line in r.stdout.splitlines():
                    try:
                        d = json.loads(line)
                        if d.get("command") == "imageTrace.makeAndExpand":
                            res = d["result"]
                            stats = (f"paths={res.get('paths')} "
                                     f"anchors={res.get('anchors')} "
                                     f"colours={res.get('colors')}")
                    except Exception:
                        pass
                if r.returncode == 0 and os.path.exists(out):
                    lines.append(f"trace {stem} [{preset}] {stats} "
                                 f"{os.path.getsize(out)}B {ms}ms -> {out}")
                    job.record([p], [out], f"vectorcraft ({label})", False)
                else:
                    failed += 1
                    lines.append(f"trace {stem} [{preset}] FAILED rc={r.returncode} "
                                 f"{(r.stderr or r.stdout)[:200]}")
                    job.record([p], [], f"vectorcraft FAILED ({label})", False)
            elif vtracer:
                r, ms = run_cli([vtracer, "--input", p, "--output", out])
                lines.append(f"trace {stem} [{preset}] vtracer-fallback "
                             f"(preset ignored, labelled) rc={r.returncode} -> {out}")
                job.record([p], [out] if r.returncode == 0 else [],
                           "vtracer-fallback", False)
                failed += r.returncode != 0
            else:
                failed += 1
                lines.append(f"trace {stem} [{preset}] ABSENT: {label}; "
                             "no vtracer on PATH — fail-closed, nothing written")
                job.record([p], [], "absent-fail-closed", False)
    job.flush()
    emit(lines, a.summary)
    if failed:
        sys.exit(2)

def raster_export(a, src, sizes, out_dir):
    """Returns (outputs, engine, internal_calls). VC convert per size,
    else labelled scaled-SVG copies (no cairosvg assumption)."""
    stem = os.path.splitext(os.path.basename(src))[0]
    cli = None if a.no_app else find_cli("vectorcraft", a.cli)
    ok, label = (False, "--no-app") if a.no_app else cli_ok("vectorcraft", cli, a.allow_unpinned)
    outs = []
    if ok:
        for s in sizes:
            out = os.path.join(out_dir, f"{stem}-{s}.png")
            r, _ = run_cli([cli, "convert", src, out, "--width", str(s)])
            if r.returncode != 0 or not os.path.exists(out):
                sys.exit(f"convert {s}px failed: {(r.stderr or r.stdout)[:300]}")
            outs.append(out)
        return outs, f"vectorcraft ({label})", len(sizes)
    try:
        import cairosvg  # optional, only if the host already has it
        for s in sizes:
            out = os.path.join(out_dir, f"{stem}-{s}.png")
            cairosvg.svg2png(url=src, write_to=out, output_width=s)
            outs.append(out)
        return outs, "cairosvg-fallback (labelled)", len(sizes)
    except ImportError:
        pass
    text = open(src, encoding="utf-8", errors="replace").read()
    for s in sizes:
        out = os.path.join(out_dir, f"{stem}-{s}.svg")
        scaled = re.sub(r'(<svg[^>]*?)\swidth="[^"]*"', rf'\1 width="{s}"', text, count=1)
        scaled = re.sub(r'(<svg[^>]*?)\sheight="[^"]*"', rf'\1 height="{s}"', scaled, count=1)
        if 'width="' not in scaled.split(">", 1)[0]:
            scaled = scaled.replace("<svg", f'<svg width="{s}" height="{s}"', 1)
        open(out, "w", encoding="utf-8").write(scaled)
        outs.append(out)
    return outs, f"SVG-only-fallback [{label}; no cairosvg]", 0

def op_export(a):
    sizes = [int(s) for s in a.sizes.split(",")]
    job = Job("vc.export", a.out_dir,
              {"sizes": sizes, "favicon": a.favicon}, a.manifest, a.force)
    stem = os.path.splitext(os.path.basename(a.file))[0]
    guess = [os.path.join(a.out_dir, f"{stem}-{s}.png") for s in sizes]
    _, hit = job.cached([a.file], guess)
    if hit and not a.force:
        emit([f"export cache-hit {len(guess)} sizes -> {a.out_dir}"], a.summary)
        job.record([a.file], guess, "cache", True); job.flush(); return
    outs, engine, calls = raster_export(a, a.file, sizes, a.out_dir)
    extra = ""
    if a.favicon:
        Image, _ = pil()
        pngs = [o for o in outs if o.endswith(".png")]
        if Image and pngs:
            ico = os.path.join(a.out_dir, "favicon.ico")
            im = Image.open(max(pngs, key=os.path.getsize)).convert("RGBA")
            im.save(ico, sizes=[(s, s) for s in (16, 32, 48) if s <= im.width] or [(16, 16)])
            outs.append(ico)
            extra = f" favicon={ico}"
        else:
            extra = " favicon=ABSENT (no raster engine/PIL, labelled)"
    job.record([a.file], outs, engine, False, {"internal_cli_calls": calls})
    job.flush()
    emit([f"export {stem} sizes={sizes} engine={engine} "
          f"internal_calls={calls} -> {', '.join(os.path.basename(o) for o in outs)}{extra}"],
         a.summary)

def op_ladder(a):
    sizes = [int(s) for s in a.sizes.split(",")]
    job = Job("vc.ladder", a.out_dir, {"sizes": sizes}, a.manifest, a.force)
    outs, engine, calls = raster_export(a, a.file, sizes, a.out_dir)
    Image, ImageDraw = pil()
    pngs = [(s, o) for s, o in zip(sizes, outs) if o.endswith(".png")]
    if Image and pngs:
        pad, label_h = 12, 18
        W = sum(min(s, 256) for s, _ in pngs) + pad * (len(pngs) + 1)
        H = min(max(s for s, _ in pngs), 256) + pad * 2 + label_h
        sheet = Image.new("RGBA", (W, H), (128, 128, 128, 255))
        d = ImageDraw.Draw(sheet)
        x = pad
        for s, o in pngs:  # checker so transparency/mono both read
            im = Image.open(o).convert("RGBA")
            if im.width > 256:
                im = im.resize((256, round(im.height * 256 / im.width)))
            for cy in range(0, im.height, 8):
                for cx in range(0, im.width, 8):
                    if (cx // 8 + cy // 8) % 2:
                        d.rectangle([x + cx, pad + cy, x + cx + 7, pad + cy + 7],
                                    fill=(170, 170, 170, 255))
            sheet.alpha_composite(im, (x, pad))
            d.text((x, pad + im.height + 2), f"{s}px", fill=(255, 255, 255, 255))
            x += im.width + pad
        out = os.path.join(a.out_dir, "ladder.png")
        sheet.save(out)
        outs.append(out)
        note = f"ladder={out}"
    else:
        note = "ladder-sheet=ABSENT (no raster/PIL, labelled); sized SVGs only"
    job.record([a.file], outs, engine, False, {"internal_cli_calls": calls})
    job.flush()
    emit([f"ladder sizes={sizes} engine={engine} {note}"], a.summary)

def mask_of(path, size, a):
    """Alpha-or-luminance mask as a set of (x,y) at size x size."""
    Image, _ = pil()
    if not Image:
        return None
    if path.lower().endswith(".svg"):
        with tempfile.TemporaryDirectory() as td:
            outs, engine, _ = raster_export(a, path, [size], td)
            if not outs[0].endswith(".png"):
                return None
            im = Image.open(outs[0]).convert("RGBA")
            im.load()
    else:
        im = Image.open(path).convert("RGBA")
    im = im.resize((size, size))
    px = im.load()
    # Ground = dominant opaque colour (dark plate or light ground;
    # rounded corners make corner sampling unreliable). Ink differs
    # from it, so a plate cannot inflate IoU.
    ground = collections.Counter(
        px[x, y][:3] for y in range(size) for x in range(size)
        if px[x, y][3] > 128)
    ground = ground.most_common(1)[0][0] if ground else None
    mask, colours_px = set(), collections.Counter()
    for y in range(size):
        for x in range(size):
            r, g, b, al = px[x, y]
            if al > 128:
                colours_px["#%02X%02X%02X" % (r, g, b)] += 1
                if ground is None or max(abs(r - ground[0]),
                                         abs(g - ground[1]),
                                         abs(b - ground[2])) > 30:
                    mask.add((x, y))
    return mask, colours_px

def op_diff(a):
    ma, mb = mask_of(a.a, a.size, a), mask_of(a.b, a.size, a)
    if ma is None or mb is None:
        ca = colours(open(a.a, errors="replace").read()) if a.a.endswith(".svg") else {}
        cb = colours(open(a.b, errors="replace").read()) if a.b.endswith(".svg") else {}
        emit([f"diff DEGRADED (no raster engine/PIL): colours A={sorted(ca)} "
              f"B={sorted(cb)} IoU=UNVERIFIED"], a.summary)
        sys.exit(2)
    (sa, ca), (sb, cb) = ma, mb
    inter, union = len(sa & sb), len(sa | sb)
    iou = inter / union if union else 1.0
    shared = sum((ca & cb).values())
    total = max(sum(ca.values()), sum(cb.values()), 1)
    emit([f"diff IoU={iou:.4f} inkA={len(sa)} inkB={len(sb)} "
          f"exact-colour-share={shared / total:.3f} size={a.size} "
          f"A-top={ca.most_common(3)} B-top={cb.most_common(3)}"], a.summary)

def catalogue(app, a):
    cli = find_cli(app, a.cli)
    ok, label = cli_ok(app, cli, a.allow_unpinned)
    if not ok:
        sys.exit(f"commands ABSENT: {label}")
    cmd = [cli, "commands"] + (["--json"] if app == "photocraft" else [])
    r, ms = run_cli(cmd, timeout=60)
    if r.returncode != 0:
        sys.exit(f"catalogue failed rc={r.returncode}: {r.stderr[:200]}")
    return json.loads(r.stdout), label, len(r.stdout.encode()), ms

def op_commands(a, app="vectorcraft", ref="references/vc-commands.md"):
    cat, label, nbytes, ms = catalogue(app, a)
    if a.id:
        hit = [c for c in cat if c["id"] == a.id]
        if not hit:
            sys.exit(f"no command {a.id} ({len(cat)} in catalogue)")
        c = hit[0]
        emit([f"{c['id']} — {c.get('label', '')}",
              f"menu={' › '.join(c.get('menu') or [])}",
              f"params={c.get('params', '')}"], a.summary)
        return
    if a.filter:
        q = a.filter.lower()
        hits = [c for c in cat if q in c["id"].lower()
                or q in (c.get("label") or "").lower()]
        emit([f"{c['id']} — {c.get('label', '')}" for c in hits] +
             [f"({len(hits)}/{len(cat)} match {a.filter!r}; params: "
              f"commands --id ID)"], a.summary)
        return
    groups = collections.defaultdict(list)
    for c in cat:
        groups[c["id"].split(".")[0]].append(c)
    lines = [f"# {app} commands cheatsheet (generated, do not hand-edit)",
             "",
             f"Pin: {label}. {len(cat)} commands; raw catalogue JSON is "
             f"{nbytes} bytes — never dump it into context. Regenerate: "
             f"`tools/{'vc' if app == 'vectorcraft' else 'pc'}_ops.py commands "
             f"--out {ref}`. Params for one command: `commands --id ID`; "
             f"search: `commands --filter TEXT`. One-call jobs: "
             f"references/artcraft-ops.md.",
             ""]
    for g in sorted(groups):
        lines.append(f"## {g} ({len(groups[g])})")
        lines += [f"- `{c['id']}` — {c.get('label', '')}"
                  for c in sorted(groups[g], key=lambda c: c["id"])]
        lines.append("")
    text = "\n".join(lines)
    if a.out:
        open(a.out, "w", encoding="utf-8").write(text)
        emit([f"commands {len(cat)} cmds catalogue={nbytes}B -> "
              f"{a.out} {len(text.encode())}B ({ms}ms)"], a.summary)
    else:
        emit([f"commands {len(cat)} cmds catalogue={nbytes}B; "
              f"cheatsheet would be {len(text.encode())}B; pass --out, "
              "--filter or --id (refusing full dump)"], a.summary)

def op_fixtures(a):
    """Passes with NO app installed: stdlib + PIL-optional paths only."""
    checks = []
    with tempfile.TemporaryDirectory() as td:
        svg = os.path.join(td, "mark.svg")
        open(svg, "w").write(
            '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100" '
            'width="100" height="100"><!-- c --><metadata>x</metadata>'
            '<rect width="100" height="100" fill="#0B0F13"/>'
            '<circle cx="50.123456" cy="50" r="30" fill="#F00"/>'
            '<path d="M10 90 L50 10 L90 90 Z" fill="rgb(0,255,0)"/></svg>')
        checks.append(("census", "colours=3" in census_line(svg)))
        checks.append(("palette", colours(open(svg).read())["#FF0000"] == 1))

        class A:  # minimal arg bags reusing the real ops
            pass
        r = A(); r.files = [svg]; r.map = ["#FF0000=#00FF00"]
        r.out_dir = os.path.join(td, "recol"); r.manifest = None
        r.force = False; r.summary = True
        import io, contextlib
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            op_recolour(r)
            op_recolour(r)  # second run must cache-hit
        recol = open(os.path.join(r.out_dir, "mark.svg")).read()
        checks.append(("recolour-exact", "#00FF00" in recol and "#F00" not in recol))
        checks.append(("cache-hit", "cache-hit" in buf.getvalue()))
        man = json.load(open(os.path.join(r.out_dir, "ops-manifest.json")))
        checks.append(("manifest", len(man) == 2 and man[1]["cache"] == "hit"))

        s = A(); s.file = svg; s.out = os.path.join(td, "simp.svg")
        s.level = 50; s.no_app = True; s.cli = None; s.allow_unpinned = False
        s.manifest = None; s.force = False; s.summary = True
        with contextlib.redirect_stdout(io.StringIO()):
            op_simplify(s)
        simp = open(s.out).read()
        checks.append(("simplify-fallback-labelled",
                       "metadata" not in simp and "50.12" in simp))

        e = A(); e.file = svg; e.out_dir = os.path.join(td, "exp")
        e.sizes = "16,32"; e.favicon = True; e.no_app = True; e.cli = None
        e.allow_unpinned = False; e.manifest = None; e.force = False
        e.summary = True
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            op_export(e)
        checks.append(("export-fallback-labelled",
                       "SVG-only-fallback" in buf.getvalue()
                       and os.path.exists(os.path.join(e.out_dir, "mark-16.svg"))))

        t = A(); t.files = [svg]; t.out_dir = os.path.join(td, "tr")
        t.presets = "Flat Logo"; t.simplify = 50; t.no_app = True
        t.cli = None; t.allow_unpinned = False; t.manifest = None
        t.force = False; t.summary = False
        buf = io.StringIO()
        try:
            with contextlib.redirect_stdout(buf):
                op_trace(t)
            absent_ok = False
        except SystemExit as ex:
            absent_ok = ex.code == 2 and ("ABSENT" in buf.getvalue()
                                          or "vtracer-fallback" in buf.getvalue())
        checks.append(("trace-fail-closed-labelled", absent_ok))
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
    for name in ("census", "palette"):
        s = sub.add_parser(name); s.add_argument("files", nargs="+")
    s = sub.add_parser("outline"); s.add_argument("file")
    s.add_argument("--max", type=int, default=120)
    s = sub.add_parser("find"); s.add_argument("file"); s.add_argument("query")
    s = sub.add_parser("recolour"); s.add_argument("files", nargs="+")
    s.add_argument("--map", action="append", required=True)
    s.add_argument("--out-dir", required=True)
    s = sub.add_parser("simplify"); s.add_argument("file")
    s.add_argument("--out", required=True)
    s.add_argument("--level", type=int, default=50)
    s.add_argument("--no-app", action="store_true")
    s = sub.add_parser("trace"); s.add_argument("files", nargs="+")
    s.add_argument("--out-dir", required=True)
    s.add_argument("--presets", default="Flat Logo,Auto Color")
    s.add_argument("--simplify", type=int, default=50)
    s.add_argument("--no-app", action="store_true")
    for name in ("export", "ladder"):
        s = sub.add_parser(name); s.add_argument("file")
        s.add_argument("--out-dir", required=True)
        s.add_argument("--sizes", default="16,32,128,512" if name == "export"
                       else "16,32,64,128,256")
        s.add_argument("--no-app", action="store_true")
        if name == "export":
            s.add_argument("--favicon", action="store_true")
    s = sub.add_parser("diff"); s.add_argument("a"); s.add_argument("b")
    s.add_argument("--size", type=int, default=256)
    s.add_argument("--no-app", action="store_true")
    s = sub.add_parser("commands")
    s.add_argument("--filter"); s.add_argument("--id"); s.add_argument("--out")
    sub.add_parser("fixtures")
    return p

def main(argv=None):
    import sys as _s
    if "--fixtures" in (argv if argv is not None else _s.argv[1:]): argv=["fixtures"]
    a = build_parser().parse_args(argv)
    {"census": op_census, "palette": op_palette, "outline": op_outline,
     "find": op_find, "recolour": op_recolour, "simplify": op_simplify,
     "trace": op_trace, "export": op_export, "ladder": op_ladder,
     "diff": op_diff, "commands": op_commands,
     "fixtures": op_fixtures}[a.op](a)

if __name__ == "__main__":
    main()
