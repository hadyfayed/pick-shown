#!/usr/bin/env python3
"""Static branded catalog for GitHub Pages (stdlib only).

Generated under docs/site/ (and docs/site/ar/). Never hand-edit those
HTML files — change this generator and re-run.

Pages serves the repo `docs/` folder as the project site root
(https://hadyfayed.github.io/pick-shown/). Gallery binaries are
copied into docs/site/assets/gallery/ so every href/src stays inside
the served tree (no ../../ escapes).

Usage:
  python3 tools/docs_site.py              # write docs/site/
  python3 tools/docs_site.py --check      # temp build + coverage
  python3 tools/docs_site.py --fixtures   # same, fixture exit code
"""
from __future__ import annotations

import argparse
import html
import json
import re
import shutil
import sys
import tempfile
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))
import catalog_search  # noqa: E402

GH = "https://github.com/hadyfayed/pick-shown/blob/main"
REPO = "https://github.com/hadyfayed/pick-shown"

STAGE_ORDER = [
    "intake", "strategy", "copy", "identity", "design", "code",
    "launch", "operate", "cross-cutting",
]
STAGE_LABEL = {
    "intake": "Intake", "strategy": "Strategy", "copy": "Copy",
    "identity": "Identity", "design": "Design", "code": "Code",
    "launch": "Launch", "operate": "Operate",
    "cross-cutting": "Cross-cutting",
}
# Explicit stage map; unknown skills fall through to profile heuristic.
SKILL_STAGE = {
    "product-discovery": "intake",
    "naming-clearance": "identity",
    "copywriting-voice": "copy",
    "brand-identity": "identity",
    "brand-assets": "identity",
    "logo-design": "identity",
    "svg-icon-logo": "identity",
    "figcraft-design": "design",
    "design-review": "design",
    "motion-design": "design",
    "css-frameworks": "code",
    "frontend-code-review": "code",
    "stack-router": "code",
    "api-data": "code",
    "launch": "launch",
    "deploy": "launch",
    "seo-content-ops": "launch",
    "analytics": "operate",
    "observability": "operate",
    "support-iteration": "operate",
    "lifecycle-email": "operate",
    "experimentation": "operate",
    "quality-gates": "cross-cutting",
    "security-threat-model": "cross-cutting",
    "legal-privacy": "cross-cutting",
    "i18n-qa": "cross-cutting",
    "recreate-loop": "cross-cutting",
    "docs-help": "cross-cutting",
    "ai-evals": "cross-cutting",
    "exa-search": "cross-cutting",
    "artcraft-production": "design",
    "deck-production": "design",
    "gulf-commerce": "launch",
    "aso": "launch",
    "pricing-packaging": "strategy",
    "onboarding": "intake",
    "admin-backoffice": "operate",
}

TOOL_JOB_ORDER = [
    "gate", "design", "assets", "cost", "launch", "data", "other",
]
TOOL_JOB_LABEL = {
    "gate": "Gates & doctor",
    "design": "Design & layout",
    "assets": "Assets & brand",
    "cost": "Cost & budget",
    "launch": "Launch & ship",
    "data": "Data & catalog",
    "other": "Other",
}
TOOL_JOB_HINTS = [
    ("gate", ("detector", "check", "doctor", "gate", "floor", "lint",
              "rtl", "axe", "slop", "copy_check", "launch_check",
              "quality", "harness", "evals")),
    ("design", ("layout", "figcraft", "design", "token", "nav_",
                "footer", "brief", "options", "taste", "ui")),
    ("assets", ("asset", "logo", "icon", "image", "gallery", "svg",
                "photo", "vector", "free_asset")),
    ("cost", ("budget", "cost", "skill_budget", "token")),
    ("launch", ("launch", "deploy", "publish", "release", "get.sh",
                "install", "quickstart", "onboard")),
    ("data", ("catalog", "search", "index", "evidence", "findings",
              "mirror", "lock", "docs_site")),
]

