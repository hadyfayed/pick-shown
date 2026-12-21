#!/usr/bin/env python3
"""Brief upscaling: 1-line brief -> rich, labelled, buildable brief.

Safa failure (2026-12-20): a thin fictional brief produced an empty
facts card and meta-placeholder copy because the agent waited for
facts instead of enriching. Rule now: thin input is upscaled from
category playbooks BEFORE design. Every field is labelled:

  GIVEN       in the user's words (verbatim)
  INFERRED    agent-authored draft (confidence + reason, editable)
  PLACEHOLDER fact only the user can supply (price/clients/metrics/
              contact) — lives in PLACEHOLDERS.md + labelled slots,
              never as visible page filler
  OPTION      user pick at consultation gates (numbered)

Never invent proof/clients/stats/prices. Plausible offer/audience/
process copy IS authored as draft — real words on the page, listed
in one assumptions block to correct after the first artefact.

Question policy: max 3 batched questions, only if the answer
changes the path; otherwise proceed. "just do it" mode: zero
questions, full output, assumptions in one place.

Usage:
  brief_upscale.py upscale "website for my studio Safa Works" \
      [--name X] [--out BRIEF-UPSCALED.md] [--just-do-it] [--json]
  brief_upscale.py check PROJECT [--json]   # detector gate
  brief_upscale.py proof OUTDIR             # 3 one-liners -> lite sites
  brief_upscale.py --fixtures
Stdlib only. Category research via Exa (skills/exa-search) and
free-asset reference boards (tools/free_assets.py) enrich INFERRED
fields when available; playbooks alone always suffice offline.
"""
import hashlib, html, json, re, struct, sys, zlib
from pathlib import Path

