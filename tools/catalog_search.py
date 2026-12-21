#!/usr/bin/env python3
"""Catalog search by need (kit-original, stdlib only).

"I need a logo / checkout / Arabic QA" -> ranked skills, tools and
references with the exact next step, instead of reading the whole
catalog. Complements tools/search.py (ranked full-text "where is X
decided"); this searches the *catalog surface* only: skill name/
description/artefact/profiles (catalog/catalog.json when present,
SKILL.md frontmatter otherwise), tool docstring first lines, and
reference titles. Lite by default: top 5, one line each.

Usage:
  catalog_search.py "logo for my app" [--top N|--all] [--kind skill|tool|reference]
                    [--json] [--root DIR]
  catalog_search.py --fixtures
Exit 0 with hits, 1 with none (try tools/search.py for full text).
"""
import argparse, json, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# Need-words -> catalog vocabulary. Curated, small on purpose: a
# synonym earns its place only if the literal word misses the owner.
SYNONYMS = {
    "logo": ["svg", "icon", "mark", "brand", "identity"],
    "icon": ["svg", "logo"], "favicon": ["svg", "icon", "logo", "brand-assets"],
    "checkout": ["payments", "commerce", "pricing"],
    "payment": ["commerce", "pricing"], "payments": ["commerce"],
    "arabic": ["rtl", "i18n", "gulf"], "rtl": ["arabic", "i18n"],
    "website": ["marketing-site", "figcraft", "copy"],
    "site": ["marketing", "copy"], "landing": ["marketing", "copy"],
    "app": ["mobile", "aso", "onboarding"],
    "mobile": ["aso", "onboarding", "motion"],
    "signup": ["onboarding", "activation"],
    "email": ["lifecycle"], "newsletter": ["lifecycle", "email"],
    "price": ["pricing", "packaging"], "pricing": ["packaging"],
    "seo": ["content", "launch"], "deploy": ["launch", "hosting"],
    "hosting": ["deploy"], "analytics": ["events", "consent"],
    "privacy": ["legal"], "legal": ["privacy"],
    "name": ["naming", "clearance"], "naming": ["clearance"],
    "deck": ["slides", "presentation"], "slides": ["deck"],
    "banner": ["brand-assets", "og"], "social": ["brand-assets"],
    "animation": ["motion"], "animate": ["motion"],
    "test": ["quality", "evals", "gates"], "qa": ["quality", "gates"],
    "accessibility": ["quality", "a11y"], "a11y": ["quality"],
    "security": ["threat", "model"], "database": ["api", "data"],
    "backend": ["api", "stack"], "stack": ["router"],
    "copy": ["copywriting", "voice"], "writing": ["copywriting"],
    "brand": ["identity"], "colours": ["identity", "tokens"],
    "colors": ["identity", "tokens"], "fonts": ["identity", "typography"],
    "typography": ["identity"], "invoice": ["gulf", "zatca", "vat"],
    "vat": ["gulf", "zatca"], "saudi": ["gulf"], "gulf": ["zatca"],
    "docs": ["docs-help", "help"], "support": ["iteration"],
    "experiment": ["experimentation", "ab"], "ab": ["experimentation"],
    "admin": ["backoffice"], "dashboard": ["admin", "backoffice"],
    "research": ["exa", "discovery"], "idea": ["discovery", "product"],
    "launch": ["deploy", "analytics"], "store": ["aso", "launch"],
    "vector": ["svg", "artcraft"], "photo": ["artcraft", "raster"],
    "image": ["artcraft", "brand-assets"],
}
STOP = {"i", "need", "want", "a", "an", "the", "for", "my", "to",
        "how", "do", "make", "build", "create", "with", "and", "of",
        "please", "help", "me", "is", "in", "on"}


def tokens(text):
    return [t for t in re.findall(r"[a-z0-9]+", text.lower())
            if t not in STOP and len(t) > 1]


def expand(query):
    """(literal tokens, expanded token -> weight). Literal = 1.0,
    synonym = 0.5 so a literal owner always outranks a cousin."""
    lit = tokens(query)
    weights = {t: 1.0 for t in lit}
    for t in lit:
        for s in SYNONYMS.get(t, []):
            for st in tokens(s):
                weights[st] = max(weights.get(st, 0), 0.5)
    return lit, weights


def frontmatter_desc(text):
    m = re.search(r"(?m)^description:\s*(.+)$", text[:2000])
    return m.group(1).strip().strip('"') if m else ""


def collect(root):
    entries = []
    cat = root / "catalog" / "catalog.json"
    skills = []
    if cat.is_file():
        try:
            skills = json.loads(cat.read_text()).get("skills", [])
        except ValueError:
            skills = []
    if skills:
        for e in skills:
            entries.append({
                "kind": "skill", "name": e["name"],
                "title": e.get("title", e["name"]),
                "desc": e.get("description", ""),
                "extra": " ".join(filter(None, [
                    e.get("artefact") or "", e.get("category", ""),
                    " ".join(e.get("profiles", [])),
                    " ".join(e.get("bundles", []))])),
                "path": e.get("path", f"skills/{e['name']}/SKILL.md"),
                "next": f"load skills/{e['name']}/SKILL.md"})
    else:
        sdir = root / "skills"
        for p in sorted(sdir.iterdir()) if sdir.is_dir() else []:
            md = p / "SKILL.md"
            if md.is_file():
                entries.append({
                    "kind": "skill", "name": p.name, "title": p.name,
                    "desc": frontmatter_desc(md.read_text(errors="ignore")),
                    "extra": "", "path": f"skills/{p.name}/SKILL.md",
                    "next": f"load skills/{p.name}/SKILL.md"})
    tdir = root / "tools"
    for p in sorted(tdir.glob("*.py")) if tdir.is_dir() else []:
        head = p.read_text(errors="ignore")[:3000]
        m = re.search(r'"""(.+?)(?:\n|\. )', head, re.S)
        desc = re.sub(r"\s+", " ", m.group(1)).strip() if m else ""
        entries.append({
            "kind": "tool", "name": p.stem, "title": p.name,
            "desc": desc, "extra": "", "path": f"tools/{p.name}",
            "next": f"python3 tools/{p.name} --help"})
    rdir = root / "references"
    for p in sorted(rdir.glob("*.md")) if rdir.is_dir() else []:
        first = next((ln.lstrip("# ").strip() for ln in
                      p.read_text(errors="ignore").splitlines()
                      if ln.startswith("#")), p.stem)
        entries.append({
            "kind": "reference", "name": p.stem, "title": first,
            "desc": "", "extra": "", "path": f"references/{p.name}",
            "next": f"read references/{p.name}"})
    return entries