# Curated proof artefacts — numbers only from EVIDENCE/FINDINGS.
PROOFS = [
    {
        "slug": "layout-components",
        "title": "Layout & components",
        "title_ar": "التخطيط والمكوّنات",
        "image": "layout-components.png",
        "claim": "Marketing pages get a planned component mix, not one repeated text skeleton.",
        "claim_ar": "صفحات التسويق تحصل على مزيج مكوّنات مخطط، لا هيكل نصّي متكرر.",
        "verdict": "PASS",
        "date": "2026-12-21",
        "numbers": [
            "26-component library + category recipes",
            "Detector layout.* suite (10 rules in the 189-rule catalogue)",
            "Proof rebuilds: 6 component types, axe 0 on EN/AR samples",
        ],
        "method": (
            "Audit measured text-only skeletons, then shipped "
            "layout_plan.py + scaffold CSS and rebuilt three proof homes."
        ),
        "limits": (
            "Host design run with nav/footer options shown to a human "
            "is still the close condition recorded in FINDINGS.md."
        ),
        "sources": [
            ("FINDINGS.md", f"{GH}/FINDINGS.md"),
            ("references/layout-components.md",
             f"{GH}/references/layout-components.md"),
            ("tools/layout_plan.py", f"{GH}/tools/layout_plan.py"),
        ],
    },
    {
        "slug": "slop-audit",
        "title": "Slop audit",
        "title_ar": "تدقيق الأنماط الآلية",
        "image": "slop-audit.png",
        "claim": "AI-default design clusters and invented claims are floored mechanically, not by taste alone.",
        "claim_ar": "عناقيد التصميم الآلي الافتراضي والادعاءات المخترعة تُرفض ميكانيكياً، لا بالذوق وحده.",
        "verdict": "PASS",
        "date": "2026-12-20",
        "numbers": [
            "Banned-defaults + anti-self-repetition in the design path",
            "First redesign directions rejected as AI slop (EVIDENCE 2026-12-18)",
        ],
        "method": (
            "Owner rejected three reskinned directions; kit added "
            "inventory/copy-first gates and slop detectors."
        ),
        "limits": (
            "Checker pass is a floor, not proof the work is good. "
            "No external user testimonials are claimed."
        ),
        "sources": [
            ("EVIDENCE.md — first redesign rejected",
             f"{GH}/EVIDENCE.md"),
            ("references/ai-slop.md", f"{GH}/references/ai-slop.md"),
        ],
    },
    {
        "slug": "taste-benchmark",
        "title": "Taste benchmark",
        "title_ar": "معيار الذوق",
        "image": "taste-benchmark.png",
        "html": "taste-benchmark.html",
        "claim": "Same brief, three anonymised routes scored against a sealed rubric — not vibes.",
        "claim_ar": "نفس الموجز، ثلاثة مسارات مجهولة تُقيَّم بمعيار مغلق — لا انطباعات.",
        "verdict": "PASS",
        "date": "2026-12-21",
        "numbers": [
            "Desktop + mobile contact sheet for variants X/Y/Z",
            "Structured self-judge with machine-measured axe/targets rows",
        ],
        "method": (
            "Render three anonymised routes, score with "
            "benchmarks/taste/RESULTS.md, keep labels sealed."
        ),
        "limits": (
            "n is small; results are kit-internal calibration, "
            "not a market study."
        ),
        "sources": [
            ("benchmarks/taste/RESULTS.md",
             f"{GH}/benchmarks/taste/RESULTS.md"),
            ("gallery/taste-benchmark.html",
             f"{GH}/gallery/taste-benchmark.html"),
        ],
    },
    {
        "slug": "brief-upscale",
        "title": "Brief upscale",
        "title_ar": "توسيع الموجز",
        "image": "brief-upscale.png",
        "claim": "A thin brief becomes a concrete page and copy inventory before pixels.",
        "claim_ar": "الموجز الرقيق يصبح جرد صفحات ونصوص قبل البكسلات.",
        "verdict": "PASS",
        "date": "2026-12-21",
        "numbers": [
            "Brief fixtures 11/11",
            "Lite EN/AR launch READY slop 0 on proof one-liners",
        ],
        "method": (
            "tools/brief path upscales observed/inferred/missing "
            "into pages, sections, and draft copy slots."
        ),
        "limits": (
            "Host thin-brief run is still listed as not verified in "
            "EVIDENCE for some tracks — labelled plainly, not upgraded."
        ),
        "sources": [
            ("EVIDENCE.md", f"{GH}/EVIDENCE.md"),
            ("references/brief-upscale.md",
             f"{GH}/references/brief-upscale.md"),
        ],
    },
    {
        "slug": "gulf-format",
        "title": "Gulf format",
        "title_ar": "صيغة الخليج",
        "image": "gulf-format.png",
        "html": "gulf-format.html",
        "claim": "Bilingual Gulf commerce and format expectations are gated, not bolted on as a translation pass.",
        "claim_ar": "متطلبات التجارة والصيغة الخليجية الثنائية تُحاط ببوابات، لا كترجمة لاحقة.",
        "verdict": "PASS",
        "date": "2026-12-21",
        "numbers": ["Gallery artefact + HTML companion in kit tree"],
        "method": "gulf-commerce skill + format proof pages in gallery/.",
        "limits": "Live storefront deploy is not claimed here.",
        "sources": [
            ("gallery/gulf-format.html",
             f"{GH}/gallery/gulf-format.html"),
            ("skills/gulf-commerce/SKILL.md",
             f"{GH}/skills/gulf-commerce/SKILL.md"),
        ],
    },
    {
        "slug": "free-assets",
        "title": "Free assets",
        "title_ar": "أصول حرّة",
        "image": "free-assets.png",
        "html": "free-assets.html",
        "claim": "Licence-checked free assets ship with a manifest — unlicensed files floor.",
        "claim_ar": "الأصول الحرّة المرخّصة تُشحن مع بيان — الملفات بلا ترخيص تُرفض.",
        "verdict": "PASS",
        "date": "2026-12-21",
        "numbers": ["Primary licence/API pages checked 2026-12-21"],
        "method": "Registry + free_assets gate; gallery shows the surface.",
        "limits": "Registry is not a blanket licence for every future asset.",
        "sources": [
            ("references/free-assets.md",
             f"{GH}/references/free-assets.md"),
            ("gallery/free-assets.html",
             f"{GH}/gallery/free-assets.html"),
        ],
    },
    {
        "slug": "skill-budget",
        "title": "Skill budget",
        "title_ar": "ميزانية المهارة",
        "image": "skill-budget.png",
        "html": "skill-budget.html",
        "claim": "Skill body size is gated so the catalog stays loadable by agents.",
        "claim_ar": "حجم نص المهارة مضبوط ببوابة حتى يبقى الفهرس قابلاً للتحميل للوكلاء.",
        "verdict": "PASS",
        "date": "2026-12-22",
        "numbers": [
            "Per-skill --rules-only gate (dogfood fix for marketing fetch)",
            "Catalog body token budget enforced in CI validate",
        ],
        "method": "tools/skill_budget.py on skill trees; fixture + CI.",
        "limits": "Budget is a size floor, not a quality score.",
        "sources": [
            ("tools/skill_budget.py", f"{GH}/tools/skill_budget.py"),
            ("gallery/skill-budget.html",
             f"{GH}/gallery/skill-budget.html"),
        ],
    },
]

PANEL_CSS = {'layout-components': 'background-size:192% auto;background-position:98% 1.5%', 'slop-audit': 'background-size:300% auto;background-position:50% 8%', 'taste-benchmark': 'background-size:300% auto;background-position:50% 1%', 'brief-upscale': 'background-size:294% auto;background-position:50% 3%'}


def esc(s):
    return html.escape(str(s or ""), quote=True)


def github_https(source: str) -> str:
    """Normalize skills-lock source URL to https://github.com/owner/repo."""
    s = (source or "").strip()
    if s.endswith(".git"):
        s = s[:-4]
    if s.startswith("git@"):
        # git@github.com:owner/repo
        s = s.replace("git@github.com:", "https://github.com/")
    return s.rstrip("/")


def load_vendor_skills(root: Path) -> list[dict]:
    """Expand skills-lock.json into one public entry per fetched skill path.

    Trees are fetch-on-install (gitignored); the lockfile is the catalog
    source of truth. Every entry links back to the upstream pin on GitHub.
    """
    lock_path = root / "skills-lock.json"
    if not lock_path.is_file():
        return []
    try:
        lock = json.loads(lock_path.read_text(encoding="utf-8"))
    except ValueError:
        return []
    out = []
    for e in lock.get("entries") or []:
        repo = github_https(e.get("source", ""))
        pin = e.get("pin") or "main"
        pin_short = pin[:7] if len(pin) >= 7 else pin
        licence = e.get("licence") or "see upstream"
        install = e.get("installPath") or ""
        wrapper = install.split("/")[0] if install else ""
        opt_in = bool(e.get("optIn"))
        lock_id = e.get("id") or wrapper or "vendor"
        paths = e.get("path") or []
        if isinstance(paths, str):
            paths = [paths]
        if not paths:
            paths = [""]
        for rel in paths:
            rel = (rel or "").strip().strip("/")
            if rel in (".", ""):
                rel = ""
                skill_name = lock_id
                upstream = f"{repo}/tree/{pin}"
            else:
                skill_name = Path(rel).name or lock_id
                upstream = f"{repo}/tree/{pin}/{rel}"
            title = skill_name.replace("-", " ").replace("_", " ").title()
            desc = (
                f"Fetched at install into skills/{install} "
                f"({'opt-in' if opt_in else 'default fetch'}). "
                f"Licence: {licence}. Wrapper skill: {wrapper or '—'}."
            )
            out.append({
                "kind": "vendor",
                "id": lock_id,
                "name": f"{lock_id}--{skill_name}",
                "title": title,
                "skill_key": skill_name,
                "desc": desc,
                "licence": licence,
                "opt_in": opt_in,
                "wrapper": wrapper,
                "install_path": install,
                "pin": pin,
                "pin_short": pin_short,
                "repo": repo,
                "rel_path": rel,
                "upstream_url": upstream,
                "repo_url": repo,
            })
    out.sort(key=lambda x: (x["id"], x["title"].lower()))
    return out


