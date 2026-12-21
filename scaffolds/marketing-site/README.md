# Marketing-site scaffold (zero-dependency static)

Stamp: `python3 tools/scaffold.py <project> --path marketing-site`
copies this into `projects/<project>/site/` (local-only).
Stack is an intake decision: this static baseline is the floor;
Astro/Next/etc. replace it only when intake picks them (record in
DECISION-LOG). EN `/` + AR `/ar/` routing, RTL mirroring, hreflang,
OG, sitemap/robots, tokens wired from `tokens/generated/tokens.css`
(copy at stamp time), content in `content.json` (CMS hook: replace
the fetch in `assets/app.js` with your CMS endpoint), form hook:
`data-endpoint="/api/..." data-placeholder-endpoint="true"` on forms
(launch-recipes contract: 2xx/422/429/network handled for real;
placeholder endpoint labelled in page, never fake success). AR inner
pages ship for every EN page (`ar/pages/`, nav.locale-parity gate);
Arabic copy is placeholder-labelled UNVERIFIED until a reviewer signs. Harness: point
`tests/` Playwright baseURL at a static server for this folder;
baselines captured on first pinned run (UNVERIFIED until then).
Verify: `python3 tools/launch_check.py projects/<project>/site` +
`python3 tools/nav_check.py projects/<project>/site` (navigation:
references/navigation.md)

Optional components: `assets/components.css` + `assets/components.js`
(nav/burger, hero (start-aligned), feature rows, split
checklist, pricing toggle, integrations grid, testimonial slider, FAQ
accordion, CTA, footer, scroll animation (`data-scroll` variants +
stagger, transform-only reveal), reduced-motion + RTL-safe
logical properties). Catalog: `references/components.md`. Copy only
sections the intake path needs; placeholder copy is a starting state only — route real copy through `copywriting-voice` (TONE.md + COPY.md) before build; `tools/copy_check.py` floors placeholder headlines/meta.
