#!/usr/bin/env python3
"""Local visual-QA acceptance: boxed screenshot diff, journey->Playwright,
selector healing, trace/HAR root-cause report. 100% local, no uploads.

Usage:
  visual_qa.py compare BASE.png CAND.png [--ignore x,y,w,h]... [--max-diff 0.1]
               [--threshold 0.1] [--out diff.png] [--json]
  visual_qa.py triage BASE.png CAND.png [--packet DIR] [--label NAME]
               [--ignore x,y,w,h]... [--max-diff 0.1] [--json]
               # pixels-first: within allowance = PASS, no model call;
               # above = NEEDS-REVIEW packet (baseline/candidate/diff,
               # regions, fail-when-unsure checklist), never bare FAIL
  visual_qa.py compile JOURNEY.json|yaml [--out journey.spec.ts]
  visual_qa.py heal --html new.html [--previous-html old.html] --selectors "#a,.b"
  visual_qa.py proof --trace trace.zip|file.har [--baseline b.png --candidate c.png]
               [--out ACCEPTANCE.md]
  visual_qa.py contrast IMAGE --fg #rrggbb [--region x,y,w,h] [--min 4.5]
               [--percentile 5] [--json]   # text colour over the actual
               # rendered background (photo/gradient), not a token pair;
               # region = background behind the text, glyphs excluded
  visual_qa.py selftest
Exit 0 pass/ok, 1 diff over budget or failures found, 2 usage/UNVERIFIED."""
import argparse, json, re, sys, zipfile
from html.parser import HTMLParser
from pathlib import Path

# ---------- compare: perceptual (YIQ) diff, AA-tolerant, boxed regions ----------
def _yiq(c):
    r, g, b = c
    return (0.29889531*r + 0.58662247*g + 0.11448223*b,
            0.59597799*r - 0.27417610*g - 0.32180189*b,
            0.21147017*r - 0.52261711*g + 0.31114694*b)

