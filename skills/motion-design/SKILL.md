---
name: motion-design
description: "UI motion direction/polish; Emil + LottieFiles rules fetched pinned, kit overrides. Use when designing/reviewing animation. Use design-review for review."
allowed-tools: Read, Grep, Glob, Write, Edit, Bash
---

> **Pick Shown router** — needs kit helpers/tools/fetched rules; full kit: https://github.com/hadyfayed/pick-shown. Missing pieces? Say so, don't improvise.

# Motion Design (kit wrapper — Emil Kowalski rules fetched at install)

Kit rule: third-party skills are fetched at install, never committed —
run `./install.sh` or `tools/fetch-third-party-skills.sh` if `vendor/`
is missing. Fetched rules: Emil Kowalski's skills
(https://github.com/emilkowalski/skills, MIT, pinned commit in
`vendor/emilkowalski/.pinned-commit`; licence in
`vendor/emilkowalski/LICENSE`). No upstream scripts exist; rules-only
copy is complete. Never edit fetched files; overrides live here and in
AGENTS.md, and win on conflict.

## Routing (load only what the task needs)

| Task | Fetched skill in `vendor/emilkowalski/` |
|---|---|
| Motion philosophy / component polish defaults | `emil-design-eng` |
| Build one animation | `animate` (+ `RECIPES.md`) |
| Multi-element sequencing | `choreograph` |
| Drag/swipe/sheet gestures | `gestures` |
| Frame budget / jank | `animation-performance` |
| Naming a motion effect | `animation-vocabulary` |
| Strict motion review (explicit ask only) | `review-animations` |
| Audit → improvement plans | `improve-animations` |
| Where motion helps / should be removed | `find-animation-opportunities`, `remove-animations` |
| Interruptions / jumps | `interrupt-ui` |
| Web app feels native on phone | `mobile-native` |
| Worst-case data stress test | `break-ui` |
| Layout shift (CLS) | `fix-layout-shift` |
| Apple principles on web (reference only) | `apple-design` |
| Motion personality / brand motion identity | LottieFiles `director/motion-personality.md` |
| Emotion → motion mapping | LottieFiles `director/emotion-mapping.md` |
| Disney principles for UI / narrative | LottieFiles `director/disney-principles.md`, `narrative-structure.md` |
| Material/weight easing character | LottieFiles `RULES.md` tables |
| Lottie/dotLottie/MP4/GIF export ask | LottieFiles `reference/export-and-render.md` (override 7) |

LottieFiles motion-design (MIT, pinned in
`vendor/lottiefiles/.pinned-commit`) is direction-first: personality
archetypes, emotion mapping, Disney principles, brand motion identity
(signature easing + duration palette + entrance pattern — record in
DESIGN.md, consult user per axis rule). Emil wins implementation,
performance, gestures, review. Timing/easing overlap: Emil defaults,
Lottie tables as cross-check. Upstream name collides with this
wrapper — always read it as vendor RULES.md, never a standalone skill.

Not fetched: `ask-emil` (router over unfetched set), `write-swift`
(native iOS, outside kit), Expo/prototype/learn-taste/ui-research/
pick-ui-library/ask-sonner (add only if that work becomes real, same
install_rules call, pin bump in script + LICENSES.md together).

## Kit overrides (win over upstream)

1. **Selection rule wins.** Any upstream "one recommendation, no menu"
   becomes: recommendation labelled as recommendation, strong
   alternatives numbered in neutral order, user picks. Treatments are
   user decisions. `improve-animations` stops at plans for user
   selection — its non-interactive "top 3–5" auto-default is
   overridden; never auto-select or execute a plan unasked.
2. **No greeting scripts, no upsell.** Ignore upstream "Initial
   Response / reply only with I'm ready…" blocks and aiforui.dev
   footers. Attribution lives in LICENSE/LICENSES.md, not chat.
3. **Wrapper routing, not upstream triggers.** This wrapper decides
   loading; upstream explicit-only skills stay explicit-only.
4. **Kit process wins.** Inventory → copy → identity → FigCraft
   (static unless motion is asked) → code. DESIGN.md tokens, EN/AR
   RTL mirroring, `prefers-reduced-motion`, and the banned-pattern
   list outrank upstream defaults; Emil's curves/durations are
   starting defaults to justify against project tokens, not a
   parallel token system. Placeholders stay marked; never invent
   plausible names/numbers for prototypes.
5. **No installs/network/telemetry by default.** Never run
   `npx skills@latest`, plugin marketplaces, or in-skill installs
   (playwright-core, libraries) or live-product browsing without the
   user asking and the licence recorded. `fix-layout-shift` session
   files (`auth.json`) are credentials-adjacent: gitignored, never
   committed, deleted after; never handle passwords.
6. **Creator MCP is hosted opt-in only.** Upstream
   export-and-render suggests LottieFiles Creator MCP (remote,
   sign-in, referral links). Never suggest/install unasked; only
   when user explicitly wants rendered Lottie/dotLottie/MP4/GIF and
   accepts hosted service. Local routes first: AniCraft/EffectCraft
   watch, CSS/GSAP code, FigCraft. Strip referral params.
7. **Overlap precedence:** `design-review` better-* for broad
   discipline review, this skill for motion depth/code. Don't
   double-report the same finding from both.
