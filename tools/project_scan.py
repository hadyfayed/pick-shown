#!/usr/bin/env python3
"""Existing-project entry-state scan + router (own code, stdlib only).

Intake is scan-first: a project rarely starts at zero. It arrives
with design but no code, code but no content, a logo, a backend, a
stale live site, a competitor reference, a messy handover... This
tool deterministically scans a folder (or a live URL / saved page)
for partial-state signals and routes it: primary state + tags,
reuse-vs-redo per dimension, entry stage, skipped-stage candidates
(each needs evidence + human confirm; nothing auto-skips), gap
artefacts, depth default, gates, and the first artefact to make.
Skill roots already in the tree (.agents/.claude/.cursor/.grok/
.codex/.opencode/.muse skills/*/SKILL.md, skills/*/SKILL.md) are a
skills-present signal: census (tools/skill_census.py) before any
install/profile choice, never a second duplicate root (KIT-081 A9).
It never restarts, deletes, or overwrites: --write refuses to
replace an existing ENTRY-STATE.md, and scanning is read-only
(.env and secret files are noted by name only, never read).

Matrix + rationale: references/entry-states.md.
Usage:
  project_scan.py PATH [--json] [--write] [--reference]
                  [--live-url URL] [--goal TEXT]
  project_scan.py --url URL [--from-file page.html] [--json]
  project_scan.py --check PATH [--json]   detector gate mode
  project_scan.py --fixtures
Exit: 0 routed / check clean · 1 check FLOOR · 2 usage/not found
      3 --write refused (ENTRY-STATE.md already exists)
"""
import argparse, hashlib, json, os, re, subprocess, sys, tempfile
import urllib.request
from datetime import date
from pathlib import Path

SKIP_DIRS = {".git", "node_modules", "vendor", "dist", "build",
             ".next", ".nuxt", "__pycache__", ".venv", "venv",
             "target", ".kit-backup", "coverage", ".turbo"}
# Kit registers: stamped templates are not "existing assets" unless
# they carry real (non-placeholder) content.
REGISTERS = {"INTAKE.md", "ROUTING.md", "STAGES.md", "STATUS.md",
             "DESIGN.md", "COPY.md", "TONE.md", "STRATEGY.md",
             "INVENTORY.md", "OPTIONS.md", "FINDINGS.md", "STACK.md",
             "CHECKPOINT.md", "IDEA-ASSESSMENT.md", "PLACEHOLDERS.md",
             "DECISION-LOG.md", "LANGUAGE-BRIEF.md", "ENTRY-STATE.md",
             "SPEC-KERNEL.md", "MEMLOG.md", "HANDOFF.md",
             "LAUNCH-CHECKLIST.md", "LAUNCH-BRIEF.md", "RECREATE.md"}
SECRET_NAMES = re.compile(r"(^\.env($|\.)|credentials|secret|\.pem$|"
                          r"\.key$|id_rsa)", re.I)
TEXT_EXT = {".md", ".txt", ".html", ".htm", ".json", ".yaml", ".yml",
            ".toml", ".css", ".scss", ".js", ".jsx", ".ts", ".tsx",
            ".vue", ".svelte", ".py", ".rb", ".go", ".rs", ".php",
            ".java", ".kt", ".swift", ".dart", ".xml", ".svg", ".csv"}
ARABIC = re.compile(r"[\u0600-\u06FF]")
PLACEHOLDER = re.compile(r"lorem ipsum|\[PLACEHOLDER|TODO:|FIXME|"
                         r"\{\{[A-Z_]+\}\}|coming soon|placeholder", re.I)

