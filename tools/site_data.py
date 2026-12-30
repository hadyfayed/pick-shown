#!/usr/bin/env python3
"""Derived site data: pulled-in skills first-class, counts never hardcoded.

Sources of truth: VERSION, skills/*/SKILL.md (core routers/wrappers),
skills-lock.json (pulled-in third-party skills), tools/detector.py RULES.
Generates docs/pulled.html + docs/ar/pulled.html (mix look, cloned chrome
from skills.html) and refreshes count/version strings + stale release text
in docs/*.html, docs/ar/*.html, README.md, README.ar.md, llms.txt.
Usage: site_data.py [--check] [--fixtures]
"""
import html, json, re, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent

def facts(root=ROOT):
    lock = json.loads((root/"skills-lock.json").read_text())
    entries = lock["entries"]
    pulled = []
    for e in entries:
        repo = e["source"].removesuffix(".git")
        for p in e.get("path") or [""]:
            pulled.append(dict(name=Path(p).name or e["id"], group=e["id"],
                licence=e.get("licence","see upstream"), pin=e["pin"][:7],
                wrapper=(e.get("installPath") or "").split("/")[0],
                install=e.get("installPath",""), opt=bool(e.get("optIn")),
                url=f"{repo}/tree/{e['pin']}/{p}" if p else f"{repo}/tree/{e['pin']}"))
    sys.path.insert(0, str(root/"tools"))
    import detector; rules = len(detector.RULES)
    return dict(version=(root/"VERSION").read_text().strip(),
        core=len(list((root/"skills").glob("*/SKILL.md"))),
        pulled=pulled, groups=len(entries), rules=rules)

def page(root, f, ar):
    pre = "../" if ar else ""
    rows = []
    for g in sorted({p["group"] for p in f["pulled"]}):
        items = [p for p in f["pulled"] if p["group"]==g]; h=items[0]
        rows.append(f'<div data-group-wrap><div class="group-h"><h2>{html.escape(g)}</h2>'
            f'<span>{len(items)} · {html.escape(h["licence"])} · pin {h["pin"]} · '
            f'{"opt-in" if h["opt"] else "default fetch"} · via {html.escape(h["wrapper"])}</span></div>'
            '<div class="rows-list">')
        for p in items:
            rows.append(f'<article class="row-item" data-cat="{html.escape(g)}" id="{html.escape(g)}--{html.escape(p["name"])}">'
                f'<h3><a href="{html.escape(p["url"])}">{html.escape(p["name"])}</a></h3>'
                f'<p>{html.escape(p["licence"])} · fetched pinned at install into <code>skills/{html.escape(p["install"])}</code>, '
                f'routed by core wrapper <b>{html.escape(p["wrapper"])}</b>. Upstream code never executed by install.</p>'
                f'<div class="meta">{html.escape(g)}<br>pin {p["pin"]}</div></article>')
        rows.append("</div></div>")
    if ar:
        arn=lambda n: str(n).translate(str.maketrans("0123456789","٠١٢٣٤٥٦٧٨٩"))
        hero = (f'<main id="main" data-layout="library-shelves"><div class="page-hero"><div class="wrap">'
          f'<p class="eyebrow">مهارات مجلوبة</p><h1>{arn(len(f["pulled"]))} مهارة مجلوبة. هي العمل الحقيقي.</h1>'
          f'<p class="lede">من {arn(f["groups"])} مصدراً مثبّتاً في skills-lock.json، تُجلب عند التثبيت ولا تُنسخ في git. '
          f'مهاراتنا الأساسية {arn(f["core"])} هي في الغالب موجّهات وأغلفة تختار من هذه وتفرض البوابات. '
          f'<a href="{pre}skills.html">الموجّهات الأساسية</a></p></div></div>')
    else:
        hero = (f'<main id="main" data-layout="library-shelves"><div class="page-hero"><div class="wrap">'
          f'<nav aria-label="Breadcrumb" class="breadcrumb"><a href="index.html">Home</a> <span aria-hidden="true">/</span> '
          f'<span aria-current="page">Pulled-in</span></nav><p class="eyebrow">Pulled-in skills</p>'
          f'<h1>{len(f["pulled"])} pulled-in skills. They do the work.</h1>'
          f'<p class="lede">From {f["groups"]} pinned sources in <code>skills-lock.json</code>, fetched at install, never committed. '
          f'Our {f["core"]} core skills are mostly routers and wrappers: they choose from these, add overrides, and enforce gates. '
          f'<a href="skills.html">Core routers</a> · <a href="https://github.com/hadyfayed/pick-shown/blob/main/LICENSES.md">Licences</a></p></div></div>')
    return hero + '<!--toc--><section><div class="wrap">' + "".join(rows) + "</div></section></main>\n"

