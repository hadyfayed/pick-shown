#!/usr/bin/env python3
"""Compact FigCraft inspect + patch: edit an existing .figcraft without
reading/rebuilding the whole document in agent context.

  fc_patch.py outline FILE [--depth N] [--frame NAME]   # id type name WxH text
  fc_patch.py find FILE QUERY                           # name/text substring
  fc_patch.py census FILE                               # colours/fonts/text counts
  fc_patch.py patch FILE --out OUT --ops OPS.json [--cli PATH]
  fc_patch.py patch FILE --out OUT --replace-text FROM=TO [--replace-text ...]
                        [--recolor '#OLD=#NEW'] [--set-text NAME=TEXT]

Ops JSON: [{"op":"replace-text","from":"...","to":"..."},
           {"op":"set-text","name":"hero title","text":"..."},   # or "id":N
           {"op":"recolor","map":{"#0E0E0E":"#FFFFFF"}},        # exact fill/stroke
           {"op":"rename","from":"old","to":"new"},
           {"op":"set","name":"card","props":{"cornerRadius":16}},
           {"op":"delete","name":"scratch"}]
Patch resolves targets from document.json locally, emits ONE figcraft-cli
run script (one call, all-or-nothing), prints a compact change report.
Never edits FILE in place unless --out equals it and --in-place given.
"""
import argparse, collections, json, os, re, subprocess, sys, tempfile, zipfile

def load(path):
    with zipfile.ZipFile(path) as z:
        return json.loads(z.read("document.json"))

def nodes(doc):
    return {int(k): v for k, v in doc["nodes"].items()}

def hexof(c):
    return "#%02X%02X%02X" % tuple(round(c[k] * 255) for k in "rgb")

def walk(doc, root=None, depth=0, max_depth=99):
    ns = nodes(doc)
    roots = [root] if root else doc["pages"]
    def rec(i, d):
        n = ns[i]
        yield i, n, d
        if d < max_depth:
            for c in n.get("children") or []:
                yield from rec(c, d + 1)
    for r in roots:
        yield from rec(r, depth)

def line(i, n, d):
    t = (n.get("characters") or "").replace("\n", " ")[:48]
    return "%s%d %s %r %gx%g%s" % ("  " * d, i, n["type"], n.get("name", ""),
                                   n.get("width", 0), n.get("height", 0),
                                   (" " + repr(t)) if t else "")

def cmd_outline(a):
    doc = load(a.file)
    root = None
    if a.frame:
        root = next((i for i, n, _ in walk(doc)
                     if a.frame.lower() in n.get("name", "").lower()), None)
        if root is None: sys.exit("frame not found: " + a.frame)
    for i, n, d in walk(doc, root, max_depth=a.depth):
        print(line(i, n, d))

def cmd_find(a):
    doc = load(a.file); q = a.query.lower(); hits = 0
    for i, n, d in walk(doc):
        if q in n.get("name", "").lower() or q in (n.get("characters") or "").lower():
            print(line(i, n, 0)); hits += 1
    print("%d hits" % hits)

def cmd_census(a):
    doc = load(a.file); colours, fonts = collections.Counter(), collections.Counter()
    for i, n, d in walk(doc):
        for paint in (n.get("fills") or []) + (n.get("strokes") or []):
            if paint.get("type") == "solid" and paint.get("color"):
                colours[hexof(paint["color"])] += 1
        st = n.get("style") or {}
        if st.get("font_family"):
            fonts["%s %s %g" % (st["font_family"], st.get("font_style", ""), st.get("font_size", 0))] += 1
    print("nodes", len(nodes(doc)))
    print("colours", dict(colours.most_common()))
    print("fonts", dict(fonts.most_common()))

def resolve(doc, op):
    ns = nodes(doc)
    if op.get("id"): return [int(op["id"])]
    name = (op.get("name") or "").lower()
    return [i for i, n in ns.items() if n.get("name", "").lower() == name]