# state -> entry stage, depth, first artefact, gap artefacts, gates,
# ordered plan, never-do. The matrix in references/entry-states.md
# mirrors this table; keep them in sync.
STATES = {
 "idea-only": ("intake", "standard", "IDEA-ASSESSMENT.md",
   ["INTAKE.md", "IDEA-ASSESSMENT.md", "ROUTING.md"],
   ["gate.py --stage intake"],
   ["Assess idea (problem/audience/offer) before any artefact",
    "Present path options; human picks; stamp project"],
   ["Do not design/build to validate an unassessed idea"]),
 "brief-content-no-design": ("copy", "standard",
   "COPY.md approval record (or TONE.md if voice undecided)",
   ["STRATEGY.md (if absent)", "IDENTITY.md", "DESIGN.md",
    "OPTIONS.md axes consultation"],
   ["copy_check.py", "gate.py --stage copy"],
   ["Audit brief/copy: facts observed vs substituted, locale parity",
    "Human approves copy in COPY.md before layout",
    "Identity axes consultation, then design options"],
   ["Do not invent missing facts to fill the brief",
    "Do not start layout on unapproved copy"]),
 "design-no-code": ("design", "standard",
   "DESIGN-AUDIT.md (screens, states, tokens extracted)",
   ["DESIGN.md", "assets/tokens.css", "COPY.md (text lifted from "
    "design, human-approved)", "component map"],
   ["gate.py --stage design", "options_check.py if options unpicked",
    "detector.py --only entry-state,design-lint"],
   ["Inventory screens/states/responsive + missing states",
    "Extract tokens/copy; label screenshot/PDF-only parts rebuild",
    "Human confirms design pick + reuse/redo, then design2code"],
   ["Do not restart design from zero without a recorded redo reason",
    "Do not transcribe screenshots as absolute-positioned code"]),
 "code-no-content": ("copy", "standard",
   "CONTENT-INVENTORY.md (every string/route, placeholder-flagged)",
   ["COPY.md EN+AR", "TONE.md", "STRATEGY.md (if absent)"],
   ["copy_check.py", "gate.py --stage copy"],
   ["Extract all user-facing strings; flag lorem/placeholder/fake data",
    "Strategy + voice, then real copy approved before restyle",
    "Wire copy, re-check routes/forms with real text lengths"],
   ["Do not polish layout around placeholder text",
    "Do not ship invented stats/testimonials to fill slots"]),
 "code-design-no-backend": ("code", "deep",
   "API-CONTRACT.md (every call the UI makes, mocked vs real)",
   ["STACK.md backend layers", "specs/<cap>/spec.md", "auth/payments "
    "decisions", "seed/demo data plan"],
   ["gate.py --stage code", "spec_check.py", "detector.py --summary"],
   ["Map UI data needs + fake-success forms; freeze contract",
    "Human picks backend stack/provider (options, not default)",
    "Build backend to contract; replace mocks one route at a time"],
   ["Do not fake form success or hardcode demo data as product",
    "Do not pick a backend stack silently"]),
 "backend-no-frontend": ("inventory", "deep",
   "API-CONTRACT.md (endpoints, auth, errors, from code/OpenAPI)",
   ["COPY.md", "DESIGN.md", "screen inventory from endpoints",
    "STACK.md frontend layers"],
   ["gate.py --stage inventory", "spec_check.py if specs exist"],
   ["Audit API surface/auth/data model; characterise with tests",
    "Derive screen inventory from endpoints + user jobs",
    "Copy -> identity axes -> design options -> frontend build"],
   ["Do not redesign the API to fit a guessed UI",
    "Do not expose admin/debug endpoints in the new frontend"]),
 "brand-only": ("strategy", "light",
   "STRATEGY.md (audience/offer; brand fit checked against it)",
   ["COPY.md", "IDENTITY.md (logo usage/colour/type record)",
    "DESIGN.md"],
   ["gate.py --stage strategy", "logo-audit via detector.py"],
   ["Verify logo master (vector? licence? variants?) + colours/type",
    "Strategy + copy; check brand still fits the offer",
    "Axes consultation reusing brand colours/type as evidence"],
   ["Do not redraw a working logo for novelty",
    "Do not treat a raster-only logo as a master (redraw vector)"]),
 "copy-en-no-ar": ("copy", "standard",
   "COPY.md Arabic section (authored, reviewer labelled)",
   ["LANGUAGE-BRIEF.md", "ar/ routes or locale files", "RTL check"],
   ["copy_check.py", "arabic_qa.py", "gate.py --stage copy"],
   ["Freeze EN copy (approved?) before translation spend",
    "Author AR (never generated image text); glossary + numerals",
    "RTL mirror pass + locale parity (hreflang/routes)"],
   ["Do not machine-translate and call it reviewed",
    "Do not ship EN-only inner pages labelled bilingual"]),
 "copy-ar-no-en": ("copy", "standard",
   "COPY.md English section (authored from AR source of truth)",
   ["LANGUAGE-BRIEF.md", "en/ routes or locale files", "LTR islands"],
   ["copy_check.py", "arabic_qa.py", "gate.py --stage copy"],
   ["Freeze AR copy (approved? reviewer?) as source of truth",
    "Author EN to match register, not word-for-word",
    "Locale parity + bidi isolation for latin tokens"],
   ["Do not demote AR to a translation of new EN copy",
    "Do not letter-space Arabic in the new EN-led layout"]),
 "live-site-stale": ("inventory", "deep",
   "INVENTORY.md from site_audit.py (observed facts + stale list)",
   ["STRATEGY.md refresh", "COPY.md refresh", "redirect map",
    "analytics/SEO baseline"],
   ["gate.py --stage inventory", "detector.py --summary"],
   ["Audit live site: pages, copy dates, forms, SEO, analytics",
    "Decide reuse vs redo per page with human; keep URLs/redirects",
    "Refresh copy/design in place or rebuild behind redirects"],
   ["Do not overwrite the live site or break URLs without redirects",
    "Do not copy stale claims/prices forward unverified"]),
 "repo-no-tests-docs": ("code", "deep",
   "CHARACTERIZATION.md (behaviour pinned before any refactor)",
   ["test suite (smoke first)", "README.md run/build/test",
    "RUNBOOK.md if operated"],
   ["gate.py --stage code", "detector.py --only entry-state,engineering"],
   ["Smoke/characterization tests around current behaviour",
    "README: install/run/test/deploy from a clean checkout",
    "Only then refactor/feature work, tests green each step"],
   ["Do not refactor untested code on taste",
    "Do not document aspirational commands that do not run"]),
 "tokens-only": ("identity", "light",
   "IDENTITY.md (tokens verified: contrast, type, licence)",
   ["DESIGN.md", "COPY.md", "component proof sheet"],
   ["gate.py --stage identity", "tokens_compile.py check"],
   ["Validate tokens (DTCG, contrast pairs, dark/RTL variants)",
    "Confirm type/colour picks with human (axes consultation)",
    "Design options built on the tokens, not beside them"],
   ["Do not fork a second token set in the design tool",
    "Do not assume tokens imply brand/copy decisions"]),
 "assets-only": ("inventory", "light",
   "ASSET-LICENCES.md (per-asset source/licence/provenance)",
   ["INVENTORY.md", "IDENTITY.md if logo among assets", "COPY.md"],
   ["free_assets.py check", "gate.py --stage inventory"],
   ["Inventory assets; licence/provenance per asset, quarantine unknowns",
    "Cull duplicates/oversized; name + organise the keepers",
    "Strategy/copy/identity, assets slotted where they earn it"],
   ["Do not ship unlicensed/stock-watermarked/AI-unknown assets",
    "Do not design around assets before strategy/copy"]),
 "prototype-only": ("design", "standard",
   "PROTOTYPE-AUDIT.md (flows, screens, what was validated)",
   ["DESIGN.md", "COPY.md (real text)", "specs/<cap>/spec.md"],
   ["gate.py --stage design", "options_check.py"],
   ["Record what the prototype proved vs faked (data/auth/forms)",
    "Rebuild as design source (FigCraft) with real copy/tokens",
    "Human picks design options; then code to spec"],
   ["Do not ship prototype code/data as product",
    "Do not mistake clickable for validated demand"]),
 "half-built-app": ("inventory", "deep",
   "TRIAGE.md (works / broken / fake / missing, per route)",
   ["FINDINGS.md rows per gap", "test smoke suite", "COPY.md gaps",
    "launch checklist delta"],
   ["gate.py --stage inventory", "detector.py --summary"],
   ["Triage every route/flow: works, broken, fake, missing",
    "Human picks finish vs cut scope; record in FINDINGS.md",
    "Finish in dependency order, tests + copy as you go"],
   ["Do not restart from zero because finishing is messier",
    "Do not add features before triage is human-confirmed"]),
 "competitor-reference": ("strategy", "standard",
   "BENCHMARK.md (observed patterns, own-brand translation)",
   ["STRATEGY.md", "COPY.md (own words)", "RECREATE.md if recreate"],
   ["gate.py --stage strategy", "recreate_check.py if recreate"],
   ["Study structure/patterns; record what to learn, not copy",
    "Own strategy/copy/identity; fictional brand for recreates",
    "Design options that differ on >=2 repetition axes"],
   ["Never reuse competitor copy, assets, logo, or trade dress",
    "Reference-only material never ships (licence fence)"]),
 "messy-handover": ("inventory", "deep",
   "HANDOVER-TRIAGE.md (quarantine list + canonical-file picks)",
   ["INVENTORY.md", "ASSET-LICENCES.md", "FINDINGS.md rows",
    "archive/ for superseded duplicates"],
   ["gate.py --stage inventory", "detector.py --only entry-state"],
   ["Quarantine: duplicates/final-final/zips listed, nothing deleted",
    "Human picks canonical version per artefact; rest to archive/",
    "Re-scan the cleaned tree; route by its real state"],
   ["Do not delete or overwrite handover files during triage",
    "Do not build on a guessed-canonical file"]),
 "complete-ish": ("launch", "standard",
   "LAUNCH-CHECKLIST.md delta (what remains before go-live)",
   ["quality gates evidence", "analytics/operate cadence"],
   ["gate.py --stage launch", "detector.py --summary"],
   ["Verify gates end-to-end; close FINDINGS.md rows",
    "Human go/no-go; launch + operate cadence"],
   ["Do not reopen settled design/copy without a finding"]),
}
# Dimension -> stage it can evidence as skipped (candidate only).
SKIP_EVIDENCE = {
 "brief": "strategy", "copy": "copy", "brand": "identity",
 "design_source": "design", "frontend": "code", "backend": "code",
 "assets": "assets", "tokens": "identity"}


