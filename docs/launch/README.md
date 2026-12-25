# Pick Shown launch kit — ready, not posted

Status: **prepare-only. Nothing in this folder has been posted anywhere.**
Every post, submission, PR to another repo, and listing needs hady's
explicit go-ahead per channel. Copy is drafted so approval is a yes/no,
not a writing session.

## The honest starting point

Pick Shown is public (MIT, releases, Pages site) but effectively
unannounced: no external users, stars, or testimonials are claimed in
[EVIDENCE.md](../../EVIDENCE.md), and host proof on a real Mac
(HOST-001) is still pending. That decides the order below. A big-bang
Product Hunt / Show HN launch today would spend the one first
impression on an unproven cold install. Sequence instead: prove the
first run, seed the registries where agent-skills users actually
discover, earn feedback in communities, then spend the launch-day
channels once there is proof and a demo.

## Positioning (one wedge, every channel)

Grievance: your agent picks for you. It chooses the stack, the layout,
the colours, skips its own skills, and ships its first guess as the
answer — polished, generic, not yours.

Pick Shown: a kit your coding agent loads to take a product from a
one-line brief to launch. At every gate it shows numbered options with
actual previews and the human picks. Design included, EN/AR
single-source, deterministic detector gates, multi-harness (Grok
Build, Claude Code, Cursor, Codex, OpenCode, Gemini CLI, Muse).

Lead with the flagship subset and the gates story, never with bulk.
"142 skills" reads as mass-generated to exactly the curators and
communities we want. The counts (38 core routers, 104 pulled-in
pinned skills, 233 detector rules at v0.15.1) are supporting proof,
derived in [tools/site_data.py](../../tools/site_data.py), not the
headline.

## Sequence

### Phase 0 — prove the first run (blocker for everything else)

- [ ] HOST-001: Mac cold run of the current release (install,
      restart, in-session FigCraft call, Kit UI pick). Brief:
      `workspace/proactivity/pick-shown-v014-host-proof/` in the
      maintainer workspace; re-issue at the then-current version.
- [ ] Cold-test the two CTAs exactly as written, on a clean machine:
      `curl -fsSL https://github.com/hadyfayed/pick-shown/releases/download/v<VERSION>/get.sh | sh`
      and `npx skills add hadyfayed/pick-shown --list`.
- [ ] Repo fields: description, homepage
      `https://hadyfayed.github.io/pick-shown/`, topics
      (`agent-skills ai-agents design-system figcraft arabic rtl
      bilingual svg claude-code cursor codex grok human-in-the-loop`),
      social preview upload (Settings → Social preview →
      `brand/derived/social-preview.png`; no API exists).
- [ ] Regenerate launch images at the launch version:
      `python3 tools/launch_assets.py` (derived counts, never typed).
- [ ] Record the demo: 60–90s, Kit UI numbered options → actual
      preview → pick → build, plus one detector floor catching a real
      failure. A <20s cut for X. No demo, no launch day.
- [ ] Good-first-issues labelled, CONTRIBUTING/SECURITY/support
      surfaces live (already in repo), response-time expectation set
      for launch week.

### Phase 1 — registries and lists (compounding discovery, days 1–3)

Where agent-skills users actually find skills. Detail and rules in
[CHANNELS.md](CHANNELS.md).

1. skills.sh — no submission; listing follows install telemetry from
   `npx skills add hadyfayed/pick-shown`. Seed it by making that
   command (or the one-liner) the CTA in every later post. Verify
   discovery with `--list` first; flagship skill descriptions are the
   listing copy.
2. Awesome-lists — one row as a toolkit/collection, affiliation
   disclosed, factual ≤80-char description. Never 142 rows.
3. Anthropic plugin directory — proper `.claude-plugin/` packaging
   exists; submission needs a paid claude.ai plan + review per
   version. Start early, it is a queue, not a post.
4. SkillsMP / ClawHub — passive crawl / optional publish; check topics
   and descriptions, move on.

### Phase 2 — community feedback (week 1–2, staggered, rewritten per place)

5. X build-in-public thread: demo video first, link in first reply,
   proof thread after. This is also the Grok Build channel.
6. r/ClaudeAI showcase post (story-first, limits stated), then
   r/ClaudeCode weekly showcase thread days later, rewritten.
7. dev.to technical article: "Why my agent kept skipping its own
   skills" — the completeness-gate story, repo mentioned once.
   Syndicate to daily.dev after.
8. Cursor forum / Claude Discord #show-and-tell only, after
   participating. No drive-by links, no DMs.
9. Arabic wave: Arabic X thread leading with EN/AR single-source
   i18n (a real differentiator), Arab Developers Hub meetup demo
   pitch, GDG/GCDC Saudi talk pitch. Telegram groups ban promo —
   participate or stay out. Arabic copy in [COPY-AR.md](COPY-AR.md)
   is **native-review UNVERIFIED** until a reviewer passes it.

### Phase 3 — launch days (only after Phases 0–2 produce proof)

10. Show HN — runnable without signup, plain title, **text written by
    hady by hand** (HN bans LLM-generated/edited post text), no vote
    asking, stay in thread. Account needs history first.
11. Product Hunt — personal account, scheduled 12:01 AM Pacific,
    Tue–Thu, gallery + maker comment ready in [COPY-EN.md](COPY-EN.md),
    ask for feedback never upvotes. One launch per product per
    ~2 months, so spend it after the demo and first users exist.
12. Indie Hackers / Lobsters / r/opensource contribution-ask —
    optional, teach-first framing.

## What success looks like (measure installs, not applause)

- Primary: `npx skills add` installs (skills.sh), release asset
  downloads, one-liner runs if measurable, issues opened by
  non-maintainers, forks with commits.
- Secondary: GitHub stars/watchers, site → repo click-through,
  followers on X/GitHub.
- Guardrail: zero overclaims. Every number in launch copy traces to
  EVIDENCE.md or derived site data; UNVERIFIED stays labelled.
  One caught overclaim poisons a thread we cannot re-post.

## Files

- [CHANNELS.md](CHANNELS.md) — ranked channels, rules, pitfalls.
- [COPY-EN.md](COPY-EN.md) — ready copy per channel (EN).
- [COPY-AR.md](COPY-AR.md) — Arabic copy, native review UNVERIFIED.
- [ASSETS.md](ASSETS.md) — image/demo specs and what exists.
- `assets/` — generated by `tools/launch_assets.py`.

## Timing notes (PH/HN research, 2026-12-25)

- Avoid the late-December holiday window; mid-January earliest,
  after host proof. Build genuine Product Hunt presence 2–3 weeks
  ahead (comment/help), don't arrive only on launch day.
- Show HN first, fix what breaks, Product Hunt 1–2 weeks later.
  Never same day: both demand all-day presence, and driving traffic
  between them is vote solicitation on HN / gaming risk on PH.
- PH live 12:01 AM Pacific = 11:01 AM Riyadh in winter; US-evening
  comments run to ~midnight–3 AM Riyadh — plan coverage.
- HN risk specific to us: a skills kit can read as a list/docs
  bundle (off-topic). Foreground the runnable system — installer,
  Kit UI, detector, plugins, 5-minute try — link the repo, not Pages.
- Known pre-launch gaps beyond Phase 0: EVIDENCE.md last updated
  2026-12-21 (refresh before announcing), AR docs 5/13 pages +
  README.ar stub (keep draft caveat adjacent to EN/AR claims),
  name clearance UNVERIFIED (adjacent PickShow).
