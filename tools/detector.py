#!/usr/bin/env python3
"""Kit detector: one CLI over every kit checker (kit-original, stdlib only).

The detector is the product surface for the kit's mechanical gates: point it
at a project, a site directory, a DESIGN.md, or an SVG and it runs every
applicable checker, then reports once — terminal summary, JSON, and/or a
shareable HTML report page.

Checkers orchestrated (each stays runnable on its own):
  design-lint      DESIGN.md structure/contrast/copy (Floor/Reflex/Finish)
  repetition       anti-self-repetition vs recent briefs (needs >=2 briefs
                   or --against)
  frontend-lint    generated/hand-written UI code failures
  svg-lint         SVG hygiene (paths/nodes/palette)
  logo-audit       logo construction audit (live text, colours, 16px)
  rtl              physical-direction utilities banned (EN/AR parity)
  launch           OG/hreflang/form/sitemap/robots/AR evidence
                   + og:locale/hreflang parity
  tokens           DTCG token validation + generated-output drift
  harness          Playwright matrix/pins/contrast config (config only;
                   browser execution is NOT claimed)
  catalog          skill catalog spec/budget/mirrors (kit targets)
  evals            per-skill eval scaffold (kit targets)
  lock             skills-lock.json schema/pins (kit targets)
  routing          ROUTING.md: every canonical skill used / not-applicable+reason
                   / deferred-human (site/project targets; kit exempt)
  stage            stage artefacts present or STAGES.md waiver (project/site)
  coverage         kit self: skills routed/profiled, stages owned, tools documented
  nav              dead internal links, orphan pages, breadcrumb,
                   aria-current, labelled pagination (site targets)
  recreate         recreate-loop artefact: licence fence, target
                   score, gap ledger, retest (recreate builds only)
  stack            STACK.md layers decided/sourced/pinned/verified
  design-qa        destructive-intent hue, static target size,
                   display scale, loading dimming (own code;
                   plugin87 class, references/uxui-adoption.md)
  interaction      autocomplete/input-type, error association,
                   search form, chart alt, live region (own code;
                   Owl-Listener class,
                   references/designer-skills-adoption.md)
  spec             per-capability spec structure/clarify/trace/
                   AR parity/checklist (own code; spec-layer fold,
                   references/spec-layer.md)
  entry-state      existing assets need ENTRY-STATE.md scan first
                   (tools/project_scan.py; references/entry-states.md)
  skill-census     census before pulling kit skills: missing/ignored/
                   duplicate-pull/conflict floor (tools/skill_census.py)
  factory          lights-on factory lane: human entry/exit,
                   holdout leak, caps (own code;
                   references/factory-lane.md)

Two verdicts, reported on separate lines: the checker verdict
(FAIL/PASS from Floor/Reflex/Finish counts) and, for project
targets carrying FINDINGS.md and/or OPTIONS.md, the project verdict
(READY / NOT READY). Project blockers: open floor/high findings,
waiting-human findings (listed separately — not open defects, still
NOT READY until the named human decides), and an unpicked
OPTIONS.md (status not `picked`). A checker PASS with project
blockers is NOT READY and exits 1. Kit targets have no project
verdict (N/A): the kit register does not gate itself this way.
Proof/superseded profile: files under option-proof/ or
consultation-boards/ are consultation artefacts, exempt from
frontend-lint/rtl/copy/nav/launch/stack-lint/engineering product
checks (options_check still gates their presentation); files under
superseded/ (tools/brief_reset.py) are history and skipped
entirely. Copy checks HTML plus COPY.md.
Severity: FLOOR never ship (exit 1) · REFLEX AI-default tell, override only
with a recorded reason (--strict makes it block) · FINISH polish ·
INFO context. A pass means these deterministic signals did not fire; it is
not proof of quality, taste, or native-language correctness.

Usage:
  detector.py TARGET [TARGET...] [--json[=FILE]] [--html FILE]
              [--only a,b] [--skip a,b] [--against DESIGN.md]
              [--strict] [--rules] [--summary] [--full]
              [--max-per-rule N]
Token economy: default terminal output groups findings by rule, prints
each rule's fix once, and caps shown findings per rule (default 5);
--summary prints counts only (agent default), --full prints every
finding, --json=FILE keeps the complete machine report on disk.
Exit: 0 no FLOOR, no project blockers (and no REFLEX/FINISH under
--strict), 1 findings/project blockers block, 2 usage / not found.
"""
import argparse
import html as html_mod
import json
import os
import re
import subprocess
import sys
import time
import tempfile
from pathlib import Path

KIT = Path(__file__).resolve().parent.parent
TOOLS = KIT / "tools"