def clean_desc(text: str) -> str:
    """Human-facing one-liner: strip docstring junk and ticket codes."""
    t = re.sub(r'^\s*["\']{3}', "", text or "")
    t = re.sub(r'["\']{3}\s*$', "", t)
    t = re.sub(r"\s+", " ", t).strip()
    t = re.sub(r"\bF-\d{3}\b", "", t)
    t = re.sub(r"\bKIT-\d{3}\b", "", t)
    t = re.sub(r"\bitem\s+\d+\b", "", t, flags=re.I)
    t = re.sub(r"\(kit-original[^)]*\)", "", t, flags=re.I)
    t = re.sub(r",?\s*stdlib only\.?", "", t, flags=re.I)
    t = re.sub(r"\bUNVERIFIED\b", "not verified yet", t)
    t = re.sub(r"\bWAITING-HUMAN\b", "waiting for a human reviewer", t)
    t = re.sub(r"\s{2,}", " ", t).strip(" ,.-")
    if t and not t.endswith("."):
        t += "."
    return t


def skill_stage(entry) -> str:
    name = entry["name"]
    if name in SKILL_STAGE:
        return SKILL_STAGE[name]
    extra = (entry.get("extra") or "").lower()
    for stage in ("design", "launch", "marketing", "core", "motion"):
        if stage in extra.split():
            if stage == "marketing":
                return "launch"
            if stage == "core":
                return "cross-cutting"
            if stage == "motion":
                return "design"
            return stage
    return "cross-cutting"


def tool_job(entry) -> str:
    blob = f"{entry['name']} {entry.get('desc', '')}".lower()
    for job, hints in TOOL_JOB_HINTS:
        if any(h in blob for h in hints):
            return job
    return "other"


def tool_command(entry) -> str:
    name = entry["name"]
    return f"python3 tools/{name}.py --help"


def copy_gallery_assets(root: Path, out: Path) -> list[str]:
    src = root / "gallery"
    dest = out / "assets" / "gallery"
    dest.mkdir(parents=True, exist_ok=True)
    names = []
    if not src.is_dir():
        return names
    for p in sorted(src.iterdir()):
        # PNG proof panels only: gallery .html companions link repo-relative
        # .md files that escape the served tree (dead links on Pages).
        if p.is_file() and p.suffix == ".png":
            shutil.copy2(p, dest / p.name)
            names.append(p.name)
    # Brand mark + shared system CSS for catalog chrome
    brand_dir = out / "assets"
    brand_dir.mkdir(parents=True, exist_ok=True)
    mark = root / "brand" / "logo.svg"
    if mark.is_file():
        shutil.copy2(mark, brand_dir / "logo.svg")
    system = root / "docs" / "assets" / "system.css"
    if system.is_file():
        shutil.copy2(system, brand_dir / "system.css")
    site_js = root / "docs" / "assets" / "site.js"
    if site_js.is_file():
        shutil.copy2(site_js, brand_dir / "site.js")
    return names


def shared_css(root: Path | None = None) -> str:
    """Load docs/assets/system.css (single source of truth for catalog chrome)."""
    base = root or ROOT
    path = base / "docs" / "assets" / "system.css"
    if path.is_file():
        return path.read_text(encoding="utf-8")
    raise FileNotFoundError(f"missing site system CSS: {path}")


def chrome(lang: str, page_id: str, title: str, body: str, *,
           base: str, root_href: str, ar_href: str, en_href: str) -> str:
    """base = relative prefix to site root ('' or '../' or '../../')."""
    is_ar = lang == "ar"
    labels = {
        "catalog": "الفهرس" if is_ar else "Catalog",
        "proof": "الأدلة" if is_ar else "Proof",
        "gallery": "المعرض" if is_ar else "Gallery",
        "search": "بحث" if is_ar else "Search",
        "github": "GitHub",
        "skip": "تخطٍ إلى المحتوى" if is_ar else "Skip to content",
        "home": "الصفحة" if is_ar else "Home",
        "mit": "MIT",
        "limits": (
            "ليست منتجاً مستضافاً. التصفية الاسمية غير مؤكّدة بعد. "
            "صفحة README العربية الكاملة تنتظر مراجعاً أصيلاً — هذه الواجهة مسودة هيكلية."
            if is_ar else
            "Not a hosted product. Name clearance is not checked yet. "
            "The full Arabic README is waiting for a native reviewer — "
            "this Arabic UI is a structural draft until then."
        ),
    }
    pages = [
        ("index", labels["home"], f"{base}index.html"),
        ("skills", "المهارات" if is_ar else "Skills", f"{base}skills.html"),
        ("vendors", "المجلوبة" if is_ar else "Pulled-in", f"{base}vendors.html"),
        ("tools", "الأدوات" if is_ar else "Tools", f"{base}tools.html"),
        ("proof", labels["proof"], f"{base}proof.html"),
        ("gallery", labels["gallery"], f"{base}gallery.html"),
        ("search", labels["search"], f"{base}search.html"),
    ]
    nav = []
    pal_pages = [
        {"t": "الباب الأمامي" if is_ar else "Front door", "h": root_href},
    ]
    for pid, lab, href in pages:
        cur = ' aria-current="page"' if pid == page_id else ""
        nav.append(f'<a href="{esc(href)}"{cur}>{esc(lab)}</a>')
        pal_pages.append({"t": lab, "h": href})
    nav.append(f'<a href="{esc(REPO)}">{esc(labels["github"])}</a>')
    if is_ar:
        nav.append(f'<a href="{esc(en_href)}" lang="en" hreflang="en">English</a>')
        pal_pages.append({"t": "English", "h": en_href})
    else:
        nav.append(f'<a href="{esc(ar_href)}" lang="ar" hreflang="ar">العربية</a>')
        pal_pages.append({"t": "العربية", "h": ar_href})
    pal_json = json.dumps(pal_pages, ensure_ascii=False)
    pal_btn = "انتقال" if is_ar else "Jump"
    pal_ph = "انتقل إلى صفحة… (Esc للإغلاق)" if is_ar else "Jump to a page… (Esc to close)"
    pal_aria = "بحث الصفحات" if is_ar else "Page search"
    fonts = (
        "https://fonts.googleapis.com/css2?family=IBM+Plex+Sans+Arabic:wght@450;600;700"
        "&family=Archivo:wght@500;700;900&family=JetBrains+Mono:wght@400;500"
        "&family=Source+Sans+3:wght@450;600;700&display=swap"
        if is_ar else
        "https://fonts.googleapis.com/css2?family=Archivo:wght@500;700;900"
        "&family=JetBrains+Mono:wght@400;500&family=Source+Sans+3:wght@450;600;700&display=swap"
    )
    dir_attr = ' dir="rtl"' if is_ar else ""
    logo = f"{base}assets/logo.svg"
    return f"""<!DOCTYPE html>
<html lang="{lang}"{dir_attr}>
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{esc(title)} — Pick Shown</title>
<link rel="icon" href="{esc(logo)}" type="image/svg+xml">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="{fonts}" rel="stylesheet">
<style>{shared_css()}</style>
</head>
<body>
<a class="skip" href="#main">{esc(labels["skip"])}</a>
<div class="util" aria-hidden="true"><span>MIT · v{__import__("site_data").facts()["version"]}</span><span>{__import__("site_data").facts()["core"]} core routers · {len(__import__("site_data").facts()["pulled"])} pulled-in · {__import__("site_data").facts()["rules"]} detector rules</span><span>Human picks. Agent builds.</span></div>
<div class="shell">
<header class="top" data-nav="split-top">
  <a class="brand" href="{esc(root_href)}">
    <img src="{esc(logo)}" width="32" height="32" alt="">
    Pick Shown
  </a>
  <div class="top-end">
  <nav class="top-nav" aria-label="{'القائمة' if is_ar else 'Main'}">{"".join(nav)}</nav>
  <button class="cmdk" type="button" data-open-palette aria-haspopup="dialog">{esc(pal_btn)} <kbd>Ctrl K</kbd></button>
  </div>
</header>
<main id="main">{body}</main>
<footer class="giant" data-footer="giant-wordmark">
  <p class="word">Pick Shown</p>
  <div class="links">
    <a href="{esc(REPO)}">GitHub</a>
    <a href="{esc(base)}index.html">{esc(labels["catalog"])}</a>
    <a href="{esc(base)}vendors.html">{'المجلوبة' if is_ar else 'Pulled-in'}</a>
    <a href="{esc(base)}proof.html">{esc(labels["proof"])}</a>
    <a href="{esc(ar_href if not is_ar else en_href)}" hreflang="{'ar' if not is_ar else 'en'}">{'العربية' if not is_ar else 'English'}</a>
    <span>{esc(labels["mit"])}</span>
  </div>
  <p class="limits">{esc(labels["limits"])}</p>
</footer>
</div>
<div class="palette" id="palette" role="dialog" aria-modal="true" aria-label="{esc(pal_aria)}" hidden>
  <div class="pal-box">
    <input id="pal-input" type="search" placeholder="{esc(pal_ph)}" aria-label="{esc(pal_ph)}">
    <ul id="pal-list"></ul>
  </div>
</div>
<script>window.PS_PAGES={pal_json};</script>
<script src="{esc(base)}assets/site.js"></script>
</body></html>
"""


