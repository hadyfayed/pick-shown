#!/usr/bin/env python3
"""FigCraft batch ops: the eight script candidates from PLUGINS.md cost
audit, as subcommands. Plugins can't read files/export (sandbox), so
these resolve targets locally from document.json and emit ONE
figcraft-cli run script per op (variant/components may take a second
call when ids only exist after duplicate/instance creation).

  fc_ops.py fill FILE --copy COPY.md|copy.json --out OUT [--frame NAME]
  fc_ops.py variant FILE --frame NAME --kind rtl|dark|width --out OUT
            [--width N] [--map '#OLD=#NEW']... [--suffix S] [--dry-run]
  fc_ops.py components FILE [--min 3] [--min-nodes 2]
            [--apply NAME | --apply-group N] [--shape] [--out OUT]
  fc_ops.py autolayout FILE [--frame NAME] [--out OUT]   # no --out: report
  fc_ops.py a11y FILE [--frame NAME] [--out OUT] [--ratio 4.5]
            [--target 44] [--all-targets]                # no --out: report
  fc_ops.py export FILE --out-dir DIR [--frames a,b] [--scales 1,2]
            [--formats png,svg] [--contact-sheet] [--diff-against DIR]
  fc_ops.py tokens FILE --design DESIGN.md
            [--direction check|import|export] [--out OUT] [--out-md MD]
  fc_ops.py bridge FILE [--frame NAME] [--out manifest.json]
            [--write-placeholders DIR]

Never edits FILE in place unless --out equals it and --in-place given.
CLI: --cli, else $FIGCRAFT_CLI, else figcraft-cli on PATH, else the
sandbox install path if present. Stdlib only; compact output.
"""
import argparse, colorsys, collections, hashlib, json, math, os, re, shutil
import statistics, struct, subprocess, sys, tempfile, time, zipfile, zlib

def load(path):
    with zipfile.ZipFile(path) as z:
        return json.loads(z.read("document.json"))

def nodes(doc):
    ns = {int(k): v for k, v in doc["nodes"].items()}
    for n in ns.values():  # instance mirrors carry no type/name/size
        if "type" not in n:
            n["type"] = (n.get("kind") or {}).get("type", "mirror")
        n.setdefault("name", "")
        src = ns.get(n.get("source"))
        if src is not None:
            n.setdefault("width", src.get("width", 0))
            n.setdefault("height", src.get("height", 0))
    return ns

def xy(n):
    t = n.get("transform") or [1, 0, 0, 1, 0, 0]
    return t[4], t[5]

def hexof(c):
    return "#%02X%02X%02X" % tuple(round(c[k] * 255) for k in "rgb")

def solid(paints):
    """First visible solid paint hex, or None (opacity-0 = placeholder)."""
    for p in paints or []:
        if p.get("type") == "solid" and p.get("color") and p.get("visible", True) \
                and p.get("opacity", 1) > 0:
            return hexof(p["color"])
    return None

def descendants(ns, root, include_root=True):
    out, stack = [], [root]
    while stack:
        i = stack.pop()
        if i != root or include_root:
            out.append(i)
        stack.extend(reversed(ns[i].get("children") or []))
    return out

def ancestors(ns, i):
    out, p = [], ns[i].get("parent")
    while p in ns:
        out.append(p); p = ns[p].get("parent")
    return out

def absbox(ns, i):
    x, y = xy(ns[i])
    for a in ancestors(ns, i):
        ax, ay = xy(ns[a]); x += ax; y += ay
    return x, y, ns[i].get("width", 0), ns[i].get("height", 0)

def top_frame(ns, i):
    chain = [i] + ancestors(ns, i)
    for a in chain:
        if ns[a]["type"] == "frame" and ns[ns[a].get("parent", -1)]["type"] == "page" \
                if ns[a].get("parent") in ns else False:
            return a
    return chain[-2] if len(chain) > 1 else i

def find_frame(doc, name):
    ns = nodes(doc)
    exact = [i for i, n in ns.items() if n["type"] in ("frame", "component")
             and n.get("name", "").lower() == name.lower()]
    if exact:
        return exact[0]
    hits = [i for i, n in ns.items() if n["type"] in ("frame", "component")
            and name.lower() in n.get("name", "").lower()]
    if not hits:
        sys.exit("frame not found: " + name)
    return hits[0]

def cli_path(a):
    p = getattr(a, "cli", None) or os.environ.get("FIGCRAFT_CLI") \
        or shutil.which("figcraft-cli")
    if not p:
        cand = os.path.expanduser("~/workspace/figcraft/install/bin/figcraft-cli")
        p = cand if os.path.exists(cand) else "figcraft-cli"
    return p

def run_steps(a, infile, out, steps):
    """One figcraft-cli run call. Returns (results, seconds)."""
    if os.path.abspath(out) == os.path.abspath(infile) and not a.in_place:
        sys.exit("--out equals input; pass --in-place to allow")
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f:
        json.dump(steps, f); script = f.name
    cmd = [cli_path(a), "run", script, "--in", infile, "--out", out]
    if os.path.abspath(out) == os.path.abspath(infile):
        cmd.append("--in-place")
    t0 = time.time()
    r = subprocess.run(cmd, capture_output=True, text=True)
    dt = time.time() - t0
    os.unlink(script)
    if r.returncode:
        sys.exit("figcraft-cli failed:\n" + (r.stdout + r.stderr)[-2000:])
    results = []
    for line in r.stdout.splitlines():
        try:
            results.append(json.loads(line).get("result"))
        except Exception:
            pass
    return results, dt

def finish(steps, calls, dt, out):
    print("%d steps, %d CLI call(s), %.1fs -> %s" % (steps, calls, dt, out))

# ---------------------------------------------------------------- 1 fill
def parse_copy(path, text_names):
    raw = open(path).read()
    if path.endswith(".json"):
        data = json.loads(raw)
        if isinstance(data, dict) and "copy" in data:
            data = data["copy"]
        if isinstance(data, list):
            return {d["name"]: d["text"] for d in data}
        return dict(data)
    out, cur, buf = {}, None, []
    def flush():
        if cur:
            out[cur] = "\n".join(buf).strip().strip('"')
    for line in raw.splitlines():
        m = re.match(r"^#{2,4}\s+(.+?)\s*$", line)
        if m:
            flush(); cur, buf = m.group(1), []; continue
        m = re.match(r"^\s*[-*]?\s*(?:\*\*|`)?([\w][\w .·/-]{0,59}?)(?:\*\*|`)?\s*:\s+(.+)$", line)
        if m and cur is None and m.group(1).strip().lower() in text_names:
            out[m.group(1).strip()] = m.group(2).strip().strip('"'); continue
        if cur:
            buf.append(line)
    flush()
    return {k: v for k, v in out.items() if v}