# Rule catalogue: id, checker, severity, title, fix guidance.
# Findings are matched to rules by keyword; unmatched findings keep the
# checker's own severity and generic guidance for that checker.
RULES = [
    # design-lint
    ("design.frontmatter", "design-lint", "FLOOR", "DESIGN.md tokens machine-readable", "Add YAML front matter with colors/typography tokens (templates/DESIGN.md)."),
    ("design.sections", "design-lint", "FLOOR", "Required DESIGN.md sections present", "Add Overview/Colors/Typography/Layout sections."),
    ("design.contrast", "design-lint", "FLOOR", "Token contrast meets WCAG AA 4.5:1", "Darken text or lighten ground until the pair computes >= 4.5:1; record the computed ratio."),
    ("design.placeholder", "design-lint", "FLOOR", "No placeholder copy in brief", "Replace placeholder/TODO copy with real copy or a labelled placeholder the launch gate tracks."),
    ("design.vanity", "design-lint", "FLOOR", "No invented vanity stats", "Remove the stat or cite its source; invented proof never ships."),
    ("design.gradient", "design-lint", "REFLEX", "Gradient earns its place", "Record why this gradient is identity, not the AI-fintech default — or remove it."),
    ("design.palette-default", "design-lint", "REFLEX", "Palette is not an AI default", "Cream+terracotta / purple-blue / Inter-default: derive palette from the client's own assets."),
    ("design.eyebrow", "design-lint", "REFLEX", "No tracked-out all-caps eyebrows", "Use hierarchy from type scale/space instead of eyebrow labels above every heading."),
    ("design.radius", "design-lint", "REFLEX", "Radius scale not pill-heavy", "Keep radii small and few; pills everywhere reads as template."),
    ("design.generic-copy", "design-lint", "REFLEX", "Copy is not generic filler", "Write the client's real words; generic phrases erase voice."),
    ("design.finish", "design-lint", "FINISH", "Brief polish (name/mode/elevation/shapes)", "Name the brief, name the surface mode, add Elevation/Shapes."),
    # repetition
    ("repetition.overlap", "repetition", "FLOOR", "Not last project in a new skin", "Overlap on >=2 axes (palette/skeleton/metaphor/voice): justify from client assets or change direction."),
    ("repetition.watch", "repetition", "REFLEX", "Repetition watch", "One axis overlaps a recent project; record why it is deliberate."),
    # frontend-lint
    ("frontend.label", "frontend-lint", "FLOOR", "Form controls labelled", "Add <label> or aria-label to every input/select/textarea."),
    ("frontend.alt", "frontend-lint", "FLOOR", "Images have alt text", "Add meaningful alt, or alt=\"\" only for pure decoration."),
    ("frontend.focus", "frontend-lint", "REFLEX", "Visible focus styles", "Add :focus-visible styles; keyboard users must see where they are."),
    ("frontend.magic", "frontend-lint", "REFLEX", "No magic colours/sizes", "Use design tokens (CSS vars) instead of literal hex/px in components."),
    ("frontend.token", "frontend-lint", "FLOOR", "Tokens defined before use", "Define the CSS variable in the token layer or fix the name."),
    ("frontend.div-soup", "frontend-lint", "REFLEX", "Semantic structure, not div soup", "Use header/nav/main/section/article/button/a where they mean something."),
    ("frontend.absolute", "frontend-lint", "REFLEX", "No absolute-positioning abuse", "Use flow/flex/grid layout; absolute only for true overlays."),
    ("frontend.absolute-density", "frontend-lint", "REFLEX", "No canvas-coordinate transcription density", "Absolute placements >=25% of elements = transcribed canvas, not layout (references/process-articles-adoption.md): rebuild macro-to-micro in flow/flex/grid, absolute only for true overlays."),
    ("frontend.states", "frontend-lint", "FINISH", "Interactive states present", "Add hover/focus/active/disabled states."),
    # svg / logo
    ("svg.hygiene", "svg-lint", "FLOOR", "SVG accessible name + path/node hygiene", "Name it (<title> or aria-label; decorative aria-hidden; optimizer title/desc stripping off), animated SVG ships a prefers-reduced-motion guard, simplify paths, drop node soup (VectorCraft simplify / VTracer sweep), keep palette exact."),
    ("logo.live-text", "logo-audit", "FLOOR", "Logo master has no live text", "Outline letterforms as paths in the master; live text breaks without the font."),
    ("logo.colours", "logo-audit", "REFLEX", "Logo colour count disciplined", "Median real logo uses 2 colours; justify each extra colour or cut it."),
    ("logo.small-size", "logo-audit", "REFLEX", "Nothing vanishes at 16px", "Elements under 1/48 of canvas disappear at favicon size; enlarge or remove."),
    ("logo.aspect", "logo-audit", "INFO", "Symbol aspect near-square", "Wide symbols need a stacked/square variant for avatars and favicons."),
    ("logo.title", "logo-audit", "FINISH", "SVG has <title>", "Add <title> for accessibility."),
    ("logo.coords", "logo-audit", "FINISH", "Coordinates rounded", "Round coordinates to <=2dp; file shrinks, rendering unchanged."),
    ("logo.commands", "logo-audit", "INFO", "Path command count calibrated", "Traced-organic territory: simplify or redraw as named shapes."),
    # rtl
    ("rtl.physical", "rtl", "FLOOR", "Logical properties only (RTL parity)", "Replace ml-/left:/text-left etc. with ms-/start/text-start; escape hatch: rtl-allow: <reason>."),
    ("rtl.arabic-letter-spacing", "rtl", "FLOOR", "No letter-spacing on Arabic text", "Tracking breaks Arabic letter joining: letter-spacing:0/normal on AR, tracking-* only on latin; rtl-allow: <reason> escape."),
    ("rtl.bidi-placeholder", "rtl", "FLOOR", "No mixed latin placeholder in RTL text", "Arabic-only [مؤقت: … — بانتظار مراجعة عربية أصيلة], or isolate latin token (<bdi>/dir=ltr/U+2066…U+2069)."),
    # copy
    ("rtl.missing-dir", "rtl", "FLOOR", "<html> declares dir from locale", "tools/rtl_check.py: <html> without dir flips whole pages; set dir=rtl for ar, dir=ltr for en; rtl-allow: <reason> escape."),
    ("rtl.ltr-input", "rtl", "FLOOR", "tel/email/url inputs dir=ltr in RTL", "tools/rtl_check.py: unisolated tel/email/url input scrambles in RTL context; add dir=ltr; rtl-allow: <reason> escape."),
    ("rtl.broken-text", "rtl", "FLOOR", "No mojibake / U+FFFD / presentation forms", "tools/rtl_check.py: UTF-8-as-Latin-1 mojibake, replacement chars and Arabic Presentation Forms ship broken Arabic; re-encode UTF-8; rtl-allow: <reason> escape."),
    ("copy.placeholder-writing", "copy", "FLOOR", "No placeholder writing (headline/meta/feature)", "Route copy through copywriting-voice before build; labelled fact placeholders (price/quote/rating) stay."),
    ("routing.missing", "routing", "FLOOR", "ROUTING.md present for site/project", "Stamp templates/ROUTING.md (project_init/scaffold do) and route every canonical skill before build — recreate/benchmark builds included."),
    ("routing.blank", "routing", "FLOOR", "No blank/undecided routing rows", "Each skill: used+evidence, not-applicable+reason, or deferred-human+named decision. Blank = silently skipped. Used must bind to SKILL-CENSUS.json: census decision (use-existing/use-kit/pull-missing) + evidence citing its kit/existing hash — backfilled used floors (KIT-081 A2)."),
    ("stage.skipped", "stage", "FLOOR", "No skipped stage artefacts", "Produce the stage artefact (TONE/COPY, DESIGN, tokens, imagery manifest, MOTION, launch) or waive in STAGES.md with reason. Missing = silently skipped."),
    ("coverage.hole", "coverage", "FLOOR", "Kit coverage complete", "Route/profile/eval every skill, own or GAP-label every stage, document every tool (references/coverage.md)."),
    ("findings.missing", "findings", "FLOOR", "FINDINGS.md register present", "Stamp templates/FINDINGS.md; every gap/finding/research result gets a row with owner + plan."),
    ("findings.unowned", "findings", "FLOOR", "Every finding owned + planned", "Name owner + next action per row; no placeholders, generic owners, or empty registers."),
    ("findings.research-undecided", "findings", "FLOOR", "Research ends in adoption/action", "Plan cell: adopt:/reject:/defer-human:/action: — research-only is not closure."),
    ("findings.waived-unjustified", "findings", "FLOOR", "Waivers human, reasoned, revisitable", "Waived by <human> YYYY-MM-DD: <reason>; revisit <trigger>. Agents never waive own findings."),
    ("findings.unproven-closure", "findings", "FLOOR", "Closures carry evidence", "Link fix/checker/commit; improved/optimized need measured before-after number."),
    ("improvement.unowned", "improvement", "FLOOR", "Backlog item owned + scored", "IMPROVEMENT-BACKLOG.md row: source/owner/status/next action + impact/evidence/cost 1-5 (references/continuous-improvement.md)."),
    ("improvement.research-undecided", "improvement", "FLOOR", "Improvement research ends in decision", "Next action adopt:/reject:/defer-human:/action: — research-only is not closure."),
    ("improvement.stale", "improvement", "FLOOR", "Backlog item not stale", "Open >45d without update: re-score, do, or kill with reason."),
    ("improvement.drift", "improvement", "FLOOR", "Backlog reconciled with FINDINGS", "Open backlog row whose FINDINGS row is fixed/waived (or open finding missing from backlog) floors; run improvement_loop.py reconcile."),
    ("improvement.unproven-cycle", "improvement", "FLOOR", "Cycle closes only with proof", "Closed cycle report needs Tests + CI + Host-or-UNVERIFIED; red CI never closes, never masked."),
    ("bundle.spec", "bundle", "FLOOR", "Bundle composition + spec kernel", "bundles.json valid; project SPEC-KERNEL.md sections + MEMLOG.md present (references/bundles.md)."),
    ("frontend.agent-tooling", "agent-tooling", "FLOOR", "Official agent tooling pinned/licensed", "Fetch/wire official skills/MCP per stackProfiles; licence fence recorded (references/frontend-landscape.md)."),
    ("frontend.component-a11y", "component-a11y", "FLOOR", "Component library a11y/RTL contract", "Registry + keyboard/axe/RTL fixtures per adopted library; live render labelled UNVERIFIED until browser run."),
    ("frontend.template-render", "template-render", "FLOOR", "Template emitters escape hostile context", "Golden renders escape; no raw construct; engine autoescape contract recorded."),
    ("frontend.lightning", "lightning", "FLOOR", "Lightning CSS logical props survive", "Pinned lightningcss harness; absent binary = UNVERIFIED, never silent pass."),
    ("commerce.storefront", "commerce", "FLOOR", "Saudi bilingual storefront floors", "VAT-inclusive prices, BNPL terms, delivery/returns, payment provider, AR parity, catalog schema, cart/checkout (references/commerce.md)."),
    ("nav.dead-link", "nav", "FLOOR", "No dead internal links/anchors", "Fix the href or create the route; bare href=\"#\" is a placeholder, not a link (references/navigation.md)."),
    ("nav.orphan", "nav", "FLOOR", "Every page reachable (nav/footer/sitemap)", "Link the page from header nav, footer sitemap, or sitemap.xml; standalone auth/404/coming-soon exempt."),
    ("nav.breadcrumb", "nav", "FLOOR", "Breadcrumb on inner pages", "Add labelled breadcrumb nav in inner-page hero, last item aria-current=\"page\" (deep=Floor, shallow=Reflex)."),
    ("nav.aria-current", "nav", "FLOOR", "Active state is aria-current, not visual-only", "Mark nav self-link aria-current=\"page\" (section parent =\"true\"); style from the attribute, drop .active-only state."),
    ("nav.pagination", "nav", "FLOOR", "Pagination/prev-next labelled", "aria-label on pagination nav, aria-current=\"page\" on current item, rel=prev/next with text labels."),
    ("nav.mobile-menu", "nav", "FLOOR", "Mobile menu toggle exposes state", "aria-expanded (+aria-controls) on burger; Esc closes, focus returns."),
    ("nav.footer", "nav", "REFLEX", "Footer sitemap on inner pages", "Grouped footer nav repeating the IA; same route list as sitemap.xml."),
    ("nav.locale-parity", "nav", "FLOOR", "EN/AR page parity + hreflang both ways", "Author ar/ counterpart for every EN page (references/arabic.md) with hreflang en/ar/x-default; AR home + EN-labelled inner links is not bilingual."),
    ("recreate.licence", "recreate", "FLOOR", "Recreate licence fence stated", "Own copy, own assets, fictional brand; capability proof never shipped as the target (references/recreate-loop.md)."),
    ("recreate.ledger", "recreate", "FLOOR", "Gap ledger with dispositions + kit commits", "Every gap: kit-fix (cite commit) / project-only / deferred-human / rejected, with evidence. Zero gaps = too easy or unaudited."),
    ("recreate.loop", "recreate", "FLOOR", "Recreate loop sections complete", "Brief framing (observed/inferred/missing + questions), score, skills inventory (forced motion-design Emil/Lottie + copywriting-voice + design-review + figcraft-design + brand-identity + svg-icon-logo + logo-design), identity+logo (existing numbered options sheet or human waiver, pick pending allowed, favicon), backgrounds/motion/transitions, canvas+codegen (.figcraft + design2code/token evidence or human waiver), demo (existing runnable entry + run command + seeded evidence), copy, imagery, navigation, fidelity, detector, retest — fill RECREATE.md."),
    ("copy.cadence", "copy", "REFLEX", "No banned AI cadence / hype verbs", "Plain operator voice; say what it does (copywriting-voice banned list)."),
    # launch
    ("launch.evidence", "launch", "FLOOR", "Launch evidence present", "Add the missing OG/hreflang/sitemap/robots/AR/form evidence; placeholders labelled, never fake success."),
    ("launch.og-locale-parity", "launch", "FLOOR", "og:locale/hreflang parity EN+AR", "Each page: og:locale = own locale, og:locale:alternate = the other, hreflang en/ar/x-default both ways (templates/LANGUAGE-BRIEF.md)."),
    # tokens / harness / catalog / evals / lock
    ("tokens.valid", "tokens", "FLOOR", "DTCG tokens valid, outputs in sync", "Fix the token file, rerun tools/tokens_compile.py, commit generated outputs."),
    ("harness.config", "harness", "FLOOR", "Visual/a11y harness config valid", "Fix matrix/pins/contrast floors in tests/; execution still needs a pinned-env run."),
    ("catalog.spec", "catalog", "FLOOR", "Skill catalog spec + budget + mirrors", "Fix frontmatter/triggers/budget; regenerate mirrors (tools/generate_mirrors.py)."),
    ("evals.scaffold", "evals", "FLOOR", "Eval scaffold complete", "20 triggers (AR incl.) + task evals per skill; LLM grading is a separate recorded run."),
    ("stack.layers", "stack", "FLOOR", "Stack layers decided/sourced/verified", "Fill STACK.md via stack-router: every layer choice/not-applicable/deferred-human, official source, licence, verify command; human pick recorded."),
    ("lock.pins", "lock", "FLOOR", "Third-party pins recorded", "Every fetched skill pinned + licensed in skills-lock.json; hashes recorded after reviewed fetch."),
    ("eng.handroll", "engineering", "FLOOR", "No handrolled crypto/auth/sanitise", "Use maintained library/platform (references/engineering-principles.md); library-first, recorded reason to handroll anything else."),
    ("eng.n-plus-one", "engineering", "REFLEX", "No N+1 query/fetch in loop", "Batch/join/eager-load/cache with invalidation rule, or engineering-allow with reason."),
    ("eng.complexity", "engineering", "REFLEX", "Function complexity disciplined", "Split by responsibility, guard clauses; >200 lines is Floor."),
    ("eng.deps", "engineering", "REFLEX", "Dependencies pinned + lockfile", "Exact pins, lockfile committed, audit in CI; library-first decision recorded."),
    ("eng.swallowed", "engineering", "REFLEX", "Errors not swallowed", "Handle, log with context, or propagate."),
    ("eng.todo", "engineering", "FINISH", "TODO has owner/issue", "TODO(owner) or TODO(#123); bare TODO rots."),
    ("adapter.contract", "adapter", "FLOOR", "Backend/auth/payments/deploy/mobile adapter contracts", "scaffolds/adapters layers present+safe: healthcheck, library KDF/HMAC, webhook verify+idempotency, non-root deploy, PWA; no hardcoded secrets."),
    ("router.artefact", "router", "FLOOR", "P1 router artefact complete", "ONBOARDING/LIFECYCLE-EMAIL/EXPERIMENTS/OBSERVABILITY/SEO-CONTENT/DOCS-HELP/AI-EVALS/I18N-QA/ADMIN-BACKOFFICE/API-DATA/ASO/DISCOVERY/NAMING/SUPPORT-ITERATION/SPEC-KERNEL: human decisions + evidence ledger + verdict, no unlabelled TODO."),
    ("router.helpers", "router-helpers", "FLOOR", "Router helper fixtures pass", "tools/router_helpers.py --fixtures: discovery/naming/api/aso/admin/ai-evals/i18n/support good+bad self-tests."),
    ("stack.raw-output", "stack-lint", "FLOOR", "No unescaped template output", "Escape it, or raw-ok: <reason> for sanitized rich text only (references/frontend-landscape.md)."),
    ("stack.licence", "stack-lint", "REFLEX", "Component licence/sunset gate", "PrimeUI eligibility/key, MUI X/Chakra Pro/WA Pro licence, Shoelace sunset -> Web Awesome."),
    ("stack.hydration", "stack-lint", "REFLEX", "Astro hydration justified", "Static by default; client:* only for real interactivity."),
    ("stack.boundary", "stack-lint", "REFLEX", "Next server/client boundary", "Hooks need 'use client'; server components stay async/data-only."),
    ("stack.legacy-syntax", "stack-lint", "REFLEX", "No legacy syntax in modern project", "Svelte runes / Solid semantics; version-gate APIs in STACK.md."),
    ("alpine.standard-build", "stack-lint", "FLOOR", "Alpine CSP build only, no unsafe-eval", "Standard Alpine build evaluates expressions and forces CSP unsafe-eval: use @alpinejs/csp pinned exact + vendored offline, Alpine.data components by name, script-src 'self' (css-frameworks Alpine lane)."),
    ("alpine.x-html", "stack-lint", "FLOOR", "No x-html on user data", "x-html renders raw HTML (XSS): use x-text (escapes); sanitized rich text only with alpine-ok: sanitized <how>."),
    ("alpine.unpinned-cdn", "stack-lint", "FLOOR", "Alpine pinned exact, vendored preferred", "CDN Alpine without exact x.y.z pin (@3/@latest/bare) drifts silently: pin exact + SRI or vendor pinned offline with licence."),
    ("alpine.missing-cloak", "stack-lint", "REFLEX", "x-show/x-if carries x-cloak", "Add x-cloak + [x-cloak]{display:none} so pre-init content does not flash."),
    ("alpine.toggle-aria", "stack-lint", "FLOOR", "Toggle binds aria-expanded", "Drawer/accordion/menu toggle: x-bind:aria-expanded + aria-controls; screen readers must hear state."),
    ("agent-config.security", "agent-config", "FLOOR", "Agent harness config carries no secrets/bypass/pipe-to-shell", "Remove hardcoded secrets (env/secret manager), permission bypass, curl|sh; pin npx/uvx MCP packages exact (tools/agent_config_scan.py; ECC/AgentShield class, references/ecc-adoption.md)."),
    ("options.presentation", "options", "FLOOR", "Options gate: colors/schemas/typography/imagery consulted + options shown", "OPTIONS.md manifest (templates/OPTIONS.md): color swatches (hex/contrast/rationale) + schema/layout + typography specimens (EN+AR/licence, no silent default) + imagery/art-direction (or N/A+reason) consulted first (human pick or labelled recommendation per axis), sheet + per-option images exist, shown inline, numbered, pick-by-number. Naming options in text is not presenting or consulting."),
    ("choice.presentation", "options", "FLOOR", "Choice presentation: Kit UI session record or recorded chat fallback", "Every human pick (OPTIONS.md *-pick, CHOICE.md generic axis) creates a Kit UI session record: kit-ui-session ui-events.jsonl + kit-ui-presented screenshot+link + kit-ui-event seq/id verified against the journal covering every recorded pick, OR chat-fallback: explicit reason Kit UI was unreachable. Kit UI is the primary pick surface, chat the recorded fallback. Generic non-design decisions use CHOICE.md ## Axis: slug sections, never forced design axes (templates/CHOICE.md; references/kit-ui.md; tools/options_check.py)."),
    ("design-qa.destructive-hue", "design-qa", "FLOOR", "Destructive control wears danger/neutral, not saturated brand hue", "Delete/cancel-subscription/close-account filled saturated non-danger: use danger variant or neutral/outline (tools/design_qa_check.py; references/uxui-adoption.md)."),
    ("design-qa.target-size", "design-qa", "FLOOR", "Static target size >=24px", "Explicit width/height under 24px (WCAG 2.5.8): enlarge target or padding/min-size; rendered box still axe/harness territory."),
    ("design-qa.display-scale", "design-qa", "REFLEX", "Display type is a display scale (h1 >=2x body)", "h1 under 2x body reads as bold body text: raise display size (clamp max judged) or record the deliberate dense-product reason."),
    ("design-qa.loading-dimming", "design-qa", "REFLEX", "Loading keeps full strength, not disabled dimming", "Loading/busy opacity dimming borrows the disabled signal: keep full strength, swap in spinner/label; disabled dimming stays for disabled."),
    ("design-qa.spacer-frame", "design-qa", "REFLEX", "No spacer frames; spacing lives on the parent", "Empty spacer/h-* div doing layout: use gap/margin/padding (tools/design_qa_check.py; divikwu structural class, references/artcraft-repos-adoption.md)."),
    ("design-qa.elevation-sprawl", "design-qa", "REFLEX", "Elevation is a scale (<=3 shadow steps)", "Collapse distinct box-shadows to a token scale; per-card shadow taste is drift."),
    ("design-qa.emoji-icon", "design-qa", "FLOOR", "Icons are SVG, never emoji", "Emoji in interactive/icon element: inline SVG from project icon set (tools/design_qa_check.py; references/setproduct-adoption.md)."),
    ("design-qa.raster-icon", "design-qa", "REFLEX", "No raster/icon-font icons", "img icon or fa-/material-icons class: inline SVG instead."),
    ("design-qa.screenshot-background", "design-qa", "FLOOR", "Dominant asset is real DOM, not reference screenshot", "Screenshot/reference as background/hero: rebuild as DOM or authorised labelled media."),
    ("design-qa.forced-break", "design-qa", "REFLEX", "No forced <br> in h1/h2", "Forced break hides font wrap mismatch: fix family/size/measure."),
    ("ux.autocomplete", "interaction", "FLOOR", "Known personal-data field carries its autocomplete token", "autocomplete=email/tel/name/address... (WCAG 1.3.5); off or a wrong-field token floors; ux-allow: <reason> escape (tools/interaction_check.py; references/designer-skills-adoption.md)."),
    ("ux.input-type", "interaction", "REFLEX", "Known field wears its input type", "type=email/tel/url/search, not text (keyboard + validation); password-as-text and tel-as-number escalate to Floor."),
    ("ux.error-association", "interaction", "FLOOR", "Error text programmatically associated", "aria-invalid + aria-describedby to the error id, or role=alert summary; unassociated error text is invisible to AT."),
    ("ux.search-form", "interaction", "REFLEX", "Search form is a landmark with submit", "role=search (or <search>) + submit affordance; labelling stays frontend.label. Instant-search records its reason."),
    ("ux.chart-alt", "interaction", "FLOOR", "Chart has a text alternative", "role=img + aria-label summary, svg <title>/<desc>, canvas fallback, or data <table> (WCAG 1.1.1)."),
    ("ux.live-region", "interaction", "FLOOR", "Async loading state announced", "aria-live / role=status / aria-busy with loading markup (WCAG 4.1.3); silent spinner floors."),
    ("spec.structure", "spec", "FLOOR", "Capability spec structure (SHALL + GIVEN/WHEN/THEN + IDs)", "specs/<cap>/spec.md: Requirement SHALL/MUST, Scenario GIVEN/WHEN/THEN, stable REQ-/SCN- IDs (tools/spec_check.py; references/spec-layer.md)."),
    ("spec.clarify", "spec", "FLOOR", "Clarify gate before approved spec", "Open questions/placeholders floor an approved spec; encode answers back, human decides."),
    ("spec.traceability", "spec", "FLOOR", "Requirement traced to test/evidence", "REQ ID tagged in tests/evidence; uncovered REQ floors when approved, orphan IDs flagged."),
    ("spec.parity", "spec", "FLOOR", "AR spec mirror ID parity", "spec.ar.md carries same REQ/SCN IDs as EN normative spec."),
    ("spec.checklist", "spec", "FLOOR", "Spec checklist reviewer is not author", "No self-approval: checklist reviewer differs from spec author."),
    ("factory.human-gates", "factory", "FLOOR", "Factory lane human entry + exit", "Human approves spec/scenarios at entry and evidence at exit; never auto-merge (tools/factory_lane.py)."),
    ("factory.holdout", "factory", "FLOOR", "Holdout scenarios stay hidden", "Holdout hashes only in manifest; leak into implementer context floors."),
    ("factory.bounds", "factory", "FLOOR", "Factory lane bounded + deterministic first", "Iteration/cost/time caps, allowlisted mechanical category, deterministic gates before any judge; satisfaction never overrides Floor."),
    ("workspace.entry", "workspace", "FLOOR", "Workspace entry file routes a cold agent", "AGENTS.md entry (or CLAUDE.md pointer) at root; ~60 lines target, route don't hold content (tools/workspace_walk.py; references/workspace-architecture.md)."),
    ("workspace.contract", "workspace", "FLOOR", "Working folder contract complete", "CONTEXT.md declares Inputs/Process/Outputs/Check, none empty (templates/WORKSPACE-CONTEXT.md)."),
    ("workspace.links", "workspace", "FLOOR", "Workspace links + contract inputs resolve", "Relative links and exact input paths resolve; broken path = cold agent dead end."),
    ("workspace.casefold", "workspace", "FLOOR", "No case-fold filename collisions", "CONTEXT.md vs context.md silently overwrites on macOS/Windows rename."),
    ("workspace.check", "workspace", "FLOOR", "Step check verdict honoured", "check.md first line pass or fail: <why>; fail stops the run, never amplified downstream."),
    ("workspace.load", "workspace", "REFLEX", "One step loads under ~8k tokens", "Contract+inputs over budget: split/link, prevent don't compress."),
    ("workspace.sequence", "workspace", "REFLEX", "Numbering encodes order without gaps", "Numbered stage folders sequential, no duplicates."),
    ("workspace.one-home", "workspace", "REFLEX", "One home per fact", "Identical file stored twice: pick one home, link from the other (generated mirrors exempt)."),
    ("event.join", "event", "FLOOR", "Attendee join + auth declared", "code/QR join, guest browse, phone WhatsApp/SMS auth in EVENT-MEDIA.md (tools/event_media_check.py; references/event-media.md)."),
    ("event.surfaces", "event", "FLOOR", "Attendee/studio surfaces declared", "attendee/gallery/reel/profile/studio surfaces; wrong-model roll/reveal fields floor."),
    ("event.studio", "event", "FLOOR", "Studio uploads + roles declared", "live/batch uploads, owner/photographer roles, calendar/login."),
    ("event.privacy", "event", "FLOOR", "Privacy/retention/deletion/archive declared", "account-gated privacy; not-observed allowed demo only, floors production."),
    ("event.biometric", "event", "FLOOR", "Selfie matching consent + retention", "Account-gated selfie matching, explicit consent, retention, non-biometric fallback."),
    ("cost.ledger", "cost", "FLOOR", "Cost claim backed by ledger", "Fraction-of-LLM-cost claims need tools/cost_ledger.py benchmark/report numbers, deterministic route first (references/token-economy.md)."),
    ("placeholder.prod-hotlink", "placeholder", "FLOOR", "No undeclared placeholder hotlink", "Hosted placeholder (Picsum/JSONPlaceholder/avatars) needs PLACEHOLDER-SERVICES.md dev-only+swap declaration; swap pre-launch (tools/placeholder_check.py; references/placeholder-services.md)."),
    ("placeholder.privacy", "placeholder", "FLOOR", "Placeholder privacy rejects", "Fake faces as proof, hosted QR APIs leaking URLs, webhook.site payloads, public Nominatim without policy note: local/self-host route instead."),
    ("placeholder.declared", "placeholder", "REFLEX", "Declared dev placeholder still present", "Declared dev-only placeholder host still in code; swap before launch."),
    ("finance.unit", "finance", "FLOOR", "Unit economics computed, not prose", "LTV:CAC/payback/runway via tools/finance_gtm.py with human inputs; losing verdict blocks build-spend claim (templates/FINANCE-GTM.md)."),
    ("validation.evidence", "finance", "FLOOR", "Validation evidence before build spend", "Interview/smoke/concierge/pre-sale target set first, Wilson verdict via finance_gtm.py experiment/interview (templates/VALIDATION.md)."),
    ("p1.retention-sunset", "p1", "FLOOR", "Retention computed + sunset planned", "Cohort D1/D7/D30 via tools/p1_ops.py retention; sunset notice/export/delete/comms EN+AR (templates/RETENTION-SUNSET.md)."),
    ("p1.appsec-compliance", "p1", "FLOOR", "AppSec scan + compliance evidence current", "p1_ops.py appsec (secrets/dangerous/SBOM) + compliance evidence not expired; OSS Opengrep/OSV/Syft/Gitleaks opt-in (templates/APPSEC-COMPLIANCE.md)."),
    ("p1.data-ops", "p1", "FLOOR", "Data quality + migration rollback", "p1_ops.py data-profile/data-plan: nulls/dupes, backup verified, rollback, dry-run (templates/DATA-OPS.md)."),
    ("p1.delivery", "p1", "FLOOR", "Client delivery SOW/sign-off/invoice math", "p1_ops.py delivery: milestones with acceptance, signoff owner, invoice=milestones+VAT (templates/CLIENT-DELIVERY.md)."),
    ("p1.cost-ab", "p1", "FLOOR", "Cost fraction proven by paired A/B", "p1_ops.py cost-ab: quality-equal pairs, median kit/naive ratio <0.5; context A/B labelled, host output A/B owed."),
    ("placeholder.registry", "placeholder", "FLOOR", "Placeholder registry valid", "references/placeholder-services.json entries carry licence/privacy/swap_out; router plan local-first (tools/placeholder_services.py)."),
    ("proof.host", "proof", "FLOOR", "Host proof artefact honest", "HOST-PROOF.md via tools/proof_dist.py host-proof: verdict/platform/steps/unverified; MCP only with in-session agent_folders/inspect_ui evidence."),
    ("proof.rival-claims", "proof", "FLOOR", "Rival comparison evidence-backed", "references/rivals.json scores carry evidence + as_of; stars are attention not quality (tools/proof_dist.py compare)."),
    ("proof.distribution", "proof", "FLOOR", "Distribution blockers + claim/version drift", "tools/proof_dist.py distribution/claims + tools/version_check.py: licence/publish/frozen blockers listed human, doc skill/rule counts and VERSION (get.sh/manifests/README/llms) match tree; references/versioning.md."),
    ("gulf.hijri", "gulf", "FLOOR", "Hijri/Gregorian calendar decision + conversion", "tools/gulf_format.py hijri/gregorian (tabular; official Umm al-Qura verify legal/religious dates); record calendar in GULF-FORMAT.md (references/gulf-format.md)."),
    ("gulf.iban", "gulf", "FLOOR", "GCC IBAN mod-97 + length, masked display", "tools/gulf_format.py iban: SA/AE/KW/QA/BH/OM lengths + mod-97; mask in display/logs, full IBAN only where needed."),
    ("gulf.phone-bidi", "gulf", "FLOOR", "GCC phone normalised + bidi-isolated in RTL", "tools/gulf_format.py phone/bidi: E.164 + display + tel:; LTR tokens isolated (<bdi>/dir=ltr/U+2066) in Arabic text."),
    ("gulf.money-vat", "gulf", "FLOOR", "Integer-halala money + VAT-inclusive split", "tools/gulf_format.py vat: halalas only, inclusive split sums exact, rate/treatment accountant-confirmed in GULF-FORMAT.md."),
    ("gulf.zatca-qr", "gulf", "FLOOR", "ZATCA simplified invoice fields + QR TLV", "tools/gulf_format.py zatca-qr/zatca-check: VAT-no shape, VAT math, line sums, QR payload match; Phase-2 clearance provider/accountant."),
    ("gulf.artefact", "gulf", "FLOOR", "Gulf format decisions recorded", "templates/GULF-FORMAT.md filled: calendar/digits/phone/IBAN/VAT/ZATCA decisions, no placeholders."),
    ("arabic.qa", "nohuman", "FLOOR", "Arabic deterministic machine-QA", "tools/arabic_qa.py: placeholder/bidi/letter-spacing/glossary/numeral/date/phone floors; machine-QA, native review labelled UNVERIFIED never fabricated."),
    ("provider.defaults", "nohuman", "FLOOR", "Provider defaults sandbox-first, env-only secrets", "templates/PROVIDERS.md + tools/provider_check.py --launch: defaults decided, live needs verified evidence, secrets env names only."),
    ("release.signing", "nohuman", "FLOOR", "Release manifest verify, no key in repo", "tools/release_sign.py manifest/verify: checksum manifest, signer ladder, tamper/extra/secret files floor."),
    ("assets.licence", "nohuman", "FLOOR", "Free assets per-asset licence + attribution", "tools/free_assets.py check: unlicensed/unattributed/hotlinked/redistributed-banned assets floor; registry references/free-assets.json."),
    ("assets.reference", "nohuman", "FLOOR", "Reference board mode + similarity gate", "Reference-only assets recorded with what_studied, never shipped as-is; IoU >=0.85 ownable-mark floor, >=0.92 derivative labelled."),
    ("host.automated-proof", "nohuman", "FLOOR", "Automated cold-path host proof", "tools/host_proof.py: unzip/sums/upgrade/install/MCP/UI/harness; HOST-PENDING without in-session attestation, never fake PASS."),
    ("artcraft.vc-ops", "nohuman", "FLOOR", "VectorCraft cost ops one-call jobs", "tools/vc_ops.py census/palette/trace-matrix/export/ladder/diff/commands; catalogue dump banned, cache+manifest, pinned CLI fail-closed."),
    ("artcraft.pc-ops", "nohuman", "FLOOR", "PhotoCraft cost ops one-call jobs", "tools/pc_ops.py census/exact-recolour/composite/fit/export/diff/sheet; exact hex never hue replace, cache+manifest."),
    ("artcraft.plugins", "nohuman", "FLOOR", "VC/PC WASM plugins built + headless-tested", "plugins-vcpc/: VC trace-QA/mark-ladder/exporter, PC exact-recolour; GUI UNVERIFIED labelled, references/artcraft-plugins.md."),
    ("skill.budget", "skill-budget", "FLOOR", "Skill L1/L2 budget, trigger collisions, install security", "tools/skill_budget.py --check: L1 auto/profile caps, body caps, TF-IDF trigger-collision floor, CRITICAL security scan of canonical skills; references/skill-budget.md. Pre-install: skill_budget.py --gate DIR (CRITICAL blocks)."),
    ("slop.gradient", "slop", "REFLEX", "No gradient/gradient-text default in shipped CSS", "Derive colour from subject/brand/data; gradient must mean something (tools/slop_check.py; references/ai-slop.md)."),
    ("slop.glass", "slop", "REFLEX", "No glassmorphism default", "Solid surfaces; blur only for overlay above moving content."),
    ("slop.radius", "slop", "REFLEX", "Radius is a scale, not sprawl/pill-heavy", "<=4 radii, none >=28px on surfaces; functional status pill exempt."),
    ("slop.glow", "slop", "REFLEX", "No glow/large soft shadow default", "Elevation scale; glow only when it means status/energy/light."),
    ("slop.badge-eyebrow", "slop", "REFLEX", "No badge pill / tracked-uppercase eyebrow", "Hierarchy from type/space; label real stages only."),
    ("slop.centered-hero", "slop", "REFLEX", "Hero not centered by default", "Start from buyer question/evidence; align to reading start."),
    ("slop.card-grid", "slop", "REFLEX", "No identical 3-card grid default", "Sequence/table/asymmetry for unequal content; pricing tiers record slop-allow reason."),
    ("slop.motion", "slop", "REFLEX", "No generic motion (marquee/counter/parallax/fade-up)", "Motion responds to state/input; content visible at rest; reduced-motion honoured."),
    ("slop.fake-proof", "slop", "FLOOR", "No invented proof / fake dashboard", "Named dated source or labelled placeholder; real product state, not mock dashboard/logo wall; gallery specimens carry figcaption/table caption + descriptive alt."),
    ("slop.copy", "slop", "REFLEX", "No AI copy cluster EN+AR", "Plain verb + fact; competitor-swap test; Arabic written, not hype-translated."),
    ("slop.arabic", "slop", "REFLEX", "No fake-italic Arabic", "Weight/size/colour emphasis; Arabic type tuned independently."),
    ("slop.cluster", "slop", "FLOOR", "Slop cluster: >=5 unchosen defaults together", "Re-derive from subject/audience/language/content, or slop-allow with client-tied reason per file."),
    ("brief.thin", "brief", "FLOOR", "Thin brief upscaled before design", "tools/brief_upscale.py upscale: 1-line brief -> BRIEF-UPSCALED.md category playbook (audience/offer/pages/draft copy EN+AR); thin (<25 facts) without it floors (Safa empty-facts failure; references/brief-upscale.md)."),
    ("brief.meta-placeholder", "brief", "FLOOR", "No meta-placeholder page copy", "Author draft copy from BRIEF-UPSCALED; 'facts to be supplied'/coming-soon/lorem on page floors. Placeholders = labelled fact slots + PLACEHOLDERS.md only."),
    ("brief.assumptions", "brief", "FLOOR", "Assumptions labelled GIVEN/INFERRED/PLACEHOLDER/OPTION", "Every upscaled field labelled; max 3 path-changing questions or just-do-it; correction checkpoint after first artefact; never invent proof/prices/clients."),
    ("layout.text-density", "layout", "FLOOR", "Marketing page not text everywhere", "tools/layout_plan.py plan: section->distinct component, <=40% text-only sections (references/layout-components.md)."),
    ("layout.component-variety", "layout", "FLOOR", ">=4 component types on marketing page", "Hero/feature-rows/timeline/table/faq/form/media mix per category recipe; text+form only floors."),
    ("layout.repeated-section", "layout", "REFLEX", "No repeated adjacent section component", "Anti-convergence: vary component per section or layout-allow: <client-tied reason>."),
    ("layout.no-media", "layout", "REFLEX", "Media/diagram present", "Own SVG diagram, VC/PC asset, or licence-recorded free asset; never decorative stock/fake dashboard."),
    ("layout.no-interactive", "layout", "REFLEX", "Interactive element present", "Form/details/button/input: page asks something of visitor."),
    ("layout.wall-of-text", "layout", "REFLEX", "No paragraph wall", "Component copy budgets; table/list/diagram instead of >55w paragraph clusters."),
    ("layout.page-inventory", "layout", "FLOOR", "Standard pages per category/depth EN+AR", "layout_plan.py pages: universal + category standards; lite=core labelled, standard=full, onepager explicit only; missing floors unless PAGE-WAIVERS.md reason."),
    ("layout.nav-default", "layout", "REFLEX", "Navigation is a designed axis, not default header", "layout_plan.py nav --category X: numbered nav options shown as images, recommendation labelled, user picks; data-nav=PATTERN recorded DESIGN.md/OPTIONS.md/LAYOUT-PLAN.md."),
    ("layout.nav-lang", "layout", "FLOOR", "Language switcher EN/AR present", "Visible lang switch + hreflang parity, RTL mirrored placement."),
    ("layout.footer-default", "layout", "REFLEX", "Footer is a designed axis, not generic links+copyright", "layout_plan.py footer --category X: numbered footer options shown as images, recommendation labelled, user picks, anti-convergence vs last project; data-footer=PATTERN recorded."),
    ("census.missing", "skill-census", "FLOOR", "Skill census before stage", "tools/skill_census.py PROJECT --stage <stage> --write: inventory harness skills vs stage pack, decision per skill (use-existing/use-kit/pull-missing/conflict/waived). No census = agent ignores kit skills or duplicate-pulls."),
    ("census.ignored", "skill-census", "FLOOR", "Stage skill not ignored", "Every stage-pack skill needs a census decision: use-existing, use-kit, pull-missing, or waived+reason. Silent skip floors."),
    ("census.duplicate", "skill-census", "FLOOR", "No duplicate skill pull", "Identical skill already available: decision is use-existing, never pull-missing. Pull is the delta only; tokens saved reported."),
    ("census.conflict", "skill-census", "FLOOR", "Skill conflict resolved, not duplicated", "Same name, different content, no version order: record the decision (use-existing/use-kit/waived) in SKILL-CENSUS.json; never silent duplicate."),
    ("entry-state.scan", "entry-state", "FLOOR", "Existing assets scanned before intake routes", "Intake is scan-first, never restart/overwrite: tools/project_scan.py PATH --write emits ENTRY-STATE.md (state/tags, reuse-vs-redo, entry stage, skipped-stage evidence, licence/provenance; references/entry-states.md). Existing design/code/content/brand/backend/assets without it floor."),
    ("present.story", "present", "FLOOR", "Home story-first, not counts/catalog", "Grievance/problem, method/how, proof, join/CTA, FAQ/limits on home before counts (tools/present_check.py; references/present-gate.md)."),
    ("present.motion", "present", "FLOOR", "Motion/transitions present or waived", "Transition/animation applied (declared-but-dead keyframes floor) + prefers-reduced-motion, or PRESENT-WAIVERS.md motion: <human reason>."),
    ("present.fidelity", "present", "FLOOR", "Exact fidelity to picked design", "Picked design declared => FIDELITY.md side-by-side vs picked source; adaptation presented as picked floors."),
    ("present.reference", "present", "FLOOR", "Reference comparison recorded", "PRESENT.md names reference(s), taken=structure, not taken=text/assets, or none+reason."),
    ("present.completeness", "present", "FLOOR", "Before-present completeness checklist", "PRESENT.md story/motion/fidelity/reference/screenshots/axe/crawl/detector each [x]+evidence, waived+reason, or UNVERIFIED."),
    ("complete.manifest", "completeness", "FLOOR", "Completeness manifest before present", "COMPLETENESS.md every axis pass+evidence / human-waived / UNVERIFIED-labelled; no present/merge-ready incomplete (tools/completeness_check.py; references/completeness.md)."),
    ("story.arc", "completeness", "FLOOR", "Story arc grievance-method-proof-join", "Home story-first, not counts/catalog: enemy/grievance, method, runnable proof, join/CTA."),
    ("motion.inventory", "completeness", "FLOOR", "Motion/transitions present or human-waived", "Reveal/hover/page/picker motion in shipped CSS/JS; static screenshot is not motion proof."),
    ("motion.reduced", "completeness", "FLOOR", "Reduced-motion honoured", "prefers-reduced-motion in shipped CSS/JS; transform/opacity only, no layout shift."),
    ("fidelity.picked", "completeness", "FLOOR", "Exact fidelity to picked design", "Picked-source hash + side-by-side; only counts/links/version may change, adaptation floors."),
    ("reference.bar", "completeness", "FLOOR", "Reference comparison before present", "Named references side-by-side, gaps listed; studied is not compared."),
    ("states.matrix", "completeness", "FLOOR", "Interactive states matrix", "Empty/loading/error/success/disabled evidence for interactive surfaces."),
    ("surface.matrix", "completeness", "FLOOR", "Surface matrix responsive/dark/print", "360/768/1440 evidence, dark if claimed, print stylesheet."),
    ("truth.derived", "completeness", "FLOOR", "Counts derived, not hardcoded drift", "Skill/rule/version counts generated from source; hardcoded disagreeing count floors."),
    ("proof.interactive", "completeness", "FLOOR", "Interactive proof, not screenshot only", "Video/GIF/scripted-click evidence for picker/interaction claims."),
    ("quality.budgets", "completeness", "FLOOR", "A11y/perf budgets measured", "Axe 0 critical, LCP/CLS/JS budget, keyboard path; UNVERIFIED never silent pass."),
    ("launch.smoke", "completeness", "FLOOR", "Launch smoke forms/legal/deploy", "Form endpoint or labelled placeholder, privacy/terms, analytics consent, deploy health+rollback."),
    ("partials.drift", "partials", "FLOOR", "Rendered pages match partials/sources", "Edit docs/_partials or docs/_src, run tools/build_site.py; never hand-edit rendered pages."),
    ("partials.duplicated", "partials", "FLOOR", "No duplicated chrome in page sources", "Nav/footer/head live once in docs/_partials; sources are body-only."),
    ("seo.meta", "seo", "FLOOR", "Title/description present, sized, unique-ish", "Per-page title 10-70, description 50-170 chars in _src frontmatter (launch/seo-content-ops)."),
    ("seo.canonical-hreflang", "seo", "FLOOR", "Canonical self + hreflang absolute both ways", "Absolute canonical; EN/AR hreflang en/ar/x-default where alternate exists."),
    ("seo.social", "seo", "FLOOR", "OG + Twitter complete", "og type/title/description/url/image/locale + twitter card/title/description/image."),
    ("seo.sitemap-robots", "seo", "FLOOR", "Sitemap covers pages, robots points to it", "Generated by tools/build_site.py; never hand-maintain."),
    ("seo.schema", "seo", "FLOOR", "JSON-LD valid, truthful only", "No fake ratings/reviews; structured data only if true."),
    ("seo.structure", "seo", "FLOOR", "One h1, img alt, internal links resolve", "SEO structure basics per page (tools/seo_check.py)."),
    ("components.registry", "components", "FLOOR", "Component registry design->FigCraft->code in sync", "components/registry.json single source; tools/components.py check."),
    ("components.provenance", "components", "FLOOR", "Shipped partials have canvas+design2code provenance or waiver; planned labelled planned", "Hand HTML bypassing FigCraft/design2code floors; output hash drift floors. See references/component-cycle.md."),
    ("plugins.published", "plugins", "FLOOR", "Plugins shipped or honestly build-required", "plugins.json registry; shipped binary+manifest exist and pack in release (tools/plugins.py)."),
    ("release.freshness", "completeness", "FLOOR", "Release ships what site claims", "docs/releases/v<VERSION>.md exists with derived counts (rules/core/pulled-in); CHANGELOG Unreleased <=8 entries or a release is owed (tools/release_freshness.py). Site ahead of installable release floors."),
    ("entry.registry", "entry", "FLOOR", "Entry points/flows registry complete", "references/entry-flows.json every entry flow+exit+error+owner; tools/entry_flows_check.py."),
    ("entry.diagram", "entry", "FLOOR", "Entry flows diagrammed GitHub+Pages", "references/entry-flows.md Mermaid >=5 + docs flows EN/AR name every entry/missing id."),
    ("entry.vcpc-decision", "entry", "FLOOR", "VC/PC optional = agent decides, everything provided", "tools/artcraft_decide.py criteria/fetch/fallback/ROUTING; human-pick opt-in wording floors."),
    ("entry.missing-nodes", "entry", "FLOOR", "Missing entry/flow nodes tracked", "missing[] severity/status/evidence/proposed node; silent gaps floor."),
    ("layout.overflow", "layout", "FLOOR", "Long strings wrap in-column, never overlap", "Slash/URL/code tokens overflow-wrap:anywhere, grid minmax(0,..)+min-width:0 children, pre scrolls; tools/overflow_check.py + browser audit desktop/mobile/AR."),
    ("layout.page-variety", "layout", "FLOOR", "Inner pages distinct archetypes, not one template", "data-layout per page, distinct archetypes EN/AR pair max, >=3 components, archetype CSS; tools/page_design_check.py. Kit Pages may not bypass layout gates."),
    ("diagram.spec", "diagram", "FLOOR", "Diagram specs valid EN/AR, no orphans/overflow", "diagrams/*.json via tools/diagram.py check; labels <=64, label_ar authored, gap/error path shown."),
    ("diagram.a11y-twin", "diagram", "FLOOR", "Diagram SVG a11y + table twin", "Rendered SVG title/desc/role=img + emit table text twin; image-only diagram floors."),
    ("diagram.engine-pin", "diagram", "FLOOR", "Diagram engines pinned, licence-fenced", "D2 v0.12.1 MPL-2.0 / Mermaid CLI 12.2.0 MIT pinned fetch; PlantUML MIT-jar legacy only; Structurizr/Kroki rejected (references/diagramming.md)."),
    ("i18n.parity", "i18n", "FLOOR", "Locale dictionaries identical keys/placeholders", "tools/i18n.py check: missing/extra keys, placeholder mismatch, broken ICU syntax (unbalanced braces, plural/select without other), template key absent from a dictionary floor. One template + _i18n/{en,ar}.json (references/i18n.md)."),
    ("i18n.single-source", "i18n", "FLOOR", "No separate per-locale HTML pages", "Hand-maintained ar/ HTML tree beside templates = drift (AR ٣٧/١٩٤ vs EN 38/229); render locales from one template set, generated trees never hand-edited."),
    ("i18n.derived-counts", "i18n", "FLOOR", "Counts derived, Arabic-Indic in AR", "{{num:N}}/derived tokens only; typed per-locale counts floor via site_data parity incl. Arabic-Indic numerals."),
    ("redundancy.exact-duplicate", "redundancy", "FLOOR", "No unallowlisted exact-duplicate files >=2KB", "Single-source/generate/point at canonical; intentional copies (mirrors generated, EN/AR, licence, served-tree, snapshots) allowlisted with reason in tools/redundancy_check.py."),
    ("redundancy.srcset-truth", "redundancy", "FLOOR", "srcset width descriptors match actual image width", "Descriptor Nw must equal real pixel width; fake responsive variants (byte-identical -800 copies, -1600 claiming 1280w at 640px) floor."),
    ("kit.exec-bit", "kit", "FLOOR", "Tracked .sh executable (100755)", "Snapshot/API pushes strip exec bits: a tracked .sh at 100644 breaks ./install.sh on fresh clone. Restore mode via real git push; never mask by invoking via bash in CI."),
]
RULE_BY_ID = {r[0]: r for r in RULES}

