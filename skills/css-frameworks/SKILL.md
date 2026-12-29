---
name: css-frameworks
description: "CSS router: Tailwind v4+shadcn default for React only; stack-router pick wins; tokens. Use when picking/theming CSS. Use frontend-code-review for code."
allowed-tools: Read, Grep, Glob, Write, Edit, Bash
---

> **Pick Shown router** — needs kit helpers/tools/fetched rules; full kit: https://github.com/hadyfayed/pick-shown. Missing pieces? Say so, don't improvise.

# CSS Frameworks — decision record + fetched framework skills

Slim decision record + router (depth in fetched skills — pinned,
rules-only; `./install.sh` if `vendor/` missing). Pins: LICENSES.md.

## Decision record (example default for the React path — stack-router pick wins)

No default stack: stack-router pick overrides this record.
Below = choice *for a React product web app* only.

- **Product web app (React): Tailwind CSS v4 + shadcn/ui.** Tailwind
  utilities driven by DESIGN.md tokens via `@theme`; shadcn accessible
  primitives copied in as source you own, restyled via semantic tokens.
- **Framework-agnostic / generated / no build: vanilla CSS custom
  properties**, optionally Open Props token scales under semantic
  aliases. (Open Props has no official skill — community options were
  low-trust; this note is its coverage.)
- **Docs/prototypes/semantic HTML: Pico CSS** — note upstream Pico is
  archived (v2.1.1 final, no skill); treat as legacy choice, evaluate
  alternatives before new adoption. "Pico Reforged" is a different
  fork, not Pico; never label it as such.
- Everything else is a stack-router decision recorded in STACK.md —
  normal, not an exception requiring justification against this record.

## Fetched framework skills (vendor/)

Tier 1, fetched by default (the React-path example stack):

| Framework | Fetched skill | Source / licence |
|---|---|---|
| shadcn/ui | `vendor/shadcn/shadcn/` (+ `migrate-radix-to-base`) | official shadcn-ui/ui, MIT |
| Tailwind v4 | `vendor/tailwind/tailwind-4-docs/` | Lombiq/Tailwind-Agent-Skills, BSD-3 (no official Tailwind skill exists) |

Tier 2, opt-in only when that framework is selected (avoids trigger
collisions): `KIT_FRAMEWORK_SKILLS=unocss,daisyui,bootstrap ./install.sh`
or `tools/fetch-third-party-skills.sh --frameworks=unocss,daisyui,bootstrap`.

| Framework | Fetched skill | Source / licence |
|---|---|---|
| UnoCSS | `vendor/unocss/unocss/` | antfu/skills (author-maintained), MIT |
| DaisyUI | `vendor/daisyui/daisyui/` | official saadeghi/daisyui, MIT |
| Bootstrap | `vendor/bootstrap/bootstrap-v6-*/` (11 skills) | official twbs/bootstrap, MIT code / CC BY 3.0 docs — **v6 alpha only**, misleading for v5 projects |

## Kit overrides (win over fetched skills)

1. **shadcn:** upstream SKILL.md contains a dynamic
   `!`npx shadcn@latest …`` directive and `allowed-tools: Bash(npx
   shadcn@latest *)`. Never execute it on load; no `npx …@latest`
   without the user asking for that project. Pin CLI versions.
   Principles kept: existing components first, compose don't
   reinvent, built-in variants before custom styles, semantic colours
   (`bg-primary`, `text-muted-foreground`) never raw palette values.
2. **Tailwind/Lombiq:** its sync script (not fetched, rules-only)
   downloads Tailwind docs, which are source-available, not open
   source. Never auto-run sync or auto-accept the docs licence at
   install — that acceptance is the user's. Snapshot, if the user
   opts in, is never committed/redistributed. Until then: gotchas +
   playbook + this record.
