# Taste benchmark results — 2026-12-21 (structured self-judge, labelled)

Same brief (`BRIEF.md`), three anonymised outputs (`variants/X|Y|Z.html`,
key sealed in `KEY.md`). One agent authored all three and judged:
anonymisation removes labels, not authorship bias. Treat rubric scores
as a labelled self-assessment / regression signal, never proof over a
real rival. Deterministic rows are machine-measured.

Contact sheet: `contact-sheet.png` (also `gallery/taste-benchmark.html`),
labels X/Y/Z + desktop/mobile burned in by `contact_sheet.py`
(the first sheet spliced the routes unlabelled).
Re-run: `CHROMIUM_PATH=<chromium> node benchmarks/taste/run.mjs`,
`python3 benchmarks/taste/contact_sheet.py --shots benchmarks/taste/shots
--out benchmarks/taste/contact-sheet.png`, and
`cd tests && CHROMIUM_PATH=<chromium> npx playwright test -c taste.config.ts`.

## Rubric (judged, /10 each) with reasons

| Axis | X | Y | Z | Reason (worst→best evidence) |
|---|---:|---:|---:|---|
| Hierarchy | 8 | 9 | 7 | Z: centred hero + stats compete with CTA. X: tight, one focal claim. Y: claim→proof invoices→CTA in reading order. |
| Typography | 8 | 8 | 6 | Z: gradient words + emoji icons cheapen type. X/Y: disciplined scale/tracking; Y tabular amounts, Arabic line-height. |
| Colour | 6 | 9 | 5 | Z: purple-pink gradient (banned fintech reflex), axe contrast ×3. X: zinc-on-black muted text fails axe ×7. Y: paper/ink/green, measured 15.3/6.66/6.52:1, axe 0. |
| Spacing | 8 | 9 | 7 | Z: uniform section padding, cards float. X: consistent bento rhythm. Y: asymmetric hero, ruled section breaks (9 after tap-target fix; 8 before). |
| Originality | 4 | 8 | 3 | Z: generic SaaS template. X: polished but interchangeable dark-bento. Y: bilingual invoice stack as the hero artefact, specific voice. |
| EN/AR | 3 | 9 | 2 | Z: العربية link to `#`. X: claims RTL, shows none. Y: real `dir=rtl lang=ar` invoice + Arabic section, placeholder labelled for native review. |
| Launch | 3 | 9 | 3 | X/Z: invented logos/stats/testimonial, no canonical/OG/hreflang/skip/autocomplete. Y: 8/8 checklist, placeholders visible, no invented claims. |
| **Total** | **40** | **61** (60 pre-fix) | **33** | /70 |

Unsealed: X = rival-style, Y = kit, Z = baseline. Honest read: the
rival-style route wins on polish-per-pixel (hierarchy/type/spacing
near kit) and loses on truth, Arabic, and launch — exactly the axes
the kit gates exist for. Baseline is competent-looking and fails
truth/contrast/launch. Kit route's weakest axes: typography (host
Arabic unproven in render) and originality (invoice-stack hero is
strong but one idea deep).

## Deterministic checks (measured, Playwright Chromium + axe-core 4.11.4)

| Check | X | Y (kit) | Z | Scaffold EN | Scaffold AR |
|---|---:|---:|---:|---:|---:|
| axe WCAG2 A/AA violations | 1 rule / 7 nodes | **0** | 1 rule / 3 nodes | **0** | **0** |
| Mobile (390px) overflow | 0 | 0 | 0 | 0 | 0 |
| Sub-44px targets | 3 | 10 → **0 after fix** | 3 | 7* → **0** | 7* → **0** |
| Launch checklist /8 | 1 | 8 | 1 | 7 (no AR block, expected) | 8 |
| Invented claims detected | yes | no | yes | no | no |

\* scaffold measured unstyled first (absolute `/assets/` paths broke
under file://); fixed to relative paths, then 0. Official harness:
`tests/taste.config.ts` + `tests/specs/taste.spec.ts` — **12/12 passed**
(axe=0 + visual baselines, desktop+mobile, kit variant + scaffold
EN/AR), baselines in `benchmarks/taste/baselines/`, compare re-run
12/12. Browser was Chromium 1260 via `CHROMIUM_PATH` (pinned 1.57
build absent in this VM); baselines are environment-sensitive —
regenerate in pinned image/host before treating as CI truth.
Kit detector on scaffold: `og:locale` and autocomplete floors cleared;
remaining floors are the scaffold's labelled placeholder copy by design.

## Defects found → fixed → re-scored

1. **Sub-44px nav/footer links on every route, kit included** (Y: 10).
   Fixed in Y, `scaffolds/marketing-site/assets/site.css`, and
   `components.css` (nav/footer/pagination ≥44px, carousel dots
   24px hit area). Re-measured: 0. Y spacing 8→9, total 60→61.
   `skills/design-review` now requires measured axe/target/invented-
   claims numbers, not eyeballing.
2. **Scaffold home pages**: no skip link/main id/footer, relative
   hreflang, missing og:locale+alternate, email without
   `autocomplete`, redundant aria-label, absolute asset paths.
   All fixed EN+AR; axe 0, launch 7–8/8.
3. **Scaffold `site.css`** was 4 lines (no type scale/measure/targets).
   Rewritten: clamp h1, 62ch measure, 48px form controls, dark-safe.
4. **Empty dark tokens**: starter had no `semantic-dark`, compiler
   emitted `[data-theme="dark"] {}`; scaffold `tokens.css` was also
   stale (Plex vs starter Inter/host-Arabic). Added dark semantic
   tokens, recompiled (`tokens_compile.py --check` clean), re-copied
   to scaffold.
5. **Arabic amount bidi** in Y rendered ambiguously; wrapped numeral
   in `<bdi>`, western numerals + ر.س.
6. `templates/DESIGN.md` gained measured rows: tap targets, launch
   checklist, invented-claims sweep, benchmark re-score reference.

## LLM-graded eval runs (key skills, structured self-judge)

Recorded per skill in `evals/<skill>/runs-2026-12-21.json`:
design-review pass/pass · copywriting-voice pass/not-run ·
quality-gates pass/pass · launch partial/pass ·
brand-identity partial/partial (single direction, licence unverified) ·
figcraft-design partial/pass (HTML proof, canvas route UNVERIFIED).
Trigger sample (5+5 per skill) self-classified — labelled tautology
risk, not a router measurement. `evals/README.md` "NOT executed"
line is now stale for these six skills; left for the track owning
counts/docs to update.
