# Launch copy — EN (drafts, none posted)

Rules for every draft: no invented users/stars/metrics, limits stated,
affiliation disclosed ("I built this"), ask for feedback/installs
never upvotes. Counts below are v0.15.1 derived facts; regenerate at
launch version via `tools/site_data.py` / `tools/launch_assets.py`.

Links: repo `https://github.com/hadyfayed/pick-shown` ·
site `https://hadyfayed.github.io/pick-shown/` ·
install `npx skills add hadyfayed/pick-shown` or clone + `./install.sh --profile=core`

## One-liners

- Tagline (≤60 chars): `Your agent shows options. You pick. It builds.`
- Alt: `Idea to product for AI agents — human picks, agent builds`
- Repo description: `Idea to product for AI agents — design included, human picks from shown options. EN/AR, multi-harness, detector-gated.`
- Awesome-list row (≤80 chars): `Idea-to-product kit: agent shows numbered options, human picks, gates verify.`

## Product Hunt

- Name: `Pick Shown`
- Tagline: `Your agent shows options. You pick. It builds.`
- Description (≤500 chars): `Pick Shown is an open-source kit your coding agent loads to take a product from a one-line brief to launch — discovery, copy EN/AR, identity, design, code, deploy. At every gate the agent shows numbered options with actual previews and you pick; it does not pick for you. 38 core routers, 104 pinned pulled-in skills, a 233-rule detector, Kit UI pick surface. MIT, multi-harness.`
- Topics: Developer Tools, Artificial Intelligence, Open Source
- Maker first comment (<200 words, ends with a real question):

> Hi, I'm Hady. I kept watching my agent do the same thing: pick the
> stack, pick the layout, pick the colours, skip skills it already
> had, and ship its first guess as the answer. Polished, generic, not
> mine.
>
> Pick Shown is the kit I built against that. Your agent loads it —
> skills, checkers, templates, FigCraft plugins — and at every gate
> (path, copy, identity, design, launch) it deals numbered options
> with actual previews in Kit UI. You pick. A 233-rule detector
> floors the failures I kept catching by hand: stale counts, template
> pages, overflow, skills claimed but never used.
>
> It's MIT, EN/AR single-source, and works across Grok Build, Claude
> Code, Cursor, Codex and friends. Honest limits: no external users
> yet, host proof on a clean Mac is the current top gap, native
> Arabic review pending.
>
> Question: where does your agent most often decide for you — design,
> stack, or copy? That's where I want the next gate.

## Show HN

HN rules: title plain, **post text written by hady by hand — no LLM
generation or editing, including this draft**. Use the facts below as
notes, write the words yourself. No vote asking, stay in the thread.

- Title: `Show HN: Pick Shown – my agent shows options, I pick, it builds`
- Facts to cover in your own words: grievance (agent picks/skips),
  what the kit is (skills+checkers+plugins, MIT), human-pick gates,
  EN/AR, detector, how to try in one command, honest limits
  (host proof pending, no external users yet), what feedback wanted.

## Reddit r/ClaudeAI (showcase, story-first)

Title: `I built a kit that stops my agent picking the design for me`

> Disclosure: I built this, it's open source (MIT), free.
>
> The failure I kept hitting: agent chooses stack/layout/colours,
> skips its own skills, ships first guess. I caught myself reminding
> it of small completeness things it should have checked itself.
>
> Pick Shown is a kit the agent loads: intake options with
> trade-offs, copy approved before layout, identity/design options
> shown numbered with actual previews in a local Kit UI, you pick,
> then code via design2code, then a 233-rule detector floors stale
> counts, overflow, template-only pages, claimed-but-unused skills.
> EN/AR from one template + dictionaries. Works in Claude Code,
> Cursor, Codex, Grok Build, OpenCode.
>
> Try: `npx skills add hadyfayed/pick-shown` or clone and
> `./install.sh --profile=core`.
>
> Honest limits: no external users yet, clean-Mac host proof is my
> top open gap, Arabic copy awaits native review. Feedback I want:
> where does your agent decide for you that it shouldn't?

r/ClaudeCode: weekly showcase thread version — shorter, lead with how
it was built with an agent + what the gates caught, same disclosure
and limits. Rewrite, do not cross-post identical text same day.

## X thread (demo video first, link in first reply)

1. (video <20s: options dealt → preview → pick → build)
   `My agent kept picking the design for me. So I built a kit where it has to show numbered options — and I pick.`
2. `It also kept skipping its own skills. Now a census + completeness gates floor that before anything is presented.`
3. `38 core routers. 104 pinned pulled-in skills. 233 detector rules. EN/AR single-source. MIT.`
4. `Honest status: no external users yet. Host proof on a clean Mac is the top gap. That's why I'm posting — I want first users to break it.`
5. (first reply carries the repo link + install command)

## dev.to article

Title: `Why my agent kept skipping its own skills — and the completeness gates I built`

Outline: the catches (Impeccable never pulled, Kit UI never shown,
SEO skills unused, counts stale in Arabic), root cause (negative
floors, no positive completeness, claimed ≠ used/published/seen),
the fix (census, present/completeness gates, derived truth,
choice-presentation evidence), what still fails (host proof, taste),
repo mentioned once as the artefact. Disclose AI assistance per
dev.to terms. Tags: #ai #claude #opensource #webdev

## Indie Hackers / community short post

`Building in public: Pick Shown, an MIT kit that makes coding agents show options instead of deciding for you. Week 1 goal is not stars — it's 5 people running the cold install and telling me where it breaks.`

## Talk / meetup pitch (Arab Developers Hub, GDG)

`Agent skills that don't get skipped: census, human-pick gates, and EN/AR single-source i18n — a live demo building a bilingual landing page where the agent deals options and the audience picks.`