KEYWORD_RULES = [
    (r"absolute-density|transcription density", "frontend.absolute-density"),
    (r"arabic letter-spacing", "rtl.arabic-letter-spacing"),
    (r"og:locale|hreflang x-default", "launch.og-locale-parity"),
    (r"front matter|color tokens|typography tokens", "design.frontmatter"),
    (r"missing '##", "design.sections"),
    (r"below AA|contrast", "design.contrast"),
    (r"placeholder copy", "design.placeholder"),
    (r"vanity stat", "design.vanity"),
    (r"gradient", "design.gradient"),
    (r"cream|purple|Inter \+", "design.palette-default"),
    (r"eyebrow", "design.eyebrow"),
    (r"pill-heavy|radius", "design.radius"),
    (r"generic copy", "design.generic-copy"),
    (r"label|aria-label", "frontend.label"),
    (r"alt", "frontend.alt"),
    (r"focus", "frontend.focus"),
    (r"magic|literal", "frontend.magic"),
    (r"undefined|never defined|vars_undefined", "frontend.token"),
    (r"heading level", "frontend.states"),
    (r"div", "frontend.div-soup"),
    (r"absolute", "frontend.absolute"),
    (r"live <text>", "logo.live-text"),
    (r"distinct colours", "logo.colours"),
    (r"smaller than 1/48|vanish", "logo.small-size"),
    (r"aspect", "logo.aspect"),
    (r"<title>", "logo.title"),
    (r"decimals", "logo.coords"),
    (r"path commands", "logo.commands"),
    (r"bidi isolation", "rtl.bidi-placeholder"),
]

CODE_EXT = {".html", ".htm", ".tsx", ".jsx", ".ts", ".js", ".vue", ".svelte", ".css", ".scss"}
SKIP_DIRS = {".git", "node_modules", "vendor", "__pycache__", ".agents", ".claude", ".grok", "figcraft", "apps", ".kit-backup"}  # install-owned trees: bundled app/vendor files are not kit product code (cold-path proof 2026-12-21)
# Nested-only skips: examples/templates/fixtures/projects are not product
# surface when scanning a parent tree, but scanning one directly works.
NESTED_SKIP = {"examples", "templates", "fixtures", "projects", "figcraft-plugins", "tests", "scaffolds", "benchmarks"}  # scaffolds: starting state, gates apply to stamped projects; benchmarks: anonymised rival/baseline artefacts are evidence, not product (scan benchmarks/ directly to gate them)
# Consultation proof is not product surface; superseded is history.
PROOF_DIRS = {"option-proof", "consultation-boards", "proofs", "proof", "axes", "checks"}
SUPERSEDED_DIRS = {"superseded"}
PRODUCT_CHECKERS = {"frontend-lint", "rtl", "copy", "nav", "launch",
                    "stack-lint", "engineering", "design-qa",
                    "interaction", "slop", "layout", "present",
                    "completeness", "browser"}


# Every checker name --only/--skip may name. An unknown name is a
# usage error (exit 2), never a silent no-op that runs nothing
# and reports PASS.
CHECKERS = {
    "adapter", "agent-config", "agent-tooling", "bundle",
    "catalog", "commerce", "component-a11y", "copy", "coverage",
    "design-lint", "design-qa", "engineering", "evals",
    "findings", "improvement", "frontend-lint", "harness", "interaction",
    "factory", "gulf", "launch", "lightning", "lock", "logo-audit", "nav",
    "options", "placeholder", "event", "cost", "finance", "p1", "proof", "recreate", "repetition", "router",
    "router-helpers", "routing", "rtl", "spec", "stack", "stack-lint",
    "slop", "present", "stage", "svg-lint", "template-render", "tokens", "workspace", "nohuman", "entry-state", "skill-budget", "skill-census", "brief", "layout", "exec-bit", "redundancy",
    # wired 2026-12-25 redundancy round: these ran inside
    # check_partials_seo/check_completeness but were not nameable,
    # so --only/--skip/--changed silently could not select them.
    "completeness", "partials", "seo", "components", "plugins",
    "entry", "overflow", "page-design", "i18n", "diagram", "browser",
    "script-gate",
}

# Scan roots for root-relative exemptions, set in main().
ROOTS = []


