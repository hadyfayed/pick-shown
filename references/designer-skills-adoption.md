# Owl-Listener designer-skills adoption (2026-12-21)

MIT (MC Dean), pin `42241ae6e1f74a536a731923b4ea3ec24a3a6a43`,
3,757 stars. This repo: 111 skills / 34 commands / 9 plugins
(design-research, design-systems, ux-strategy, ui-design,
interaction-design, prototyping-testing, design-ops, designer-toolkit,
visual-critique), ~300KB of SKILL.md. Marketplace front door to four
sibling collections (AI product, UX program mgmt, design leadership,
inclusive design) — not surveyed/adopted here; separate pins if wanted.

## Verdict: direct-use selected, pinned fetch; reject whole bundle

Textbook-solid, generic: no gates, evidence ledger, EN/AR, selection
rule, or rendered proof. Kit already wins critique discipline
(Jakub Krehel), canvas, identity, copy, motion (Emil+Lottie), tokens.
Real gaps it fills: research methods, IA/service blueprint, heuristic
evaluation, state machines, forms/search/error UX, data viz, handoff.

| Piece | Decision |
|---|---|
| 24 gap skills (below) | **Direct-use pinned fetch** into `design-review/vendor/designer-skills/`, rules-only, SKILL.md→RULES.md so no discovery tax; read on demand via wrapper routing, never resident |
| Gestalt/laws micro-skills (closure, proximity, Fitts, Hick…) | Reject fetch: one-law-per-file is catalog bloat; design-review principles cover; fetch single on demand if a review cites it |
| ui-design color/type/layout/responsive | Reject: kit DESIGN.md + better-colors/typography + figcraft-design stronger, gated |
| interaction animation/micro-interaction | Reject: Emil + Lottie already pinned |
| design-systems tokens/theming/icon | Reject: DTCG tokens + svg-icon-logo own the layer |
| 34 commands | Reject: kit stages/gates are the workflows; commands would bypass human picks |
| scripts/ (marketplace/index generators) | Reject: upstream repo tooling, never executed |
| Sibling collections (inclusive/AI-product/leadership/program) | Defer: separate repos/pins; inclusive-design is the candidate if a11y depth needed beyond better-accessibility + axe |

Fetched 24: jobs-to-be-done, journey-map, interview-script,
survey-design, usability-test-plan, qual-quant-triangulation,
information-architecture, service-blueprint, competitive-analysis,
data-visualization, heuristic-evaluation, state-machine, form-design,
search-ux, error-handling-ux, navigation-patterns, conversational-ux,
handoff-spec, design-qa-checklist, critique-visual-hierarchy,
critique-information-density, critique-affordance,
localization-design, accessibility-audit.

Overrides: kit AGENTS/wrappers win — evidence tags, no invented
users/metrics, human picks, EN/AR + RTL, detector/gate verdicts.
Upstream personas/JTBD are templates, never evidence.

## Gates folded (2026-12-21, KIT-036)

Hady asked whether anything was gated from either adoption:
plugin87 folded 4 gates, Owl got skills only. Closure rule: the
deterministic subset the adopted skills support is now own-code
`tools/interaction_check.py` in detector (93 rules), fixtures 9/9
good/bad/AR/escape. No upstream code; EN+AR field/error/loading
text; spread/dynamic JSX never guessed; `ux-allow: <reason>` escape.

| Adopted skill | Gate | Severity | Decidable because |
|---|---|---|---|
| form-design | `ux.autocomplete` known personal-data field (email/tel/name/address/postal/city/country/card/OTP) missing/off/wrong token | Floor (WCAG 1.3.5) | field purpose is in name/id/label/placeholder; token set is closed |
| form-design | `ux.input-type` email/tel/url/search as text; password-as-text + tel-as-number escalate | Reflex / Floor | type attribute is explicit; password echo + number-spinner are defects, not taste |
| error-handling-ux | `ux.error-association` aria-invalid without aria-describedby; orphan error-marked text | Floor | association is an id reference, present or not |
| search-ux | `ux.search-form` no role=search/`<search>` landmark and/or no submit affordance (labelling stays `frontend.label`, not duplicated) | Reflex | landmark/submit are markup facts; instant-search may justify, hence Reflex |
| data-visualization | `ux.chart-alt` chart-marked canvas/svg/container without label/title/fallback/table | Floor (WCAG 1.1.1) | chart marking + alternative presence are both static |
| accessibility-audit / state-machine | `ux.live-region` loading/spinner/skeleton markup, no aria-live/role=status/aria-busy in file | Floor (WCAG 4.1.3) | async-state markup without any announcement channel |

Rejected as not statically decidable (stay review/harness/human,
never fake-gated): empty-state presence/quality (needs data-state
knowledge — a rendered empty list and a missing empty state look
identical in source), validation timing (blur vs submit is runtime
behaviour), error-copy quality, focus management after submit,
search relevance/facets/suggestions, chart choice + axis integrity
(needs the data), state-machine completeness (transitions live in
logic), heuristic-evaluation / critique findings (judgement),
journey/IA/service-blueprint quality, localization quality beyond
existing rtl + `nav.locale-parity`, navigation patterns beyond
existing `nav.*`. Those remain what the fetched RULES.md are for.