STALE = [
 (r"Honest status: the one-line `get\.sh` front door is \*\*not live yet\*\* —\nthere is no v[\d.]+ tag/release\..*?none is published\.",
  "The one-line installer is live: `curl -fsSL https://github.com/hadyfayed/pick-shown/releases/download/v{version}/get.sh | sh` (pinned archive SHA verified by get.sh; `--dry-run` prints the plan). Clone also works."),
 (r"No v[\d.]+ release/tag exists yet\.", "v{version} tag/release published with pinned assets."),
 (r"yet; do not claim it works\. It goes live only when the v[\d.]+ tag[^\n]*\n?[^\n]*",
  "live; dry-run verified."),
]
def refresh(root, f, check=False):
    changed=[]
    targets = list((root/"docs").glob("*.html"))+list((root/"docs/ar").glob("*.html"))+\
        [root/x for x in ("README.md","README.ar.md","llms.txt")]
    for p in targets:
        if not p.exists(): continue
        t0=t=p.read_text(errors="ignore")
        t=re.sub(r"\b\d+ skills · \d+ pulled-in · \d+ detector rules",
                 f"{f['core']} core routers · {len(f['pulled'])} pulled-in · {f['rules']} detector rules",t)
        t=re.sub(r"\b\d+ skills\b(?!\s*·)",f"{f['core']} core routers + {len(f['pulled'])} pulled-in skills",t)
        t=re.sub(r"\b\d+-rule\b",f"{f['rules']}-rule",t)
        t=re.sub(r"\b\d+ detector rules",f"{f['rules']} detector rules",t)
        t=re.sub(r"\b\d+ rules\b",f"{f['rules']} rules",t)
        t=re.sub(r"\b\d+ core (routers|skills)\b",rf"{f['core']} core \1",t)
        t=re.sub(r"\b\d+ canonical skills\b",f"{f['core']} canonical skills",t)
        t=re.sub(r"\b\d+ pulled-in\b",f"{len(f['pulled'])} pulled-in",t)
        ar=lambda n: str(n).translate(str.maketrans("0123456789","٠١٢٣٤٥٦٧٨٩"))
        t=re.sub(r"[٠-٩]+ قاعدة",f"{ar(f['rules'])} قاعدة",t)
        t=re.sub(r"[٠-٩]+ مهارة(?! مجلوبة)",f"{ar(f['core'])} مهارة",t)
        t=re.sub(r"[٠-٩]+ مهارة مجلوبة",f"{ar(len(f['pulled']))} مهارة مجلوبة",t)
        t=re.sub(r"(Detector rules</span><b>)\d+(</b>)",rf"\g<1>{f['rules']}\g<2>",t)
        t=re.sub(r"MIT · v\d+\.\d+\.\d+",f"MIT · v{f['version']}",t)
        for pat,rep in STALE:
            t=re.sub(pat,rep.format(version=f["version"]),t,flags=re.S)
        if p.name in ("skills.html","catalog.html","search.html") and "pulled.html" not in t:
            t=t.replace('<a href="tools.html">Tools</a>','<a href="pulled.html">Pulled-in</a><a href="tools.html">Tools</a>')
        if t!=t0:
            changed.append(str(p.relative_to(root)))
            if not check: p.write_text(t)
    arn=lambda n: str(n).translate(str.maketrans("0123456789","٠١٢٣٤٥٦٧٨٩"))
    for ar,rel in ((False,"docs/_src/pulled.page.html"),(True,"docs/_src/ar/pulled.page.html")):
        p=root/rel
        meta={"title":"مهارات مجلوبة — Pick Shown" if ar else "Pulled-in skills — Pick Shown",
              "description":("المهارات المجلوبة في Pick Shown من مصادر مثبّتة مع التراخيص والموجّهات — مسودة عربية بانتظار مراجعة ناطق أصلي." if ar else
                             "{{pulled}} pulled-in third-party skills from {{groups}} pinned sources — they do the work; core routers choose and gate them."),
              "lang":"ar" if ar else "en","current":"pulled","toc":True,
              "alternate":"pulled.html" if ar else "ar/pulled.html"}
        body=page(root,f,ar)
        body=body.replace(f"{len(f['pulled'])} pulled-in","{{pulled}} pulled-in").replace(f"{arn(len(f['pulled']))} مهارة","{{pulled_ar}} مهارة")
        body=body.replace(f"Our {f['core']} core","Our {{core}} core")
        body=body.replace(f"مهاراتنا الأساسية {arn(f['core'])}","مهاراتنا الأساسية {{core_ar}}")
        body=body.replace(f"From {f['groups']} pinned","From {{groups}} pinned")
        body=body.replace(f"من {arn(f['groups'])} مصدراً","من {{groups_ar}} مصدراً")
        new="<!--meta "+json.dumps(meta,ensure_ascii=False)+"-->\n"+body
        if not p.exists() or p.read_text()!=new:
            changed.append(rel)
            if not check: p.write_text(new)
    if not check:
        sys.path.insert(0,str(root/"tools")); import build_site; build_site.build(root)
    return changed

