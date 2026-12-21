#!/usr/bin/env python3
"""Browsable skill catalog generator (kit-original, stdlib only).

Source: skills/*/skill.yaml where present (title/category/kind/
artefact/conditional_on/neighbours), SKILL.md frontmatter otherwise
— thin routers without skill.yaml are listed, never silently
dropped, and their `source` field says so. Enriched with install
profiles (profiles.json), bundle membership (bundles.json), evals
presence (evals/<skill>/evals.json), body size estimate.

Outputs (default catalog/): catalog.html (self-contained, search +
kind/category/profile filters over embedded JSON, no external
assets), catalog.md (table), catalog.json (search/filter data).
Generated files: regenerate, never hand-edit.
Usage: catalog.py [--out DIR] [--check] [--summary]
  --check  regenerate in a temp dir and verify every canonical
           skill appears in html/md/json with a description, and
           the committed catalog/ descriptions match skill.yaml
           (SKILL.md frontmatter where no skill.yaml) — stale
           catalog floors; writes nothing. Exit 1 on any failure.
"""
import argparse, html, json, math, re, sys, tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def parse_yaml_subset(text):
    """Flat key: value + inline [a, b] lists (skill.yaml shape)."""
    out = {}
    for line in text.splitlines():
        m = re.match(r"^(\w+):\s*(.*)$", line)
        if not m:
            continue
        key, val = m.group(1), m.group(2).strip()
        if val.startswith("[") and val.endswith("]"):
            out[key] = [v.strip() for v in val[1:-1].split(",")
                        if v.strip()]
        elif val in ("true", "false"):
            out[key] = val == "true"
        else:
            out[key] = val.strip('"')
    return out


def frontmatter(text):
    if not text.startswith("---\n"):
        return {}
    end = text.find("\n---", 4)
    return parse_yaml_subset(text[4:end]) if end != -1 else {}


def collect(root):
    profiles = {}
    pf = root / "profiles.json"
    if pf.is_file():
        for pname, p in json.loads(pf.read_text())["profiles"].items():
            for s in p.get("ownSkills", []):
                profiles.setdefault(s, []).append(pname)
    bundles, conditional_in = {}, {}
    bf = root / "bundles.json"
    if bf.is_file():
        for b in json.loads(bf.read_text()).get("bundles", []):
            for s in b.get("skills", []):
                bundles.setdefault(s, []).append(b["id"])
            for c in b.get("conditional", []):
                conditional_in.setdefault(c["skill"], []).append(b["id"])
    entries = []
    sdir = root / "skills"
    for p in sorted(sdir.iterdir()) if sdir.is_dir() else []:
        md = p / "SKILL.md"
        if not md.is_file():
            continue
        text = md.read_text()
        fm = frontmatter(text)
        y = p / "skill.yaml"
        meta = parse_yaml_subset(y.read_text()) if y.is_file() else {}
        kind = meta.get("kind") or (
            "thin-router" if "(thin router)" in text else "core")
        artefact = meta.get("artefact")
        if not artefact:
            m = re.search(r"Artefact:\s*`([\w.-]+\.md)`", text)
            artefact = m.group(1) if m else None
        ev = root / "evals" / p.name / "evals.json"
        entries.append({
            "name": p.name,
            "title": meta.get("title") or p.name.replace("-", " ").title(),
            "description": meta.get("description") or fm.get("description", ""),
            "category": meta.get("category", "Work and knowledge"),
            "kind": kind,
            "artefact": artefact,
            "conditional_on": meta.get("conditional_on"),
            "neighbours": meta.get("neighbours", []),
            "profiles": sorted(profiles.get(p.name, [])),
            "bundles": sorted(bundles.get(p.name, [])),
            "conditional_in_bundles": sorted(conditional_in.get(p.name, [])),
            "has_evals": ev.is_file(),
            "body_tokens_est": math.ceil(len(text) / 4),
            "source": "skill.yaml" if y.is_file() else "SKILL.md frontmatter",
            "path": f"skills/{p.name}/SKILL.md",
        })
    return entries


