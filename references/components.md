# Marketing components catalog

Source: `scaffolds/marketing-site/assets/components.css|js`
(zero-dependency, token variables, logical properties for RTL,
`prefers-reduced-motion` respected). Proven in sofax-recreate
capability test (structure only; copy/assets placeholder).

| Component | Markup hook | Notes |
|---|---|---|
| Sticky nav + burger | `.nav .burger #menu` | aria-expanded, mobile collapse |
| Hero + email capture | `.hero form[data-endpoint]` | empty endpoint = placeholder, never fake success |
| Feature cards | `.cards article` | 3-col → 1-col |
| Split checklist | `.split .check .panel` | image panel placeholder |
| Pricing toggle | `#billing [data-m][data-y]` | monthly/yearly swap |
| Testimonial slider | `.slider .slide #prev #next` | keyboard-focusable buttons; no autoplay |
| FAQ | `details/summary` | native accordion |
| CTA + app badges | `.cta` | badge placeholders, licence-checked assets only |
| Footer sitemap | `.footer-sitemap` grouped columns | full IA, same route list as sitemap.xml |
| Breadcrumb | `.breadcrumb ol` in inner-page hero | aria-label, last item aria-current=page, RTL separator |
| Pagination | `.pagination` labelled nav | aria-current page item, rel prev/next, disabled = span |
| Prev/next + related | `.prev-next` + `.related` | detail pages; target titles as link text |
| Listing search/filter | `form.listing-tools` GET + `[data-filter-item]` | URL state, JS progressive enhancement, empty state |
| Active state | `.nav a[aria-current]` | styled from attribute, never visual-only .active |
| Auth standalone | `.auth-head` minimal header | no primary nav/footer sitemap/breadcrumb |
| Reveal motion | `.reveal` + IntersectionObserver | legacy fade-up; prefer `data-scroll` below |
| Scroll animation | `[data-scroll]` variants + stagger | see below |

## Scroll animation (`data-scroll`)

Template-grade entrance system, zero-dependency, one
IntersectionObserver shared with `.reveal`.

```html
<h2 data-scroll="up">…</h2>
<div class="cards" data-stagger="90">
  <article data-scroll="up">…</article>   <!-- delays 0/90/180ms -->
  <article data-scroll="up" data-delay="300">…</article> <!-- own wins -->
</div>
<div class="panel" data-scroll="start" data-duration="900">…</div>
<blockquote data-scroll="blur" data-scroll-repeat>…</blockquote>
```

- Variants: `fade` (any unknown value), `up`, `down`, `start`, `end`
  (logical — mirrored in RTL; `left`/`right` are aliases of
  start/end), `zoom` (scale .94), `blur` (blur 10px + rise).
- `data-delay` / `data-duration` in ms per element; parent
  `data-stagger="ms"` steps direct animated descendants.
- Once by default (unobserved after entering); `data-scroll-repeat`
  re-hides on exit and replays on re-entry.
- Tokens: `--motion-dur` (.7s), `--motion-ease`
  (cubic-bezier(.22,1,.36,1)), `--motion-dist` (24px) — override per
  project from DESIGN.md tokens, don't invent parallel values.
- A11y/no-JS rules (hard): hidden state exists only under
  `html.js-anim` (set by components.js; add
  `<script>document.documentElement.classList.add('js-anim')</script>`
  in `<head>` to avoid any flash) — no-JS and print render fully
  visible. `prefers-reduced-motion` forces final state, no
  transforms only, content visible at rest. Animation is
  transform/opacity/filter only = no layout shift. Never gate
  content, focus, or meaning on animation completing; don't combine
  Keep distances/durations subtle (motion-design skill rules).
- Screenshots: tools/screenshot.py scrolls through, then forces the
  final state, so repeat-mode/staggered elements still render.

Round 2 additions (sofax gap fix): mega-menu `.has-mega .mega`
(hover/focus/click, aria-expanded), tabs `.tabs [role=tab]`
(arrow-key nav), carousel `.carousel .car-track .dots`
(swipe/dots/prev-next, RTL-aware), modal/video `dialog.modal
[data-modal]`, parallax `.parallax[data-parallax]` (reduced-motion
off), inner pages `pages/{blog,blog-post,team,portfolio,service,
faq,pricing,auth,404,coming-soon}.html`, forms post to
`data-endpoint` with real status, analytics `kitTrack/[data-event]`
placeholder hook. Imagery: references/imagery.md. Screenshot:
tools/screenshot.py (Playwright, fail-closed UNVERIFIED).
Launch recipes: references/launch-recipes.md.

Round 3 (sofax gap round 3): scroll animation system above
(`data-scroll` variants/stagger/repeat, no-JS-visible, RTL-logical,
reduced-motion final state); `.reveal` unified into the same
observer and made no-JS-safe (was opacity:0 unconditionally);
screenshot.py forces final state after scroll-through.

Round 4 (navigation patterns, references/navigation.md): breadcrumb,
pagination, prev/next, related, footer-sitemap, listing
search/filter, auth-standalone, aria-current active states added to
scaffold CSS/JS + inner pages; `tools/nav_check.py` gates dead
links/orphans/breadcrumb/aria-current/pagination in detector.
Scaffold passes nav_check 0/0; Northloop recreate floors on
visual-only .active / missing breadcrumb — the gap this round
exists to catch.

## Agentic components

Browse before inventing (Setproduct vocabulary article, own words):
`tools/vocabulary.py list|search|show` over
`references/vocabulary.json` — exact names, aliases, props, states,
a11y, RTL, example per entry. Compose named parts so diffs read as
imports+props; hand-rolled control needs recorded justification.
Vocabulary gives consistency/inherited a11y/reviewability, not
taste: direction, hierarchy, schema stay consulted human picks.
External registries (shadcn namespace, BoardUI-class MCP) are
per-project stack-router decisions: pinned, licence + telemetry
checked (telemetry off), Pro/paid items description-only until
human licence pick, session restart after MCP connect, agent
writing its own toggle = lost tools, restart.

Agentic set (own patterns in manifest, chat-metaphor cost stated —
canvas/queue products adapt, not copy): Composer (+attachments
with per-file progress), AgentThinking (no fake %), TaskList,
AgentProgress (waiting-human named), AgentLimits (token/context
meter, text values), Questionnaire (one step, skip real),
ResearchTrail (opened vs cited, no invented sources),
PermissionMode (scope in words, revoke reachable),
GenerationFrame (status + alt required). Streaming states use
throttled polite live regions; reduced-motion final state.

## Catalog schema

Per adopted library record: `base` (base-ui/aria/radix/ark/reka/bits/kobalte/web-component), direction provider + logical-class rule, locale/i18n depth, token format (CSS vars/theme object/seed-map-alias/recipes), licence gate (MIT/Apache/PrimeUI-eligibility/Pro), agent endpoint (skill/MCP/registry/llms.txt pinned). Paths: React→shadcn Base/Aria, Vue→Nuxt UI, Svelte→Bits, Solid→Kobalte, multi→Ark+Park, no-build→Web Awesome. Detail: references/frontend-landscape.md.