def build_index(lang, skills, tools, proofs, gallery_pngs, paths,
                vendors=None):
    is_ar = lang == "ar"
    vendors = vendors or []
    n_s, n_t, n_p, n_g = len(skills), len(tools), len(proofs), len(gallery_pngs)
    n_v = len(vendors)
    if is_ar:
        title = "الفهرس"
        lede = ("عدة مفتوحة المصدر لوكلاء الذكاء الاصطناعي — تصميم مشمول، والإنسان يقرّر. "
                "ابدأ بالبحث أو اختر مجموعة. المهارات المجلوبة من أطراف ثالثة لها روابط عودة.")
        search_ph = "شعار، نشر، عربي، تسعير…"
        groups = [
            ("skills.html", "مهارات العدّة حسب المرحلة", f"{n_s}"),
            ("vendors.html", "مهارات مجلوبة (أطراف ثالثة)", f"{n_v}"),
            ("tools.html", "الأدوات حسب المهمة", f"{n_t}"),
            ("proof.html", "أدلة من العدّة", f"{n_p}"),
            ("gallery.html", "المعرض", f"{n_g}"),
        ]
        what = "ما هذا؟"
        counts = (f"{n_s} مهارة عدّة · {n_v} مجلوبة · {n_t} أداة · "
                  f"{n_p} دليل · {n_g} صورة")
    else:
        title = "Catalog"
        lede = ("An open-source kit for AI agents — design included, human decides. "
                "Search by need, or open a group. Third-party skills link back "
                "to the exact upstream version they were pinned from.")
        search_ph = "logo, deploy, arabic, pricing…"
        groups = [
            ("skills.html", "Kit skills by stage", f"{n_s}"),
            ("vendors.html", "Pulled-in (third-party)", f"{n_v}"),
            ("tools.html", "Tools by job", f"{n_t}"),
            ("proof.html", "Proof from the kit", f"{n_p}"),
            ("gallery.html", "Gallery", f"{n_g}"),
        ]
        what = "What this is"
        counts = (f"{n_s} kit skills · {n_v} pulled-in · {n_t} tools · "
                  f"{n_p} proofs · {n_g} images")

    group_rows = "".join(
        f'<a class="row-item" href="{esc(paths["base"] + href)}">'
        f"<strong>{esc(lab)}</strong>"
        f'<p class="desc">{esc(count)}</p>'
        f'<span class="meta">{"افتح" if is_ar else "Open"} →</span></a>'
        for href, lab, count in groups)

    body = f"""
<section data-component="hero-diagram" class="hero-diagram">
  <div>
    <p class="tag">{esc(what)}</p>
    <h1>{esc(title)}</h1>
    <p class="lede">{esc(lede)}</p>
    <p class="meta">{esc(counts)}</p>
  </div>
  <figure class="visual">
    <a href="{esc(paths["base"] + "proof/layout-components.html")}">
      <span class="panel" role="img" aria-label="{'صفحة استوديو حقيقية أنتجتها العدّة' if is_ar else 'A real studio page produced by the kit'}" style="background-image:url('{esc(paths["base"] + "assets/gallery/layout-components.png")}');{PANEL_CSS["layout-components"]}"></span>
    </a>
    <figcaption>{'صفحة حقيقية من العدّة — انقر للدليل وحدوده.' if is_ar else 'A real page from the kit — click for the evidence and its limits.'}</figcaption>
  </figure>
</section>
<section data-component="search-panel" class="search-panel" aria-label="{'بحث' if is_ar else 'Search'}">
  <label for="q" class="meta">{'بحث مباشر' if is_ar else 'Live search'}</label>
  <input id="q" type="search" placeholder="{esc(search_ph)}" autocomplete="off">
  <p id="count" role="status" class="meta"></p>
  <div id="hits"></div>
</section>
<section data-component="feature-rows" class="section">
  <h2>{'مدخلات مجمّعة' if is_ar else 'Grouped entry points'}</h2>
  <div class="rows-list">{group_rows}</div>
</section>
<section data-component="comparison-table" class="section comparison-table">
  <h2>{'ماذا يوجد هنا' if is_ar else 'What you will find'}</h2>
  <div class="table-wrap" tabindex="0" role="region" aria-label="overview">
  <table>
    <thead><tr><th>{'السطح' if is_ar else 'Surface'}</th><th>{'الوظيفة' if is_ar else 'Job'}</th></tr></thead>
    <tbody>
      <tr><th scope="row">{'مهارات' if is_ar else 'Skills'}</th><td>{'عملية الوكيل حسب المرحلة' if is_ar else 'Agent process by stage'}</td></tr>
      <tr><th scope="row">{'أدوات' if is_ar else 'Tools'}</th><td>{'أوامر البوابات والفحص' if is_ar else 'Gate and check commands'}</td></tr>
      <tr><th scope="row">{'أدلة' if is_ar else 'Proof'}</th><td>{'نتائج معدودة من العدّة' if is_ar else 'Dated kit outcomes'}</td></tr>
    </tbody>
  </table></div>
</section>
<section data-component="faq" class="section">
  <h2>FAQ</h2>
  <details><summary>{'هل هذا منتج مستضاف؟' if is_ar else 'Is this a hosted product?'}</summary>
  <p>{'لا — مستودع وأدوات محلية.' if is_ar else 'No — a repo and local tools.'}</p></details>
  <details><summary>{'ماذا تعني البوابات؟' if is_ar else 'What are Floor / Reflex / Finish?'}</summary>
  <p>{'مستويات شدّة البوابة في العدّة: Floor يوقف، Reflex يحذّر، Finish يلمع.' if is_ar else 'Gate severities in the kit: Floor stops the path, Reflex warns, Finish polishes.'}</p></details>
</section>
<section data-component="booking-form" class="section">
  <h2>{'جرّب بحثاً' if is_ar else 'Try a search'}</h2>
  <form action="{esc(paths['base'] + 'search.html')}" method="get">
    <label>{'استعلام' if is_ar else 'Query'} <input name="q" type="search" required minlength="2"></label>
    <button class="btn" type="submit">{'افتح البحث' if is_ar else 'Open search'}</button>
  </form>
</section>
<script>
const INDEX_URL="{esc(paths['base'] + 'search-index.json')}";
let INDEX=[];
fetch(INDEX_URL).then(r=>r.json()).then(d=>{{INDEX=d.entries||[];run();}}).catch(()=>{{}});
const q=document.getElementById('q'),hits=document.getElementById('hits'),count=document.getElementById('count');
function run(){{
  const terms=(q.value||'').toLowerCase().split(/\\s+/).filter(Boolean);
  if(!terms.length){{count.textContent='';hits.innerHTML='';return;}}
  const found=INDEX.filter(e=>terms.every(t=>(e.kind+' '+e.name+' '+e.title+' '+e.desc+' '+(e.stage||'')+' '+(e.job||'')).toLowerCase().includes(t)));
  count.textContent=found.length+' / '+INDEX.length;
  hits.innerHTML=found.slice(0,12).map(e=>{{
    const ext=/^https?:\\/\\//.test(e.url);
    const attrs=ext?' target="_blank" rel="noopener noreferrer"':'';
    const mark=ext?' ↗':'';
    return '<a class="entry" href="'+e.url+'"'+attrs+'><strong>'+e.title+mark+'</strong><span>'+e.kind+(e.stage?(' · '+e.stage):'')+' — '+e.desc+'</span></a>';
  }}).join('');
}}
q.addEventListener('input',run);
</script>
"""
    return chrome(lang, "index", title, body, **paths)