3. **DaisyUI:** upstream trigger claims all HTML/Tailwind work
   ("must use it even if not requested") — overridden. DaisyUI skill
   fires only on explicit DaisyUI projects; chosen stack is
   Tailwind + shadcn. Ignore paid Blueprint MCP upsell.
4. **Bootstrap:** v6-alpha skills only; label as such, never apply to
   v5 work. npm/Sass commands in its playbooks need user go-ahead.
5. **Selection rule:** framework/stack changes are user decisions —
   numbered options, recommendation labelled, user picks.

## DESIGN.md → theme mapping (kit-owned, keep)

DESIGN.md is source of truth; framework theme is a projection. Never
edit the projection without updating the brief.

Tailwind v4: `@theme` tokens become utilities (`--color-ink` →
`bg-ink`); plain `:root` for non-utility vars; wipe a default
namespace (`--color-*: initial;`) when the brief palette must be the
only palette. Spacing as multiples of `--spacing`, named steps
instead of arbitrary values (`w-[342px]` bypasses tokens — lint it).
FigCraft `variable.export` format `tailwind` emits this shape; prefer
generating over transcribing. Dynamic class-name construction gets
purged — keep full class strings.

shadcn/ui: map brief colours onto semantic variables
(`--background` ← paper, `--foreground` ← ink, `--primary` ← pine,
`--accent` ← brass, `--border`/`--input` ← line, `--ring`, `--radius`)
in the installed version's colour format (current: oklch; convert,
don't paste hex blindly). Restyles live in tokens/variants, not edits
scattered through copied components. Default theme looks like every
other shadcn app until tokens carry the identity.

Vanilla/Open Props: emit `:root` semantic vars from the brief
(FigCraft `variable.export` format `css`), alias Open Props scales
under brief names, reference only semantic names. DaisyUI/Pico/
Bootstrap: override theme variables from the brief; if overriding
takes longer than writing the component in Tailwind, switch.

Dark mode: second token set under the framework's dark variant, never
per-component overrides; re-verify contrast pairs per mode.

Pitfalls: token drift (literal hex/px, arbitrary values — gate with
`frontend-lint.py --strict`); two styling systems fighting (one owner
per concern); utility soup mirroring canvas coordinates (codegen
failure, see `frontend-code-review`); UnoCSS: inspect `uno.config.*`
presets before writing utilities, attributify hurts JSX/codegen.

Component vocabulary: browse `tools/vocabulary.py list|search|show`
(props/states/a11y/RTL/example, agentic set included); compose named
parts before inventing controls. External registries (BoardUI class)
not default: stack-router pick, pinned, licence + telemetry off,
Pro description-only until human pick, restart after MCP connect;
hand-rolled toggle = lost tools, restart.

## Alpine lane

**Alpine.js CSP build** for server/static pages needing sprinkle
interactivity (drawer/accordion/tabs/modal/toast/validation), no
SPA/build. Beats React/Vue when HTML server-owned, state local;
React/Vue win app-wide state/client routing. Stack-router pick wins.
Refs: frontend-landscape item 10.

CSP rule: only `@alpinejs/csp` pinned (3.17.6), vendored+MIT licence
(runtime exception; *skills* fetch-at-install). Standard build=
`unsafe-eval`, floored (`alpine.standard-build`). No inline
expressions: `Alpine.data` external, by name (`x-data="drawer"`,
`x-on:click="toggle"`, `x-bind:aria-expanded="open"`), CSP
`script-src 'self'`. Also: `alpine.x-html`/`unpinned-cdn`/
`missing-cloak`/`toggle-aria`.
Starter: templates/i18n/alpine-components.{html.tmpl,js} (EN/AR
single-source, logical CSS, no-JS fallback); design2code target too.

Survey 2026-12-20 (references/frontend-landscape.md): Panda+Ark second DS stack; native CSS (@layer/@scope/light-dark) vanilla default, Pico legacy; shadcn base Base UI/Aria + rtl:true; PrimeUI licence gate.