def score(entry, weights):
    name_t = set(tokens(entry["name"].replace("-", " ")))
    title_t = set(tokens(entry["title"]))
    desc_t = set(tokens(entry["desc"]))
    extra_t = set(tokens(entry["extra"]))
    # Kind bonus: the skill owns the process; a tool whose *name*
    # matches must not bury the owning skill (arabic_qa vs i18n-qa).
    total, why = {"skill": 3.0, "reference": 1.0}.get(entry["kind"], 0.0), []
    for t, w in weights.items():
        if t in name_t:
            total += 6 * w; why.append(t)
        elif t in title_t:
            total += 3 * w; why.append(t)
        elif t in desc_t:
            total += 2 * w; why.append(t)
        elif t in extra_t:
            total += 1 * w; why.append(t)
    return (total if why else 0.0), sorted(set(why))


def search(root, query, top=5, kind=None):
    _, weights = expand(query)
    hits = []
    for e in collect(root):
        if kind and e["kind"] != kind:
            continue
        s, why = score(e, weights)
        if s > 0:
            hits.append({**e, "score": round(s, 2), "matched": why})
    # Skills before tools before references on ties: the skill owns
    # the process, the tool is its instrument, the reference explains.
    rank = {"skill": 0, "tool": 1, "reference": 2}
    hits.sort(key=lambda h: (-h["score"], rank[h["kind"]], h["name"]))
    return hits if top is None else hits[:top]


def fixtures():
    import tempfile
    cases = []
    def check(label, cond):
        cases.append((label, bool(cond)))
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        (root / "skills/logo-design").mkdir(parents=True)
        (root / "skills/logo-design/SKILL.md").write_text(
            "---\nname: logo-design\ndescription: Design a logo mark\n---\n")
        (root / "skills/deploy").mkdir(parents=True)
        (root / "skills/deploy/SKILL.md").write_text(
            "---\nname: deploy\ndescription: Ship to hosting\n---\n")
        (root / "tools").mkdir()
        (root / "tools/mark_sheet.py").write_text(
            '"""Render a mark ladder."""\n')
        (root / "references").mkdir()
        (root / "references/arabic.md").write_text("# Arabic RTL rules\n")
        hits = search(root, "I need a logo")
        check("need 'logo' -> logo-design first",
              hits and hits[0]["name"] == "logo-design")
        check("synonym: 'favicon' finds logo skill",
              any(h["name"] == "logo-design"
                  for h in search(root, "favicon")))
        check("kind filter", all(h["kind"] == "tool" for h in
              search(root, "mark", kind="tool")))
        check("lite default caps at top", len(search(root, "logo mark",
              top=1)) == 1)
        check("no-hit query returns empty",
              search(root, "quantum blockchain") == [])
        check("next step present", all(h["next"] for h in hits))
        # Real kit: known owners must win their need.
        for query, owner in [("logo", "logo-design"),
                             ("arabic rtl", "i18n-qa"),
                             ("deploy hosting", "deploy"),
                             ("pricing", "pricing-packaging")]:
            real = search(ROOT, query)
            check(f"kit: '{query}' -> {owner} in top3",
                  owner in [h["name"] for h in real[:3]])
    for label, passed in cases:
        print(f"{'ok  ' if passed else 'FAIL'} {label}")
    print(f"catalog_search fixtures: "
          f"{sum(p for _, p in cases)}/{len(cases)} passed")
    return 0 if all(p for _, p in cases) else 1


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("query", nargs="*", help="the need, in your words")
    ap.add_argument("--top", type=int, default=5,
                    help="lite default 5; --all for everything")
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--kind", choices=["skill", "tool", "reference"])
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--root", default=str(ROOT))
    ap.add_argument("--fixtures", action="store_true")
    a = ap.parse_args()
    if a.fixtures:
        return fixtures()
    if not a.query:
        ap.error("give a need, e.g. catalog_search.py \"logo for my app\"")
    query = " ".join(a.query)
    hits = search(Path(a.root), query,
                  top=None if a.all else a.top, kind=a.kind)
    if a.json:
        print(json.dumps({"query": query, "hits": hits}, indent=2))
    elif not hits:
        print(f"no catalog hit for {query!r} — full text: "
              f'python3 tools/search.py "{query}"')
    else:
        for h in hits:
            desc = (h["desc"][:110] + "…") if len(h["desc"]) > 110 \
                else h["desc"]
            print(f"{h['kind']:9} {h['name']:28} {desc}")
            print(f"{'':9} -> {h['next']}  (matched: "
                  f"{', '.join(h['matched'])})")
        if not a.all:
            print("lite: top hits only — --all expands, "
                  "tools/search.py searches full text")
    return 0 if hits else 1


if __name__ == "__main__":
    sys.exit(main())