def _rel_parts(path):
    """Path parts relative to a scan root, or None outside roots.

    Exemptions are root-relative: a project that merely LIVES
    under a directory named proofs/checks/superseded (an ancestor
    of the target) is product surface, not proof. Only a
    proof/superseded dir inside the scanned tree exempts."""
    if not path:
        return None
    raw = Path(str(path)).expanduser()
    p = raw if raw.is_absolute() else Path.cwd() / raw
    try:
        p = p.resolve()
    except OSError:
        pass
    for root in ROOTS:
        try:
            rel = p.relative_to(Path(root).resolve())
        except (ValueError, OSError):
            continue
        return rel.parts
    # Subchecker paths are sometimes root-relative already
    # ("proofs/bad.html"); only then read them as given. A
    # relative TARGET under proofs/ resolved against its root
    # above, so it is not exempted by its own ancestor.
    if not raw.is_absolute() and raw.parts and \
            raw.parts[0] in PROOF_DIRS | SUPERSEDED_DIRS:
        return raw.parts
    return None


def _in_dirs(path, names):
    parts = _rel_parts(path)
    return bool(parts) and bool(set(parts) & names)


def is_proof(path):
    return _in_dirs(path, PROOF_DIRS)


def is_superseded(path):
    return _in_dirs(path, SUPERSEDED_DIRS)


def has_index(d):
    """Site root: index.html in any case (INDEX.HTML is a site)."""
    try:
        return any(c.is_file() and c.name.lower() in
                   ("index.html", "index.htm")
                   for c in Path(d).iterdir())
    except OSError:
        return False


FALLBACK_RULE = {"design-lint": "design.finish", "repetition": "repetition.watch",
                   "frontend-lint": "frontend.states", "svg-lint": "svg.hygiene",
                   "logo-audit": "logo.commands", "rtl": "rtl.physical",
                   "launch": "launch.evidence", "tokens": "tokens.valid",
                   "harness": "harness.config", "catalog": "catalog.spec",
                   "evals": "evals.scaffold", "lock": "lock.pins", "routing": "routing.blank",
                   "stage": "stage.skipped", "coverage": "coverage.hole",
                   "nav": "nav.dead-link", "recreate": "recreate.loop", "stack": "stack.layers",
                   "copy": "copy.placeholder-writing", "engineering": "eng.complexity", "findings": "findings.unowned", "improvement": "improvement.unowned", "bundle": "bundle.spec", "agent-tooling": "frontend.agent-tooling", "component-a11y": "frontend.component-a11y", "template-render": "frontend.template-render", "lightning": "frontend.lightning", "commerce": "commerce.storefront", "router-helpers": "router.helpers", "options": "options.presentation", "design-qa": "design-qa.target-size", "slop": "slop.cluster", "interaction": "ux.autocomplete", "spec": "spec.structure", "factory": "factory.bounds", "workspace": "workspace.entry", "skill-budget": "skill.budget", "brief": "brief.thin", "layout": "layout.text-density", "present": "present.completeness",
                   "completeness": "complete.manifest", "partials": "partials.drift",
                   "seo": "seo.meta", "components": "components.registry",
                   "plugins": "plugins.published", "entry": "entry.registry",
                   "overflow": "layout.overflow", "page-design": "layout.page-variety",
                   "i18n": "i18n.parity", "diagram": "diagram.spec",
                   "browser": "launch.evidence", "gulf": "gulf.artefact",
                   "p1": "p1.retention-sunset", "finance": "finance.unit",
                   "proof": "proof.host", "stack-lint": "stack.raw-output",
                   "event": "event.join", "placeholder": "placeholder.registry",
                   "redundancy": "redundancy.exact-duplicate", "cost": "cost.ledger",
                   "nohuman": "arabic.qa", "entry-state": "entry-state.scan",
                   "skill-census": "census.missing", "adapter": "adapter.contract",
                   "agent-config": "agent-config.security", "router": "router.artefact",
                   "exec-bit": "kit.exec-bit", "script-gate": "lock.pins"}

def finding(checker, severity, message, path=None, rule_id=None):
    # Validate, never crash: a subchecker emitting an uncatalogued
    # id (gulf.bidi, 2026-12-25 audit) used to KeyError the whole
    # detector. Unknown id -> checker fallback, id kept in message.
    if severity not in ("FLOOR", "REFLEX", "FINISH", "INFO"):
        severity = "FLOOR"
    if rule_id is not None and rule_id not in RULE_BY_ID:
        message = f"[{rule_id}] {message}"
        rule_id = None
    for pattern, rid in ([] if rule_id else KEYWORD_RULES):
        if re.search(pattern, message, re.I):
            rule_id = rid
            break
    if rule_id is None:
        rule_id = FALLBACK_RULE.get(checker, "design.finish")
    rule = RULE_BY_ID[rule_id]
    return {"checker": checker, "rule": rule_id, "severity": severity,
            "title": rule[3], "message": message.strip(),
            "path": str(path) if path else None, "fix": rule[4]}


def run(cmd, cwd=None):
    p = subprocess.run(cmd, capture_output=True, text=True, cwd=cwd)
    return p.returncode, (p.stdout or "") + (p.stderr or "")


def collect(targets):
    files, dirs = [], []
    for t in targets:
        p = Path(t).expanduser()
        if p.is_dir():
            dirs.append(p)
            for root, sub, names in os.walk(p):
                sub.sort(); names = sorted(names)
                sub[:] = [d for d in sub if d not in SKIP_DIRS
                          and d not in SUPERSEDED_DIRS
                          and not (d in NESTED_SKIP and p.resolve().name not in NESTED_SKIP)]
                for n in names:
                    files.append(Path(root) / n)
        elif p.is_file():
            files.append(p)
        else:
            return None, None, t
    return files, dirs, None


def is_kit(dirs, files):
    for d in dirs:
        if (d / "skills-lock.json").exists() and (d / "skills").is_dir() and (d/"VERSION").exists() and (d/"tools"/"detector.py").exists() and (d/"AGENTS.md").exists():
            return d
    return None


def parse_labelled(checker, out, path=None):
    """Parse '  FLOOR: msg' / '  FAIL: msg' / '  WARN: msg' style lines."""
    sev_map = {"FLOOR": "FLOOR", "FAIL": "FLOOR", "REFLEX": "REFLEX",
               "WARN": "REFLEX", "FINISH": "FINISH", "INFO": "INFO"}
    found = []
    for line in out.splitlines():
        m = re.match(r"\s*(FLOOR|REFLEX|FINISH|FAIL|WARN|INFO):\s*(.+)", line)
        if m:
            found.append(finding(checker, sev_map[m.group(1)], m.group(2), path))
    return found


RULE_LINE = re.compile(
    r"^\s*(FLOOR|REFLEX|FINISH|INFO)[: ]+"
    r"([a-z][a-z0-9-]*\.[a-z0-9][a-z0-9-]*)[: ]+(.*)$")

def parse_rule_lines(checker, out, fallback, path=None, classify=None):
    """Findings from 'FLOOR rule.id: msg' lines, subrule preserved.

    Lines without a catalogued id fall back via classify(msg) or
    `fallback` — never collapsed to the last line (the old
    check_partials_seo kept one finding per checker)."""
    fnd = []
    for line in out.splitlines():
        m = RULE_LINE.match(line)
        if m and m.group(2) in RULE_BY_ID:
            fnd.append(finding(checker, m.group(1), m.group(3),
                               path, rule_id=m.group(2)))
        elif re.match(r"\s*(FLOOR|REFLEX|FINISH|INFO)[: ]", line):
            sev = line.strip().split(":", 1)[0].split()[0]
            msg = re.sub(r"^\s*(FLOOR|REFLEX|FINISH|INFO)[: ]+", "", line)
            rid = classify(msg) if classify else fallback
            fnd.append(finding(checker, sev, msg, path, rule_id=rid))
    return fnd

# present.* and completeness axes are the same condition asked
# twice (site evidence vs manifest row). Alias table: when both
# floor the same path, the completeness finding stands and the
# present duplicate is suppressed — one floor per condition.
# Standalone present_check/completeness_check keep full output.
PRESENT_ALIAS = {"present.story": "story.arc",
                 "present.motion": "motion.inventory",
                 "present.fidelity": "fidelity.picked",
                 "present.reference": "reference.bar",
                 "present.completeness": "complete.manifest"}

def dedupe_findings(results):
    """Exact-duplicate findings collapse; present/completeness
    alias duplicates suppress. Mutates results in place."""
    complete = {(f["rule"], f.get("path"))
                for r in results if r["checker"] == "completeness"
                for f in r["findings"]}
    seen = set()
    for r in results:
        kept = []
        for f in r["findings"]:
            if r["checker"] == "present" and \
                    (PRESENT_ALIAS.get(f["rule"]), f.get("path")) in complete:
                continue
            key = (f["rule"], f["severity"], f.get("path"),
                   " ".join(f["message"].lower().split()))
            if key in seen:
                continue
            seen.add(key); kept.append(f)
        r["findings"] = kept
        if r["status"] == "findings" and not kept:
            r["status"] = "pass"

def check_slop(ctx):
    # slop: AI-default cluster shipped HTML/CSS/copy (ai-slop.md)
    if ctx.wanted("slop"):
        if ctx.kit:
            rc, out = run([ctx.py, str(TOOLS / "slop_check.py"), "--fixtures"], cwd=str(ctx.kit))
            fnd = [] if rc == 0 else [finding("slop", "FLOOR", "slop_check fixtures failed", rule_id="slop.cluster")]
            ctx.record("slop", fnd, "fixtures (kit target)")
        elif ctx.code:
            _, out = run([ctx.py, str(TOOLS / "slop_check.py"), "--json"] + [str(c) for c in ctx.code])
            try:
                fnd = [finding("slop", e["severity"], e["message"], e.get("file"), rule_id=e["rule"]) for e in json.loads(out)]
            except (json.JSONDecodeError, KeyError):
                fnd = [finding("slop", "FLOOR", "slop_check output unparseable")]
            ctx.record("slop", fnd, f"{len(ctx.code)} code files")
        else:
            ctx.skipped("slop", "no code files in target")

def check_layout(ctx):
    # layout: text-everywhere + standard pages (layout-components.md)
    if ctx.wanted("layout"):
        if ctx.kit:
            rc, out = run([ctx.py, str(TOOLS / "layout_plan.py"), "--fixtures"], cwd=str(ctx.kit))
            fnd = [] if rc == 0 else [finding("layout", "FLOOR", "layout_plan fixtures failed", rule_id="layout.text-density")]
            ctx.record("layout", fnd, "fixtures (kit target)")
        elif ctx.dirs:
            fnd = []
            for site in ctx.dirs:
                _, out = run([ctx.py, str(TOOLS / "layout_plan.py"), "check", "--json", str(site)])
                try:
                    for e in json.loads(out):
                        fnd.append(finding("layout", e["severity"], e["message"], e.get("file"), rule_id=e["rule"]))
                except (json.JSONDecodeError, KeyError):
                    fnd.append(finding("layout", "FLOOR", "layout_plan output unparseable", site, rule_id="layout.text-density"))
            ctx.record("layout", fnd, f"{len(ctx.dirs)} project target(s)")
        else:
            ctx.skipped("layout", "no project dir")


def check_present(ctx):
    if ctx.wanted("present"):
        if ctx.kit:
            rc, out = run([ctx.py, str(TOOLS / "present_check.py"), "--fixtures"], cwd=str(ctx.kit))
            fnd = [] if rc == 0 else [finding("present", "FLOOR", "present_check fixtures failed", rule_id="present.completeness")]
            ctx.record("present", fnd, "fixtures (kit target)")
        elif ctx.dirs:
            fnd = []
            for site in ctx.dirs:
                _, out = run([ctx.py, str(TOOLS / "present_check.py"), "--json", str(site)])
                try:
                    for e in json.loads(out):
                        fnd.append(finding("present", e["severity"], e["message"], e.get("file"), rule_id=e["rule"]))
                except (json.JSONDecodeError, KeyError):
                    fnd.append(finding("present", "FLOOR", "present_check output unparseable", site, rule_id="present.completeness"))
            ctx.record("present", fnd, f"{len(ctx.dirs)} site target(s)")
        else:
            ctx.skipped("present", "no site dir")

def check_completeness(ctx):
    if ctx.wanted("completeness"):
        if ctx.kit:
            rc, out = run([ctx.py, str(TOOLS / "completeness_check.py"), "--fixtures"], cwd=str(ctx.kit))
            fnd = [] if rc == 0 else [finding("completeness", "FLOOR", "completeness fixtures failed", rule_id="complete.manifest")]
            ctx.record("completeness", fnd, "fixtures (kit target)")
        elif ctx.dirs:
            fnd = []
            for site in ctx.dirs:
                if not (site / "COMPLETENESS.md").exists() and not (site / "index.html").exists():
                    continue
                _, out = run([ctx.py, str(TOOLS / "completeness_check.py"), "--json", str(site)])
                try:
                    for e in json.loads(out):
                        fnd.append(finding("completeness", e["severity"], e["message"], site, rule_id=e["rule"]))
                except (json.JSONDecodeError, KeyError):
                    fnd.append(finding("completeness", "FLOOR", "completeness output unparseable", site, rule_id="complete.manifest"))
            ctx.record("completeness", fnd, f"{len(ctx.dirs)} project target(s)")
        else:
            ctx.skipped("completeness", "no project dir")



def _classify(name):
    """Unlabelled FLOOR line -> subrule by content (entry/components/
    i18n/diagram/partials emitters print prose, not rule ids)."""
    def pick(msg):
        m = msg.lower()
        if name == "entry":
            if "vc/pc" in m or "opt-in" in m or "optional" in m:
                return "entry.vcpc-decision"
            if any(k in m for k in ("mermaid", "flows.page", "entry-flows.md",
                                    "does not name", "inline svg", "cdn")):
                return "entry.diagram"
            if any(k in m for k in ("severity", "status", "proposed_node",
                                    "blocks_entry", "missing gap")):
                return "entry.missing-nodes"
            return "entry.registry"
        if name == "components":
            return ("components.provenance" if any(k in m for k in
                    ("provenance", "planned", "shipped", "partial", "hash",
                     "waiver", "canvas")) else "components.registry")
        if name == "i18n":
            if "separate" in m or "single-source" in m or "ar/ tree" in m:
                return "i18n.single-source"
            if "count" in m or "arabic-indic" in m:
                return "i18n.derived-counts"
            return "i18n.parity"
        if name == "diagram":
            if any(k in m for k in ("title", "desc", "role=img", "table",
                                    "a11y", "text alternative")):
                return "diagram.a11y-twin"
            if any(k in m for k in ("engine", "pinned", "licence", "license")):
                return "diagram.engine-pin"
            return "diagram.spec"
        if name == "partials":
            return ("partials.duplicated" if "duplicat" in m or "chrome" in m
                    else "partials.drift")
        return None
    return pick

def check_partials_seo(ctx):
    for name, cmd, rule in [("partials", ["build_site.py", "--check"], "partials.drift"),
                            ("seo", ["seo_check.py", "docs"], "seo.meta"),
                            ("components", ["components.py", "check"], "components.registry"),
                            ("plugins", ["plugins.py", "verify"], "plugins.published"),
                            ("entry", ["entry_flows_check.py"], "entry.registry"),
                            ("overflow", ["overflow_check.py", "docs"], "layout.overflow"),
                            ("page-design", ["page_design_check.py", "docs"], "layout.page-variety"),
                            ("i18n", ["i18n.py", "check", "templates/i18n", "docs"], "i18n.parity"),
                            ("diagram", ["diagram.py", "check"] + ([str(x) for x in sorted((ctx.kit/"diagrams").glob("*.json"))] if ctx.kit else []), "diagram.spec")]:
        if ctx.wanted(name):
            if ctx.kit:
                rc, out = run([ctx.py, str(TOOLS / cmd[0])] + cmd[1:], cwd=str(ctx.kit))
                fnd = parse_rule_lines(name, out, rule,
                                       classify=_classify(name))
                if rc != 0 and not fnd:
                    fnd = [finding(name, "FLOOR",
                                   out.strip().splitlines()[-1]
                                   if out.strip() else f"{name} failed",
                                   rule_id=rule)]
                ctx.record(name, fnd, "kit site/registry")
            else:
                ctx.skipped(name, "kit target only")

def check_copy_launch(ctx):
    # copy
    if ctx.wanted("copy"):
        html = [f for f in ctx.files
                if (f.suffix.lower() in (".html", ".htm")
                    or f.name == "COPY.md")
                and not is_proof(f) and not is_superseded(f)]
        if html:
            _, out = run([ctx.py, str(TOOLS / "copy_check.py"), "--json"] + [str(h) for h in html])
            fnd = []
            try:
                for e in json.loads(out):
                    rid = ("copy.cadence" if re.search(
                        r"banned cadence|hype verb|generic category|antithesis",
                        e["message"], re.I) else "copy.placeholder-writing")
                    fnd.append(finding("copy", e["severity"], e["message"],
                                       e.get("file"), rule_id=rid))
            except (json.JSONDecodeError, KeyError):
                fnd.append(finding("copy", "FLOOR", "copy_check output unparseable"))
            ctx.record("copy", fnd, f"{len(html)} html/COPY.md files")
        else:
            ctx.skipped("copy", "no html/COPY.md in target")

    # launch
    if ctx.wanted("launch"):
        if ctx.sites:
            fnd = []
            for site in ctx.sites:
                rc, out = run([ctx.py, str(TOOLS / "launch_check.py"), "--no-compose", str(site)])
                for line in out.splitlines():
                    if line.lower().startswith(("missing", "fail", "not ready")) or "✗" in line:
                        fnd.append(finding("launch", "FLOOR", line, site))
                if rc != 0 and not fnd:
                    fnd.append(finding("launch", "FLOOR", f"launch_check exit {rc}: {out.strip().splitlines()[-1] if out.strip() else ''}", site))
            ctx.record("launch", fnd, f"{len(ctx.sites)} site(s)")
        else:
            ctx.skipped("launch", "no site dir (index.html) in target")

    # tokens
    if ctx.wanted("tokens"):
        token_files = [f for f in ctx.files if f.name.endswith(".tokens.json")]
        if ctx.kit or token_files:
            cmd = [ctx.py, str(TOOLS / "tokens_compile.py"), "--check"]
            if token_files and not ctx.kit:
                cmd += ["--src", str(token_files[0])]
            rc, out = run(cmd, cwd=str(ctx.kit) if ctx.kit else None)
            fnd = [] if rc == 0 else [finding("tokens", "FLOOR", l) for l in out.splitlines() if l.strip()][:10]
            ctx.record("tokens", fnd, "DTCG validate + drift")
        else:
            ctx.skipped("tokens", "no *.tokens.json / kit target")