def cmd_fill(a):
    doc = load(a.file); ns = nodes(doc)
    scope = descendants(ns, find_frame(doc, a.frame)) if a.frame else list(ns)
    texts = [i for i in scope if ns[i]["type"] == "text"]
    copy = parse_copy(a.copy, {ns[i]["name"].lower() for i in texts})
    if not copy:
        sys.exit("no copy entries parsed from " + a.copy)
    steps, unmatched = [], []
    for name, text in copy.items():
        hits = [i for i in texts if ns[i]["name"].lower() == name.lower()]
        if not hits:
            unmatched.append(name); continue
        for i in hits:
            steps.append({"command": "text.set",
                          "params": {"id": i, "characters": text}})
        print("fill %r x%d%s" % (name, len(hits),
              " (duplicate names, all filled)" if len(hits) > 1 else ""))
    left = [ns[i]["name"] for i in texts
            if "placeholder" in ns[i]["name"].lower()
            or "[" in (ns[i].get("characters") or "")]
    if unmatched:
        print("unmatched copy keys: %s" % ", ".join(unmatched))
    print("placeholder-ish text layers remaining: %d" % len(left))
    if a.dry_run:
        print("%d steps planned (dry-run, 0 CLI calls)" % len(steps)); return
    if not steps:
        sys.exit("copy matched no text layers")
    _, dt = run_steps(a, a.file, a.out, steps)
    finish(len(steps), 1, dt, a.out)

# ---------------------------------------------------------------- 2 variant
def dark_hex(h):
    r, g, b = (int(h[i:i + 2], 16) / 255 for i in (1, 3, 5))
    hh, ll, ss = colorsys.rgb_to_hls(r, g, b)
    r, g, b = colorsys.hls_to_rgb(hh, 1 - ll, ss)
    return "#%02X%02X%02X" % tuple(round(c * 255) for c in (r, g, b))

def variant_steps(doc, root, kind, a, idmap):
    """Steps against the duplicated copy; idmap old->new (identity dry-run)."""
    ns = nodes(doc); steps, notes = [], collections.Counter()
    subtree = descendants(ns, root)
    if kind == "rtl":
        for i in subtree[1:]:
            if ns[i].get("mirror") and ns[i]["type"] != "instance":
                notes["instance internals skipped"] += 1; continue
            n, p = ns[i], ns[ns[i]["parent"]]
            x, _ = xy(n)
            props = {"x": round(p.get("width", 0) - x - n.get("width", 0), 2)}
            if n["type"] == "text":
                align = n.get("align_h") or "left"
                if align in ("left", "right"):
                    props["textAlign"] = "right" if align == "left" else "left"
            steps.append({"command": "node.set",
                          "params": dict(id=idmap[i], **props)})
            notes["mirrored"] += 1
    elif kind == "dark":
        cmap = dict(s.split("=", 1) for s in a.map or [])
        cmap = {k.upper(): v.upper() for k, v in cmap.items()}
        for i in subtree:
            if ns[i].get("mirror"):
                notes["instances skipped (recolour the main)"] += 1; continue
            n, props = ns[i], {}
            for field in ("fills", "strokes"):
                paints = n.get(field) or []
                if any(p.get("type") != "solid" for p in paints):
                    notes["non-solid paints skipped"] += 1
                if any(p.get("type") == "solid" and p.get("color")
                       and p.get("opacity", 1) > 0 for p in paints):
                    props[field] = [
                        cmap.get(hexof(p["color"]), dark_hex(hexof(p["color"])))
                        if p.get("type") == "solid" and p.get("color")
                        and p.get("opacity", 1) > 0 else p for p in paints]
            if props:
                steps.append({"command": "node.set",
                              "params": dict(id=idmap[i], **props)})
                notes["recoloured"] += 1
    elif kind == "width":
        if not a.width:
            sys.exit("--kind width needs --width")
        def reflow(parent, old_w, new_w):
            dx = new_w - old_w
            kids = ns[parent].get("children") or []
            plan = {}
            for i in kids:
                n = ns[i]; x, _ = xy(n); w = n.get("width", 0)
                left, right = x, old_w - x - w
                if w >= 0.8 * old_w and old_w:      # full-bleed: stretch
                    plan[i] = ("stretched", x, w + dx)
                elif abs(left - right) <= 2 and left > 4:   # centred
                    plan[i] = ("centred-shift", x + dx / 2, w)
                elif right <= 96 and right < left:  # edge-anchored
                    plan[i] = ("right-shift", x + dx, w)
                else:
                    plan[i] = ("kept-left", x, w)
            for i in kids:  # revert shifts that would overlap a sibling
                kind, nx, nw = plan[i]
                if kind not in ("right-shift", "centred-shift"):
                    continue
                y, h = xy(ns[i])[1], ns[i].get("height", 0)
                for j in kids:
                    if j == i:
                        continue
                    _, jx, jw = plan[j]
                    jy, jh = xy(ns[j])[1], ns[j].get("height", 0)
                    if nx < jx + jw and jx < nx + nw and \
                            y < jy + jh and jy < y + h:
                        plan[i] = ("overlap-avoided", xy(ns[i])[0],
                                   ns[i].get("width", 0))
                        break
            for i in kids:
                kind, nx, nw = plan[i]
                n = ns[i]; x, _ = xy(n); w = n.get("width", 0)
                notes[kind] += 1
                props = {}
                if nx != x:
                    props["x"] = round(nx, 2)
                if nw != w:
                    props["width"] = round(nw, 2)
                if props:
                    steps.append({"command": "node.set",
                                  "params": dict(id=idmap[i], **props)})
                if n.get("children") and nw != w:
                    reflow(i, w, nw)
        steps.append({"command": "node.set", "params": {
            "id": idmap[root], "width": a.width}})
        reflow(root, ns[root].get("width", 0), a.width)
    suffix = a.suffix or {"rtl": " (RTL)", "dark": " (dark)",
                          "width": " (%gpx)" % (a.width or 0)}[kind]
    steps.append({"command": "object.rename", "params": {
        "ids": [idmap[root]], "name": ns[root]["name"] + suffix}})
    return steps, notes

