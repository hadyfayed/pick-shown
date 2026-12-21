# Astro adapter — marketing/docs path

Contract: static-first EN/AR site, built-in i18n routing
(`en` unprefixed, `ar` under `/ar/`), `lang`/`dir` on `<html>` in
`src/layouts/Base.astro`, kit DTCG tokens, logical CSS, zero JS
unless an island is deliberately hydrated.

Use: `npx create-astro@latest` (official scaffold) → overlay
`astro.config.mjs`, `src/layouts`, `src/components`, token import →
merge the generated `AGENTS.md` (never clobber; Astro 7 writes
agent instructions + `astro dev --background` guidance there).
design2code's Astro target drops components into `src/components/`.

Agent tooling (official, wire don't reimplement): Docs MCP
`https://mcp.docs.astro.build/mcp`, `https://docs.astro.build/llms.txt`.
No official skills folder ships with Astro (verified 2026-12-20);
the kit fetch profile records MCP/llms only. See
`scaffolds/adapters/agent-tooling/`.

Verify: `npm install && npm run build` (exact pin astro 7.5.2 MIT).
Content placeholders are labelled in the pages; real copy, origin,
and Arabic review are human gates.