# Category playbooks: the enrichment engine. Draft copy is plain,
# specific, competitor-swap-resistant; Arabic authored, not hype.
PLAYBOOKS = {
 "studio": dict(
  keys=r"studio|agency|design firm|consultancy|software house",
  audience="Operations managers and founders at 20–200-person companies who need internal tools, dashboards, or a site that matches how they actually work",
  offer="Fixed-scope design + build engagements: discovery week, design options you pick from, build, launch, monthly care",
  jobs=["See what the studio makes and for whom","Judge fit in one scroll: services, process, timeline","Start a conversation with a concrete next step"],
  pages=["Home","Services","Process","About","Contact"],
  process=["Discovery week","Design options you pick","Build and launch","Monthly care"],
  sections=["Who the work is for","Services as fixed-scope engagements","Process with durations","Work principles","Questions on price, timeline, ownership","Contact with a reply-time slot"],
  features=["EN/AR from day one","Options shown numbered, client picks","Editable source files handed over"],
  headline="Internal tools your team will actually open every morning",
  sub="We design and build dashboards, approval flows, and reporting for operations teams — fixed scope, options you pick from, files you own.",
  cta="Book a discovery week",
  headline_ar="أدوات داخلية يفتحها فريقك كل صباح",
  sub_ar="نصمم ونبني لوحات المتابعة ومسارات الاعتماد والتقارير لفرق العمليات — نطاق ثابت، خيارات تختار منها، وملفات تملكها.",
  cta_ar="احجز أسبوع الاكتشاف",
  visual=["C1 warm paper + deep green, editorial rows","C2 cool grey + teal, diagram-led","C3 dark ink + copper, type-led"],
  questions=["What do clients hire you for most: sites, dashboards, or apps?","Fixed-scope or hourly?","EN only or EN/AR?"]),
 "saas": dict(
  keys=r"saas|platform|dashboard app|software tool|b2b tool",
  audience="Team leads who currently run this workflow in spreadsheets and chat threads",
  offer="One workflow done end to end: capture, assign, approve, report — without another spreadsheet",
  jobs=["Understand the workflow in 30 seconds","See the product state, not a mock","Start a trial / join waitlist with honest terms"],
  pages=["Home","Product","Pricing","Docs","Sign in"],
  process=["Capture the request","Assign an owner","Approve or return","Report the decision"],
  sections=["The workflow, named","How it works in three steps","Roles and permissions","Pricing shape","Security and data notes","Questions"],
  features=["Roles + audit trail","EN/AR + RTL","Export your data any time"],
  headline="Approvals without the spreadsheet chase",
  sub="Requests, owners, deadlines, and decisions in one place — your team stops asking who has the file.",
  cta="Start free trial",
  headline_ar="اعتمادات بدون مطاردة الجداول",
  sub_ar="الطلبات والمسؤولون والمواعيد والقرارات في مكان واحد — ويتوقف فريقك عن السؤال: عند من الملف؟",
  cta_ar="ابدأ التجربة المجانية",
  visual=["C1 light ground + ink + one signal colour","C2 dark product-led, real UI crop","C3 document/editorial, table-led"],
  questions=["Who approves what, exactly?","Trial, waitlist, or sales-led?","EN only or EN/AR?"]),
 "commerce": dict(
  keys=r"shop|store|commerce|sell|boutique|products online|متجر",
  audience="Shoppers who know what they want and check delivery, returns, and payment before price",
  offer="Curated range, VAT-inclusive prices, clear delivery windows, returns without a phone call",
  jobs=["Find the product fast (search/facets)","Trust the total: VAT, delivery, payment options","Check out or ask on WhatsApp"],
  pages=["Home","Catalog","Product","Cart","Delivery & returns"],
  process=["Browse the range","Check delivery and returns","Pay the VAT-inclusive total","Track the order"],
  sections=["Range and delivery promise","Categories","Bestsellers, labelled, no invented ratings","Delivery, payment, returns","Questions"],
  features=["SAR VAT-inclusive, integer halalas","mada / cards / instalments slots","Pickup + delivery options"],
  headline="Good basics, delivered without the drama",
  sub="Clear prices with VAT included, delivery windows we state up front, and returns that take two taps.",
  cta="Browse the range",
  headline_ar="أساسيات جيدة، توصيل بدون تعقيد",
  sub_ar="أسعار واضحة شاملة الضريبة، مواعيد توصيل معلنة من البداية، وإرجاع بخطوتين.",
  cta_ar="تصفح المنتجات",
  visual=["C1 warm neutral + product photography","C2 bold colour blocks, price-led","C3 minimal catalogue, type-led"],
  questions=["What is the range, roughly how many products?","Delivery area + pickup?","EN only or EN/AR?"]),
 "clinic": dict(
  keys=r"clinic|dental|medical|doctor|physiotherapy|عيادة",
  audience="Patients comparing clinics on trust, clarity of services, and how fast they can book",
  offer="Named services, named practitioners (placeholder), booking in under a minute",
  jobs=["Find the service + what it involves","Book or call without forms theatre","Know location, hours, insurance slot"],
  pages=["Home","Services","Doctors","Book","Contact"],
  process=["Choose a service","Pick a time","Get a reminder","Arrive with prices confirmed"],
  sections=["Service and booking","Services with plain descriptions","Practitioners","Visit hours, parking, insurance","Questions"],
  features=["Booking + reminder","EN/AR","Accessible forms, large targets"],
  headline="Book the appointment. Skip the phone queue.",
  sub="Pick a service, pick a time, get a reminder. Prices and insurance details confirmed before you arrive.",
  cta="Book a visit",
  headline_ar="احجز موعدك. وتجاوز انتظار الهاتف.",
  sub_ar="اختر الخدمة والوقت، ويصلك تذكير. الأسعار والتأمين تُؤكَّد قبل وصولك.",
  cta_ar="احجز زيارة",
  visual=["C1 calm light + deep teal","C2 warm sand + ink","C3 clinical white + one accent"],
  questions=["Which services lead?","Online booking or call-first?","EN only or EN/AR?"]),
 "restaurant": dict(
  keys=r"restaurant|cafe|coffee|bakery|food|مطعم|مقهى",
  audience="Hungry nearby customers deciding in under a minute: menu, price shape, location, order route",
  offer="Menu first, honest photos, order/pickup/reserve in one tap",
  jobs=["See menu + prices slot","Order, reserve, or get directions","Know hours + location"],
  pages=["Home","Menu","About","Visit"],
  process=["Read the menu","Order or reserve","Pick up or arrive","Come back for the next bake"],
  sections=["The dish and the neighbourhood","Menu with prices","The story in three lines","Hours, map, parking"],
  features=["Menu EN/AR","Order deep-link slot","Allergen notes slot"],
  headline="Wood-fired, neighbourhood-priced",
  sub="A short menu done properly, baked through the day. Order ahead and skip the line.",
  cta="See the menu",
  headline_ar="من الفرن مباشرة، بأسعار الحي",
  sub_ar="قائمة قصيرة تُتقن كل طبق، خبز طوال اليوم. اطلب مسبقًا وتجاوز الانتظار.",
  cta_ar="شاهد القائمة",
  visual=["C1 warm paper + char ink, photo-led","C2 dark + amber, evening mood","C3 bright minimal, menu-led"],
  questions=["Dine-in, pickup, delivery — which lead?","Menu ready to share?","EN only or EN/AR?"]),
 "app": dict(
  keys=r"\bapp\b|mobile app|ios|android|تطبيق",
  audience="People with one repeated job on their phone who deleted the last app that made it slower",
  offer="One job, done in seconds, works offline, no account wall before value",
  jobs=["See the job done on a real screen","Trust privacy/permissions","Download / join beta"],
  pages=["Home","Features","Privacy","Download"],
  process=["Open the app","Log the moment","Keep working offline","Sync when you are back"],
  sections=["The job on a real screen","Three moments of use","Privacy in plain words","Download"],
  features=["Offline-first","EN/AR","No account before value"],
  headline="Log it in five seconds. Even offline.",
  sub="Built for the moment, not the dashboard: open, tap, done — syncs when you are back.",
  cta="Join the beta",
  headline_ar="سجّلها في خمس ثوانٍ. حتى بدون اتصال.",
  sub_ar="مصمم للحظة لا للوحة المتابعة: افتح، المس، انتهى — وتتم المزامنة عند عودة الاتصال.",
  cta_ar="انضم للتجربة",
  visual=["C1 light + one signal colour, device crop","C2 dark, motion-led","C3 editorial, type + screen"],
  questions=["The one job, in your words?","iOS, Android, or both?","EN only or EN/AR?"]),
 "portfolio": dict(
  keys=r"portfolio|freelancer|photographer|designer site|personal site",
  audience="Hiring managers/clients scanning for proof of judgement, not a gallery of everything",
  offer="Selected work with role, constraints, and outcome shape; contact in one step",
  jobs=["Judge taste + range in 2 minutes","See process, not only finals","Contact with project shape"],
  pages=["Home","Work","About","Contact"],
  process=["Read the brief","Choose the constraint","Ship the work","Hand over the files"],
  sections=["Name, discipline, market","Selected work, labelled slots","Process in four steps","Contact"],
  features=["EN/AR optional","Fast, image-led","CV download slot"],
  headline="Design that survives contact with engineering",
  sub="Selected work with the constraints left in: what was asked, what I chose, what shipped.",
  cta="Start a project",
  headline_ar="تصميم يصمد أمام التنفيذ",
  sub_ar="أعمال مختارة مع قيودها الحقيقية: ما طُلب، وما اخترته، وما أُطلق.",
  cta_ar="ابدأ مشروعًا",
  visual=["C1 gallery white + ink","C2 dark studio","C3 editorial grid, type-led"],
  questions=["Hire-me or client work?","Show process or finals only?","EN only or EN/AR?"]),
 "event": dict(
  keys=r"event|wedding|conference|photos event|فعالية",
  audience="Guests who want in fast (code/QR) and hosts who want control without support tickets",
  offer="Join by code, shoot, reveal together; host controls privacy and downloads",
  jobs=["Join in seconds","Find my photos","Host: set privacy + reveal"],
  pages=["Join","Event home","Gallery","Host"],
  process=["Join with a code","Shoot through the night","Wait for reveal","Open the shared album"],
  sections=["Join by code","How the night works","Privacy modes","Host controls"],
  features=["EN/AR","Guest without account","Reveal moment"],
  headline="Every guest a photographer. One album at reveal.",
  sub="Join with a code, shoot through the night, and open the shared album together.",
  cta="Join an event",
  headline_ar="كل ضيف مصوّر. وألبوم واحد عند الكشف.",
  sub_ar="انضم برمز، صوّر طوال الليلة، وافتحوا الألبوم المشترك معًا.",
  cta_ar="انضم لفعالية",
  visual=["C1 navy + cream + gold, polaroid wall","C2 light editorial","C3 dark cinematic"],
  questions=["Guests shoot, pro shoots, or both?","Public or private albums?","EN only or EN/AR?"]),
}
GENERIC = dict(
 keys="", audience="The buyer with the problem this solves, comparing two or three options",
 offer="The core offer stated as outcome + scope + next step",
 jobs=["Understand the offer","Judge fit","Act: contact/book/buy"],
 pages=["Home","Offer","About","Contact"],
 process=["Understand the offer","Judge fit","Take the next step","Follow up"],
 sections=["Outcome and audience","Offer detail","Process","Questions","Contact"],
 features=["EN/AR","Clear next step","Editable draft copy"],
 headline="The outcome, stated plainly",
 sub="What it is, who it is for, and what happens next — in words a buyer can repeat.",
 cta="Get started",
 headline_ar="النتيجة، بوضوح",
 sub_ar="ما هو، ولمن، وما الخطوة التالية — بكلمات يستطيع المشتري تكرارها.",
 cta_ar="ابدأ الآن",
 visual=["C1 light editorial","C2 dark type-led","C3 colour-block product-led"],
 questions=["Who is it for?","What do they buy/book/do?","EN only or EN/AR?"])

META = re.compile(r"facts to be supplied|to be supplied|details to follow|"
  r"content coming soon|coming soon|under construction|empty facts|"
  r"placeholder (text|copy|content)|lorem ipsum|your (headline|text) here|"
  r"insert (text|copy|headline)|سيتم إضافة|قريبًا|قيد الإنشاء", re.I)

def category(brief):
    low = brief.lower()
    for name, pb in PLAYBOOKS.items():
        if re.search(pb["keys"], low):
            return name, pb
    return "generic", GENERIC