def compare(base, cand, ignore=(), max_diff=0.1, threshold=0.1, out=None):
    try:
        from PIL import Image, ImageDraw
    except ImportError:
        return {"verdict": "UNVERIFIED", "reason": "Pillow not installed"}, 2
    a, b = Image.open(base).convert("RGB"), Image.open(cand).convert("RGB")
    if a.size != b.size:
        return {"verdict": "FAIL", "reason": f"size differs {a.size} vs {b.size}"}, 1
    w, h = a.size
    pa, pb = a.load(), b.load()
    ignored = [[False]*w for _ in range(h)]
    for (x, y, iw, ih) in ignore:
        for yy in range(max(0, y), min(h, y+ih)):
            for xx in range(max(0, x), min(w, x+iw)):
                ignored[yy][xx] = True
    # YIQ squared distance; max ~35215. threshold 0..1 of that, AA pixels
    # (near a same-colour neighbour in either image) count at 1/4 weight.
    limit = 35215 * threshold * threshold
    changed = [[False]*w for _ in range(h)]
    total = counted = 0
    for y in range(h):
        for x in range(w):
            if ignored[y][x]:
                continue
            counted += 1
            if pa[x, y] == pb[x, y]:
                continue
            ya, yb = _yiq(pa[x, y]), _yiq(pb[x, y])
            d = 0.5053*(ya[0]-yb[0])**2 + 0.299*(ya[1]-yb[1])**2 + 0.1957*(ya[2]-yb[2])**2
            if d <= limit:
                continue
            aa = any(0 <= x+dx < w and 0 <= y+dy < h and
                     (pa[x+dx, y+dy] == pb[x, y] or pb[x+dx, y+dy] == pa[x, y])
                     for dx, dy in ((1,0),(-1,0),(0,1),(0,-1)))
            if aa and d <= limit*4:
                continue
            changed[y][x] = True
            total += 1
    # cluster changed pixels into boxes on a coarse grid, merge neighbours
    cell = max(4, min(w, h)//60 or 4)
    cells = {(x//cell, y//cell) for y in range(h) for x in range(w) if changed[y][x]}
    regions = []
    while cells:
        seed = cells.pop(); stack, comp = [seed], [seed]
        while stack:
            cx, cy = stack.pop()
            for n in [(cx+dx, cy+dy) for dx in (-1,0,1) for dy in (-1,0,1)]:
                if n in cells:
                    cells.discard(n); stack.append(n); comp.append(n)
        xs = [c[0] for c in comp]; ys = [c[1] for c in comp]
        regions.append({"x": min(xs)*cell, "y": min(ys)*cell,
                        "w": (max(xs)+1)*cell-min(xs)*cell,
                        "h": (max(ys)+1)*cell-min(ys)*cell})
    regions.sort(key=lambda r: -r["w"]*r["h"])
    pct = round(100*total/counted, 4) if counted else 0.0
    # a large changed block fails even if it is a small share of a long page
    biggest = max((r["w"]*r["h"] for r in regions), default=0)
    block_fail = biggest > 0.02*w*h and pct > max_diff/10
    ok = pct <= max_diff and not block_fail
    if out:
        img = b.copy(); d = ImageDraw.Draw(img)
        for r in regions:
            d.rectangle([r["x"], r["y"], r["x"]+r["w"], r["y"]+r["h"]], outline=(255,0,0), width=2)
        img.save(out)
    return {"verdict": "PASS" if ok else "FAIL", "diff_percent": pct,
            "changed_pixels": total, "regions": regions[:50],
            "max_diff_percent": max_diff, "ignore_regions": [list(i) for i in ignore]}, (0 if ok else 1)

# ---------- triage: pixels first, model only above allowance ----------
REVIEW_CHECKLIST = [
    "Every boxed region is explained by an intended change (name it per region).",
    "No clipped, overflowing, or overlapping text/content in any region.",
    "No missing or changed copy; EN and AR renders checked as a pair where both exist.",
    "Layout shift is intentional; nothing moved that the change did not name.",
    "Contrast and focus/state appearance did not regress in changed regions.",
    "Ignore regions still cover only clocks/ads/animation, not real content.",
    "Verdict PASS only if every item above is yes; if unsure on any item, FAIL.",
]

def triage(base, cand, ignore=(), max_diff=0.1, threshold=0.1,
           packet=None, label="visual"):
    """Pixels-first gate. Matching renders (the common EN/AR pair
    case) pass on pixel evidence alone — no model call spent.
    Above allowance, do not bare-FAIL: emit a needs-review packet a
    model/human can judge in one look, with a fail-when-unsure
    checklist so clipped cards cannot wave through."""
    r, code = compare(base, cand, ignore, max_diff, threshold)
    if r["verdict"] == "PASS":
        return {**r, "triage": "pass", "model_review": "not-required",
                "packet": None}, 0
    if r["verdict"] == "UNVERIFIED":
        return {**r, "triage": "unverified", "model_review": "blocked",
                "packet": None}, 2
    packet_dir = Path(packet) if packet else Path(f"{label}-review-packet")
    packet_dir.mkdir(parents=True, exist_ok=True)
    import shutil
    shutil.copyfile(base, packet_dir / "baseline.png")
    shutil.copyfile(cand, packet_dir / "candidate.png")
    compare(base, cand, ignore, max_diff, threshold,
            out=str(packet_dir / "diff.png"))
    result = {**r, "verdict": "NEEDS-REVIEW", "triage": "needs-review",
              "model_review": "required", "label": label,
              "packet": str(packet_dir),
              "files": ["baseline.png", "candidate.png", "diff.png",
                        "REVIEW.md", "packet.json"],
              "checklist": REVIEW_CHECKLIST}
    lines = [f"# Visual review packet — {label}", "",
             f"Diff {r.get('diff_percent')}% (allowance {max_diff}%), "
             f"{len(r.get('regions', []))} boxed region(s). "
             "Pixels alone cannot pass this; judge baseline vs "
             "candidate with diff.png regions.", "", "## Regions", ""]
    for i, reg in enumerate(r.get("regions", [])[:50], 1):
        lines.append(f"{i}. x={reg['x']} y={reg['y']} "
                     f"{reg['w']}x{reg['h']}")
    lines += ["", "## Checklist (fail when unsure)", ""]
    lines += [f"- [ ] {item}" for item in REVIEW_CHECKLIST]
    lines += ["", "Record the verdict with the region explanations; "
              "an unexplained region is a FAIL, not a shrug."]
    (packet_dir / "REVIEW.md").write_text("\n".join(lines) + "\n")
    (packet_dir / "packet.json").write_text(
        json.dumps(result, indent=1) + "\n")
    return result, 1


# ---------- compile: declarative journey -> Playwright spec, semantic locators ----------
ACTIONS = {"goto","click","dblclick","hover","fill","select","check","uncheck",
           "upload","press","waitFor","expectVisible","expectHidden","expectText",
           "expectValue","expectUrl","screenshot"}
def _locator(step):
    if "role" in step:
        name = f", {{ name: {json.dumps(step['name'])} }}" if step.get("name") else ""
        return f"page.getByRole({json.dumps(step['role'])}{name})"
    if "label" in step: return f"page.getByLabel({json.dumps(step['label'])})"
    if "placeholder" in step: return f"page.getByPlaceholder({json.dumps(step['placeholder'])})"
    if "testid" in step: return f"page.getByTestId({json.dumps(step['testid'])})"
    if "text" in step: return f"page.getByText({json.dumps(step['text'])})"
    if "selector" in step: return f"page.locator({json.dumps(step['selector'])})"
    raise ValueError(f"step needs role/label/placeholder/testid/text/selector: {step}")

def compile_journey(journey):
    name = journey.get("name", "journey")
    lines = ["import { test, expect } from '@playwright/test';", "",
             f"test({json.dumps(name)}, async ({{ page }}) => {{"]
    for i, step in enumerate(journey.get("steps", [])):
        act = step.get("action")
        if act not in ACTIONS:
            raise ValueError(f"step {i}: unknown action {act!r} (allowed: {sorted(ACTIONS)})")
        v = json.dumps(step.get("value", ""))
        if act == "goto": lines.append(f"  await page.goto({json.dumps(step['url'])});")
        elif act == "expectUrl": lines.append(f"  await expect(page).toHaveURL({v});")
        elif act == "screenshot":
            lines.append(f"  await page.screenshot({{ path: {json.dumps(step.get('path','shot.png'))} }});")
        elif act == "waitFor": lines.append(f"  await page.waitForTimeout({int(step.get('ms',500))});")
        else:
            loc = _locator(step)
            m = {"click": f"{loc}.click()", "dblclick": f"{loc}.dblclick()",
                 "hover": f"{loc}.hover()", "fill": f"{loc}.fill({v})",
                 "select": f"{loc}.selectOption({v})", "check": f"{loc}.check()",
                 "uncheck": f"{loc}.uncheck()", "upload": f"{loc}.setInputFiles({v})",
                 "press": f"{loc}.press({v})",
                 "expectVisible": f"expect({loc}).toBeVisible()",
                 "expectHidden": f"expect({loc}).toBeHidden()",
                 "expectText": f"expect({loc}).toContainText({v})",
                 "expectValue": f"expect({loc}).toHaveValue({v})"}[act]
            lines.append(f"  await {m};")
    lines.append("});")
    return "\n".join(lines) + "\n"

def load_journey(path):
    text = Path(path).read_text()
    if path.endswith(".json"):
        return json.loads(text)
    # minimal YAML subset: name:/steps:/- key: value (no anchors/nesting)
    journey, step = {"steps": []}, None
    for raw in text.splitlines():
        line = raw.split("#", 1)[0].rstrip() if " #" in raw else raw.rstrip()
        if not line.strip(): continue
        m = re.match(r"^name:\s*(.+)$", line)
        if m: journey["name"] = m.group(1).strip().strip("'\""); continue
        if re.match(r"^steps:\s*$", line): continue
        m = re.match(r"^\s*-\s*(\w+):\s*(.*)$", line)
        if m:
            step = {}; journey["steps"].append(step)
        else:
            m = re.match(r"^\s+(\w+):\s*(.*)$", line)
        if m and step is not None:
            val = m.group(2).strip().strip("'\"")
            step[m.group(1)] = int(val) if val.isdigit() else val
        elif line.strip():
            raise ValueError(f"unsupported YAML line (use JSON for complex journeys): {raw!r}")
    return journey

# ---------- heal: rank unique semantic locators for broken selectors ----------
class _Dom(HTMLParser):
    def __init__(self):
        super().__init__(); self.els = []; self._cur = None
    def handle_starttag(self, tag, attrs):
        el = {"tag": tag, "attrs": dict(attrs), "text": ""}
        self.els.append(el); self._cur = el
    def handle_data(self, data):
        if self._cur is not None:
            self._cur["text"] += data.strip()

ROLE = {"button":"button","a":"link","input":"textbox","select":"combobox",
        "textarea":"textbox","h1":"heading","h2":"heading","h3":"heading","img":"img"}
def _parse(html):
    d = _Dom(); d.feed(html); return d.els

def _matches(el, sel):
    a = el["attrs"]
    if sel.startswith("#"): return a.get("id") == sel[1:]
    if sel.startswith("."): return sel[1:] in (a.get("class") or "").split()
    m = re.match(r"^(\w+)?\[([\w-]+)=['\"]?([^'\]\"]+)['\"]?\]$", sel)
    if m: return (not m.group(1) or el["tag"] == m.group(1)) and a.get(m.group(2)) == m.group(3)
    return el["tag"] == sel

def _candidates(el, els):
    a, out = el["attrs"], []
    def unique(pred): return sum(1 for e in els if pred(e)) == 1
    if a.get("data-testid") and unique(lambda e: e["attrs"].get("data-testid") == a["data-testid"]):
        out.append((100, f"getByTestId({a['data-testid']!r})"))
    role = a.get("role") or ROLE.get(el["tag"])
    name = a.get("aria-label") or el["text"][:60]
    if role and name and unique(lambda e: (e["attrs"].get("role") or ROLE.get(e["tag"])) == role
                                and (e["attrs"].get("aria-label") or e["text"][:60]) == name):
        out.append((90, f"getByRole({role!r}, {{ name: {name!r} }})"))
    if a.get("aria-label") and unique(lambda e: e["attrs"].get("aria-label") == a["aria-label"]):
        out.append((80, f"getByLabel({a['aria-label']!r})"))
    if a.get("placeholder") and unique(lambda e: e["attrs"].get("placeholder") == a["placeholder"]):
        out.append((70, f"getByPlaceholder({a['placeholder']!r})"))
    if a.get("id") and unique(lambda e: e["attrs"].get("id") == a["id"]):
        out.append((60, f"locator('#{a['id']}')"))
    return sorted(out, reverse=True)

def heal(html, selectors, previous_html=None):
    els, prev = _parse(html), _parse(previous_html) if previous_html else []
    results = []
    for sel in selectors:
        if any(_matches(e, sel) for e in els):
            results.append({"selector": sel, "status": "still-works"}); continue
        old = next((e for e in prev if _matches(e, sel)), None)
        # score new elements by shared identity signals with the old element
        scored = []
        for e in els:
            s = 0
            if old:
                if e["tag"] == old["tag"]: s += 2
                for k in ("data-testid","aria-label","placeholder","name","type"):
                    if old["attrs"].get(k) and e["attrs"].get(k) == old["attrs"][k]: s += 5
                if old["text"] and e["text"] == old["text"]: s += 5
            cands = _candidates(e, els)
            if cands and s:
                scored.append((s, cands[0][0], cands))
        scored.sort(key=lambda t: (-t[0], -t[1]))
        if not scored or (old and scored[0][0] == 0):
            results.append({"selector": sel, "status": "uncertain",
                            "reason": "no unique semantic match; marked, not guessed"})
        else:
            top = scored[0]
            ambiguous = len(scored) > 1 and scored[1][0] == top[0] and old
            results.append({"selector": sel,
                            "status": "uncertain" if ambiguous else "healed",
                            "suggestions": [c[1] for c in top[2]]})
    return results

# ---------- proof: trace.zip / HAR root cause + acceptance report ----------
_SECRET = re.compile(r"([?&](?:token|key|secret|password|auth)=)[^&\s]+", re.I)
def _mask(url): return _SECRET.sub(r"\1•••", url or "")

def proof(trace_path):
    failures = []
    if str(trace_path).endswith(".har"):
        har = json.loads(Path(trace_path).read_text())
        for e in har.get("log", {}).get("entries", []):
            st = e.get("response", {}).get("status", 0)
            if st >= 400:
                failures.append({"kind": "http", "status": st,
                                 "url": _mask(e["request"]["url"]),
                                 "method": e["request"].get("method", "GET")})
    else:  # Playwright trace.zip: NDJSON event files inside
        with zipfile.ZipFile(trace_path) as z:
            for name in z.namelist():
                if not name.endswith((".trace", ".network")): continue
                for line in z.read(name).decode("utf-8", "replace").splitlines():
                    try: ev = json.loads(line)
                    except json.JSONDecodeError: continue
                    snap = ev.get("snapshot", {}) if isinstance(ev, dict) else {}
                    resp = snap.get("response", {}) if isinstance(snap, dict) else {}
                    st = resp.get("status", 0) if isinstance(resp, dict) else 0
                    if st >= 400:
                        failures.append({"kind": "http", "status": st,
                                         "url": _mask(snap.get("request", {}).get("url", ""))})
                    if ev.get("type") in ("pageerror", "console") and \
                       (ev.get("messageType") == "error" or ev.get("type") == "pageerror"):
                        failures.append({"kind": ev["type"],
                                         "message": str(ev.get("message", ""))[:300]})
    seen, uniq = set(), []
    for f in failures:
        k = json.dumps(f, sort_keys=True)
        if k not in seen: seen.add(k); uniq.append(f)
    return uniq

def acceptance_md(diff=None, failures=()):
    lines = ["# Acceptance proof", ""]
    if diff:
        lines += [f"Visual: **{diff['verdict']}** — {diff.get('diff_percent','?')}% changed, "
                  f"{len(diff.get('regions', []))} boxed region(s).", ""]
        for r in diff.get("regions", [])[:10]:
            lines.append(f"- region x={r['x']} y={r['y']} {r['w']}×{r['h']}")
        lines.append("")
    lines.append(f"Trace failures: **{len(failures)}**")
    for f in failures:
        lines.append(f"- {f['kind']} {f.get('status','')} {_mask(f.get('url',''))} {f.get('message','')}".rstrip())
    lines += ["", "Generated locally; screenshots/traces never uploaded."]
    return "\n".join(lines) + "\n"


# ---------- contrast: fg over rendered background pixels ----------
def _lum(rgb):
    def f(v):
        v/=255
        return v/12.92 if v<=0.03928 else ((v+0.055)/1.055)**2.4
    r,g,b=(f(v) for v in rgb)
    return 0.2126*r+0.7152*g+0.0722*b

def contrast_over(image, fg_hex, region=None, minimum=4.5, percentile=5):
    """WCAG ratio of fg against every background pixel in region.
    Verdict on the low percentile, not the mean: a hero whose bright
    corner swallows white text fails even if most pixels are dark.
    Token-pair contrast (design-lint) cannot see photos/gradients."""
    try:
        from PIL import Image
    except ImportError:
        return {"verdict":"UNVERIFIED","reason":"Pillow not installed"},2
    m=re.fullmatch(r"#?([0-9a-fA-F]{6})",fg_hex or "")
    if not m: return {"verdict":"FAIL","reason":"--fg must be #rrggbb"},2
    fg=tuple(int(m.group(1)[i:i+2],16) for i in (0,2,4)); lf=_lum(fg)
    img=Image.open(image).convert("RGB")
    if region:
        x,y,w,h=region; img=img.crop((x,y,x+w,y+h))
    ratios=sorted((max(lf,_lum(px))+0.05)/(min(lf,_lum(px))+0.05)
                  for px in img.getdata())
    if not ratios: return {"verdict":"FAIL","reason":"empty region"},2
    def pct(q): return round(ratios[min(len(ratios)-1,int(q/100*len(ratios)))],2)
    below=round(100*sum(r<minimum for r in ratios)/len(ratios),2)
    gate=pct(percentile)
    return {"verdict":"PASS" if gate>=minimum else "FAIL","fg":"#"+m.group(1).lower(),
            "min_ratio":round(ratios[0],2),f"p{percentile}_ratio":gate,
            "median_ratio":pct(50),"below_min_percent":below,
            "minimum":minimum,"pixels":len(ratios)},0 if gate>=minimum else 1

# ---------- selftest ----------
def selftest():
    import tempfile
    from PIL import Image
    ok = []
    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        a = Image.new("RGB", (200, 100), "white"); a.save(td/"a.png")
        b = a.copy()
        for x in range(50, 90):
            for y in range(20, 60): b.putpixel((x, y), (255, 0, 0))
        b.save(td/"b.png")
        r, code = compare(td/"a.png", td/"b.png", out=td/"d.png")
        ok.append(("diff boxed+fail", code == 1 and r["regions"] and r["diff_percent"] > 1))
        r, code = compare(td/"a.png", td/"b.png", ignore=[(40, 10, 60, 60)])
        ok.append(("ignore region passes", code == 0))
        r, code = compare(td/"a.png", td/"a.png")
        ok.append(("identical passes", code == 0 and r["diff_percent"] == 0))
        spec = compile_journey({"name": "checkout", "steps": [
            {"action": "goto", "url": "/cart"},
            {"action": "click", "role": "button", "name": "Pay"},
            {"action": "expectText", "testid": "total", "value": "SAR"}]})
        ok.append(("journey semantic", "getByRole('button'" in spec.replace('"', "'")
                   or 'getByRole("button"' in spec))
        try:
            compile_journey({"steps": [{"action": "teleport"}]}); ok.append(("bad action", False))
        except ValueError: ok.append(("bad action rejected", True))
        old = '<button id="pay-old" data-testid="pay">Pay now</button>'
        new = '<button id="pay-v2" data-testid="pay">Pay now</button><a href="/">Home</a>'
        h = heal(new, ["#pay-old", "#missing"], old)
        ok.append(("heal unique", h[0]["status"] == "healed" and "getByTestId" in h[0]["suggestions"][0]))
        ok.append(("uncertain not guessed", h[1]["status"] == "uncertain"))
        har = {"log": {"entries": [
            {"request": {"url": "https://x.test/api?token=abc", "method": "POST"},
             "response": {"status": 500}},
            {"request": {"url": "https://x.test/ok", "method": "GET"},
             "response": {"status": 200}}]}}
        (td/"t.har").write_text(json.dumps(har))
        f = proof(td/"t.har")
        ok.append(("har root cause+masked", len(f) == 1 and "abc" not in f[0]["url"]))
        grad = Image.new("RGB",(100,10))
        for x in range(100):
            for y in range(10): grad.putpixel((x,y),(x*255//99,)*3)
        grad.save(td/"g.png")
        r,code = contrast_over(td/"g.png","#ffffff")
        ok.append(("contrast gradient fails white",code==1 and r["below_min_percent"]>40))
        Image.new("RGB",(20,20),(0,0,0)).save(td/"k.png")
        r,code = contrast_over(td/"k.png","#ffffff")
        ok.append(("contrast white on black 21",code==0 and r["min_ratio"]==21.0))
        Image.new("RGB",(20,20),(255,255,255)).save(td/"w.png")
        r,code = contrast_over(td/"w.png","#999999")
        ok.append(("contrast #999 on white 2.85 fails",code==1 and abs(r["min_ratio"]-2.85)<0.01))
        r,code = contrast_over(td/"g.png","#ffffff",region=(0,0,10,10))
        ok.append(("contrast dark region passes",code==0))
        r, code = triage(td/"a.png", td/"a.png", packet=td/"pkt-pass")
        ok.append(("triage identical passes, no packet/model",
                   code == 0 and r["model_review"] == "not-required"
                   and not (td/"pkt-pass").exists()))
        r, code = triage(td/"a.png", td/"b.png", packet=td/"pkt",
                         label="home-en")
        ok.append(("triage above allowance needs-review packet",
                   code == 1 and r["verdict"] == "NEEDS-REVIEW"
                   and all((td/"pkt"/f).is_file() for f in r["files"])
                   and "fail when unsure" in (td/"pkt"/"REVIEW.md").read_text()))
        r, code = triage(td/"a.png", td/"b.png", ignore=[(40, 10, 60, 60)])
        ok.append(("triage ignore-region passes without model", code == 0))
        md = acceptance_md({"verdict": "FAIL", "diff_percent": 2.0,
                            "regions": [{"x":1,"y":2,"w":3,"h":4}]}, f)
        ok.append(("acceptance md", "Acceptance proof" in md and "500" in md))
    for name, passed in ok:
        print(f"{'ok' if passed else 'FAIL'} {name}")
    print(f"visual_qa selftest {sum(p for _, p in ok)}/{len(ok)}")
    return 0 if all(p for _, p in ok) else 1

def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="cmd")
    c = sub.add_parser("compare"); c.add_argument("base"); c.add_argument("cand")
    c.add_argument("--ignore", action="append", default=[])
    c.add_argument("--max-diff", type=float, default=0.1)
    c.add_argument("--threshold", type=float, default=0.1)
    c.add_argument("--out"); c.add_argument("--json", action="store_true")
    t = sub.add_parser("triage"); t.add_argument("base"); t.add_argument("cand")
    t.add_argument("--ignore", action="append", default=[])
    t.add_argument("--max-diff", type=float, default=0.1)
    t.add_argument("--threshold", type=float, default=0.1)
    t.add_argument("--packet"); t.add_argument("--label", default="visual")
    t.add_argument("--json", action="store_true")
    j = sub.add_parser("compile"); j.add_argument("journey"); j.add_argument("--out")
    h = sub.add_parser("heal"); h.add_argument("--html", required=True)
    h.add_argument("--previous-html"); h.add_argument("--selectors", required=True)
    pr = sub.add_parser("proof"); pr.add_argument("--trace", required=True)
    pr.add_argument("--baseline"); pr.add_argument("--candidate")
    pr.add_argument("--out", default="ACCEPTANCE.md")
    ct = sub.add_parser("contrast"); ct.add_argument("image")
    ct.add_argument("--fg",required=True); ct.add_argument("--region")
    ct.add_argument("--min",type=float,default=4.5)
    ct.add_argument("--percentile",type=float,default=5)
    ct.add_argument("--json",action="store_true")
    sub.add_parser("selftest")
    a = p.parse_args(argv)
    if a.cmd == "selftest": return selftest()
    if a.cmd == "contrast":
        region=tuple(int(v) for v in a.region.split(",")) if a.region else None
        r,code=contrast_over(a.image,a.fg,region,a.min,a.percentile)
        print(json.dumps(r,indent=1) if a.json else
              f"{r['verdict']} fg={r.get('fg')} min={r.get('min_ratio')} "
              f"p{a.percentile:g}={r.get(f'p{a.percentile:g}_ratio')} "
              f"below {a.min}: {r.get('below_min_percent')}%")
        return code
    if a.cmd == "compare":
        ignore = [tuple(int(v) for v in s.split(",")) for s in a.ignore]
        r, code = compare(a.base, a.cand, ignore, a.max_diff, a.threshold, a.out)
        print(json.dumps(r, indent=1) if a.json else
              f"{r['verdict']} diff={r.get('diff_percent','?')}% regions={len(r.get('regions',[]))}")
        return code
    if a.cmd == "triage":
        ignore = [tuple(int(v) for v in s.split(",")) for s in a.ignore]
        r, code = triage(a.base, a.cand, ignore, a.max_diff, a.threshold,
                         packet=a.packet, label=a.label)
        print(json.dumps(r, indent=1) if a.json else
              f"{r['verdict']} diff={r.get('diff_percent','?')}% "
              f"regions={len(r.get('regions',[]))} "
              f"model_review={r['model_review']}"
              + (f" packet={r['packet']}" if r.get("packet") else ""))
        return code
    if a.cmd == "compile":
        spec = compile_journey(load_journey(a.journey))
        if a.out: Path(a.out).write_text(spec); print(f"wrote {a.out}")
        else: print(spec, end="")
        return 0
    if a.cmd == "heal":
        r = heal(Path(a.html).read_text(), [s.strip() for s in a.selectors.split(",") if s.strip()],
                 Path(a.previous_html).read_text() if a.previous_html else None)
        print(json.dumps(r, indent=1))
        return 0 if all(x["status"] != "uncertain" for x in r) else 1
    if a.cmd == "proof":
        failures = proof(a.trace)
        diff = None
        if a.baseline and a.candidate:
            diff, _ = compare(a.baseline, a.candidate)
        Path(a.out).write_text(acceptance_md(diff, failures))
        print(f"wrote {a.out}: {len(failures)} trace failure(s)")
        return 1 if failures or (diff and diff["verdict"] == "FAIL") else 0
    p.print_help(); return 2

if __name__ == "__main__":
    sys.exit(main())
