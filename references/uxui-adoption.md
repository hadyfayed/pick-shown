# plugin87/ux-ui-agent-skills adoption (2026-12-21)

MIT, v3.1.1, pinned `d0ee2fa38edea5eba0b3d3a4a43f6b7e9ab923a6`.
Upstream: 26 skills (~120KB), 52 gate scripts, and a corpus of
2,144 design systems (~32MB, measured from live sites). Surveyed
under the closure rule: research ends in adoption/action, never a
research-only report (KIT-033).

**Decision: not the whole bundle.** Its 26 skills overlap kit
owners — design-review, figcraft-design, frontend-code-review,
css-frameworks, brand-identity, copywriting-voice, motion-design,
quality-gates — and 26 more triggers is discovery tax on a 37-skill
catalog with stage loading. Fold the deterministic wins as own
code, direct-use a pinned sparse subset opt-in, reject the rest.

## Verdicts

| Upstream piece | Decision | Why / where it landed |
|---|---|---|
| Token-by-intent gate (destructive label filled saturated non-danger hue, incl. untokenised pages) | **Fold (built)** | Kit gated contrast/tokens, never intent-hue. Own stdlib `tools/design_qa_check.py`, detector `design-qa.destructive-hue` Floor, EN+AR labels, plain "Cancel" exempt, danger/neutral/outline pass. Static colour resolution (vars/hex/rgb/hsl/Tailwind); unresolvable var = silent, never guessed. |
| Target-size gate (WCAG 2.5.8, rendered box) | **Fold (built, static half)** | `design-qa.target-size` Floor on statically explicit width/height <24px (CSS/inline/Tailwind, min-size + padding accounted). Rendered truth stays axe/Playwright (`tests/`, `tools/axe_perf.py`) — static scan never claims it. |
| Taste audit: display scale (h1 vs body) | **Fold (built)** | `design-qa.display-scale` Reflex: h1 <2x body = bold body text. clamp() judged at max; dense-product override needs a recorded reason (Reflex rule). |
| Doctrine: loading keeps full strength, never borrows disabled dimming | **Fold (built)** | `design-qa.loading-dimming` Reflex where detectable statically (loading/aria-busy tied to opacity <0.9). `disabled:opacity-*` alone passes — that signal belongs to disabled. |
| Blind-eval / adversarial critique method (render it, argue for rejection, gates green first) | **Fold (method note)** | design-review wrapper: critique runs after deterministic gates, on renders, arguing rejection with evidence — never instead of gates, never from source alone. No upstream text copied. |
| `critique`, `design-qa`, `a11y-audit`, `design-doctrine` skills + `taste/` | **Direct-use opt-in** | `--extras=uxui`: pinned sparse fetch of `.claude/skills/{critique,design-qa,a11y-audit,design-doctrine}` + `taste/` into `design-review/vendor/plugin87/` in every mirror, rules-only, SKILL.md installs as RULES.md (vendor discovery + upstream `design-review` name collision — that skill is not fetched). Lock `plugin87-uxui`, optIn, MIT. In no default profile. |
| 2,144 design-systems corpus (~32MB measured live sites) | **Reject (never fetched by default)** | Measured brand systems are trademark territory: study-only reference at most, never copied as a client's identity, never shipped as tokens. Sparse fetch excludes it; a human who wants to study one system fetches that one deliberately, outside the kit install, and records it. Kit identity comes from the client's own assets (brand-identity reflex/kill tests). |
| Remaining ~22 skills (brandkit, apply-aesthetic, design-screen/component, redesign, …) | **Reject** | Duplicate kit owners above; apply-aesthetic's named-brand-system route conflicts with the corpus fence. Revisit single-skill direct-use only if a project need names one. |
| 52 upstream gate scripts | **Reject (not fetched/run)** | Rules-only kit rule: upstream code never executed. The deterministic class is folded own-code above; browser gates already exist as kit harness/axe. Running a second gate suite beside detector = two verdicts, drift. |
| Any-framework code generation / adapter protocol | **Steal (already owned)** | Kit stack-router + design2code already carry the adapter contract (picked stack primary, verified reference adapters). Upstream confirms the shape; nothing to add. |
| CLAUDE.md doctrine layer as project law | **Reject** | AGENTS.md + DESIGN.md are the kit's law; a second doctrine beside them drifts. Doctrine content enters only via the wrapper overrides. |

## Overrides (wrapper wins, always)

Recorded in `skills/design-review/SKILL.md`: selection rule
(user's eye, numbered options, recommendation labelled only) and
consultation-first (colors/schemas/typography/imagery) beat any
upstream doctrine/taste prescription; EN/AR parity + Arabic
authored-not-generated beat upstream examples; corpus =
study-only trademark fence, no copying measured brand systems as
identity; upstream "load doctrine first / must use" triggers are
void — routing is AGENTS.md + ROUTING.md.

## Honest limits

Static fold ≠ upstream rendered gates: contrast-in-states, real
target boxes, 280px overflow remain harness/axe territory and
UNVERIFIED until a pinned-env run (KIT-008). Opt-in fetch is
UNVERIFIED until first reviewed host fetch + hash record
(KIT-003/KIT-011 class). Detector: 87 rules at that commit (93 after KIT-036).
