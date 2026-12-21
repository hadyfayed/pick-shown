#!/usr/bin/env python3
"""Layout/component planner + text-everywhere checker.

Failure (hady 2026-12-21): kit outputs were text everywhere — the
3 brief-upscale proof sites were the same skeleton (h1 + 4 text
sections, 15-17 list items, 2 class attrs, 0 media/diagram/table),
scaffold home had 0 sections. Copy was fixed; layout was not.

Rule: every marketing page is planned section -> distinct
component before build. No two adjacent same component, max 40%
text-only sections, >=4 component types, >=1 media/diagram and
>=1 interactive element. Components carry copy budgets so copy
cannot refill the page with paragraphs.

Usage:
  layout_plan.py components [--json]
  layout_plan.py plan --category studio [--sections a,b,c] [--json]
  layout_plan.py audit PATH... [--json]
  layout_plan.py check PATH... [--json]   # detector gate
  layout_plan.py --fixtures
Stdlib only. Reference: references/layout-components.md
"""
import json, re, sys
from pathlib import Path

# name: when, content shape, copy budget (words), slop risk,
# media (visual/diagram), interactive
COMPONENTS = {
 "hero-split":    ("claim + evidence side by side", "h1<=9w, sub<=24w, CTA, evidence panel", 45, "generic split with stock photo", True, False),
 "hero-media":    ("product/place is the argument", "h1, sub, CTA, real media/diagram", 40, "stock hero image", True, False),
 "hero-diagram":  ("workflow/system is the argument", "h1, sub, CTA, own SVG diagram", 40, "fake dashboard mock", True, False),
 "hero-type":     ("voice/identity-led, no honest media yet", "h1<=7w, sub, CTA, type scale does work", 35, "empty minimalism", False, False),
 "nav":           ("every page", "brand, <=6 links, one CTA, lang switch", 12, "mega-menu theatre", False, True),
 "feature-rows":  ("unequal features, each needs a visual", "alternating row: title<=6w, <=30w, visual", 90, "identical 3-card grid in disguise", True, False),
 "process-timeline": ("ordered steps with durations", "3-6 steps: label, <=14w, duration slot", 70, "numbered circles, no durations", False, False),
 "comparison-table": ("buyer compares options/shapes", "table: rows=decision criteria, cols=options", 80, "invented competitor claims", False, False),
 "pricing":       ("price shape known or placeholder-labelled", "tiers or table + toggle if real", 70, "fake prices/ratings", False, True),
 "faq":           ("objections with short answers", "details/summary, answer<=45w", 160, "SEO filler questions", False, True),
 "stats-band":    ("real, dated, sourced numbers only", "2-4 stats + source/date or placeholder label", 30, "invented metrics = floor", False, False),
 "proof-strip":   ("real clients/logos only", "named logos + permission; else omit", 10, "fake logo wall = floor", True, False),
 "gallery-grid":  ("work/products/places to judge visually", "figures + captions<=8w, alt text", 50, "stock-photo grid", True, False),
 "product-cards": ("catalogue items with price slot", "card: media, name, price slot, action", 60, "identical cards, fake ratings", True, True),
 "menu-list":     ("menu/services with prices slot", "grouped list rows: name, <=10w, price slot", 90, "wall of items, no grouping", False, False),
 "booking-form":  ("book/contact/lead is the conversion", "labelled fields, status region, honest endpoint", 40, "fake success, form theatre", False, True),
 "dashboard-preview": ("real product state shape", "labelled sample data, real fields/states", 50, "fake dashboard = slop floor", True, False),
 "map-contact":   ("visit/call decision", "address/hours slots, map or directions link", 40, "embedded map tracking", True, True),
 "testimonial":   ("real named quote only", "quote<=35w, name, role, date; else omit", 45, "invented testimonial = floor", False, False),
 "cta-band":      ("one next step, restated", "line<=10w + CTA + risk reducer", 25, "gradient band + hype", False, True),
 "footer":        ("every page", "sitemap groups, legal slots, lang", 40, "link dump", False, False),
 "table":         ("structured facts", "caption, th scope, <=6 cols", 90, "table for layout", False, False),
 "form":          ("input is the job", "labels, autocomplete, error association", 40, "placeholder-as-label", False, True),
 "diagram":       ("system/flow explained visually", "own SVG, title/desc, <=7 nodes", 30, "decorative nodes", True, False),
 "media":         ("photo/illustration with licence record", "figure, alt, caption, licence in manifest", 20, "unlicensed stock", True, False),
 "text":          ("editorial/prose genuinely needed", "<=2 paragraphs, <=120w, then break", 120, "wall of text default", False, False),
}
TEXT_ONLY = {"text", "feature-rows"}  # feature-rows w/o visual counts text

