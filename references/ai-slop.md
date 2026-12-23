# AI slop: tells, our audit, enforcement

Exa sweep 2026-12-21 (6 lite searches, **$0.024**). Own-words
synthesis; sources at end. Core mechanism: slop is a **cluster of
unchosen defaults** — model prior + starter template + component
library + copy formula + skeleton all pointing one way. Inter,
cards, or bento are not slop alone; they read AI when nothing about
the subject explains them. Banning today's defaults without forcing
subject-specific decisions creates the next house style (cream +
terracotta + italic serif, Space Grotesk, acid-on-black, decorative
section numbers are already second-order tells).

## Tell taxonomy (condensed)

- **Visual:** purple/blue gradient + gradient text, glow blobs,
  glass everywhere, decorative grid/noise, cream/terracotta,
  same radius+border+soft shadow on everything, Inter/Geist for
  every role, icon-in-tinted-square per feature, fake dashboard/
  sparklines, generic stock/3D shapes.
- **Layout:** centred hero (badge→headline→sub→2 buttons→logos),
  fixed skeleton hero→logos→features→testimonials→pricing→FAQ→CTA,
  3/6 identical cards, bento after hero, cards-in-cards, uniform
  gaps, giant unsourced stats, logo marquee, decorative eyebrows/
  section numbers, oversized headline + weak hierarchy.
- **Copy:** delve/elevate/unlock/empower/leverage/streamline/
  supercharge + seamless/robust/cutting-edge/effortless clusters,
  competitor-swap headline, "not just X, Y" cadence, triads,
  invented testimonials/ratings/counts, SaaS CTA regardless of
  sales model.
- **Motion:** fade-up every section, opacity-0 at rest, hover-lift
  on static cards, transition-all, endless marquee/pulse, no
  reduced-motion.
- **Code:** shadcn as-installed, Tailwind palette leaking into
  brand, repeated utility strings, starter leftovers, Lucide by
  default, skill file dictating same aesthetic every project,
  invented content hard-coded in polished components.
- **Arabic/RTL:** dir=rtl flip only, wrong-way arrows/progress,
  mirror-everything, disconnected letters, fake italic, Latin
  line-height/tracking on Arabic, English-sized components
  overflowing, bidi scramble on numbers/phones/prices, mixed
  digit conventions, machine-translated register, over-translated
  dev terms, forms untested in Arabic.

## Audit of us (2026-12-21, commit 8be5064) — pass/partial/fail

| Area | Verdict | Evidence |
|---|---|---|
| Copy/truth | PASS | 0 gradient/hype/emoji/invented stats in scaffold/gallery/docs/kit variant; placeholders labelled in-artefact |
| Scaffold components | FAIL→fixed | Was centered hero, 3-cards, glass nav, fake dashboard, logo marquee, fade/blur/parallax/counters, 8 radii, generic blue, Inter. Removed/restyled: start-aligned, solid nav, radius 8/12, rows/auto-fit, transform-only visible-at-rest motion, no dash/marquee/counters/parallax |
| Kit taste variant Y | PARTIAL→fixed | Banned tracked-uppercase eyebrow, cream, Inter, 2× 3-card grids, glyph icons. Now audience line, green-grey ground, Plex register, feature rows, tiers auto-fit, no glyphs |
| Detector taste coverage | FAIL→fixed | ~6/155 rules (then) addressed taste, reading brief prose not shipped CSS; baseline Z gradient/pill/centered/invented stats passed. Now `tools/slop_check.py` + 12 `slop.*` rules (167 total) reading HTML/CSS/JS/copy; Z floors cluster+fake-proof, clean fixture + fixed Y/scaffold pass |
| Gallery/docs | PARTIAL→fixed | Default-face card-for-everything, arbitrary hex. Docs generator now Plex, ink/green identity, rule-separated rows not cards |
| Skills | PARTIAL→fixed | Tell list only in figcraft principles; design-review delegated to vendor; artcraft/brand-assets zero visual-tell guidance. All six now point here + cluster/provenance test |
| Arabic | PARTIAL | Strong gates (letter-spacing/bidi/placeholder/parity) + machine-QA; native review still UNVERIFIED, fake-italic now reflex |

## Enforcement

`tools/slop_check.py [--json] FILE... | --fixtures`, detector
checker `slop`: gradient, glass, radius, glow, badge-eyebrow,
centered-hero, card-grid, motion, copy (EN+AR), arabic = REFLEX
(override only `slop-allow: <client-tied reason>` in file);
fake-proof + cluster (≥5 tells together) = FLOOR. Fixtures:
slop sample 12 findings/2 floor, clean 0. Gallery specimens:
`slop.fake-proof` also flags proof images without
figcaption/descriptive alt and proof tables without a caption
(specimen fixture 3 findings) — unlabelled proof is decoration.

Judgement tells no checker can settle — competitor-swap headline,
skeleton inherited vs decision-ordered, icon repeating heading,
second-order house style — stay human: deal directions
(anti-convergence.md), record provenance per major choice
(subject/audience/language/content), smell-test rendered output
before presenting. Checker pass ≠ taste.

## Sources

- https://badhtml.com/ai-slop-website-design/
- https://github.com/aladicf/better-web-ui/blob/main/skills/frontend-design/reference/ai-slop-detection.md
- https://techarion.com/blog/why-ai-websites-look-the-same-how-to-make-claude-design-better
- https://deliverui.hashnode.dev/29-tells-of-ai-slop-written-as-lint-rules-deliverwebsite-ui
- https://sailop.com/blog/ten-yc-startup-homepages-ai-slop-teardown-2026
- https://www.dixi.agency/blog/why-ai-websites-look-the-same
- https://undefaultstudio.com/tells
- https://www.setproduct.com/blog/why-every-ai-startup-looks-the-same
- https://sailop.com/blog/ai-design-defaults-complete-list-2026
- https://deslopmydesign.com/no-nos
- https://www.oliviacal.com/post/ai-writing-tells
- https://undefaultstudio.com/tells/stock-phrases
- https://www.getsitetell.com/blog/ai-words-to-avoid
- https://aislopwebsites.com/tells/elevate-unlock-seamless/
- https://www.lacleo.ai/resources/ai-words-to-avoid
- https://shuffle.dev/blog/2026/01/why-do-most-ai-generated-websites-look-the-same/
- https://swaggin.dev/blog/agents-build-the-same-landing-page/
- https://bdthemes.com/ai-generated-websites-look-the-same/
- https://dev.to/gdg/why-ai-websites-all-look-the-same-and-how-to-build-something-different-1gan
- https://roast.page/blog/ai-sameness-problem
- https://tayseeribrahim.com/blog/ai-generated-ui-arabic-rtl
- https://www.tremoloo.com/blog/generative-ui-arabic-rtl
- https://github.com/JKc66/arabic-ui
- https://www.rjl.studio/post/signs-website-looks-cheap
- https://nuwat.app/en/resources/arabic-web-design-beyond-rtl