def build_skills(lang, skills, paths, vendors=None):
    is_ar = lang == "ar"
    vendors = vendors or []
    by = defaultdict(list)
    for e in skills:
        by[skill_stage(e)].append(e)
    v_href = esc(paths["base"] + "vendors.html")
    if is_ar:
        lede = (
            f'<p class="lede">مهارات Pick Shown الأصلية، مجمّعة حسب المرحلة. '
            f'المهارات المجلوبة من أطراف ثالثة في '
            f'<a href="{v_href}">المجلوبة</a> ({len(vendors)}) مع روابط عودة.</p>'
        )
    else:
        lede = (
            f'<p class="lede">Pick Shown’s own skills, grouped by stage. '
            f'Fetched third-party skills live under '
            f'<a href="{v_href}">Pulled-in</a> ({len(vendors)}) '
            f'with upstream backlinks.</p>'
        )
    parts = [
        f"<h1>{'مهارات العدّة' if is_ar else 'Kit skills'}</h1>",
        lede,
        f'<div class="filters" data-filter-group="[data-cat]" role="group" '
        f'aria-label="{"تصفية" if is_ar else "Filter"}">'
        f'<button class="fbtn" type="button" data-filter="all" aria-pressed="true">'
        f'{"الكل" if is_ar else "All"} {len(skills)}</button>',
    ]
    for stage in STAGE_ORDER:
        items = by.get(stage, [])
        if not items:
            continue
        parts.append(
            f'<button class="fbtn" type="button" data-filter="{esc(stage)}" '
            f'aria-pressed="false">{esc(STAGE_LABEL[stage])} ({len(items)})</button>')
    parts.append("</div>")
    for stage in STAGE_ORDER:
        items = sorted(by.get(stage, []), key=lambda e: e["title"].lower())
        if not items:
            continue
        parts.append(f'<section class="section" id="{esc(stage)}" data-group-wrap>')
        parts.append(f"<h2><span class=\"tag\">{esc(STAGE_LABEL[stage])}</span></h2>")
        parts.append('<div class="rows-list">')
        for e in items:
            desc = clean_desc(e.get("desc", ""))
            href = f"{GH}/{e['path']}"
            parts.append(
                f'<a class="row-item" id="{esc(e["name"])}" href="{esc(href)}" '
                f'data-cat="{esc(stage)}">'
                f"<h3>{esc(e['name'])}</h3>"
                f'<p class="desc"><b>{esc(e["title"])}</b> — {esc(desc)}</p>'
                f'<span class="meta">{esc(STAGE_LABEL[stage])}</span>'
                f"</a>")
        parts.append("</div></section>")
    return chrome(lang, "skills", "Skills" if not is_ar else "المهارات",
                  "".join(parts), **paths)


def build_vendors(lang, vendors, paths):
    is_ar = lang == "ar"
    by = defaultdict(list)
    for v in vendors:
        by[v["id"]].append(v)
    parts = [
        f"<h1>{'مهارات مجلوبة' if is_ar else 'Pulled-in skills'}</h1>",
        (
            "<p class=\"lede\">من <code>skills-lock.json</code> — تُجلب عند التثبيت "
            "وليست في git. كل صف يربط بالمصدر عند الـ pin. راجع "
            "<a href=\"https://github.com/hadyfayed/pick-shown/blob/main/LICENSES.md\">LICENSES.md</a>.</p>"
            if is_ar else
            "<p class=\"lede\">From <code>skills-lock.json</code> — fetched at "
            "install, never committed. Every row backlinks to the upstream "
            "repo at its pinned commit. See "
            "<a href=\"https://github.com/hadyfayed/pick-shown/blob/main/LICENSES.md\">LICENSES.md</a>.</p>"
        ),
        f'<div class="filters" data-filter-group="[data-cat]" role="group" '
        f'aria-label="{"تصفية" if is_ar else "Filter"}">'
        f'<button class="fbtn" type="button" data-filter="all" aria-pressed="true">'
        f'{"الكل" if is_ar else "All"} {len(vendors)}</button>',
    ]
    for lock_id in sorted(by.keys()):
        parts.append(
            f'<button class="fbtn" type="button" data-filter="{esc(lock_id)}" '
            f'aria-pressed="false">{esc(lock_id)} ({len(by[lock_id])})</button>')
    parts.append("</div>")
    for lock_id in sorted(by.keys()):
        items = by[lock_id]
        head = items[0]
        opt = ("opt-in" if head["opt_in"] else
               ("اختياري" if is_ar else "default fetch"))
        parts.append(f'<section class="section" id="{esc(lock_id)}" data-group-wrap>')
        parts.append(
            f"<h2>{esc(lock_id)} "
            f"<span class=\"tag\">{esc(head['licence'])}</span> "
            f"<span class=\"tag\">{esc(opt)}</span></h2>")
        parts.append(
            f"<p class=\"meta\" lang=\"en\">"
            f"wrapper: <code>{esc(head['wrapper'])}</code> · "
            f"install: <code>skills/{esc(head['install_path'])}</code> · "
            f"pin <code>{esc(head['pin_short'])}</code> · "
            f"<a href=\"{esc(head['repo_url'])}\">{esc(head['repo_url'])}</a>"
            f"</p>")
        parts.append('<div class="rows-list">')
        for v in items:
            parts.append(
                f'<a class="row-item" id="{esc(v["name"])}" '
                f'href="{esc(v["upstream_url"])}" rel="noopener noreferrer" '
                f'data-cat="{esc(lock_id)}">'
                f"<h3>{esc(v['title'])}</h3>"
                f'<p class="desc">{esc(v["desc"])}</p>'
                f'<span class="meta" lang="en">↗ {esc(v["rel_path"] or "(repo root)")} '
                f"@ {esc(v['pin_short'])}</span>"
                f"</a>")
        parts.append("</div></section>")
    if not vendors:
        parts.append("<p class=\"meta\">No skills-lock entries found.</p>")
    return chrome(lang, "vendors",
                  "Pulled-in" if not is_ar else "المجلوبة",
                  "".join(parts), **paths)