# Category recipes: (section intent, component). Visibly different
# skeletons per category — anti-convergence, not one template.
RECIPES = {
 "studio": [("hero", "hero-diagram"), ("services", "feature-rows"),
   ("process", "process-timeline"), ("engagements", "comparison-table"),
   ("faq", "faq"), ("contact", "booking-form")],
 "saas": [("hero", "hero-split"), ("workflow", "process-timeline"),
   ("product", "dashboard-preview"), ("roles", "comparison-table"),
   ("pricing", "pricing"), ("faq", "faq"), ("cta", "cta-band")],
 "commerce": [("hero", "hero-media"), ("range", "product-cards"),
   ("categories", "menu-list"), ("delivery", "comparison-table"),
   ("faq", "faq"), ("cta", "cta-band")],
 "clinic": [("hero", "hero-split"), ("services", "menu-list"),
   ("visit", "map-contact"), ("booking", "booking-form"),
   ("faq", "faq")],
 "restaurant": [("hero", "hero-media"), ("menu", "menu-list"),
   ("gallery", "gallery-grid"), ("visit", "map-contact"),
   ("cta", "cta-band")],
 "app": [("hero", "hero-media"), ("moments", "feature-rows"),
   ("screen", "dashboard-preview"), ("compare", "comparison-table"),
   ("faq", "faq"), ("download", "cta-band")],
 "portfolio": [("hero", "hero-type"), ("work", "gallery-grid"),
   ("process", "process-timeline"), ("contact", "booking-form")],
 "event": [("hero", "hero-media"), ("join", "form"),
   ("night", "process-timeline"), ("privacy", "comparison-table"),
   ("faq", "faq")],
 "generic": [("hero", "hero-split"), ("offer", "feature-rows"),
   ("process", "process-timeline"), ("faq", "faq"),
   ("contact", "booking-form")],
}
KEYWORDS = [
 (r"hero", None), (r"process|how it works|steps|night|workflow", "process-timeline"),
 (r"pric", "pricing"), (r"faq|question", "faq"),
 (r"compar|engagement|roles|delivery|privacy", "comparison-table"),
 (r"menu|services|range|categories", "menu-list"),
 (r"product|bestseller|catalog", "product-cards"),
 (r"gallery|work|portfolio", "gallery-grid"),
 (r"book|contact|join", "booking-form"), (r"visit|map|location", "map-contact"),
 (r"dashboard|screen|product state", "dashboard-preview"),
 (r"download|cta|start", "cta-band"), (r"stat|metric|number", "stats-band"),
 (r"testimonial|quote", "testimonial"), (r"logo|client", "proof-strip"),
]

def plan(category="generic", sections=None):
    recipe = RECIPES.get(category, RECIPES["generic"])
    if sections:
        out, prev = [], None
        for s in sections:
            comp = None
            for pat, c in KEYWORDS:
                if re.search(pat, s, re.I):
                    comp = c or dict(recipe).get("hero", "hero-split")
                    break
            comp = comp or "feature-rows"
            if comp == prev:  # anti-convergence: break adjacency
                comp = "diagram" if comp != "diagram" else "table"
            out.append({"section": s, "component": comp})
            prev = comp
    else:
        out = [{"section": s, "component": c} for s, c in recipe]
    types = [o["component"] for o in out]
    return {"category": category, "plan": out,
            "types": sorted(set(types)),
            "media": sum(COMPONENTS[t][4] for t in types),
            "interactive": sum(COMPONENTS[t][5] for t in types),
            "copy_budget_words": sum(COMPONENTS[t][2] for t in types),
            "rules": ["no two adjacent same component",
                      ">=4 component types", ">=1 media/diagram",
                      ">=1 interactive", "<=40% text-only sections",
                      "copy budget per component (layout-components.md)"]}