def render_md(entries):
    lines = ["# Skill catalog (generated — `tools/catalog.py`, do not hand-edit)",
             "", f"{len(entries)} canonical skills. Search/filter UI: "
             "`catalog.html`; machine data: `catalog.json`.", "",
             "| Skill | Kind | Artefact | Profiles | Bundles | Description |",
             "|---|---|---|---|---|---|"]
    for e in entries:
        desc = e["description"].replace("|", "\\|")
        bundles = ", ".join(e["bundles"] +
                            [b + " (cond.)" for b in
                             e["conditional_in_bundles"]]) or "—"
        lines.append(f"| `{e['name']}` | {e['kind']} | "
                     f"{e['artefact'] or '—'} | "
                     f"{', '.join(e['profiles']) or '—'} | {bundles} | "
                     f"{desc} |")
    lines += ["", "Conditional routers load only when their intake "
              "trigger is yes (references/bundles.md); a no is recorded "
              "in ROUTING.md, never silently absent.", ""]
    return "\n".join(lines)


def render_html(entries):
    data = json.dumps(entries, ensure_ascii=False)
    kinds = sorted({e["kind"] for e in entries})
    cats = sorted({e["category"] for e in entries})
    profs = sorted({p for e in entries for p in e["profiles"]})
    def opts(vals):
        return "".join(f'<option value="{html.escape(v)}">'
                       f"{html.escape(v)}</option>" for v in vals)
    cards = []
    for e in entries:
        cond = (f'<p class="cond">Conditional: '
                f'{html.escape(e["conditional_on"])}</p>'
                if e["conditional_on"] else "")
        cards.append(
            f'<article class="card" data-name="{html.escape(e["name"])}">'
            f"<h2>{html.escape(e['title'])} "
            f"<code>{html.escape(e['name'])}</code></h2>"
            f"<p>{html.escape(e['description'])}</p>{cond}"
            f'<p class="meta">{html.escape(e["kind"])} · '
            f'{html.escape(e["category"])} · artefact '
            f'{html.escape(e["artefact"] or "—")} · ~'
            f'{e["body_tokens_est"]} tok · profiles '
            f'{html.escape(", ".join(e["profiles"]) or "—")} · bundles '
            f'{html.escape(", ".join(e["bundles"] + [b + " (cond.)" for b in e["conditional_in_bundles"]]) or "—")}'
            f"</p></article>")
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Skill catalog — E-Segments design kit</title>
<style>
body{{font-family:system-ui,sans-serif;margin:2rem auto;max-width:60rem;padding:0 1rem}}
.controls{{display:flex;flex-wrap:wrap;gap:.75rem;margin-bottom:1rem}}
label{{display:flex;flex-direction:column;gap:.25rem;font-size:.85rem}}
.card{{border:1px solid #8884;border-radius:.5rem;padding:1rem;margin-bottom:.75rem}}
.card h2{{margin:.1rem 0;font-size:1.05rem}} .meta,.cond{{font-size:.85rem;opacity:.8}}
[hidden]{{display:none}}
</style></head><body>
<h1>Skill catalog</h1>
<p>{len(entries)} canonical skills (generated by <code>tools/catalog.py</code> — do not hand-edit).</p>
<div class="controls">
<label>Search <input id="q" type="search" placeholder="name, trigger, artefact…"></label>
<label>Kind <select id="kind"><option value="">all</option>{opts(kinds)}</select></label>
<label>Category <select id="cat"><option value="">all</option>{opts(cats)}</select></label>
<label>Profile <select id="prof"><option value="">all</option>{opts(profs)}</select></label>
<label><input id="evals" type="checkbox"> has evals</label>
</div>
<p id="count" role="status"></p>
<main id="cards">{''.join(cards)}</main>
<script>
const DATA={data};
const byName=Object.fromEntries(DATA.map(e=>[e.name,e]));
function apply(){{
 const q=document.getElementById('q').value.toLowerCase();
 const kind=document.getElementById('kind').value;
 const cat=document.getElementById('cat').value;
 const prof=document.getElementById('prof').value;
 const ev=document.getElementById('evals').checked;
 let shown=0;
 document.querySelectorAll('.card').forEach(card=>{{
  const e=byName[card.dataset.name];
  const hay=(e.name+' '+e.title+' '+e.description+' '+(e.artefact||'')+' '+(e.conditional_on||'')).toLowerCase();
  const ok=(!q||hay.includes(q))&&(!kind||e.kind===kind)&&(!cat||e.category===cat)
    &&(!prof||e.profiles.includes(prof))&&(!ev||e.has_evals);
  card.hidden=!ok; if(ok)shown++;
 }});
 document.getElementById('count').textContent=shown+' of '+DATA.length+' skills';
}}
['q','kind','cat','prof','evals'].forEach(id=>
 document.getElementById(id).addEventListener('input',apply));
apply();
</script></body></html>
"""


def write_catalog(root, out):
    entries = collect(root)
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "catalog.json").write_text(
        json.dumps({"generated_by": "tools/catalog.py",
                    "count": len(entries), "skills": entries},
                   ensure_ascii=False, indent=2) + "\n")
    (out / "catalog.md").write_text(render_md(entries))
    (out / "catalog.html").write_text(render_html(entries))
    return entries


def check(root):
    errors = []
    with tempfile.TemporaryDirectory() as td:
        entries = write_catalog(root, td)
        names = [e["name"] for e in entries]
        canonical = sorted(p.name for p in (root / "skills").iterdir()
                           if (p / "SKILL.md").is_file())
        if sorted(names) != canonical:
            errors.append(f"catalog {sorted(names)} != canonical "
                          f"{canonical}")
        for e in entries:
            if not e["description"]:
                errors.append(f"{e['name']}: empty description in catalog")
        for fname in ("catalog.html", "catalog.md", "catalog.json"):
            text = (Path(td) / fname).read_text()
            for n in canonical:
                if n not in text:
                    errors.append(f"{fname}: skill {n} missing")
        data = json.loads((Path(td) / "catalog.json").read_text())
        if data["count"] != len(canonical):
            errors.append("catalog.json count != canonical skill count")
        html_text = (Path(td) / "catalog.html").read_text()
        for needle in ('id="q"', 'id="kind"', 'id="prof"', "const DATA="):
            if needle not in html_text:
                errors.append(f"catalog.html: search/filter hook "
                              f"{needle} missing")
    # committed catalog drift: description must match skill.yaml
    # (collect() source) — regenerate with tools/catalog.py
    committed = root / "catalog" / "catalog.json"
    if not committed.is_file():
        errors.append("catalog/catalog.json missing (run tools/catalog.py)")
    else:
        try:
            data = json.loads(committed.read_text())
            by_name = {e["name"]: e for e in data.get("skills", [])}
            if data.get("count") != len(entries):
                errors.append(f"catalog.json count {data.get('count')} != "
                              f"{len(entries)} canonical skills (regenerate)")
            for e in entries:
                got = by_name.get(e["name"], {}).get("description")
                if got != e["description"]:
                    errors.append(f"{e['name']}: catalog description drift "
                                  f"from {e['source']} (run tools/catalog.py)")
        except Exception as exc:
            errors.append(f"catalog/catalog.json unparseable: {exc}")
    return errors, entries


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", default=str(ROOT / "catalog"))
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--summary", action="store_true")
    args = ap.parse_args()
    if args.check:
        errors, entries = check(ROOT)
        for e in errors:
            print(f"FLOOR {e}", file=sys.stderr)
        if errors:
            return 1
        print(f"ok: catalog check ({len(entries)} skills in "
              "html/md/json, search/filter hooks present)")
        return 0
    entries = write_catalog(ROOT, args.out)
    kinds = {}
    for e in entries:
        kinds[e["kind"]] = kinds.get(e["kind"], 0) + 1
    print(f"catalog: {len(entries)} skills {kinds} -> {args.out}/"
          "catalog.html + catalog.md + catalog.json")
    return 0


if __name__ == "__main__":
    sys.exit(main())