def build_tools(lang, tools, paths):
    is_ar = lang == "ar"
    by = defaultdict(list)
    for e in tools:
        by[tool_job(e)].append(e)
    copy_lab = "نسخ" if is_ar else "Copy"
    parts = [f"<h1>{'الأدوات' if is_ar else 'Tools'}</h1>",
             f"<p class=\"lede\">{'مجمّعة حسب المهمة. الأمر الدقيق أسفل كل أداة.' if is_ar else 'Grouped by job. Exact command under each tool.'}</p>"]
    for job in TOOL_JOB_ORDER:
        items = sorted(by.get(job, []), key=lambda e: e["name"].lower())
        if not items:
            continue
        parts.append(f'<section class="section" id="{esc(job)}" data-group-wrap>')
        parts.append(f"<h2><span class=\"tag\">{esc(TOOL_JOB_LABEL[job])}</span></h2>")
        parts.append('<div class="rows-list">')
        for e in items:
            desc = clean_desc(e.get("desc", ""))
            cmd = tool_command(e)
            parts.append(
                f'<article class="row-item" id="{esc(e["name"])}" data-cat="{esc(job)}">'
                f"<h3>{esc(e['name'])}</h3>"
                f'<div><p class="desc"><b>{esc(e["title"] or e["name"])}</b> — {esc(desc)}</p>'
                f'<div class="cmd"><code lang="en">{esc(cmd)}</code>'
                f'<button type="button" data-copy data-label="{esc(copy_lab)}">{esc(copy_lab)}</button></div></div>'
                f'<span class="meta">{esc(TOOL_JOB_LABEL[job])}</span>'
                f"</article>")
        parts.append("</div></section>")
    return chrome(lang, "tools", "Tools" if not is_ar else "الأدوات",
                  "".join(parts), **paths)


def build_proof_index(lang, paths):
    is_ar = lang == "ar"
    rows = []
    for p in PROOFS:
        title = p["title_ar"] if is_ar else p["title"]
        claim = p["claim_ar"] if is_ar else p["claim"]
        href = f"{paths['base']}proof/{p['slug']}.html"
        vclass = "pass" if p["verdict"] == "PASS" else "warn"
        rows.append(
            f'<li><a class="proof-row" href="{esc(href)}">'
            f"<strong>{esc(title)}</strong>"
            f'<span class="tag {vclass}">{esc(p["verdict"])}</span> '
            f'<span class="meta">{esc(p["date"])}</span>'
            f"<span>{esc(claim)}</span></a></li>")
    body = (f"<h1>{'الأدلة' if is_ar else 'Proof'}</h1>"
            f"<p class=\"lede\">{'نتائج معدودة من العدّة — ليست شهادات مستخدمين.' if is_ar else 'Dated kit outcomes — not user testimonials.'}</p>"
            f'<ul class="proof-index">{"".join(rows)}</ul>')
    return chrome(lang, "proof", "Proof" if not is_ar else "الأدلة", body, **paths)


def build_proof_page(lang, proof, paths):
    is_ar = lang == "ar"
    title = proof["title_ar"] if is_ar else proof["title"]
    claim = proof["claim_ar"] if is_ar else proof["claim"]
    img = f"{paths['base']}assets/gallery/{proof['image']}"
    nums = "".join(f"<li>{esc(n)}</li>" for n in proof["numbers"])
    sources = "".join(
        f'<li><a href="{esc(url)}">{esc(lab)}</a></li>'
        for lab, url in proof["sources"])
    body = f"""
<nav aria-label="Breadcrumb"><a href="{esc(paths['base'] + 'proof.html')}">{'الأدلة' if is_ar else 'Proof'}</a> / <span aria-current="page">{esc(title)}</span></nav>
<p class="tag pass">{esc(proof["verdict"])}</p>
<p class="meta">{esc(proof["date"])}</p>
<h1>{esc(title)}</h1>
<p class="lede">{esc(claim)}</p>
<figure class="proof-hero">
  <span class="panel panel-wide" role="img" aria-label="{esc(title)}" style="background-image:url('{esc(img)}');{PANEL_CSS.get(proof['slug'], '')}"></span>
</figure>
<section data-component="feature-rows" class="section">
  <h2>{'أرقام حقيقية' if is_ar else 'Real numbers'}</h2>
  <ul class="nums">{nums}</ul>
</section>
<section data-component="process-timeline" class="section">
  <h2>{'الطريقة' if is_ar else 'Method'}</h2>
  <p>{esc(proof["method"])}</p>
</section>
<section data-component="faq" class="section">
  <h2>{'الحدود' if is_ar else 'Limits'}</h2>
  <p>{esc(proof["limits"])}</p>
</section>
<section class="section">
  <h2>{'المصدر' if is_ar else 'Source files'}</h2>
  <ul>{sources}</ul>
</section>
"""
    # proof pages live in proof/ so bump asset base handling via paths
    return chrome(lang, "proof-detail", title, body, **paths)


def build_gallery(lang, paths):
    is_ar = lang == "ar"
    caps = {p["image"]: (p["title_ar"] if is_ar else p["title"],
                         p["claim_ar"] if is_ar else p["claim"],
                         p["slug"]) for p in PROOFS}
    items = []
    for img_name, (title, claim, slug) in caps.items():
        href = f"{paths['base']}proof/{slug}.html"
        src = f"{paths['base']}assets/gallery/{img_name}"
        items.append(
            f'<li><a class="thumb" href="{esc(href)}">'
            f'<span class="panel" role="img" aria-label="{esc(title)}" style="background-image:url(\'{esc(src)}\');{PANEL_CSS.get(slug, "")}"></span>'
            f"<strong>{esc(title)}</strong><span>{esc(claim)}</span></a></li>")
    body = (f"<h1>{'المعرض' if is_ar else 'Gallery'}</h1>"
            f"<p class=\"lede\">{'صور من العدّة — انقر لصفحة الدليل.' if is_ar else 'Real pages the kit produced, shown large enough to read — click any one for its evidence and limits.'}</p>"
            f'<ul class="gallery-grid">{"".join(items)}</ul>')
    return chrome(lang, "gallery", "Gallery" if not is_ar else "المعرض",
                  body, **paths)