def _read(p, cap=65536):
    try:
        return p.read_text(errors="ignore")[:cap]
    except OSError:
        return ""


def collect(root):
    files = []
    for dirpath, sub, names in os.walk(root):
        sub[:] = sorted(d for d in sub if d not in SKIP_DIRS)
        for n in sorted(names):
            files.append(Path(dirpath) / n)
            if len(files) >= 5000:
                return files, True
    return files, False


def _folder_tail(root, files, texts, sig, messy, reference):
    """Content/git/fingerprint signals for scan_folder."""
    # content-derived signals
    all_text = "\n".join(texts.values())
    todo = len(re.findall(r"\b(TODO|FIXME)\b", all_text))
    placeholders = len(PLACEHOLDER.findall(all_text))
    years = [int(y) for y in re.findall(
        r"(?:©|copyright)\s*(?:\d{4}\s*[-–]\s*)?(\d{4})", all_text, re.I)]
    stale = []
    if years and max(years) < date.today().year - 1:
        stale.append(f"copyright year {max(years)}")
    if re.search(r"lorem ipsum", all_text, re.I):
        stale.append("lorem ipsum in tree")
    if (root / "index.html").exists() and sig.get("live"):
        sig.setdefault("live", []).append("index.html")
    # duplicate basenames = handover smell
    from collections import Counter
    dup = [n for n, c in Counter(p.name.lower() for p in files).items()
           if c >= 3 and n not in ("index.html", "readme.md",
                                   "__init__.py", "index.ts", "index.js")]
    if dup:
        messy.append(f"basename x>=3: {', '.join(sorted(dup)[:5])}")
    if reference:
        sig.setdefault("reference", []).append("(declared --reference)")
    git = {}
    if (root / ".git").exists():
        for key, cmd in (("last_commit", ["log", "-1", "--format=%cs"]),
                         ("dirty", ["status", "--porcelain"])):
            try:
                r = subprocess.run(["git", "-C", str(root)] + cmd,
                                   capture_output=True, text=True,
                                   timeout=10)
                if r.returncode == 0:
                    git[key] = (len(r.stdout.splitlines())
                                if key == "dirty"
                                else r.stdout.strip())
            except (OSError, subprocess.TimeoutExpired):
                pass
        if git.get("last_commit"):
            try:
                age = (date.today() - date.fromisoformat(
                    git["last_commit"])).days
                if age > 365:
                    stale.append(f"last commit {git['last_commit']} "
                                 f"({age}d ago)")
            except ValueError:
                pass
    fp = hashlib.sha256("\n".join(
        f"{p.relative_to(root)}:{p.stat().st_size}" for p in files
        if p.name != "ENTRY-STATE.md").encode()).hexdigest()[:16]
    return {"todo": todo, "placeholders": placeholders,
            "stale": stale, "git": git, "fingerprint": fp,
            "copy_approved": bool(re.search(
                r"(?im)^\s*(?:[-*]\s*)?copy-approved:\s*\S+\s+"
                r"\d{4}-\d{2}-\d{2}", all_text))}


