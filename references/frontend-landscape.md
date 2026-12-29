# Frontend landscape survey (2026-12-20)

Exa research $0.316 total (CSS $0.092, components $0.100,
frontend $0.068, templating $0.056). Versions/status as surveyed;
re-verify licence file + version at adoption (stack-router protocol).
Verdict: Tailwind v4 + shadcn default stands; landscape moved around it.

## CSS
- Tailwind v4.3 MIT default; no official skill (own skill necessary).
- Panda CSS 2.x MIT + Ark/Park UI = second design-system stack:
  typed tokens/semanticTokens/recipes, `_dark`/`_rtl`, official
  skills fetch-at-install. Ark RTL actively fixed — EN/AR value.
- UnoCSS v66 Wind4 ≈ Tailwind vocab, cheap port; antfu skill fetch.
- DaisyUI 5.8 official skill trigger over-broad — sanitise, prototype
  only. Bootstrap 5.3 legacy; 6.0 alpha modern+agent skills, watch beta.
- Pico unmaintained (v2.1.1 final) — legacy only. Vanilla default is
  now native CSS: `@layer`+nesting+`@scope`+`light-dark()`+logical
  props, Open Props token donor. StyleX/vanilla-extract defer
  (compiler coupling). Lightning CSS MPL-2.0 harness tool candidate.

## Components
- shadcn bases: Base UI (new React default), React Aria Apache-2.0
  (i18n/a11y-critical), Radix (existing). `rtl:true` logical transform.
- Ark UI cross-framework anatomy (React/Vue/Solid/Svelte); Park styled.
- Per-framework: Vue→Nuxt UI/Reka, Svelte→Bits/shadcn-svelte,
  Solid→Kobalte, no-build→Web Awesome Core (Shoelace sunset).
- Styled escape hatches Mantine/Chakra/MUI/Ant: density over identity,
  convergence risk labelled. PrimeUI 2026 licence = opt-in gate, never
  default. Official skills/MCP fetch-at-install per profile.
- Catalog schema fields: base, direction provider, locale depth, token
  format, licence gate, agent endpoint (references/components.md).

## Frontend frameworks
- Astro 7 = marketing/docs adapter priority: islands, built-in i18n
  routing, MCP/AGENTS.md. `.astro` design2code target next.
- Next 16.5 / SvelteKit 3 / Nuxt 4 / Angular 22 / React Router 8 ship
  official agent tooling — registry fetch/wire, never reimplement.
- React target splits Vite SPA / Next App Router / RR framework.
- Solid 2 cheap JSX-adjacent target; HTMX no-build variant
  (pin HTMX 2 vs 4; read licence directly); **Alpine lane** (item 10
  below): CSP build only, vendored pinned, sprinkle interactivity on
  server/static HTML; Lit for portable DS;
  Qwik/Remix 3/Angular target on demand. RC majors need human opt-in
  (Vue 3.6, Nuxt 5, Qwik 2). Scaffold = official create-*, overlay
  tokens/RTL, merge AGENTS.md never clobber.

## Templating
- Jinja-family emitter: Jinja/Twig/Tera/Askama/Nunjucks (warn:
  Nunjucks maintenance risk). Separate: Blade, ERB, Liquid section
  schema, Go templ. Handlebars email/docs; EJS/Razor/Thymeleaf/Maud
  on demand. Askama = Rust default (+context struct emission).
- Raw-output detector pack implemented: tools/stack_lint.py.
- i18n per engine recorded in STACK.md; Fluent bidi marks for AR.

## Ranked improvement list
1. ✅ stack_lint detector (raw output, licence, hydration, boundary,
   legacy syntax, physical direction) wired into detector.
2. ✅ Token projections: shadcn/Panda/Daisy/Uno added to tokens_compile
   (one DTCG source, many projections, drift-gated).
3. ✅ This registry + css-frameworks/stack-router/components updates.
4. ✅ Astro adapter + `.astro` design2code target; React target split.
   `scaffolds/adapters/astro/` (Astro 7.5.2 MIT exact pin, i18n
   en/ar, Base layout lang/dir, DTCG tokens, static Hero) — build
   verified EN+AR 2026-12-20, golden `.astro` component built inside
   it (hostile copy escaped, no client:* emitted). design2code 3.2.0:
   React split Vite (default, back-compat) / Next App Router server
   component (no handlers, metadata note) / React Router route
   (meta() export); Astro target frontmatter+Props, is:global tokens,
   scoped rules. Rust unit tests 9/9 (stub-SDK host harness; wasm
   rebuild needs upstream clone via build.sh — top-level
   design2code.zip/wasm still 3.1.0 until then, UNVERIFIED).