# ---- navigation: designed axis, not default header+burger ----
NAV_PATTERNS = {
 "split-top": ("brand start, links centre, CTA+lang end", "studio/agency, <=6 pages"),
 "centered-logo": ("logo centre, links split both sides", "restaurant/brand-led"),
 "utility-main": ("utility strip (lang/account/cart) + main bar + category rail", "commerce"),
 "mega-menu": ("top bar + grouped mega panels", "many services/products, desktop-led"),
 "transparent-hero": ("transparent over hero -> solid on scroll", "media-led, contrast proven both states"),
 "side-rail": ("vertical rail start, content offset; bottom nav mobile", "app/dashboard/docs"),
 "bottom-nav": ("mobile bottom bar 4-5 destinations + top brand bar", "app/commerce mobile-first"),
 "drawer": ("brand + menu button -> drawer/fullscreen overlay", "editorial/portfolio, few destinations"),
 "sticky-subnav": ("main bar + sticky section tabs", "long product/docs pages"),
 "search-first": ("search prominent in bar, categories below", "catalogue/marketplace/government"),
 "category-rail": ("horizontal category rail under bar", "commerce/news/education"),
 "command-palette": ("bar + Cmd-K palette (keyboard, labelled)", "SaaS/docs/power users"),
 "footer-nav": ("minimal top, footer is the sitemap", "onepager/campaign"),
}
NAV_BY_CATEGORY = {
 "studio":"split-top", "commerce":"utility-main", "app":"side-rail",
 "saas":"command-palette", "clinic":"split-top", "restaurant":"centered-logo",
 "event":"drawer", "portfolio":"drawer", "real-estate":"search-first",
 "education":"mega-menu", "nonprofit":"split-top", "government":"search-first",
 "generic":"split-top",
}
def nav_plan(category="generic", page_count=8, device="responsive"):
    """Planner pick + numbered consultation options (recommendation
    first, user picks). Anti-convergence: record pattern in
    DESIGN.md/OPTIONS.md/LAYOUT-PLAN.md; next project differs."""
    rec = NAV_BY_CATEGORY.get(category, "split-top")
    if page_count > 14 and category not in ("commerce","app"):
        rec = "mega-menu"
    if device == "mobile" and category in ("app","commerce"):
        rec = "bottom-nav"
    alts = [x for x in ("split-top","drawer","utility-main","side-rail",
                        "centered-logo","search-first") if x != rec][:2]
    return {"category":category,"recommended":rec,
            "options":[{"n":i+1,"pattern":x,"what":NAV_PATTERNS[x][0],
                        "fits":NAV_PATTERNS[x][1],
                        "recommendation":x==rec}
                       for i,x in enumerate([rec]+alts)],
            "rules":["aria-current on self-link","mobile nav reachable <=2 taps",
                     "language switcher visible EN+AR, RTL mirrored",
                     "pattern recorded DESIGN.md/OPTIONS.md/LAYOUT-PLAN.md",
                     "options shown as images, user picks"]}


# ---- footer: designed axis, not 4-column links + copyright ----
FOOTER_PATTERNS = {
 "giant-wordmark": ("oversized brand wordmark + sitemap index", "studio/brand-led"),
 "editorial-index": ("numbered editorial index of pages", "editorial/agency"),
 "cta-merged": ("closing CTA band merges into footer", "SaaS/studio"),
 "minimal-line": ("single line: name, legal, lang", "app/onepager"),
 "newsletter-led": ("newsletter form is the footer hero", "content/commerce"),
 "contact-map": ("contact block + map/diagram led", "clinic/restaurant/local"),
 "commerce-service": ("delivery/returns/payment service columns", "commerce"),
 "app-download": ("download badges (real links) + status", "app"),
 "inverted": ("dark/light inversion band", "any, contrast proven"),
 "pattern": ("own pattern/texture/illustration band", "brand-led, own asset"),
 "arabic-type": ("Arabic type/calligraphy-led wordmark", "AR-first brands"),
 "status-time": ("status + local time + changelog link", "SaaS/app"),
}
FOOTER_BY_CATEGORY = {
 "studio":"giant-wordmark", "commerce":"commerce-service",
 "app":"app-download", "saas":"status-time", "clinic":"contact-map",
 "restaurant":"contact-map", "event":"cta-merged",
 "portfolio":"editorial-index", "real-estate":"contact-map",
 "education":"editorial-index", "nonprofit":"newsletter-led",
 "government":"editorial-index", "generic":"editorial-index",
}
def footer_plan(category="generic", recent=()):
    """Planner pick + numbered consultation options. Anti-
    convergence: pattern in `recent` (projects register) is
    demoted, never recommended twice in a row."""
    rec = FOOTER_BY_CATEGORY.get(category, "editorial-index")
    if rec in recent:
        rec = next(x for x in FOOTER_PATTERNS if x not in recent)
    alts = [x for x in ("giant-wordmark","cta-merged","minimal-line",
                        "newsletter-led","inverted") if x != rec][:2]
    return {"category":category,"recommended":rec,
            "options":[{"n":i+1,"pattern":x,"what":FOOTER_PATTERNS[x][0],
                        "fits":FOOTER_PATTERNS[x][1],
                        "recommendation":x==rec}
                       for i,x in enumerate([rec]+alts)],
            "rules":["legal/payment/social slots only real",
                     "pattern recorded DESIGN.md/LAYOUT-PLAN.md data-footer",
                     "options shown as images, user picks",
                     "same footer as last project = reflex"]}