def scan_folder(root, reference=False):
    root = Path(root)
    files, capped = collect(root)
    sig = {}          # dimension -> [relpaths]
    notes, messy, licence = [], [], []
    def add(dim, rel):
        sig.setdefault(dim, [])
        if rel not in sig[dim]:
            sig[dim].append(rel)
    texts = {}
    for p in files:
        rel = str(p.relative_to(root))
        low, name, ext = rel.lower(), p.name.lower(), p.suffix.lower()
        parts = set(Path(low).parts)
        if SECRET_NAMES.search(p.name):
            notes.append(f"secret-shaped file present (name only, "
                         f"never read): {rel}")
            continue
        if name in ("license", "license.md", "license.txt", "notice",
                    "asset-licences.md", "licenses.md"):
            add("licence_record", rel)
        if ext in (".zip", ".rar", ".7z"):
            messy.append(f"archive in tree: {rel}")
        if re.search(r"final[-_ ]?final|\(\d+\)|[-_ ]copy\b|"
                     r"untitled|new folder|handover|backup|[-_/]old[-_/]",
                     low):
            messy.append(f"duplicate/unnamed artefact: {rel}")
        is_register = p.name in REGISTERS and len(Path(rel).parts) == 1
        text = ""
        if ext in TEXT_EXT and p.stat().st_size <= 262144:
            text = _read(p)
            texts[rel] = text
        if is_register and (not text or PLACEHOLDER.search(text)
                            and "{{" in text):
            continue  # stamped template, not an existing asset
        # --- dimensions ---
        if re.search(r"(^|/)(\.(agents|claude|cursor|grok|codex|"
                     r"opencode|muse)/skills|skills)/[^/]+/SKILL\.md$",
                     rel):
            add("skills_present", rel)
        if name == "skill-census.json":
            add("skill_census", rel)
        if ext in (".fig", ".figcraft", ".sketch", ".xd"):
            add("design_source", rel)
        if ext in (".psd", ".ai", ".indd"):
            add("design_source", rel); notes.append(
                f"print/design source needs conversion audit: {rel}")
        if re.search(r"figma\.com/(design|file)/", text) or \
           "figcraft" in low and ext == ".md":
            add("design_source", rel)
        if ext == ".pdf" and parts & {"design", "designs", "mockups",
                                      "brand"} or \
           ext == ".pdf" and re.search(r"design|mockup|brand|guideline",
                                       name):
            add("design_pdf", rel)
        if ext in (".png", ".jpg", ".jpeg", ".webp") and (
                parts & {"screens", "screenshots", "mockups", "design",
                         "designs", "wireframes"} or
                re.search(r"screen|mockup|wireframe", name)):
            add("design_screenshot", rel)
        if re.search(r"prototype|clickable", low) or \
           "figma.com/proto" in text or "framer" in text and \
           "prototype" in text.lower():
            add("prototype", rel)
        if re.search(r"(^|[/_-])(logo|brand|identity|wordmark|"
                     r"favicon)([/_.-]|$)", low) and ext in (
                ".svg", ".png", ".jpg", ".pdf", ".ai", ".eps", ".md"):
            add("brand", rel)
        if name in ("identity.md", "brand.md", "brand-guidelines.md"):
            add("brand", rel)
        if re.search(r"tokens?\.(json|css|scss|yaml|yml)$", name) or \
           name.endswith(".tokens.json") or "design-tokens" in low:
            add("tokens", rel)
        if name in ("brief.md", "brief.txt", "prd.md",
                    "requirements.md") or parts & {"brief", "briefs"}:
            add("brief", rel)
        if name == "idea.md" or parts & {"ideas"}:
            add("idea", rel)
        if name in ("copy.md", "content.md", "copy.txt") or \
           parts & {"content", "copy", "locales", "i18n"} and ext in (
                ".md", ".txt", ".json", ".yaml", ".yml", ".docx"):
            add("copy", rel)
        if ext == ".docx":
            add("copy", rel)
        # locale signals
        if re.search(r"(^|[/_.-])(ar|arabic)([/_.-]|$)", low) or \
           (text and len(ARABIC.findall(text)) > 40):
            add("copy_ar", rel)
        if re.search(r"(^|[/_.-])(en|english)([/_.-]|$)", low) or \
           'lang="en"' in text or "lang='en'" in text:
            add("copy_en", rel)
        if text and name in ("copy.md", "content.md") and \
           len(re.findall(r"[A-Za-z]{3,}", text)) > 2:
            add("copy_en", rel)
        # code
        if ext in (".tsx", ".jsx", ".vue", ".svelte") or \
           ext == ".html" and "prototype" not in low:
            add("frontend", rel)
        if ext in (".css", ".scss") and "tokens" not in name:
            add("frontend", rel)
        if parts & {"api", "server", "backend", "routes",
                    "controllers", "migrations"} and ext in TEXT_EXT:
            add("backend", rel)
        if name in ("openapi.yaml", "openapi.yml", "openapi.json",
                    "swagger.yaml", "swagger.json") or \
           name == "schema.prisma":
            add("backend", rel)
        if re.search(r"FastAPI|Flask\(|django|express\(\)|"
                     r"@nestjs|axum|actix|gin\.Default|laravel", text):
            add("backend", rel)
        if name == "package.json" and text:
            try:
                deps = {**json.loads(text).get("dependencies", {}),
                        **json.loads(text).get("devDependencies", {})}
            except (ValueError, AttributeError):
                deps = {}
            if deps.keys() & {"react", "next", "vue", "nuxt", "svelte",
                              "@angular/core", "astro"}:
                add("frontend", rel)
            if deps.keys() & {"express", "fastify", "@nestjs/core",
                              "koa", "hono"}:
                add("backend", rel)
            if deps.keys() & {"vitest", "jest", "@playwright/test",
                              "cypress"}:
                add("tests", rel)
        if parts & {"tests", "test", "__tests__", "spec", "e2e"} or \
           re.search(r"\.(test|spec)\.[a-z]+$", name) or \
           name.startswith("test_") and ext == ".py":
            add("tests", rel)
        if name in ("readme.md", "contributing.md", "runbook.md") or \
           parts & {"docs"} and ext == ".md":
            add("docs", rel)
        if ext in (".png", ".jpg", ".jpeg", ".webp", ".gif", ".mp4",
                   ".webm", ".woff", ".woff2", ".ttf", ".otf") and \
           not sig.get("brand") or ext in (".woff", ".woff2", ".ttf",
                                           ".otf", ".mp4", ".webm"):
            if rel not in sig.get("design_screenshot", []) and \
               rel not in sig.get("brand", []):
                add("assets", rel)
        if parts & {"competitor", "competitors", "reference",
                    "references-board", "inspiration", "benchmark"}:
            add("reference", rel)
        if name in ("cname", "vercel.json", "netlify.toml",
                    "_redirects") or name == "sitemap.xml":
            add("live", rel)
        if re.search(r"unsplash|pexels|shutterstock|getty|istock",
                     low):
            licence.append(f"stock-shaped asset, licence unproven: {rel}")
        if ext in (".woff", ".woff2", ".ttf", ".otf"):
            licence.append(f"font file, licence to record: {rel}")
    tail = _folder_tail(root, files, texts, sig, messy, reference)
    return {"source": f"folder:{root}", "files": len(files),
            "capped": capped, "signals": sig, "notes": notes,
            "messy": messy, "licence_flags": licence, **tail}