def check_design_code(ctx):
    # design-lint
    if ctx.wanted("design-lint"):
        if ctx.design_mds:
            fnd = []
            linted = 0
            for md in ctx.design_mds:
                # Stamped blank DESIGN.md must not floor a pre-pick
                # project whose design stage is waived/deferred-human
                # in STAGES.md; floors return once design is active.
                stages = md.parent / "STAGES.md"
                if stages.exists() and re.search(
                        r"^\|\s*design\s*\|\s*(waived|deferred-human)\s*\|\s*\S",
                        stages.read_text(errors="ignore"), re.M):
                    continue
                linted += 1
                _, out = run([ctx.py, str(TOOLS / "design-lint.py"), str(md)])
                fnd += parse_labelled("design-lint", out, md)
            if linted:
                ctx.record("design-lint", fnd, f"{linted} DESIGN.md")
            else:
                ctx.skipped("design-lint", "design stage waived/deferred-human")
        else:
            ctx.skipped("design-lint", "no DESIGN.md in target")

    # repetition
    if ctx.wanted("repetition"):
        against = [Path(a) for a in ctx.args.against]
        briefs = ctx.design_mds + against
        if len(briefs) >= 2:
            _, out = run([ctx.py, str(TOOLS / "repetition-check.py")] + [str(b) for b in briefs])
            fnd = []
            for line in out.splitlines():
                if "FLOOR" in line and "verdict" not in line.lower():
                    fnd.append(finding("repetition", "FLOOR", line, briefs[0],
                                       rule_id="repetition.overlap"))
                elif "WATCH" in line:
                    fnd.append(finding("repetition", "REFLEX", line, briefs[0],
                                       rule_id="repetition.watch"))
            ctx.record("repetition", fnd, f"{len(briefs)} briefs compared")
        else:
            ctx.skipped("repetition", "needs >=2 DESIGN.md or --against")

    # frontend-lint
    if ctx.wanted("frontend-lint"):
        if ctx.code:
            _, out = run([ctx.py, str(TOOLS / "frontend-lint.py"), "--json"] + [str(c) for c in ctx.code])
            fnd = []
            try:
                for entry in json.loads(out):
                    for f in entry.get("findings", []):
                        sev = {"blocking": "FLOOR", "major": "REFLEX"}.get(f.get("severity"), "FINISH")
                        fnd.append(finding("frontend-lint", sev, f["message"], entry.get("file")))
            except (json.JSONDecodeError, KeyError):
                fnd.append(finding("frontend-lint", "FLOOR", "frontend-lint output unparseable"))
            ctx.record("frontend-lint", fnd, f"{len(ctx.code)} code files")
        else:
            ctx.skipped("frontend-lint", "no code files in target")

    # svg-lint + logo-audit
    for name, script in (("svg-lint", KIT / "skills/svg-icon-logo/bin/svg-lint.py"),
                         ("logo-audit", KIT / "skills/svg-icon-logo/bin/logo-audit.py")):
        if ctx.wanted(name):
            if ctx.svgs and script.exists():
                fnd = []
                for svg in ctx.svgs:
                    if 'diagrams' in svg.parts: continue  # diagram SVG live text is correct, not a logo master
                    rc, out = run([ctx.py, str(script), str(svg)])
                    fnd += parse_labelled(name, out, svg)
                    if name == "svg-lint" and rc != 0 and not parse_labelled(name, out, svg):
                        tail = [l for l in out.splitlines() if l.strip()][-1:]
                        fnd.append(finding(name, "FLOOR", tail[0] if tail else "svg-lint failed", svg))
                ctx.record(name, fnd, f"{len(ctx.svgs)} SVG")
            else:
                ctx.skipped(name, "no SVG in target" if not ctx.svgs else "checker not found")

    # rtl
    if ctx.wanted("rtl"):
        if ctx.code:
            rc, out = run([ctx.py, str(TOOLS / "rtl_check.py")] + [str(c) for c in ctx.code])
            fnd = []
            if rc != 0:
                for line in out.splitlines():
                    if re.search(r"ml-|mr-|pl-|pr-|left|right|physical|banned|letter-spacing|tracking|bidi|rtl\.|mojibake", line, re.I) and "ok" not in line.lower():
                        fnd.append(finding("rtl", "FLOOR", line))
                if not fnd:
                    fnd.append(finding("rtl", "FLOOR", out.strip().splitlines()[-1] if out.strip() else "rtl check failed"))
            ctx.record("rtl", fnd, f"{len(ctx.code)} code files")
        else:
            ctx.skipped("rtl", "no code files in target")

    check_copy_launch(ctx)
    # design-qa: intent/taste gate; kit runs fixtures.
    if ctx.wanted("design-qa"):
        if ctx.kit:
            rc, out = run([ctx.py, str(TOOLS / "design_qa_check.py"),
                           "--fixtures"], cwd=str(ctx.kit))
            fnd = [] if rc == 0 else [finding(
                "design-qa", "FLOOR",
                "design_qa_check fixtures failed: " +
                (out.strip().splitlines()[-1] if out.strip() else str(rc)),
                rule_id="design-qa.target-size")]
            ctx.record("design-qa", fnd, "fixtures (kit target)")
        elif ctx.code:
            _, out = run([ctx.py, str(TOOLS / "design_qa_check.py"),
                          "--json"] + [str(c) for c in ctx.code])
            fnd = []
            try:
                for e in json.loads(out):
                    fnd.append(finding("design-qa", e["severity"],
                                       e["message"], e.get("file"),
                                       rule_id=e["rule"]))
            except (json.JSONDecodeError, KeyError):
                fnd.append(finding("design-qa", "FLOOR",
                                   "design_qa_check output unparseable"))
            ctx.record("design-qa", fnd, f"{len(ctx.code)} code files")
        else:
            ctx.skipped("design-qa", "no code files in target")


    check_slop(ctx); check_layout(ctx); check_present(ctx); check_completeness(ctx); check_partials_seo(ctx); check_browser(ctx)

    # interaction gate; kit runs fixtures.
    if ctx.wanted("interaction"):
        if ctx.kit:
            rc, out = run([ctx.py, str(TOOLS / "interaction_check.py"),
                           "--fixtures"], cwd=str(ctx.kit))
            fnd = [] if rc == 0 else [finding(
                "interaction", "FLOOR",
                "interaction_check fixtures failed: " +
                (out.strip().splitlines()[-1] if out.strip() else str(rc)),
                rule_id="ux.autocomplete")]
            ctx.record("interaction", fnd, "fixtures (kit target)")
        elif ctx.code:
            _, out = run([ctx.py, str(TOOLS / "interaction_check.py"),
                          "--json"] + [str(c) for c in ctx.code])
            fnd = []
            try:
                for e in json.loads(out):
                    fnd.append(finding("interaction", e["severity"],
                                       e["message"], e.get("file"),
                                       rule_id=e["rule"]))
            except (json.JSONDecodeError, KeyError):
                fnd.append(finding("interaction", "FLOOR",
                                   "interaction_check output unparseable"))
            ctx.record("interaction", fnd, f"{len(ctx.code)} code files")
        else:
            ctx.skipped("interaction", "no code files in target")


    check_spec_factory(ctx)
    check_workspace(ctx)
    check_event(ctx); check_redundancy(ctx); check_placeholder(ctx); check_cost(ctx); check_finance(ctx); check_p1(ctx); check_proof(ctx); check_gulf(ctx); check_nohuman(ctx)


def check_spec_factory(ctx):
    # spec: per-capability spec layer (own code). Kit runs fixtures;
    # projects run only when specs/ or changes/ exists.
    if ctx.wanted("spec"):
        if ctx.kit:
            rc, out = run([ctx.py, str(TOOLS / "spec_check.py"),
                           "--fixtures"], cwd=str(ctx.kit))
            fnd = [] if rc == 0 else [finding(
                "spec", "FLOOR",
                "spec_check fixtures failed: " +
                (out.strip().splitlines()[-1] if out.strip() else str(rc)),
                rule_id="spec.structure")]
            ctx.record("spec", fnd, "fixtures (kit target)")
        else:
            spec_dirs = [d for d in ctx.dirs if (d / "specs").is_dir()
                         or (d / "changes").is_dir()]
            if spec_dirs:
                fnd = []
                for d in spec_dirs:
                    _, out = run([ctx.py, str(TOOLS / "spec_check.py"),
                                  "--json", str(d)])
                    try:
                        for e in json.loads(out):
                            fnd.append(finding("spec", e["severity"],
                                               e["message"], e.get("path"),
                                               rule_id=e["rule"]))
                    except (json.JSONDecodeError, KeyError):
                        fnd.append(finding("spec", "FLOOR",
                                           "spec_check output unparseable", d))
                ctx.record("spec", fnd, f"{len(spec_dirs)} spec tree(s)")
            else:
                ctx.skipped("spec", "no specs/ or changes/ in target")

    # factory: lights-on lane (own code). Kit runs fixtures; projects
    # run only when factory-lane.json exists.
    if ctx.wanted("factory"):
        if ctx.kit:
            rc, out = run([ctx.py, str(TOOLS / "factory_lane.py"),
                           "--fixtures"], cwd=str(ctx.kit))
            fnd = [] if rc == 0 else [finding(
                "factory", "FLOOR",
                "factory_lane fixtures failed: " +
                (out.strip().splitlines()[-1] if out.strip() else str(rc)),
                rule_id="factory.bounds")]
            ctx.record("factory", fnd, "fixtures (kit target)")
        else:
            lanes = [d / "factory-lane.json" for d in ctx.dirs
                     if (d / "factory-lane.json").exists()]
            if lanes:
                fnd = []
                for lane in lanes:
                    _, out = run([ctx.py, str(TOOLS / "factory_lane.py"),
                                  "check", "--json", str(lane)])
                    try:
                        data = json.loads(out)
                        for sev, msgs in (("FLOOR", data.get("floors", [])),
                                          ("REFLEX", data.get("warnings", []))):
                            for msg in msgs:
                                rid = ("factory.holdout" if "holdout" in msg
                                       or "leak" in msg else
                                       "factory.human-gates" if any(
                                           k in msg for k in
                                           ("approval", "reviewer", "validator",
                                            "auto_merge", "human")) else
                                       "factory.bounds")
                                fnd.append(finding("factory", sev, msg,
                                                   str(lane), rule_id=rid))
                    except (json.JSONDecodeError, KeyError, AttributeError):
                        fnd.append(finding("factory", "FLOOR",
                                           "factory_lane output unparseable", lane))
                ctx.record("factory", fnd, f"{len(lanes)} lane manifest(s)")
            else:
                ctx.skipped("factory", "no factory-lane.json in target")

def check_workspace(ctx):
    # workspace: folder-architecture walk test (own code, ICM fold).
    # Kit runs fixtures PLUS a walk of the kit root itself (factory
    # folders carry CONTEXT.md contracts; references/workspace-
    # audit.md), excluding the local-only product trees projects/
    # and examples/. Projects run only when CONTEXT.md contracts
    # exist (a designed/restructured workspace, not every site).
    if not ctx.wanted("workspace"):
        return
    if ctx.kit:
        rc, out = run([ctx.py, str(TOOLS / "workspace_walk.py"),
                       "--fixtures"], cwd=str(ctx.kit))
        # Label each fixture failure with the rule it actually
        # tests, never a blanket workspace.entry (host review
        # 2026-12-21: an APFS case-fold fixture failure surfaced
        # as an entry-file floor).
        fnd = []
        if rc != 0:
            case_rule = (("case-fold", "workspace.casefold"),
                         ("entry", "workspace.entry"),
                         ("contract", "workspace.contract"),
                         ("input", "workspace.links"),
                         ("link", "workspace.links"),
                         ("check.md", "workspace.check"),
                         ("load", "workspace.load"),
                         ("sequence", "workspace.sequence"),
                         ("duplicate", "workspace.one-home"),
                         ("exclude", "workspace.links"),
                         ("good workspace", "workspace.contract"))
            fails = [ln[5:].strip() for ln in out.splitlines()
                     if ln.startswith("FAIL ")]
            for name in fails or ["(no FAIL line in output)"]:
                rid = next((r for k, r in case_rule if k in name),
                           "workspace.check")
                fnd.append(finding(
                    "workspace", "FLOOR",
                    f"workspace_walk fixture failed: {name}",
                    rule_id=rid))
        _, out = run([ctx.py, str(TOOLS / "workspace_walk.py"),
                      "--json", "--exclude", "projects",
                      "--exclude", "examples", "--exclude", "figcraft",
                      "--exclude", "vendor", "--exclude", "apps",
                      "--exclude", ".kit-backup", str(ctx.kit)])
        floors = reflexes = entry_reflex = 0
        try:
            for e in json.loads(out):
                if e["severity"] == "FLOOR":
                    floors += 1
                else:
                    reflexes += 1
                    if e["rule"] == "workspace.entry":
                        entry_reflex += 1
                # Documented exception (workspace-architecture
                # invariant 2): kit AGENTS.md is a contract+router
                # at 161 lines, not a ~60-line catalog. Counted in
                # the detail, never recorded as a finding/floor.
                if e["rule"] == "workspace.entry" and \
                        e["severity"] == "REFLEX":
                    continue
                fnd.append(finding("workspace", e["severity"],
                                   e["message"], e.get("path"),
                                   rule_id=e["rule"]))
        except (json.JSONDecodeError, KeyError):
            fnd.append(finding("workspace", "FLOOR",
                               "workspace_walk kit output "
                               "unparseable", ctx.kit,
                               rule_id="workspace.check"))
        ctx.record("workspace", fnd,
                   f"fixtures + kit walk excl projects/examples/install-owned: "
                   f"{floors} floor, {reflexes} reflex "
                   f"({entry_reflex} documented AGENTS entry "
                   f"exception, not recorded)")
        return
    targets = [d for d in ctx.dirs
               if any(d.rglob("CONTEXT.md"))]
    if not targets:
        ctx.skipped("workspace", "no CONTEXT.md contracts in target")
        return
    fnd = []
    for d in targets:
        _, out = run([ctx.py, str(TOOLS / "workspace_walk.py"),
                      "--json", str(d)])
        try:
            for e in json.loads(out):
                fnd.append(finding("workspace", e["severity"],
                                   e["message"], e.get("path"),
                                   rule_id=e["rule"]))
        except (json.JSONDecodeError, KeyError):
            fnd.append(finding("workspace", "FLOOR",
                               "workspace_walk output unparseable", d,
                               rule_id="workspace.check"))
    ctx.record("workspace", fnd, f"{len(targets)} workspace tree(s)")


def check_options(ctx):
    # options: presentation gate (Grok v5: options named, never shown)
    if ctx.wanted("options"):
        targets_o=[d for d in ctx.dirs if not ctx.kit and ((d/"OPTIONS.md").exists() or (d/"CHOICE.md").exists() or (d/"ROUTING.md").exists() or (d/"STAGES.md").exists())]
        if targets_o:
            fnd=[]
            for site in targets_o:
                _,out=run([ctx.py,str(TOOLS/"options_check.py"),"--json",str(site)])
                try:
                    for e in json.loads(out): fnd.append(finding("options",e["severity"],e["message"],e.get("file"),rule_id=e.get("rule") if e.get("rule") in RULE_BY_ID else "options.presentation"))
                except (json.JSONDecodeError,KeyError): fnd.append(finding("options","FLOOR","options_check output unparseable",site))
            ctx.record("options",fnd,f"{len(targets_o)} project target(s)")
        else: ctx.skipped("options","kit target" if ctx.kit else "no project dir in target")

def check_entry_state(ctx):
    # entry-state: existing assets without an ENTRY-STATE scan floor
    # (scan-first intake; kit exempt, stamped templates don't trigger)
    if ctx.wanted("entry-state"):
        targets_e = [d for d in ctx.dirs] if not ctx.kit else []
        if targets_e:
            fnd = []
            for site in targets_e:
                _, out = run([ctx.py, str(TOOLS / "project_scan.py"),
                              "--check", "--json", str(site)])
                try:
                    for e in json.loads(out):
                        fnd.append(finding("entry-state", e["severity"],
                                           e["message"], e.get("file"),
                                           rule_id="entry-state.scan"))
                except (json.JSONDecodeError, KeyError):
                    fnd.append(finding("entry-state", "FLOOR",
                                       "project_scan output unparseable",
                                       site, rule_id="entry-state.scan"))
            ctx.record("entry-state", fnd,
                       f"{len(targets_e)} project/site target(s)")
        else:
            ctx.skipped("entry-state",
                        "kit target" if ctx.kit else "no project dir")


def check_brief(ctx):
    # brief: thin brief without upscale / meta-placeholder copy floor;
    # kit target runs fixtures
    if ctx.wanted("brief"):
        if ctx.kit:
            rc, out = run([ctx.py, str(TOOLS / "brief_upscale.py"),
                           "--fixtures"], cwd=str(ctx.kit))
            fnd = [] if rc == 0 else [finding(
                "brief", "FLOOR", "brief_upscale fixtures failed",
                rule_id="brief.thin")]
            ctx.record("brief", fnd, "fixtures (kit target)")
        elif ctx.dirs:
            fnd = []
            for site in ctx.dirs:
                _, out = run([ctx.py, str(TOOLS / "brief_upscale.py"),
                              "check", "--json", str(site)])
                try:
                    for e in json.loads(out):
                        fnd.append(finding("brief", e["severity"],
                                           e["message"], e.get("file"),
                                           rule_id=e["rule"]))
                except (json.JSONDecodeError, KeyError):
                    fnd.append(finding("brief", "FLOOR",
                                       "brief_upscale output unparseable",
                                       site, rule_id="brief.thin"))
            ctx.record("brief", fnd, f"{len(ctx.dirs)} project target(s)")
        else:
            ctx.skipped("brief", "no project dir")


def check_skill_census(ctx):
    if ctx.wanted("skill-census"):
        if ctx.kit:
            rc, out = run([ctx.py, str(TOOLS / "skill_census.py"),
                           "--fixtures"], cwd=str(ctx.kit))
            rc2, _ = run([ctx.py, str(TOOLS / "routing_check.py"),
                          "--fixtures"], cwd=str(ctx.kit))
            rc = rc or rc2
            fnd = [] if rc == 0 else [finding(
                "skill-census", "FLOOR", "skill_census fixtures failed",
                rule_id="census.missing")]
            ctx.record("skill-census", fnd, "fixtures (kit target)")
        else:
            targets_c = [d for d in ctx.dirs
                         if (d / "ROUTING.md").exists()
                         or (d / "STAGES.md").exists()]
            if targets_c:
                fnd = []
                for site in targets_c:
                    _, out = run([ctx.py, str(TOOLS / "skill_census.py"),
                                  "--check", "--json", str(site)])
                    try:
                        for e in json.loads(out):
                            fnd.append(finding("skill-census", e["severity"],
                                               e["message"], e.get("file"),
                                               rule_id=e["rule"]))
                    except (json.JSONDecodeError, KeyError):
                        fnd.append(finding("skill-census", "FLOOR",
                                           "skill_census output unparseable",
                                           site, rule_id="census.missing"))
                ctx.record("skill-census", fnd,
                           f"{len(targets_c)} project target(s)")
            else:
                ctx.skipped("skill-census", "no project dir in target")

def _improvement_gate(ctx):
    """Continuous-improvement backlog + cycle proof gate."""
    if not ctx.wanted("improvement"):
        return
    targets = [ctx.kit] if ctx.kit else [
        d for d in ctx.dirs if (d / "IMPROVEMENT-BACKLOG.md").exists()]
    if not targets:
        ctx.skipped("improvement", "no backlog in target"); return
    fnd = []
    for site in targets:
        _, out = run([ctx.py, str(TOOLS / "improvement_loop.py"),
                      "check", "--json", str(site)])
        try:
            for e in json.loads(out):
                fnd.append(finding("improvement", e["severity"],
                                   e["message"], site, rule_id=e["rule"]))
        except (json.JSONDecodeError, KeyError):
            fnd.append(finding("improvement", "FLOOR",
                               "improvement_loop output unparseable", site))
    ctx.record("improvement", fnd, f"{len(targets)} backlog(s)")

def check_routing(ctx):
    # routing: site/project targets must route every canonical skill.
    # Kit itself exempt; lone ctx.files (SVG/DESIGN.md) exempt — low false positives.
    if ctx.wanted("routing"):
        targets_routing = [d for d in ctx.dirs if has_index(d) or (d / "ROUTING.md").exists()]
        if targets_routing and not ctx.kit:
            fnd = []
            for site in targets_routing:
                _, out = run([ctx.py, str(TOOLS / "routing_check.py"), "--json", str(site)])
                try:
                    for e in json.loads(out):
                        rid = "routing.missing" if "missing" in e["message"] else "routing.blank"
                        fnd.append(finding("routing", e["severity"], e["message"], e.get("file"), rule_id=rid))
                except (json.JSONDecodeError, KeyError):
                    fnd.append(finding("routing", "FLOOR", "routing_check output unparseable", site))
            ctx.record("routing", fnd, f"{len(targets_routing)} project/site target(s)")
        else:
            ctx.skipped("routing", "kit target" if ctx.kit else "no site/project dir in target")


