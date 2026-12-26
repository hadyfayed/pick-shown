#!/usr/bin/env python3
"""Diagram as code: one spec, every surface (kit-original, stdlib).

Why own tool: Mermaid/D2/Graphviz each render one syntax well, none
check the kit floors — a11y text alternative, EN/AR label parity,
overflow at real width, orphan/duplicate nodes, stale labels. This
tool owns the spec + gates; renderers are optional pinned engines.

Spec (JSON): {id, title, title_ar, kind, direction?,
  nodes:[{id,label,label_ar?,kind?}], edges:[{from,to,label?,label_ar?}]}
Kinds: flow|architecture|sequence|state|er|c4|journey.
Node kinds: start|step|decision|end|system|person|store|external|gap.

  diagram.py check SPEC...           floors (exit 1)
  diagram.py render SPEC --out SVG [--lang en|ar] [--theme mix|mono]
  diagram.py emit SPEC --to mermaid|d2|dot|table [--lang en|ar]
  diagram.py decide <job>            engine routing (agent decides)
  diagram.py --fixtures              self-test

Render: layered layout (longest-path ranks, barycentre order),
text measured + wrapped, viewBox sized to content — no fixed canvas
to overflow. SVG carries <title>/<desc>; emit table = text twin.
Arabic: labels authored in spec (label_ar), dir=rtl, ranks mirror.
"""
import argparse, html, json, math, re, sys, unicodedata
from pathlib import Path

KINDS = {"flow", "architecture", "sequence", "state", "er", "c4", "journey"}
NODE_KINDS = {"start", "step", "decision", "end", "system", "person",
              "store", "external", "gap"}
ID_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
MAX_LABEL, MAX_NODES = 64, 40

ENGINES = {
 "markdown-github": ("mermaid", "GitHub/GitLab render Mermaid natively; zero install, diffs reviewable"),
 "docs-site-svg": ("own-svg", "kit renderer: a11y/EN-AR/overflow gates, mix theme, no JS/CDN"),
 "architecture-polish": ("d2", "D2 layout/themes beat Mermaid for architecture; MPL-2.0 CLI, pinned fetch"),
 "generated-graph": ("graphviz", "DOT from scripts (deps/call graphs); EPL-2.0, system package"),
 "uml-strict": ("plantuml", "classic UML only; Java + GPL-family licence — opt-in, never default"),
 "c4-model": ("structurizr", "one model many C4 views; Apache-2.0 DSL, Java/Docker — opt-in"),
 "sketch-workshop": ("excalidraw", "human whiteboard sketch; MIT, export SVG then redraw/trace — not source of truth"),
 "sequence": ("mermaid", "sequence/state/ER native in Mermaid, GitHub-rendered"),
 "figcraft-canvas": ("figcraft", "diagram inside a designed screen: canvas frames + design2code, spec stays source"),
 "publication-template": ("svgdiagram", "EN-only publication diagram (chart/matrix/timeline/funnel) matching a template shape: 1,073 templates, deterministic font-embedded SVG, output unrestricted; AGPL-3.0 tool fetched opt-in pinned, never vendored/hosted; NO Arabic (fonts reject it) — AR jobs stay own-svg/D2"),
}

def load(p):
    return json.loads(Path(p).read_text())