def scan_url(url, from_file=None):
    if from_file:
        html = _read(Path(from_file), 262144)
        src = f"saved-page:{from_file} (for {url})"
    else:
        req = urllib.request.Request(
            url, headers={"User-Agent": "kit-project-scan/0.1"})
        html = urllib.request.urlopen(req, timeout=20).read(
            262144).decode("utf-8", "replace")
        src = f"url:{url}"
    sig = {"live": [url]}
    lang = re.search(r'<html[^>]+lang=["\']([a-z-]+)', html, re.I)
    if lang:
        sig["copy_ar" if lang.group(1).startswith("ar")
            else "copy_en"] = [f'lang="{lang.group(1)}"']
    if len(ARABIC.findall(html)) > 40:
        sig["copy_ar"] = sig.get("copy_ar", []) + ["Arabic text"]
    imgs = re.findall(r"<img[^>]+src=[\"']([^\"']+)", html)
    if imgs:
        sig["assets"] = imgs[:10]
    if re.search(r"logo", html, re.I):
        sig["brand"] = ["logo reference in markup (unverified master)"]
    stale = []
    years = [int(y) for y in re.findall(
        r"(?:©|copyright)\s*(?:\d{4}\s*[-–]\s*)?(\d{4})", html, re.I)]
    if years and max(years) < date.today().year - 1:
        stale.append(f"copyright year {max(years)}")
    if re.search(r"lorem ipsum|coming soon", html, re.I):
        stale.append("lorem/coming-soon on live page")
    title = re.search(r"<title>([^<]*)</title>", html, re.I)
    return {"source": src, "files": 1, "capped": False, "signals": sig,
            "notes": [f"title: {title.group(1).strip() if title else '?'}",
                      "no JS execution: rendered state UNVERIFIED; "
                      "run site_audit.py + browser check at inventory"],
            "messy": [], "licence_flags": [], "todo": 0,
            "placeholders": len(PLACEHOLDER.findall(html)),
            "stale": stale, "git": {}, "copy_approved": False,
            "fingerprint": hashlib.sha256(
                html.encode()).hexdigest()[:16]}


def route(scan):
    s = scan["signals"]
    has = lambda d: bool(s.get(d))
    design = has("design_source") or has("design_pdf") or \
        has("design_screenshot")
    content = has("copy") or has("brief")
    own = design or has("frontend") or has("backend") or content
    tags = []
    if has("skills_present"):
        tags.append("skills-present")
    if has("reference"):
        tags.append("competitor-reference")
    if len(scan["messy"]) >= 2:
        tags.append("messy-handover")
    if has("live") and scan["stale"]:
        tags.append("live-site-stale")
    if has("copy_en") and not has("copy_ar") and content:
        tags.append("copy-en-no-ar")
    if has("copy_ar") and not has("copy_en") and content:
        tags.append("copy-ar-no-en")
    if (has("frontend") or has("backend")) and \
       not has("tests") and not has("docs"):
        tags.append("repo-no-tests-docs")
    if design and not has("frontend"):
        tags.append("design-no-code")
    if has("frontend") and not content:
        tags.append("code-no-content")
    if has("backend") and not has("frontend"):
        tags.append("backend-no-frontend")
    # primary: most-blocking / most-specific first
    if has("reference") and not own:
        primary = "competitor-reference"
    elif len(scan["messy"]) >= 3 and own:
        primary = "messy-handover"
    elif has("live") and scan["stale"]:
        primary = "live-site-stale"
    elif has("backend") and not has("frontend") and not design:
        primary = "backend-no-frontend"
    elif has("frontend") and has("backend") and \
            (scan["todo"] >= 3 or scan["placeholders"] >= 3):
        primary = "half-built-app"
    elif content and (design or has("frontend")) and \
            "copy-en-no-ar" in tags:
        primary = "copy-en-no-ar"
    elif content and (design or has("frontend")) and \
            "copy-ar-no-en" in tags:
        primary = "copy-ar-no-en"
    elif design and has("frontend") and not has("backend"):
        primary = "code-design-no-backend"
    elif design and not has("frontend"):
        primary = "design-no-code"
    elif has("prototype") and not has("frontend"):
        primary = "prototype-only"
    elif has("frontend") and not content:
        primary = "code-no-content"
    elif content and not design and not has("frontend"):
        primary = "brief-content-no-design"
    elif has("frontend") and not has("tests") and not has("docs"):
        primary = "repo-no-tests-docs"
    elif has("tokens") and not own:
        primary = "tokens-only"
    elif has("brand") and not own and not has("assets"):
        primary = "brand-only"
    elif has("assets") and not own:
        primary = "assets-only"
    elif has("brand") and not own:
        primary = "brand-only"
    elif own or has("live"):
        primary = "complete-ish"
    else:
        primary = "idea-only"
    if primary not in tags:
        tags.insert(0, primary)
    entry, depth, first, gaps, gates, plan, never = STATES[primary]
    gaps = list(gaps)
    if has("skills_present") and not has("skill_census"):
        gaps.insert(0, "SKILL-CENSUS.json via tools/skill_census.py "
                       "<project> --stage <stage> --write (existing "
                       "skill roots found — census before install/"
                       "profile choice; use-existing, pull delta only)")
    if not content or primary in ("idea-only", "code-no-content"):
        # Thin/no content: upscale, never empty-facts (brief-upscale.md)
        gaps.insert(0, "BRIEF-UPSCALED.md via tools/brief_upscale.py "
                       "(labelled assumptions, draft copy EN+AR)")
    if primary == "brief-content-no-design" and scan["copy_approved"]:
        entry, first = "identity", \
            "OPTIONS.md axes consultation (copy already approved)"
    # depth escalation: risk signals deepen, never lighten silently
    if depth == "light" and (scan["licence_flags"] or scan["messy"]):
        depth = "standard"
    if "repo-no-tests-docs" in tags and has("frontend") and \
            primary not in ("repo-no-tests-docs",):
        depth = "deep" if depth == "standard" else depth
    # reuse vs redo per dimension
    reuse = {}
    def verdict(dim, v, why):
        if has(dim):
            reuse[dim] = {"verdict": v, "why": why,
                          "evidence": s[dim][:5]}
    verdict("skills_present", "reuse-with-audit",
            "existing skill roots: census first (use-existing/"
            "pull-delta, duplicate-root check) before install or "
            "profile choice; never add a second copy blind")
    verdict("reference", "reference-only",
            "study patterns; never reuse copy/assets/trade dress")
    verdict("design_source", "reuse-with-audit",
            "source exists; audit screens/states before code")
    verdict("design_screenshot", "redo-as-source",
            "screenshots are a spec, not a source: rebuild in FigCraft")
    verdict("design_pdf", "redo-as-source",
            "PDF is a spec, not a source: rebuild in FigCraft")
    verdict("prototype", "reuse-with-audit",
            "keep validated flows; prototype code/data never ships")
    verdict("brand", "reuse-with-audit",
            "verify vector master + licence; raster-only = redraw")
    verdict("tokens", "reuse-with-audit",
            "validate contrast/type/licence, then single source")
    verdict("copy", "reuse-with-audit" if not scan["copy_approved"]
            else "reuse",
            "approved copy is truth" if scan["copy_approved"]
            else "facts/voice/locale audit + human approval first")
    verdict("brief", "reuse-with-audit", "observed vs substituted split")
    verdict("frontend", "reuse-with-audit" if not has("tests")
            else "reuse",
            "no tests: characterization first" if not has("tests")
            else "tests present; keep green")
    verdict("backend", "reuse-with-audit" if not has("tests")
            else "reuse",
            "contract + auth audit before frontend" if not has("tests")
            else "tests present; contract still recorded")
    verdict("assets", "reuse-with-audit" if scan["licence_flags"]
            or not has("licence_record") else "reuse",
            "per-asset licence/provenance before shipping")
    if has("live"):
        reuse["live"] = {"verdict": "reuse-with-audit",
                         "why": "keep URLs/SEO equity; stale claims "
                                "re-verified, redirects mapped",
                         "evidence": s["live"][:5]}
    # skipped-stage candidates: evidence required, human confirms
    skipped = []
    for dim, stage in SKIP_EVIDENCE.items():
        if not has(dim):
            continue
        if dim == "copy" and not scan["copy_approved"]:
            continue
        if dim == "design_source" and primary == "design-no-code":
            continue  # audit is the entry work, not a skip
        if dim in ("frontend", "backend") and not has("tests"):
            continue
        if dim == "assets" and not has("licence_record"):
            continue
        if dim == "brand" and not any(
                e.lower().endswith(".svg") for e in s["brand"]):
            continue  # raster logo does not skip identity
        if any(sk["stage"] == stage for sk in skipped):
            continue
        skipped.append({"stage": stage, "evidence": s[dim][:3],
                        "status": "candidate — human confirm required, "
                                  "never auto-skipped"})
    return {"state": primary, "tags": tags, "entry_stage": entry,
            "depth": depth, "first_artefact": first, "gap_artefacts": gaps,
            "gates": gates, "plan": plan, "never": never,
            "reuse": reuse, "skipped_candidates": skipped}


