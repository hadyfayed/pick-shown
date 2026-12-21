# Recreate / clone growth loop

A recreate is not a deliverable. It is a **capability test that exists
to improve the kit**: rebuild a real site's structure with own copy and
own assets, measure where the kit silently fails, fix the kit at the
root, retest. The Sofax recreate (2026-12-20) taught, in rounds:
components, navigation depth, imagery via VectorCraft/PhotoCraft,
copy routing, fidelity extraction, and the detector itself — because
each round's gaps were fixed in the kit, not just in the clone. This
file formalises that loop so the next clone compounds instead of
re-teaching. Skill router: `skills/recreate-loop/SKILL.md`. Per-run
artefact: `templates/RECREATE.md` → `projects/<name>/RECREATE.md`,
gated by `tools/recreate_check.py` (in detector).

## Licence fence

- Structure, layout patterns, IA, and measured style *system* (type
  scale, spacing rhythm, colour roles) are study material. Copy,
  imagery, logos, icons, fonts-as-assets, and brand identity are not:
  **own copy, own assets, fictional brand**, labelled fact
  placeholders where facts would go.
- The output is a capability proof. It is **never shipped** as the
  target, never presented as the target's work, never sold. If a
  pattern graduates into the kit (component, scaffold, reference), it
  graduates as own code + own words describing the pattern, with the
  evidence labelled pattern-level (see EVIDENCE.md decontamination).
- Extraction tools (`style_extract.py`, screenshots) measure; they do
  not harvest assets. No target text in COPY.md, no target images in
  the asset manifest, no traced target logo. Reference-library rule
  applies (study only, no trademark rights).
- FigCraft Snapshot captures (opt-in `--extras=snapshot`,
  references/figcraft-snapshot-adoption.md) are measurement, same
  fence: third-party captures (`.fig` layer trees included) are
  study-only, never shipped/committed/archived; own/licensed
  captures reuse only under the owner's licence. Signed-in
  captures are private data — local only, agent mode off when idle.
- `recreate_check.py` floors a RECREATE.md whose licence fence does
  not state own-copy / own-assets / not-shipped.

## Picking target

Human picks the target (intake checkpoint); agent scores candidates
and recommends, labelled recommendation only. Score what the kit
*cannot yet do*, not what it already does well — a clone the kit
passes first try teaches nothing. Novelty is scored against the
kit's current coverage (references/coverage.md), so the same target
type scores lower each time it is repeated.

### Scoring rubric (100 pts, recorded in RECREATE.md)

| Criterion | Wt | Scores high when |
|---|---:|---|
| Nav depth / IA | 15 | ≥3 levels, mega-menu, breadcrumbs, pagination/search/filter, prev/next+related, footer sitemap, auth/app area, orphan risk |
| Component breadth | 15 | Many distinct components the scaffold lacks (tables, tabs, accordions, sliders, pricing toggles, forms with states, empty/loading/error states) |
| Motion / interaction | 10 | Scroll systems, micro-interactions, page transitions, gesture/carousel behaviour worth codifying in motion-design |
| i18n / RTL | 10 | Real bilingual or RTL mirror, hreflang pairs, locale formatting, directional-icon traps (EN/AR is kit default) |
| Forms / flows | 10 | Multi-step forms, validation states, checkout/onboarding/auth flows, success/failure paths |
| Dashboard / app UI | 10 | Data-dense screens: tables, filters, charts, KPI cards, settings, density + dark mode |
| Content system | 10 | Blog/docs/help: listing, detail, taxonomy, search, related, author/date metadata, long-form typography |
| Fidelity difficulty | 10 | Distinctive type/spacing/colour system that stresses style_extract + visual_diff; not another generic template |
| Licence / access cleanliness | 5 | Public pages, no login wall/paywall scraping, structure observable without copying assets |
| Scope fit | 5 | Rebuildable in one loop round (~20–45 routes); not a 500-page corpus, not a one-pager |

Bands: **≥70** strong teacher, run it · **50–69** run only if it
targets a named kit gap (write the gap in RECREATE.md) · **<50**
skip, it rehearses strengths. Any criterion scored 0 needs a reason;
a target with no nav depth *and* no components *and* no flows is a
poster, not a test.

### Next target types

1. **Docs/help centre** — sidebar IA depth, search, versioning,
   code blocks, prev/next, long-form type. Teaches: content system,
   nav depth. Kit gap it probes: no docs scaffold.
2. **SaaS dashboard / admin** — tables, filters, charts, settings,
   empty states, dark mode. Teaches: dashboard density, component
   states. Probes: marketing-only scaffold.
3. **E-commerce catalogue + checkout** — listing filters, product
   detail, cart, multi-step checkout, form states. Teaches: forms/
   flows, component breadth. Probes: no commerce patterns, Gulf
   payment/RTL checkout questions stay labelled GAP.