def extract_name(brief):
    m = re.search(r"\b(?:for|called|named)\s+(?:my\s+|our\s+)?"
                  r"([A-Z][\w&'-]+(?:\s+[A-Z][\w&'-]+){0,2})", brief)
    if m: return m.group(1).strip()
    caps = re.findall(r"\b([A-Z][a-z]+(?:\s+[A-Z][a-z]+)+)\b", brief)
    return caps[0] if caps else None

def fact_count(text):
    """Rough given-facts: content words + numbers + named entities."""
    words = [w for w in re.findall(r"[A-Za-z\u0600-\u06FF]{3,}", text)]
    return len(words)

def is_thin(text):
    return fact_count(text) < 25

def upscale(brief, name=None, just_do_it=False):
    cat, pb = category(brief)
    given_name = name or extract_name(brief)
    name = given_name or {"studio":"North Studio","saas":"Flowdesk",
      "commerce":"Safa Store","clinic":"Noor Clinic",
      "restaurant":"Ember Kitchen","app":"Logbook",
      "portfolio":"A. Designer","event":"Lahza",
      "generic":"Untitled Project"}[cat]
    ar = bool(re.search(r"arabic|EN/AR|bilingual|عربي", brief, re.I)) \
        or cat in ("studio","commerce","clinic","restaurant","event")
    return {
     "brief_given": brief, "name": name,
     "name_label": "GIVEN" if given_name else "INFERRED (working name, rename any time)",
     "category": cat, "languages": "EN/AR" if ar else "EN (+AR ready)",
     "audience": pb["audience"], "offer": pb["offer"],
     "jobs": pb["jobs"], "pages": pb["pages"],
     "sections": pb["sections"], "features": pb["features"],
     "process": pb.get("process") or pb["jobs"],
     "copy": {"headline": pb["headline"], "sub": pb["sub"],
              "cta": pb["cta"], "headline_ar": pb["headline_ar"],
              "sub_ar": pb["sub_ar"], "cta_ar": pb["cta_ar"]},
     "visual_options": pb["visual"],
     "schema_options": ["S1 split hero: claim + evidence/diagram",
       "S2 stacked: claim, process, offer, FAQ",
       "S3 single column editorial, table-led"],
     "type_options": ["Y1 IBM Plex Sans + Plex Sans Arabic (OFL)",
       "Y2 Inter + host Arabic (kit default)",
       "Y3 serif display + Plex Sans Arabic"],
     "imagery_options": ["I1 own diagram/vector (VectorCraft)",
       "I2 free-asset reference board -> own composite (PhotoCraft)",
       "I3 photography (free-assets registry, licence-recorded)"],
     "placeholders": ["prices/fees","clients/logos/testimonials",
       "metrics/results","contact email/phone/address","team names/photos",
       "dates/timelines promised","legal entity + registration"],
     "questions": [] if just_do_it else pb["questions"][:3],
     "mode": "just-do-it" if just_do_it else "consult",
     "depth": "lite",
     "confidence": "category playbook inference; correct in one pass",
    }

def render(u):
    c = u["copy"]
    lines = [f"# Brief upscaled — {u['name']}", "",
      f"Mode: {u['mode']} · Category: {u['category']} · "
      f"Depth: {u.get('depth','lite')} · "
      f"Languages: {u['languages']}", "",
      "## Layout + standard pages (layout_plan.py; lite = core,",
      "## standard = full set, onepager only if explicitly picked)",
      "- Home components: " + " -> ".join(
          c for _, c in __import__('layout_plan').RECIPES.get(
              u['category'], __import__('layout_plan').RECIPES['generic'])),
      "- Pages EN+AR: " + ", ".join(
          pg['page'] for pg in __import__('layout_plan').page_inventory(
              u['category'], u.get('depth','lite'))), "",
      "## GIVEN (user's words, verbatim)", f"> {u['brief_given']}",
      f"- Name: {u['name']} [{u['name_label']}]", "",
      "## INFERRED (agent draft — editable, correct in one pass)",
      f"- Audience: {u['audience']} [INFERRED, medium confidence: "
      f"{u['confidence']}]",
      f"- Offer: {u['offer']} [INFERRED]",
      "- Jobs to be done:"] + [f"  - {j}" for j in u["jobs"]] + [
      "- Pages: " + ", ".join(u["pages"]) + " [INFERRED]",
      "- Sections:"] + [f"  - {s}" for s in u["sections"]] + [
      "- Features:"] + [f"  - {f}" for f in u["features"]] + [
      "- Footer: " + " · ".join(
          f"F{o['n']} {o['pattern']}" +
          (" (recommendation)" if o['recommendation'] else "")
          for o in __import__('layout_plan').footer_plan(u['category'])['options']),
      "", "## Draft copy (real words, not meta-placeholder)",
      f"- Headline EN: {c['headline']} [INFERRED draft]",
      f"- Sub EN: {c['sub']} [INFERRED draft]",
      f"- CTA EN: {c['cta']} [INFERRED draft]",
      f"- Headline AR: {c['headline_ar']} [INFERRED draft]",
      "- Arabic native review: UNVERIFIED",
      f"- Sub AR: {c['sub_ar']} [INFERRED draft]",
      f"- CTA AR: {c['cta_ar']} [INFERRED draft]", "",
      "## OPTION (user pick at consultation gates; recommendation = first)",
      "- Colours: " + " · ".join(u["visual_options"]),
      "- Schema: " + " · ".join(u["schema_options"]),
      "- Typography: " + " · ".join(u["type_options"]),
      "- Imagery: " + " · ".join(u["imagery_options"]),
      "- Navigation: " + " · ".join(
          f"N{o['n']} {o['pattern']}" +
          (" (recommendation)" if o['recommendation'] else "")
          for o in __import__('layout_plan').nav_plan(u['category'])['options']),
      "",
      "## PLACEHOLDER (fact only user can supply — PLACEHOLDERS.md,",
      "## labelled slots only, never visible page filler)"] + \
      [f"- [PLACEHOLDER: {p}]" for p in u["placeholders"]] + ["",
      "## Questions (max 3, only path-changing; else proceed)"] + \
      ([f"{i}. {q}" for i, q in enumerate(u["questions"], 1)]
       or ["- none: just-do-it mode, assumptions above stand until corrected"]) + ["",
      "## Correction checkpoint",
      "After first artefact: user corrects INFERRED fields in one pass;",
      "corrections overwrite playbook defaults and are recorded.",
      "Enrichment: Exa category research (cited) + free-asset reference",
      "board when available; playbook alone suffices offline.", ""]
    return "\n".join(lines)