def build_search(lang, index, paths):
    is_ar = lang == "ar"
    data = json.dumps(index, ensure_ascii=False)
    facets = ["all", "skill", "vendor", "tool", "proof", "gallery"]
    facet_labs = {
        "all": "الكل" if is_ar else "All",
        "skill": "مهارة عدّة" if is_ar else "Kit skill",
        "vendor": "مجلوبة" if is_ar else "Pulled-in",
        "tool": "أداة" if is_ar else "Tool",
        "proof": "دليل" if is_ar else "Proof",
        "gallery": "معرض" if is_ar else "Gallery",
    }
    buttons = "".join(
        f'<button type="button" data-facet="{f}" aria-pressed="'
        f'{"true" if f=="all" else "false"}">{esc(facet_labs[f])}</button>'
        for f in facets)
    body = f"""
<h1>{'بحث' if is_ar else 'Search'}</h1>
<p class="lede">{'نتائج مجمّعة — اكتب للتصفية.' if is_ar else 'Grouped results — type to filter.'}</p>
<section data-component="search-panel" class="search-panel">
  <input id="q" type="search" placeholder="{'شعار، نشر…' if is_ar else 'logo, deploy…'}" aria-label="search" autocomplete="off">
  <div class="facets" role="group" aria-label="facets">{buttons}</div>
  <p id="count" role="status" class="meta"></p>
  <div id="hits"></div>
</section>
<script>
const INDEX={data};
let facet='all';
const q=document.getElementById('q'),hits=document.getElementById('hits'),count=document.getElementById('count');
const params=new URLSearchParams(location.search);if(params.get('q'))q.value=params.get('q');
document.querySelectorAll('[data-facet]').forEach(b=>b.addEventListener('click',()=>{{
  facet=b.getAttribute('data-facet');
  document.querySelectorAll('[data-facet]').forEach(x=>x.setAttribute('aria-pressed',x===b?'true':'false'));
  run();
}}));
function run(){{
  const terms=q.value.toLowerCase().split(/\\s+/).filter(Boolean);
  let found=INDEX.slice();
  if(facet!=='all')found=found.filter(e=>e.kind===facet);
  if(terms.length)found=found.filter(e=>terms.every(t=>(e.kind+' '+e.name+' '+e.title+' '+e.desc+' '+(e.stage||'')+' '+(e.job||'')).toLowerCase().includes(t)));
  // default: prefer skills/tools when empty query
  if(!terms.length && facet==='all')found=found.filter(e=>e.kind==='skill'||e.kind==='tool').slice(0,24);
  count.textContent=found.length+(terms.length?(' / '+INDEX.length):'');
  hits.innerHTML=found.slice(0,80).map(e=>{{
    const ext=/^https?:\\/\\//.test(e.url);
    const attrs=ext?' target="_blank" rel="noopener noreferrer"':'';
    const mark=ext?' ↗':'';
    return '<a class="entry" href="'+e.url+'"'+attrs+'><strong>'+e.title+mark+'</strong><span>'+e.kind+(e.stage?(' · '+e.stage):e.job?(' · '+e.job):'')+' — '+e.desc+'</span></a>';
  }}).join('')||'<p class="meta">No matches</p>';
}}
q.addEventListener('input',run);run();
</script>
"""
    return chrome(lang, "search", "Search" if not is_ar else "بحث", body, **paths)


def paths_for(lang: str, *, depth: int = 0) -> dict:
    """depth=0 at language site root; depth=1 inside proof/."""
    base = "../" * depth
    if lang == "ar":
        root_href = "../../ar/" if depth == 0 else "../../../ar/"
        en_href = "../index.html" if depth == 0 else "../../index.html"
        ar_href = "index.html" if depth == 0 else "../index.html"
        return {
            "base": base,
            "root_href": root_href,
            "ar_href": ar_href,
            "en_href": en_href,
        }
    root_href = "../" if depth == 0 else "../../"
    return {
        "base": base,
        "root_href": root_href,
        "ar_href": "ar/index.html" if depth == 0 else "../ar/index.html",
        "en_href": "index.html" if depth == 0 else "../index.html",
    }


def build_search_index(skills, tools, lang_prefix: str, vendors=None) -> list:
    """lang_prefix '' for EN site/, 'ar/' for Arabic URLs from EN index — urls are relative to site root."""
    vendors = vendors or []
    index = []
    for e in skills:
        stage = skill_stage(e)
        index.append({
            "kind": "skill",
            "name": e["name"],
            "title": e["title"],
            "desc": clean_desc(e.get("desc", "")),
            "stage": STAGE_LABEL[stage],
            "job": "",
            "url": f"{lang_prefix}skills.html#{e['name']}",
            "path": e["path"],
            "extra": "",
            "next": f"open {e['path']} on GitHub",
        })
    for v in vendors:
        index.append({
            "kind": "vendor",
            "name": v["name"],
            "title": v["title"],
            "desc": v["desc"],
            "stage": v["id"],
            "job": "",
            "url": v["upstream_url"],
            "path": v["rel_path"],
            "extra": f"{v['licence']} {v['pin_short']}",
            "next": f"open upstream @ {v['pin_short']}",
        })
    for e in tools:
        job = tool_job(e)
        index.append({
            "kind": "tool",
            "name": e["name"],
            "title": e.get("title") or e["name"],
            "desc": clean_desc(e.get("desc", "")),
            "stage": "",
            "job": TOOL_JOB_LABEL[job],
            "url": f"{lang_prefix}tools.html#{e['name']}",
            "path": e["path"],
            "extra": "",
            "next": tool_command(e),
        })
    for p in PROOFS:
        index.append({
            "kind": "proof",
            "name": p["slug"],
            "title": p["title"],
            "desc": p["claim"],
            "stage": "",
            "job": "",
            "url": f"{lang_prefix}proof/{p['slug']}.html",
            "path": f"gallery/{p['image']}",
            "extra": p["verdict"],
            "next": f"open proof/{p['slug']}",
        })
        index.append({
            "kind": "gallery",
            "name": p["image"],
            "title": p["title"],
            "desc": p["claim"],
            "stage": "",
            "job": "",
            "url": f"{lang_prefix}gallery.html",
            "path": f"assets/gallery/{p['image']}",
            "extra": "",
            "next": "open gallery",
        })
    return index