def check_project_gates(ctx):
    check_entry_state(ctx)
    check_skill_census(ctx)
    check_brief(ctx)
    check_routing(ctx)

    # stage: ctx.skipped-stage artefacts (unknown-unknowns gate)
    if ctx.wanted("stage"):
        targets_stage = [d for d in ctx.dirs if has_index(d) or (d / "ROUTING.md").exists() or (d / "STAGES.md").exists()]
        if targets_stage and not ctx.kit:
            fnd = []
            for site in targets_stage:
                _, out = run([ctx.py, str(TOOLS / "stage_check.py"), "--json", str(site)])
                try:
                    for e in json.loads(out):
                        fnd.append(finding("stage", e["severity"], e["message"], e.get("file"), rule_id="stage.skipped"))
                except (json.JSONDecodeError, KeyError):
                    fnd.append(finding("stage", "FLOOR", "stage_check output unparseable", site))
            ctx.record("stage", fnd, f"{len(targets_stage)} project/site target(s)")
        else:
            ctx.skipped("stage", "kit target" if ctx.kit else "no site/project dir in target")

    # nav: wayfinding completeness on site targets (ctx.kit exempt: its
    # HTML is fixtures/scaffolds, gated when stamped into a project)
    if ctx.wanted("nav"):
        if ctx.sites and not ctx.kit:
            fnd = []
            for site in ctx.sites:
                _, out = run([ctx.py, str(TOOLS / "nav_check.py"), "--json", str(site)])
                try:
                    for e in json.loads(out):
                        fnd.append(finding("nav", e["severity"], e["message"],
                                           e.get("file"), rule_id=e["rule"]))
                except (json.JSONDecodeError, KeyError):
                    fnd.append(finding("nav", "FLOOR", "nav_check output unparseable", site))
            ctx.record("nav", fnd, f"{len(ctx.sites)} site(s)")
        else:
            ctx.skipped("nav", "kit target" if ctx.kit else "no site dir (index.html) in target")

    # recreate: loop artefact gate, triggered builds only (ctx.kit exempt)
    if ctx.wanted("recreate"):
        targets_recreate = [d for d in ctx.dirs if has_index(d) or (d / "ROUTING.md").exists() or (d / "RECREATE.md").exists()]
        if targets_recreate and not ctx.kit:
            fnd = []
            for site in targets_recreate:
                _, out = run([ctx.py, str(TOOLS / "recreate_check.py"), "--json", str(site)])
                try:
                    for e in json.loads(out):
                        fnd.append(finding("recreate", e["severity"], e["message"],
                                           e.get("file"), rule_id=e["rule"]))
                except (json.JSONDecodeError, KeyError):
                    fnd.append(finding("recreate", "FLOOR", "recreate_check output unparseable", site))
            ctx.record("recreate", fnd, f"{len(targets_recreate)} project/site target(s)")
        else:
            ctx.skipped("recreate", "kit target" if ctx.kit else "no site/project dir in target")

    # stack: STACK.md gate (project/site targets; ctx.kit exempt)
    if ctx.wanted("stack"):
        targets_stack = [d for d in ctx.dirs if has_index(d) or (d / "ROUTING.md").exists() or (d / "STACK.md").exists()]
        if targets_stack and not ctx.kit:
            fnd = []
            for site in targets_stack:
                _, out = run([ctx.py, str(TOOLS / "stack_check.py"), "--json", str(site)])
                try:
                    for e in json.loads(out):
                        fnd.append(finding("stack", e["severity"], e["message"], e.get("file"), rule_id="stack.layers"))
                except (json.JSONDecodeError, KeyError):
                    fnd.append(finding("stack", "FLOOR", "stack_check output unparseable", site))
            ctx.record("stack", fnd, f"{len(targets_stack)} project/site target(s)")
        else:
            ctx.skipped("stack", "kit target" if ctx.kit else "no site/project dir in target")


    # router: P1 artefact completeness when present (routing forces decision)
    if ctx.wanted("router"):
        targets_router = [d for d in ctx.dirs if (d / "ROUTING.md").exists()]
        if targets_router and not ctx.kit:
            fnd = []
            for site in targets_router:
                _, out = run([ctx.py, str(TOOLS / "router_check.py"), "--json", str(site)])
                try:
                    for e in json.loads(out):
                        fnd.append(finding("router", e["severity"], e["message"], e.get("file"), rule_id="router.artefact"))
                except (json.JSONDecodeError, KeyError):
                    fnd.append(finding("router", "FLOOR", "router_check output unparseable", site))
            ctx.record("router", fnd, f"{len(targets_router)} project target(s)")
        else:
            ctx.skipped("router", "kit target" if ctx.kit else "no project dir in target")

    # findings: closure register (kit + project/site; no exemptions)
    if ctx.wanted("findings"):
        targets_f = [ctx.kit] if ctx.kit else [d for d in ctx.dirs if (d/"FINDINGS.md").exists() or (d/"ROUTING.md").exists() or has_index(d)]
        if targets_f:
            fnd=[]
            for site in targets_f:
                _,out=run([ctx.py,str(TOOLS/"findings_check.py"),"--json",str(site)])
                try:
                    for e in json.loads(out): fnd.append(finding("findings",e["severity"],e["message"],e.get("file"),rule_id=e["rule"]))
                except (json.JSONDecodeError,KeyError): fnd.append(finding("findings","FLOOR","findings_check output unparseable",site))
            ctx.record("findings",fnd,f"{len(targets_f)} register(s)")
        else: ctx.skipped("findings","no kit/project/site dir")
    _improvement_gate(ctx)
    # bundle: composition kit / kernel+memlog project
    if ctx.wanted("bundle"):
        if ctx.kit:
            _,out=run([ctx.py,str(TOOLS/"bundle_check.py"),"--json"])
            try: fnd=[finding("bundle",e["severity"],e["message"],rule_id="bundle.spec") for e in json.loads(out)]
            except (json.JSONDecodeError,KeyError): fnd=[finding("bundle","FLOOR","bundle_check unparseable")]
            ctx.record("bundle",fnd,"kit bundles.json")
        else:
            targets_b=[d for d in ctx.dirs if (d/"ROUTING.md").exists()]
            if targets_b:
                fnd=[]
                for site in targets_b:
                    _,out=run([ctx.py,str(TOOLS/"bundle_check.py"),"--json","--project",str(site)])
                    try: fnd+=[finding("bundle",e["severity"],e["message"],rule_id="bundle.spec") for e in json.loads(out)]
                    except (json.JSONDecodeError,KeyError): fnd.append(finding("bundle","FLOOR","bundle_check unparseable",site))
                ctx.record("bundle",fnd,f"{len(targets_b)} project(s)")
            else: ctx.skipped("bundle","no project dir")

    # commerce: storefront targets (catalog.json present)
    if ctx.wanted("commerce"):
        targets_c=[d for d in ctx.dirs if (d/"catalog.json").exists() and not ctx.kit]
        if targets_c:
            fnd=[]
            for site in targets_c:
                _,out=run([ctx.py,str(TOOLS/"commerce_check.py"),"--json",str(site)])
                try:
                    for e in __import__("json").loads(out): fnd.append(finding("commerce",e["severity"],e["message"],e.get("file"),rule_id="commerce.storefront"))
                except Exception: fnd.append(finding("commerce","FLOOR","commerce_check unparseable",site))
            ctx.record("commerce",fnd,f"{len(targets_c)} storefront(s)")
        else: ctx.skipped("commerce","no catalog.json storefront target")

    # adapter: stack contracts when adapters dir present (kit or project)
    if ctx.wanted("adapter"):
        targets_adapter = [d / "scaffolds/adapters" for d in ctx.dirs if (d / "scaffolds/adapters").exists()] + \
            [d for d in ctx.dirs if d.name == "adapters"]
        if targets_adapter:
            fnd = []
            for ad in targets_adapter:
                _, out = run([ctx.py, str(TOOLS / "adapter_check.py"), "--json", str(ad)])
                try:
                    for e in json.loads(out):
                        fnd.append(finding("adapter", e["severity"], e["message"], e.get("file"), rule_id="adapter.contract"))
                except (json.JSONDecodeError, KeyError):
                    fnd.append(finding("adapter", "FLOOR", "adapter_check output unparseable", ad))
            ctx.record("adapter", fnd, f"{len(targets_adapter)} adapters dir(s)")
        else:
            ctx.skipped("adapter", "no scaffolds/adapters in target")

    # stack-lint: framework/templating hazards (non-kit targets)
    if ctx.wanted("stack-lint"):
        sl_targets = [str(d) for d in ctx.dirs if not ctx.kit] or ([str(f) for f in ctx.files] if not ctx.kit else [])
        if ctx.kit:
            rc, out = run([ctx.py, str(TOOLS / "stack_lint.py"), "--fixtures"])
            fnd = [] if rc == 0 else [finding("stack-lint", "FLOOR",
                f"stack_lint fixtures failed: {out.strip()[-300:]}",
                rule_id="alpine.standard-build")]
            ctx.record("stack-lint", fnd, "fixtures (kit target)")
        elif sl_targets:
            _, out = run([ctx.py, str(TOOLS / "stack_lint.py"), "--json"] + sl_targets)
            fnd = []
            try:
                for e in json.loads(out):
                    rid = e["message"].split()[0]
                    fnd.append(finding("stack-lint", e["severity"], e["message"], e.get("file"), rule_id=rid))
            except (json.JSONDecodeError, KeyError, IndexError):
                fnd.append(finding("stack-lint", "FLOOR", "stack_lint output unparseable"))
            ctx.record("stack-lint", fnd, "raw-output/licence/hydration/boundary/alpine")
        else:
            ctx.skipped("stack-lint", "kit target" if ctx.kit else "no target")

    # engineering: library-first/N+1/complexity/deps (kit audits own tools+skills)
    if ctx.wanted("engineering"):
        eng_targets = [str(ctx.kit / "tools"), str(ctx.kit / "skills")] if ctx.kit else [str(d) for d in ctx.dirs] or [str(f) for f in ctx.files]
        if eng_targets:
            _, out = run([ctx.py, str(TOOLS / "engineering_check.py"), "--json"] + eng_targets)
            fnd = []
            try:
                for e in json.loads(out):
                    rid = e["message"].split()[0] if e["message"].startswith("eng.") else "eng.complexity"
                    fnd.append(finding("engineering", e["severity"], e["message"], e.get("file"), rule_id=rid))
            except (json.JSONDecodeError, KeyError, IndexError):
                fnd.append(finding("engineering", "FLOOR", "engineering_check output unparseable"))
            ctx.record("engineering", fnd, "library-first/N+1/complexity/deps")
        else:
            ctx.skipped("engineering", "no code target")

    check_options(ctx)
    check_agent_config(ctx)

def check_agent_config(ctx):
    # agent-config: harness config security (ECC/AgentShield class)
    if ctx.wanted("agent-config"):
        targets=[str(ctx.kit)] if ctx.kit else [str(d) for d in ctx.dirs]
        if targets:
            fnd=[]
            for t in targets:
                _,out=run([ctx.py,str(TOOLS/"agent_config_scan.py"),"--json",t])
                try:
                    for e in json.loads(out): fnd.append(finding("agent-config",e["severity"],e["message"],rule_id="agent-config.security"))
                except (json.JSONDecodeError,KeyError): fnd.append(finding("agent-config","FLOOR","agent_config_scan output unparseable"))
            ctx.record("agent-config",fnd,"harness config secrets/bypass/pipe/unpinned")
        else: ctx.skipped("agent-config","no dir target")

def check_kit(ctx):
    # ctx.kit-only checkers
    kit_checks = [
        ("harness", [ctx.py, str(TOOLS / "harness_check.py")]),
        ("catalog", [ctx.py, str(TOOLS / "skill_catalog_check.py"), "--fixtures"]),
        ("evals", [ctx.py, str(TOOLS / "evals_check.py"), "--fixtures"]),
        ("lock", [ctx.py, str(TOOLS / "skills_lock.py"), "verify"]),
        ("script-gate", [ctx.py, str(TOOLS / "skills_lock.py"), "script-gate"]),
        ("coverage", [ctx.py, str(TOOLS / "coverage_check.py")]),
        ("agent-tooling", [ctx.py, str(TOOLS / "agent_tooling_check.py"), "--json"]),
        ("component-a11y", [ctx.py, str(TOOLS / "component_a11y_check.py"), "--json"]),
        ("template-render", [ctx.py, str(TOOLS / "template_render_check.py"), "--json"]),
        ("router-helpers", [ctx.py, str(TOOLS / "router_helpers.py"), "--fixtures"]),
        ("skill-budget", [ctx.py, str(TOOLS / "skill_budget.py"), "--check"]),
    ]
    for name, cmd in kit_checks:
        if ctx.wanted(name):
            if ctx.kit:
                rc, out = run(cmd, cwd=str(ctx.kit))
                fnd = []
                if rc != 0:
                    for line in out.splitlines():
                        if re.search(r"fail|error|missing|drift|over budget", line, re.I):
                            fnd.append(finding(name, "FLOOR", line))
                    if not fnd:
                        fnd.append(finding(name, "FLOOR", f"{name} exit {rc}"))
                ctx.record(name, fnd, "kit target")
            else:
                ctx.skipped(name, "kit-only checker (target is not the kit)")

    if ctx.wanted("exec-bit"):
        if ctx.kit:
            rc, out = run(["git", "ls-files", "-s", "*.sh"],
                          cwd=str(ctx.kit))
            fnd = []
            if rc != 0:
                fnd.append(finding("exec-bit", "FLOOR",
                                   f"git ls-files failed ({rc}); exec bits UNVERIFIED",
                                   rule_id="kit.exec-bit"))
            else:
                for line in out.splitlines():
                    mode, _, path = line.partition(" ")
                    if mode != "100755":
                        fnd.append(finding(
                            "exec-bit", "FLOOR",
                            f"tracked script not executable ({mode}): "
                            f"{path.split(chr(9))[-1]}",
                            rule_id="kit.exec-bit"))
            ctx.record("exec-bit", fnd, "kit target")
        else:
            ctx.skipped("exec-bit", "kit-only checker")

    if ctx.wanted("lightning"):
        if ctx.kit:
            rc,out=run([ctx.py,str(TOOLS/"lightning_css_check.py"),"--fixtures"],cwd=str(ctx.kit))
            if rc==2: ctx.skipped("lightning","UNVERIFIED binary absent (opt-in --fetch)")
            elif rc!=0: ctx.record("lightning",[finding("lightning","FLOOR",out.strip().splitlines()[-1] if out.strip() else "lightning fixtures failed",rule_id="frontend.lightning")],"fixtures")
            else: ctx.record("lightning",[],"fixtures")
        else: ctx.skipped("lightning","kit-only checker")


def project_verdict(dirs, kit):
    """(verdict, blockers) for project targets; kit/N/A excluded.

    Blockers: open floor/high findings, waiting-human findings
    (kind waiting-human, listed separately), unpicked OPTIONS.md.
    """
    if kit:
        return "N/A", []
    blockers, applicable, seen = [], False, set()
    for d in dirs:
        d = Path(d)
        if str(d.resolve()) in seen or is_proof(d) or is_superseded(d):
            continue
        seen.add(str(d.resolve()))
        register = d / "FINDINGS.md"
        if register.is_file():
            applicable = True
            try:
                sys.path.insert(0, str(TOOLS))
                import findings_check
                rows, _attested, _header, malformed = \
                    findings_check.parse(
                        register.read_text(errors="ignore"))
                for lineno, _line in malformed:
                    blockers.append({
                        "kind": "open-finding",
                        "message": f"FINDINGS.md line {lineno}: "
                                   "truncated/malformed register "
                                   "row — a finding that does not "
                                   "parse blocks READY",
                        "path": str(register)})
            except Exception as e:
                rows = []
                blockers.append({
                    "kind": "open-finding",
                    "message": f"FINDINGS.md unparseable: {e}",
                    "path": str(register)})
            for r in rows:
                status, sev = r["status"].lower(), r["severity"].lower()
                if status == "open" and sev in ("floor", "high"):
                    blockers.append({
                        "kind": "open-finding",
                        "message": f"{r['id']} open {sev}: "
                                   f"{r['finding'][:80]}",
                        "path": str(register)})
                elif status == "waiting-human":
                    blockers.append({
                        "kind": "waiting-human",
                        "message": f"{r['id']} waiting-human "
                                   f"({r['owner']}): {r['plan'][:80]}",
                        "path": str(register)})
        for manifest_name in ("OPTIONS.md", "CHOICE.md"):
            options = d / manifest_name
            if options.is_file():
                applicable = True
                m = re.search(r"(?im)^\s*status\s*:\s*(\S+)",
                              options.read_text(errors="ignore"))
                status = m.group(1).lower() if m else "(missing)"
                if status != "picked":
                    blockers.append({
                        "kind": "options-unpicked",
                        "message": f"{manifest_name} status {status} "
                                   "— options not picked by the "
                                   "human yet",
                        "path": str(options)})
    if not applicable:
        return "N/A", []
    return ("NOT READY" if blockers else "READY"), blockers