# ---- standard page sets (non-onepager) ----
# page: (path, core-in-lite?, component recipe)
UNIVERSAL_PAGES = [
 ("home","index.html",True),("about","pages/about.html",True),
 ("services","pages/services.html",True),
 ("service-detail","pages/service.html",False),
 ("pricing","pages/pricing.html",False),("faq","pages/faq.html",True),
 ("contact","pages/contact.html",True),
 ("blog","pages/blog.html",False),("blog-post","pages/blog-post.html",False),
 ("careers","pages/careers.html",False),
 ("privacy","pages/privacy.html",True),("terms","pages/terms.html",True),
 ("search","pages/search.html",False),("404","pages/404.html",True),
]
CATEGORY_PAGES = {
 "commerce":[("shop","pages/shop.html",True),("category","pages/category.html",False),
  ("product","pages/product.html",True),("cart","pages/cart.html",True),
  ("checkout","pages/checkout.html",True),("account","pages/account.html",False),
  ("orders","pages/orders.html",False),("wishlist","pages/wishlist.html",False),
  ("returns","pages/returns.html",True),("shipping","pages/shipping.html",False),
  ("guide","pages/guide.html",False)],
 "saas":[("features","pages/features.html",True),("integrations","pages/integrations.html",False),
  ("docs","pages/docs.html",True),("changelog","pages/changelog.html",False),
  ("status","pages/status.html",False),("sign-in","pages/auth.html",True)],
 "app":[("features","pages/features.html",True),("download","pages/download.html",True),
  ("docs","pages/docs.html",False),("changelog","pages/changelog.html",False),
  ("onboarding","pages/onboarding.html",False)],
 "studio":[("work","pages/portfolio.html",True),("case-detail","pages/case.html",False),
  ("process","pages/process.html",True),("team","pages/team.html",False)],
 "clinic":[("doctors","pages/doctors.html",True),("booking","pages/booking.html",True),
  ("insurance","pages/insurance.html",False),("departments","pages/departments.html",False)],
 "restaurant":[("menu","pages/menu.html",True),("reservations","pages/reservations.html",True),
  ("locations","pages/locations.html",True),("catering","pages/catering.html",False)],
 "event":[("schedule","pages/schedule.html",True),("speakers","pages/speakers.html",False),
  ("tickets","pages/tickets.html",True),("venue","pages/venue.html",True),
  ("gallery","pages/gallery.html",False)],
 "portfolio":[("work","pages/portfolio.html",True),("case-detail","pages/case.html",False)],
 "real-estate":[("listings","pages/listings.html",True),("listing-detail","pages/listing.html",True),
  ("agents","pages/agents.html",False)],
 "education":[("courses","pages/courses.html",True),("course-detail","pages/course.html",True),
  ("admissions","pages/admissions.html",True)],
 "nonprofit":[("donate","pages/donate.html",True),("programs","pages/programs.html",True),
  ("impact","pages/impact.html",False)],
 "government":[("services","pages/services.html",True),("forms","pages/forms.html",True),
  ("tenders","pages/tenders.html",False),("accessibility","pages/accessibility.html",True)],
 "generic":[],
}
PAGE_COMPONENTS = {
 "home":None,  # category recipe
 "about":["hero-type","feature-rows","process-timeline","cta-band"],
 "services":["hero-split","menu-list","comparison-table","faq"],
 "service-detail":["hero-split","feature-rows","process-timeline","booking-form"],
 "pricing":["hero-type","pricing","comparison-table","faq"],
 "faq":["hero-type","faq","cta-band"],
 "contact":["hero-type","map-contact","booking-form"],
 "blog":["hero-type","gallery-grid","menu-list"],
 "blog-post":["hero-type","text","gallery-grid","cta-band"],
 "careers":["hero-split","menu-list","process-timeline","faq"],
 "privacy":["hero-type","text","table"], "terms":["hero-type","text","table"],
 "search":["hero-type","form","menu-list"], "404":["hero-type","cta-band"],
 "shop":["hero-media","product-cards","menu-list"],
 "category":["hero-type","product-cards","comparison-table"],
 "product":["hero-media","feature-rows","comparison-table","faq"],
 "cart":["hero-type","table","form"], "checkout":["hero-type","form","table"],
 "account":["hero-type","dashboard-preview","menu-list"],
 "orders":["hero-type","table","process-timeline"],
 "wishlist":["hero-type","product-cards"],
 "returns":["hero-type","process-timeline","faq"],
 "shipping":["hero-type","table","faq"], "guide":["hero-type","table","faq"],
 "features":["hero-split","feature-rows","dashboard-preview","faq"],
 "integrations":["hero-type","gallery-grid","table"],
 "docs":["hero-type","menu-list","text"], "changelog":["hero-type","process-timeline"],
 "status":["hero-type","stats-band","table"], "sign-in":["hero-type","form"],
 "download":["hero-media","feature-rows","faq"],
 "onboarding":["hero-split","process-timeline","form"],
 "work":["hero-type","gallery-grid","cta-band"],
 "case-detail":["hero-media","feature-rows","stats-band","cta-band"],
 "process":["hero-type","process-timeline","comparison-table","booking-form"],
 "team":["hero-type","gallery-grid","cta-band"],
 "doctors":["hero-type","gallery-grid","booking-form"],
 "booking":["hero-split","booking-form","map-contact"],
 "insurance":["hero-type","table","faq"],
 "departments":["hero-type","menu-list","booking-form"],
 "menu":["hero-media","menu-list","cta-band"],
 "reservations":["hero-split","booking-form","map-contact"],
 "locations":["hero-type","map-contact","gallery-grid"],
 "catering":["hero-media","menu-list","booking-form"],
 "schedule":["hero-type","process-timeline","table"],
 "speakers":["hero-type","gallery-grid"], "tickets":["hero-split","pricing","faq"],
 "venue":["hero-media","map-contact","faq"], "gallery":["hero-type","gallery-grid"],
 "listings":["hero-media","product-cards","map-contact"],
 "listing-detail":["hero-media","gallery-grid","table","booking-form"],
 "agents":["hero-type","gallery-grid","booking-form"],
 "courses":["hero-split","menu-list","comparison-table"],
 "course-detail":["hero-split","process-timeline","pricing","faq"],
 "admissions":["hero-type","process-timeline","form","faq"],
 "donate":["hero-media","form","stats-band"], "programs":["hero-split","feature-rows","gallery-grid"],
 "impact":["hero-type","stats-band","gallery-grid"],
 "forms":["hero-type","menu-list","form"], "tenders":["hero-type","table","faq"],
 "accessibility":["hero-type","text","form"],
}
def page_inventory(category="generic", depth="lite"):
    """Standard pages: lite=core only (labelled), standard=full.
    Onepager only when depth='onepager' explicitly."""
    if depth == "onepager":
        return [{"page":"home","path":"index.html","core":True,
                 "components":[c for _,c in RECIPES.get(category,RECIPES["generic"])]}]
    seen, out = set(), []
    for name, path, core in UNIVERSAL_PAGES + CATEGORY_PAGES.get(category, []):
        if name in seen: continue
        seen.add(name)
        if depth == "lite" and not core: continue
        comps = PAGE_COMPONENTS.get(name) or [c for _,c in RECIPES.get(category,RECIPES["generic"])]
        out.append({"page":name,"path":path,"core":core,"components":comps,
                    "ar_path":("ar/"+path)})
    return out