def cmd_variant(a):
    doc = load(a.file); root = find_frame(doc, a.frame)
    if a.dry_run:
        steps, notes = variant_steps(doc, root, a.kind, a,
                                     {i: i for i in descendants(nodes(doc), root)})
        print("variant %s of %r: %s; %d steps planned (dry-run, 0 CLI calls)"
              % (a.kind, a.frame, dict(notes), len(steps))); return
    if not a.out:
        sys.exit("--out required (or --dry-run)")
    w = nodes(doc)[root].get("width", 0)
    with tempfile.NamedTemporaryFile(suffix=".figcraft", delete=False) as f:
        tmp = f.name
    try:
        results, dt1 = run_steps(a, a.file, tmp, [{"command": "edit.duplicate",
            "params": {"ids": [root], "dx": w + 100, "dy": 0, "map": True}}])
        idmap = {int(k): v for k, v in results[0]["map"].items()}
        steps, notes = variant_steps(doc, root, a.kind, a, idmap)
        _, dt2 = run_steps(a, tmp, a.out, steps)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)
    print("variant %s of %r: %s" % (a.kind, a.frame, dict(notes)))
    finish(len(steps) + 1, 2, dt1 + dt2, a.out)

# ---------------------------------------------------------------- 3 components
def subtree_hash(ns, i, strict, cache):
    if i in cache:
        return cache[i]
    n = ns[i]
    st = n.get("style") or {}
    parts = [n["type"], round(n.get("width", 0)), round(n.get("height", 0)),
             solid(n.get("fills")), solid(n.get("strokes")),
             st.get("font_family"), st.get("font_size"),
             tuple((n.get("corners") or {}).get("radii") or [])]
    if strict:
        parts += [n.get("name"), n.get("characters")]
    for c in n.get("children") or []:
        cx, cy = xy(ns[c])
        parts.append((round(cx), round(cy),
                      subtree_hash(ns, c, strict, cache)))
    h = hashlib.md5(repr(parts).encode()).hexdigest()[:12]
    cache[i] = h
    return h

def component_groups(doc, a):
    ns = nodes(doc)
    sizes = {i: len(descendants(ns, i)) for i in ns}
    groups = []
    for strict in (True, False):
        cache, by = {}, collections.defaultdict(list)
        for i, n in ns.items():
            if n["type"] in ("frame", "component", "group") \
                    and sizes[i] >= a.min_nodes \
                    and ns[n.get("parent", -1)]["type"] != "page" \
                    if n.get("parent") in ns else False:
                by[subtree_hash(ns, i, strict, cache)].append(i)
        for h, ids in by.items():
            if len(ids) >= a.min:
                groups.append({"hash": h, "ids": sorted(ids), "strict": strict,
                               "size": sizes[ids[0]],
                               "name": ns[ids[0]]["name"],
                               "saving": (len(ids) - 1) * (sizes[ids[0]] - 1)})
    # shape group duplicating a strict group adds nothing; drop contained
    # groups with same count inside a bigger group (children of repeats).
    keep = []
    for g in sorted(groups, key=lambda g: -g["saving"]):
        inside = set()
        for k in keep:
            for i in k["ids"]:
                inside.update(descendants(ns, i, include_root=False))
        if all(i in inside for i in g["ids"]) and \
                any(len(k["ids"]) == len(g["ids"]) for k in keep):
            continue
        if any(set(g["ids"]) == set(k["ids"]) and k["strict"] for k in keep):
            continue
        keep.append(g)
    return sorted(keep, key=lambda g: -g["saving"])

def cmd_components(a):
    doc = load(a.file); ns = nodes(doc)
    groups = component_groups(doc, a)
    for idx, g in enumerate(groups[:15]):
        texts = {tuple(ns[j].get("characters") or "" for j in descendants(ns, i)
                       if ns[j]["type"] == "text") for i in g["ids"]}
        print("%d. %r x%d, %d nodes each, saves ~%d nodes, %s%s"
              % (idx, g["name"], len(g["ids"]), g["size"], g["saving"],
                 "identical" if g["strict"] else "same shape",
                 "" if len(texts) == 1 else ", text varies (%d sets)" % len(texts)))
    if not groups:
        print("no repeated subtrees >= %d x %d nodes" % (a.min, a.min_nodes))
    if a.apply is None and a.apply_group is None:
        return
    if not a.out:
        sys.exit("--apply needs --out")
    g = groups[a.apply_group] if a.apply_group is not None else next(
        (g for g in groups if g["name"].lower() == a.apply.lower()), None)
    if g is None:
        sys.exit("no group matches --apply %r (see report above)" % a.apply)
    if not g["strict"] and not a.shape:
        sys.exit("group %r is shape-only (text/name varies); instance "
                 "overrides would lose it. Re-run with --shape to accept."
                 % g["name"])
    first, rest = g["ids"][0], g["ids"][1:]
    spots = [(ns[i]["parent"], xy(ns[i]),
              (ns[ns[i]["parent"]].get("children") or []).index(i)) for i in rest]
    steps = [{"command": "component.create", "params": {"ids": [first]}}]
    if rest:
        steps.append({"command": "edit.delete", "params": {"ids": rest}})
    for parent, (x, y), _ in spots:
        steps.append({"command": "instance.create", "params": {
            "component": first, "parent": parent, "x": x, "y": y}})
    results, dt = run_steps(a, a.file, a.out, steps)
    calls = 1
    # instances land on top of their parent; restore z-order if needed
    inst_ids = [r["id"] for r in results[2:] if r and "id" in r]
    reorder, placed = [], collections.Counter()
    for (parent, _, idx), iid in zip(spots, inst_ids):
        siblings = ns[parent].get("children") or []
        deleted_before = sum(1 for j in rest if ns[j]["parent"] == parent
                             and siblings.index(j) < idx)
        want = idx - deleted_before + placed[parent]
        placed[parent] += 1
        if want < len(siblings) - deleted_before - 1 + placed[parent]:
            reorder.append({"command": "node.reorder",
                            "params": {"id": iid, "index": want}})
    if reorder:
        _, dt2 = run_steps(a, a.out, a.out, reorder) \
            if a.in_place else (None, 0)
        if not a.in_place:
            # reorder in a second pass via temp, still one agent call
            with tempfile.NamedTemporaryFile(suffix=".figcraft",
                                             delete=False) as f:
                tmp = f.name
            shutil.copyfile(a.out, tmp)
            _, dt2 = run_steps(a, tmp, a.out, reorder)
            os.unlink(tmp)
        dt += dt2; calls += 1
    print("component %r from #%d; %d instances replace %d copies"
          % (g["name"], first, len(rest), len(rest)))
    finish(len(steps) + len(reorder), calls, dt, a.out)