def build_steps(doc, ops):
    ns, steps, report = nodes(doc), [], []
    for op in ops:
        kind = op["op"]
        if kind == "replace-text":
            pat = re.compile(r"\s+".join(re.escape(w) for w in op["from"].split()))
            hits = [i for i, n in ns.items() if pat.search(n.get("characters") or "")]
            for i in hits:
                steps.append({"command": "text.set", "params": {
                    "id": i, "characters": pat.sub(op["to"], ns[i]["characters"])}})
            report.append("replace-text %r->%r: %d layers" % (op["from"], op["to"], len(hits)))
        elif kind == "set-text":
            ids = resolve(doc, op)
            for i in ids:
                steps.append({"command": "text.set", "params": {"id": i, "characters": op["text"]}})
            report.append("set-text %s: %d layers" % (op.get("name") or op.get("id"), len(ids)))
        elif kind == "recolor":
            cmap = {k.upper(): v.upper() for k, v in op["map"].items()}
            count = 0
            for i, n in ns.items():
                props = {}
                for field in ("fills", "strokes"):
                    paints = n.get(field) or []
                    if any(p.get("type") == "solid" and p.get("color")
                           and hexof(p["color"]) in cmap for p in paints):
                        props[field] = [
                            cmap[hexof(p["color"])] if p.get("type") == "solid"
                            and p.get("color") and hexof(p["color"]) in cmap
                            else (hexof(p["color"]) if p.get("type") == "solid" and p.get("color") else p)
                            for p in paints]
                if props:
                    steps.append({"command": "node.set", "params": dict(id=i, **props)})
                    count += 1
            report.append("recolor %s: %d layers" % (cmap, count))
        elif kind == "rename":
            ids = [i for i, n in ns.items() if op["from"] in n.get("name", "")]
            for i in ids:
                steps.append({"command": "object.rename", "params": {
                    "ids": [i], "name": ns[i]["name"].replace(op["from"], op["to"])}})
            report.append("rename %r->%r: %d layers" % (op["from"], op["to"], len(ids)))
        elif kind == "set":
            ids = resolve(doc, op)
            for i in ids:
                steps.append({"command": "node.set", "params": dict(id=i, **op["props"])})
            report.append("set %s %s: %d layers" % (op.get("name") or op.get("id"), op["props"], len(ids)))
        elif kind == "delete":
            ids = resolve(doc, op)
            if ids:
                steps.append({"command": "edit.delete", "params": {"ids": ids}})
            report.append("delete %s: %d layers" % (op.get("name") or op.get("id"), len(ids)))
        else:
            sys.exit("unknown op: " + kind)
    return steps, report

def cmd_patch(a):
    ops = json.load(open(a.ops)) if a.ops else []
    for s in a.replace_text or []:
        f, _, t = s.partition("="); ops.append({"op": "replace-text", "from": f, "to": t})
    if a.recolor:
        ops.append({"op": "recolor", "map": dict(s.split("=", 1) for s in a.recolor)})
    for s in a.set_text or []:
        f, _, t = s.partition("="); ops.append({"op": "set-text", "name": f, "text": t})
    if not ops: sys.exit("no ops")
    doc = load(a.file)
    steps, report = build_steps(doc, ops)
    if not steps: sys.exit("ops matched nothing:\n" + "\n".join(report))
    cli = a.cli or os.environ.get("FIGCRAFT_CLI", "figcraft-cli")
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f:
        json.dump(steps, f); script = f.name
    cmd = [cli, "run", script, "--in", a.file, "--out", a.out]
    if os.path.abspath(a.out) == os.path.abspath(a.file):
        if not a.in_place: sys.exit("--out equals input; pass --in-place to allow")
        cmd.append("--in-place")
    r = subprocess.run(cmd, capture_output=True, text=True)
    os.unlink(script)
    if r.returncode:
        sys.exit("figcraft-cli failed:\n" + (r.stdout + r.stderr)[-2000:])
    print("\n".join(report))
    print("%d steps, 1 CLI call -> %s" % (len(steps), a.out))

def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="cmd", required=True)
    o = sub.add_parser("outline"); o.add_argument("file")
    o.add_argument("--depth", type=int, default=99); o.add_argument("--frame")
    o.set_defaults(fn=cmd_outline)
    f = sub.add_parser("find"); f.add_argument("file"); f.add_argument("query")
    f.set_defaults(fn=cmd_find)
    c = sub.add_parser("census"); c.add_argument("file"); c.set_defaults(fn=cmd_census)
    pt = sub.add_parser("patch"); pt.add_argument("file")
    pt.add_argument("--out", required=True); pt.add_argument("--ops")
    pt.add_argument("--cli"); pt.add_argument("--in-place", action="store_true")
    pt.add_argument("--replace-text", action="append")
    pt.add_argument("--recolor", action="append")
    pt.add_argument("--set-text", action="append")
    pt.set_defaults(fn=cmd_patch)
    a = p.parse_args(); a.fn(a)

if __name__ == "__main__":
    main()
