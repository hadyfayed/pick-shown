# Layout + component system — no text everywhere

Failure (hady, 2026-12-21): "it always goes text over where
with no layouts or diff components." Measured: 3 brief-upscale
proof sites = same skeleton, 103–183 words, 4 sections, 15–17
list items, 2 component types (text+form), 0 media/diagram/
table, 4/5 units text-only. Scaffold home: 0 sections. Taste
variant Y: 499 words, 3 types, 0 media. Copy gates passed;
layout had no gate. Now it does.

## Rule

Plan before build: `tools/layout_plan.py plan --category <cat>`
maps each section to a distinct component. Marketing page:
>=4 component types, <=40% text-only sections, >=1 media/
diagram, >=1 interactive, no two adjacent same component,
copy budget per component. Detector `layout.*` (6 rules):
text-density + component-variety Floor; repeated-section,
no-media, no-interactive, wall-of-text Reflex
(`layout-allow: <client-tied reason>` in file overrides Reflex).

## Components

Markup: `<section data-component="NAME" class="lc lc-NAME">`.
CSS: `scaffolds/marketing-site/assets/layout-components.css`
(semantic, logical properties/RTL, dark tokens, 44px targets,
focus-visible, reduced-motion, visible at rest). EN/AR: same
component, Arabic copy authored to the same budget (Arabic
usually shorter — do not pad), numbers/prices bidi-isolated.

| Component | When | Content shape | Copy budget | Slop risk |
|---|---|---|---|---|
| `hero-split` | claim + evidence side by side | h1<=9w, sub<=24w, CTA, evidence panel | 45w | generic split with stock photo |
| `hero-media` | product/place is the argument | h1, sub, CTA, real media/diagram | 40w | stock hero image |
| `hero-diagram` | workflow/system is the argument | h1, sub, CTA, own SVG diagram | 40w | fake dashboard mock |
| `hero-type` | voice/identity-led, no honest media yet | h1<=7w, sub, CTA, type scale does work | 35w | empty minimalism |
| `nav` | every page | brand, <=6 links, one CTA, lang switch | 12w | mega-menu theatre |
| `feature-rows` | unequal features, each needs a visual | alternating row: title<=6w, <=30w, visual | 90w | identical 3-card grid in disguise |
| `process-timeline` | ordered steps with durations | 3-6 steps: label, <=14w, duration slot | 70w | numbered circles, no durations |
| `comparison-table` | buyer compares options/shapes | table: rows=decision criteria, cols=options | 80w | invented competitor claims |
| `pricing` | price shape known or placeholder-labelled | tiers or table + toggle if real | 70w | fake prices/ratings |
| `faq` | objections with short answers | details/summary, answer<=45w | 160w | SEO filler questions |
| `stats-band` | real, dated, sourced numbers only | 2-4 stats + source/date or placeholder label | 30w | invented metrics = floor |
| `proof-strip` | real clients/logos only | named logos + permission; else omit | 10w | fake logo wall = floor |
| `gallery-grid` | work/products/places to judge visually | figures + captions<=8w, alt text | 50w | stock-photo grid |
| `product-cards` | catalogue items with price slot | card: media, name, price slot, action | 60w | identical cards, fake ratings |
| `menu-list` | menu/services with prices slot | grouped list rows: name, <=10w, price slot | 90w | wall of items, no grouping |
| `booking-form` | book/contact/lead is the conversion | labelled fields, status region, honest endpoint | 40w | fake success, form theatre |
| `dashboard-preview` | real product state shape | labelled sample data, real fields/states | 50w | fake dashboard = slop floor |
| `map-contact` | visit/call decision | address/hours slots, map or directions link | 40w | embedded map tracking |
| `testimonial` | real named quote only | quote<=35w, name, role, date; else omit | 45w | invented testimonial = floor |
| `cta-band` | one next step, restated | line<=10w + CTA + risk reducer | 25w | gradient band + hype |
| `footer` | every page | sitemap groups, legal slots, lang | 40w | link dump |
| `table` | structured facts | caption, th scope, <=6 cols | 90w | table for layout |
| `form` | input is the job | labels, autocomplete, error association | 40w | placeholder-as-label |
| `diagram` | system/flow explained visually | own SVG, title/desc, <=7 nodes | 30w | decorative nodes |
| `media` | photo/illustration with licence record | figure, alt, caption, licence in manifest | 20w | unlicensed stock |
| `text` | editorial/prose genuinely needed | <=2 paragraphs, <=120w, then break | 120w | wall of text default |