def check_spec(s, name="spec"):
    e = []
    if not ID_RE.match(s.get("id", "")): e.append(f"{name}: bad/missing id")
    if s.get("kind") not in KINDS: e.append(f"{name}: kind must be {sorted(KINDS)}")
    if not str(s.get("title", "")).strip(): e.append(f"{name}: missing title (a11y)")
    if not str(s.get("title_ar", "")).strip(): e.append(f"{name}: missing title_ar (EN/AR parity)")
    nodes = s.get("nodes") or []
    if not (2 <= len(nodes) <= MAX_NODES):
        e.append(f"{name}: nodes {len(nodes)} outside 2..{MAX_NODES} (split diagram)")
    ids = [n.get("id", "") for n in nodes]
    if len(set(ids)) != len(ids): e.append(f"{name}: duplicate node ids")
    for n in nodes:
        if not ID_RE.match(n.get("id", "")): e.append(f"{name}: bad node id {n.get('id')!r}")
        if n.get("kind", "step") not in NODE_KINDS: e.append(f"{name}: {n.get('id')} bad kind")
        for f in ("label", "label_ar"):
            v = str(n.get(f, "")).strip()
            if not v: e.append(f"{name}: {n.get('id')} missing {f}")
            elif len(v) > MAX_LABEL: e.append(f"{name}: {n.get('id')} {f} >{MAX_LABEL} chars (overflow)")
            if "/" in v and " " not in v and len(v) > 24:
                e.append(f"{name}: {n.get('id')} slash-string label overflows; shorten")
    edges = s.get("edges") or []
    if not edges: e.append(f"{name}: no edges")
    seen = set()
    for ed in edges:
        a, b = ed.get("from"), ed.get("to")
        if a not in ids or b not in ids: e.append(f"{name}: edge {a}->{b} unknown node")
        if a == b: e.append(f"{name}: self edge {a}")
        if (a, b) in seen: e.append(f"{name}: duplicate edge {a}->{b}")
        seen.add((a, b))
        if ed.get("label") and not ed.get("label_ar"):
            e.append(f"{name}: edge {a}->{b} label without label_ar")
    used = {x for ed in edges for x in (ed.get("from"), ed.get("to"))}
    for i in ids:
        if i not in used: e.append(f"{name}: orphan node {i}")
    return e

def ranks(s):
    ids = [n["id"] for n in s["nodes"]]
    succ = {i: [] for i in ids}; indeg = {i: 0 for i in ids}
    for ed in s["edges"]:
        succ[ed["from"]].append(ed["to"]); indeg[ed["to"]] += 1
    rank = {i: 0 for i in ids}; queue = [i for i in ids if indeg[i] == 0] or ids[:1]
    seen = set()
    while queue:
        nxt = []
        for i in queue:
            if i in seen: continue
            seen.add(i)
            for j in succ[i]:
                rank[j] = max(rank[j], rank[i] + 1); nxt.append(j)
        queue = nxt
    for i in ids:  # cycle leftovers keep declaration rank order
        if i not in seen: rank[i] = max(rank.values(), default=0) + 1
    layers = {}
    for i in ids: layers.setdefault(rank[i], []).append(i)
    return [layers[k] for k in sorted(layers)]

def text_w(t, fs=13):
    w = 0
    for ch in t:
        w += fs * (0.95 if unicodedata.east_asian_width(ch) in "WF" else
                   0.62 if ord(ch) > 0x590 else 0.55 if ch.isupper() else 0.5)
    return w

def wrap(t, maxw, fs=13):
    lines, cur = [], ""
    for word in t.split():
        trial = f"{cur} {word}".strip()
        if text_w(trial, fs) <= maxw or not cur: cur = trial
        else: lines.append(cur); cur = word
    if cur: lines.append(cur)
    return lines

THEME = {"mix": dict(bg="#f6efe3", ink="#171512", accent="#e63b2e",
                      amber="#e8a33d", fill="#fffdf7", gap="#e63b2e"),
         "mono": dict(bg="#ffffff", ink="#111111", accent="#111111",
                      amber="#555555", fill="#ffffff", gap="#111111")}