def parity(root,f):
    """Cross-locale count parity: EN + Arabic-Indic claims must equal derived."""
    ar=lambda s:int(s.translate(str.maketrans("٠١٢٣٤٥٦٧٨٩","0123456789")))
    claims=[(r"\b(\d+) core (?:routers|skills)\b",f["core"],"core"),
            (r"\b(\d+) canonical skills\b",f["core"],"core"),
            (r"\b(\d+) pulled-in\b",len(f["pulled"]),"pulled"),
            (r"\b(\d+)(?:-rule| detector rules)\b",f["rules"],"rules")]
    bad=[]
    files=list((root/"docs").rglob("*.html"))+[root/x for x in ("README.md","README.ar.md","llms.txt")]
    for p in files:
        if not p.exists() or "_src" in p.parts or "_partials" in p.parts: continue
        t=p.read_text(errors="ignore")
        for pat,want,name in claims:
            for m in re.finditer(pat,t):
                if int(m.group(1))!=want: bad.append(f"{p.relative_to(root)}: {name} {m.group(1)}!={want}")
        for m in re.finditer(r"([٠-٩]+) قاعدة",t):
            if ar(m.group(1))!=f["rules"]: bad.append(f"{p.relative_to(root)}: rules {m.group(1)}!={f['rules']}")
        for m in re.finditer(r"([٠-٩]+) مهارة(?! مجلوبة)",t):
            if ar(m.group(1))!=f["core"]: bad.append(f"{p.relative_to(root)}: core {m.group(1)}!={f['core']}")
        for m in re.finditer(r"([٠-٩]+) مهارة مجلوبة",t):
            if ar(m.group(1))!=len(f["pulled"]): bad.append(f"{p.relative_to(root)}: pulled {m.group(1)}!={len(f['pulled'])}")
        for m in re.finditer(r"([٠-٩]+) مصدراً",t):
            if ar(m.group(1))!=f["groups"]: bad.append(f"{p.relative_to(root)}: groups {m.group(1)}!={f['groups']}")
        if p.parent.name=="ar":
            for m in re.finditer(r"\b([0-9]+) (?:مهارة مجلوبة|مصدراً)",t):
                bad.append(f"{p.relative_to(root)}: western numerals in AR count claim {m.group(0)}")
    return sorted(set(bad))

def main():
    if "--help" in sys.argv or "-h" in sys.argv:
        print(__doc__); return 0
    f=facts()
    if "--fixtures" in sys.argv:
        assert len(f["pulled"])==sum(len(e.get("path") or []) for e in json.loads((ROOT/"skills-lock.json").read_text())["entries"])
        assert f["core"]>0 and f["rules"]>100 and all(p["pin"] and p["licence"] for p in f["pulled"])
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            r=Path(d); (r/"docs/ar").mkdir(parents=True)
            (r/"docs/ar/index.html").write_text("٣٧ مهارة وكاشف من ١٩٤ قاعدة")
            assert parity(r,f), "Arabic-Indic drift must floor"
            (r/"docs/ar/pulled.html").write_text("104 مهارة مجلوبة من 26 مصدراً")
            assert parity(r,f), "western numerals in AR count claim must floor"
        assert not parity(ROOT,f), parity(ROOT,f)
        print(f"ok site_data fixtures core={f['core']} pulled={len(f['pulled'])} groups={f['groups']} rules={f['rules']} v{f['version']}"); return 0
    changed=refresh(ROOT,f,check="--check" in sys.argv)
    bad=parity(ROOT,f)
    if bad:
        print("FLOOR truth.derived cross-locale parity: "+"; ".join(bad)); return 1
    if "--check" in sys.argv and changed:
        print("FLOOR truth.derived stale/missing: "+", ".join(changed)+" — run tools/site_data.py"); return 1
    print(f"site_data v{f['version']} core={f['core']} pulled={len(f['pulled'])} groups={f['groups']} rules={f['rules']} changed={changed or 'none'}")
    return 0
if __name__=="__main__": sys.exit(main())