4. **Bilingual EN/AR institutional site** — true RTL mirror,
   hreflang, Arabic type at scale. Teaches: i18n. Probes: Arabic
   reviewer UNVERIFIED, shaping-safe render.
5. **Motion-heavy product site** — scroll choreography, transitions.
   Teaches: motion system + reduced-motion parity. Probes:
   motion-design beyond scroll reveals.
7. **Booking / scheduling flow** — calendar, availability, timezone,
   confirmation states. Teaches: forms/flows + state machines.
   Probes: no flow/state scaffold.

Rotate types; do not run two marketing-site clones in a row unless
the second targets a named residual gap from the first.

## The loop

0. **Intake, brief framing + target score** — human picks target
   type/brand and scope (route budget); RECREATE.md Brief framing
   first: observed (source) / inferred (from what) / missing
   (unknowns) + audience/purpose + open questions for the human
   (or none + reason) — framing depth floors, a one-line summary
   passed once with no framing at all (KIT-059). Agent scores ≥2
   candidates with the rubric, recommendation labelled. Stamp project:
   `tools/project_init.py <name> --path <pick> --recreate`.
   ROUTING.md: `recreate-loop` = `used` + RECREATE.md evidence;
   every other skill routed as usual — recreate is where silent
   skips hid, so no row may be blank (routing_check Floor).
1. **Skills inventory (first) + site inventory** — before build,
   RECREATE.md Skills inventory routes every applicable canonical +
   third-party/vendor skill `used`+evidence path / `not-applicable`+
   reason; forced rows `motion-design` (Emil implementation +
   LottieFiles personality/emotion vendor route named, fetched
   pinned — wrapper `skills/motion-design/SKILL.md` routes, never
   reimplement from memory), `copywriting-voice`, `design-review`,
   `figcraft-design`, `brand-identity`, `svg-icon-logo`,
   `logo-design` (identity forced even for a fictional brand).
   `recreate_check.py` floors a forced row unnamed, unrouted, or
   evidence-free, and an unnamed Emil/Lottie route: a recreate that
   never loaded the full kit/third-party skills proves nothing
   about them (2026-12-21 complaint). Then capture-first when
   FigCraft Snapshot is
   installed (`--extras=snapshot`): element/page/site capture
   (≤50 pages) to editable `.fig` layers is the measured
   inventory for own/licensed/recreate-reference targets, under
   the licence fence above + signed-in privacy warning
   (references/figcraft-snapshot-adoption.md). Absent/failed:
   fallback below, and RECREATE.md names the route that ran.
   Sitemap/route list first (`site_audit.py` +
   manual IA pass): every route, nav branch, template type, form,
   language mirror. Route count is an inventory artefact; discovering
   routes at build time is the failure (Sofax: 40 routes). Record
   component census: distinct components × instances.
2. **Style extract** — capture layers (flex/grid auto-layout,
   text, SVG vectors) measured first when available, knowing its
   limits (filters/skew/row-reverse/pseudo-element text/textarea/
   WebGL — adoption reference); `tools/style_extract.py` per template type
   (type scale, colour roles, radii, shadows, section proportions)
   → tokens/DESIGN.md as a *system*, re-derived in own values.
   Screenshots are measurement references, kept local, never shipped.
3. **Copy (writing skills forced)** — `copywriting-voice` before
   layout, exactly as client work: fictional brand, real sentences,
   labelled fact placeholders. Placeholder headlines floor
   (copy_check). Voice is invented-for-the-fiction, never the
   target's voice. EN/AR both, Arabic authored as Arabic.
4. **Canvas + codegen, then rebuild** — FigCraft canvas is required,
   not path-optional: `site_frames.py` → `fc_build.py` →
   proof sheet → **design2code plugin** frame→code (target named),
   token/call evidence recorded in RECREATE.md Canvas + codegen
   (measured numbers vs hand-written/per-node route — the plugin
   exists to save agent tokens; skipping it silently is the Lahza
   failure, KIT-058). Only alternative: human
   `design2code-waiver: <named human> YYYY-MM-DD <reason + cost>`;
   agent self-waiver floors. **Identity + logo** before screens
   multiply a default wordmark: numbered logo/icon options sheet
   cited as an existing rendered file (shown inline, recommendation
   only), pick status stated (`pick: pending` waiting-human is
   allowed), favicon existing or pending-with-pick — or human
   `identity-waiver` (named+date+reason, favicon named); agent
   self-waiver floors. **Demo** runnable, not loose HTML: existing
   entry cited + `run:` command + seeded fictional demo data +
   exercised evidence (smoke/curl/screenshot in checks/). Then
   scaffold/components; a component
   the scaffold lacks is a *candidate kit gap*, logged in the gap
   ledger the moment it is hand-built, not remembered later.