5. ✅ Panda+Ark adapter + official skills fetch pins; Uno adapter.
   `scaffolds/adapters/panda-ark/` (Panda 2.7.0 + Ark React 5.40.3,
   MIT; recipes/semanticTokens/_rtl, Dialog anatomy) codegen+cssgen
   (0 diagnostics)+tsc verified; `scaffolds/adapters/uno/` (UnoCSS
   66.14.0 Wind4) vite build verified, logical CSS in output.
   Official Panda skills pinned chakra-ui/panda@3738876 (MIT,
   skills/panda-css{,-theming,-migrate}) in skills-lock.json,
   fetch `--stacks=panda-ark`. Ark/Park ship NO skills (verified
   repos @287e6f0/4de5319, MIT) — MCP @ark-ui/mcp + llms.txt wired
   instead; Park copy-in only.
6. ✅ Jinja-family design2code emitter; Blade/templ/Liquid emitters.
   design2code 3.2 targets: Jinja/Twig/Tera/Askama/Nunjucks (warn
   in-file: maintenance risk), Blade (@csrf, escaped echoes),
   Liquid (| escape on every field — no autoescape — + schema),
   Go templ (typed structs/data). Context contract + escaping rule
   in every file; no raw construct emitted (unit-test asserted +
   stack_lint 0/0 on goldens). Golden fixtures
   tools/fixtures/templates/ + tools/template_render_check.py:
   Jinja/Nunjucks/Liquid rendered live with hostile context escaped;
   Askama+Tera compiled/rendered in scratch harness (finding: Tera
   .html.tera does NOT autoescape by default — emitter contract now
   requires autoescape_on/rename). Twig/Blade (no PHP) and templ
   (no Go) render UNVERIFIED, structural only.
7. ✅ Official-agent-tooling fetch profiles per stack (skills-lock).
   profiles.json stackProfiles (next/sveltekit/nuxt/angular/
   react-router/astro/panda-ark/uno) + scaffolds/adapters/
   agent-tooling/ MCP snippets + tools/agent_tooling_check.py gate.
   Pins verified vs official repos/docs 2026-12-20: svelte
   sveltejs/ai-tools@32e081d MIT (mcp-feedback excluded — files
   issues), angular angular/skills@f78f1bb (NO licence file —
   opt-in fence recorded), react-router remix-run/react-router@
   0cdfce8 MIT, nuxt-ui nuxt/ui@a1c8e47 MIT; real fetch of
   angular+sveltekit proven in scratch. Next/Astro/Ark: no skill
   fetch exists — bundled docs/MCP/llms wired, AGENTS.md merge rule.
8. ✅ Lightning CSS harness validation; golden cross-engine tests.
   tools/lightning_css_check.py: optional MPL-2.0 harness
   (lightningcss-cli@1.33.0 exact pin in tests/, --fetch opt-in,
   absent = UNVERIFIED exit 2 fail-closed); logical props must
   survive or lower as mirrored pair, constructs never drop.
   Fixtures pass with real binary (incl. ie11 lowering + tokens.css);
   fake-binary assertions prove the RTL floor bites. Golden
   cross-engine: item 6 above.
9. ✅ A11y/RTL eval per adopted component library (axe+keyboard+AR).
   tests/fixtures/components/registry.json (8 libraries: shadcn
   Base/Radix/Aria, Ark, Nuxt UI, Bits, Kobalte, Web Awesome —
   base/direction/locale/tokens/licence/agent fields) + contract
   fixtures (dialog/tabs keyboard, RTL section, LTR island, logical
   CSS) + tests/specs/components.spec.ts (axe + keyboard + RTL
   mirroring) + tools/component_a11y_check.py structural gate 0
   floor. Live library renders + browser spec run UNVERIFIED (no
   browser/stack scaffold here; spec follows existing a11y.spec
   pattern) — upgrade registry only after a real-library run.
10. ✅ Alpine lane for kit users (hady 2026-12-29, all Alpine
    improvements): named lane in css-frameworks + stack-router
    (when Alpine beats React/Vue, CSP-build rule, vendoring/pinning,
    EN/AR, census/routing); interactive starter in templates/i18n/
    (nav drawer, accordion FAQ, tabs, modal, toast, form validation;
    Alpine CSP `Alpine.data` components, EN/AR single-source, aria
    bound); detector `alpine.*` x5 in tools/stack_lint.py
    (standard-build/unsafe-eval, x-html user data, unpinned CDN,
    missing x-cloak, toggle without aria-expanded; deliberate-break
    + clean fixtures tools/fixtures/alpine/); design2code Alpine
    target in source (x-data component, x-for/x-text rows, no
    x-html, no inline expressions) — shipped wasm still 3.2.0
    without it, wasm rebuild build-required (upstream SDK clone +
    cargo), never claimed shipped until rebuilt. Runtime exception
    documented: @alpinejs/csp 3.17.6 MIT vendored pinned offline
    (Kit UI proof); third-party skills remain fetch-at-install.
Watch: Bootstrap 6 beta, Tailwind official skill, StyleX 1.0,
Qwik 2 stable, Nuxt 5 stable, Vue 3.6 stable.