def fixtures():
    cases = []
    me = [sys.executable, str(Path(__file__).resolve())]
    bad = "<h1>[PLACEHOLDER: headline]</h1>"
    good = "<h1>Segments that ship</h1>"
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        rc, _ = run(me + [str(root), "--only", "banana"])
        cases.append(("unknown --only is usage error", rc == 2))
        rc, _ = run(me + [str(root), "--skip", "copy,banana"])
        cases.append(("unknown --skip is usage error", rc == 2))
        # Ancestor named proofs/superseded does not exempt the
        # project inside it; INDEX.HTML is a site + copy target.
        for anc in ("proofs", "superseded", "checks"):
            proj = root / anc / "proj"
            proj.mkdir(parents=True)
            (proj / "INDEX.HTML").write_text(bad)
            rc, out = run(me + [str(proj), "--only",
                                "copy,routing,stage,findings",
                                "--json"])
            try:
                report = json.loads(out)
                by_name = {c["checker"]: c
                           for c in report["checkers"]}
                ok = rc == 1 and \
                    by_name["copy"]["status"] == "findings" and \
                    by_name["routing"]["status"] == "findings" and \
                    by_name["stage"]["status"] == "findings"
            except (json.JSONDecodeError, KeyError):
                ok = False
            cases.append((f"ancestor {anc}/ does not exempt; "
                          "INDEX.HTML site recognised", ok))
        # Proof/superseded INSIDE the project still exempt.
        proj = root / "site"
        (proj / "proofs").mkdir(parents=True)
        (proj / "superseded").mkdir()
        (proj / "index.html").write_text(good)
        (proj / "proofs" / "bad.html").write_text(bad)
        (proj / "superseded" / "bad.html").write_text(bad)
        rc, out = run(me + [str(proj), "--only", "copy", "--json"])
        try:
            report = json.loads(out)
            ok = rc == 0 and report["counts"]["FLOOR"] == 0
        except (json.JSONDecodeError, KeyError):
            ok = False
        cases.append(("in-project proofs/superseded exempt", ok))
    cases.append(("changed selection html->frontend+rtl, not catalog",
                  {"frontend-lint", "rtl"} <= checkers_for(["site/index.html"])
                  and "catalog" not in checkers_for(["site/index.html"])))
    cases.append(("changed selection OPTIONS/spec/svg/py",
                  "options" in checkers_for(["p/OPTIONS.md"])
                  and "spec" in checkers_for(["specs/pay/spec.md"])
                  and "svg-lint" in checkers_for(["logo.svg"])
                  and "engineering" in checkers_for(["tools/x.py"])))
    with tempfile.TemporaryDirectory() as td:
        root = Path(td); (root / "index.html").write_text(
            '<html lang="en"><body><img src="x.png"></body></html>')
        rc, out = run(me + ["--edit", str(root / "index.html"), "--json"])
        try:
            rep = json.loads(out)
            ok = rc == 1 and rep["mode"] == "edit" and rep["counts"]["FLOOR"] >= 1
        except (json.JSONDecodeError, KeyError): ok = False
        cases.append(("edit-time scoped floor + mode labelled", ok))
        run(["git", "-C", td, "init", "-q"])
        run(["git", "-C", td, "add", "-A"])
        run(["git", "-C", td, "-c", "user.email=a@b.c", "-c",
             "user.name=t", "commit", "-qm", "x"])
        (root / "index.html").write_text(
            '<html lang="en"><body><img src="x.png" alt="x"></body></html>')
        rc, out = run(me + [td, "--changed", "--json"])
        try:
            rep = json.loads(out)
            ok = rep["mode"] == "changed" and len(rep["changed_files"]) == 1
        except (json.JSONDecodeError, KeyError): ok = False
        cases.append(("changed git incremental scoped", ok))
    # Redundancy round: unknown rule id falls back, never crashes;
    # exact duplicates collapse; present/completeness alias suppresses.
    f = finding("gulf", "FLOOR", "digits decision missing",
                rule_id="gulf.bidi")
    cases.append(("unknown rule id fallback (gulf.bidi)",
                  f["rule"] == "gulf.artefact"
                  and "[gulf.bidi]" in f["message"]))
    dup = [finding("copy", "FLOOR", "same  msg", "a.html",
                   rule_id="copy.cadence") for _ in range(2)]
    res = [{"checker": "copy", "status": "findings",
            "findings": dup, "detail": ""},
           {"checker": "present", "status": "findings", "detail": "",
            "findings": [finding("present", "FLOOR", "no story", "s",
                                 rule_id="present.story")]},
           {"checker": "completeness", "status": "findings",
            "detail": "",
            "findings": [finding("completeness", "FLOOR",
                                 "axis story missing", "s",
                                 rule_id="story.arc")]}]
    dedupe_findings(res)
    cases.append(("exact duplicate findings collapse",
                  len(res[0]["findings"]) == 1))
    cases.append(("present/completeness alias suppresses duplicate",
                  res[1]["findings"] == [] and res[1]["status"] == "pass"
                  and len(res[2]["findings"]) == 1))
    cases.append(("subrule lines parsed, not collapsed",
                  [x["rule"] for x in parse_rule_lines(
                      "seo", "FLOOR seo.meta: t\nFLOOR seo.social: og\n"
                      "FLOOR entry-flows: docs/_src/flows.page.html "
                      "does not name x", "seo.meta",
                      classify=_classify("entry"))]
                  == ["seo.meta", "seo.social", "entry.diagram"]))
    cases.append(("changed selection completeness/i18n/diagram",
                  "completeness" in checkers_for(["p/COMPLETENESS.md"])
                  and "i18n" in checkers_for(["docs/_i18n/ar.json"])
                  and "diagram" in checkers_for(["diagrams/x.json"])
                  and "seo" in checkers_for(["docs/_src/index.page.html"])))
    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        (root / "index.html").write_text(
            "<html><body><h1>Supercharge your workflow</h1>"
            "</body></html>")
        rc, out = run(me + [str(root), "--only",
                            "completeness,copy,browser", "--json"])
        try:
            rep_ = json.loads(out)
            rules = {f["rule"] for c in rep_["checkers"]
                     for f in c["findings"]}
            ok = rc == 1 and "complete.manifest" in rules \
                and "copy.cadence" in rules
        except (json.JSONDecodeError, KeyError):
            ok = False
        cases.append(("--only completeness/copy/browser wired; "
                      "complete.manifest + copy.cadence emitted", ok))
    ok = True
    for name, passed in cases:
        print(f"{'ok  ' if passed else 'FAIL'} {name}")
        ok = ok and passed
    print(f"detector fixtures: "
          f"{sum(p for _, p in cases)}/{len(cases)}")
    return 0 if ok else 1



def check_browser(ctx):
    # browser: tier-0 DOM summary (tools/browser_check.py) wired as
    # INFO signal — structural floors stay with seo/launch/frontend
    # (no double floor for the same condition); kit runs fixtures.
    if not ctx.wanted("browser"):
        return
    if ctx.kit:
        rc, out = run([ctx.py, str(TOOLS / "browser_check.py"), "--fixtures"],
                      cwd=str(ctx.kit))
        fnd = [] if rc == 0 else [finding(
            "browser", "FLOOR", "browser_check fixtures failed: " + out[:160],
            rule_id="launch.evidence")]
        ctx.record("browser", fnd, "tier-0 fixtures (kit target)")
        return
    if not ctx.sites:
        ctx.skipped("browser", "no site dir (index.html) in target")
        return
    fnd = []
    for site in ctx.sites:
        rc, out = run([ctx.py, str(TOOLS / "browser_check.py"), str(site)])
        if rc != 0:
            fnd.append(finding("browser", "FLOOR",
                               "browser tier-0 failed: " + out[:160], site,
                               rule_id="launch.evidence"))
            continue
        m = re.search(r"no-alt:(\d+)", out)
        if m and int(m.group(1)):
            fnd.append(finding("browser", "INFO",
                               f"tier-0 DOM: {m.group(1)} img without alt "
                               "(floor owned by frontend.alt)", site,
                               rule_id="frontend.alt"))
        if "lang/dir: /" in out or "title: \n" in out:
            fnd.append(finding("browser", "INFO",
                               "tier-0 DOM: missing lang/title "
                               "(floor owned by seo/launch)", site,
                               rule_id="seo.meta"))
    ctx.record("browser", fnd, f"tier-0 DOM summary, {len(ctx.sites)} site(s)")

def check_event(ctx):
    # event: guest-media manifest (own code). Kit runs fixtures;
    # projects run only when EVENT-MEDIA.md exists.
    if not ctx.wanted("event"):
        return
    if ctx.kit:
        rc, out = run([ctx.py, str(TOOLS / "event_media_check.py"),
                       "--fixtures"], cwd=str(ctx.kit))
        fnd = [] if rc == 0 else [finding(
            "event", "FLOOR", "event_media fixtures failed: " +
            (out.strip().splitlines()[-1] if out.strip() else str(rc)),
            rule_id="event.join")]
        ctx.record("event", fnd, "fixtures (kit target)")
        return
    manifests = [d / "EVENT-MEDIA.md" for d in ctx.dirs
                 if (d / "EVENT-MEDIA.md").exists()]
    if not manifests:
        ctx.skipped("event", "no EVENT-MEDIA.md in target")
        return
    fnd = []
    for m in manifests:
        _, out = run([ctx.py, str(TOOLS / "event_media_check.py"), str(m)])
        for line in out.splitlines():
            parts = line.split(" ", 2)
            if len(parts) == 3 and parts[0] == "FLOOR":
                fnd.append(finding("event", "FLOOR", parts[2], str(m),
                                   rule_id=parts[1]))
    ctx.record("event", fnd, f"{len(manifests)} event manifest(s)")

def check_cost(ctx):
    if not ctx.wanted("cost"): return
    if ctx.kit:
        rc,out=run([ctx.py,str(TOOLS/"cost_ledger.py"),"--fixtures"],cwd=str(ctx.kit))
        fnd=[] if rc==0 else [finding("cost","FLOOR","cost_ledger fixtures failed",rule_id="cost.ledger")]
        ctx.record("cost",fnd,"fixtures (kit target)"); return
    arts=[d for d in ctx.dirs if (d/"COST-LEDGER.md").exists() or (d/"cost-ledger.jsonl").exists()]
    if not arts: ctx.skipped("cost","no COST-LEDGER artefact")
    else:
        fnd=[]
        for d in arts:
            rc,out=run([ctx.py,str(TOOLS/"cost_ledger.py"),"check",str(d)])
            if rc: fnd.append(finding("cost","FLOOR","cost ledger check failed: "+out[:160],str(d),rule_id="cost.ledger"))
        ctx.record("cost",fnd,f"{len(arts)} cost artefact(s)")

def check_finance(ctx):
    if not ctx.wanted("finance"): return
    if ctx.kit:
        rc,out=run([ctx.py,str(TOOLS/"finance_gtm.py"),"--fixtures"],cwd=str(ctx.kit))
        fnd=[] if rc==0 else [finding("finance","FLOOR","finance_gtm fixtures failed",rule_id="finance.unit")]
        ctx.record("finance",fnd,"fixtures (kit target)"); return
    arts=[d for d in ctx.dirs if (d/"FINANCE-GTM.md").exists() or (d/"VALIDATION.md").exists()]
    if not arts: ctx.skipped("finance","no FINANCE-GTM/VALIDATION artefact")
    else:
        fnd=[]
        for d in arts:
            rc,out=run([ctx.py,str(TOOLS/"finance_gtm.py"),"check",str(d)])
            if rc:
                bad=[b.strip() for b in out.split("FAIL",1)[-1].split(",") if b.strip()] if "FAIL" in out else []
                for b in bad or ["finance check failed: "+out[:160]]:
                    rid="validation.evidence" if b.startswith("VALIDATION") else "finance.unit"
                    fnd.append(finding("finance","FLOOR",b,str(d),rule_id=rid))
        ctx.record("finance",fnd,f"{len(arts)} finance artefact(s)")

def check_p1(ctx):
    if not ctx.wanted("p1"): return
    if ctx.kit:
        rc,out=run([ctx.py,str(TOOLS/"p1_ops.py"),"--fixtures"],cwd=str(ctx.kit))
        fnd=[] if rc==0 else [finding("p1","FLOOR","p1_ops fixtures failed",rule_id="p1.retention-sunset")]
        ctx.record("p1",fnd,"fixtures (kit target)"); return
    arts=[d for d in ctx.dirs if any((d/n).exists() for n in ("RETENTION-SUNSET.md","APPSEC-COMPLIANCE.md","DATA-OPS.md","CLIENT-DELIVERY.md"))]
    if not arts: ctx.skipped("p1","no P1 artefact")
    else:
        rules={"RETENTION":"p1.retention-sunset","APPSEC":"p1.appsec-compliance",
               "DATA":"p1.data-ops","CLIENT":"p1.delivery"}
        fnd=[]
        for d in arts:
            rc,out=run([ctx.py,str(TOOLS/"p1_ops.py"),"check",str(d)])
            if rc:
                bad=[b.strip() for b in out.split("FAIL",1)[-1].split(",") if b.strip()] if "FAIL" in out else []
                for b in bad or ["p1 check failed: "+out[:160]]:
                    rid=next((r for k,r in rules.items() if b.startswith(k)),
                             "p1.retention-sunset")
                    fnd.append(finding("p1","FLOOR",b,str(d),rule_id=rid))
        ctx.record("p1",fnd,f"{len(arts)} p1 artefact(s)")

def check_proof(ctx):
    if not ctx.wanted("proof"): return
    if ctx.kit:
        rc,out=run([ctx.py,str(TOOLS/"proof_dist.py"),"--fixtures"],cwd=str(ctx.kit))
        fnd=[] if rc==0 else [finding("proof","FLOOR","proof_dist fixtures failed",rule_id="proof.host")]
        rc2,out2=run([ctx.py,str(TOOLS/"proof_dist.py"),"claims"],cwd=str(ctx.kit))
        if rc2: fnd.append(finding("proof","FLOOR","claim drift: "+out2[:160],rule_id="proof.distribution"))
        rc3,out3=run([ctx.py,str(TOOLS/"version_check.py")],cwd=str(ctx.kit))
        if rc3: fnd.append(finding("proof","FLOOR","version drift: "+out3[:160],rule_id="proof.distribution"))
        rc4,out4=run([ctx.py,str(TOOLS/"site_data.py"),"--check"],cwd=str(ctx.kit))
        if rc4: fnd.append(finding("proof","FLOOR","stale site data: "+out4[:200],rule_id="truth.derived"))
        rc5,out5=run([ctx.py,str(TOOLS/"release_freshness.py")],cwd=str(ctx.kit))
        if rc5: fnd.append(finding("proof","FLOOR","release drift: "+out5[:200],rule_id="release.freshness"))
        rc6,out6=run([ctx.py,str(TOOLS/"release_freshness.py"),"--fixtures"],cwd=str(ctx.kit))
        if rc6: fnd.append(finding("proof","FLOOR","release_freshness fixtures failed",rule_id="release.freshness"))
        rc7,out7=run([ctx.py,str(TOOLS/"public_identity_check.py")],cwd=str(ctx.kit))
        if rc7:
            lines=[l for l in out7.splitlines() if l.strip() and "PUBLIC IDENTITY" not in l]
            for l in lines or ["public identity check failed"]:
                fnd.append(finding("proof","FLOOR","public identity: "+l,rule_id="proof.distribution"))
        ctx.record("proof",fnd,"fixtures+claims+public-identity (kit target)"); return
    arts=[d for d in ctx.dirs if (d/"HOST-PROOF.md").exists()]
    if not arts: ctx.skipped("proof","no HOST-PROOF.md artefact")
    else:
        fnd=[]
        for d in arts:
            rc,out=run([ctx.py,str(TOOLS/"proof_dist.py"),"check",str(d)])
            if rc:
                parsed=parse_rule_lines("proof",out,"proof.host",path=str(d))
                fnd+=parsed or [finding("proof","FLOOR","host proof check failed: "+out[:160],str(d),rule_id="proof.host")]
        ctx.record("proof",fnd,f"{len(arts)} host-proof artefact(s)")

def check_gulf(ctx):
    # gulf: Gulf format pack (own code). Kit runs fixtures;
    # projects: GULF-FORMAT.md artefact + RTL bidi/IBAN scan.
    if not ctx.wanted("gulf"): return
    if ctx.kit:
        rc,out=run([ctx.py,str(TOOLS/"gulf_format.py"),"--fixtures"],cwd=str(ctx.kit))
        fnd=[] if rc==0 else [finding("gulf","FLOOR","gulf_format fixtures failed: "+out[:160],rule_id="gulf.hijri")]
        ctx.record("gulf",fnd,"fixtures (kit target)"); return
    if not ctx.dirs: ctx.skipped("gulf","no dir target"); return
    fnd=[]
    for d in ctx.dirs:
        _,out=run([ctx.py,str(TOOLS/"gulf_format.py"),"check",str(d)])
        for line in out.splitlines():
            parts=line.split(" ",2)
            if len(parts)==3 and parts[0]=="FLOOR":
                fnd.append(finding("gulf","FLOOR",parts[2],str(d),rule_id=parts[1]))
    ctx.record("gulf",fnd,f"{len(ctx.dirs)} dir(s) scanned")

def check_redundancy(ctx):
    if not ctx.wanted("redundancy"):
        return
    if not ctx.kit:
        ctx.skipped("redundancy", "kit target only (allowlist is kit-shaped)")
        return
    rc, out = run([ctx.py, str(TOOLS / "redundancy_check.py"), str(ctx.kit)],
                  cwd=str(ctx.kit))
    fnd = []
    for line in out.splitlines():
        if line.startswith("FLOOR redundancy."):
            rid = line.split()[1]
            fnd.append(finding("redundancy", "FLOOR", line.split(" ", 2)[2],
                               rule_id=rid))
    if rc != 0 and not fnd:
        fnd.append(finding("redundancy", "FLOOR",
                           "redundancy_check failed: " + out[:200],
                           rule_id="redundancy.exact-duplicate"))
    ctx.record("redundancy", fnd, "exact-dup + srcset truth (kit target)")


def check_placeholder(ctx):
    if not ctx.wanted("placeholder"):
        return
    if ctx.kit:
        fnd=[]
        for tool in ("placeholder_services.py","placeholder_check.py"):
            rc,out=run([ctx.py,str(TOOLS/tool),"--fixtures"],cwd=str(ctx.kit))
            if rc!=0: fnd.append(finding("placeholder","FLOOR",tool+" fixtures failed",rule_id="placeholder.registry"))
        ctx.record("placeholder",fnd,"fixtures (kit target)"); return
    fnd=[]
    for d in ctx.dirs:
        _,out=run([ctx.py,str(TOOLS/"placeholder_check.py"),str(d)])
        for line in out.splitlines():
            parts=line.split(" ",2)
            if len(parts)==3 and parts[0] in ("FLOOR","REFLEX"):
                fnd.append(finding("placeholder",parts[0],parts[2],str(d),rule_id=parts[1]))
    ctx.record("placeholder",fnd,f"{len(ctx.dirs)} dir(s) scanned")


def check_nohuman(ctx):
    # Leave-nothing-to-human gates: arabic QA, provider defaults,
    # release signing, free-assets licence/reference, host proof.
    if not ctx.wanted("nohuman"): return
    if ctx.kit:
        fnd=[]
        for tool,rid in (("arabic_qa.py","arabic.qa"),("provider_check.py","provider.defaults"),
                         ("release_sign.py","release.signing"),("free_assets.py","assets.licence"),
                         ("host_proof.py","host.automated-proof"),("vc_ops.py","artcraft.vc-ops"),
                         ("pc_ops.py","artcraft.pc-ops")):
            rc,out=run([ctx.py,str(TOOLS/tool),"--fixtures"],cwd=str(ctx.kit))
            if rc!=0: fnd.append(finding("nohuman","FLOOR",tool+" fixtures failed: "+out[:160],rule_id=rid))
        ctx.record("nohuman",fnd,"fixtures arabic/provider/release/assets/host (kit target)"); return
    if not ctx.dirs: ctx.skipped("nohuman","no dir target"); return
    fnd=[]
    for d in ctx.dirs:
        rc,out=run([ctx.py,str(TOOLS/"arabic_qa.py"),str(d)])
        if rc==1: fnd.append(finding("nohuman","FLOOR","arabic_qa floors: "+out[:200],str(d),rule_id="arabic.qa"))
        rc,out=run([ctx.py,str(TOOLS/"free_assets.py"),"check",str(d)])
        if rc==1: fnd.append(finding("nohuman","FLOOR","free_assets floors: "+out[:200],str(d),rule_id="assets.licence"))
        if (d/"PROVIDERS.md").exists():
            rc,out=run([ctx.py,str(TOOLS/"provider_check.py"),str(d/"PROVIDERS.md")])
            if rc==1: fnd.append(finding("nohuman","FLOOR","provider_check floors: "+out[:200],str(d),rule_id="provider.defaults"))
    ctx.record("nohuman",fnd,f"{len(ctx.dirs)} dir(s) arabic/assets/provider scanned")