def check_project(root):
    root = Path(root); out = []
    def add(rule, msg, f=None):
        out.append({"rule": rule, "severity": "FLOOR",
                    "message": msg, "file": str(f or root)})
    brief_files = [root/n for n in ("BRIEF.md","INTAKE.md",
                   "FIRST-ARTEFACT.md") if (root/n).exists()]
    up = root/"BRIEF-UPSCALED.md"
    thin = False
    for bf in brief_files:
        t = bf.read_text(errors="ignore")
        # strip template scaffolding before judging thinness
        prose = re.sub(r"\|.*\||#{1,6} .*|\[PLACEHOLDER[^\]]*\]|"
                       r"\{\{[^}]+\}\}", " ", t)
        if is_thin(prose):
            thin = True
    if brief_files and thin and not up.exists():
        add("brief.thin",
            f"{root}: thin brief (<25 given facts) without "
            "BRIEF-UPSCALED.md — run tools/brief_upscale.py upscale "
            "before design (Safa failure: empty facts card)")
    if up.exists():
        t = up.read_text(errors="ignore")
        for label in ("GIVEN","INFERRED","PLACEHOLDER","OPTION"):
            if label not in t:
                add("brief.assumptions",
                    f"{up}: missing {label} labelling — every field "
                    "labelled, assumptions in one place", up)
        if META.search(t.split("## Draft copy")[-1].split("## OPTION")[0]):
            add("brief.meta-placeholder",
                f"{up}: meta-placeholder language in draft copy", up)
    for f in sorted(root.rglob("*.html")):
        if "vendor" in f.parts: continue
        t = f.read_text(errors="ignore")
        visible = re.sub(r"<[^>]+>", " ", t)
        if META.search(visible):
            add("brief.meta-placeholder",
                f"{f}: meta-placeholder copy on page "
                f"({META.search(visible).group(0)!r}) — author draft "
                "copy from BRIEF-UPSCALED, placeholders are labelled "
                "fact slots only", f)
    return out


AR_BODY = {
 "studio": ("مديرو العمليات والمؤسسون في شركات من ٢٠ إلى ٢٠٠ موظف يحتاجون أدوات داخلية أو لوحات متابعة",
   "مشاريع تصميم وبناء بنطاق ثابت: أسبوع اكتشاف، خيارات تختار منها، بناء، إطلاق، ورعاية شهرية",
   ["معرفة ما يبنيه الاستوديو ولمن","الحكم على الملاءمة من أول تمرير","بدء محادثة بخطوة تالية واضحة"],
   ["عربي/إنجليزي من اليوم الأول","خيارات مرقّمة يختار منها العميل","ملفات مصدر قابلة للتحرير تُسلَّم لك"],
   ["الخدمات كمشاريع لا كصفات","العملية بمدد واضحة","أسئلة: السعر والمدة والملكية","تواصل بموعد رد واضح"]),
 "commerce": ("متسوقون يعرفون ما يريدون ويتحققون من التوصيل والإرجاع والدفع قبل السعر",
   "تشكيلة مختارة، أسعار شاملة الضريبة، مواعيد توصيل واضحة، وإرجاع بدون مكالمة",
   ["إيجاد المنتج بسرعة","الثقة بالمجموع: الضريبة والتوصيل والدفع","إتمام الشراء أو السؤال عبر واتساب"],
   ["ريال شامل الضريبة","مدى وبطاقات وأقساط","استلام وتوصيل"],
   ["التصنيفات","الأكثر مبيعًا بدون تقييمات مخترعة","التوصيل والدفع والإرجاع","أسئلة شائعة"]),
 "app": ("أشخاص لديهم مهمة متكررة على الجوال وحذفوا آخر تطبيق جعلها أبطأ",
   "مهمة واحدة في ثوانٍ، تعمل بدون اتصال، وبدون جدار حساب قبل القيمة",
   ["رؤية المهمة على شاشة حقيقية","الثقة بالخصوصية والأذونات","التحميل أو الانضمام للتجربة"],
   ["يعمل بدون اتصال أولًا","عربي/إنجليزي","لا حساب قبل القيمة"],
   ["ثلاث لحظات استخدام","الخصوصية بكلمات واضحة","روابط التحميل"]),
}
AR_PROCESS = {
 "studio": ["أسبوع اكتشاف", "خيارات تصميم تختار منها", "البناء والإطلاق", "رعاية شهرية"],
 "commerce": ["تصفح التشكيلة", "تحقق من التوصيل والإرجاع", "ادفع المبلغ شامل الضريبة", "تتبع الطلب"],
 "app": ["افتح التطبيق", "سجّل اللحظة", "واصل بدون اتصال", "زامن عند عودة الاتصال"],
}

# ---- proof: 3 one-liners -> component-planned lite sites ----
# Layout planned section->component (tools/layout_plan.py); standard
# core pages per category built EN+AR, not homepage only.
import sys as _sys
_sys.path.insert(0, str(Path(__file__).resolve().parent))
from layout_plan import plan as _layout_plan, page_inventory as _pages

ACCENT = {"studio": "#175e4c", "commerce": "#9a3412", "app": "#1d4ed8"}
LABELS = {
 "en": dict(who="Who it is for", offer="The offer", process="How it works",
   compare="Compare the shapes", faq="Questions", start="Start",
   range="The range", delivery="Delivery, payment, returns",
   moments="Three moments", screen="The screen", home="Home",
   email="Email", draft="",
   price="[PLACEHOLDER: price]", sample="Sample data shape, labelled"),
 "ar": dict(who="لمن هذا", offer="العرض", process="كيف نعمل",
   compare="قارن الأشكال", faq="أسئلة", start="ابدأ",
   range="التشكيلة", delivery="التوصيل والدفع والإرجاع",
   moments="ثلاث لحظات", screen="الشاشة", home="الرئيسية",
   email="البريد", draft="",
   price="[مؤقت: السعر]", sample="شكل بيانات تجريبي، موسوم"),
}
PAGE_TITLES_AR = {"about":"من نحن","services":"الخدمات","faq":"الأسئلة",
 "contact":"تواصل","privacy":"الخصوصية","terms":"الشروط","404":"غير موجود",
 "shop":"المتجر","product":"منتج","cart":"السلة","checkout":"إتمام الشراء",
 "returns":"الإرجاع","features":"المزايا","download":"التحميل",
 "work":"أعمالنا","process":"العملية"}

def _svg(kind, accent):
    if kind == "workflow":
        nodes = "".join(
          f'<rect x="{20+i*150}" y="70" width="120" height="64" rx="10" '
          f'fill="#fff" stroke="{accent}" stroke-width="2"/>'
          f'<circle cx="{80+i*150}" cy="92" r="10" fill="{accent}"/>'
          f'<rect x="{45+i*150}" y="112" width="70" height="8" rx="4" fill="#cbd5d1"/>'
          + (f'<path d="M{140+i*150} 102h28" stroke="{accent}" stroke-width="3"/>' if i < 2 else "")
          for i in range(3))
        return (f'<svg viewBox="0 0 480 210" role="img" aria-label="workflow diagram">'
                f'<title>Request to approval to report</title>{nodes}'
                f'<rect x="170" y="160" width="140" height="30" rx="8" fill="{accent}"/></svg>')
    if kind == "tile":
        return (f'<svg viewBox="0 0 200 140" role="img" aria-label="product">'
                f'<title>Product visual, own vector</title>'
                f'<rect width="200" height="140" rx="12" fill="#f3e2cf"/>'
                f'<circle cx="100" cy="60" r="32" fill="{accent}"/>'
                f'<rect x="55" y="106" width="90" height="9" rx="4" fill="#8a7a68"/></svg>')
    if kind == "product":
        tiles = "".join(
          f'<rect x="{20+(i%3)*150}" y="{20+(i//3)*110}" width="130" height="92" rx="12" '
          f'fill="{"#f3e2cf" if i%2 else "#e7efe9"}"/>'
          f'<circle cx="{85+(i%3)*150}" cy="{58+(i//3)*110}" r="24" fill="{accent}" opacity="{.45+.1*i}"/>'
          f'<rect x="{45+(i%3)*150}" y="{92+(i//3)*110}" width="80" height="8" rx="4" fill="#8a7a68"/>'
          for i in range(6))
        return (f'<svg viewBox="0 0 480 250" role="img" aria-label="product range">'
                f'<title>Dates and coffee range, own vector scene</title>{tiles}</svg>')
    # phone / dashboard sample
    bars = "".join(f'<rect x="150" y="{70+i*42}" width="{150-i*22}" height="14" rx="7" '
                   f'fill="{accent}" opacity="{1-i*.18}"/>' for i in range(4))
    return (f'<svg viewBox="0 0 480 300" role="img" aria-label="app screen sample">'
            f'<title>Workout log screen, sample data</title>'
            f'<rect x="165" y="18" width="150" height="264" rx="24" fill="#111418"/>'
            f'<rect x="177" y="34" width="126" height="232" rx="14" fill="#fff"/>{bars}'
            f'<circle cx="240" cy="248" r="17" fill="{accent}"/></svg>')