Proof components (stats-band, proof-strip, testimonial,
dashboard-preview) ship only with real/dated/labelled-sample
data; invented proof is already a slop Floor. Omit > fake.

## Category recipes (visibly different skeletons)

- **studio**: hero-diagram → feature-rows → process-timeline → comparison-table → faq → booking-form
- **saas**: hero-split → process-timeline → dashboard-preview → comparison-table → pricing → faq → cta-band
- **commerce**: hero-media → product-cards → menu-list → comparison-table → faq → cta-band
- **clinic**: hero-split → menu-list → map-contact → booking-form → faq
- **restaurant**: hero-media → menu-list → gallery-grid → map-contact → cta-band
- **app**: hero-media → feature-rows → dashboard-preview → comparison-table → faq → cta-band
- **portfolio**: hero-type → gallery-grid → process-timeline → booking-form
- **event**: hero-media → form → process-timeline → comparison-table → faq
- **generic**: hero-split → feature-rows → process-timeline → faq → booking-form

Planner keyword-maps free section lists too and breaks
adjacent duplicates. Hierarchy rhythm: alternate dense
(table/cards) with light (cta/timeline), one hero, one
conversion component near end, media before the fold ends.

## Imagery/diagram quota

Media = own SVG diagram (VectorCraft/code), VC/PC composite,
or licence-recorded free asset (free-assets.md) — never
decorative stock, never fake dashboard. Diagram <=7 nodes,
`<title>`/`<desc>`, labels real words EN+AR (SVG text shaped
or HTML labels beside SVG in RTL).

## Standard pages (not onepager by default)

Universal: home, about, services + detail, pricing, FAQ,
contact, blog + post, careers, privacy, terms, search, 404;
auth where product. Category standards in
`tools/layout_plan.py pages --category X --depth lite|standard`:
commerce shop/category/product/cart/checkout/account/orders/
wishlist/returns/shipping/guide; SaaS features/integrations/
docs/changelog/status; app features/download/docs/changelog/
onboarding; studio work/case/process/team; clinic doctors/
booking/insurance/departments; restaurant menu/reservations/
locations/catering; event schedule/speakers/tickets/venue/
gallery; real-estate listings/detail/agents; education
courses/detail/admissions; nonprofit donate/programs/impact;
government services/forms/tenders/accessibility.
Lite = core pages only, labelled; standard = full set;
onepager only when explicitly picked. Every page has a
component recipe, nav/footer/sitemap/breadcrumb, EN+AR parity.
Missing standard page = `layout.page-inventory` Floor unless
`PAGE-WAIVERS.md` records page + reason.

## Navigation: designed axis per project

Patterns: split-top, centered-logo, utility-main (+category
rail), mega-menu, transparent-hero, side-rail, bottom-nav
(mobile), drawer/fullscreen, sticky-subnav, search-first,
category-rail, command-palette, footer-nav. Planner:
`tools/layout_plan.py nav --category X` (category + page count
+ device; anti-convergence across projects). Consultation:
numbered nav options shown as images, recommendation labelled
only, user picks; pattern recorded in DESIGN.md / OPTIONS.md /
LAYOUT-PLAN.md as `data-nav="PATTERN"` in markup. Gates:
`layout.nav-default` Reflex (default header everywhere),
`layout.nav-lang` Floor (no EN/AR switcher), nav_check floors
dead links / missing aria-current / breadcrumb. Mobile nav
reachable in <=2 taps; language switcher placement mirrors
in RTL. Proof: studio split-top, commerce utility-main +
rail + bottom-nav, app side-rail + bottom-nav.

## Footer: designed axis per project

Patterns: giant-wordmark, editorial-index, cta-merged,
minimal-line, newsletter-led, contact-map, commerce-service
(delivery/returns/payment), app-download, inverted, pattern,
arabic-type, status-time. Planner:
`tools/layout_plan.py footer --category X`; anti-convergence
demotes the last project's pattern (projects register).
Consultation: numbered footer options shown as images,
recommendation labelled only, user picks; `data-footer`
recorded in DESIGN.md / LAYOUT-PLAN.md. Legal/payment/social
slots only real. Gate: `layout.footer-default` Reflex for
generic links+copyright with no identity element. Proof:
studio giant-wordmark, commerce commerce-service,
app app-download.
