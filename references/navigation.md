# Navigation patterns

Evidence base: Sofax sitemap audit (40 routes — breadcrumb hero on
inner pages, mega-menu, footer sitemap, blog pagination/search/filter,
prev/next + related, standalone auth, active states) and the Northloop
recreate (capability proof; structure only, own copy/assets). Northloop
shipped the routes but not the wayfinding — no breadcrumb, no
`aria-current` — which is exactly the silent-skip class
`tools/nav_check.py` now floors. Components:
`scaffolds/marketing-site/assets/components.css|js`, catalogued in
[components.md](components.md). Gate: `nav_check.py` in
`tools/detector.py` (static HTML; JS-rendered nav = UNVERIFIED there,
verify in the browser harness).

## Decide first (human-in-the-loop, intake)

One-page vs multi-page is an intake decision, never a default
(AGENTS step 0). Present options + trade-offs, user picks, record in
DECISION-LOG:

| Shape | Fits | Costs |
|---|---|---|
| One-page (anchor nav) | single offer, campaign, coming-soon | SEO/share per topic weak; anchor ids are the sitemap — every nav anchor must exist (dead-anchor Floor) |
| Multi-page (routes) | services/products/blog, EN/AR mirror, >~6 topics | IA + breadcrumb + footer sitemap + sitemap.xml maintenance |
| Hybrid (one-page home + inner routes) | most marketing sites (Sofax/Northloop shape) | two nav modes to keep consistent: anchors on home, routes elsewhere, same labels |

Ask: how many topics now / in a year? blog or docs? auth/app area?
languages? Who updates pages? Route list is an inventory artefact —
40 routes is normal; discovering them at build time is the failure.

## Primary nav

- One `<nav aria-label="Main">` (localized label in AR) inside
  `<header>`; logo links home and is not the only home route.
- ≤7 top items; more = mega-menu or footer carries the long tail.
  Labels are the user's words from COPY.md, identical in nav, footer,
  breadcrumb, and page `<h1>` (mismatched labels = lost user).
- Primary CTA (sign in / start) visually distinct, last in order.
- Language switcher is a link to the mirrored route (hreflang pair),
  labelled with the target language's own name (العربية / English).

## Mega-menu

`.has-mega .mega` (scaffold): grouped columns with headings, each
group = one IA branch; opens on hover, focus-within, and click
(`aria-expanded` on the trigger); Esc closes and returns focus;
never hover-only. Column headings are not links unless the branch
has a landing page. On mobile it collapses to stacked groups inside
the mobile menu — same links, no separate mobile IA. Every mega
link is a real route (dead-link Floor applies).

## Breadcrumb (inner-page hero)

Pattern from Sofax: breadcrumb sits in the inner-page hero, above
the `<h1>`: `Home / Section / Page`.

```html
<nav class="breadcrumb" aria-label="Breadcrumb"><ol>
  <li><a href="../index.html">Home</a></li>
  <li><a href="blog.html">Blog</a></li>
  <li aria-current="page">Post title</li>
</ol></nav>
```

- Ordered list, separators via CSS `::before` (logical: mirrors in
  RTL; use `/` or a chevron that flips — never a physical arrow
  glyph baked into text).
- Last item is text, not a link, with `aria-current="page"`.
- Required on deep/detail pages (detector Floor), expected on
  shallow inner pages (Reflex — override only with recorded reason,
  e.g. a single-level landing page). Home, auth, 404, coming-soon
  are exempt (standalone, below).
- Trail mirrors the IA, not the click history. AR label:
  `aria-label="مسار التنقل"`.

## Active states

- The nav link to the current page carries `aria-current="page"`;
  a section parent (Blog while reading a post) carries
  `aria-current="true"`. Exactly one `="page"` per nav.
- Style from the attribute — `.nav a[aria-current]` — never a
  visual-only `.active` class (detector Floor: sighted-only state).
- Static markup is truth; scaffold JS only repairs a missing
  `aria-current` at runtime, it does not replace correct markup
  (detector reads static HTML).

## Pagination, search, filter (listings/blog)