def check_pages(root, category, depth="lite"):
    """Missing standard page floors unless waived in PAGE-WAIVERS.md
    (page: reason). EN+AR parity required."""
    root = Path(root); out = []
    waivers = ""
    for w in (root/"PAGE-WAIVERS.md", root.parent/"PAGE-WAIVERS.md"):
        if w.exists(): waivers += w.read_text(errors="ignore")
    for pg in page_inventory(category, depth):
        if re.search(rf"^\s*-?\s*{re.escape(pg['page'])}\s*:", waivers, re.M):
            continue
        for rel in (pg["path"], pg["ar_path"]):
            if not (root/rel).exists():
                out.append({"rule":"layout.page-inventory","severity":"FLOOR",
                  "message":f"{root}: missing standard {depth} page "
                    f"{pg['page']} ({rel}) for {category} — build it or "
                    f"waive in PAGE-WAIVERS.md with reason",
                  "file":str(root/rel)})
    return out

# ---- audit shipped HTML ----
MEDIA_TAGS = re.compile(r"<(img|svg|video|figure|canvas|picture)\b", re.I)
INTER_TAGS = re.compile(r"<(form|button|details|input|select|textarea)\b", re.I)
STRUCT_TAGS = re.compile(r"<(table|ol|ul|dl)\b", re.I)

def _visible(t):
    t = re.sub(r"<script.*?</script>|<style.*?</style>", " ", t, flags=re.S | re.I)
    return re.sub(r"<[^>]+>", " ", t)

def _infer(chunk):
    m = re.search(r'data-component="([\w-]+)"', chunk)
    if m: return m.group(1)
    low = chunk.lower()
    classes = " ".join(re.findall(r'class="([^"]+)"', low))
    for name in COMPONENTS:
        if name in classes: return name
    if "<table" in low: return "table"
    if "<details" in low: return "faq"
    if "<form" in low: return "form"
    if "<figure" in low or "<img" in low: return "gallery-grid"
    if "<svg" in low: return "diagram"
    if "<ol" in low and re.search(r"timeline|stepper|steps", classes):
        return "process-timeline"
    return "text"

