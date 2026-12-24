# Arabic capability (EN/AR)

Arabic is authored as Arabic, never generated image text, never
machine-translated slogan cadence. No reviewer = UNVERIFIED, labelled.

## Glossary
| EN | AR (draft, reviewer confirms) |
|---|---|
| Studio | استوديو |
| Products | المنتجات |
| Services | الخدمات |
| Contact us | تواصل معنا |
| Get started | ابدأ الآن |
| Learn more | اعرف المزيد |
| Home | الرئيسية |
| About | من نحن |
| Pricing | الأسعار |
| Sign in | تسجيل الدخول |
| Sign up | إنشاء حساب |
| Dashboard | لوحة التحكم |
| Settings | الإعدادات |
| Search | بحث |
| Submit | إرسال |
| Cancel | إلغاء |
| Save | حفظ |
| Error | حدث خطأ |
| Success | تم بنجاح |
| Privacy policy | سياسة الخصوصية |
| Terms | الشروط والأحكام |
| Download | تحميل |
| Book a call | احجز مكالمة |
| Our work | أعمالنا |
| Case studies | دراسات حالة |
| Changelog | سجل التغييرات |
Client terms (product names, refusals, voice words) go in the
project glossary with owner-approved spelling; transliteration of
names is a human decision.

## Reviewer checklist
- [ ] Native reviewer named; verdict + date in DECISION-LOG.md
- [ ] Headlines read as Arabic, not translated English cadence
- [ ] Numbers/dates: Western vs Arabic-Indic digits decided per market
- [ ] RTL mirroring: nav, reading order, directional icons, alignment
- [ ] LTR islands: code, URLs, emails, product names where intended
- [ ] Type covers Arabic at real sizes; line-height for diacritics
- [ ] Forms: labels, errors, success states in Arabic, tested live
- [ ] hreflang/canonical EN+AR; OG Arabic renders shaped correctly

## Shaping-safe rendering
Naive SVG <text> breaks Arabic shaping. Two proof routes, in order:

1. **Chromium (default):** `tools/arabic_render.py "…" --out proof.png`
   renders real HTML (`lang=ar dir=rtl`, host Arabic default font per
   the font contract — Inter for Latin, Plex only if opted in) and
   screenshots it via Playwright/Chromium. Chromium shapes Arabic
   correctly; no Pillow/RAQM/font file needed.
2. **Pillow+RAQM:** fallback when Chromium is absent — discovers a
   host Arabic font (Noto Arabic/Naskh, fontconfig) and verifies
   its cmap coverage before rendering; `--route pillow --font
   <arabic.ttf>` proofs a specific file. Fails closed on missing
   RAQM or unproven coverage (tofu).

`tools/arabic_render.py --check` reports which route is available
(Chromium via `tools/screenshot.py --check`, which finds Playwright
in `.venv`/`venv`/system and prints the one-command setup if absent).
If neither route is available: UNVERIFIED (exit 2), do not ship
broken-shaped text. Optional deps for the marketing-site profile are
printed by `./install.sh --profile=marketing-site` (never installed
silently, no sudo).

## Content pipeline (EN → AR)
1. Copy approved EN first (copywriting-voice), strings extracted to
   content.json keys — no hard-coded strings in templates.
2. AR authored per key by Arabic writer/reviewer using glossary;
   untranslated keys ship as Arabic-only placeholders
   `[مؤقت: … — بانتظار مراجعة عربية أصيلة]`, never machine-translated
   silently and never mixed latin/Arabic in one bracket (bidi scramble;
   rtl_check `rtl.bidi-placeholder` floors it — isolate a latin token
   that must stay with `<bdi>`/dir=ltr/U+2066…U+2069).
3. `ar/` routes mirror EN structure; hreflang en/ar/x-default both
   ways; sitemap lists both. Inner pages get `ar/pages/` equivalents
   at same depth — enforced by nav_check `nav.locale-parity` Floor
   (AR home + EN-labelled inner links is not bilingual). Scaffold
   ships `ar/pages/` for every EN page; JS-generated strings
   (form status, pagination, filters) localise by `document.lang`.
4. Gates: rtl_check, screenshot.py AR desktop+mobile, reviewer
   checklist above. No reviewer = UNVERIFIED at launch gate.

## Mirror/formatters

Gate artefact: templates/LANGUAGE-BRIEF.md. Register:
references/process-articles-adoption.md.

| Mirror in RTL | Never mirror |
|---|---|
| Nav/reading order, alignment, drawer side | Logo, brand marks |
| Directional icons (back/forward, progress) | Media playback controls, clocks |
| Table column order, form label side | Charts/axes, maps, phone numbers |
| Breadcrumb + pagination direction | Code, URLs, IDs (LTR islands) |

- **Formatter pinning:** digits (Western vs Arabic-Indic), calendar
  (Gregorian/Hijri), money (currency, placement, VAT-inclusive),
  percent/separators decided once in the language brief and produced
  by a pinned locale formatter (e.g. Intl `ar-SA`), never hand-rolled
  string surgery per component.
- **No letter-spacing on Arabic** — tracking breaks letter joining
  (`rtl.arabic-letter-spacing` Floor); latin eyebrows may track,
  Arabic headings never do.
- **Untranslated = visible:** placeholder, alt, aria-label, title,
  meta/OG, errors, empty states, email and PDF strings are strings
  too. Untranslated keys ship only as Arabic-only placeholders;
  English leftovers in attributes are launch blockers, not polish.
- **Bidi fixtures** (must render correctly before launch): AR +
  latin brand in heading, AR + number/price in button, AR +
  URL/email in paragraph, placeholder/alt/aria-label with mixed
  direction, meta description with latin token isolated.
- **og:locale/hreflang parity** per page pair (`launch.og-locale-
  parity` Floor): own locale + alternate + x-default both ways.
- **Email/PDF RTL:** `lang`/`dir` on the document, tables mirror,
  Arabic font embedded, shaping proof rendered — a PDF that shapes
  Arabic wrong is a broken artefact, not a font issue.

## i18n single source
One template + docs/_i18n/{en,ar}.json ({{t:key}}, parity floored); derived counts, Arabic-Indic AR; Astro/Hugo pattern, no new toolchain.