```html
<form class="listing-tools" role="search" method="get" action="blog.html">
  <label>Search <input type="search" name="q"></label>
  <label>Topic <select name="topic">…</select></label>
  <button>Filter</button>
</form>
<nav class="pagination" aria-label="Blog pages">
  <a href="?page=1" rel="prev">Previous</a>
  <a href="?page=1">1</a>
  <a href="?page=2" aria-current="page">2</a>
  <a href="?page=3" rel="next">Next</a>
</nav>
```

- Pagination is a labelled `<nav>` (Floor if unlabelled), current
  page `aria-current="page"`, prev/next carry `rel` + text labels
  (not bare ‹ ›). Disabled prev/next = `<span aria-disabled>`, not
  a dead `href="#"`.
- Search/filter is a real GET form: works without JS, state lives
  in the URL (shareable, back-button safe); JS filtering is
  progressive enhancement only. Empty result state is copy, not a
  blank grid. Filter controls are labelled (frontend-lint Floor).
- Page size and sort are intake/content decisions; record them.

## Prev/next + related (detail pages)

- `<nav class="prev-next" aria-label="More posts">` with
  `rel="prev|next"` and the target titles as link text (not just
  "Previous"). Order matches the listing order; ends of the series
  omit or disable, never wrap silently.
- Related: `<section class="related">` with heading, 2–4 items,
  same card component as the listing. Related is editorial or
  same-section — never random filler labelled related.

## Footer sitemap

Footer repeats the full IA in grouped columns (`.footer-sitemap`,
`aria-label="Sitemap"`): every public route reachable from footer
or primary nav or `sitemap.xml` — an unreachable page is a detector
Floor (`nav.orphan`). Footer also carries legal/secondary routes
(privacy, terms, contact) that primary nav omits. Column headings
match nav labels. The XML sitemap and the footer sitemap are the
same route list; update both when a route lands (launch gate).

## Mobile menu

Burger button with `aria-expanded` + `aria-controls` (Floor without
`aria-expanded`), menu is the same `<nav>` restyled — no duplicate
link list to drift. Opens/closes without trapping scroll; Esc
closes; focus returns to the burger. Mega groups stack. Tap
targets ≥44px. No-JS: nav links still reachable (menu visible or
footer sitemap carries every route).

## Auth standalone

Sign-in/up/reset pages are standalone: minimal header (logo →
home, one "back" link), no primary nav, no mega-menu, no footer
sitemap, no breadcrumb. Rationale (Sofax pattern): one job, no
exits competing with the form, smaller attack/accident surface.
Detector exempts auth/404/coming-soon from breadcrumb/orphan/footer
rules for this reason — but their links still must not be dead:
sign-up/reset routes exist or are labelled placeholders, never
`href="#"`. Post-auth app navigation is a separate IA decision
(intake), not the marketing nav with extra items.

## RTL

Nav order, breadcrumb separators, prev/next direction, and
pagination mirror with `dir=rtl` via logical properties only
(`rtl_check.py` floors physical utilities). "Previous" in RTL
points inline-start visually — use text labels + logical CSS,
never hard-coded ←/→ in markup. Numbers in pagination are LTR
islands where needed. AR nav labels are authored Arabic
(references/arabic.md), reviewer or UNVERIFIED.

## Detector rules (`tools/nav_check.py`, in detector)

| Rule | Severity | Fires when |
|---|---|---|
| `nav.dead-link` | Floor | internal href → no file, `#id` → no such id, or bare `href="#"` |
| `nav.orphan` | Floor | page unreachable from header nav / footer / sitemap.xml (standalone exempt) |
| `nav.breadcrumb` | Floor deep / Reflex shallow | inner page without breadcrumb; present but unlabelled or last item lacks `aria-current="page"` |
| `nav.aria-current` | Floor | nav self-link unmarked, visual-only `.active`, duplicate or wrong-page `aria-current="page"` |
| `nav.pagination` | Floor | pagination/prev-next nav unlabelled; numbered pagination without current item |
| `nav.mobile-menu` | Floor | menu toggle without `aria-expanded` |
| `nav.footer` | Reflex | inner page without footer nav/sitemap |

Fixtures: `tools/fixtures/nav/{good,bad}` (`nav_check.py --fixtures`).
A pass is static-markup evidence only — keyboard order, focus
visibility, and JS menus still need the browser harness
(tests/, quality-gates skill).