def render(scan, r, goal=""):
    lines = [f"# ENTRY-STATE — {Path(scan['source'].split(':',1)[-1]).name or scan['source']}",
             "",
             f"state: {r['state']}",
             f"tags: {', '.join(r['tags'])}",
             f"entry-stage: {r['entry_stage']}",
             f"depth: {r['depth']} (default; human may override here)",
             f"first-artefact: {r['first_artefact']}",
             f"scan-source: {scan['source']}",
             f"scan-date: {date.today().isoformat()}",
             f"fingerprint: {scan['fingerprint']}",
             "human-confirm: waiting-human: confirm reuse/redo + "
             "skipped-stage candidates + depth before build",
             ]
    if goal:
        lines.append(f"goal: {goal}")
    lines += ["", "Scan-first intake (references/entry-states.md): "
              "existing work is reused or redone for a recorded "
              "reason, never restarted/overwritten by default.",
              "", "## Signals (observed)"]
    if scan["signals"]:
        for dim in sorted(scan["signals"]):
            ev = scan["signals"][dim]
            lines.append(f"- {dim}: {len(ev)} — "
                         f"{', '.join(ev[:5])}")
    else:
        lines.append("- none: no existing-asset signals found")
    for n in scan["notes"]:
        lines.append(f"- note: {n}")
    if scan["stale"]:
        lines.append(f"- stale: {'; '.join(scan['stale'])}")
    if scan["messy"]:
        lines.append(f"- messy: {'; '.join(scan['messy'][:6])}")
    lines.append(f"- todo/fixme: {scan['todo']} · placeholder "
                 f"signals: {scan['placeholders']} · files scanned: "
                 f"{scan['files']}" + (" (capped)" if scan["capped"]
                                       else ""))
    lines += ["", "## Reuse vs redo (human confirms)"]
    if r["reuse"]:
        for dim, v in r["reuse"].items():
            lines.append(f"- {dim}: **{v['verdict']}** — {v['why']} "
                         f"[{', '.join(v['evidence'])}]")
    else:
        lines.append("- nothing to reuse yet")
    lines += ["", "## Skipped-stage candidates (evidence; none auto-skipped)"]
    if r["skipped_candidates"]:
        for sk in r["skipped_candidates"]:
            lines.append(f"- {sk['stage']}: {sk['status']} "
                         f"[{', '.join(sk['evidence'])}]")
    else:
        lines.append("- none: every stage runs or is waived in "
                     "STAGES.md with reason")
    lines += ["", "## Gap artefacts"] + \
        [f"- {g}" for g in r["gap_artefacts"]]
    lines += ["", "## Plan (ordered)"] + \
        [f"{i}. {p}" for i, p in enumerate(r["plan"], 1)]
    lines += ["", "## Gates"] + [f"- {g}" for g in r["gates"]] + \
        ["- detector.py . --only entry-state --summary"]
    lines += ["", "## Licence / provenance"]
    if scan["licence_flags"]:
        lines += [f"- {f}" for f in scan["licence_flags"]]
    lines.append("- Record per-asset source/licence in "
                 "ASSET-LICENCES.md; unknown provenance = quarantine, "
                 "never ship. Reference/competitor material is "
                 "reference-only. Fonts/stock/AI-generated assets "
                 "need licence + model recorded before shipping.")
    lines += ["", "## Never"] + [f"- {n}" for n in r["never"]] + \
        ["- Never delete/overwrite existing artefacts during intake; "
         "superseded work moves to archive/ with human confirm."]
    return "\n".join(lines) + "\n"


