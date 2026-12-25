# Channels — ranked, rules, pitfalls (checked 2026-12-25)

Re-read each community's rules/sidebar on posting day; rules change.
Nothing here authorises posting — hady approves per channel.

## Tier 1 — registries/lists (compounding, do first)

### skills.sh (Vercel) — de facto agent-skills registry
No submission form. Listing follows install telemetry when someone
runs `npx skills add hadyfayed/pick-shown`; each skill ranks as
`skills.sh/hadyfayed/pick-shown/<skill>`. Verify discovery with
`npx skills add hadyfayed/pick-shown --list` (installs nothing).
Skill frontmatter `description` is the listing copy — flagship
descriptions must read as value, not only trigger. Pitfall:
chicken-and-egg; seed installs via every later post's CTA.
Telemetry-off installs don't count; indexing lag is normal.

### Anthropic plugin directory (claude.ai/plugins)
Official catalog for Claude.ai/Cowork/Claude Code. Submit via
developer portal; needs paid claude.ai plan, repo connected,
`claude plugin validate` strict, Anthropic reviews each version.
`.claude-plugin/` packaging exists in repo. The
`claude-plugins-official/community` GitHub repos do not take PRs.

### Awesome-lists
`hesreallyhim/awesome-claude-code`, `VoltAgent/awesome-agent-skills`,
`travisvn/awesome-claude-skills`, `heilcheng/awesome-agent-skills`.
One row as a toolkit/collection (or 2–3 flagship skills max),
≤80-char factual description, affiliation disclosed. Submitting
every skill = spam reject; top lists curate against mass-generated
bulk. Marketing adjectives get edited/rejected.

### SkillsMP / ClawHub
SkillsMP crawls public GitHub `SKILL.md` automatically — keep repo
topics (`agent-skills`) and descriptions good. ClawHub is
author-published via CLI; only if OpenClaw users become a target.

## Tier 2 — communities (burst + feedback, staggered)

### X — build-in-public + Grok channel
Demo video (<20s) first, one-line claim, link in first reply,
proof thread after. Link-first posts get materially less reach.
Quote/tag into Claude Code/Cursor/Grok Build conversations, not cold
hashtags. Expect stars/followers more than contributors.

### r/ClaudeAI (~1.3M)
Self-promo allowed with conditions: built with/for Claude, free to
try, minimal promo language, detailed description, OP karma >100,
Showcase flair, no referral links. Text post, story-first, stay in
comments for hours.

### r/ClaudeCode (~546k)
Simple sharing goes in the weekly showcase thread; standalone posts
must be detailed (what built, how Claude Code used, what learned).
No repeated promotion. Stagger days after r/ClaudeAI, rewrite.

### dev.to (+ daily.dev syndication)
Terms: substantial standalone content, not primarily promotion;
AI-assisted allowed with disclosure. Genuine technical article
(gates story), repo mentioned once as artefact. daily.dev second
wave via the article/Squad.

### Cursor forum/Discord, Claude Discord
Show-and-tell channels only, participate first, never DM members,
never drive-by link drops. Feedback + seed installs, not discovery.
Cursor forum is searchable and lasts longer than Discord scroll.

### Arabic / Gulf
No large Arabic agent-skills community; audience is Arabic X +
general dev communities. Lead Arabic X with EN/AR single-source
i18n. Arab Developers Hub Discord: pitch a meetup demo. GDG/GCDC
Saudi, GDG Jeddah/Riyadh: talk/demo pitch, not promo post. Arabic
Telegram dev groups explicitly ban ads/promo links — participate as
a member or stay out; admin permission for anything announcement-like.
LinkedIn Gulf: E-Segments positioning alongside, not skills discovery.

## Tier 3 — launch days (after proof + first users)

### Show HN
Something people can try now, runnable without signup — one-liner
qualifies once host-proven. Plain title ≤80 chars starting
`Show HN:`, personal username, **all post text hand-written by hady
(LLM generation/editing banned)**, never ask friends to upvote or
comment, don't delete/repost, stay in thread answering. New/low
history accounts may be restricted — build comment history first.
Typical result is small; post for technical feedback, not traffic.

### Product Hunt
Personal account (company accounts can't post), product live and
tryable today. Schedule 12:01 AM Pacific, Tue–Thu, be present all
day replying. Name ≤40 chars, tagline ≤60, description ≤500,
thumbnail 240×240, gallery ≥3 at 1270×760 showing product in use,
topics ≤3, maker first comment asking feedback. Never ask for
upvotes (removal/ban risk); ask people to try/comment/share.
Relaunch only after ~2 months + significant update — one shot,
spend it after demo + first users. Featuring weighs useful/novel/
craft and whether it actually works for a first-time user.

### Optional
Indie Hackers (teach-first, founders not skills users), Lobsters
(invite-only, self-promo <¼ activity), r/cursor (<10% self-promo,
Cursor-specific artefact only), r/opensource (designated threads /
contribution-ask with good-first-issues), r/github (pinned megathread).

## Cross-cutting pitfalls

1. Bulk = spam signal. Flagship subset + gates story everywhere.
2. Reddit 9:1: ≤1 in 10 submissions your own content; build history.
3. Disclosure everywhere: affiliation, AI assistance, "I built this".
4. Broken first install is worse than no post. Cold-test both CTAs.
5. No host/harness proof claimed beyond evidence; communities check.
6. Sequence, don't blast: registries → X → r/ClaudeAI → dev.to →
   r/ClaudeCode thread → Discord → Arabic wave → Show HN → Product Hunt.