def audit_file(path):
    t = Path(path).read_text(errors="ignore")
    words = len(_visible(t).split())
    chunks = re.findall(r"<section\b.*?</section>", t, re.S | re.I)
    # hero outside a <section> counts as its own unit; hero inside
    # a section is already that section (no double count)
    pre = t.split("<section")[0]
    hero = re.search(r"<h1\b.*", pre, re.S | re.I)
    units = ([hero.group(0)] if hero else []) + chunks
    comps = [_infer(c) for c in units]
    text_only = sum(1 for c, comp in zip(units, comps)
                    if comp in TEXT_ONLY and not MEDIA_TAGS.search(c)
                    and not INTER_TAGS.search(c)
                    and "<table" not in c.lower())
    paras = [len(_visible(p).split())
             for p in re.findall(r"<p\b.*?</p>", t, re.S | re.I)]
    return {"file": str(path), "words": words, "sections": len(chunks),
            "components": comps, "types": sorted(set(comps)),
            "text_only_sections": text_only,
            "media": len(MEDIA_TAGS.findall(t)),
            "interactive": len(INTER_TAGS.findall(t)),
            "tables": len(re.findall(r"<table", t, re.I)),
            "list_items": len(re.findall(r"<li", t, re.I)),
            "long_paragraphs": sum(1 for w in paras if w > 55),
            "allow": bool(re.search(r"layout-allow\s*:\s*\S+", t)),
            "nav_pattern": (re.search(r'data-nav="([\w-]+)"', t) or [None,None])[1],
            "lang_switch": bool(re.search(r'hreflang=|العربية|>EN<', t)),
            "footer_pattern": (re.search(r'data-footer="([\w-]+)"', t)
                               or [None, None])[1]}

def check(paths):
    out = []
    def add(rule, sev, msg, f):
        out.append({"rule": rule, "severity": sev, "message": msg,
                    "file": str(f)})
    for p in paths:
        p = Path(p)
        files = [p] if p.is_file() else sorted(p.rglob("*.html"))
        for f in files:
            if f.name.lower() != "index.html":
                continue
            a = audit_file(f)
            # marketing page = home with real content + sections;
            # auth/docs/stub pages are not layout-gated
            if a["words"] < 80 or a["sections"] < 3:
                continue
            n = max(len(a["components"]), 1)
            if a["text_only_sections"] / n > 0.4:
                add("layout.text-density", "FLOOR",
                    f"{f}: {a['text_only_sections']}/{n} sections "
                    f"text-only (>40%) — plan section->component "
                    f"(tools/layout_plan.py plan), add media/diagram/"
                    f"table/form components", f)
            if len(a["types"]) < 4:
                add("layout.component-variety", "FLOOR",
                    f"{f}: only {len(a['types'])} component types "
                    f"{a['types']} (<4) — text everywhere, no layout "
                    f"variety (references/layout-components.md)", f)
            comps = a["components"]
            adj = any(comps[i] == comps[i-1] for i in range(1, len(comps)))
            repeated = [c for c in set(comps) if comps.count(c) >= 3]
            if (adj or repeated) and not a["allow"]:
                add("layout.repeated-section", "REFLEX",
                    f"{f}: repeated component pattern {comps} — "
                    f"anti-convergence: vary component per section "
                    f"or record layout-allow: <reason>", f)
            if a["media"] == 0 and not a["allow"]:
                add("layout.no-media", "REFLEX",
                    f"{f}: no media/diagram on marketing page — own "
                    f"SVG diagram, VC/PC asset, or licence-recorded "
                    f"free asset (references/layout-components.md)", f)
            if a["interactive"] == 0 and not a["allow"]:
                add("layout.no-interactive", "REFLEX",
                    f"{f}: no interactive element (form/details/"
                    f"button/input) — page asks nothing of visitor", f)
            if (not a["nav_pattern"] or a["nav_pattern"] == "default-header") \
                    and not a["allow"]:
                add("layout.nav-default", "REFLEX",
                    f"{f}: default header nav, no designed pattern "
                    f"(data-nav) — nav is a consultation axis: "
                    f"layout_plan.py nav --category X, options shown, "
                    f"user picks (references/layout-components.md)", f)
            if not a["lang_switch"]:
                add("layout.nav-lang", "FLOOR",
                    f"{f}: no language switcher/hreflang on EN/AR "
                    f"marketing page", f)
            if not a["footer_pattern"] and not a["allow"]:
                add("layout.footer-default", "REFLEX",
                    f"{f}: generic footer, no designed pattern "
                    f"(data-footer) — footer is a consultation axis: "
                    f"layout_plan.py footer --category X, options "
                    f"shown, user picks, anti-convergence vs last "
                    f"project", f)
            if a["long_paragraphs"] >= 3 and not a["allow"]:
                add("layout.wall-of-text", "REFLEX",
                    f"{f}: {a['long_paragraphs']} paragraphs >55 "
                    f"words — component copy budgets, table/list/"
                    f"diagram instead of prose", f)
    # page inventory: site roots declaring category in brief
    for p in paths:
        p = Path(p)
        roots = [p] if (p/"index.html").exists() else \
            [d for d in p.rglob("*") if d.is_dir() and (d/"index.html").exists()
             and (d/"BRIEF-UPSCALED.md").exists()] if p.is_dir() else []
        for root in roots:
            brief = root/"BRIEF-UPSCALED.md"
            if not brief.exists(): continue
            bt = brief.read_text(errors="ignore")
            m = re.search(r"Category:\s*([\w-]+)", bt)
            d = re.search(r"Depth:\s*(lite|standard|onepager)", bt)
            if m:
                out += check_pages(root, m.group(1),
                                   d.group(1) if d else "lite")
    return out