def check(root):
    """Detector gate: existing assets without a valid ENTRY-STATE.md
    floor. Returns [{severity, message, file}]."""
    root = Path(root)
    scan = scan_folder(root)
    existing = {d: v for d, v in scan["signals"].items()
                if d not in ("licence_record", "docs", "tests",
                             "idea", "copy_en", "copy_ar")}
    entry = root / "ENTRY-STATE.md"
    if not existing:
        return []
    if not entry.exists():
        dims = ", ".join(sorted(existing))
        return [{"severity": "FLOOR",
                 "message": f"existing assets ({dims}) but no "
                            f"ENTRY-STATE.md scan: run tools/"
                            f"project_scan.py {root} --write first; "
                            f"intake is scan-first, never restart/"
                            f"overwrite",
                 "file": str(root)}]
    text = _read(entry)
    out = []
    for field in ("state", "entry-stage", "first-artefact",
                  "scan-source", "fingerprint", "human-confirm"):
        if not re.search(rf"(?im)^{field}:\s*\S", text):
            out.append({"severity": "FLOOR",
                        "message": f"ENTRY-STATE.md missing {field}: "
                                   f"field (templates/ENTRY-STATE.md)",
                        "file": str(entry)})
    m = re.search(r"(?im)^state:\s*([a-z-]+)", text)
    if m and m.group(1) not in STATES:
        out.append({"severity": "FLOOR",
                    "message": f"ENTRY-STATE.md state {m.group(1)!r} "
                               f"not in entry-state matrix",
                    "file": str(entry)})
    if "## Reuse vs redo" not in text or \
       "## Licence / provenance" not in text:
        out.append({"severity": "FLOOR",
                    "message": "ENTRY-STATE.md missing reuse/redo or "
                               "licence/provenance section",
                    "file": str(entry)})
    if re.search(r"\{\{[A-Z_]+\}\}|\[PLACEHOLDER", text):
        out.append({"severity": "FLOOR",
                    "message": "ENTRY-STATE.md carries template "
                               "placeholders; run project_scan.py",
                    "file": str(entry)})
    fp = re.search(r"(?im)^fingerprint:\s*([0-9a-f]{16})", text)
    if fp and fp.group(1) != scan["fingerprint"] and not out:
        out.append({"severity": "REFLEX",
                    "message": "tree changed since ENTRY-STATE scan "
                               "(fingerprint drift): re-scan before "
                               "relying on reuse/redo verdicts",
                    "file": str(entry)})
    return out


def _mk(root, files):
    for rel, body in files.items():
        p = root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(body)