def _css(u):
    kit = Path(__file__).resolve().parent.parent
    base = kit / "scaffolds/marketing-site/assets/layout-components.css"
    css = base.read_text() if base.exists() else ""
    acc = ACCENT.get(u["category"], "#175e4c")
    return (css + f"\n:root{{--lc-acc:{acc}}}\n"
      "body{margin:0;background:var(--lc-ground);color:var(--lc-ink);"
      "font:400 1.0625rem/1.6 'IBM Plex Sans',system-ui,sans-serif}"
      "body:lang(ar){font-family:'IBM Plex Sans Arabic','Geeza Pro',sans-serif;line-height:1.75}"
      "header,footer{max-width:1120px;margin-inline:auto;padding:1rem 1.25rem}"
      "nav{display:flex;gap:.4rem 1.1rem;flex-wrap:wrap;align-items:center}"
      "nav a{display:inline-flex;align-items:center;min-height:44px;color:var(--lc-acc);font-weight:650}"
      "footer{border-top:1px solid var(--lc-line);color:var(--lc-mut)}"
      ".crumb{max-width:1120px;margin-inline:auto;padding:1rem 1.25rem 0;color:var(--lc-mut)}")

def _nav(u, lang, prefix, current="index.html"):
    # links stay inside the locale: home ar/ -> "", inner -> "../"
    link_prefix = "../" if prefix else ""
    if lang == "ar" and prefix == "../":
        link_prefix = ""
    if lang == "ar" and prefix == "../../":
        link_prefix = "../"
    L = LABELS[lang]
    links = [("index.html", L["home"])] + [
        (pg["path"], PAGE_TITLES_AR.get(pg["page"], pg["page"].title())
         if lang == "ar" else ({"faq":"FAQ"}.get(pg["page"], pg["page"].replace("-", " ").title())))
        for pg in _pages(u["category"], "lite")
        if pg["page"] in ("services", "shop", "features", "work",
                          "process", "faq", "contact", "download")]
    items = "".join(
        f'<a href="{link_prefix}{p}"'
        + (' aria-current="page"' if p == current else "")
        + f'>{html.escape(t)}</a>' for p, t in links)
    pattern = {"studio":"split-top","commerce":"utility-main",
               "app":"side-rail"}.get(u["category"],"split-top")
    other = ("../" + current if lang == "ar" and prefix == "../" else
             "../../" + current if lang == "ar" else
             "ar/" + current if not prefix else
             "../../ar/" + current)
    utility = rail = bottom = ""
    if pattern == "utility-main":
        utility = (f'<div class="utility"><a href="{link_prefix}pages/cart.html">'
                   f'{"السلة" if lang=="ar" else "Cart"}</a>'
                   f'<a href="{link_prefix}pages/returns.html">'
                   f'{"الإرجاع" if lang=="ar" else "Returns"}</a></div>')
        rail = ('<div class="rail">' + "".join(
            f'<a href="{link_prefix}pages/shop.html">{x}</a>' for x in
            (["تمر","قهوة","هدايا"] if lang=="ar" else ["Dates","Coffee","Gifts"]))
            + "</div>")
    if pattern in ("side-rail", "utility-main"):
        bl = [("index.html", L["home"])] + [
            (pg["path"], PAGE_TITLES_AR.get(pg["page"], pg["page"].title())
             if lang == "ar" else pg["page"].title())
            for pg in _pages(u["category"], "lite")
            if pg["page"] in ("shop", "features", "faq", "contact")][:3]
        bottom = ('<nav class="bottom-nav" aria-label="Mobile">'
                  + "".join(f'<a href="{link_prefix}{p_}"'
                            + (' aria-current="page"' if p_ == current else "")
                            + f'>{html.escape(t_)}</a>' for p_, t_ in bl)
                  + "</nav>")
    return (f'<header data-nav="{pattern}">{utility}'
            f'<nav aria-label="Main"><strong class="brand">{html.escape(u["name"])}</strong>'
            f'{items}<a href="{other}">{"EN" if lang=="ar" else "العربية"}</a>'
            f'</nav>{rail}{bottom}</header>')

def _footer(u, lang, prefix):
    L = LABELS[lang]
    links = "".join(
        f'<a href="{prefix}{pg["path"]}">'
        f'{html.escape(PAGE_TITLES_AR.get(pg["page"], pg["page"].title()) if lang=="ar" else pg["page"].title())}</a> '
        for pg in _pages(u["category"], "lite") if pg["page"] != "home")
    pattern = {"studio":"giant-wordmark","commerce":"commerce-service",
               "app":"app-download"}.get(u["category"],"editorial-index")
    ar = lang == "ar"
    if pattern == "giant-wordmark":
        body = f'<p class="wordmark">{html.escape(u["name"])}</p>'
    elif pattern == "commerce-service":
        svc = ([("التوصيل","نوافذ توصيل معلنة قبل الدفع."),
                ("الإرجاع","إرجاع بخطوتين، قواعد مكتوبة."),
                ("الدفع","[PLACEHOLDER: payment methods]")] if ar else
               [("Delivery","Windows stated before checkout."),
                ("Returns","Two taps, rules in writing."),
                ("Payment","[PLACEHOLDER: payment methods]")])
        body = ('<div class="services">' + "".join(
            f'<article><h3>{a}</h3><p>{b}</p></article>' for a, b in svc)
            + f'</div><p>{html.escape(u["name"])}</p>')
    elif pattern == "app-download":
        body = (f'<p><strong>{html.escape(u["name"])}</strong></p>'
                f'<div class="badges"><a href="{prefix}pages/download.html">'
                f'{"حمّل التطبيق" if ar else "Download the app"}</a>'
                f'<a href="{prefix}pages/faq.html">'
                f'{"الحالة والدعم" if ar else "Status and support"}</a></div>')
    else:
        body = f'<p>{html.escape(u["name"])}</p>'
    return (f'<footer data-footer="{pattern}">{body}'
            f'<nav aria-label="Footer">{links}</nav></footer>')