def fixtures():
    import tempfile
    cases = []
    def check_(label, cond): cases.append((label, bool(cond)))
    for cat, recipe in RECIPES.items():
        p = plan(cat)
        comps = [x["component"] for x in p["plan"]]
        check_(f"recipe {cat}: >=4 types, media+interactive, no adj dup",
               len(p["types"]) >= 4 and p["media"] >= 1
               and p["interactive"] >= 1
               and all(comps[i] != comps[i-1] for i in range(1, len(comps))))
    cats = {tuple(c for _, c in r) for r in RECIPES.values()}
    check_("recipes visibly differ per category", len(cats) >= 7)
    p = plan("studio", ["Hero", "Process", "Process", "FAQ", "Contact"])
    comps = [x["component"] for x in p["plan"]]
    check_("planner breaks adjacent duplicates",
           all(comps[i] != comps[i-1] for i in range(1, len(comps))))
    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        text = td / "text"; text.mkdir()
        (text / "index.html").write_text(
          "<html><body><main><h1>Studio</h1><p>" + "word " * 30 + "</p>"
          + "".join(f"<section><h2>S{i}</h2><p>{'copy ' * 25}</p>"
                    f"<ul><li>a</li><li>b</li></ul></section>"
                    for i in range(4))
          + "</main></body></html>")
        fnd = check([text])
        check_("text-only page floors density+variety",
               {f["rule"] for f in fnd} >=
               {"layout.text-density", "layout.component-variety"})
        varied = td / "varied"; varied.mkdir()
        (varied / "index.html").write_text(
          '<html><body><main><h1>Studio</h1><p>' + "word " * 20 + "</p>"
          '<section data-component="hero-diagram"><svg><title>d</title></svg>'
          "<p>flow</p></section>"
          '<section data-component="process-timeline"><ol><li>one</li>'
          "<li>two</li></ol></section>"
          '<section data-component="comparison-table"><table><tr>'
          "<th scope=col>a</th></tr></table></section>"
          '<section data-component="faq"><details><summary>q</summary>'
          "<p>a</p></details></section>"
          '<section data-component="booking-form"><form><label>Email'
          '<input type=email></label><button>Go</button></form></section>'
          "</main></body></html>")
        check_("varied page passes layout gate", check([varied]) == [])
        a = audit_file(text / "index.html")
        check_("audit measures text skeleton",
               a["media"] == 0 and a["text_only_sections"] >= 3)
    inv = page_inventory("commerce", "lite")
    check_("commerce lite pages: shop/product/cart/checkout/returns core",
           {"shop","product","cart","checkout","returns"} <=
           {x["page"] for x in inv})
    check_("standard > lite, onepager = home only",
           len(page_inventory("studio","standard")) >
           len(page_inventory("studio","lite")) and
           len(page_inventory("studio","onepager")) == 1)
    check_("every page has component recipe >=2 (home=category)",
           all(len(x["components"]) >= 2 for x in
               page_inventory("clinic","standard")))
    with tempfile.TemporaryDirectory() as td:
        root = Path(td); (root/"pages").mkdir(); (root/"ar/pages").mkdir(parents=True)
        miss = check_pages(root, "restaurant", "lite")
        check_("missing standard pages floor", len(miss) > 5)
        (root/"PAGE-WAIVERS.md").write_text(
            "\n".join(f"- {x['page']}: waived fixture"
                      for x in page_inventory("restaurant","lite")))
        check_("waived pages pass", check_pages(root,"restaurant","lite") == [])
    navs = {nav_plan(c)["recommended"] for c in
            ("studio","commerce","app","restaurant","government")}
    check_("nav planner: category patterns differ", len(navs) >= 4)
    check_("nav options numbered, recommendation labelled",
           nav_plan("commerce")["options"][0]["recommendation"] is True)
    foots = {footer_plan(c)["recommended"] for c in
             ("studio","commerce","app","saas","nonprofit")}
    check_("footer planner: category patterns differ", len(foots) >= 4)
    check_("footer anti-convergence demotes recent",
           footer_plan("studio", recent=("giant-wordmark",))
           ["recommended"] != "giant-wordmark")
    for label, passed in cases:
        print(f"{'ok  ' if passed else 'FAIL'} {label}")
    print(f"layout_plan fixtures: {sum(p for _,p in cases)}/{len(cases)} passed")
    return 0 if all(p for _, p in cases) else 1