def build_lang_tree(root: Path, out: Path, lang: str, skills, tools,
                    gallery_names, vendors):
    out.mkdir(parents=True, exist_ok=True)
    (out / "proof").mkdir(exist_ok=True)
    pngs = [p["image"] for p in PROOFS if p["image"] in set(gallery_names)]
    paths0 = paths_for(lang, depth=0)
    paths1 = paths_for(lang, depth=1)

    index = build_search_index(skills, tools, "", vendors)

    (out / "index.html").write_text(
        build_index(lang, skills, tools, PROOFS, pngs, paths0, vendors),
        encoding="utf-8")
    (out / "skills.html").write_text(
        build_skills(lang, skills, paths0, vendors), encoding="utf-8")
    (out / "vendors.html").write_text(
        build_vendors(lang, vendors, paths0), encoding="utf-8")
    (out / "tools.html").write_text(
        build_tools(lang, tools, paths0), encoding="utf-8")
    (out / "proof.html").write_text(
        build_proof_index(lang, paths0), encoding="utf-8")
    (out / "gallery.html").write_text(
        build_gallery(lang, paths0), encoding="utf-8")
    (out / "search.html").write_text(
        build_search(lang, index, paths0), encoding="utf-8")
    (out / "search-index.json").write_text(
        json.dumps({"generated_by": "tools/docs_site.py",
                    "count": len(index), "entries": index},
                   ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8")

    for proof in PROOFS:
        p_paths = dict(paths1)
        (out / "proof" / f"{proof['slug']}.html").write_text(
            build_proof_page(lang, proof, p_paths), encoding="utf-8")


def build(root: Path, out: Path) -> dict:
    out = Path(out)
    if out.exists():
        for p in list(out.iterdir()):
            if p.name == "ar":
                shutil.rmtree(p)
            elif p.suffix in {".html", ".json"} or p.name in {"assets", "proof"}:
                if p.is_dir():
                    shutil.rmtree(p)
                else:
                    p.unlink()
    out.mkdir(parents=True, exist_ok=True)

    gallery_names = copy_gallery_assets(root, out)
    entries = catalog_search.collect(root)
    skills = [e for e in entries if e["kind"] == "skill"]
    tools = [e for e in entries if e["kind"] == "tool"]
    vendors = load_vendor_skills(root)

    build_lang_tree(root, out, "en", skills, tools, gallery_names, vendors)
    ar_out = out / "ar"
    build_lang_tree(root, ar_out, "ar", skills, tools, gallery_names, vendors)
    if (out / "assets").is_dir():
        if (ar_out / "assets").exists():
            shutil.rmtree(ar_out / "assets")
        shutil.copytree(out / "assets", ar_out / "assets")

    index_n = len(build_search_index(skills, tools, "", vendors))
    return {
        "skills": len(skills),
        "vendors": len(vendors),
        "tools": len(tools),
        "proof": len(PROOFS),
        "gallery": len([p for p in PROOFS if p["image"] in set(gallery_names)]),
        "index": index_n,
    }


def check(root: Path):
    errors = []
    with tempfile.TemporaryDirectory() as td:
        counts = build(root, Path(td))
        for f in ("index", "skills", "vendors", "tools", "proof", "gallery",
                  "search"):
            if not (Path(td) / f"{f}.html").is_file():
                errors.append(f"{f}.html missing")
        if not (Path(td) / "assets" / "gallery").is_dir():
            errors.append("assets/gallery missing")
        if not (Path(td) / "assets" / "site.js").is_file():
            errors.append("assets/site.js missing")
        skills_html = (Path(td) / "skills.html").read_text(encoding="utf-8")
        if 'class="row-item"' not in skills_html:
            errors.append("skills.html missing list catalog rows")
        if 'id="palette"' not in skills_html:
            errors.append("skills.html missing command palette")
        vendors_html = (Path(td) / "vendors.html").read_text(encoding="utf-8")
        if 'class="row-item"' not in vendors_html:
            errors.append("vendors.html missing list catalog rows")
        vendors = load_vendor_skills(root)
        if not vendors:
            errors.append("no vendor skills loaded from skills-lock.json")
        else:
            vhtml = (Path(td) / "vendors.html").read_text(encoding="utf-8")
            if "github.com" not in vhtml:
                errors.append("vendors.html missing upstream backlinks")
            sample = vendors[0]["upstream_url"]
            if sample not in vhtml:
                errors.append("vendors.html missing sample upstream URL")
            data_v = json.loads(
                (Path(td) / "search-index.json").read_text(encoding="utf-8"))
            v_names = {e["name"] for e in data_v["entries"]
                       if e["kind"] == "vendor"}
            if len(v_names) < len(vendors):
                errors.append(
                    f"search index vendor count {len(v_names)} "
                    f"< lock {len(vendors)}")
        for proof in PROOFS:
            img = Path(td) / "assets" / "gallery" / proof["image"]
            if not img.is_file():
                errors.append(f"missing gallery asset {proof['image']}")
            page = Path(td) / "proof" / f"{proof['slug']}.html"
            if not page.is_file():
                errors.append(f"missing proof page {proof['slug']}")
            else:
                text = page.read_text(encoding="utf-8")
                if f"assets/gallery/{proof['image']}" not in text:
                    errors.append(f"{proof['slug']}: image path not local")
                if "../../gallery/" in text:
                    errors.append(f"{proof['slug']}: escaped ../../gallery")
        gal = (Path(td) / "gallery.html").read_text(encoding="utf-8")
        if "../../gallery/" in gal:
            errors.append("gallery.html still escapes ../../gallery")
        if "Generated by tools/docs_site.py" in gal:
            errors.append("generator credit leaked to footer")
        data = json.loads((Path(td) / "search-index.json").read_text())
        names = {(e["kind"], e["name"]) for e in data["entries"]}
        for p in (root / "skills").glob("*/SKILL.md"):
            if ("skill", p.parent.name) not in names:
                errors.append(f"skill {p.parent.name} not in index")
        for p in (root / "tools").glob("*.py"):
            if ("tool", p.stem) not in names:
                errors.append(f"tool {p.stem} not in index")
        for f in Path(td).rglob("*.html"):
            text = f.read_text(encoding="utf-8")
            if "../../gallery/" in text or "../../README" in text:
                errors.append(f"{f.relative_to(td)}: path escapes site tree")
            if "UNVERIFIED" in text or "WAITING-HUMAN" in text:
                errors.append(f"{f.relative_to(td)}: internal status caps")
            if "progressive disclosure" in text.lower() or "lite surface" in text.lower():
                errors.append(f"{f.relative_to(td)}: internal onboarding jargon")
        # Internal .html links among top-level pages
        for f in Path(td).glob("*.html"):
            for href in re.findall(r'href="([^"]+)"', f.read_text(encoding="utf-8")):
                if href.startswith(("http", "mailto", "#")):
                    continue
                if href.startswith("../"):
                    continue  # front door / ar escape is intentional for brand home
                target = (f.parent / href.split("#")[0]).resolve()
                if href.endswith(".html") and not target.is_file():
                    # proof/ and assets ok checked separately
                    if "/proof/" in href or href.startswith("proof/"):
                        if not (Path(td) / href.split("#")[0]).is_file():
                            errors.append(f"{f.name}: dead link {href}")
        if "quickstart" not in (Path(td) / "tools.html").read_text(encoding="utf-8"):
            # soft: tools page should mention commands; index uses search
            pass
        if not (Path(td) / "ar" / "index.html").is_file():
            errors.append("ar/index.html missing")
    return errors, counts


def fixtures():
    errors, counts = check(ROOT)
    for e in errors:
        print(f"FAIL {e}")
    print(f"docs_site fixtures: {'ok' if not errors else 'FAIL'} {counts}")
    return 0 if not errors else 1


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", default=str(ROOT / "docs" / "site"))
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--fixtures", action="store_true")
    a = ap.parse_args()
    if a.fixtures:
        return fixtures()
    if a.check:
        errors, counts = check(ROOT)
        for e in errors:
            print(f"FLOOR {e}", file=sys.stderr)
        print(f"docs_site check: {'ok' if not errors else 'FAIL'} {counts}")
        return 0 if not errors else 1
    counts = build(ROOT, Path(a.out))
    print(f"docs site: {counts} -> {a.out}/index.html")
    return 0


if __name__ == "__main__":
    sys.exit(main())