5. **Backgrounds + motion + transitions inventory (forced)** —
   before rebuild, inventory per template type, in RECREATE.md
   Backgrounds/Motion/Transitions sections: background system
   (layers, gradients, texture/grain, media, depth/parallax, bands);
   motion system (ambient, entrance, scroll, hover, marquee);
   **transitions as their own section** — page/route, state
   (tab/accordion/modal), language switch, filter/sort/search,
   reveal — own equivalent via View Transitions API or named
   equivalent, unsupported fallback (instant swap, no broken
   state), reduced-motion instant/fade parity, RTL direction
   mirrored (forward/back signs flip in AR; language switch keeps
   place/state). `recreate_check.py` floors missing/placeholder
   sections, backgrounds naming no layers (or flat/none evidenced),
   motion/transitions without reduced-motion parity, transitions
   naming no mechanism or no fallback. Lessons: Lahza v1 flat +
   near-zero motion passed every gate (KIT-056); transitions then
   still hid inside Motion and shipped missing (KIT-057).
   Atmosphere + transitions are fidelity.
6. **Imagery VC/PC** — `artcraft-production` route: VectorCraft
   own-geometry scenes, PhotoCraft composites, manifest per asset
   (source/licence/placeholder). Labelled placeholders only
   pre-direction. Target imagery never enters the tree.
7. **Navigation** — references/navigation.md patterns as checklist:
   primary/mega nav, breadcrumb inner-page hero, pagination +
   search/filter, prev/next + related, footer sitemap, aria-current
   active states, mobile menu, standalone auth. `nav_check.py`
   floors dead links/orphans/missing wayfinding.
8. **Fidelity diff** — `tools/visual_diff.py` reference vs ours per
   template type (desktop/mobile/AR): side-by-side + pixel metrics.
   Fidelity target is *system* fidelity (rhythm, hierarchy, density),
   not pixel-cloning brand expression; record deltas that are
   deliberate (own brand) vs defects (kit gap).
9. **Detector** — full `tools/detector.py` on the project; save
   output in `checks/`. Floor findings are loop input, not
   embarrassment: each becomes a gap-ledger row. Also run the
   human-eye pass (design-review) — detector pass ≠ quality.
10. **Gap-fix (the point of the exercise)** — classify every gap:
   - `kit-fix` — root cause in kit: skill text, scaffold component,
     checker rule, template, reference. Fix at root, smallest
     surface that prevents recurrence (a checker Floor beats a
     paragraph; a scaffold component beats a note).
   - `project-only` — clone-specific, no kit lesson; reason stated.
   - `deferred-human` — needs owner decision (taste, scope, licence
     risk); named decision, options numbered (user-pick rule).
   - `rejected` — examined, not a gap; reason stated.
   Silent-skip class rule: if a skill/stage was skipped, the fix is
   a routing/stage/detector force, not an apology (Sofax: imagery →
   fidelity → copy → 10 more, each became a gate).
11. **Kit commit** — gap fixes committed to the kit as their own
    commit(s), message naming the loop round; mirrors regenerated,
    catalog/coverage/evals updated if a skill changed, CHANGELOG +
    EVIDENCE entries pattern-level (no target copy/assets). Commit
    hash recorded in RECREATE.md gap ledger. Coordinate: check
    `git status` before staging, stage only loop files, never
    clobber parallel kit work.
12. **Retest** — rerun detector + fidelity diff on the clone after
    kit fixes; the clone should improve *because the kit did*
    (Sofax detector 6 floor → 0 across rounds). Record before/after
    counts. Residual UNVERIFIED items named (axe/perf/Arabic
    reviewer/FigCraft canvas), never upgraded by optimism.
13. **Close or next round** — verdict in RECREATE.md: what the kit
    learned (commits), what remains, recommended next target type
    (rubric-scored, human picks). Clone tree stays local-only
    (examples/projects gitignored, excluded from archives).

## Gap ledger discipline

One row per gap: `gap | class | evidence | disposition | kit commit`.
A loop round with zero gaps is suspicious — either the target scored
too low or the audit was shallow; say which. A round whose gaps are
all `project-only` taught the kit nothing: next target must score
higher on novelty. Recurring gap class across rounds = escalate from
reference note → scaffold → checker Floor.

## Checkpoints

Target pick · scope/route budget · design options/treatments
(numbered, recommendation only) · deferred-human gap decisions ·
whether a graduated pattern enters the scaffold · next target type.
Agent decides within the loop: tool/skill adoption, checker design,
component implementation, scoring arithmetic.

## Sofax lessons

Components catalog + scroll system (references/components.md) ·
navigation patterns + nav_check (references/navigation.md) ·
VC/PC imagery primary route (references/imagery.md) · copy forced
in recreates (copy_check) · ROUTING/STAGES no-silent-skip gates ·
style_extract/visual_diff fidelity tools · detector as product
surface. Next clone is scored against this list: rehearsing any of
it scores novelty 0 for that criterion.