# ---------------------------------------------------------------- 4 autolayout
def layout_plan(ns, i, normalize=False):
    """(steps, note) or (None, skip-reason) for one frame."""
    n = ns[i]; W, H = n.get("width", 0), n.get("height", 0)
    kids = n.get("children") or []
    if n.get("layout") or len(kids) < 2 or W == 0:
        return None, "has layout / <2 children"
    bg = [c for c in kids if ns[c].get("width", 0) >= 0.95 * W
          and ns[c].get("height", 0) >= 0.95 * H
          and abs(xy(ns[c])[0]) <= 1 and abs(xy(ns[c])[1]) <= 1]
    flow = [c for c in kids if c not in bg]
    if len(flow) < 2:
        return None, "single flow child"
    best = None
    for direction in ("vertical", "horizontal"):
        vert = direction == "vertical"
        order = sorted(flow, key=lambda c: xy(ns[c])[1 if vert else 0])
        gaps, ok = [], True
        for c1, c2 in zip(order, order[1:]):
            end = xy(ns[c1])[1 if vert else 0] + \
                ns[c1].get("height" if vert else "width", 0)
            gaps.append(xy(ns[c2])[1 if vert else 0] - end)
        if any(g < -0.5 for g in gaps):
            continue
        gap = statistics.median(gaps)
        if max(abs(g - gap) for g in gaps) > \
                (max(2, 0.25 * abs(gap)) if normalize else 1.5):
            continue
        cross = [xy(ns[c])[0 if vert else 1] for c in order]
        cross_end = [(W if vert else H) - cross[k]
                     - ns[c].get("width" if vert else "height", 0)
                     for k, c in enumerate(order)]
        if max(cross) - min(cross) <= 2:
            align = "min"
        elif max(cross_end) - min(cross_end) <= 2:
            align = "max"
        elif max(abs(c - e) for c, e in zip(cross, cross_end)) <= 2:
            align = "center"
        else:
            continue
        var = statistics.pstdev(gaps) if len(gaps) > 1 else 0
        if best is None or var < best[0]:
            best = (var, direction, order, gap, align)
    if best is None:
        return None, "overlap / uneven gaps / uneven cross offsets"
    _, direction, order, gap, align = best
    vert = direction == "vertical"
    pad_t = min(xy(ns[c])[1] for c in order)
    pad_l = min(xy(ns[c])[0] for c in order)
    pad_r = W - max(xy(ns[c])[0] + ns[c].get("width", 0) for c in order)
    pad_b = H - max(xy(ns[c])[1] + ns[c].get("height", 0) for c in order)
    if min(pad_t, pad_l, pad_r, pad_b) < -0.5:
        return None, "children overflow frame"
    steps = [{"command": "node.set", "params": {
        "id": i, "layout": direction, "gap": round(gap, 2),
        "padding": [round(max(p, 0), 2) for p in (pad_t, pad_r, pad_b, pad_l)],
        "crossAlign": align, "strokesIncluded": False}}]
    for c in bg:
        bx, by = xy(ns[c])
        steps.append({"command": "node.set", "params": {
            "id": c, "absolute": True, "x": bx, "y": by}})
    want = bg + order
    if want != kids:
        for idx, c in enumerate(want):
            steps.append({"command": "node.reorder",
                          "params": {"id": c, "index": idx}})
    return steps, "%s gap=%g pad=[%g,%g,%g,%g] cross=%s flow=%d bg=%d" % (
        direction, gap, pad_t, pad_r, pad_b, pad_l, align, len(flow), len(bg))

def cmd_autolayout(a):
    doc = load(a.file); ns = nodes(doc)
    scope = descendants(ns, find_frame(doc, a.frame)) if a.frame else list(ns)
    steps, applied, skipped = [], [], collections.Counter()
    for i in scope:
        if ns[i]["type"] not in ("frame", "component"):
            continue
        plan, note = layout_plan(ns, i, a.normalize)
        if plan:
            steps += plan; applied.append((i, ns[i]["name"], note))
        else:
            skipped[note] += 1
    for i, name, note in applied[:30]:
        print("layout #%d %r %s" % (i, name, note))
    if len(applied) > 30:
        print("... and %d more" % (len(applied) - 30))
    print("skipped: %s" % dict(skipped))
    if not a.out:
        print("%d frames convertible, %d steps (report only; --out to apply)"
              % (len(applied), len(steps))); return
    if not steps:
        sys.exit("nothing convertible")
    _, dt = run_steps(a, a.file, a.out, steps)
    finish(len(steps), 1, dt, a.out)

# ---------------------------------------------------------------- 5 a11y
def luminance(h):
    def f(c):
        c = int(c, 16) / 255
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    return 0.2126 * f(h[1:3]) + 0.7152 * f(h[3:5]) + 0.0722 * f(h[5:7])

def ratio(fg, bg):
    l1, l2 = sorted((luminance(fg), luminance(bg)), reverse=True)
    return (l1 + 0.05) / (l2 + 0.05)