def main(a):
    if "--fixtures" in a: return fixtures()
    if not a or a[0] in ("-h", "--help"): print(__doc__); return 0
    cmd, rest = a[0], [x for x in a[1:] if x != "--json"]
    if cmd == "components":
        if "--json" in a:
            print(json.dumps(COMPONENTS, ensure_ascii=False)); return 0
        for n, (when, shape, budget, risk, media, inter) in COMPONENTS.items():
            print(f"{n:20s} <= {budget:3d}w  {when} | {shape} | slop: {risk}")
        return 0
    if cmd == "plan":
        cat = rest[rest.index("--category") + 1] if "--category" in rest else "generic"
        secs = (rest[rest.index("--sections") + 1].split(",")
                if "--sections" in rest else None)
        p = plan(cat, secs)
        if "--json" in a: print(json.dumps(p, ensure_ascii=False))
        else:
            for x in p["plan"]: print(f"{x['section']:16s} -> {x['component']}")
            print(f"types={len(p['types'])} media={p['media']} "
                  f"interactive={p['interactive']} "
                  f"copy_budget={p['copy_budget_words']}w")
        return 0
    if cmd == "nav":
        cat = rest[rest.index("--category") + 1] if "--category" in rest else "generic"
        np_ = nav_plan(cat)
        if "--json" in a: print(json.dumps(np_, ensure_ascii=False))
        else:
            for o in np_["options"]:
                print(f"{o['n']}. {o['pattern']}"
                      f"{' (recommendation)' if o['recommendation'] else ''}"
                      f" — {o['what']} | fits: {o['fits']}")
        return 0
    if cmd == "footer":
        cat = rest[rest.index("--category") + 1] if "--category" in rest else "generic"
        fp = footer_plan(cat)
        if "--json" in a: print(json.dumps(fp, ensure_ascii=False))
        else:
            for o in fp["options"]:
                print(f"{o['n']}. {o['pattern']}"
                      f"{' (recommendation)' if o['recommendation'] else ''}"
                      f" — {o['what']} | fits: {o['fits']}")
        return 0
    if cmd == "pages":
        cat = rest[rest.index("--category") + 1] if "--category" in rest else "generic"
        depth = rest[rest.index("--depth") + 1] if "--depth" in rest else "lite"
        inv = page_inventory(cat, depth)
        if "--json" in a: print(json.dumps(inv, ensure_ascii=False))
        else:
            for x in inv:
                print(f"{x['page']:16s} {x['path']:28s} {'core' if x['core'] else 'std '} "
                      + " -> ".join(x["components"]))
            print(f"{len(inv)} pages ({cat}, {depth}, EN+AR parity)")
        return 0
    if cmd in ("audit", "check"):
        paths = rest or ["."]
        if cmd == "audit":
            rows = []
            for p in paths:
                p = Path(p)
                files = [p] if p.is_file() else sorted(p.rglob("index.html"))
                rows += [audit_file(f) for f in files]
            if "--json" in a: print(json.dumps(rows, ensure_ascii=False))
            else:
                for r in rows:
                    print(f"{r['file']}: words={r['words']} "
                          f"sections={r['sections']} types={r['types']} "
                          f"text_only={r['text_only_sections']} "
                          f"media={r['media']} interactive={r['interactive']} "
                          f"li={r['list_items']}")
            return 0
        fnd = check(paths)
        if "--json" in a: print(json.dumps(fnd, ensure_ascii=False))
        else:
            for f in fnd: print(f["severity"], f["rule"], f["message"])
            print(f"{len(fnd)} layout findings")
        return 1 if any(f["severity"] == "FLOOR" for f in fnd) else 0
    print(__doc__); return 2

if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