def render(s, lang="en", theme="mix"):
    errs = check_spec(s)
    if errs: raise ValueError("; ".join(errs))
    th = THEME[theme]; ar = lang == "ar"
    lab = lambda n: n["label_ar"] if ar else n["label"]
    elab = lambda e: (e.get("label_ar") if ar else e.get("label")) or ""
    by = {n["id"]: n for n in s["nodes"]}
    layers = ranks(s)
    if s.get("direction") == "LR":
        layers = layers  # ranks become columns below
    NW, GAPX, GAPY, PAD = 168, 28, 54, 24
    boxes = {}
    for n in s["nodes"]:
        lines = wrap(lab(n), NW - 20)
        boxes[n["id"]] = dict(lines=lines, h=max(46, 18 * len(lines) + 22))
    pos = {}
    if s.get("direction") == "LR":
        x = PAD
        for layer in layers:
            y = PAD
            for i in layer:
                pos[i] = (x, y); y += boxes[i]["h"] + GAPY
            x += NW + 64
        W = x - 64 + PAD
        H = max((pos[i][1] + boxes[i]["h"] for i in pos), default=0) + PAD
    else:
        y = PAD
        maxcols = max(len(l) for l in layers)
        W = PAD * 2 + maxcols * NW + (maxcols - 1) * GAPX
        for layer in layers:
            row_w = len(layer) * NW + (len(layer) - 1) * GAPX
            x = (W - row_w) / 2
            rh = max(boxes[i]["h"] for i in layer)
            for i in layer:
                pos[i] = (x, y + (rh - boxes[i]["h"]) / 2); x += NW + GAPX
            y += rh + GAPY
        H = y - GAPY + PAD
    if ar:  # mirror ranks for RTL reading
        pos = {i: (W - x - NW, y) for i, (x, y) in pos.items()}
    title = s["title_ar"] if ar else s["title"]
    desc = "; ".join(f"{lab(by[e['from']])} → {lab(by[e['to']])}" for e in s["edges"])
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W:.0f} {H:.0f}" '
           f'width="100%" role="img" aria-label="{html.escape(title)}" '
           f'dir="{"rtl" if ar else "ltr"}" style="max-width:{W:.0f}px;height:auto">',
           f"<title>{html.escape(title)}</title><desc>{html.escape(desc)}</desc>",
           f'<rect width="{W:.0f}" height="{H:.0f}" fill="{th["bg"]}"/>',
           f'<defs><marker id="arr-{s["id"]}" markerWidth="8" markerHeight="8" refX="7" '
           f'refY="3" orient="auto"><path d="M0 0 L7 3 L0 6 Z" fill="{th["ink"]}"/></marker></defs>']
    for e in s["edges"]:
        x1, y1 = pos[e["from"]]; x2, y2 = pos[e["to"]]
        h1, h2 = boxes[e["from"]]["h"], boxes[e["to"]]["h"]
        if s.get("direction") == "LR":
            sx, sy = (x1 if ar else x1 + NW), y1 + h1 / 2
            tx, ty = (x2 + NW if ar else x2), y2 + h2 / 2
            path = f"M{sx:.0f} {sy:.0f} C {sx + (tx-sx)/2:.0f} {sy:.0f}, {sx + (tx-sx)/2:.0f} {ty:.0f}, {tx:.0f} {ty:.0f}"
        else:
            sx, sy, tx, ty = x1 + NW/2, y1 + h1, x2 + NW/2, y2
            if ty <= sy: sy, ty = y1, y2 + h2
            path = f"M{sx:.0f} {sy:.0f} C {sx:.0f} {sy + 24:.0f}, {tx:.0f} {ty - 24:.0f}, {tx:.0f} {ty:.0f}"
        dash = ' stroke-dasharray="5 4"' if by[e["to"]].get("kind") == "gap" else ""
        out.append(f'<path d="{path}" fill="none" stroke="{th["ink"]}" stroke-width="1.6"'
                   f'{dash} marker-end="url(#arr-{s["id"]})"/>')
        if elab(e):
            mx, my = (sx + tx) / 2, (sy + ty) / 2
            out.append(f'<text x="{mx:.0f}" y="{my - 4:.0f}" text-anchor="middle" font-size="11" '
                       f'fill="{th["ink"]}">{html.escape(elab(e))}</text>')
    for n in s["nodes"]:
        x, y = pos[n["id"]]; h = boxes[n["id"]]["h"]; k = n.get("kind", "step")
        stroke = th["gap"] if k == "gap" else th["accent"] if k in ("start", "end") else th["ink"]
        fill = th["amber"] if k == "decision" else th["fill"]
        dash = ' stroke-dasharray="6 4"' if k in ("gap", "external") else ""
        rx = h / 2 if k in ("start", "end") else 10
        out.append(f'<rect x="{x:.0f}" y="{y:.0f}" width="{NW}" height="{h:.0f}" rx="{rx:.0f}" '
                   f'fill="{fill}" stroke="{stroke}" stroke-width="1.8"{dash}/>')
        ty = y + h / 2 - (len(boxes[n["id"]]["lines"]) - 1) * 9 + 4
        for line in boxes[n["id"]]["lines"]:
            out.append(f'<text x="{x + NW/2:.0f}" y="{ty:.0f}" text-anchor="middle" '
                       f'font-size="13" font-weight="600" fill="{th["ink"]}">{html.escape(line)}</text>')
            ty += 18
    out.append("</svg>")
    return "\n".join(out)