def nearest_passing(fg, bg, need):
    r, g, b = (int(fg[i:i + 2], 16) / 255 for i in (1, 3, 5))
    h, l, s = colorsys.rgb_to_hls(r, g, b)
    best = None
    for target in (0.0, 1.0):
        lo, hi = l, target
        for _ in range(24):
            mid = (lo + hi) / 2
            cand = "#%02X%02X%02X" % tuple(
                round(c * 255) for c in colorsys.hls_to_rgb(h, mid, s))
            if ratio(cand, bg) >= need:
                hi = mid
            else:
                lo = mid
        cand = "#%02X%02X%02X" % tuple(
            round(c * 255) for c in colorsys.hls_to_rgb(h, hi, s))
        if ratio(cand, bg) >= need and \
                (best is None or abs(hi - l) < best[0]):
            best = (abs(hi - l), cand)
    return best[1] if best else None

def backdrop(ns, order, pos, i):
    x, y, w, h = absbox(ns, i)
    cx, cy = x + w / 2, y + h / 2
    found = None
    for j in order[:pos[i]]:
        if ns[j]["type"] == "text":
            continue
        fill = solid(ns[j].get("fills"))
        if not fill:
            continue
        bx, by, bw, bh = absbox(ns, j)
        if bx <= cx <= bx + bw and by <= cy <= by + bh:
            found = fill
    if found:
        return found
    page = ancestors(ns, i)[-1]
    bg = ns[page].get("background")
    return hexof(bg) if bg else "#FFFFFF"

def cmd_a11y(a):
    doc = load(a.file); ns = nodes(doc)
    scope = set(descendants(ns, find_frame(doc, a.frame))) if a.frame else set(ns)
    order = []
    for p in doc["pages"]:
        order += descendants(ns, p)
    pos = {i: k for k, i in enumerate(order)}
    steps, fails, checked = [], [], 0
    for i in order:
        n = ns[i]
        if i not in scope or n["type"] != "text" or not (n.get("characters") or "").strip():
            continue
        fg = solid(n.get("fills"))
        if not fg:
            continue
        checked += 1
        size = (n.get("style") or {}).get("font_size", 0)
        bold = "bold" in ((n.get("style") or {}).get("font_style") or "").lower()
        need = 3.0 if size >= 24 or (size >= 18.66 and bold) else a.ratio
        bg = backdrop(ns, order, pos, i)
        r = ratio(fg, bg)
        if r < need:
            fix = nearest_passing(fg, bg, need)
            fails.append((i, n["name"], fg, bg, r, need, fix))
            if fix:
                steps.append({"command": "node.set",
                              "params": {"id": i, "fill": fix}})
    for i, name, fg, bg, r, need, fix in fails[:30]:
        print("contrast #%d %r %s on %s = %.2f (need %.1f) -> %s"
              % (i, name, fg, bg, r, need, fix))
    print("contrast: %d checked, %d failing" % (checked, len(fails)))
    pat = re.compile(r"\b(button|nav|link|tab|chip|input|toggle|cta)\b", re.I)
    targets = []
    for i in order:
        n = ns[i]
        if i not in scope or n["type"] not in ("frame", "component") \
                or not pat.search(n["name"]):
            continue
        tf = top_frame(ns, i)
        if not a.all_targets and ns[tf].get("width", 0) > 480:
            continue
        w, h = n.get("width", 0), n.get("height", 0)
        if h < a.target or w < a.target:
            targets.append(i)
            x, y = xy(n)
            nw, nh = max(w, a.target), max(h, a.target)
            steps.append({"command": "node.set", "params": {
                "id": i, "width": nw, "height": nh,
                "x": round(x - (nw - w) / 2, 2), "y": round(y - (nh - h) / 2, 2)}})
            for c in n.get("children") or []:
                cx, cy = xy(ns[c])
                if ns[c].get("width", 0) >= 0.95 * w and \
                        ns[c].get("height", 0) >= 0.95 * h:
                    steps.append({"command": "node.set", "params": {
                        "id": c, "width": nw, "height": nh}})
                elif nh != h or nw != w:
                    steps.append({"command": "node.set", "params": {
                        "id": c, "x": round(cx + (nw - w) / 2, 2),
                        "y": round(cy + (nh - h) / 2, 2)}})
            print("target #%d %r %gx%g -> %gx%g" % (i, n["name"], w, h, nw, nh))
    print("targets < %gpt: %d" % (a.target, len(targets)))
    if not a.out:
        print("%d fix steps (report only; --out to apply)" % len(steps)); return
    if not steps:
        print("nothing to fix"); return
    _, dt = run_steps(a, a.file, a.out, steps)
    finish(len(steps), 1, dt, a.out)

