#!/usr/bin/env python3
"""Component/partial registry: design-system -> FigCraft -> code, one source.

components/registry.json is the single source. Each entry maps a
design-system component to its FigCraft component (name/variants/states)
and its code partial (path/selector/CSS). Commands:
  components.py check       registry valid; site partials exist; every
                            layout component in references/layout-components.md
                            registered (and vice versa)
  components.py figcraft    emit FigCraft build script JSON (component
                            frames to create in canvas, one per entry)
  components.py --fixtures
"""
import hashlib, json, re, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent

def load(root=ROOT): return json.loads((root / "components/registry.json").read_text())["components"]

def check(root=ROOT):
    errs = []; comps = load(root); ids = [c["id"] for c in comps]
    if len(ids) != len(set(ids)): errs.append("duplicate component id")
    for c in comps:
        for k in ("id", "kind", "when", "content", "figcraft", "code", "tokens", "a11y", "rtl", "status", "provenance", "motion", "seo"):
            if not c.get(k): errs.append(f"{c.get('id')}: missing {k}")
        # Truth gate (2026-12-24 audit): registry claimed 34 partials,
        # 26 did not exist and check passed. Shipped = file exists +
        # provenance (canvas+design2code+output hash) or explicit waiver.
        # Planned = spec only, must say so via waiver, never counted shipped.
        prov = c.get("provenance") or {}
        if c.get("status") == "shipped":
            part = root / c["code"]["partial"]
            if not part.exists(): errs.append(f"{c['id']}: shipped partial missing {c['code']['partial']}")
            elif prov.get("output_sha256"):
                if hashlib.sha256(part.read_bytes()).hexdigest() != prov["output_sha256"]:
                    errs.append(f"{c['id']}: partial drifted from design2code output hash — regenerate or re-record provenance")
                if not (root / prov.get("canvas", "")).exists(): errs.append(f"{c['id']}: provenance canvas missing")
            elif not prov.get("waiver"): errs.append(f"{c['id']}: shipped without canvas/design2code provenance or waiver (hand-HTML bypass)")
        elif c.get("status") == "planned":
            if not prov.get("waiver"): errs.append(f"{c['id']}: planned without waiver stating it is not shipped")
        else: errs.append(f"{c.get('id')}: status must be shipped|planned")
        if not c["figcraft"].get("component") or not c["figcraft"].get("variants"):
            errs.append(f"{c['id']}: figcraft component/variants missing")
    table = set(re.findall(r"^\| `([\w-]+)` \|", (root / "references/layout-components.md").read_text(), re.M))
    reg = {c["id"] for c in comps if c["kind"] == "layout"}
    if table != reg: errs.append(f"layout registry drift table-only={sorted(table-reg)} registry-only={sorted(reg-table)}")
    return errs

def figcraft_script(root=ROOT):
    return {"comment": "Create these FigCraft components from components/registry.json; code partials mirror them 1:1.",
            "components": [{"name": c["figcraft"]["component"], "variants": c["figcraft"]["variants"],
                            "states": c["figcraft"]["states"], "code_partial": c["code"]["partial"]}
                           for c in load(root)]}

def main():
    if "--help" in sys.argv or "-h" in sys.argv: print(__doc__); return 0
    if "--fixtures" in sys.argv:
        assert not check(), check()
        s = figcraft_script(); assert len(s["components"]) >= 30
        assert all(c["name"].startswith("PS/") for c in s["components"])
        print(f"ok components fixtures: {len(s['components'])} registered, figcraft script emitted")
        return 0
    if "figcraft" in sys.argv: print(json.dumps(figcraft_script(), indent=1)); return 0
    errs = check()
    for e in errs: print("FLOOR components.registry:", e)
    cs=load(); sh=sum(1 for c in cs if c.get("status")=="shipped"); pl=len(cs)-sh; print(f"components {len(cs)} registered ({sh} shipped, {pl} planned), {len(errs)} floor(s)")
    return 1 if errs else 0
if __name__ == "__main__": sys.exit(main())