def _head(u, lang, title, sub, prefix):
    ar = lang == "ar"
    return f"""<!DOCTYPE html>
<html lang="{lang}"{' dir="rtl"' if ar else ''}><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{html.escape(u['name'])} — {html.escape(title)}</title>
<meta name="description" content="{html.escape(sub)}">
<meta property="og:title" content="{html.escape(u['name'])}">
<meta property="og:description" content="{html.escape(sub)}">
<meta property="og:image" content="/og.png">
<meta property="og:locale" content="{'ar_SA' if ar else 'en_US'}">
<meta property="og:locale:alternate" content="{'en_US' if ar else 'ar_SA'}">
<link rel="alternate" hreflang="en" href="/"><link rel="alternate" hreflang="ar" href="/ar/">
<link rel="alternate" hreflang="x-default" href="/">
<link rel="icon" href="{prefix}favicon.svg">
<link rel="stylesheet" href="{prefix}assets/layout.css">
</head><body>"""

def _faq(u, lang):
    L = LABELS[lang]
    qa = ([("كم تستغرق البداية؟", "أسبوع اكتشاف ثم نطاق ثابت مكتوب."),
           ("من يملك الملفات؟", "أنت. ملفات مصدر قابلة للتحرير تُسلَّم لك."),
           ("السعر؟", "[مؤقت: شكل السعر بعد الاكتشاف]")]
          if lang == "ar" else
          [("How fast can we start?", "A discovery week, then a fixed written scope."),
           ("Who owns the files?", "You do. Editable source handed over."),
           ("What does it cost?", "[PLACEHOLDER: price shape after discovery]")])
    items = "".join(f"<details><summary>{html.escape(q)}</summary>"
                    f"<p>{html.escape(a)}</p></details>" for q, a in qa)
    return (f'<section data-component="faq" class="lc lc-faq">'
            f'<h2>{L["faq"]}</h2>{items}</section>')

def _form(u, lang):
    L, c = LABELS[lang], u["copy"]
    cta = c["cta_ar"] if lang == "ar" else c["cta"]
    return (f'<section id="contact" data-component="booking-form" '
            f'class="lc lc-booking-form"><h2>{L["start"]}</h2>'
            f'<form data-endpoint="" method="post"><label>{L["email"]}'
            f'<input type="email" name="email" autocomplete="email" required></label>'
            f'<button type="submit">{html.escape(cta)}</button>'
            f'<p role="status" aria-live="polite"></p></form>'
            f'<p>{"[مؤقت: بريد التواصل]" if lang=="ar" else "[PLACEHOLDER: contact email]"}</p></section>')

def page(u, lang):
    c, ar = u["copy"], lang == "ar"
    L = LABELS[lang]
    head = c["headline_ar"] if ar else c["headline"]
    sub = c["sub_ar"] if ar else c["sub"]
    cta = c["cta_ar"] if ar else c["cta"]
    aud, off, jobs, feats, secs = (AR_BODY.get(u["category"],
        (u["audience"], u["offer"], u["jobs"], u["features"], u["sections"]))
        if ar else (u["audience"], u["offer"], u["jobs"],
                    u["features"], u["sections"]))
    steps = AR_PROCESS.get(u["category"], u["process"]) if ar else u["process"]
    acc = ACCENT.get(u["category"], "#175e4c")
    cat = u["category"]
    kind = {"studio": "workflow", "commerce": "product"}.get(cat, "phone")
    hero_comp = {"studio": "hero-diagram", "commerce": "hero-media",
                 "app": "hero-media"}.get(cat, "hero-split")
    hero = (f'<section data-component="{hero_comp}" class="lc lc-{hero_comp}">'
            f'<div><h1>{html.escape(head)}</h1><p class="sub">{html.escape(sub)}</p>'
            f'<p><a class="btn" href="#contact">{html.escape(cta)}</a></p></div>'
            f'<figure class="visual">{_svg(kind, acc)}'
            f'<figcaption>{L["sample"]}</figcaption></figure></section>')
    if cat == "commerce":
        names = (["تمر سكري", "قهوة مختصة", "تمر عنبرة", "قهوة عربية"]
                 if ar else ["Sukkari dates", "Specialty coffee",
                             "Anbara dates", "Arabic coffee"])
        cards = "".join(
            f'<article><figure>{_svg("product", acc)}</figure>'
            f'<h3>{html.escape(n)}</h3><p class="price">{L["price"]}</p>'
            f'<button type="button">{"أضف" if ar else "Add"}</button></article>'
            for n in names)
        body = (f'<section data-component="product-cards" class="lc lc-product-cards">'
                f'<h2>{L["range"]}</h2><div class="grid">{cards}</div></section>'
                f'<section data-component="menu-list" class="lc lc-menu-list">'
                f'<h2>{L["offer"]}</h2><p>{html.escape(off)}</p><ul>'
                + "".join(f"<li><span>{html.escape(f)}</span></li>" for f in feats)
                + "</ul></section>")
    elif cat == "app":
        rows = "".join(
            f'<div class="row"><div><h3>{html.escape(j)}</h3>'
            f'<p>{html.escape(off)}</p></div>'
            f'<figure class="visual">{_svg("phone", acc)}</figure></div>'
            for j in jobs)
        body = (f'<section data-component="feature-rows" class="lc lc-feature-rows">'
                f'<h2>{L["moments"]}</h2>{rows}</section>'
                f'<section data-component="dashboard-preview" class="lc lc-screen-preview">'
                f'<h2>{L["screen"]}</h2><div class="screen">'
                f'<div class="bar" style="width:72%"></div>'
                f'<div class="bar" style="width:54%"></div>'
                f'<div class="bar" style="width:38%"></div>'
                f'<p>{L["sample"]}</p></div></section>')
    else:
        row_svg = ("tile", "workflow")
        rows = "".join(
            f'<div class="row"><div><h3>{html.escape(j)}</h3>'
            f'<p>{html.escape(off if i == 0 else j)}</p></div>'
            f'<figure class="visual">{_svg(row_svg[i], acc)}</figure></div>'
            for i, j in enumerate(jobs[:2]))
        timeline = "".join(
            f'<li><span class="when">{"خطوة" if ar else "Step"} {i+1}</span>'
            f'<h3>{html.escape(s)}</h3></li>' for i, s in enumerate(steps[:4]))
        body = (f'<section data-component="feature-rows" class="lc lc-feature-rows">'
                f'<h2>{L["who"]}</h2><p>{html.escape(aud)}</p>{rows}</section>'
                f'<section data-component="process-timeline" class="lc lc-process-timeline">'
                f'<h2>{L["process"]}</h2><ol>{timeline}</ol></section>')
    compare_rows = "".join(
        f'<tr><th scope="row">{html.escape(f)}</th><td>✓</td><td>—</td></tr>'
        for f in feats)
    compare = (f'<section data-component="comparison-table" class="lc">'
               f'<h2>{L["compare"]}</h2><div class="table-wrap"><table>'
               f'<caption>{L["offer"]}</caption><thead><tr>'
               f'<th scope="col">{"المعيار" if ar else "Criterion"}</th><th scope="col">{html.escape(u["name"])}</th>'
               f'<th scope="col">{"المعتاد" if ar else "Usual"}</th></tr></thead>'
               f'<tbody>{compare_rows}</tbody></table></div></section>')
    prefix = "../" if ar else ""
    return (_head(u, lang, head, sub, prefix) + _nav(u, lang, prefix)
            + "<main>" + hero + body + compare + _faq(u, lang)
            + _form(u, lang) + "</main>" + _footer(u, lang, prefix)
            + "</body></html>")