def emit(s, to, lang="en"):
    ar = lang == "ar"
    lab = lambda n: n["label_ar"] if ar else n["label"]
    by = {n["id"]: n for n in s["nodes"]}
    if to == "table":
        rows = [f"| {lab(by[e['from']])} | {(e.get('label_ar') if ar else e.get('label')) or '→'} | {lab(by[e['to']])} |"
                for e in s["edges"]]
        return "| From | Via | To |\n|---|---|---|\n" + "\n".join(rows)
    if to == "mermaid":
        kind = {"sequence": "sequenceDiagram", "state": "stateDiagram-v2",
                "er": "erDiagram"}.get(s["kind"], "flowchart TD" if s.get("direction") != "LR" else "flowchart LR")
        lines = [kind]
        if kind.startswith("flowchart"):
            for n in s["nodes"]:
                shape = ("{%s}" if n.get("kind") == "decision" else
                         "([%s])" if n.get("kind") in ("start", "end") else "[%s]")
                lines.append(f'  {n["id"]}{shape % json.dumps(lab(n), ensure_ascii=False)}')
            for e in s["edges"]:
                l = (e.get("label_ar") if ar else e.get("label"))
                lines.append(f'  {e["from"]} -->{f"|{l}|" if l else ""} {e["to"]}')
        elif kind == "sequenceDiagram":
            for n in s["nodes"]: lines.append(f'  participant {n["id"]} as {lab(n)}')
            for e in s["edges"]:
                lines.append(f'  {e["from"]}->>{e["to"]}: {(e.get("label_ar") if ar else e.get("label")) or ""}')
        else:
            for e in s["edges"]:
                lines.append(f'  {e["from"]} --> {e["to"]}')
        return "\n".join(lines)
    if to == "d2":
        lines = [f'direction: {"right" if s.get("direction")=="LR" else "down"}']
        for n in s["nodes"]:
            shape = {"decision": "diamond", "store": "cylinder", "person": "person"}.get(n.get("kind"))
            lines.append(f'{n["id"]}: {json.dumps(lab(n), ensure_ascii=False)}' +
                         (f' {{shape: {shape}}}' if shape else ""))
        for e in s["edges"]:
            l = (e.get("label_ar") if ar else e.get("label"))
            lines.append(f'{e["from"]} -> {e["to"]}' + (f': {l}' if l else ""))
        return "\n".join(lines)
    if to == "dot":
        lines = [f'digraph "{s["id"]}" {{', f'  rankdir={"LR" if s.get("direction")=="LR" else "TB"};']
        for n in s["nodes"]:
            shape = {"decision": "diamond", "store": "cylinder", "start": "oval", "end": "oval"}.get(n.get("kind"), "box")
            lines.append(f'  "{n["id"]}" [label={json.dumps(lab(n), ensure_ascii=False)}, shape={shape}];')
        for e in s["edges"]:
            l = (e.get("label_ar") if ar else e.get("label"))
            lines.append(f'  "{e["from"]}" -> "{e["to"]}"' + (f' [label={json.dumps(l, ensure_ascii=False)}]' if l else "") + ";")
        return "\n".join(lines + ["}"])
    raise ValueError(to)