# ---------------------------------------------------------------- 6 export
def png_read(path):
    """Minimal PNG decoder: 8-bit, non-interlaced, colour types 0/2/4/6.
    Returns (w, h, rows of RGB bytes). Raises ValueError otherwise.
    Up/Sub filters use SWAR big-int bytewise adds (tall frames stay fast)."""
    data = open(path, "rb").read()
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError("not png")
    pos, idat, w, h, depth, ctype, inter = 8, b"", 0, 0, 0, 0, 0
    while pos < len(data):
        ln, typ = struct.unpack(">I4s", data[pos:pos + 8])
        chunk = data[pos + 8:pos + 8 + ln]; pos += 12 + ln
        if typ == b"IHDR":
            w, h, depth, ctype, _, _, inter = struct.unpack(">IIBBBBB", chunk)
        elif typ == b"IDAT":
            idat += chunk
    if depth != 8 or inter or ctype not in (0, 2, 4, 6):
        raise ValueError("unsupported png depth=%d type=%d interlace=%d"
                         % (depth, ctype, inter))
    ch = {0: 1, 2: 3, 4: 2, 6: 4}[ctype]
    raw = zlib.decompress(idat)
    stride = w * ch
    m7 = int.from_bytes(b"\x7f" * stride, "big")
    m8 = int.from_bytes(b"\x80" * stride, "big")
    full = (1 << (8 * stride)) - 1
    def badd(a, b):
        return (((a & m7) + (b & m7)) ^ ((a ^ b) & m8)) & full
    rows, prev, p = [], bytes(stride), 0
    for _ in range(h):
        ft = raw[p]; line = raw[p + 1:p + 1 + stride]; p += 1 + stride
        if ft == 0:
            pass
        elif ft == 2:  # Up
            line = badd(int.from_bytes(line, "big"),
                        int.from_bytes(prev, "big")).to_bytes(stride, "big")
        elif ft == 1:  # Sub: prefix sums by doubling
            a = int.from_bytes(line, "big"); shift = ch
            while shift < stride:
                a = badd(a, a >> (8 * shift)); shift *= 2
            line = a.to_bytes(stride, "big")
        else:  # Average / Paeth: per-byte
            buf = bytearray(line)
            for x in range(stride):
                left = buf[x - ch] if x >= ch else 0
                up = prev[x]
                if ft == 3:
                    buf[x] = (buf[x] + (left + up) // 2) & 255
                else:
                    ul = prev[x - ch] if x >= ch else 0
                    pa, pb, pc = abs(up - ul), abs(left - ul), \
                        abs(left + up - 2 * ul)
                    pred = left if pa <= pb and pa <= pc else \
                        up if pb <= pc else ul
                    buf[x] = (buf[x] + pred) & 255
            line = bytes(buf)
        rows.append(line); prev = line
    if ch == 3:
        return w, h, rows
    rgb = []
    for line in rows:
        out = bytearray(w * 3)
        if ch == 1:
            out[0::3] = out[1::3] = out[2::3] = line
        elif ch == 2:
            out[0::3] = out[1::3] = out[2::3] = line[0::2]
        elif line[3::4] == b"\xff" * w:  # opaque: drop alpha by strides
            out[0::3], out[1::3], out[2::3] = line[0::4], line[1::4], line[2::4]
        else:  # composite RGBA over white
            for x in range(w):
                r, g, b, al = line[x * 4:x * 4 + 4]
                out[x * 3:x * 3 + 3] = bytes(
                    (c * al + 255 * (255 - al)) // 255 for c in (r, g, b))
        rgb.append(bytes(out))
    return w, h, rgb

def png_write(path, w, h, rows):
    def chunk(typ, payload):
        return struct.pack(">I", len(payload)) + typ + payload + \
            struct.pack(">I", zlib.crc32(typ + payload) & 0xffffffff)
    raw = b"".join(b"\x00" + r for r in rows)
    open(path, "wb").write(
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
        + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b""))

def slug(s):
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-") or "frame"

def cmd_export(a):
    doc = load(a.file); ns = nodes(doc)
    if a.frames:
        frames = [find_frame(doc, f.strip()) for f in a.frames.split(",")]
    else:
        frames = [c for p in doc["pages"] for c in ns[p].get("children") or []
                  if ns[c]["type"] == "frame"]
    scales = [float(s) for s in a.scales.split(",")]
    formats = [f.strip() for f in a.formats.split(",")]
    os.makedirs(a.out_dir, exist_ok=True)
    made, calls, t0, seen = [], 0, time.time(), collections.Counter()
    for fid in frames:
        base = slug(ns[fid]["name"]); seen[base] += 1
        if seen[base] > 1:
            base += "-%d" % seen[base]
        for fmt in formats:
            for scale in (scales if fmt in ("png", "jpg", "webp") else [1]):
                name = "%s@%gx.%s" % (base, scale, fmt) if scale != 1 \
                    else "%s.%s" % (base, fmt)
                out = os.path.join(a.out_dir, name)
                r = subprocess.run([cli_path(a), "export", a.file,
                                    "--node", str(fid), "--format", fmt,
                                    "--scale", str(scale), "--out", out],
                                   capture_output=True, text=True)
                calls += 1
                if r.returncode:
                    sys.exit("export failed for %s:\n%s"
                             % (name, (r.stdout + r.stderr)[-1000:]))
                made.append(out)
    total = sum(os.path.getsize(f) for f in made)
    print("%d files, %d CLI calls, %.1fs, %dKB -> %s"
          % (len(made), calls, time.time() - t0, total // 1024, a.out_dir))
    for f in made:
        print("  %s %dKB" % (os.path.basename(f), os.path.getsize(f) // 1024))
    _cache = {}
    def decode(f):
        if f not in _cache:
            _cache[f] = png_read(f)
        return _cache[f]
    pngs = [f for f in made if f.endswith(".png") and "@" not in f] or \
           [f for f in made if f.endswith(".png")]
    if a.contact_sheet and pngs:
        thumb_w, cols, pad = 360, a.cols, 12
        thumbs = []
        for f in pngs:
            w, h, rows = decode(f)
            th = min(a.thumb_h, max(1, round(h * thumb_w / w)))  # crop tall
            trows = []
            for y in range(th):
                src = rows[min(h - 1, y * h // th)]
                trows.append(b"".join(src[(x * w // thumb_w) * 3:
                                          (x * w // thumb_w) * 3 + 3]
                                      for x in range(thumb_w)))
            thumbs.append((os.path.basename(f), th, trows))
        rows_n = math.ceil(len(thumbs) / cols)
        cell_h = max(t[1] for t in thumbs) + pad
        W = cols * thumb_w + (cols + 1) * pad
        H = rows_n * cell_h + pad
        canvas = [bytearray(b"\xe4\xe7\xec" * W) for _ in range(H)]
        for k, (_, th, trows) in enumerate(thumbs):
            ox = pad + (k % cols) * (thumb_w + pad)
            oy = pad + (k // cols) * cell_h
            for y in range(th):
                canvas[oy + y][ox * 3:(ox + thumb_w) * 3] = trows[y]
        sheet = os.path.join(a.out_dir, "contact-sheet.png")
        png_write(sheet, W, H, [bytes(r) for r in canvas])
        html = os.path.join(a.out_dir, "contact-sheet.html")
        open(html, "w").write("<!doctype html><meta charset=utf-8>"
            "<title>contact sheet</title>" + "".join(
            '<figure style="display:inline-block;margin:8px">'
            '<img src="%s" width="360"><figcaption>%s</figcaption></figure>'
            % (os.path.basename(f), os.path.basename(f)) for f in pngs))
        print("contact sheet: %s (%dx%d, order: %s) + %s"
              % (sheet, W, H, ", ".join(t[0] for t in thumbs), html))
    if a.diff_against:
        for f in [f for f in made if f.endswith(".png") and "@" not in f]:
            base = os.path.join(a.diff_against, os.path.basename(f))
            if not os.path.exists(base):
                print("diff %s: no baseline" % os.path.basename(f)); continue
            w1, h1, r1 = png_read(base); w2, h2, r2 = decode(f)
            if (w1, h1) != (w2, h2):
                print("diff %s: size %dx%d -> %dx%d"
                      % (os.path.basename(f), w1, h1, w2, h2)); continue
            diff = total_px = mae = 0
            step = max(1, (w1 * h1) // 200000)
            for y in range(0, h1, step):
                for x in range(0, w1, step):
                    d = max(abs(r1[y][x * 3 + c] - r2[y][x * 3 + c])
                            for c in range(3))
                    mae += d; total_px += 1; diff += d > 30
            print("diff %s: %.2f%% px differ >30, MAE %.2f (sampled 1/%d)"
                  % (os.path.basename(f), 100 * diff / total_px,
                     mae / total_px, step * step))

# ---------------------------------------------------------------- 7 tokens
def kebab(s):
    return re.sub(r"(?<!^)(?=[A-Z])", "-", s).lower().replace("_", "-")

def camel(s):
    parts = s.split("-")
    return parts[0] + "".join(p.title() for p in parts[1:])

def parse_design(path):
    """{var-name: hex|number} from DESIGN.md front matter."""
    text = open(path).read()
    m = re.match(r"^---\n(.*?)\n---", text, re.S)
    body = m.group(1) if m else text
    out, section = {}, None
    prefixes = {"colors": "color", "spacing": "space", "radius": "radius",
                "fontSizes": "font-size"}
    for line in body.splitlines():
        sm = re.match(r"^(\w+):\s*$", line)
        if sm:
            section = sm.group(1); continue
        if re.match(r"^\S", line):
            section = None; continue
        if section in prefixes:
            cm = re.match(r'\s+([\w-]+):\s*"?(#[0-9A-Fa-f]{6})"?', line)
            nm = re.match(r"\s+([\w-]+):\s*([\d.]+)(?:px)?\s*$", line)
            if cm:
                out["%s/%s" % (prefixes[section], kebab(cm.group(1)))] = \
                    cm.group(2).upper()
            elif nm:
                out["%s/%s" % (prefixes[section], kebab(nm.group(1)))] = \
                    float(nm.group(2))
    return out

def file_variables(doc):
    out = {}
    for v in doc.get("variables", {}).get("variables", []):
        vals = list(v.get("values", {}).values())
        if not vals:
            continue
        val = vals[0]
        if val.get("type") == "color":
            out[v["name"]] = hexof(val["value"])
        elif isinstance(val.get("value"), (int, float)):
            out[v["name"]] = float(val["value"])
        else:
            out[v["name"]] = str(val.get("value"))
    return out

def cmd_tokens(a):
    doc = load(a.file)
    design, in_file = parse_design(a.design), file_variables(doc)
    if a.direction == "check":
        for name in sorted(set(design) | set(in_file)):
            d, f = design.get(name), in_file.get(name)
            state = "ok" if d == f else "design-only" if f is None else \
                "file-only" if d is None else "DIFFERS"
            print("%-24s design=%s file=%s %s" % (name, d, f, state))
        print("%d design tokens, %d file variables, %d differing"
              % (len(design), len(in_file),
                 sum(1 for n in set(design) | set(in_file)
                     if design.get(n) != in_file.get(n))))
        return
    if a.direction == "import":
        if not a.out:
            sys.exit("import needs --out")
        collections_ = [c["name"] for c in
                        doc.get("variables", {}).get("collections", [])]
        steps = []
        if a.collection not in collections_:
            steps.append({"command": "variable.createCollection",
                          "params": {"name": a.collection}})
        for name, val in sorted(design.items()):
            if in_file.get(name) == val:
                continue
            if name in in_file:
                steps.append({"command": "variable.set", "params": {
                    "variable": name, "value": val}})
            else:
                steps.append({"command": "variable.create", "params": {
                    "collection": a.collection, "name": name,
                    "type": "color" if isinstance(val, str) else "number",
                    "value": val}})
            print("%s %s = %s" % ("set" if name in in_file else "create",
                                  name, val))
        if not steps:
            print("already in sync"); return
        _, dt = run_steps(a, a.file, a.out, steps)
        finish(len(steps), 1, dt, a.out)
        return
    # export: variables -> DESIGN.md colors block
    if not a.out_md:
        sys.exit("export needs --out-md (never overwrites DESIGN.md silently)")
    colors = {camel(n.split("/", 1)[1]): v for n, v in sorted(in_file.items())
              if n.startswith("color/") and isinstance(v, str)}
    block = "colors:\n" + "".join('  %s: "%s"\n' % (k, v.lower())
                                  for k, v in colors.items())
    text = open(a.design).read() if os.path.exists(a.design) else ""
    if re.search(r"^colors:\n(?:\s+.*\n?)+", text, re.M):
        text = re.sub(r"^colors:\n(?:\s+.*\n?)+", block, text, count=1, flags=re.M)
    elif text.startswith("---\n"):
        text = text.replace("---\n", "---\n" + block, 1)
    else:
        text = "---\n" + block + "---\n" + text
    open(a.out_md, "w").write(text)
    print("exported %d colours -> %s (numbers/typography not exported)"
          % (len(colors), a.out_md))

# ---------------------------------------------------------------- 8 bridge
def cmd_bridge(a):
    doc = load(a.file); ns = nodes(doc)
    scope = set(descendants(ns, find_frame(doc, a.frame))) if a.frame else set(ns)
    pat = re.compile(r"scene|placeholder|image|photo|illustration|logo|"
                     r"icon|glyph|avatar|badge|video", re.I)
    cands = []
    for i, n in ns.items():
        if i not in scope or n["type"] not in ("frame", "rectangle", "component"):
            continue
        if not pat.search(n["name"]) or re.search(r"\b(bg|label)$", n["name"]):
            continue
        if any(x in scope and x != i and pat.search(ns[x]["name"])
               for x in ancestors(ns, i)):
            continue  # inside a bigger candidate
        cands.append(i)
    assets = {}
    for i in sorted(cands):
        n = ns[i]
        asset_slug = slug(re.sub(r"\.(svg|png|jpe?g|webp)$", "",
                          re.sub(r"^(scene|placeholder)[ ·-]*", "",
                                 n["name"], flags=re.I), flags=re.I))
        vector = bool(re.search(r"\.svg|logo|icon|glyph|avatar|scene|"
                                r"illustration", n["name"], re.I))
        entry = assets.setdefault(asset_slug, {
            "slug": asset_slug,
            "tool": "VectorCraft" if vector else "PhotoCraft",
            "format": "svg" if vector else "png",
            "target": "assets/%s.%s" % (asset_slug, "svg" if vector else "png"),
            "placements": []})
        entry["placements"].append({
            "id": i, "name": n["name"],
            "frame": ns[top_frame(ns, i)]["name"],
            "width": round(n.get("width", 0), 1),
            "height": round(n.get("height", 0), 1)})
    for e in assets.values():
        big = max(e["placements"], key=lambda p: p["width"] * p["height"])
        e["width"], e["height"] = big["width"], big["height"]
        e["aspect"] = round(big["width"] / big["height"], 3) if big["height"] else None
        e["placeholder_cmd"] = ("python3 tools/placeholder_image.py "
            "assets/%s.svg --label %s --width %d --height %d"
            % (e["slug"], e["slug"], big["width"], big["height"]))
        e["import_hint"] = ("image.place {path: target, target: placement id} "
                            "via one figcraft-cli run script; or fc_patch "
                            "set fills once placed")
        e["licence_note"] = ("own geometry / licensed source only; "
                             "Qwen-2.1 output never ships (kit fence)")
    copy_ph = [{"id": i, "name": n["name"],
                "text": (n.get("characters") or "")[:60]}
               for i, n in ns.items() if i in scope and n["type"] == "text"
               and ("placeholder" in n["name"].lower()
                    or "[" in (n.get("characters") or ""))]
    manifest = {"file": os.path.basename(a.file),
                "assets": sorted(assets.values(), key=lambda e: e["slug"]),
                "copy_placeholders": copy_ph}
    for e in manifest["assets"]:
        print("%s: %s %s %gx%g aspect %s, %d placement(s) -> %s"
              % (e["slug"], e["tool"], e["format"], e["width"], e["height"],
                 e["aspect"], len(e["placements"]), e["target"]))
    print("%d assets, %d placements, %d copy placeholders"
          % (len(assets), len(cands), len(copy_ph)))
    if a.out:
        json.dump(manifest, open(a.out, "w"), indent=1, ensure_ascii=False)
        print("manifest -> %s (%dB)" % (a.out, os.path.getsize(a.out)))
    if a.write_placeholders:
        os.makedirs(a.write_placeholders, exist_ok=True)
        for e in manifest["assets"]:
            w, h = max(1, int(e["width"])), max(1, int(e["height"]))
            label = e["slug"].replace("&", "&amp;").replace("<", "&lt;")
            open(os.path.join(a.write_placeholders, e["slug"] + ".svg"),
                 "w").write(
                '<svg xmlns="http://www.w3.org/2000/svg" width="%d" '
                'height="%d" viewBox="0 0 %d %d"><rect width="%d" '
                'height="%d" fill="#F2F4F7" stroke="#D0D5DD"/>'
                '<text x="%d" y="%d" text-anchor="middle" font-size="16" '
                'fill="#475467">[PLACEHOLDER: %s]</text></svg>\n'
                % (w, h, w, h, w, h, w // 2, h // 2, label))
        print("%d placeholder SVGs -> %s"
              % (len(assets), a.write_placeholders))

# ---------------------------------------------------------------- main
def main():
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    def common(sp, out=False):
        sp.add_argument("file"); sp.add_argument("--cli")
        sp.add_argument("--in-place", action="store_true")
        if out:
            sp.add_argument("--out")
        return sp
    s = common(sub.add_parser("fill"), out=True)
    s.add_argument("--copy", required=True); s.add_argument("--frame")
    s.add_argument("--dry-run", action="store_true"); s.set_defaults(fn=cmd_fill)
    s = common(sub.add_parser("variant"), out=True)
    s.add_argument("--frame", required=True)
    s.add_argument("--kind", choices=["rtl", "dark", "width"], required=True)
    s.add_argument("--width", type=float); s.add_argument("--map", action="append")
    s.add_argument("--suffix"); s.add_argument("--dry-run", action="store_true")
    s.set_defaults(fn=cmd_variant)
    s = common(sub.add_parser("components"), out=True)
    s.add_argument("--min", type=int, default=3)
    s.add_argument("--min-nodes", type=int, default=2)
    s.add_argument("--apply"); s.add_argument("--apply-group", type=int)
    s.add_argument("--shape", action="store_true"); s.set_defaults(fn=cmd_components)
    s = common(sub.add_parser("autolayout"), out=True)
    s.add_argument("--frame"); s.add_argument("--normalize", action="store_true",
                   help="allow uneven gaps (<=25%%): spacing is redistributed")
    s.set_defaults(fn=cmd_autolayout)
    s = common(sub.add_parser("a11y"), out=True)
    s.add_argument("--frame"); s.add_argument("--ratio", type=float, default=4.5)
    s.add_argument("--target", type=float, default=44)
    s.add_argument("--all-targets", action="store_true"); s.set_defaults(fn=cmd_a11y)
    s = common(sub.add_parser("export"))
    s.add_argument("--out-dir", required=True); s.add_argument("--frames")
    s.add_argument("--scales", default="1"); s.add_argument("--formats", default="png")
    s.add_argument("--contact-sheet", action="store_true")
    s.add_argument("--diff-against"); s.add_argument("--cols", type=int, default=3)
    s.add_argument("--thumb-h", type=int, default=480)
    s.set_defaults(fn=cmd_export)
    s = common(sub.add_parser("tokens"), out=True)
    s.add_argument("--design", required=True)
    s.add_argument("--direction", choices=["check", "import", "export"],
                   default="check")
    s.add_argument("--out-md"); s.add_argument("--collection", default="Tokens")
    s.set_defaults(fn=cmd_tokens)
    s = common(sub.add_parser("bridge"), out=True)
    s.add_argument("--frame"); s.add_argument("--write-placeholders")
    s.set_defaults(fn=cmd_bridge)
    a = p.parse_args()
    if a.cmd in ("fill",) and not a.dry_run and not a.out:
        p.error("fill needs --out (or --dry-run)")
    a.fn(a)

if __name__ == "__main__":
    main()