# --- Incremental / edit-time selection (round 8) ---
# Changed/edit runs are scoped verdicts, never full PASS claims:
# only checkers whose inputs intersect the changed files run, and
# the report carries mode+changed list so a scoped pass cannot be
# quoted as a whole-project pass. Full detector stays the gate.
ARTEFACT_CHECKERS = {
    "OPTIONS.md": {"options", "stage", "findings"},
    "FINDINGS.md": {"findings"}, "ROUTING.md": {"routing", "stage"},
    "STAGES.md": {"stage"}, "STACK.md": {"stack", "stack-lint"},
    "COPY.md": {"copy"}, "DESIGN.md": {"design-lint", "repetition", "tokens"},
    "EVENT-MEDIA.md": {"event"}, "COST-LEDGER.md": {"cost"},
    "FINANCE-GTM.md": {"finance"}, "VALIDATION.md": {"finance"},
    "RETENTION-SUNSET.md": {"p1"}, "APPSEC.md": {"p1"},
    "DATA-OPS.md": {"p1"}, "HOST-PROOF.md": {"proof"},
    "GULF-FORMAT.md": {"gulf"}, "CONTEXT.md": {"workspace"},
    "COMPLETENESS.md": {"completeness", "present"},
    "PRESENT.md": {"present", "completeness"},
    "entry-flows.json": {"entry", "diagram"},
    "registry.json": {"components"}, "plugins.json": {"plugins"},
    "PROVIDERS.md": {"nohuman"}, "ASSET-LICENCES.md": {"nohuman"},
    "RECREATE.md": {"recreate"}, "ENTRY-STATE.md": {"entry-state"}, "SKILL-CENSUS.json": {"skill-census"}, "SKILL-CENSUS.md": {"skill-census"}, "BRIEF-UPSCALED.md": {"brief", "layout"}, "BRIEF.md": {"brief"}, "INTAKE.md": {"brief"}, "LAYOUT-PLAN.md": {"layout"}, "PAGE-WAIVERS.md": {"layout"}, "skills-lock.json": {"lock", "catalog"},
    "bundles.json": {"bundle"},
}
def checkers_for(paths):
    """Checker subset whose inputs intersect changed paths."""
    out = set()
    for raw in paths:
        p = Path(str(raw)); name = p.name; ext = p.suffix.lower()
        parts = set(p.parts)
        out |= ARTEFACT_CHECKERS.get(name, set())
        if ext in CODE_EXT:
            out |= {"frontend-lint", "rtl", "copy", "design-qa", "slop", "brief", "layout",
                    "interaction", "engineering", "stack-lint",
                    "placeholder", "gulf", "nav", "launch",
                    "present", "completeness", "browser"}
        if ext == ".svg":
            out |= {"svg-lint", "logo-audit"}
        if ext == ".py":
            out |= {"engineering", "coverage"}
        if "specs" in parts: out.add("spec")
        if "diagrams" in parts and ext == ".json": out |= {"diagram", "entry"}
        if "_i18n" in parts or "_src" in parts:
            out |= {"i18n", "partials", "seo", "overflow", "page-design"}
        if name.startswith("FACTORY"): out.add("factory")
        if "skills" in parts: out |= {"catalog", "coverage", "evals"}
        if name.endswith(".tokens.json") or "tokens" in parts: out.add("tokens")
        if name in ("package.json", "playwright.config.ts", "playwright.config.js"):
            out |= {"harness", "engineering"}
        if name.startswith(".") and ext in (".json", ".toml", ".yaml", ".yml"):
            out.add("agent-config")
        if ext in (".md", ".mdx") and not out:
            out |= {"copy", "stage"}
    return out & CHECKERS

def git_changed(dirs, ref):
    """Changed+untracked paths under dirs vs ref, or None if not git."""
    changed = []
    for d in dirs:
        rc, _ = run(["git", "-C", str(d), "rev-parse", "--git-dir"])
        if rc: return None
        for cmd in (["git", "-C", str(d), "diff", "--name-only", ref, "--", "."],
                    ["git", "-C", str(d), "ls-files", "--others",
                     "--exclude-standard", "--", "."]):
            rc, out = run(cmd)
            if rc: return None
            changed += [str(Path(d) / line) for line in out.splitlines() if line]
    return sorted(set(changed))

AUDIT_SKIP = {"entry-state", "options", "stage", "routing", "brief",
              "skill-census", "present", "completeness", "layout"}

def main(argv):
    if "--fixtures" in argv:
        return fixtures()
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("targets", nargs="*", help="project/site dir, DESIGN.md, SVG, code files")
    ap.add_argument("--json", nargs="?", const="-", metavar="FILE", help="JSON report (file or stdout)")
    ap.add_argument("--sarif", metavar="FILE", help="SARIF 2.1.0 report for CI/code-scanning")
    ap.add_argument("--html", metavar="FILE", help="shareable HTML report page")
    ap.add_argument("--only", help="comma list of checkers to run")
    ap.add_argument("--skip", help="comma list of checkers to skip")
    ap.add_argument("--against", action="append", default=[], help="recent DESIGN.md for repetition check")
    ap.add_argument("--strict", action="store_true", help="REFLEX/FINISH also block (exit 1)")
    ap.add_argument("--rules", action="store_true", help="print rule catalogue and exit")
    ap.add_argument("--summary", action="store_true",
                    help="counts by checker/rule only (token-cheap agent default)")
    ap.add_argument("--full", action="store_true",
                    help="print every finding (default caps per rule)")
    ap.add_argument("--profile", choices=["kit", "audit"], default="kit",
                    help="audit: established non-kit repo, process gates skipped")
    ap.add_argument("--stage", choices=["axes", "design", "mark", "copy", "launch"],
                    help="stage profile: axes = lighter options rules (product checkers skipped)")
    ap.add_argument("--delta", metavar="PREV_JSON",
                    help="print only findings new/resolved vs previous --json=FILE report (verdict header always re-emitted)")
    ap.add_argument("--changed", nargs="?", const="HEAD", metavar="REF",
                    help="incremental: only checkers intersecting git-changed+untracked files vs REF (default HEAD); scoped verdict, not full pass")
    ap.add_argument("--edit", action="store_true",
                    help="edit-time: targets are just-edited files; fast relevant checkers only, summary implied; scoped verdict")
    ap.add_argument("--timing", action="store_true",
                    help="report wall time + slowest checker groups (performance budget evidence)")
    ap.add_argument("--jobs", type=int, default=4, metavar="N",
                    help="parallel checker groups (default 4; 1 = sequential)")
    ap.add_argument("--max-per-rule", type=int, default=5, metavar="N",
                    help="max findings shown per rule in terminal output (default 5)")
    args = ap.parse_args(argv[1:])

    if args.rules:
        if args.summary:
            for rid, checker, sev, title, fix in RULES:
                print(f"{sev:7} {rid:24} [{checker}] {title}")
        else:
            for rid, checker, sev, title, fix in RULES:
                print(f"{sev:7} {rid:24} [{checker}] {title} — {fix}")
        print(f"\n{len(RULES)} rules across {len({r[1] for r in RULES})} checkers")
        return 0
    if not args.targets:
        ap.print_help()
        return 2

    files, dirs, missing = collect(args.targets)
    if missing:
        print(f"detector: target not found: {missing}", file=sys.stderr)
        return 2

    def _names(value, flag):
        if value is None:
            return None
        names = {n.strip() for n in value.split(",")}
        unknown = names - CHECKERS
        if unknown:
            ap.error(f"{flag}: unknown checker(s) "
                     f"{sorted(unknown)} — known: "
                     f"{','.join(sorted(CHECKERS))}")
        return names
    only = _names(args.only, "--only")
    skip = _names(args.skip, "--skip") or set()
    mode = "full"; changed = []
    if args.edit:
        mode = "edit"; changed = [str(f) for f in files]
        sel = checkers_for(changed)
        only = sel if only is None else only & sel
        args.summary = True
    elif args.changed:
        mode = "changed"
        changed = git_changed(dirs, args.changed)
        if changed is None:
            print("detector: --changed needs a git work tree; "
                  "run full detector instead", file=sys.stderr); return 2
        sel = checkers_for(changed)
        only = sel if only is None else only & sel
        # file-based checkers see only changed files; dir scanners
        # selected above still scan their dir (nav/launch truth).
        keep = {str(Path(c).resolve()) for c in changed}
        files = [f for f in files if str(f.resolve()) in keep]
    ROOTS.clear()
    ROOTS.extend(dirs)
    if getattr(args, "stage", None) == "axes":
        skip |= PRODUCT_CHECKERS  # consultation boards are not product code
    if getattr(args, "profile", "kit") == "audit":
        skip |= AUDIT_SKIP  # issue #39: process gates, not product
    def wanted(name):
        return (only is None or name in only) and name not in skip

    files = [f for f in files if not is_superseded(f)]
    design_mds = [f for f in files if f.name == "DESIGN.md"]
    svgs = [f for f in files if f.suffix.lower() == ".svg"]
    code = [f for f in files if f.suffix.lower() in CODE_EXT
            and not f.name.lower().endswith((".min.js", ".min.css"))  # vendored bundles, #57
            and "generated" not in f.parts and not is_proof(f)]
    sites = [d for d in dirs if has_index(d)
             and not is_proof(d)]
    kit = is_kit(dirs, files)

    results = []  # {checker, status: pass|findings|skipped, findings, detail}

    def record(checker, findings, detail=""):
        results.append({"checker": checker,
                        "status": "findings" if findings else "pass",
                        "findings": findings, "detail": detail})

    def skipped(checker, why):
        results.append({"checker": checker, "status": "skipped", "findings": [], "detail": why})

    py = sys.executable

    from types import SimpleNamespace
    ctx = SimpleNamespace(wanted=wanted, design_mds=design_mds, svgs=svgs, code=code,
                          sites=sites, kit=kit, record=record, skipped=skipped, py=py,
                          dirs=dirs, files=files, args=args)
    t0 = time.perf_counter(); group_ms = {}
    def _group(name, fn):
        g0 = time.perf_counter(); fn(ctx)
        group_ms[name] = round((time.perf_counter() - g0) * 1000)
    groups = [("design-code", check_design_code),
              ("project-gates", check_project_gates), ("kit", check_kit)]
    if max(1, args.jobs) > 1:
        from concurrent.futures import ThreadPoolExecutor
        with ThreadPoolExecutor(max_workers=min(args.jobs, 3)) as ex:
            list(ex.map(lambda gf: _group(*gf), groups))
    else:
        for name, fn in groups: _group(name, fn)
    wall_ms = round((time.perf_counter() - t0) * 1000)

    # Proof/superseded exemption for checkers that scan dirs
    # themselves (nav/stack-lint/engineering): drop their findings
    # on consultation/history files. options/findings/stage stand.
    for r in results:
        if r["checker"] in PRODUCT_CHECKERS:
            r["findings"] = [f for f in r["findings"]
                             if not is_proof(f.get("path"))
                             and not is_superseded(f.get("path"))]
            if r["status"] == "findings" and not r["findings"]:
                r["status"] = "pass"
    dedupe_findings(results)
    all_findings = [f for r in results for f in r["findings"]]
    counts = {s: sum(1 for f in all_findings if f["severity"] == s)
              for s in ("FLOOR", "REFLEX", "FINISH", "INFO")}
    applicable=sum(1 for r in results if r["status"]!="skipped")
    incomplete = (mode == "full" and not kit and not code and not sites and not design_mds and not svgs and not any((d/n).exists() for d in dirs for n in ("OPTIONS.md","FINDINGS.md","STAGES.md","ROUTING.md","COPY.md","index.html")))
    verdict = "FAIL" if counts["FLOOR"] else ("INCOMPLETE" if incomplete else ("PASS WITH NOTES" if counts["REFLEX"] or counts["FINISH"] else "PASS"))
    proj_verdict, blockers = project_verdict(dirs, kit)
    report = {
        "tool": "esegments-kit detector",
        "targets": args.targets,
        "verdict": verdict,
        "checker_verdict": verdict,
        "project_verdict": proj_verdict,
        "blockers": blockers,
        "waiting_human": [b for b in blockers
                          if b["kind"] == "waiting-human"],
        "counts": counts,
        "rules_catalogue": len(RULES), "checkers_applicable": applicable, "checkers_skipped": len(results)-applicable,
        "checkers": [{"checker": r["checker"], "status": r["status"], "detail": r["detail"],
                      "findings": r["findings"]} for r in results],
        "mode": mode, "changed_files": changed,
        "timing_ms": {"wall": wall_ms, "groups": group_ms},
        "note": ("Scoped " + mode + " verdict: only checkers intersecting "
                 "changed/edited files ran; not a full-project pass. "
                 if mode != "full" else "") + "Deterministic signals only; a pass is not proof of quality/taste/native-language correctness. Harness = config check, browser execution not claimed.",
    }

    if args.json:
        if args.json == "-":
            # compact on stdout: same schema, ~40% fewer tokens in context
            print(json.dumps(report, separators=(",", ":"), ensure_ascii=False))
        else:
            text = json.dumps(report, indent=2, ensure_ascii=False)
            Path(args.json).expanduser().write_text(text + "\n", encoding="utf-8")
            print(f"detector: JSON report -> {args.json}")
    if getattr(args,"sarif",None):
        lvl={"FLOOR":"error","REFLEX":"warning","FINISH":"note","INFO":"note"}
        sarif={"version":"2.1.0","$schema":"https://json.schemastore.org/sarif-2.1.0.json","runs":[{"tool":{"driver":{"name":"esegments-kit detector","rules":[{"id":r[0],"name":r[0],"shortDescription":{"text":r[3]},"help":{"text":r[4]}} for r in RULES]}},"results":[{"ruleId":f["rule"],"level":lvl.get(f["severity"],"warning"),"message":{"text":f["message"]},"locations":[{"physicalLocation":{"artifactLocation":{"uri":str(f.get("path") or ".")}}}]} for f in all_findings]}]}
        Path(args.sarif).expanduser().write_text(json.dumps(sarif,indent=1)+"\n",encoding="utf-8")
        print(f"detector: SARIF report -> {args.sarif}")
    if args.html:
        Path(args.html).expanduser().write_text(render_html(report), encoding="utf-8")
        print(f"detector: HTML report -> {args.html}")
    if getattr(args, "delta", None):
        print_delta(report, args.delta)
    elif not args.json or args.json != "-":
        report["_timing"] = args.timing
        print_terminal(report, summary=args.summary,
                       max_per_rule=None if args.full else max(1, args.max_per_rule))

    if counts["FLOOR"] or verdict=="INCOMPLETE" or blockers or \
            (args.strict and (counts["REFLEX"] or counts["FINISH"])):
        return 1
    return 0


def print_delta(report, prev_path):
    """Delta vs previous JSON report: verdict header + new/resolved
    only. Measured: 256B vs 2992B summary after 1-file fix (-91%)."""
    try:
        prev = json.loads(Path(prev_path).expanduser().read_text())
    except Exception as e:
        print(f"detector delta: cannot read {prev_path} ({e}); full summary:")
        print_terminal(report, summary=True); return
    def keys(r):
        return {(f["rule"], f.get("path"), f["message"])
                for c in r["checkers"] for f in c["findings"]}
    cur, old = keys(report), keys(prev)
    k = report["counts"]
    print(f"checker verdict: {report['verdict']} — {k['FLOOR']} floor, "
          f"{k['REFLEX']} reflex, {k['FINISH']} finish")
    print(f"project verdict: {report.get('project_verdict', 'N/A')}")
    print(f"delta vs {prev_path}: {len(cur - old)} new, {len(old - cur)} resolved, "
          f"{len(cur & old)} unchanged")
    for rule, path, msg in sorted(cur - old)[:20]:
        print(f"  NEW {rule} {msg}" + (f" [{Path(path).name}]" if path else ""))
    for rule, path, msg in sorted(old - cur)[:20]:
        print(f"  RESOLVED {rule} {msg}")


def print_terminal(report, summary=False, max_per_rule=5):
    """Grouped, capped terminal report.

    Findings group by rule; the rule's fix prints once per rule, not
    once per finding (the old format repeated it verbatim — on a
    failing site that was most of the output). summary=True prints
    counts only; max_per_rule=None (--full) prints every finding.
    The complete list always remains in --json=FILE.
    """
    print(f"detector: {', '.join(report['targets'])}")
    if report.get("mode", "full") != "full":
        print(f"  scope: {report['mode']} — {len(report.get('changed_files', []))} "
              f"changed/edited file(s), scoped verdict (full detector is the gate)")
    if report.get("_timing"):
        t = report["timing_ms"]
        slow = ", ".join(f"{k} {v}ms" for k, v in
                         sorted(t["groups"].items(), key=lambda kv: -kv[1]))
        print(f"  timing: wall {t['wall']}ms ({slow})")
    if summary:
        from collections import Counter
        skips = Counter(c["detail"] for c in report["checkers"] if c["status"] == "skipped")
        if skips:
            print("  skip: " + ", ".join(f"{d} x{n}" if n > 1 else d for d, n in sorted(skips.items())))
    for c in report["checkers"]:
        if summary and c["status"] == "skipped":
            continue
        mark = {"pass": "PASS", "findings": "FINDINGS", "skipped": "skip"}[c["status"]]
        print(f"  [{mark:8}] {c['checker']:15} {c['detail']}")
        by_rule = {}
        for f in c["findings"]:
            by_rule.setdefault(f["rule"], []).append(f)
        for rule, fs in by_rule.items():
            sev = fs[0]["severity"]
            if summary:
                print(f"      {sev:7} {rule:24} x{len(fs)}")
                continue
            shown = fs if max_per_rule is None else fs[:max_per_rule]
            for f in shown:
                loc = f" [{Path(f['path']).name}]" if f.get("path") else ""
                print(f"      {f['severity']:7} {f['rule']:24} {f['message']}{loc}")
            if len(fs) > len(shown):
                print(f"      {sev:7} {rule:24} +{len(fs) - len(shown)} more "
                      f"(--full or --json=FILE for all)")
            print(f"              fix: {fs[0]['fix']}")
    k = report["counts"]
    print(f"checker verdict: {report['verdict']} — {k['FLOOR']} floor, {k['REFLEX']} reflex, "
          f"{k['FINISH']} finish, {k['INFO']} info ({report['rules_catalogue']} rules in catalogue)")
    blockers = report.get("blockers", [])
    waiting = [b for b in blockers if b["kind"] == "waiting-human"]
    print(f"project verdict: {report.get('project_verdict', 'N/A')}"
          + (f" — {len(blockers)} blocker(s)"
             f" ({len(waiting)} waiting-human, listed separately; "
             "open floor/high + unpicked options block READY)"
             if blockers else
             " (no FINDINGS.md/OPTIONS.md project gate)"
             if report.get("project_verdict") == "N/A" else
             " — no open floor/high, waiting-human, or unpicked options"))
    for b in blockers[:10]:
        print(f"  blocker [{b['kind']}] {b['message']}")
    if len(blockers) > 10:
        print(f"  +{len(blockers) - 10} more blockers (--json=FILE)")


def render_html(report):
    esc = html_mod.escape
    k = report["counts"]
    rows = []
    for c in report["checkers"]:
        rows.append(f"<h2>{esc(c['checker'])} <small>{esc(c['status'])} · {esc(c['detail'])}</small></h2>")
        if not c["findings"]:
            rows.append("<p>No findings.</p>")
            continue
        rows.append("<table><tr><th>Severity</th><th>Rule</th><th>Finding</th><th>Fix</th></tr>")
        for f in c["findings"]:
            rows.append(f"<tr class='{f['severity'].lower()}'><td>{f['severity']}</td>"
                        f"<td><code>{esc(f['rule'])}</code></td>"
                        f"<td>{esc(f['message'])}<br><small>{esc(f['path'] or '')}</small></td>"
                        f"<td>{esc(f['fix'])}</td></tr>")
        rows.append("</table>")
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Kit detector report — {esc(report['verdict'])}</title>
<style>
body{{font-family:system-ui,sans-serif;max-width:960px;margin:2rem auto;padding:0 1rem;line-height:1.5}}
table{{border-collapse:collapse;width:100%}}td,th{{border:1px solid #ccc;padding:.4rem .6rem;text-align:left;vertical-align:top}}
tr.floor td:first-child{{background:#fdd;font-weight:700}}tr.reflex td:first-child{{background:#ffe9c9}}
tr.finish td:first-child{{background:#eef}}tr.info td:first-child{{background:#eee}}
.verdict{{font-size:1.4rem;font-weight:700}}small{{color:#555}}
</style></head><body>
<h1>Kit detector report</h1>
<p class="verdict">checker verdict: {esc(report['verdict'])} — {k['FLOOR']} floor · {k['REFLEX']} reflex · {k['FINISH']} finish · {k['INFO']} info</p>
<p class="verdict">project verdict: {esc(report.get('project_verdict', 'N/A'))}</p>
{''.join(f"<p>blocker [{esc(b['kind'])}] {esc(b['message'])}</p>" for b in report.get('blockers', []))}
<p>Targets: {esc(', '.join(report['targets']))} · {report['rules_catalogue']} rules in catalogue</p>
<p><small>{esc(report['note'])}</small></p>
{''.join(rows)}
</body></html>
"""


if __name__ == "__main__":
    sys.exit(main(sys.argv))