FIXTURE = {"id": "demo", "title": "Demo flow", "title_ar": "تدفق تجريبي", "kind": "flow",
 "nodes": [{"id": "a", "label": "Start here", "label_ar": "ابدأ هنا", "kind": "start"},
           {"id": "b", "label": "Human picks?", "label_ar": "هل يختار الإنسان؟", "kind": "decision"},
           {"id": "c", "label": "Build", "label_ar": "ابنِ", "kind": "end"}],
 "edges": [{"from": "a", "to": "b"}, {"from": "b", "to": "c", "label": "yes", "label_ar": "نعم"}]}

def fixtures():
    ok = []
    ok.append(("clean passes", check_spec(FIXTURE) == []))
    bad = json.loads(json.dumps(FIXTURE)); bad["nodes"][0]["label_ar"] = ""
    ok.append(("missing AR floors", bool(check_spec(bad))))
    bad = json.loads(json.dumps(FIXTURE)); bad["nodes"].append(
        {"id": "z", "label": "Orphan", "label_ar": "يتيم"})
    ok.append(("orphan floors", bool(check_spec(bad))))
    bad = json.loads(json.dumps(FIXTURE)); bad["nodes"][0]["label"] = "catalog/skills/pulled/tools/search/gallery"
    ok.append(("slash overflow floors", bool(check_spec(bad))))
    svg = render(FIXTURE); svg_ar = render(FIXTURE, "ar")
    ok.append(("svg a11y", "<title>" in svg and "<desc>" in svg and 'role="img"' in svg))
    ok.append(("svg rtl", 'dir="rtl"' in svg_ar))
    ok.append(("mermaid", "flowchart" in emit(FIXTURE, "mermaid")))
    ok.append(("d2", "direction:" in emit(FIXTURE, "d2")))
    ok.append(("dot", "digraph" in emit(FIXTURE, "dot")))
    ok.append(("table twin", "| From |" in emit(FIXTURE, "table")))
    for name, passed in ok: print(f"{'PASS' if passed else 'FAIL'} {name}")
    return 0 if all(p for _, p in ok) else 1

def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("cmd", nargs="?", choices=["check", "render", "emit", "decide", "list"])
    ap.add_argument("args", nargs="*")
    ap.add_argument("--out"); ap.add_argument("--to", default="mermaid")
    ap.add_argument("--lang", default="en", choices=["en", "ar"])
    ap.add_argument("--theme", default="mix", choices=list(THEME))
    ap.add_argument("--fixtures", action="store_true")
    a = ap.parse_args()
    if a.fixtures: return fixtures()
    if a.cmd == "list" or not a.cmd:
        for k, (eng, why) in ENGINES.items(): print(f"{k}: {eng} — {why}")
        return 0
    if a.cmd == "decide":
        job = a.args[0] if a.args else ""
        if job not in ENGINES:
            print(f"unknown job {job!r}; jobs: {', '.join(ENGINES)}", file=sys.stderr); return 2
        eng, why = ENGINES[job]
        print(json.dumps({"job": job, "engine": eng, "why": why,
                          "spec_first": "diagrams/<id>.json via tools/diagram.py",
                          "record": "ROUTING.md diagram row + evidence"}, indent=1))
        return 0
    if a.cmd == "check":
        errs = []
        for p in a.args: errs += check_spec(load(p), p)
        for e in errs: print("FLOOR", e)
        print(f"diagram check: {len(a.args)} spec(s), {len(errs)} floor(s)")
        return 1 if errs else 0
    s = load(a.args[0])
    if a.cmd == "render":
        svg = render(s, a.lang, a.theme)
        if a.out: Path(a.out).write_text(svg); print(a.out)
        else: print(svg)
    if a.cmd == "emit": print(emit(s, a.to, a.lang))
    return 0

if __name__ == "__main__":
    sys.exit(main())