def fixtures():
    cases = []
    samples = {
     "design-no-code": ({"design/home.figcraft": "{}",
        "design/screens/home.png": "png", "brand/logo.svg": "<svg/>",
        "tokens/tokens.json": "{}", "COPY.md":
        "# Copy\nReal headline here.\n\n## العربية\nعنوان حقيقي هنا "
        "مع نص عربي كاف للاختبار والتحقق من الإشارة اللغوية.\n"},
        "design-no-code", "design"),
     "code-no-content": ({"index.html": '<html lang="en"><body>'
        "<h1>Lorem ipsum</h1></body></html>", "src/app.tsx":
        "export const A=1", "package.json":
        '{"dependencies":{"react":"1"}}'},
        "code-no-content", "copy"),
     "content-no-design": ({"COPY.md":
        "# Copy\ncopy-approved: Layla 2026-12-01\nReal EN copy.\n\n"
        "## العربية\nنص عربي حقيقي مع كلمات كافية لإثبات وجود "
        "المحتوى العربي في هذا المشروع التجريبي الصغير.\n",
        "brief.md": "# Brief\nAudience and offer, observed."},
        "brief-content-no-design", "identity"),
     "brand-only": ({"brand/logo.svg": "<svg><title>x</title></svg>",
        "brand/colours.md": "# Colours\nNavy #123456"},
        "brand-only", "strategy"),
     "backend-only": ({"api/main.py": "from fastapi import FastAPI\n"
        "app=FastAPI()", "api/openapi.yaml": "openapi: 3.0.0",
        "README.md": "# API\nRun it."},
        "backend-no-frontend", "inventory"),
     "stale-site": ({"index.html": '<html lang="en"><body>'
        "<h1>Old</h1><p>© 2019 Old Co</p><p>Lorem ipsum</p>"
        "</body></html>", "CNAME": "old.example",
        "sitemap.xml": "<urlset/>"},
        "live-site-stale", "inventory"),
     "idea": ({"idea.md": "# Idea\nA tool for X."},
        "idea-only", "intake"),
     "tokens": ({"tokens/tokens.json": '{"color":{}}'},
        "tokens-only", "identity"),
     "assets": ({"assets/hero.jpg": "jpg", "assets/team.png": "png"},
        "assets-only", "inventory"),
     "prototype": ({"prototype/flow.md": "# Prototype\n"
        "figma.com/proto/abc clickable"},
        "prototype-only", "design"),
     "competitor": ({"competitor/home.png": "png",
        "competitor/notes.md": "# Rival\nObserved patterns."},
        "competitor-reference", "strategy"),
     "half-built": ({"index.html": '<html lang="en"><body>Hi'
        "</body></html>", "api/main.py":
        "from fastapi import FastAPI\n# TODO a\n# TODO b\n# TODO c",
        "COPY.md": "# Copy\nReal words here for the app screens.\n"},
        "half-built-app", "inventory"),
     "messy": ({"final-final/home.fig": "x", "home (1).fig": "x",
        "untitled/logo.svg": "<svg/>", "handover.zip": "zip",
        "index.html": "<html><body>x</body></html>"},
        "messy-handover", "inventory"),
     "en-no-ar": ({"COPY.md": "# Copy\nReal English copy only.\n",
        "design/home.figcraft": "{}"},
        "copy-en-no-ar", "copy"),
     "code-design-no-backend": ({"design/home.figcraft": "{}",
        "index.html": '<html lang="en"><body>Real headline, real '
        "offer, real proof.</body></html>",
        "COPY.md": "# Copy\nReal EN.\n\n## العربية\nنص عربي حقيقي "
        "طويل بما يكفي لإثبات الإشارة في هذا الاختبار الصغير.\n",
        "tests/app.test.ts": "test('x',()=>{})"},
        "code-design-no-backend", "code"),
    }
    with tempfile.TemporaryDirectory() as td:
        for name, (files, want_state, want_entry) in samples.items():
            root = Path(td) / name
            _mk(root, files)
            scan, r = scan_folder(root), None
            r = route(scan)
            ok = r["state"] == want_state and \
                r["entry_stage"] == want_entry and \
                bool(r["first_artefact"]) and bool(r["plan"])
            cases.append((f"{name} -> {want_state}/{want_entry} "
                          f"first={r['first_artefact'][:40]}", ok))
            if name in ("design-no-code", "stale-site"):
                bad = check(root)
                cases.append((f"{name} check floors without "
                              f"ENTRY-STATE", bool(bad) and
                              bad[0]["severity"] == "FLOOR"))
                (root / "ENTRY-STATE.md").write_text(
                    render(scan, r))
                cases.append((f"{name} check clean after scan write",
                              check(root) == []))
        # skills-present: own skill roots -> census before install
        root = Path(td) / "skills-present"
        _mk(root, {".claude/skills/copywriting-voice/SKILL.md":
                   "---\nname: copywriting-voice\n---\nbody\n",
                   ".agents/skills/copywriting-voice/SKILL.md":
                   "---\nname: copywriting-voice\n---\nbody\n",
                   "idea.md": "# Idea\nA tool."})
        scan = scan_folder(root)
        r = route(scan)
        cases.append(("skills-present roots signalled + tagged",
                      len(scan["signals"].get("skills_present", [])) == 2
                      and "skills-present" in r["tags"]))
        cases.append(("skills-present -> census gap + reuse verdict",
                      any("SKILL-CENSUS" in g
                          for g in r["gap_artefacts"])
                      and r["reuse"].get("skills_present", {})
                      .get("verdict") == "reuse-with-audit"
                      and "skills_present" in render(scan, r)))
        # competitor never reuse
        root = Path(td) / "competitor"
        r = route(scan_folder(root))
        cases.append(("competitor reference-only verdict",
                      r["reuse"].get("reference", {}).get("verdict")
                      == "reference-only"))
        # overwrite refusal via CLI
        root = Path(td) / "design-no-code"
        rc = subprocess.run([sys.executable, __file__, str(root),
                             "--write"], capture_output=True,
                            text=True).returncode
        cases.append(("--write refuses overwrite (exit 3)", rc == 3))
        # URL from saved page: stale live site, offline
        page = Path(td) / "page.html"
        page.write_text('<html lang="en"><head><title>Old</title>'
                        "</head><body>© 2018 X Lorem ipsum"
                        "</body></html>")
        r = route(scan_url("https://old.example",
                           from_file=str(page)))
        cases.append(("url saved-page -> live-site-stale",
                      r["state"] == "live-site-stale"))
        # committed sample projects match manifest
        manifest = Path(__file__).parent / "fixtures" / \
            "entry-states" / "expected.json"
        if manifest.exists():
            exp = json.loads(manifest.read_text())
            for name, want in sorted(exp.items()):
                root = manifest.parent / name
                r = route(scan_folder(root))
                cases.append((
                    f"committed sample {name} -> {want['state']}",
                    r["state"] == want["state"] and
                    r["entry_stage"] == want["entry_stage"] and
                    want["first_artefact_contains"] in
                    r["first_artefact"]))
        else:
            cases.append(("committed samples manifest present", False))
    ok = True
    for name, passed in cases:
        print(f"{'ok  ' if passed else 'FAIL'} {name}")
        ok = ok and passed
    print(f"project_scan fixtures: "
          f"{sum(p for _, p in cases)}/{len(cases)}")
    return 0 if ok else 1


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("path", nargs="?", help="project folder to scan")
    ap.add_argument("--url", help="live site URL to scan")
    ap.add_argument("--from-file", help="saved HTML for --url (offline)")
    ap.add_argument("--reference", action="store_true",
                    help="declare input competitor/reference material")
    ap.add_argument("--goal", default="", help="human goal, recorded")
    ap.add_argument("--write", action="store_true",
                    help="write ENTRY-STATE.md into PATH (refuses "
                         "overwrite)")
    ap.add_argument("--check", action="store_true",
                    help="detector gate mode for PATH")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--fixtures", action="store_true")
    a = ap.parse_args(argv[1:])
    if a.fixtures:
        return fixtures()
    if a.check:
        if not a.path or not Path(a.path).is_dir():
            print("project_scan: --check needs a folder",
                  file=sys.stderr)
            return 2
        out = check(a.path)
        print(json.dumps(out, ensure_ascii=False) if a.json else
              "\n".join(f"{e['severity']}: {e['message']}"
                        for e in out) or "ok: entry-state gate clean")
        return 1 if any(e["severity"] == "FLOOR" for e in out) else 0
    if a.url:
        scan = scan_url(a.url, a.from_file)
        if a.reference:
            scan["signals"].setdefault("reference", []).append(
                "(declared --reference)")
    elif a.path and Path(a.path).is_dir():
        scan = scan_folder(a.path, reference=a.reference)
    else:
        ap.print_help()
        return 2
    r = route(scan)
    if a.write:
        if not a.path:
            print("project_scan: --write needs a folder path",
                  file=sys.stderr)
            return 2
        dest = Path(a.path) / "ENTRY-STATE.md"
        if dest.exists():
            print(f"project_scan: refusing to overwrite {dest}; "
                  f"human confirms archive/merge first, or scan to "
                  f"stdout and diff", file=sys.stderr)
            return 3
        dest.write_text(render(scan, r, a.goal))
        print(f"wrote {dest}: state={r['state']} "
              f"entry={r['entry_stage']} depth={r['depth']} "
              f"first={r['first_artefact']}")
        return 0
    if a.json:
        print(json.dumps({"scan": scan, "route": r},
                         ensure_ascii=False, indent=1))
    else:
        print(render(scan, r, a.goal))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