def inner_page(u, lang, pg):
    ar = lang == "ar"; L = LABELS[lang]
    title = (PAGE_TITLES_AR.get(pg["page"], pg["page"].title())
             if ar else ({"faq":"FAQ"}.get(pg["page"], pg["page"].replace("-", " ").title())))
    sub = u["copy"]["sub_ar"] if ar else u["copy"]["sub"]
    prefix = "../../" if ar else "../"
    acc = ACCENT.get(u["category"], "#175e4c")
    if ar and u["category"] in AR_BODY:
        _aud, _off, _jobs, feats, sections = AR_BODY[u["category"]]
    else:
        feats, sections = u["features"], u["sections"]
    steps = AR_PROCESS.get(u["category"], u["process"]) if ar else u["process"]
    kind = {"studio": "workflow", "commerce": "product"}.get(u["category"], "phone")
    secs = []
    for comp in pg["components"]:
        if comp.startswith("hero"):
            secs.append(f'<section data-component="{comp}" class="lc lc-{comp}">'
                        f'<div><h1>{html.escape(title)}</h1>'
                        f'<p class="sub">{html.escape(sub)}</p></div>'
                        f'<figure class="visual">{_svg(kind, acc)}</figure></section>')
        elif comp == "faq":
            secs.append(_faq(u, lang))
        elif comp in ("booking-form", "form"):
            secs.append(_form(u, lang))
        elif comp == "product-cards":
            secs.append(f'<section data-component="product-cards" class="lc lc-product-cards">'
                        f'<h2>{L["range"]}</h2><div class="grid">'
                        + "".join(f'<article><figure>{_svg("product", acc)}</figure>'
                                  f'<h3>{html.escape(title)} {i+1}</h3>'
                                  f'<p class="price">{L["price"]}</p></article>'
                                  for i in range(3)) + "</div></section>")
        elif comp == "gallery-grid":
            secs.append(f'<section data-component="gallery-grid" class="lc lc-gallery-grid">'
                        f'<h2>{html.escape(title)}</h2><div class="grid">'
                        + "".join(f'<figure>{_svg("product", acc)}'
                                  f'<figcaption>{L["sample"]}</figcaption></figure>'
                                  for _ in range(3)) + "</div></section>")
        elif comp == "process-timeline":
            secs.append(f'<section data-component="process-timeline" class="lc lc-process-timeline">'
                        f'<h2>{L["process"]}</h2><ol>'
                        + "".join(f'<li><h3>{html.escape(s)}</h3></li>'
                                  for s in steps[:4]) + "</ol></section>")
        elif comp in ("comparison-table", "table"):
            secs.append(f'<section data-component="{comp}" class="lc"><h2>{L["compare"]}</h2>'
                        f'<div class="table-wrap"><table><caption>{html.escape(title)}</caption>'
                        + "".join(f'<tr><th scope="row">{html.escape(f)}</th><td>✓</td></tr>'
                                  for f in feats) + "</table></div></section>")
        elif comp == "menu-list":
            secs.append(f'<section data-component="menu-list" class="lc lc-menu-list">'
                        f'<h2>{html.escape(title)}</h2><ul>'
                        + "".join(f'<li><span>{html.escape(s)}</span>'
                                  f'<span class="price">{L["price"]}</span></li>'
                                  for s in sections) + "</ul></section>")
        elif comp == "feature-rows":
            secs.append(f'<section data-component="feature-rows" class="lc lc-feature-rows">'
                        f'<h2>{L["offer"]}</h2><div class="row"><div>'
                        f'<p>{html.escape(_off if ar and u["category"] in AR_BODY else u["offer"])}</p></div>'
                        f'<figure class="visual">{_svg("tile", acc)}</figure></div></section>')
        elif comp == "dashboard-preview":
            secs.append(f'<section data-component="dashboard-preview" class="lc lc-screen-preview">'
                        f'<h2>{L["screen"]}</h2><div class="screen">'
                        f'<div class="bar" style="width:66%"></div><p>{L["sample"]}</p></div></section>')
        elif comp == "map-contact":
            secs.append(f'<section data-component="map-contact" class="lc lc-map-contact">'
                        f'<h2>{html.escape(title)}</h2><div class="cols"><div>'
                        f'<p>{"العنوان وساعات العمل تُؤكَّد عند الحجز." if ar else "Address and hours confirmed when you book. [PLACEHOLDER: address]"}</p></div>'
                        f'<figure class="visual">{_svg(kind, acc)}</figure></div></section>')
        elif comp == "cta-band":
            secs.append(f'<section data-component="cta-band" class="lc lc-cta-band">'
                        f'<h2>{html.escape(title)}</h2><p>{html.escape(sub)}</p></section>')
        else:
            secs.append(f'<section data-component="{comp}" class="lc lc-text">'
                        f'<h2>{html.escape(title)}</h2><p>{html.escape(sub)}</p></section>')
    crumb = (f'<nav class="breadcrumb crumb" aria-label="Breadcrumb"><ol>'
             f'<li><a href="{prefix}index.html">{L["home"]}</a></li>'
             f'<li aria-current="page">{html.escape(title)}</li></ol></nav>')
    return (_head(u, lang, title, sub, prefix) + _nav(u, lang, prefix, pg["path"])
            + crumb + "<main>" + "".join(secs) + "</main>"
            + _footer(u, lang, prefix) + "</body></html>")

def _png(rgb, w=1200, h=630):
    raw = b"".join(b"\x00" + bytes(rgb) * w for _ in range(h))
    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xffffffff))
    return (b"\x89PNG\r\n\x1a\n"
            + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(raw, 9))
            + chunk(b"IEND", b""))

def build_site(u, dest):
    dest = Path(dest)
    (dest / "assets").mkdir(parents=True, exist_ok=True)
    (dest / "assets/layout.css").write_text(_css(u))
    (dest / "assets/tokens.css").write_text(_css(u))
    acc = ACCENT.get(u["category"], "#175e4c").lstrip("#")
    rgb = tuple(int(acc[i:i+2], 16) for i in (0, 2, 4))
    (dest / "og.png").write_bytes(_png(rgb))
    pages = _pages(u["category"], "lite")
    urls = []
    for lang in ("en", "ar"):
        base = dest if lang == "en" else dest / "ar"
        base.mkdir(parents=True, exist_ok=True)
        (base / "index.html").write_text(page(u, lang))
        urls.append("/" if lang == "en" else "/ar/")
        for pg in pages:
            if pg["page"] == "home":
                continue
            f = base / pg["path"]; f.parent.mkdir(parents=True, exist_ok=True)
            f.write_text(inner_page(u, lang, pg))
            urls.append(("/" if lang == "en" else "/ar/") + pg["path"])
    (dest / "favicon.svg").write_text(
      '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32">'
      f'<rect width="32" height="32" rx="6" fill="{ACCENT.get(u["category"], "#175e4c")}"/>'
      '<rect x="8" y="8" width="16" height="16" rx="3" fill="#fff"/></svg>')
    own = {"source": "own-vc-pc", "licence": "own", "attribution": "",
           "source_url": "", "mode": "shipped"}
    assets = []
    for rel in ("favicon.svg", "og.png"):
        rec = dict(own, file=rel,
                   sha256=hashlib.sha256((dest / rel).read_bytes()).hexdigest())
        assets.append(rec)
    (dest / "assets-manifest.json").write_text(
        json.dumps({"assets": assets}, indent=2) + "\n")
    (dest / "ASSET-LICENCES.md").write_text(
        "# Asset licences\n\n"
        "| File | Source | Licence | Mode |\n|---|---|---|---|\n"
        "| favicon.svg | own-vc-pc | own | shipped |\n"
        "| og.png | own-vc-pc | own | shipped |\n")
    (dest / "sitemap.xml").write_text(
      '<?xml version="1.0"?><urlset xmlns="http://www.sitemaps.org/'
      'schemas/sitemap/0.9">'
      + "".join(f"<url><loc>{x}</loc></url>" for x in urls) + "</urlset>")
    (dest / "robots.txt").write_text("User-agent: *\nAllow: /\n")
    (dest / "BRIEF-UPSCALED.md").write_text(render(u))
    (dest / "LAYOUT-PLAN.md").write_text(
      f"# Layout plan — {u['name']} ({u['category']}, lite)\n\n"
      + "\n".join(f"- {pg['page']} ({pg['path']} + ar/): "
                  + " -> ".join(pg["components"]) for pg in pages)
      + f"\n\nNavigation: {__import__('layout_plan').nav_plan(u['category'])['recommended']}"
        " (consultation axis, options in BRIEF-UPSCALED.md)"
        f"\nFooter: {__import__('layout_plan').footer_plan(u['category'])['recommended']}"
      + "\n\nGate: tools/layout_plan.py check . "
        "(references/layout-components.md)\n")
    (dest / "PLACEHOLDERS.md").write_text("# Placeholders\n" +
      "\n".join(f"- [PLACEHOLDER: {p}]" for p in u["placeholders"]) + "\n")
    return dest


def proof(outdir):
    briefs = ["website for my studio Safa Works",
              "online shop for dates and coffee",
              "app for logging workouts"]
    out = Path(outdir); results = []
    for b in briefs:
        u = upscale(b, just_do_it=True)
        slug = re.sub(r"[^a-z0-9]+", "-", u["name"].lower()).strip("-")
        site = build_site(u, out/slug/"site")
        (out/slug/"BRIEF-UPSCALED.md").write_text(render(u))
        results.append({"brief": b, "name": u["name"],
                        "category": u["category"], "site": str(site)})
    return results

def fixtures():
    import tempfile
    cases = []
    def check(label, cond): cases.append((label, bool(cond)))
    u = upscale("website for my studio Safa Works")
    check("safa: name GIVEN, studio category",
          u["name"] == "Safa Works" and u["category"] == "studio")
    check("safa: rich fields, <=3 questions",
          len(u["sections"]) >= 5 and len(u["questions"]) <= 3
          and u["copy"]["headline_ar"])
    check("just-do-it: zero questions",
          upscale("shop for shoes", just_do_it=True)["questions"] == [])
    check("commerce/app categories",
          upscale("online shop for dates")["category"] == "commerce"
          and upscale("app for logging workouts")["category"] == "app")
    r = render(u)
    check("render labels GIVEN/INFERRED/PLACEHOLDER/OPTION",
          all(x in r for x in ("GIVEN","INFERRED","PLACEHOLDER","OPTION")))
    check("no invented proof in draft copy",
          not re.search(r"\d+\+?\s*(customers|clients|users)", r, re.I))
    with tempfile.TemporaryDirectory() as td:
        p = Path(td)/"thin"; p.mkdir()
        (p/"INTAKE.md").write_text("# Intake\nwebsite for my studio\n")
        check("thin brief without upscale floors",
              any(f["rule"] == "brief.thin" for f in check_project(p)))
        (p/"BRIEF-UPSCALED.md").write_text(r)
        check("upscaled brief passes thin gate",
              not any(f["rule"] == "brief.thin" for f in check_project(p)))
        (p/"index.html").write_text(
          "<html><body><h1>Safa</h1><p>Facts to be supplied.</p></body></html>")
        check("meta-placeholder page copy floors",
              any(f["rule"] == "brief.meta-placeholder"
                  for f in check_project(p)))
        sites = proof(Path(td)/"proof")
        check("proof: 3 lite sites built",
              len(sites) == 3 and all(
                (Path(s["site"])/"ar/index.html").exists() for s in sites))
        check("proof sites: no meta-placeholder, gate clean",
              all(not check_project(Path(s["site"]).parent)
                  for s in sites))
        import layout_plan
        check("proof sites: layout gate clean (components+pages)",
              all(not layout_plan.check([Path(s["site"])])
                  for s in sites))
        check("proof sites: core inner pages EN+AR built",
              all((Path(s["site"])/"pages/faq.html").exists() and
                  (Path(s["site"])/"ar/pages/faq.html").exists()
                  for s in sites))
    for label, passed in cases:
        print(f"{'ok  ' if passed else 'FAIL'} {label}")
    print(f"brief_upscale fixtures: {sum(p for _,p in cases)}/{len(cases)} passed")
    return 0 if all(p for _, p in cases) else 1

def main(a):
    if "--fixtures" in a: return fixtures()
    if not a or a[0] in ("-h", "--help"): print(__doc__); return 0
    cmd = a[0]
    if cmd == "upscale":
        brief = a[1] if len(a) > 1 else ""
        if not brief: print(__doc__); return 2
        name = a[a.index("--name")+1] if "--name" in a else None
        u = upscale(brief, name=name, just_do_it="--just-do-it" in a)
        if "--json" in a: print(json.dumps(u, indent=1, ensure_ascii=False))
        elif "--out" in a:
            out = Path(a[a.index("--out")+1]); out.write_text(render(u))
            print(f"upscaled: {u['name']} ({u['category']}) -> {out}; "
                  f"questions={len(u['questions'])} placeholders="
                  f"{len(u['placeholders'])}")
        else: print(render(u))
        return 0
    if cmd == "check":
        fnd = check_project(a[1])
        if "--json" in a: print(json.dumps(fnd, ensure_ascii=False))
        else:
            for f in fnd: print("FLOOR", f["rule"], f["message"])
            print(f"{len(fnd)} brief findings")
        return 1 if fnd else 0
    if cmd == "proof":
        for r in proof(a[1] if len(a) > 1 else "benchmarks/brief-upscale"):
            print(f"{r['brief']!r} -> {r['name']} ({r['category']}) {r['site']}")
        return 0
    print(__doc__); return 2

if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
